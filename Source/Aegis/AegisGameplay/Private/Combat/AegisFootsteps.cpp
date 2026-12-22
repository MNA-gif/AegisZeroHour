// GDD §10 Sound · footsteps (see header).

#include "Combat/AegisFootsteps.h"

#include "AegisCharacterMovementComponent.h"
#include "Components/CapsuleComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Data/AegisFootstepSettings.h"
#include "Data/AegisMovementTuning.h"
#include "Engine/World.h"
#include "GameFramework/Character.h"
#include "Kismet/GameplayStatics.h"
#include "PhysicalMaterials/PhysicalMaterial.h"
#include "Sound/SoundBase.h"

namespace
{
	/** Random pick, never the same sound twice in a row for one list. */
	USoundBase* PickSound(const TArray<TSoftObjectPtr<USoundBase>>& List)
	{
		static TMap<const void*, int32> Last;
		if (List.Num() == 0) { return nullptr; }
		int32& Prev = Last.FindOrAdd(List.GetData(), INDEX_NONE);
		int32 Index = FMath::RandRange(0, List.Num() - 1);
		if (Index == Prev && List.Num() > 1) { Index = (Index + 1) % List.Num(); }
		Prev = Index;
		return List[Index].LoadSynchronous();
	}
}

int32 FAegisFootPlants::Update(const USkeletalMeshComponent* Mesh, float DeltaSeconds)
{
	static const FName Bones[2] = { TEXT("foot_l"), TEXT("foot_r") };
	if (!Mesh || Mesh->GetBoneIndex(Bones[0]) == INDEX_NONE || Mesh->GetBoneIndex(Bones[1]) == INDEX_NONE) { return -1; }
	const UAegisFootstepSettings* S = UAegisFootstepSettings::Get();
	const FVector Origin = Mesh->GetComponentLocation();
	int32 Landed = 0;
	for (int32 i = 0; i < 2; ++i)
	{
		FFoot& F = Feet[i];
		const float Z = static_cast<float>(Mesh->GetBoneLocation(Bones[i]).Z - Origin.Z);
		if (!F.bKnown)
		{
			F.Low = F.High = Z;
			F.bKnown = true;
			continue;
		}
		// The range the foot moves in; it narrows slowly, so a walk after a run is measured anew.
		const float Relax = (F.High - F.Low) * FMath::Min(1.f, DeltaSeconds * 0.8f);
		F.Low = FMath::Min(Z, F.Low + Relax);
		F.High = FMath::Max(Z, F.High - Relax);
		const float Range = F.High - F.Low;
		if (Range < S->MinFootLift) { F.bUp = false; continue; }
		const float Share = (Z - F.Low) / Range;
		if (!F.bUp && Share > S->FootUpShare) { F.bUp = true; }
		else if (F.bUp && Share < S->FootDownShare) { F.bUp = false; Landed |= 1 << i; }
	}
	return Landed;
}

