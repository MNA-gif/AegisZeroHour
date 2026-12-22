// GDD §4.7 Dynamic loot algorithm

#include "Loot/AegisLootSubsystem.h"
#include "Data/AegisDifficultySubsystem.h"
#include "Loot/AegisPickup.h"
#include "AegisGameplaySettings.h"
#include "AegisPlayerCharacter.h"
#include "AegisGameplay.h"
#include "Combat/AegisCombatEventsSubsystem.h"
#include "Data/AegisEnemyData.h"
#include "Weapons/AegisWeaponInventoryComponent.h"
#include "Components/CapsuleComponent.h"
#include "Engine/Engine.h"
#include "Engine/World.h"
#include "GameFramework/PlayerController.h"
#include "HAL/IConsoleManager.h"

bool UAegisLootSubsystem::bDebug = false;

static FAutoConsoleCommandWithWorldAndArgs GAegisLootDebugCommand(
	TEXT("aegis.Loot.Debug"),
	TEXT("aegis.Loot.Debug 0|1 - print every loot decision on screen and to the log. No argument toggles."),
	FConsoleCommandWithWorldAndArgsDelegate::CreateLambda([](const TArray<FString>& Args, UWorld* World)
	{
		UAegisLootSubsystem::bDebug = Args.Num() > 0 ? FCString::Atoi(*Args[0]) != 0 : !UAegisLootSubsystem::bDebug;
		UE_LOG(LogAegisGameplay, Log, TEXT("aegis.Loot.Debug %d"), UAegisLootSubsystem::bDebug ? 1 : 0);
	}),
	ECVF_Cheat);

static const TCHAR* AegisLootName(EAegisLootType Type)
{
	switch (Type)
	{
	case EAegisLootType::BioGelSmall:        return TEXT("BioGel(S)");
	case EAegisLootType::BioGelLarge:        return TEXT("BioGel(L)");
	case EAegisLootType::AmmoSmall:          return TEXT("Ammo(S)");
	case EAegisLootType::AmmoUniversal:      return TEXT("UniversalMag");
	case EAegisLootType::ArmorShard:         return TEXT("ArmorShard");
	case EAegisLootType::NanoFragment:       return TEXT("NanoFragment");
	case EAegisLootType::BioPolymerFragment: return TEXT("BioPolymerFragment");
	}
	return TEXT("?");
}

bool UAegisLootSubsystem::DoesSupportWorldType(const EWorldType::Type WorldType) const
{
	return WorldType == EWorldType::Game || WorldType == EWorldType::PIE;
}

void UAegisLootSubsystem::OnWorldBeginPlay(UWorld& InWorld)
{
	Super::OnWorldBeginPlay(InWorld);

	Stream.GenerateNewSeed();
	Tuning = GetDefault<UAegisGameplaySettings>()->LootTuning.LoadSynchronous();
	if (!Tuning)
	{
		UE_LOG(LogAegisGameplay, Warning, TEXT("Loot: no DA_LootTuning in Project Settings > Aegis Gameplay, enemies drop nothing."));
		return;
	}
	if (UAegisCombatEventsSubsystem* Events = InWorld.GetSubsystem<UAegisCombatEventsSubsystem>())
	{
		Events->OnEnemyKilled.AddDynamic(this, &UAegisLootSubsystem::HandleEnemyKilled);
	}
}

AAegisPlayerCharacter* UAegisLootSubsystem::GetPlayer() const
{
	const APlayerController* PC = GetWorld() ? GetWorld()->GetFirstPlayerController() : nullptr;
	return PC ? Cast<AAegisPlayerCharacter>(PC->GetPawn()) : nullptr;
}

FAegisLootContext UAegisLootSubsystem::MakeContext(AAegisEnemyBase* Enemy, EAegisKillType KillType) const
{
	FAegisLootContext Context;
	Context.KillType = KillType;
	if (Enemy && Enemy->GetEnemyData())
	{
		Context.Role = Enemy->GetEnemyData()->GetDirectorRole();   // an Elite rolls the Elite row
	}
	if (const AAegisPlayerCharacter* Player = GetPlayer())
	{
		Context.HealthPct = Player->GetMaxHealth() > 0.f ? Player->GetHealth() / Player->GetMaxHealth() : 1.f;
		Context.AmmoPct = Player->GetWeaponInventory() ? Player->GetWeaponInventory()->GetCurrentAmmoFraction() : 1.f;
	}
	Context.TimeSinceLastBioGel = static_cast<float>(GetWorld()->GetTimeSeconds() - LastBioGelDropTime);
	return Context;
}

