// GDD §4.15 Save and checkpoints · UAegisSaveSubsystem

#include "Data/AegisSaveSubsystem.h"
#include "Data/AegisAccessibilitySettings.h"
#include "Data/AegisDifficultySubsystem.h"
#include "Data/AegisModStore.h"
#include "Data/AegisProgress.h"
#include "Combat/AegisStyleSubsystem.h"
#include "Economy/AegisEconomySubsystem.h"
#include "Enemies/AegisEnemyBase.h"
#include "Weapons/AegisWeaponInventoryComponent.h"
#include "Weapons/AegisWeaponBase.h"
#include "AegisPlayerCharacter.h"
#include "AegisGameplay.h"
#include "Engine/GameInstance.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "HAL/IConsoleManager.h"
#include "Kismet/GameplayStatics.h"
#include "TimerManager.h"

static TAutoConsoleVariable<int32> CVarAegisReloadOnDeath(
	TEXT("aegis.Save.ReloadOnDeath"), 1, TEXT("GDD 21.1: death loads the chapter again in its checkpoint state. 0 = only move the player there (test suites)."), ECVF_Cheat);

UAegisSaveSubsystem* UAegisSaveSubsystem::Get(const UObject* WorldContext)
{
	const UWorld* World = WorldContext ? WorldContext->GetWorld() : nullptr;
	const UGameInstance* GI = World ? World->GetGameInstance() : nullptr;
	return GI ? GI->GetSubsystem<UAegisSaveSubsystem>() : nullptr;
}

bool UAegisSaveSubsystem::IsCheckpointAllowed(bool bChapterStart) const
{
	return bChapterStart || !UAegisDifficultySubsystem::GetCurrentData(this)->bCheckpointsOnlyAtChapterStart;
}

void UAegisSaveSubsystem::BindPlayer(AAegisPlayerCharacter* Player)
{
	if (Player && Player != BoundPlayer.Get())
	{
		BoundPlayer = Player;
		Player->OnDied.AddUniqueDynamic(this, &UAegisSaveSubsystem::HandlePlayerDied);
	}
}

void UAegisSaveSubsystem::HandlePlayerDied()
{
	++Deaths;
	// Review 14.12 #1: with no checkpoint yet the player used to stay dead for ever; now the level start is the fallback.
	if (AutoRespawnDelay > 0.f && (HasCheckpoint() || bHasLevelStart) && GetWorld())
	{
		EndDeath();
		DeathTicker = FTSTicker::GetCoreTicker().AddTicker(FTickerDelegate::CreateUObject(this, &UAegisSaveSubsystem::TickDeath));
	}
}

// Not in GDD (Emrecan 22.12.2026): the game used to run on behind the death screen. Now the player falls, the world stops, and after
// AutoRespawnDelay seconds of real time the player stands at the checkpoint and the world goes on.
bool UAegisSaveSubsystem::TickDeath(float DeltaSeconds)
{
	AAegisPlayerCharacter* P = BoundPlayer.Get();
	if (!P || !P->GetWorld() || P->GetWorld()->bIsTearingDown || !P->IsDead())   // a test, a menu or a level change already brought the player back
	{
		EndDeath();
		return false;
	}
	DeathClock += FMath::Min(DeltaSeconds, 0.5f);   // real time, also over a hitch
	if (!bDeathPaused && DeathSlowdown > 0.f && DeathSlowdown < 1.f)
	{
		// GDD §21.1: the world all but stops with the last hit; only the fall of the player still runs at full speed.
		UGameplayStatics::SetGlobalTimeDilation(P, DeathSlowdown);
		P->SetOwnTimeScale(1.f / DeathSlowdown);
		bDeathSlow = true;
	}
	if (DeathClock >= DeathFreezeDelay && !bDeathPaused && !UGameplayStatics::IsGamePaused(P))
	{
		bDeathPaused = UGameplayStatics::SetGamePaused(P, true);
	}
	if (DeathClock < AutoRespawnDelay) { return true; }
	EndDeath();
	if (CVarAegisReloadOnDeath.GetValueOnGameThread() == 0 || !ReloadLastCheckpoint())
	{
		if (!RespawnAtCheckpoint(P)) { RespawnAtLevelStart(P); }
	}
	return false;
}

