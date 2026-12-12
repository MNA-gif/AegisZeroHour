// GDD §4.14 Style and chapter report · UAegisStyleSubsystem

#include "Combat/AegisStyleSubsystem.h"
#include "Combat/AegisCombatEventsSubsystem.h"
#include "Combat/AegisChronoComponent.h"
#include "AegisCharacterMovementComponent.h"
#include "AegisPlayerCharacter.h"
#include "AegisGameplay.h"
#include "AegisGameplaySettings.h"
#include "Economy/AegisEconomySubsystem.h"
#include "Enemies/AegisDetectionComponent.h"
#include "EngineUtils.h"
#include "Engine/World.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "Weapons/AegisWeaponBase.h"
#include "Weapons/AegisWeaponInventoryComponent.h"
#include "Data/AegisWeaponData.h"
#include "Kismet/GameplayStatics.h"

UAegisStyleSubsystem* UAegisStyleSubsystem::Get(const UObject* WorldContext)
{
	const UWorld* World = WorldContext ? WorldContext->GetWorld() : nullptr;
	return World ? World->GetSubsystem<UAegisStyleSubsystem>() : nullptr;
}

const UAegisStyleTuning* UAegisStyleSubsystem::GetTuning() const
{
	return Tuning ? Tuning.Get() : GetDefault<UAegisStyleTuning>();
}

void UAegisStyleSubsystem::OnWorldBeginPlay(UWorld& InWorld)
{
	Super::OnWorldBeginPlay(InWorld);
	if (!InWorld.IsGameWorld()) { return; }
	if (const UAegisGameplaySettings* Settings = GetDefault<UAegisGameplaySettings>())
	{
		Tuning = Settings->StyleTuning.LoadSynchronous();
	}
	if (UAegisCombatEventsSubsystem* Events = InWorld.GetSubsystem<UAegisCombatEventsSubsystem>())
	{
		Events->OnEnemyKilled.AddUniqueDynamic(this, &UAegisStyleSubsystem::HandleEnemyKilled);
	}
	if (UAegisEconomySubsystem* Economy = UAegisEconomySubsystem::Get(&InWorld))
	{
		Economy->OnStashOpened.AddUniqueDynamic(this, &UAegisStyleSubsystem::HandleStash);
	}
	ChapterStart = 0.0;
	bStarted = true;
}

void UAegisStyleSubsystem::Deinitialize()
{
	bStarted = false;
	Super::Deinitialize();
}

void UAegisStyleSubsystem::ResetChapter()
{
	Score = 0.f;
	BestScore = 0.f;
	Rank = EAegisStyleRank::D;
	Memory.Reset();
	Report = FAegisChapterReport();
	ScoreTimeSum = ElapsedSum = 0.0;
	ClockSeconds = 0.0;
	LastActionTime = 0.0;
	bAlarmActive = false;
}

void UAegisStyleSubsystem::BindPlayer()
{
	AAegisPlayerCharacter* Player = Cast<AAegisPlayerCharacter>(UGameplayStatics::GetPlayerPawn(this, 0));
	if (Player && Player != BoundPlayer.Get())
	{
		BoundPlayer = Player;
		Player->OnDamaged.AddUniqueDynamic(this, &UAegisStyleSubsystem::HandlePlayerDamaged);
	}
}

EAegisStyleRank UAegisStyleSubsystem::RankForScore(float InScore) const
{
	const TArray<float>& T = GetTuning()->RankThresholds;
	int32 R = 0;
	for (int32 i = 0; i < T.Num() && i < 5; ++i)
	{
		if (InScore >= T[i]) { R = i + 1; }
	}
	return static_cast<EAegisStyleRank>(R);
}

FString UAegisStyleSubsystem::RankName(EAegisStyleRank InRank)
{
	switch (InRank)
	{
	case EAegisStyleRank::D: return TEXT("D");
	case EAegisStyleRank::C: return TEXT("C");
	case EAegisStyleRank::B: return TEXT("B");
	case EAegisStyleRank::A: return TEXT("A");
	case EAegisStyleRank::S: return TEXT("S");
	default: return TEXT("VALKYRIE");
	}
}

float UAegisStyleSubsystem::GetRankProgress() const
{
	const TArray<float>& T = GetTuning()->RankThresholds;
	const int32 R = static_cast<int32>(Rank);
	const float Lo = R == 0 ? 0.f : T.IsValidIndex(R - 1) ? T[R - 1] : 0.f;
	const float Hi = T.IsValidIndex(R) ? T[R] : GetTuning()->MaxScore;
	return Hi > Lo ? FMath::Clamp((Score - Lo) / (Hi - Lo), 0.f, 1.f) : 1.f;
}

void UAegisStyleSubsystem::SetScore(float NewScore)
{
	Score = FMath::Clamp(NewScore, 0.f, GetTuning()->MaxScore);
	BestScore = FMath::Max(BestScore, Score);
	const EAegisStyleRank NewRank = RankForScore(Score);
	if (NewRank != Rank)
	{
		const EAegisStyleRank Old = Rank;
		Rank = NewRank;
		OnRankChanged.Broadcast(Old, NewRank);
	}
}

float UAegisStyleSubsystem::NoteAction(EAegisStyleAction Action, FName Key, float BasePoints)
{
	const UAegisStyleTuning* T = GetTuning();
	// Variety: repeating an action inside the memory pays less, a new one pays more.
	const int32 Repeats = Memory.FilterByPredicate([Key](FName K) { return K == Key; }).Num();
	const float Mult = Repeats == 0 ? T->FreshActionMultiplier : FMath::Max(T->MinRepeatMultiplier, 1.f - T->RepeatPenalty * Repeats);
	const float Points = BasePoints * Mult;
	Memory.Add(Key);
	while (Memory.Num() > T->VarietyMemory) { Memory.RemoveAt(0); }
	LastActionTime = ClockSeconds;
	SetScore(Score + Points);
	OnStyleAction.Broadcast(Action, Points);
	return Points;
}

