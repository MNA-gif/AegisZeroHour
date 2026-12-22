// GDD §4.8 Gore rule · blood + sparks (see AegisGoreSubsystem.h)

#include "Combat/AegisGoreSubsystem.h"
#include "Data/AegisGoreSettings.h"
#include "Components/InstancedStaticMeshComponent.h"
#include "Components/DecalComponent.h"
#include "Components/SceneComponent.h"
#include "Components/SkinnedMeshComponent.h"
#include "Engine/World.h"
#include "Engine/StaticMesh.h"
#include "Materials/MaterialInterface.h"
#include "GameFramework/Actor.h"
#include "CollisionQueryParams.h"
#include "AegisGameplay.h"
#include "GameFramework/PlayerController.h"
#include "Camera/PlayerCameraManager.h"
#include "Kismet/GameplayStatics.h"
#include "Sound/SoundBase.h"

UAegisGoreSubsystem* UAegisGoreSubsystem::Get(const UObject* WorldContext, const UAegisGoreSettings* InSettings)
{
	UWorld* World = WorldContext ? WorldContext->GetWorld() : nullptr;
	UAegisGoreSubsystem* Gore = World ? World->GetSubsystem<UAegisGoreSubsystem>() : nullptr;
	if (Gore && !Gore->Settings && InSettings)
	{
		Gore->Settings = InSettings;
	}
	return (Gore && Gore->Settings) ? Gore : nullptr;
}

bool UAegisGoreSubsystem::DoesSupportWorldType(const EWorldType::Type WorldType) const
{
	return WorldType == EWorldType::Game || WorldType == EWorldType::PIE;
}

TStatId UAegisGoreSubsystem::GetStatId() const
{
	RETURN_QUICK_DECLARE_CYCLE_STAT(UAegisGoreSubsystem, STATGROUP_Tickables);
}

void UAegisGoreSubsystem::Deinitialize()
{
	Drops.Reset();
	Streams.Reset();
	Pools.Reset();
	Super::Deinitialize();
}

void UAegisGoreSubsystem::EnsureHost()
{
	if (IsValid(Host) || !Settings || !GetWorld())
	{
		return;
	}
	if (Host)
	{
		// The host actor was destroyed under us (level cleanup): start over with fresh components.
		UE_LOG(LogAegisGameplay, Warning, TEXT("Gore host lost, rebuilding"));
	}
	Host = nullptr;
	Meshes.Reset();
	Splats.Reset();
	PoolDecals.Reset();
	Pools.Reset();
	InstanceCounts.Reset();
	NextSplatIndex = 0;
	NextPoolIndex = 0;
	FActorSpawnParameters Params;
	Params.ObjectFlags |= RF_Transient;
	Params.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
	Host = GetWorld()->SpawnActor<AActor>(AActor::StaticClass(), FTransform::Identity, Params);
	if (!Host)
	{
		return;
	}
	USceneComponent* Root = NewObject<USceneComponent>(Host, TEXT("GoreRoot"));
	Host->SetRootComponent(Root);
	Root->RegisterComponent();
	UMaterialInterface* Mats[KindCount] = { Settings->BloodMaterial, Settings->SparkMaterial, Settings->MistMaterial };
	for (int32 K = 0; K < KindCount; ++K)
	{
		UInstancedStaticMeshComponent* Ism = NewObject<UInstancedStaticMeshComponent>(Host);
		Ism->SetStaticMesh(Settings->DropletMesh);
		if (Mats[K])
		{
			Ism->SetMaterial(0, Mats[K]);
		}
		Ism->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		Ism->SetCastShadow(false);
		Ism->SetMobility(EComponentMobility::Movable);
		Ism->NumCustomDataFloats = 1;   // fade (mist opacity, droplet wetness)
		Ism->SetupAttachment(Root);
		Ism->SetAbsolute(true, true, true);
		Ism->RegisterComponent();
		Meshes.Add(Ism);
	}
	InstanceCounts.Init(0, KindCount);
}