void UAegisSaveSubsystem::EndDeath()
{
	if (DeathTicker.IsValid())
	{
		FTSTicker::GetCoreTicker().RemoveTicker(DeathTicker);
		DeathTicker.Reset();
	}
	if (bDeathPaused && BoundPlayer.IsValid()) { UGameplayStatics::SetGamePaused(BoundPlayer.Get(), false); }
	if (bDeathSlow && BoundPlayer.IsValid())
	{
		UGameplayStatics::SetGlobalTimeDilation(BoundPlayer.Get(), 1.f);
		BoundPlayer->SetOwnTimeScale(1.f);
	}
	bDeathSlow = false;
	bDeathPaused = false;
	DeathClock = 0.f;
}

float UAegisSaveSubsystem::GetRespawnProgress() const
{
	return AutoRespawnDelay > 0.f ? FMath::Clamp(DeathClock / AutoRespawnDelay, 0.f, 1.f) : 0.f;
}

FName UAegisSaveSubsystem::CurrentMap() const
{
	const UWorld* World = GetWorld();
	return World ? FName(*UWorld::RemovePIEPrefix(World->GetOutermost()->GetName())) : NAME_None;
}

void UAegisSaveSubsystem::BeginLevel(AAegisPlayerCharacter* Player)
{
	if (!Player) { return; }
	BindPlayer(Player);
	LevelStartTransform = Player->GetActorTransform();
	bHasLevelStart = true;
	DeadEnemies.Reset();
	if (PendingRestore)
	{
		if (PendingRestore->ChapterMap == CurrentMap())
		{
			CarryOver = nullptr;
			// One tick later: every placed actor has had its BeginPlay by then.
			GetWorld()->GetTimerManager().SetTimerForNextTick(FTimerDelegate::CreateUObject(this, &UAegisSaveSubsystem::FinishRestore, TWeakObjectPtr<AAegisPlayerCharacter>(Player)));
			return;
		}
		PendingRestore = nullptr;
	}
	// The subsystem outlives the map: a checkpoint from the previous chapter would respawn the player at its
	// coordinates in this map. A slot load (front end) runs after this and sets its own checkpoint.
	if (HasCheckpoint() && CheckpointMap != CurrentMap())
	{
		UE_LOG(LogAegisGameplay, Log, TEXT("[Save] Checkpoint %s belongs to %s, dropped in %s"), *CurrentCheckpoint.ToString(), *CheckpointMap.ToString(), *CurrentMap().ToString());
		CurrentCheckpoint = NAME_None;
		CheckpointState = nullptr;
	}
	if (CarryOver)
	{
		UAegisSaveGame* C = CarryOver;
		CarryOver = nullptr;
		Apply(C, Player);
		if (C->Health > 0.f) { Player->SetVitals(C->Health, C->Armor); }
		UE_LOG(LogAegisGameplay, Log, TEXT("[Save] Carry-over applied: %d weapons"), C->Weapons.Num());
	}
	LevelStartState = Capture(Player);
	LevelStartState->CheckpointId = NAME_None;
	LevelStartState->CheckpointTransform = LevelStartTransform;
	LevelStartState->CheckpointTransform.AddToTranslation(FVector(0.f, 0.f, -100.f));   // ReviveAt lifts by 100
	LevelStartState->World.Reset();
}

void UAegisSaveSubsystem::CaptureCarryOver(AAegisPlayerCharacter* Player)
{
	if (!Player) { return; }
	CarryOver = Capture(Player);
	UE_LOG(LogAegisGameplay, Log, TEXT("[Save] Carry-over captured: %d weapons"), CarryOver->Weapons.Num());
}

