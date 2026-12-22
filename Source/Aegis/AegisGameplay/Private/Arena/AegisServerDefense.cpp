// GDD §7.3 Sunucu tapınağı savunması · AAegisServerTower, AAegisServerDefense

#include "Arena/AegisServerDefense.h"
#include "AegisGameplay.h"
#include "AegisGameplayTags.h"
#include "AegisPlayerCharacter.h"
#include "Arena/AegisArenaDirector.h"
#include "Combat/AegisSubtitleSubsystem.h"
#include "Components/LightComponent.h"
#include "Data/AegisTempleData.h"
#include "Enemies/AegisEnemyAbilityComponent.h"
#include "Enemies/AegisEnemyBase.h"
#include "Engine/Light.h"
#include "EngineUtils.h"
#include "Environment/AegisShockwaveFX.h"
#include "GAS/AegisDamageLibrary.h"
#include "Interaction/AegisHackTerminal.h"
#include "Interaction/AegisObjectiveSubsystem.h"
#include "Kismet/GameplayStatics.h"

#define LOCTEXT_NAMESPACE "AegisTemple"

void AAegisServerTower::TakeEnemyFire(float, const FVector&)
{
	LastEnemyHit = GetWorld()->GetTimeSeconds();
	++EnemyHits;
}

AAegisServerDefense::AAegisServerDefense() { PrimaryActorTick.bCanEverTick = true; RootComponent = CreateDefaultSubobject<USceneComponent>(TEXT("Root")); }

void AAegisServerDefense::BeginPlay()
{
	Super::BeginPlay();
	if (Terminal) { Terminal->OnHacked.AddDynamic(this, &AAegisServerDefense::HandleHacked); }
	for (const ALight* L : TowerLights) { LightColors.Add(L ? L->GetLightComponent()->GetLightColor() : FLinearColor::White); }
}

float AAegisServerDefense::GetProgress() const { return Data ? FMath::Clamp(Seconds / Data->DownloadSeconds, 0.f, 1.f) : 0.f; }

void AAegisServerDefense::Say(FName Key, FName Speaker, const FText& Line, float Hold)
{
	if (UAegisSubtitleSubsystem* Subs = UAegisSubtitleSubsystem::Get(this)) { Subs->SayOnce(Speaker, Key, Line, Hold, 25.f); }
}

void AAegisServerDefense::StartDefense()
{
	if (bRunning || bDone || !Data) { return; }
	bRunning = true;
	Seconds = 0.f;
	if (Arena && Arena->GetState() == EAegisArenaState::Idle) { Arena->StartArena(); }
	Say(TEXT("Ch3.DefStart"), TEXT("Emre"), LOCTEXT("DefStart", "Veri ak\u0131yor! \u00DC\u00E7 dakika laz\u0131m, \u00FC\u00E7 giri\u015Ften de gelecekler. Kuleye ate\u015F ettirme abi!"), 4.5f);
	UE_LOG(LogAegisGameplay, Log, TEXT("%s: download started"), *GetName());
}

void AAegisServerDefense::SpawnElite()
{
	bElite = true;
	if (!Data->EliteClass) { return; }
	FActorSpawnParameters Params;
	Params.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AdjustIfPossibleButAlwaysSpawn;
	AAegisEnemyBase* E = GetWorld()->SpawnActor<AAegisEnemyBase>(Data->EliteClass, ElitePoint + FVector(0.f, 0.f, 120.f), FRotator::ZeroRotator, Params);
	if (!E) { return; }
	if (Data->SandBurstFX) { AAegisShockwaveFX::SpawnShockwave(GetWorld(), Data->SandBurstFX, ElitePoint, 520.f, 1.f, E); }
	if (AAegisPlayerCharacter* P = Cast<AAegisPlayerCharacter>(UGameplayStatics::GetPlayerCharacter(this, 0)))
	{
		P->AddCameraShake(3.f);
		E->Alert(P);
	}
	Say(TEXT("Ch3.Claw"), TEXT("Emre"), LOCTEXT("Claw", "Zeminin alt\u0131ndan bir \u015Fey geliyor! B\u00FCy\u00FCk bir \u015Fey!"));
}