void UAegisGoreSubsystem::AddDrop(const FVector& P, const FVector& V, float Size, float Life, uint8 Kind)
{
	if (Drops.Num() >= Settings->MaxDroplets)
	{
		Drops.RemoveAtSwap(FMath::RandRange(0, Drops.Num() - 1), 1, EAllowShrinking::No);
	}
	Drops.Add({ P, V, Size, 0.f, Life, Kind });
	++DropsSpawned;
	SparksSpawned += Kind == Spark ? 1 : 0;
}

void UAegisGoreSubsystem::SpawnBurst(FVector Location, FVector Dir, float Strength, float MachineShare)
{
	if (!Settings || Strength <= 0.f)
	{
		return;
	}
	EnsureHost();
	++Bursts;
	const UAegisGoreSettings& S = *Settings;
	Dir = Dir.IsNearlyZero() ? FVector::UpVector : Dir.GetSafeNormal();
	MachineShare = FMath::Clamp(MachineShare, 0.f, 1.f);
	const int32 Count = FMath::Max(1, FMath::RoundToInt(S.BurstDroplets * Strength));
	const float Cone = FMath::DegreesToRadians(S.BurstCone);
	for (int32 i = 0; i < Count; ++i)
	{
		const bool bBack = FMath::FRand() < S.BackSprayShare;
		const FVector Axis = bBack ? -Dir : Dir;
		FVector V = FMath::VRandCone(Axis, bBack ? Cone * 1.6f : Cone) * FMath::Lerp(S.BurstSpeedMin, S.BurstSpeedMax, FMath::Square(FMath::FRand()));
		if (bBack)
		{
			V *= 0.5f;
		}
		// Small drops fly fast and far, big ones are slow and heavy.
		const float SizeT = FMath::Pow(FMath::FRand(), 2.2f);
		const float Size = FMath::Lerp(S.DropletSizeMin, S.DropletSizeMax, SizeT) * FMath::Clamp(0.75f + 0.25f * Strength, 0.75f, 1.4f);
		V *= FMath::Lerp(1.15f, 0.6f, SizeT);
		uint8 Kind = Blood;
		float Life = S.DropletLife;
		if (FMath::FRand() < MachineShare * S.SparkShare)
		{
			Kind = Spark;
			V *= S.SparkSpeedScale;
			Life = S.SparkLife * FMath::FRandRange(0.6f, 1.2f);
		}
		AddDrop(Location + FMath::VRand() * 2.f, V, Kind == Spark ? Size * 0.35f : Size, Life, Kind);
	}
	const int32 Puffs = FMath::RoundToInt(S.MistPuffs * FMath::Min(Strength, 2.f));
	for (int32 i = 0; i < Puffs; ++i)
	{
		const uint8 Kind = Mist;
		AddDrop(Location + FMath::VRand() * 3.f, FMath::VRandCone(Dir, Cone * 1.5f) * FMath::FRandRange(40.f, 140.f),
			S.MistSize * FMath::FRandRange(0.6f, 1.2f) * FMath::Clamp(Strength, 0.6f, 1.6f), S.MistLife * FMath::FRandRange(0.8f, 1.3f), Kind);
	}
}