bool UAegisSaveSubsystem::ReloadLastCheckpoint()
{
	UAegisSaveGame* S = HasCheckpoint() && CheckpointState ? CheckpointState.Get() : LevelStartState.Get();
	UWorld* World = GetWorld();
	if (!S || !World || S->ChapterMap != CurrentMap()) { return false; }
	PendingRestore = S;
	UE_LOG(LogAegisGameplay, Log, TEXT("[Save] Back to %s: the chapter is loaded again (%d remembered actors)"), HasCheckpoint() ? *CurrentCheckpoint.ToString() : TEXT("the start"), S->World.Num());
	UGameplayStatics::SetGamePaused(World, false);
	UGameplayStatics::OpenLevel(World, S->ChapterMap);
	return true;
}

void UAegisSaveSubsystem::FinishRestore(TWeakObjectPtr<AAegisPlayerCharacter> Player)
{
	UAegisSaveGame* S = PendingRestore;
	PendingRestore = nullptr;
	if (!S || !Player.IsValid()) { return; }
	CurrentCheckpoint = S->CheckpointId;
	CheckpointTransform = S->CheckpointTransform;
	CheckpointMap = S->ChapterMap;
	if (!CurrentCheckpoint.IsNone()) { CheckpointState = S; }
	RestoreWorld(S);
	Apply(S, Player.Get());
	Player->ReviveAt(S->CheckpointTransform);
}

void UAegisSaveSubsystem::NoteEnemyDead(const AActor* Enemy)
{
	if (Enemy && Enemy->IsNetStartupActor()) { DeadEnemies.Add(Enemy->GetFName()); }
}

void UAegisSaveSubsystem::CaptureWorld(UAegisSaveGame* S) const
{
	S->World.Reset();
	for (const FName Id : DeadEnemies) { S->World.Add(Id, 1); }
	for (TActorIterator<AActor> It(GetWorld()); It; ++It)
	{
		if (!It->IsNetStartupActor()) { continue; }   // spawned things are gone after the reload anyway
		if (const IAegisProgress* P = Cast<IAegisProgress>(*It))
		{
			if (const int32 State = P->GetProgressState()) { S->World.Add(It->GetFName(), State); }
		}
	}
}

void UAegisSaveSubsystem::RestoreWorld(const UAegisSaveGame* S)
{
	RestoredActors = 0;
	DeadEnemies.Reset();
	for (TActorIterator<AActor> It(GetWorld()); It; ++It)
	{
		const int32* State = It->IsNetStartupActor() ? S->World.Find(It->GetFName()) : nullptr;
		IAegisProgress* P = State ? Cast<IAegisProgress>(*It) : nullptr;
		if (!P) { continue; }
		P->RestoreProgressState(*State);
		if (It->IsA<AAegisEnemyBase>() && *State == 1) { DeadEnemies.Add(It->GetFName()); }
		++RestoredActors;
	}
	UE_LOG(LogAegisGameplay, Log, TEXT("[Save] %d of %d actors put back into their state"), RestoredActors, S->World.Num());
}

bool UAegisSaveSubsystem::RespawnAtLevelStart(AAegisPlayerCharacter* Player)
{
	if (!Player || !bHasLevelStart) { return false; }
	Player->ReviveAt(LevelStartTransform);
	UE_LOG(LogAegisGameplay, Log, TEXT("[Save] Respawn at the level start"));
	return true;
}