TArray<EAegisLootType> UAegisLootSubsystem::EvaluateDrops(const FAegisLootContext& Context, TArray<FString>* OutLog)
{
	TArray<EAegisLootType> Drops;
	if (!Tuning)
	{
		return Drops;
	}
	auto Note = [OutLog](const FString& Line) { if (OutLog) { OutLog->Add(Line); } };
	auto Add = [&Drops](EAegisLootType Type, int32 Count) { for (int32 i = 0; i < Count; ++i) { Drops.Add(Type); } };

	const bool bGlory = Context.KillType == EAegisKillType::GloryKill;
	const float Multiplier = bGlory ? Tuning->GloryKillMultiplier : 1.f;

	// 1) Base drop by role.
	const FAegisLootBaseRow* Row = nullptr;
	if (Tuning->LootRules)
	{
		for (const TPair<FName, uint8*>& It : Tuning->LootRules->GetRowMap())
		{
			const FAegisLootBaseRow* Candidate = reinterpret_cast<const FAegisLootBaseRow*>(It.Value);
			if (Candidate && Context.Role.IsValid() && Context.Role.MatchesTag(Candidate->Role))
			{
				Row = Candidate;
				break;
			}
		}
	}
	if (Row)
	{
		if (Stream.FRand() < Row->AmmoSmallChance) { Add(EAegisLootType::AmmoSmall, 1); Note(TEXT("base: small ammo")); }
		if (Stream.FRand() < Row->BioGelSmallChance) { Add(EAegisLootType::BioGelSmall, 1); Note(TEXT("base: small Bio-Gel")); }
		if (Stream.FRand() < Row->ArmorShardChance) { Add(EAegisLootType::ArmorShard, 1); Note(TEXT("base: armor shard")); }
		if (Stream.FRand() < Row->BioFragmentChance) { Add(EAegisLootType::BioPolymerFragment, 1); Note(TEXT("base: Bio-Polymer fragment")); }
	}
	else
	{
		Note(FString::Printf(TEXT("base: no DT_LootRules row for %s"), *Context.Role.ToString()));
	}

	// 2) Need-based drops.
	const int32 NeedCount = FMath::CeilToInt(Tuning->NeedCount * Multiplier);
	// GDD §4.15: Valkyrie lowers the need thresholds to 25 %.
	const float NeedOverride = UAegisDifficultySubsystem::GetCurrentData(this)->LootNeedThresholdOverride;
	const float NeedHealthThreshold = NeedOverride > 0.f ? NeedOverride : Tuning->NeedHealthThreshold;
	const float NeedAmmoThreshold = NeedOverride > 0.f ? NeedOverride : Tuning->NeedAmmoThreshold;
	if (Context.HealthPct < NeedHealthThreshold)
	{
		const bool bHit = Stream.FRand() < Tuning->NeedChance;
		if (bHit) { Add(EAegisLootType::BioGelSmall, NeedCount); }
		Note(FString::Printf(TEXT("need: health %.0f%% < %.0f%% -> %s"), Context.HealthPct * 100.f, NeedHealthThreshold * 100.f,
			bHit ? *FString::Printf(TEXT("%d Bio-Gel"), NeedCount) : TEXT("roll missed")));
	}
	if (Context.AmmoPct < NeedAmmoThreshold)
	{
		const bool bHit = Stream.FRand() < Tuning->NeedChance;
		if (bHit) { Add(EAegisLootType::AmmoUniversal, NeedCount); }
		Note(FString::Printf(TEXT("need: ammo %.0f%% < %.0f%% -> %s"), Context.AmmoPct * 100.f, NeedAmmoThreshold * 100.f,
			bHit ? *FString::Printf(TEXT("%d universal mags"), NeedCount) : TEXT("roll missed")));
	}

	// 3) Glory kill / takedown.
	if (bGlory)
	{
		Add(EAegisLootType::ArmorShard, Tuning->GloryKillArmorShards);
		const bool bNano = Stream.FRand() < Tuning->GloryKillNanoChance;
		if (bNano) { Add(EAegisLootType::NanoFragment, 1); }
		Note(FString::Printf(TEXT("glory kill: %d armor shards%s"), Tuning->GloryKillArmorShards, bNano ? TEXT(" + Nano fragment") : TEXT("")));
	}
	else if (Context.KillType == EAegisKillType::StealthTakedown)
	{
		Add(EAegisLootType::ArmorShard, Tuning->TakedownArmorShards);
		Note(FString::Printf(TEXT("takedown: %d armor shard"), Tuning->TakedownArmorShards));
	}

	// 4) Pity: guaranteed Bio-Gel when critical.
	if (Context.HealthPct < Tuning->PityHealthThreshold && Context.TimeSinceLastBioGel > Tuning->PityCooldown)
	{
		Add(EAegisLootType::BioGelLarge, 1);
		Note(FString::Printf(TEXT("pity: health %.0f%%, %.1f s since last Bio-Gel -> 1 large Bio-Gel"), Context.HealthPct * 100.f, Context.TimeSinceLastBioGel));
	}
	return Drops;
}

