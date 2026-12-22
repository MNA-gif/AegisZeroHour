// GDD §6.2 Kodiak shock grenade / ARC-9 singularity · AAegisAltProjectile

#include "Weapons/AegisAltProjectile.h"
#include "Environment/AegisBreakableProp.h"
#include "Data/AegisWeaponData.h"
#include "Enemies/AegisEnemyBase.h"
#include "GAS/AegisDamageLibrary.h"
#include "AegisPlayerCharacter.h"
#include "AegisGameplay.h"
#include "Components/SphereComponent.h"
#include "Engine/OverlapResult.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "EngineUtils.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/ProjectileMovementComponent.h"
#include "Kismet/GameplayStatics.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "NiagaraFunctionLibrary.h"
#include "NiagaraSystem.h"
#include "PhysicsEngine/BodyInstance.h"
#include "UObject/ConstructorHelpers.h"

AAegisAltProjectile::AAegisAltProjectile()
{
	PrimaryActorTick.bCanEverTick = true;
	Collision = CreateDefaultSubobject<USphereComponent>(TEXT("Collision"));
	Collision->InitSphereRadius(10.f);
	Collision->SetCollisionProfileName(TEXT("BlockAllDynamic"));
	Collision->SetNotifyRigidBodyCollision(true);
	RootComponent = Collision;
	Mesh = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Mesh"));
	Mesh->SetupAttachment(Collision);
	Mesh->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Mesh->SetCastShadow(false);
	static ConstructorHelpers::FObjectFinder<UStaticMesh> Sphere(TEXT("/Engine/BasicShapes/Sphere.Sphere"));
	if (Sphere.Succeeded())
	{
		Mesh->SetStaticMesh(Sphere.Object);
	}
	Movement = CreateDefaultSubobject<UProjectileMovementComponent>(TEXT("Movement"));
	Movement->bShouldBounce = false;
	Movement->InitialSpeed = 0.f;
}

void AAegisAltProjectile::Init(AActor* InShooter, EAegisAltProjectileKind InKind, const UAegisWeaponData* InData, float InPullRadius, float InPullDuration, const FVector& Velocity)
{
	Shooter = InShooter;
	Kind = InKind;
	Data = InData;
	PullRadius = InPullRadius;
	PullDuration = InPullDuration;
	Collision->IgnoreActorWhenMoving(InShooter, true);
	Collision->OnComponentHit.AddDynamic(this, &AAegisAltProjectile::HandleHit);
	Movement->Velocity = Velocity;
	const bool bSingularity = Kind == EAegisAltProjectileKind::Singularity;
	Movement->ProjectileGravityScale = bSingularity ? 0.f : 1.f;
	Mesh->SetRelativeScale3D(FVector(bSingularity ? 0.5f : 0.22f));
	if (UMaterialInterface* Base = LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/Aegis/Materials/M_Graybox.M_Graybox")))
	{
		UMaterialInstanceDynamic* M = UMaterialInstanceDynamic::Create(Base, this);
		M->SetVectorParameterValue(TEXT("Color"), bSingularity ? FLinearColor(0.2f, 0.05f, 0.5f) : FLinearColor(1.f, 0.6f, 0.1f));
		M->SetScalarParameterValue(TEXT("Glow"), bSingularity ? 6.f : 4.f);
		Mesh->SetMaterial(0, M);
	}
}

void AAegisAltProjectile::HandleHit(UPrimitiveComponent* /*HitComp*/, AActor* Other, UPrimitiveComponent* /*OtherComp*/, FVector /*NormalImpulse*/, const FHitResult& /*Hit*/)
{
	if (bExploded || !Data)
	{
		return;
	}
	if (Kind == EAegisAltProjectileKind::ShockGrenade)
	{
		Explode();
	}
	else if (!bPulling)
	{
		StartPull();
	}
}

void AAegisAltProjectile::StartPull()
{
	bPulling = true;
	PullStart = Age;
	Movement->StopMovementImmediately();
	Movement->Deactivate();
	Collision->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Mesh->SetRelativeScale3D(FVector(0.9f));
}

void AAegisAltProjectile::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	if (bExploded || !Data)
	{
		return;
	}
	Age += DeltaSeconds;
	if (Kind == EAegisAltProjectileKind::ShockGrenade)
	{
		if (Age >= Data->AltFuseTime) { Explode(); }
		return;
	}
	// Singularity: short flight, then it stops and pulls.
	if (!bPulling)
	{
		if (Age >= Data->AltFuseTime) { StartPull(); }
		return;
	}
	const FVector Centre = GetActorLocation();
	for (TActorIterator<AAegisEnemyBase> It(GetWorld()); It; ++It)
	{
		AAegisEnemyBase* Enemy = *It;
		if (Enemy->IsDead()) { continue; }
		const FVector To = Centre - Enemy->GetActorLocation();
		const float Dist = To.Size();
		if (Dist > PullRadius || Dist < 60.f) { continue; }
		// Drag them toward the centre; faster near the middle.
		const float Speed = FMath::Lerp(500.f, 1500.f, 1.f - Dist / PullRadius);
		if (UCharacterMovementComponent* Move = Enemy->GetCharacterMovement())
		{
			Move->Velocity = To.GetSafeNormal() * Speed;
			Move->SetMovementMode(MOVE_Falling);
		}
	}
	// Physics objects too.
	TArray<FOverlapResult> Overlaps;
	GetWorld()->OverlapMultiByObjectType(Overlaps, Centre, FQuat::Identity, FCollisionObjectQueryParams(ECC_PhysicsBody), FCollisionShape::MakeSphere(PullRadius));
	for (const FOverlapResult& O : Overlaps)
	{
		if (UPrimitiveComponent* C = O.GetComponent(); C && C->IsSimulatingPhysics())
		{
			C->AddForce((Centre - C->GetComponentLocation()).GetSafeNormal() * 60000.f * C->GetMass() * 0.01f);
		}
	}
	if (Age - PullStart >= PullDuration)
	{
		Explode();
	}
}