EPhysicalSurface AegisFootsteps::PlayStep(const AActor* Walker, const FVector& Feet, const FAegisStepParams& P)
{
	UWorld* World = Walker ? Walker->GetWorld() : nullptr;
	if (!World) { return SurfaceType_Default; }
	const UAegisFootstepSettings* S = UAegisFootstepSettings::Get();
	FCollisionQueryParams Query(SCENE_QUERY_STAT(AegisFootstep), false, Walker);
	Query.bReturnPhysicalMaterial = true;
	FHitResult Ground;
	EPhysicalSurface Surface = SurfaceType_Default;
	if (World->LineTraceSingleByChannel(Ground, Feet + FVector(0.f, 0.f, 20.f), Feet - FVector(0.f, 0.f, S->TraceDepth), ECC_Visibility, Query))
	{
		Surface = UPhysicalMaterial::DetermineSurfaceType(Ground.PhysMaterial.Get());
	}
	const FAegisSurfaceFootsteps* Set = S->Find(Surface);
	if (!Set || Set->Sounds.Num() == 0) { Set = S->Find(S->FallbackSurface); }

	const FVector At = Ground.bBlockingHit ? FVector(Ground.ImpactPoint) : Feet;
	auto Play = [&](USoundBase* Sound, float Volume, float Pitch)
	{
		if (!Sound || Volume <= 0.01f) { return; }
		Pitch *= FMath::FRandRange(1.f - S->PitchSpread, 1.f + S->PitchSpread);
		Volume *= FMath::FRandRange(1.f - S->VolumeSpread, 1.f);
		if (P.bFirstPerson)
		{
			UGameplayStatics::PlaySound2D(Walker, Sound, Volume, Pitch, 0.f, nullptr, Walker);
		}
		else
		{
			UGameplayStatics::PlaySoundAtLocation(Walker, Sound, At, FRotator::ZeroRotator, Volume * S->WorldVolume, Pitch, 0.f, P.Attenuation, P.Concurrency, Walker);
		}
	};
	const float Weight = FMath::Clamp(P.Weight, 0.f, 1.f);
	if (Set)
	{
		Play(PickSound(Set->Sounds), P.Volume * Set->Volume * (P.bLanding ? S->LandSurfaceVolume : 1.f), P.Pitch * FMath::Lerp(1.f, S->HeavySurfacePitch, Weight));
		if (Set->Layer.Num() > 0) { Play(PickSound(Set->Layer), P.Volume * Set->Volume * Set->LayerVolume, P.Pitch); }
	}
	if (P.bLanding) { Play(PickSound(S->LandSounds), P.Volume, P.Pitch * FMath::Lerp(1.f, 0.75f, Weight)); }
	if (Weight > 0.f) { Play(PickSound(S->HeavySounds), P.Volume * Weight, P.Pitch); }
	return Surface;
}

// ---------------------------------------------------------------- the player

UAegisPlayerFootstepComponent::UAegisPlayerFootstepComponent()
{
	PrimaryComponentTick.bCanEverTick = true;
	PrimaryComponentTick.TickGroup = TG_PostPhysics;
}

const UAegisCharacterMovementComponent* UAegisPlayerFootstepComponent::GetMove() const
{
	const ACharacter* C = Cast<ACharacter>(GetOwner());
	return C ? Cast<UAegisCharacterMovementComponent>(C->GetCharacterMovement()) : nullptr;
}

FVector UAegisPlayerFootstepComponent::FeetLocation() const
{
	return GetOwner()->GetActorLocation() - FVector(0.f, 0.f, GetOwner()->GetSimpleCollisionHalfHeight());
}

void UAegisPlayerFootstepComponent::BeginPlay()
{
	Super::BeginPlay();
	if (UAegisCharacterMovementComponent* Move = const_cast<UAegisCharacterMovementComponent*>(GetMove()))
	{
		Move->OnJumped.AddUniqueDynamic(this, &UAegisPlayerFootstepComponent::HandleJumped);
		Move->OnLandedFrom.AddUniqueDynamic(this, &UAegisPlayerFootstepComponent::HandleLanded);
	}
}