void AAegisServerDefense::Finish()
{
	bRunning = false;
	bDone = true;
	const FVector At = Tower ? Tower->GetActorLocation() : GetActorLocation();
	if (Data->PulseFX) { AAegisShockwaveFX::SpawnShockwave(GetWorld(), Data->PulseFX, At, Data->PulseRadius * 0.4f, 1.f, Tower); }
	if (Data->DownloadDoneSound) { UGameplayStatics::PlaySound2D(this, Data->DownloadDoneSound); }
	AAegisPlayerCharacter* P = Cast<AAegisPlayerCharacter>(UGameplayStatics::GetPlayerCharacter(this, 0));
	if (P) { P->AddCameraShake(4.f); }
	for (TActorIterator<AAegisEnemyBase> It(GetWorld()); It; ++It)
	{
		if (It->IsDead() || It->GetBoss() || FVector::Dist(It->GetActorLocation(), At) >= Data->PulseRadius) { continue; }
		It->ClearExternalDamageMultipliers();   // the pulse goes through the priests' domes
		UAegisDamageLibrary::ApplyDamage(P, *It, 9999.f, AegisTags::Damage_Type_Energy);
	}
	if (Arena) { Arena->FinishArena(false); }
	Say(TEXT("Ch3.DefDone"), TEXT("Emre"), LOCTEXT("DefDone", "Y\u00FCzde y\u00FCz! Sunucu a\u015F\u0131r\u0131 y\u00FCklendi, hepsini kavurdu! Veriler bende abi."), 4.f);
	OnDone.Broadcast();
	UE_LOG(LogAegisGameplay, Log, TEXT("%s: download done"), *GetName());
}

void AAegisServerDefense::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	if (!bRunning || !Data) { return; }
	const AAegisPlayerCharacter* P = Cast<AAegisPlayerCharacter>(UGameplayStatics::GetPlayerCharacter(this, 0));
	const double Now = GetWorld()->GetTimeSeconds();
	const bool bWas = bPaused;
	bPaused = Tower && Now - Tower->LastEnemyHit < Data->HitPause;
	if (bPaused && !bWas)
	{
		if (Data->TowerHitSound) { UGameplayStatics::PlaySoundAtLocation(this, Data->TowerHitSound, Tower->GetActorLocation() + FVector(0.f, 0.f, 200.f)); }
		Say(TEXT("Ch3.TowerHit"), TEXT("Emre"), LOCTEXT("TowerHit", "Kuleyi vuruyorlar, ak\u0131\u015F durdu! \u00DCzerlerine git abi!"));
	}
	if (!bPaused && P && !P->IsDead()) { Seconds += DeltaSeconds; }
	for (int32 i = 0; i < TowerLights.Num(); ++i)
	{
		if (!TowerLights[i]) { continue; }
		const bool bBlink = bPaused && FMath::Fmod(Now, 0.4) < 0.2;
		TowerLights[i]->GetLightComponent()->SetLightColor(bPaused ? (bBlink ? FLinearColor(1.f, 0.05f, 0.02f) : FLinearColor(0.35f, 0.02f, 0.01f)) : LightColors[i]);
	}

	// The waves last as long as the download does.
	if (Arena && Arena->GetState() == EAegisArenaState::Cleared && GetProgress() < 0.97f) { Arena->ResetArena(); Arena->StartArena(); }
	if (!bElite && Seconds >= Data->EliteAfter) { SpawnElite(); }
	const float K = GetProgress();
	const int32 Stage = K >= 0.9f ? 3 : K >= 0.5f ? 2 : K >= 0.25f ? 1 : 0;
	if (Stage > Told)
	{
		Told = Stage;
		if (Stage == 1) { Say(TEXT("Ch3.Def25"), TEXT("Emre"), LOCTEXT("Def25", "Y\u00FCzde yirmi be\u015F! B\u00F6yle devam!")); }
		if (Stage == 2) { Say(TEXT("Ch3.Def50"), TEXT("Emre"), LOCTEXT("Def50", "Yar\u0131s\u0131 bitti! Can\u0131n azsa yak\u0131na gir abi, onlardan geri al!"), 3.8f); }
		if (Stage == 3) { Say(TEXT("Ch3.Def90"), TEXT("Emre"), LOCTEXT("Def90", "Y\u00FCzde doksan! Az kald\u0131, dayan!")); }
	}

	FAegisObjective O;
	O.Line = bPaused ? LOCTEXT("DefPaused", "KULE VURULUYOR // VER\u0130 AKI\u015EI DURDU") : LOCTEXT("DefGoal", "SUNUCU KULES\u0130N\u0130 KORU");
	O.State = bPaused ? LOCTEXT("DefPausedState", "ATE\u015E EDENLER\u0130 SUSTUR") : LOCTEXT("DefState", "EMRE VER\u0130LER\u0130 \u00C7EK\u0130YOR");
	O.Progress = K;
	O.bPercent = true;
	O.bAlarm = bPaused;
	O.Color = bPaused ? FLinearColor(1.f, 0.16f, 0.1f, 1.f) : FLinearColor(0.6f, 0.9f, 1.f, 1.f);
	O.Priority = 5;
	UAegisObjectiveSubsystem::Show(this, TEXT("Defence"), O);
	if (Seconds >= Data->DownloadSeconds) { Finish(); }
}

#undef LOCTEXT_NAMESPACE
