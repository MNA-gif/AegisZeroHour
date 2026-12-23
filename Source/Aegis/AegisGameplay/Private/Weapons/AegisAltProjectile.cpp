// GDD §6.2 Kodiak shock grenade / ARC-9 singularity · AAegisAltProjectile

#include "Weapons/AegisAltProjectile.h"
#include "Environment/AegisBreakableProp.h"
#include "Environment/AegisPuffFX.h"
#include "Environment/AegisShotFX.h"
#include "Data/AegisShotFXData.h"
#include "Components/PointLightComponent.h"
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
	Glow = CreateDefaultSubobject<UPointLightComponent>(TEXT("Glow"));
	Glow->SetupAttachment(Collision);
	Glow->SetIntensityUnits(ELightUnits::Candelas);
	Glow->SetIntensity(0.f);
	Glow->SetCastShadows(false);
	Glow->SetAttenuationRadius(500.f);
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
	const UAegisShotFXData* Look = AegisShotFX::Data();
	Glow->SetLightColor(bSingularity ? FLinearColor(0.45f, 0.25f, 1.f) : FLinearColor(0.35f, 0.75f, 1.f));
	Glow->SetIntensity(bSingularity ? 60.f : 12.f);
	if (UStaticMesh* Own = Look ? (bSingularity ? Look->SingularityMesh.Get() : Look->GrenadeMesh.Get()) : nullptr)
	{
		Mesh->SetStaticMesh(Own);
		Mesh->SetRelativeScale3D(FVector(bSingularity ? Look->SingularityFlightScale : 1.f));
	}
	else if (UMaterialInterface* Base = LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/Aegis/Materials/M_Graybox.M_Graybox")))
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
	const UAegisShotFXData* Look = AegisShotFX::Data();
	Mesh->SetRelativeScale3D(FVector(Look && Look->SingularityMesh ? Look->SingularityPullScale : 0.9f));
	AegisShotFX::Burst(GetWorld(), TEXT("SingularityOpen"), GetActorLocation(), FVector::UpVector, PullRadius * 0.4f);
}

void AAegisAltProjectile::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	if (bExploded || !Data)
	{
		return;
	}
	Age += DeltaSeconds;
	UpdateLook(DeltaSeconds);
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