UAegisSaveGame* UAegisSaveSubsystem::Capture(AAegisPlayerCharacter* Player) const
{
	UAegisSaveGame* S = Cast<UAegisSaveGame>(UGameplayStatics::CreateSaveGameObject(UAegisSaveGame::StaticClass()));
	S->SavedAt = FDateTime::Now();
	if (GetWorld()) { CaptureWorld(S); }
	S->CheckpointId = CurrentCheckpoint;
	S->CheckpointTransform = CheckpointTransform;
	if (const UWorld* World = GetWorld()) { S->ChapterMap = FName(*UWorld::RemovePIEPrefix(World->GetOutermost()->GetName())); }
	if (const UAegisDifficultySubsystem* D = UAegisDifficultySubsystem::Get(this))
	{
		S->Difficulty = D->GetDifficultyIndex();
		S->bGameFinished = D->IsGameFinished();
	}
	if (Player)
	{
		S->Health = Player->GetHealth();
		S->Armor = Player->GetArmor();
		if (const UAegisWeaponInventoryComponent* Inv = Player->GetWeaponInventory())
		{
			S->Weapons = Inv->GetWeaponIds();
			S->KineticReserve = Inv->GetReserve(EAegisAmmoPool::Kinetic);
			S->EnergyReserve = Inv->GetReserve(EAegisAmmoPool::Energy);
		}
	}
	if (const UAegisEconomySubsystem* E = UAegisEconomySubsystem::Get(this))
	{
		int32 U[2], F[2], C[2], N;
		E->CaptureState(U, F, C, N);
		S->Units = { U[0], U[1] }; S->Fragments = { F[0], F[1] }; S->FragmentsCollected = { C[0], C[1] };
		S->StashesOpened = N;
		S->OpenedStashIds = E->GetOpenedStashIds().Array();
	}
	if (const UAegisModSubsystem* M = UAegisModSubsystem::Get(this))
	{
		S->OwnedMods = M->GetOwnedIds();
		for (const FName Id : S->OwnedMods) { if (!M->IsActive(Id)) { S->DisabledMods.Add(Id); } }
	}
	if (const UAegisStyleSubsystem* St = UAegisStyleSubsystem::Get(this))
	{
		const FAegisChapterReport R = St->BuildReport();
		S->PlaySeconds = R.TimeSeconds; S->Kills = R.Kills; S->Alarms = R.Alarms;
	}
	return S;
}

void UAegisSaveSubsystem::Apply(const UAegisSaveGame* S, AAegisPlayerCharacter* Player)
{
	if (UAegisDifficultySubsystem* D = UAegisDifficultySubsystem::Get(this))
	{
		D->SetGameFinished(S->bGameFinished);
		D->SetDifficulty(S->Difficulty);
	}
	if (UAegisEconomySubsystem* E = UAegisEconomySubsystem::Get(this))
	{
		const int32 U[2] = { S->Units.IsValidIndex(0) ? S->Units[0] : 0, S->Units.IsValidIndex(1) ? S->Units[1] : 0 };
		const int32 F[2] = { S->Fragments.IsValidIndex(0) ? S->Fragments[0] : 0, S->Fragments.IsValidIndex(1) ? S->Fragments[1] : 0 };
		const int32 C[2] = { S->FragmentsCollected.IsValidIndex(0) ? S->FragmentsCollected[0] : 0, S->FragmentsCollected.IsValidIndex(1) ? S->FragmentsCollected[1] : 0 };
		E->RestoreState(U, F, C, S->StashesOpened, S->OpenedStashIds);
	}
	if (UAegisModSubsystem* M = UAegisModSubsystem::Get(this))
	{
		M->SetOwnedIds(S->OwnedMods);
		for (const FName Id : S->OwnedMods) { M->SetActive(Id, !S->DisabledMods.Contains(Id)); }
	}
	if (Player)
	{
		if (UAegisWeaponInventoryComponent* Inv = Player->GetWeaponInventory())
		{
			for (const FName Id : S->Weapons) { Inv->AddWeaponById(Id); }
			Inv->SetReserve(EAegisAmmoPool::Kinetic, S->KineticReserve);
			Inv->SetReserve(EAegisAmmoPool::Energy, S->EnergyReserve);
		}
	}
}

void UAegisSaveSubsystem::ActivateCheckpoint(FName CheckpointId, const FTransform& Where, bool bChapterStart, AAegisPlayerCharacter* Player)
{
	if (!IsCheckpointAllowed(bChapterStart)) { return; }
	BindPlayer(Player);
	CurrentCheckpoint = CheckpointId;
	CheckpointTransform = Where;
	CheckpointMap = CurrentMap();
	CheckpointState = Capture(Player);
	UGameplayStatics::SaveGameToSlot(CheckpointState, SlotName(AutoSlot), 0);
	UE_LOG(LogAegisGameplay, Log, TEXT("[Save] Checkpoint %s, auto save written"), *CheckpointId.ToString());
}

bool UAegisSaveSubsystem::ActivateBossPhaseCheckpoint(FName BossId, int32 Phase, AAegisPlayerCharacter* Player)
{
	if (!Player || !UAegisAccessibilityLibrary::Get()->bBossPhaseCheckpoints || !IsCheckpointAllowed(false)) { return false; }
	ActivateCheckpoint(FName(*FString::Printf(TEXT("%s_Phase%d"), *BossId.ToString(), Phase + 1)), Player->GetActorTransform(), false, Player);
	return true;
}

