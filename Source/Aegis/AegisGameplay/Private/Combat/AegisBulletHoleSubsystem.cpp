// GDD §19.4 Bullet holes with depth (see AegisBulletHoleSubsystem.h)

#include "Combat/AegisBulletHoleSubsystem.h"
#include "Environment/AegisShotFX.h"
#include "Combat/AegisGoreSubsystem.h"
#include "Components/DecalComponent.h"
#include "Components/PrimitiveComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Data/AegisBulletHoleSettings.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "GameFramework/Pawn.h"
#include "Materials/MaterialInterface.h"
#include "PhysicalMaterials/PhysicalMaterial.h"

UAegisBulletHoleSubsystem* UAegisBulletHoleSubsystem::Get(const UObject* WorldContext, const UAegisBulletHoleSettings* InSettings)
{
	UWorld* World = WorldContext ? WorldContext->GetWorld() : nullptr;
	UAegisBulletHoleSubsystem* Sub = World ? World->GetSubsystem<UAegisBulletHoleSubsystem>() : nullptr;
	if (Sub && !Sub->Settings && InSettings)
	{
		Sub->Settings = InSettings;
	}
	return Sub && Sub->Settings ? Sub : nullptr;
}

void UAegisBulletHoleSubsystem::OnWorldBeginPlay(UWorld& InWorld)
{
	Super::OnWorldBeginPlay(InWorld);
	AegisShotFX::Pool(&InWorld);
}

bool UAegisBulletHoleSubsystem::DoesSupportWorldType(const EWorldType::Type WorldType) const
{
	return WorldType == EWorldType::Game || WorldType == EWorldType::PIE;
}

TStatId UAegisBulletHoleSubsystem::GetStatId() const
{
	RETURN_QUICK_DECLARE_CYCLE_STAT(UAegisBulletHoleSubsystem, STATGROUP_Tickables);
}

const FAegisBulletHoleSet* UAegisBulletHoleSubsystem::FindSet(const FHitResult& Hit) const
{
	const EPhysicalSurface Surface = Hit.PhysMaterial.IsValid() ? Hit.PhysMaterial->SurfaceType.GetValue() : SurfaceType_Default;
	if (Surface != SurfaceType_Default)
	{
		for (const FAegisBulletHoleSet& Set : Settings->Sets)
		{
			if (Set.Surfaces.Contains(TEnumAsByte<EPhysicalSurface>(Surface))) { return &Set; }
		}
	}
	FString Names;
	if (UPrimitiveComponent* Comp = Hit.GetComponent())
	{
		int32 Section = 0;
		UMaterialInterface* Mat = Hit.FaceIndex >= 0 ? Comp->GetMaterialFromCollisionFaceIndex(Hit.FaceIndex, Section) : nullptr;
		Mat = Mat ? Mat : Comp->GetMaterial(0);
		Names = GetNameSafe(Mat);
		if (const UStaticMeshComponent* SMC = Cast<UStaticMeshComponent>(Comp)) { Names += TEXT(" ") + GetNameSafe(SMC->GetStaticMesh()); }
	}
	for (const FAegisBulletHoleSet& Set : Settings->Sets)
	{
		for (const FString& Word : Set.NameWords)
		{
			if (Names.Contains(Word, ESearchCase::CaseSensitive)) { return &Set; }   // "Device" is no ice
		}
	}
	return Settings->Sets.Num() > 0 ? &Settings->Sets[0] : nullptr;
}

FName UAegisBulletHoleSubsystem::SurfaceOf(const FHitResult& Hit) const
{
	static const FName Glass(TEXT("Glass"));
	if (Hit.PhysMaterial.IsValid() && Hit.PhysMaterial->SurfaceType == SurfaceType5) { return Glass; }
	const UPrimitiveComponent* Comp = Hit.GetComponent();
	if (Comp && GetNameSafe(Comp->GetMaterial(0)).Contains(TEXT("Glass"), ESearchCase::CaseSensitive)) { return Glass; }
	const FAegisBulletHoleSet* Set = Settings ? FindSet(Hit) : nullptr;
	return Set ? Set->Name : NAME_None;
}