void UAegisGoreSubsystem::SpawnExitSplatter(FVector Location, FVector Dir, float Strength, float MachineShare, AActor* IgnoreActor)
{
	if (!Settings || Strength <= 0.f || Settings->ExitSplatterRange <= 0.f || FMath::FRand() > Settings->ExitSplatterChance)
	{
		return;
	}
	EnsureHost();
	UWorld* World = GetWorld();
	const UAegisGoreSettings& S = *Settings;
	const TArray<TObjectPtr<UMaterialInterface>>& Set = S.ExitSplats.Num() > 0 ? S.ExitSplats : S.BloodSplats;
	if (!World || Set.Num() == 0)
	{
		return;
	}
	Dir = Dir.IsNearlyZero() ? FVector::DownVector : Dir.GetSafeNormal();
	FCollisionQueryParams Params(SCENE_QUERY_STAT(AegisGoreExit), false, IgnoreActor);
	if (Host) { Params.AddIgnoredActor(Host); }
	for (int32 R = 0; R < S.ExitSplatterRays; ++R)
	{
		// The first ray goes straight on, the others spread and drop a little (heavy drops fall on the way).
		FVector RayDir = R == 0 ? Dir : FMath::VRandCone(Dir, FMath::DegreesToRadians(S.ExitSplatterCone));
		RayDir = (RayDir + FVector(0.f, 0.f, -0.12f * R)).GetSafeNormal();
		FHitResult Hit;
		if (!World->LineTraceSingleByChannel(Hit, Location + RayDir * 5.f, Location + RayDir * S.ExitSplatterRange, ECC_Visibility, Params)
			|| Cast<APawn>(Hit.GetActor()))
		{
			continue;
		}
		UDecalComponent* Decal = NextSplat();
		if (!Decal)
		{
			return;
		}
		const FVector N = Hit.ImpactNormal;
		const bool bWall = FMath::Abs(N.Z) < 0.5f;
		FVector Along = FVector::VectorPlaneProject(RayDir, N);
		if (bWall)
		{
			Along = (Along.GetSafeNormal() + FVector::DownVector * 0.8f);   // spatter runs down a wall
		}
		Along = Along.IsNearlyZero() ? FMath::VRand() : Along.GetSafeNormal();
		// Nearer surfaces get the bigger, denser splatter.
		const float Near = 1.f - FMath::Clamp(Hit.Distance / S.ExitSplatterRange, 0.f, 1.f);
		const float Size = FMath::Min(S.ExitSplatterSize * Strength * FMath::Lerp(0.6f, 1.2f, Near) * (R == 0 ? 1.f : 0.6f), S.ExitSplatterSizeMax);
		Decal->SetDecalMaterial(Set[FMath::RandRange(0, Set.Num() - 1)]);
		Decal->SetWorldLocationAndRotation(Hit.ImpactPoint, FRotationMatrix::MakeFromXZ(-N, Along).ToQuat());
		Decal->DecalSize = FVector(8.f, Size * 0.5f, Size * 0.5f * (bWall ? S.WallStretch : 1.25f));
		// On a wall the runs creep down; on a floor there is nothing to run.
		const FLinearColor Look = StainLook(bWall ? 0.03f : 0.5f);
		Decal->SetDecalColor(Look);
		if (bWall) { Pools.Add({ Decal, 0.f, S.RunTime * FMath::FRandRange(0.7f, 1.3f), Look }); }
		Decal->SetFadeOut(S.SplatLife, S.SplatFade, false);
		Decal->SetVisibility(true);
		Decal->MarkRenderStateDirty();
		++ExitSplatters;
	}
}

void UAegisGoreSubsystem::SpawnSparks(FVector Location, FVector Dir, float Strength)
{
	if (!Settings || Strength <= 0.f)
	{
		return;
	}
	EnsureHost();
	++Bursts;
	const UAegisGoreSettings& S = *Settings;
	Dir = Dir.IsNearlyZero() ? FVector::UpVector : Dir.GetSafeNormal();
	const int32 Count = FMath::Max(1, FMath::RoundToInt(S.BurstDroplets * S.SparkShare * Strength));
	for (int32 i = 0; i < Count; ++i)
	{
		const FVector V = FMath::VRandCone(Dir, FMath::DegreesToRadians(S.BurstCone * 1.4f)) * FMath::Lerp(S.BurstSpeedMin, S.BurstSpeedMax, FMath::FRand()) * S.SparkSpeedScale;
		AddDrop(Location, V, FMath::Lerp(S.DropletSizeMin, S.DropletSizeMax, FMath::FRand()) * 0.35f, S.SparkLife * FMath::FRandRange(0.6f, 1.2f), Spark);
	}
}

void UAegisGoreSubsystem::StartStream(USceneComponent* Comp, FName Bone, const FVector& Dir, bool bWorldDir, float Duration, float Strength, float MachineShare)
{
	if (!Settings || !Comp)
	{
		return;
	}
	const float D = Duration > 0.f ? Duration : Settings->StreamDuration;
	Streams.Add({ Comp, Bone, Dir.GetSafeNormal(), bWorldDir, D, D, 0.f, Strength, MachineShare });
	if (Settings->SpurtSound && Strength >= Settings->SpurtMinStrength)
	{
		// Attached: the sound stays on the falling body.
		UGameplayStatics::SpawnSoundAttached(Settings->SpurtSound, Comp, Bone);
		++SpurtSounds;
	}
}