void AAegisAltProjectile::Explode()
{
	if (bExploded || !Data)
	{
		return;
	}
	bExploded = true;
	const FVector Centre = GetActorLocation();
	const float Radius = Kind == EAegisAltProjectileKind::Singularity ? Data->AltRadius : Data->AltRadius;
	AActor* Source = Shooter.Get();
	AAegisBreakableProp::DamageInRadius(this, Centre, Radius, Data->AltDamage);
	for (TActorIterator<AAegisEnemyBase> It(GetWorld()); It; ++It)
	{
		AAegisEnemyBase* Enemy = *It;
		if (Enemy->IsDead()) { continue; }
		const FVector To = Enemy->GetActorLocation() - Centre;
		const float Dist = To.Size();
		if (Dist > Radius) { continue; }
		const float Alpha = 1.f - Dist / FMath::Max(Radius, 1.f);
		const float Damage = Data->AltDamage * FMath::Lerp(0.4f, 1.f, Alpha);
		UAegisDamageLibrary::ApplyDamage(Source, Enemy, Damage, Data->DamageType, nullptr, false);
		if (!Enemy->IsDead())
		{
			Enemy->ApplyStagger(0.6f);
			FVector Dir = To.GetSafeNormal();
			Dir.Z = FMath::Max(Dir.Z, 0.25f);
			if (UCharacterMovementComponent* Move = Enemy->GetCharacterMovement())
			{
				Move->AddImpulse(Dir.GetSafeNormal() * Data->AltKnockback * FMath::Lerp(0.5f, 1.f, Alpha), /*bVelChange*/ true);
			}
		}
	}
	// Physics objects get a push.
	TArray<FOverlapResult> Overlaps;
	GetWorld()->OverlapMultiByObjectType(Overlaps, Centre, FQuat::Identity, FCollisionObjectQueryParams(ECC_PhysicsBody), FCollisionShape::MakeSphere(Radius));
	for (const FOverlapResult& O : Overlaps)
	{
		if (UPrimitiveComponent* C = O.GetComponent(); C && C->IsSimulatingPhysics())
		{
			if (AAegisEnemyBase* Corpse = Cast<AAegisEnemyBase>(C->GetOwner())) { Corpse->OnCorpsePushed(); }
			C->AddRadialImpulse(Centre, Radius, 1200.f, ERadialImpulseFalloff::RIF_Linear, /*bVelChange*/ true);
		}
	}
	if (AAegisPlayerCharacter* Player = Cast<AAegisPlayerCharacter>(Source))
	{
		const float Near = FMath::Clamp(1.f - FVector::Dist(Player->GetActorLocation(), Centre) / 1500.f, 0.f, 1.f);
		Player->AddCameraShake(2.f * Near);
	}
	if (UNiagaraSystem* FX = LoadObject<UNiagaraSystem>(nullptr, TEXT("/Game/Effects/Particles/Explosion/NS_Grenade_Explosion.NS_Grenade_Explosion")))
	{
		UNiagaraFunctionLibrary::SpawnSystemAtLocation(this, FX, Centre, FRotator::ZeroRotator);
	}
	UE_LOG(LogAegisGameplay, Log, TEXT("[Weapon] %s exploded (radius %.0f, damage %.0f)"), Kind == EAegisAltProjectileKind::Singularity ? TEXT("Singularity") : TEXT("Shock grenade"), Radius, Data->AltDamage);
	OnExploded.Broadcast(this);
	SetLifeSpan(0.05f);
	SetActorHiddenInGame(true);
}