bool UAegisBulletHoleSubsystem::AddHole(const FHitResult& Hit, const FVector& ShotDir, float Scale)
{
	UPrimitiveComponent* Comp = Hit.GetComponent();
	if (!Settings || !Comp || Cast<APawn>(Hit.GetActor()) || Comp->IsSimulatingPhysics() || !Comp->bReceivesDecals)
	{
		return false;
	}
	const FAegisBulletHoleSet* Set = FindSet(Hit);
	if (!Set)
	{
		return false;
	}
	LastSurface = Set->Name;
	const FVector N = Hit.ImpactNormal;
	if (Set->Sparks > 0.f)
	{
		if (UAegisGoreSubsystem* Gore = UAegisGoreSubsystem::Get(this, Settings->Gore))
		{
			Gore->SpawnSparks(Hit.ImpactPoint + N * 1.5f, (N + FMath::GetReflectionVector(ShotDir, N) * 0.7f).GetSafeNormal(), Set->Sparks * Scale);
		}
	}
	if (Set->Materials.Num() == 0)
	{
		return false;
	}
	if (!IsValid(Host))
	{
		Holes.Reset();
		Hot.Reset();
		OnMovers.Reset();
		Next = 0;
		FActorSpawnParameters Params;
		Params.ObjectFlags |= RF_Transient;
		Params.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
		Host = GetWorld()->SpawnActor<AActor>(AActor::StaticClass(), FTransform::Identity, Params);
		if (!Host) { return false; }
		USceneComponent* Root = NewObject<USceneComponent>(Host, TEXT("HoleRoot"));
		Host->SetRootComponent(Root);
		Root->RegisterComponent();
	}
	UDecalComponent* Decal = nullptr;
	if (Holes.Num() < Settings->MaxHoles)
	{
		Decal = NewObject<UDecalComponent>(Host);
		Decal->SetFadeScreenSize(0.0015f);
		Decal->RegisterComponent();
		Holes.Add(Decal);
	}
	else
	{
		Decal = Holes[Next];
		Next = (Next + 1) % Holes.Num();
		if (!IsValid(Decal)) { return false; }
		Hot.RemoveAll([Decal](const FHot& H) { return H.Decal.Get() == Decal; });
	}

	// A flat shot tears a longer mark along its way; a straight one is turned at random.
	const float Facing = FMath::Abs(static_cast<float>(FVector::DotProduct(ShotDir.GetSafeNormal(), N)));
	const float Long = FMath::Clamp(1.f / FMath::Max(Facing, 0.2f), 1.f, 1.7f);
	FVector Along = Long > 1.15f ? FVector::VectorPlaneProject(ShotDir, N) : FVector::VectorPlaneProject(FMath::VRand(), N);
	if (Set->bAlongGrain)
	{
		const FTransform& T = Comp->GetComponentTransform();
		const FVector Box = Comp->CalcBounds(FTransform(FQuat::Identity, FVector::ZeroVector, T.GetScale3D())).BoxExtent;
		const EAxis::Type Axis = Box.X >= Box.Y && Box.X >= Box.Z ? EAxis::X : (Box.Y >= Box.Z ? EAxis::Y : EAxis::Z);
		Along = FVector::VectorPlaneProject(T.GetUnitAxis(Axis), N);
	}
	Along = Along.SizeSquared() < 0.01 ? FVector::VectorPlaneProject(FMath::Abs(N.Z) < 0.9 ? FVector::UpVector : FVector::ForwardVector, N) : Along;
	Along = Along.GetSafeNormal();
	const float Size = FMath::FRandRange(Set->SizeMin, Set->SizeMax) * Scale;

	const bool bMover = Comp->Mobility == EComponentMobility::Movable;
	Decal->DetachFromComponent(FDetachmentTransformRules::KeepWorldTransform);
	OnMovers.Remove(Decal);
	Decal->SetWorldScale3D(FVector::OneVector);
	Decal->SetWorldLocationAndRotation(Hit.ImpactPoint, FRotationMatrix::MakeFromXZ(-N, Along).ToQuat());
	Decal->DecalSize = FVector(5.f, Size * 0.5f, Size * 0.5f * (Set->bAlongGrain ? 1.f : FMath::Sqrt(Long)));
	Decal->SetDecalMaterial(Set->Materials[FMath::RandRange(0, Set->Materials.Num() - 1)]);
	Decal->SortOrder = 70 + Made % 64;
	// The material ray-marches in the frame of the decal: its pattern axis travels in the decal colour, alpha = heat.
	const FLinearColor Axis(0.5f + 0.5f * Along.X, 0.5f + 0.5f * Along.Y, 0.5f + 0.5f * Along.Z, Set->HeatTime > 0.f ? 1.f : 0.f);
	Decal->SetDecalColor(Axis);
	Decal->SetFadeOut(Settings->Life, Settings->Fade, false);
	Decal->SetVisibility(true);
	if (bMover)
	{
		Decal->AttachToComponent(Comp, FAttachmentTransformRules::KeepWorldTransform);
		OnMovers.Add(Decal);
	}
	Decal->MarkRenderStateDirty();
	if (Set->HeatTime > 0.f)
	{
		Hot.Add({ Decal, Axis, Set->HeatTime, Set->HeatTime });
	}
	++Made;
	return true;
}

void UAegisBulletHoleSubsystem::Tick(float DeltaTime)
{
	Super::Tick(DeltaTime);
	for (int32 i = Hot.Num() - 1; i >= 0; --i)
	{
		FHot& H = Hot[i];
		H.Left -= DeltaTime;
		if (UDecalComponent* Decal = H.Decal.Get())
		{
			H.Axis.A = FMath::Square(FMath::Max(0.f, H.Left / H.Total));
			Decal->SetDecalColor(H.Axis);
		}
		if (H.Left <= 0.f || !H.Decal.IsValid())
		{
			Hot.RemoveAtSwap(i, 1, EAllowShrinking::No);
		}
	}
	// The crate it was in is gone: so is the hole.
	for (auto It = OnMovers.CreateIterator(); It; ++It)
	{
		UDecalComponent* Decal = It->Get();
		const UPrimitiveComponent* Parent = Decal ? Cast<UPrimitiveComponent>(Decal->GetAttachParent()) : nullptr;
		if (!Parent || !Parent->IsVisible() || !Parent->IsCollisionEnabled())
		{
			if (Decal) { Decal->SetVisibility(false); }
			It.RemoveCurrent();
		}
	}
}