void UAegisGoreSubsystem::PlayFleshHit(FVector Location, float Strength)
{
	const double Now = GetWorld() ? GetWorld()->GetRealTimeSeconds() : 0.0;
	if (!Settings || !Settings->FleshHitSound || (LastFleshHit >= 0.0 && Now - LastFleshHit < Settings->FleshHitInterval))
	{
		return;
	}
	LastFleshHit = Now;
	++FleshHitSounds;
	UGameplayStatics::PlaySoundAtLocation(this, Settings->FleshHitSound, Location, FMath::Clamp(0.7f + 0.3f * Strength, 0.7f, 1.2f));
}

bool UAegisGoreSubsystem::SpawnPool(FVector Location, float Scale)
{
	UMaterialInterface* Mat = Settings && Settings->BloodPools.Num() > 0 ? Settings->BloodPools[FMath::RandRange(0, Settings->BloodPools.Num() - 1)].Get() : nullptr;
	if (!Mat)
	{
		return false;
	}
	EnsureHost();
	// Find the floor under the body.
	FHitResult Hit;
	FCollisionObjectQueryParams Obj;
	Obj.AddObjectTypesToQuery(ECC_WorldStatic);
	Obj.AddObjectTypesToQuery(ECC_WorldDynamic);
	if (!GetWorld()->LineTraceSingleByObjectType(Hit, Location + FVector(0.f, 0.f, 30.f), Location - FVector(0.f, 0.f, 250.f), Obj))
	{
		return false;
	}
	if (!Host)
	{
		return false;
	}
	UDecalComponent* Decal = nullptr;
	if (PoolDecals.Num() < Settings->MaxPools)
	{
		Decal = NewDecal();
		PoolDecals.Add(Decal);
	}
	else
	{
		TObjectPtr<UDecalComponent>& Slot = PoolDecals[NextPoolIndex];
		NextPoolIndex = (NextPoolIndex + 1) % PoolDecals.Num();
		if (!IsValid(Slot))
		{
			Slot = NewDecal();
		}
		Decal = Slot;
		StopSpreading(Decal);
	}
	if (!Decal)
	{
		return false;
	}
	// Pools lie under the splats that land later.
	Decal->SortOrder = -1;
	Decal->SetDecalMaterial(Mat);
	Decal->SetWorldLocationAndRotation(Hit.ImpactPoint, FRotationMatrix::MakeFromXZ(-Hit.ImpactNormal, FVector(FMath::FRandRange(-1.f, 1.f), FMath::FRandRange(-1.f, 1.f), 0.1f)).ToQuat());
	const float Half = 0.5f * Settings->PoolSize * FMath::Max(0.3f, Scale);
	Decal->DecalSize = FVector(10.f, Half, Half);
	FLinearColor Look = StainLook(0.04f);
	Look.G = 1.f;   // a puddle is fresh and deep
	Decal->SetDecalColor(Look);
	Decal->SetFadeOut(Settings->SplatLife * 1.5f, Settings->SplatFade, false);
	Decal->SetVisibility(true);
	Decal->MarkRenderStateDirty();
	Pools.Add({ Decal, 0.f, Settings->PoolGrowTime, Look });
	return true;
}

FLinearColor UAegisGoreSubsystem::StainLook(float Spread)
{
	return FLinearColor(Spread, 1.f - 0.45f * FMath::Square(FMath::FRand()), FMath::FRandRange(0.75f, 1.f), 1.f);
}

void UAegisGoreSubsystem::StopSpreading(const UDecalComponent* Decal)
{
	Pools.RemoveAll([Decal](const FPool& P) { return P.Decal.Get() == Decal; });
}