void UAegisStyleSubsystem::NoteDamageTaken(float Amount)
{
	if (Amount > 0.f) { SetScore(Score - Amount * GetTuning()->DamageTakenPenalty); }
}

void UAegisStyleSubsystem::HandlePlayerDamaged(const FAegisDamageResult& Result)
{
	NoteDamageTaken(Result.HealthDamage + Result.ArmorDamage);
}

void UAegisStyleSubsystem::HandleStash(AAegisStash* /*Stash*/)
{
	++Report.Stashes;
}

void UAegisStyleSubsystem::HandleEnemyKilled(AAegisEnemyBase* Enemy, AActor* Killer, EAegisKillType KillType, bool bHeadshot)
{
	const UAegisStyleTuning* T = GetTuning();
	AAegisPlayerCharacter* Player = Cast<AAegisPlayerCharacter>(Killer);
	if (!Player) { return; }
	++Report.Kills;
	FName Key = TEXT("Kill");
	float Points = T->KillPoints;
	EAegisStyleAction Action = EAegisStyleAction::Kill;
	if (KillType == EAegisKillType::GloryKill)
	{
		Key = TEXT("GloryKill"); Points = T->GloryKillPoints; Action = EAegisStyleAction::GloryKill; ++Report.GloryKills;
	}
	else if (KillType == EAegisKillType::StealthTakedown)
	{
		Key = TEXT("Stealth"); Points = T->StealthKillPoints; Action = EAegisStyleAction::StealthKill; ++Report.StealthKills;
	}
	else
	{
		if (const UAegisWeaponInventoryComponent* Inv = Player->GetWeaponInventory())
		{
			if (const AAegisWeaponBase* W = Inv->GetCurrentWeapon(); W && W->GetWeaponData()) { Key = W->GetWeaponData()->WeaponId; }
		}
		if (bHeadshot) { Points += T->HeadshotBonus; Action = EAegisStyleAction::Headshot; }
		if (Enemy && Enemy->WasKilledByWeakPoint()) { Points += T->WeakPointBonus; Action = EAegisStyleAction::WeakPoint; }
		if (const UAegisCharacterMovementComponent* Move = Player->GetAegisMovement())
		{
			if (Move->IsSliding()) { Points = T->SlideKickPoints; Key = TEXT("SlideKick"); Action = EAegisStyleAction::SlideKick; }
		}
	}
	if (const UCharacterMovementComponent* Move = Player->GetCharacterMovement(); Move && Move->IsFalling())
	{
		Points += T->AirKillBonus;
		if (Action == EAegisStyleAction::Kill) { Action = EAegisStyleAction::AirKill; }
	}
	if (const UAegisChronoComponent* Chrono = Player->FindComponentByClass<UAegisChronoComponent>(); Chrono && Chrono->IsChronoActive())
	{
		Points += T->ChronoKillBonus;
		if (Action == EAegisStyleAction::Kill) { Action = EAegisStyleAction::ChronoKill; }
	}
	NoteAction(Action, Key, Points);
}

void UAegisStyleSubsystem::Tick(float DeltaTime)
{
	Super::Tick(DeltaTime);
	BindPlayer();
	ClockSeconds += DeltaTime;
	const UAegisStyleTuning* T = GetTuning();
	if (Score > 0.f && ClockSeconds - LastActionTime > T->DecayDelay)
	{
		SetScore(Score - T->DecayPerSecond * DeltaTime);
	}
	// average score over time, best rank
	ScoreTimeSum += static_cast<double>(Score) * DeltaTime;
	ElapsedSum += DeltaTime;
	// Alarms: a new episode starts when an enemy is in Combat while none was before.
	bool bAnyCombat = false;
	for (TActorIterator<AAegisEnemyBase> It(GetWorld()); It; ++It)
	{
		const UAegisDetectionComponent* D = It->GetDetection();
		if (D && !It->IsDead() && D->GetAlarmState() == EAegisAlarmState::Combat) { bAnyCombat = true; break; }
	}
	if (bAnyCombat && !bAlarmActive) { ++Report.Alarms; }
	bAlarmActive = bAnyCombat;
}

FAegisChapterReport UAegisStyleSubsystem::BuildReport() const
{
	FAegisChapterReport R = Report;
	const UAegisStyleTuning* T = GetTuning();
	R.TimeSeconds = static_cast<float>(ClockSeconds);
	R.BestRank = RankForScore(BestScore);
	const float Avg = ElapsedSum > 0.0 ? static_cast<float>(ScoreTimeSum / ElapsedSum) : 0.f;
	R.AverageRank = RankForScore(Avg);
	R.bGhostMedal = R.Alarms <= T->GhostMedalMaxAlarms;
	R.bStormMedal = static_cast<uint8>(R.AverageRank) >= static_cast<uint8>(T->StormMedalAverageRank);
	// Letter grade: from the average rank, one step up for a ghost run.
	int32 G = static_cast<int32>(R.AverageRank) + (R.bGhostMedal && R.Kills > 0 ? 1 : 0);
	G = FMath::Clamp(G, 0, 5);
	R.Grade = G >= 5 ? TEXT("V") : RankName(static_cast<EAegisStyleRank>(G));
	return R;
}