bool UAegisSaveSubsystem::SaveToSlot(int32 Slot, AAegisPlayerCharacter* Player)
{
	if (Slot < 0 || Slot > AutoSlot) { return false; }
	BindPlayer(Player);
	UAegisSaveGame* S = Capture(Player);
	S->Label = Slot == AutoSlot ? TEXT("Auto") : FString::Printf(TEXT("Slot %d"), Slot + 1);
	return UGameplayStatics::SaveGameToSlot(S, SlotName(Slot), 0);
}

bool UAegisSaveSubsystem::LoadFromSlot(int32 Slot, AAegisPlayerCharacter* Player)
{
	if (Slot < 0 || Slot > AutoSlot || !UGameplayStatics::DoesSaveGameExist(SlotName(Slot), 0)) { return false; }
	UAegisSaveGame* S = Cast<UAegisSaveGame>(UGameplayStatics::LoadGameFromSlot(SlotName(Slot), 0));
	if (!S) { return false; }
	BindPlayer(Player);
	CurrentCheckpoint = S->CheckpointId;
	CheckpointTransform = S->CheckpointTransform;
	CheckpointMap = S->ChapterMap.IsNone() ? CurrentMap() : S->ChapterMap;
	CheckpointState = S;
	if (Player && CheckpointMap == CurrentMap()) { RestoreWorld(S); }
	Apply(S, Player);
	if (Player)
	{
		Player->ReviveAt(CheckpointTransform);
	}
	UE_LOG(LogAegisGameplay, Log, TEXT("[Save] Loaded slot %d (checkpoint %s)"), Slot, *CurrentCheckpoint.ToString());
	return true;
}

bool UAegisSaveSubsystem::DeleteSlot(int32 Slot)
{
	return Slot >= 0 && Slot <= AutoSlot && UGameplayStatics::DeleteGameInSlot(SlotName(Slot), 0);
}

FAegisSaveSlotInfo UAegisSaveSubsystem::GetSlotInfo(int32 Slot) const
{
	FAegisSaveSlotInfo Info;
	if (Slot < 0 || Slot > AutoSlot || !UGameplayStatics::DoesSaveGameExist(SlotName(Slot), 0)) { return Info; }
	if (const UAegisSaveGame* S = Cast<UAegisSaveGame>(UGameplayStatics::LoadGameFromSlot(SlotName(Slot), 0)))
	{
		Info.bExists = true; Info.Label = S->Label; Info.CheckpointId = S->CheckpointId; Info.SavedAt = S->SavedAt; Info.PlaySeconds = S->PlaySeconds;
	}
	return Info;
}

bool UAegisSaveSubsystem::RespawnAtCheckpoint(AAegisPlayerCharacter* Player)
{
	if (!Player || !HasCheckpoint()) { return false; }
	if (CheckpointState) { Apply(CheckpointState, Player); }
	Player->ReviveAt(CheckpointTransform);
	UE_LOG(LogAegisGameplay, Log, TEXT("[Save] Respawn at %s"), *CurrentCheckpoint.ToString());
	return true;
}

bool UAegisSaveSubsystem::MarkBossIntroSeen(FName BossId)
{
	bool bAlready = false;
	SeenBossIntros.Add(FName(*(CurrentMap().ToString() + TEXT(":") + BossId.ToString())), &bAlready);
	return bAlready;
}

void UAegisSaveSubsystem::NewGame()
{
	CurrentCheckpoint = NAME_None;
	CheckpointState = nullptr;
	CarryOver = nullptr;
	PendingRestore = nullptr;
	LevelStartState = nullptr;
	Deaths = 0;
	SeenBossIntros.Reset();
	if (UAegisModSubsystem* M = UAegisModSubsystem::Get(this)) { M->ResetMods(); }
	if (UAegisEconomySubsystem* E = UAegisEconomySubsystem::Get(this)) { E->ResetEconomy(); }
}