UDecalComponent* UAegisGoreSubsystem::NewDecal()
{
	UDecalComponent* Decal = NewObject<UDecalComponent>(Host);
	Decal->SetupAttachment(Host->GetRootComponent());
	Decal->SetAbsolute(true, true, true);
	Decal->SetFadeScreenSize(0.0005f);
	Decal->RegisterComponent();
	return Decal;
}

UDecalComponent* UAegisGoreSubsystem::NextSplat()
{
	EnsureHost();
	if (!Host || !Settings)
	{
		return nullptr;
	}
	UDecalComponent* Decal = nullptr;
	if (Splats.Num() < Settings->MaxSplats)
	{
		Decal = NewDecal();
		Splats.Add(Decal);
	}
	else
	{
		TObjectPtr<UDecalComponent>& Slot = Splats[NextSplatIndex];
		NextSplatIndex = (NextSplatIndex + 1) % Splats.Num();
		if (!IsValid(Slot))
		{
			Slot = NewDecal();
		}
		Decal = Slot;
		StopSpreading(Decal);
	}
	Decal->SortOrder = SplatsMade % 64;
	++SplatsMade;
	return Decal;
}

void UAegisGoreSubsystem::Splat(const FHitResult& Hit, const FVector& Velocity, float Size, uint8 Kind)
{
	const float S = FMath::Clamp(Size * Settings->SplatPerDropletSize * FMath::FRandRange(0.7f, 1.3f), Settings->SplatSizeMin, Settings->SplatSizeMax);
	const TArray<TObjectPtr<UMaterialInterface>>& Set = S < Settings->DropStainSize && Settings->DropStains.Num() > 0 ? Settings->DropStains : Settings->BloodSplats;
	if (Set.Num() == 0 || FMath::FRand() > Settings->SplatChance * FMath::Min(1.f, 1.6f * Size / Settings->DropletSizeMax))
	{
		return;
	}
	UDecalComponent* Decal = NextSplat();
	if (!Decal)
	{
		return;
	}
	const FVector N = Hit.ImpactNormal;
	const bool bWall = FMath::Abs(N.Z) < 0.5f;
	// Decal X projects into the surface; Z (height) runs along the impact (floors) or down the wall (drip).
	FVector Along = bWall ? FVector::DownVector : FVector::VectorPlaneProject(Velocity, N);
	if (Along.IsNearlyZero())
	{
		Along = FMath::VRand();
	}
	const float Speed = Velocity.Size();
	const float Stretch = bWall ? Settings->WallStretch : FMath::Clamp(1.f + Speed / 1500.f, 1.f, 1.6f);
	Decal->SetDecalMaterial(Set[FMath::RandRange(0, Set.Num() - 1)]);
	Decal->SetWorldLocationAndRotation(Hit.ImpactPoint, FRotationMatrix::MakeFromXZ(-N, Along).ToQuat());
	// X depth, Y width, Z length (half sizes).
	Decal->DecalSize = FVector(6.f, S * 0.5f, S * 0.5f * Stretch);
	Decal->SetDecalColor(StainLook(1.f));
	Decal->SetFadeOut(Settings->SplatLife, Settings->SplatFade, false);
	Decal->SetVisibility(true);
	Decal->MarkRenderStateDirty();

	const double Now = GetWorld()->GetRealTimeSeconds();
	if (Settings->SplatSound && (LastSplatSound < 0.0 || Now - LastSplatSound >= Settings->SplatSoundInterval))
	{
		const APlayerCameraManager* Cam = UGameplayStatics::GetPlayerCameraManager(this, 0);
		if (Cam && FVector::DistSquared(Cam->GetCameraLocation(), Hit.ImpactPoint) < FMath::Square(Settings->SplatSoundRange))
		{
			LastSplatSound = Now;
			++SplatSounds;
			UGameplayStatics::PlaySoundAtLocation(this, Settings->SplatSound, Hit.ImpactPoint, FMath::GetMappedRangeValueClamped(
				FVector2D(Settings->SplatSizeMin, Settings->SplatSizeMax), FVector2D(0.55f, 1.f), S));
		}
	}
}