void UAegisPlayerFootstepComponent::TickComponent(float DeltaTime, ELevelTick TickType, FActorComponentTickFunction* ThisTickFunction)
{
	Super::TickComponent(DeltaTime, TickType, ThisTickFunction);
	const UAegisCharacterMovementComponent* Move = GetMove();
	const UAegisFootstepSettings* S = UAegisFootstepSettings::Get();
	if (!Move) { return; }
	const float Speed = GetOwner()->GetVelocity().Size2D();
	const bool bStepping = Move->IsMovingOnGround() && !Move->IsSliding() && Speed > S->PlayerMinSpeed;
	if (!bStepping)
	{
		Rate = 0.f;
		if (bWasStepping && Move->IsMovingOnGround() && !Move->IsSliding() && FMath::Frac(Clock) > 0.35)
		{
			// Stopping: the foot that is still in the air is put down softly.
			Clock = FMath::CeilToDouble(Clock);
			Step(S->PlayerCrouchVolume * 0.8f, 0.97f);
		}
		bWasStepping = false;
		return;
	}
	if (!bWasStepping)
	{
		bWasStepping = true;
		Clock = FMath::FloorToDouble(Clock) + 0.55;   // the first step comes quickly after the key press
	}

	const UAegisMovementTuning* T = Move->GetTuning();
	const float Slow = T ? T->CrouchSpeed : 400.f;
	const float Fast = T ? FMath::Max(Slow + 1.f, T->RunSpeed) : 950.f;
	const float Run = FMath::GetMappedRangeValueClamped(FVector2f(Slow, Fast), FVector2f(0.f, 1.f), Speed);
	Rate = Speed < Slow ? S->PlayerStepsCrouch * FMath::Max(0.45f, Speed / Slow) : FMath::Lerp(S->PlayerStepsCrouch, S->PlayerStepsRun, Run);
	float Volume = FMath::Lerp(S->PlayerCrouchVolume, 1.f, Run);
	float Pitch = 1.f;
	// Backwards and sideways: shorter, lighter steps than running ahead.
	const FVector Dir = GetOwner()->GetVelocity().GetSafeNormal2D();
	const float Ahead = static_cast<float>(FVector::DotProduct(Dir, GetOwner()->GetActorForwardVector().GetSafeNormal2D()));
	if (Ahead < -0.3f) { Rate *= S->PlayerBackRate; Volume *= S->PlayerBackVolume; Pitch *= 0.96f; }
	else if (Ahead < 0.4f) { Rate *= S->PlayerStrafeRate; Volume *= S->PlayerStrafeVolume; }
	if (Move->IsCrouching()) { Volume = FMath::Min(Volume, S->PlayerCrouchVolume); }

	const double Before = Clock;
	Clock += Rate * DeltaTime;
	if (FMath::FloorToDouble(Clock) > FMath::FloorToDouble(Before)) { Step(Volume, Pitch); }
}

void UAegisPlayerFootstepComponent::Step(float Volume, float Pitch)
{
	const UAegisFootstepSettings* S = UAegisFootstepSettings::Get();
	++StepCount;
	LastStepTime = GetWorld()->GetTimeSeconds();
	FAegisStepParams P;
	P.Volume = Volume * S->PlayerVolume;
	P.Pitch = Pitch * ((StepCount & 1) ? 1.f : 0.97f);   // the two feet never sound the same
	P.bFirstPerson = true;
	LastSurface = AegisFootsteps::PlayStep(GetOwner(), FeetLocation(), P);
	if (USoundBase* Gear = PickSound(S->GearSounds))
	{
		UGameplayStatics::PlaySound2D(this, Gear, S->PlayerGearVolume * FMath::Lerp(0.5f, 1.f, Volume), FMath::FRandRange(0.95f, 1.05f), 0.f, nullptr, GetOwner());
	}
}

void UAegisPlayerFootstepComponent::HandleJumped(int32 JumpIndex)
{
	if (JumpIndex != 0) { return; }   // the second jump is the thruster, not the feet
	const UAegisFootstepSettings* S = UAegisFootstepSettings::Get();
	++JumpCount;
	UGameplayStatics::PlaySound2D(this, PickSound(S->JumpSounds), S->PlayerJumpVolume, FMath::FRandRange(0.96f, 1.04f), 0.f, nullptr, GetOwner());
}

void UAegisPlayerFootstepComponent::HandleLanded(float FallHeight, bool bShockwave)
{
	if (bShockwave) { return; }   // the shock wave has its own, far bigger sound
	const UAegisFootstepSettings* S = UAegisFootstepSettings::Get();
	++LandCount;
	const float A = FMath::Clamp(FallHeight / FMath::Max(1.f, S->PlayerLandFullHeight), 0.f, 1.f);
	FAegisStepParams P;
	P.Volume = S->PlayerVolume * FMath::Lerp(S->PlayerLandMinVolume, S->PlayerLandMaxVolume, A);
	P.Pitch = FMath::Lerp(1.06f, 0.92f, A);
	P.bFirstPerson = true;
	P.bLanding = true;
	LastSurface = AegisFootsteps::PlayStep(GetOwner(), FeetLocation(), P);
	Clock = FMath::FloorToDouble(Clock) + 0.3;   // the next step follows the landing after a natural pause
	bWasStepping = true;
}