void AAegisAltProjectile::UpdateLook(float DeltaSeconds)
{
	AAegisPuffFX* FX = AegisShotFX::Pool(GetWorld());
	if (!FX) { return; }
	const FVector At = GetActorLocation();
	NextTrail -= DeltaSeconds;
	NextArc -= DeltaSeconds;
	if (Kind == EAegisAltProjectileKind::ShockGrenade)
	{
		Mesh->AddLocalRotation(FRotator(-900.f * DeltaSeconds, 0.f, 260.f * DeltaSeconds));   // it tumbles
		if (NextTrail <= 0.f)
		{
			NextTrail = 0.022f;
			FAegisPuff P;
			P.P = At; P.V = FMath::VRand() * 14.f; P.Size0 = 7.f; P.Size1 = 34.f; P.Life = 0.7f; P.Drag = 2.f; P.Lift = 16.f; P.Opacity = 0.22f; P.Color = FLinearColor(0.45f, 0.5f, 0.55f);
			FX->Puff(P);
			FAegisGlow G;
			G.Kind = EAegisGlow::Soft; G.P = At; G.Size0 = 26.f; G.Size1 = 8.f; G.Life = 0.16f; G.Color = FLinearColor(0.7f, 2.2f, 4.5f);
			FX->Glow(G);
		}
		if (NextArc <= 0.f)
		{
			NextArc = 0.07f;
			FAegisGlow G;
			G.Kind = EAegisGlow::Arcs; G.Follow = RootComponent; G.Size0 = 26.f; G.Size1 = 44.f; G.Life = 0.09f; G.Color = FLinearColor(2.5f, 7.f, 14.f);
			FX->Glow(G);
		}
		return;
	}
	// Singularity: a black heart in a turning disc, everything around it falls in.
	const float Grow = bPulling ? FMath::Clamp(static_cast<float>(Age - PullStart) / 0.25f, 0.f, 1.f) : 0.f;
	const float R = Mesh->Bounds.SphereRadius;
	Glow->SetIntensity(FMath::Lerp(60.f, 420.f, Grow) * (0.85f + 0.15f * FMath::PerlinNoise1D(static_cast<float>(Age) * 11.f)));
	Glow->SetAttenuationRadius(FMath::Lerp(500.f, FMath::Max(700.f, PullRadius * 1.3f), Grow));
	if (NextTrail <= 0.f)
	{
		NextTrail = 0.05f;
		FAegisGlow G;
		G.Kind = EAegisGlow::Swirl; G.Follow = RootComponent; G.Axis = FVector(0.32f, -0.22f, 0.92f).GetSafeNormal();
		G.Size0 = R * 5.6f; G.Size1 = R * 5.2f; G.Life = 0.24f; G.Color = FLinearColor(3.4f, 1.5f, 8.f);
		FX->Glow(G);
		G.Kind = EAegisGlow::Soft; G.Axis = FVector::ZeroVector; G.Size0 = R * 5.f; G.Size1 = R * 4.4f; G.Color = FLinearColor(0.24f, 0.1f, 0.62f);
		FX->Glow(G);
		if (bPulling)
		{
			for (int32 i = 0; i < 5; ++i)
			{
				const FVector Off = FMath::VRand() * FMath::FRandRange(0.35f, 1.f) * PullRadius * 0.7f;
				const FVector Side = FVector::CrossProduct(Off, FVector::UpVector).GetSafeNormal() * Off.Size() * 0.35f;
				FX->Tracer(At + Off + Side, At + (Off + Side).GetSafeNormal() * R * 0.8f, Off.Size() * 3.4f, Off.Size() * 0.3f, 2.f, FLinearColor(3.2f, 1.6f, 7.f));
			}
			FAegisPuff P;
			const FVector Off = FVector(FMath::VRand().GetSafeNormal2D()) * PullRadius * FMath::FRandRange(0.4f, 0.7f);
			P.P = At + Off; P.V = -Off * 1.5f; P.Size0 = 90.f; P.Size1 = 25.f; P.Life = 0.65f; P.Drag = 0.f; P.Opacity = 0.2f; P.Color = FLinearColor(0.3f, 0.26f, 0.4f);
			FX->Puff(P);
		}
	}
	if (NextArc <= 0.f && bPulling)
	{
		NextArc = FMath::FRandRange(0.06f, 0.14f);
		FAegisGlow G;
		G.Kind = EAegisGlow::Arcs; G.P = At; G.Size0 = R * 3.4f; G.Size1 = R * 5.5f; G.Life = 0.12f; G.Color = FLinearColor(5.f, 3.f, 12.f);
		FX->Glow(G);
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
	if (AegisShotFX::Burst(GetWorld(), Kind == EAegisAltProjectileKind::Singularity ? TEXT("Singularity") : TEXT("Shock"), Centre, FVector::UpVector, Radius * 0.6f) > 0) {}
	else if (UNiagaraSystem* FX = LoadObject<UNiagaraSystem>(nullptr, TEXT("/Game/Effects/Particles/Explosion/NS_Grenade_Explosion.NS_Grenade_Explosion")))
	{
		UNiagaraFunctionLibrary::SpawnSystemAtLocation(this, FX, Centre, FRotator::ZeroRotator);
	}
	UE_LOG(LogAegisGameplay, Log, TEXT("[Weapon] %s exploded (radius %.0f, damage %.0f)"), Kind == EAegisAltProjectileKind::Singularity ? TEXT("Singularity") : TEXT("Shock grenade"), Radius, Data->AltDamage);
	OnExploded.Broadcast(this);
	SetLifeSpan(0.05f);
	SetActorHiddenInGame(true);
}