void UAegisGoreSubsystem::Tick(float DeltaTime)
{
	Super::Tick(DeltaTime);
	if (!Settings || !GetWorld() || DeltaTime <= 0.f)
	{
		return;
	}
	const UAegisGoreSettings& S = *Settings;

	// Streams: pulsing spurts from the wound.
	for (int32 i = Streams.Num() - 1; i >= 0; --i)
	{
		FStream& St = Streams[i];
		USceneComponent* Comp = St.Comp.Get();
		St.Left -= DeltaTime;
		if (!Comp || St.Left <= 0.f)
		{
			Streams.RemoveAtSwap(i, 1, EAllowShrinking::No);
			continue;
		}
		St.Acc += DeltaTime;
		if (St.Acc < S.StreamInterval)
		{
			continue;
		}
		St.Acc = 0.f;
		const USkinnedMeshComponent* Skin = Cast<USkinnedMeshComponent>(Comp);
		const bool bBone = Skin && St.Bone != NAME_None && Skin->GetBoneIndex(St.Bone) != INDEX_NONE;
		const FTransform T = bBone ? Skin->GetSocketTransform(St.Bone, RTS_World) : Comp->GetComponentTransform();
		const FVector Dir = St.bWorldDir ? St.Dir : T.TransformVectorNoScale(St.Dir);
		const float Fade = St.Left / St.Total;
		const float Pulse = 0.35f + 0.65f * FMath::Square(FMath::Max(0.f, FMath::Sin((St.Total - St.Left) * S.StreamPulseRate * 2.f * PI)));
		const int32 N = FMath::Max(1, FMath::RoundToInt(S.StreamDroplets * Pulse * St.Strength));
		for (int32 k = 0; k < N; ++k)
		{
			const uint8 Kind = FMath::FRand() < St.Cyber * S.SparkShare * 0.4f ? Spark : Blood;
			const FVector V = FMath::VRandCone(Dir, FMath::DegreesToRadians(12.f)) * S.StreamSpeed * Pulse * FMath::FRandRange(0.6f, 1.15f) * (0.4f + 0.6f * Fade);
			AddDrop(T.GetLocation(), V + Comp->GetComponentVelocity(), FMath::FRandRange(S.DropletSizeMin, S.DropletSizeMax * 0.8f), S.DropletLife, Kind);
		}
	}

	// Droplets: ballistic + drag, one trace per frame against the world (bodies are not hit).
	FCollisionObjectQueryParams Obj;
	Obj.AddObjectTypesToQuery(ECC_WorldStatic);
	Obj.AddObjectTypesToQuery(ECC_WorldDynamic);
	FCollisionQueryParams Q(SCENE_QUERY_STAT(AegisGore), false);
	const float DragK = FMath::Max(0.f, 1.f - S.Drag * DeltaTime);
	// Droplets never fly through the player's eye (a 1 cm drop 3 cm from the lens fills the screen): they end there.
	FVector Eye = FVector(1e9f);
	if (const APlayerController* PC = GetWorld()->GetFirstPlayerController())
	{
		if (PC->PlayerCameraManager)
		{
			Eye = PC->PlayerCameraManager->GetCameraLocation();
		}
	}
	const float EyeR2 = FMath::Square(S.EyeClearRadius);
	for (int32 i = Drops.Num() - 1; i >= 0; --i)
	{
		FDrop& D = Drops[i];
		D.Age += DeltaTime;
		if (D.Age >= D.Life)
		{
			Drops.RemoveAtSwap(i, 1, EAllowShrinking::No);
			continue;
		}
		if (FVector::DistSquared(D.P, Eye) < EyeR2)
		{
			Drops.RemoveAtSwap(i, 1, EAllowShrinking::No);
			continue;
		}
		if (D.Kind == Mist)
		{
			D.P += D.V * DeltaTime;
			D.V *= FMath::Max(0.f, 1.f - 6.f * DeltaTime);
			continue;
		}
		const FVector From = D.P;
		D.V.Z -= S.Gravity * (D.Kind == Spark ? 0.6f : 1.f) * DeltaTime;
		D.V *= DragK;
		D.P += D.V * DeltaTime;
		FHitResult Hit;
		if (GetWorld()->LineTraceSingleByObjectType(Hit, From, D.P, Obj, Q))
		{
			if (D.Kind != Spark)
			{
				Splat(Hit, D.V, D.Size, D.Kind);
			}
			Drops.RemoveAtSwap(i, 1, EAllowShrinking::No);
		}
	}

	// Pools grow (ease out).
	for (int32 i = Pools.Num() - 1; i >= 0; --i)
	{
		FPool& P = Pools[i];
		UDecalComponent* Decal = P.Decal.Get();
		P.Age += DeltaTime;
		if (!Decal || P.Age > P.Time)
		{
			if (Decal) { P.Look.R = 1.f; Decal->SetDecalColor(P.Look); }
			Pools.RemoveAtSwap(i, 1, EAllowShrinking::No);
			continue;
		}
		P.Look.R = FMath::Max(P.Look.R, 1.f - FMath::Square(1.f - P.Age / P.Time));
		Decal->SetDecalColor(P.Look);
	}

	if (Drops.Num() > 0)
	{
		EnsureHost();
	}
	Draw();
}