void UAegisLootSubsystem::HandleEnemyKilled(AAegisEnemyBase* Enemy, AActor* Killer, EAegisKillType KillType, bool bHeadshot)
{
	if (!Tuning || !Enemy)
	{
		return;
	}

	TArray<FString> Log;
	const FAegisLootContext Context = MakeContext(Enemy, KillType);
	const TArray<EAegisLootType> Drops = EvaluateDrops(Context, bDebug ? &Log : nullptr);

	if (Drops.ContainsByPredicate([](EAegisLootType T) { return T == EAegisLootType::BioGelSmall || T == EAegisLootType::BioGelLarge; }))
	{
		LastBioGelDropTime = GetWorld()->GetTimeSeconds();
	}

	FVector Feet = Enemy->GetActorLocation();
	Feet.Z -= Enemy->GetCapsuleComponent()->GetScaledCapsuleHalfHeight();
	SpawnDrops(Drops, Feet);

	if (bDebug)
	{
		TArray<FString> Names;
		for (EAegisLootType T : Drops) { Names.Add(AegisLootName(T)); }
		const FString Line = FString::Printf(TEXT("Loot %s (%s): [%s] | %s"), *Enemy->GetName(), *UEnum::GetValueAsString(KillType),
			*FString::Join(Names, TEXT(", ")), *FString::Join(Log, TEXT("; ")));
		UE_LOG(LogAegisGameplay, Log, TEXT("%s"), *Line);
		if (GEngine)
		{
			GEngine->AddOnScreenDebugMessage(-1, 6.f, FColor::Cyan, Line);
		}
	}
}

TArray<AAegisPickup*> UAegisLootSubsystem::SpawnDrops(const TArray<EAegisLootType>& Drops, FVector Location)
{
	TArray<AAegisPickup*> Spawned;
	UWorld* World = GetWorld();
	if (!Tuning || !World)
	{
		return Spawned;
	}
	UClass* Class = Tuning->PickupClass ? Tuning->PickupClass.Get() : AAegisPickup::StaticClass();

	for (EAegisLootType Type : Drops)
	{
		// Step 5: scarcity cap, the oldest pickup makes room.
		Pickups.RemoveAll([](const TWeakObjectPtr<AAegisPickup>& P) { return !P.IsValid() || P->IsActorBeingDestroyed(); });
		while (Pickups.Num() >= Tuning->MaxPickupsOnGround && Pickups.Num() > 0)
		{
			if (AAegisPickup* Oldest = Pickups[0].Get())
			{
				Oldest->Destroy();
			}
			Pickups.RemoveAt(0);
		}

		// Spread around the body, resting on the floor.
		const FVector2D Offset = FVector2D(Stream.FRandRange(-1.f, 1.f), Stream.FRandRange(-1.f, 1.f)).GetSafeNormal() * Stream.FRandRange(0.3f, 1.f) * Tuning->ScatterRadius;
		FVector Spot = Location + FVector(Offset, 0.f);
		// The floor, not a body: in close combat the trace met the head of the player or of the enemy, and the item stayed up there.
		FHitResult Hit;
		FCollisionQueryParams Query(SCENE_QUERY_STAT(AegisLootFloor), false);
		for (int32 Try = 0; Try < 8 && World->LineTraceSingleByChannel(Hit, Spot + FVector(0, 0, 100.f), Spot - FVector(0, 0, 300.f), ECC_Visibility, Query); ++Try)
		{
			const UPrimitiveComponent* Comp = Hit.GetComponent();
			if (Hit.GetActor() && (Hit.GetActor()->IsA<APawn>() || Hit.GetActor()->IsA<AAegisPickup>() || (Comp && Comp->IsAnySimulatingPhysics())))
			{
				Query.AddIgnoredActor(Hit.GetActor());
				continue;
			}
			Spot = Hit.ImpactPoint;
			break;
		}
		Spot.Z += Tuning->GetLook(Type).Mesh ? Tuning->HoverHeight : Tuning->GetLook(Type).Scale * 50.f + 5.f;

		FActorSpawnParameters Params;
		Params.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
		if (AAegisPickup* Pickup = World->SpawnActor<AAegisPickup>(Class, Spot, FRotator::ZeroRotator, Params))
		{
			Pickup->InitPickup(Type, Tuning);
			Pickups.Add(Pickup);
			Spawned.Add(Pickup);
		}
	}
	return Spawned;
}

int32 UAegisLootSubsystem::GetPickupCount() const
{
	int32 Count = 0;
	for (const TWeakObjectPtr<AAegisPickup>& P : Pickups)
	{
		Count += (P.IsValid() && !P->IsActorBeingDestroyed()) ? 1 : 0;
	}
	return Count;
}

void UAegisLootSubsystem::NotifyCollected(AAegisPickup* Pickup)
{
	if (bDebug && Pickup)
	{
		UE_LOG(LogAegisGameplay, Log, TEXT("Loot collected: %s"), AegisLootName(Pickup->GetLootType()));
	}
	OnLootCollected.Broadcast(Pickup ? Pickup->GetLootType() : EAegisLootType::BioGelSmall, Pickup);
}
