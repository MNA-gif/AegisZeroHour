// GDD §7.3 kum havuzu · AAegisQuicksand

#include "Environment/AegisQuicksand.h"
#include "AegisGameplay.h"
#include "AegisGameplayTags.h"
#include "AegisPlayerCharacter.h"
#include "Components/AudioComponent.h"
#include "Components/CapsuleComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Data/AegisTempleData.h"
#include "Enemies/AegisBossComponent.h"
#include "Enemies/AegisEnemyBase.h"
#include "EngineUtils.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GAS/AegisDamageLibrary.h"
#include "Kismet/GameplayStatics.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "NavAreas/NavArea_Obstacle.h"

AAegisQuicksand::AAegisQuicksand()
{
	PrimaryActorTick.bCanEverTick = true;
	Sand = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Sand"));
	RootComponent = Sand;
	Sand->SetMobility(EComponentMobility::Movable);
	Sand->SetCollisionProfileName(TEXT("BlockAll"));
	Drill = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Drill"));
	Drill->SetupAttachment(Sand);
	Drill->SetCollisionProfileName(TEXT("NoCollision"));
	Drill->SetCanEverAffectNavigation(false);
	NavCore = CreateDefaultSubobject<UCapsuleComponent>(TEXT("NavCore"));
	NavCore->SetupAttachment(Sand);
	NavCore->SetCollisionProfileName(TEXT("NoCollision"));
	NavCore->SetCapsuleSize(500.f, 600.f);
	NavCore->bDynamicObstacle = true;
	NavCore->SetAreaClassOverride(UNavArea_Obstacle::StaticClass());
	NavCore->SetCanEverAffectNavigation(false);
	Hum = CreateDefaultSubobject<UAudioComponent>(TEXT("Hum"));
	Hum->SetupAttachment(Sand);
	Hum->bAutoActivate = false;
	Hum->bOverrideAttenuation = true;
	Hum->AttenuationOverrides.bAttenuate = true;
	Hum->AttenuationOverrides.AttenuationShapeExtents = FVector(700.f);
	Hum->AttenuationOverrides.FalloffDistance = 3800.f;
}

void AAegisQuicksand::OnConstruction(const FTransform& Transform)
{
	Super::OnConstruction(Transform);
	if (NavAvoidRadius > 1.f) { NavCore->SetCapsuleSize(NavAvoidRadius, FMath::Max(NavAvoidRadius, 600.f)); }
	NavCore->SetCanEverAffectNavigation(NavAvoidRadius > 1.f);
}

void AAegisQuicksand::BeginPlay()
{
	Super::BeginPlay();
	SandMID = Sand->GetMaterial(0) ? Sand->CreateDynamicMaterialInstance(0) : nullptr;
	if (Data && Data->DrillSound) { Hum->SetSound(Data->DrillSound); if (bRunning) { Hum->Play(); } }
}

float AAegisQuicksand::GetPullRadius() const { return Radius > 0.f ? Radius : (Data ? Data->PullRadius : 800.f); }

void AAegisQuicksand::SetRunning(bool bOn)
{
	bRunning = bOn;
	if (bOn && Hum->Sound && !Hum->IsPlaying()) { Hum->FadeIn(1.5f); }
	else if (!bOn && Hum->IsPlaying()) { Hum->FadeOut(1.5f, 0.f); }
}

FVector AAegisQuicksand::GetPullAt(FVector Feet) const
{
	if (!Data || !bRunning) { return FVector::ZeroVector; }
	const FVector To = GetActorLocation() - Feet;
	const float D = To.Size2D(), R = GetPullRadius();
	if (D > R || D < 1.f || To.Z < -160.f || To.Z > 700.f) { return FVector::ZeroVector; }
	const float K = 1.f - D / R;
	const FVector In = To.GetSafeNormal2D();
	// Runs in a spiral, like the sand.
	return (In + FVector::CrossProduct(FVector::UpVector, In) * 0.35f) * Data->PullSpeed * (0.25f + 0.75f * K);
}

void AAegisQuicksand::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	if (!Data) { return; }
	Spin = FMath::FInterpTo(Spin, bRunning ? 1.f : 0.f, DeltaSeconds, 1.2f);
	Drill->AddLocalRotation(FRotator(0.f, Data->DrillDegreesPerSecond * Spin * DeltaSeconds, 0.f));
	Flow += DeltaSeconds * Spin;
	if (SandMID) { SandMID->SetScalarParameterValue(TEXT("Flow"), Flow); }

	bPulling = false;
	const double Now = GetWorld()->GetTimeSeconds();
	const FVector C = GetActorLocation();
	auto Feet = [](const ACharacter* Ch) { return Ch->GetActorLocation() - FVector(0.f, 0.f, Ch->GetSimpleCollisionHalfHeight()); };
	if (AAegisPlayerCharacter* P = Cast<AAegisPlayerCharacter>(UGameplayStatics::GetPlayerCharacter(this, 0)))
	{
		const FVector At = Feet(P), Pull = P->IsDead() ? FVector::ZeroVector : GetPullAt(At);
		if (!Pull.IsZero() && P->GetCharacterMovement()->IsMovingOnGround())
		{
			bPulling = true;
			P->AddActorWorldOffset(Pull * DeltaSeconds, true);
			P->AddCameraShake(0.6f * DeltaSeconds * (1.f + 3.f * (1.f - FVector::Dist2D(At, C) / GetPullRadius())));
		}
		if (bRunning && !P->IsDead() && Now >= NextCoreHit && FVector::Dist2D(At, C) < Data->CoreRadius && At.Z < C.Z + 200.f)
		{
			NextCoreHit = Now + 0.9;
			++CoreHits;
			UAegisDamageLibrary::ApplyDamage(this, P, Data->CoreDamage, AegisTags::Damage_Type_Kinetic);
			FVector Out = (At - C).GetSafeNormal2D();
			if (Out.IsNearlyZero()) { Out = -P->GetActorForwardVector(); }
			P->LaunchCharacter(Out * Data->CoreThrow + FVector(0.f, 0.f, 720.f), true, true);
			P->AddCameraShake(3.f);
			if (Data->DrillHitSound) { UGameplayStatics::PlaySoundAtLocation(this, Data->DrillHitSound, C); }
		}
	}
	for (TActorIterator<AAegisEnemyBase> It(GetWorld()); It; ++It)
	{
		AAegisEnemyBase* E = *It;
		if (E->IsDead() || E->IsBuried() || E->GetBoss() || !E->GetCharacterMovement()->IsMovingOnGround()) { continue; }
		const FVector At = Feet(E), Pull = GetPullAt(At) * 0.7f;
		if (Pull.IsZero()) { continue; }
		E->AddActorWorldOffset(Pull * DeltaSeconds, true);
		if (FVector::Dist2D(At, C) < Data->CoreRadius * 1.2f)
		{
			++Swallowed;
			UAegisDamageLibrary::ApplyDamage(UGameplayStatics::GetPlayerPawn(this, 0), E, 9999.f, AegisTags::Damage_Type_Kinetic);
			if (Data->DrillHitSound) { UGameplayStatics::PlaySoundAtLocation(this, Data->DrillHitSound, C); }
		}
	}
}