void UAegisGoreSubsystem::Draw()
{
	if (!IsValid(Host) || Meshes.Num() != KindCount || InstanceCounts.Num() != KindCount)
	{
		return;
	}
	for (UInstancedStaticMeshComponent* Ism : Meshes)
	{
		if (!IsValid(Ism))
		{
			return;
		}
	}
	const UAegisGoreSettings& S = *Settings;
	TArray<FTransform> Xf[KindCount];
	TArray<float> Fade[KindCount];
	for (const FDrop& D : Drops)
	{
		FVector Scale;
		FQuat Rot = FQuat::Identity;
		float F = 1.f;
		if (D.Kind == Mist)
		{
			const float A = D.Age / D.Life;
			Scale = FVector(D.Size * (0.5f + A) / 100.f);
			F = (1.f - A) * (1.f - A);
		}
		else
		{
			const float Speed = D.V.Size();
			const float Len = D.Size * (1.f + Speed * S.StretchPerSpeed * (D.Kind == Spark ? 3.f : 1.f));
			Scale = FVector(Len, D.Size, D.Size) / 100.f;
			Rot = Speed > 1.f ? FRotationMatrix::MakeFromX(D.V / Speed).ToQuat() : FQuat::Identity;
			F = 1.f - D.Age / D.Life;
		}
		Xf[D.Kind].Add(FTransform(Rot, D.P, Scale));
		Fade[D.Kind].Add(F);
	}
	for (int32 K = 0; K < KindCount; ++K)
	{
		UInstancedStaticMeshComponent* Ism = Meshes[K];
		const int32 Want = Xf[K].Num();
		int32& Have = InstanceCounts[K];
		// Parked instances (zero scale) stay allocated: the list only grows (no per-frame re-allocation, and clearing
		// instances left a stale full-size instance in the GPU scene once).
		if (Want == 0 && Have <= 0)
		{
			continue;
		}
		Have = FMath::Abs(Have);
		const FTransform Parked(FQuat::Identity, FVector::ZeroVector, FVector::ZeroVector);
		if (Want > Have)
		{
			TArray<FTransform> Extra;
			Extra.Init(Parked, Want - Have);
			Ism->AddInstances(Extra, false, true);
			Have = Want;
		}
		TArray<FTransform> All = MoveTemp(Xf[K]);
		All.Reserve(Have);
		while (All.Num() < Have)
		{
			All.Add(Parked);
		}
		for (int32 i = 0; i < Want; ++i)
		{
			Ism->SetCustomDataValue(i, 0, Fade[K][i], false);
		}
		Ism->BatchUpdateInstancesTransforms(0, All, /*bWorldSpace*/ true, /*bMarkRenderStateDirty*/ true, /*bTeleport*/ true);
		if (Want == 0)
		{
			// Everything parked: stop updating this kind until droplets come back (Have keeps the allocation).
			Have = -Have;
		}
	}
}
