// GDD §4.2 Movement system · AAegisBreakableProp

#include "Environment/AegisBreakableProp.h"
#include "Environment/AegisShotFX.h"
#include "AegisGameplay.h"
#include "Data/AegisBreakableData.h"
#include "Enemies/AegisGib.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "Kismet/GameplayStatics.h"
#include "NiagaraFunctionLibrary.h"

AAegisBreakableProp::AAegisBreakableProp()
{
	PrimaryActorTick.bCanEverTick = false;
	Mesh = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Mesh"));
	RootComponent = Mesh;
	Mesh->SetCollisionProfileName(TEXT("BlockAll"));
	Mesh->SetMobility(EComponentMobility::Movable);
	Tags.Add(TEXT("Breakable"));
}

void AAegisBreakableProp::OnConstruction(const FTransform& Transform)
{
	Super::OnConstruction(Transform);
	if (Data && Data->IntactMesh && !bBroken)
	{
		Mesh->SetStaticMesh(Data->IntactMesh);
	}
}

void AAegisBreakableProp::BeginPlay()
{
	Super::BeginPlay();
	Health = Data ? Data->Health : 1.f;
}

bool AAegisBreakableProp::ApplyBreakDamage(float Damage, FVector From, float Force)
{
	if (bBroken || Damage <= 0.f)
	{
		return false;
	}
	Health -= Damage;
	if (Health > 0.f)
	{
		if (Data && Data->HitFX)
		{
			const FVector At = Mesh->Bounds.Origin + (From - Mesh->Bounds.Origin).GetSafeNormal() * Mesh->Bounds.SphereRadius * 0.5f;
			if (AegisShotFX::Burst(GetWorld(), TEXT("PropHit"), At, From - At, 40.f) == 0)
			{
				UNiagaraFunctionLibrary::SpawnSystemAtLocation(this, Data->HitFX, At, (From - At).Rotation());
			}
		}
		return false;
	}
	Break(From, Force);
	return true;
}

void AAegisBreakableProp::HitByTrace(const FHitResult& Hit, float Damage, const FVector& Dir, bool bBarrelsOnly)
{
	if (AAegisBreakableProp* Seen = Cast<AAegisBreakableProp>(Hit.GetActor()); Seen && bBarrelsOnly) { Seen->TakeEnemyFire(Damage, Hit.ImpactPoint); }
	if (AAegisBreakableProp* Prop = Cast<AAegisBreakableProp>(Hit.GetActor()); Prop && (!bBarrelsOnly || Prop->ActorHasTag(TEXT("ExplosiveBarrel"))))
	{
		Prop->ApplyBreakDamage(Damage * (Prop->Data ? Prop->Data->BulletDamageScale : 1.f), FVector(Hit.ImpactPoint) - Dir * 60.f, 0.7f);
	}
}

void AAegisBreakableProp::DamageInRadius(const UObject* WorldContext, const FVector& Centre, float Radius, float Damage, bool bBarrelsOnly)
{
	UWorld* W = WorldContext ? WorldContext->GetWorld() : nullptr;
	if (!W || Radius <= 0.f) { return; }
	for (TActorIterator<AAegisBreakableProp> It(W); It; ++It)
	{
		const float Dist = FVector::Dist(It->Mesh->Bounds.Origin, Centre);
		if (bBarrelsOnly && FVector::Dist2D(It->Mesh->Bounds.Origin, Centre) <= Radius + It->Mesh->Bounds.BoxExtent.X) { It->TakeEnemyFire(Damage, Centre); }
		if (bBarrelsOnly && !It->ActorHasTag(TEXT("ExplosiveBarrel"))) { continue; }   // enemies must not waste the player's nitrogen tanks
		if (!It->IsBroken() && Dist <= Radius) { It->ApplyBreakDamage(Damage * FMath::Lerp(1.f, 0.4f, Dist / Radius), Centre, 1.4f); }
	}
}

void AAegisBreakableProp::Break(FVector From, float Force)
{
	if (bBroken)
	{
		return;
	}
	bBroken = true;
	Health = 0.f;
	const FVector Centre = Mesh->Bounds.Origin;
	Mesh->SetVisibility(false);
	Mesh->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Mesh->SetCanEverAffectNavigation(false);

	if (Data)
	{
		const float F = FMath::Clamp(Force, 0.2f, Data->MaxForce);
		const FTransform Xf = GetActorTransform();
		FActorSpawnParameters Params;
		Params.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
		for (UStaticMesh* PieceMesh : Data->Pieces)
		{
			if (!PieceMesh)
			{
				continue;
			}
			AAegisGib* Gib = GetWorld()->SpawnActor<AAegisGib>(AAegisGib::StaticClass(), Xf, Params);
			if (!Gib)
			{
				continue;
			}
			Gib->Tags.Add(TEXT("BreakPiece"));
			// Pieces fly away from the blow: from the blow point through the piece's own centre, plus up.
			const FVector PieceCentre = Xf.TransformPosition(PieceMesh->GetBounds().Origin);
			FVector Away = PieceCentre - From;
			Away.Z = FMath::Max(Away.Z, 0.f);
			Away = Away.GetSafeNormal();
			if (Away.IsNearlyZero())
			{
				Away = (PieceCentre - Centre).GetSafeNormal2D();
			}
			const FVector Vel = Away * Data->PieceSpeed * F * FMath::FRandRange(0.7f, 1.2f)
				+ FVector(0.f, 0.f, Data->PieceUpSpeed * F * FMath::FRandRange(0.5f, 1.f));
			const FVector Spin = FMath::VRand() * Data->PieceSpin * F;
			Gib->Launch(PieceMesh, GetActorScale3D(), Vel, Spin, Data->PieceLife * FMath::FRandRange(0.85f, 1.15f));
			++PiecesSpawned;
		}
		if (Data->BreakSound)
		{
			UGameplayStatics::PlaySoundAtLocation(this, Data->BreakSound, Centre, FMath::Clamp(0.7f + 0.2f * F, 0.7f, 1.3f));
		}
		if (Data->BreakFX)
		{
			if (AegisShotFX::Burst(GetWorld(), TEXT("PropBreak"), Centre, FVector::UpVector, FMath::Clamp(Mesh->Bounds.SphereRadius, 40.f, 160.f)) == 0)
			{
				UNiagaraFunctionLibrary::SpawnSystemAtLocation(this, Data->BreakFX, Centre, FRotator::ZeroRotator);
			}
		}
	}
	UE_LOG(LogAegisGameplay, Log, TEXT("%s broke (%d pieces, force %.2f)"), *GetName(), PiecesSpawned, Force);
	OnBroken.Broadcast(this);
}

void AAegisBreakableProp::Restore()
{
	bBroken = false;
	PiecesSpawned = 0;
	Health = Data ? Data->Health : 1.f;
	Mesh->SetVisibility(true);
	Mesh->SetCollisionEnabled(ECollisionEnabled::QueryAndPhysics);
	Mesh->SetCanEverAffectNavigation(true);
}

void AAegisBreakableProp::RestoreProgressState(int32 State)
{
	bBroken = true;
	Health = 0.f;
	Mesh->SetVisibility(false, true);
	Mesh->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Mesh->SetCanEverAffectNavigation(false);
}
