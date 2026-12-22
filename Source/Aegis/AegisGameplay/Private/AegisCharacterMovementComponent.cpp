// GDD §4.2 Movement system · UAegisCharacterMovementComponent

#include "AegisCharacterMovementComponent.h"
#include "Data/AegisModStore.h"
#include "AegisGameplay.h"
#include "Data/AegisMovementTuning.h"
#include "Components/CapsuleComponent.h"
#include "DrawDebugHelpers.h"
#include "GameFramework/Character.h"
#include "HAL/IConsoleManager.h"
#include "AegisGameplayTags.h"
#include "AbilitySystemComponent.h"
#include "AbilitySystemGlobals.h"
#include "Enemies/AegisDetectionComponent.h"

static TAutoConsoleVariable<int32> CVarAegisMovementDebug(
	TEXT("aegis.Movement.Debug"), 0,
	TEXT("1 = log movement events (jump, slide, dash, slam, shock wave, mantle) and draw mantle / shock wave shapes."),
	ECVF_Cheat);

static bool AegisMoveDebug() { return CVarAegisMovementDebug.GetValueOnGameThread() != 0; }

UAegisCharacterMovementComponent::UAegisCharacterMovementComponent()
{
	GetNavAgentPropertiesRef().bCanCrouch = true;
	bCanWalkOffLedgesWhenCrouching = true;   // momentum: crouch-walking and slides may leave ledges
	BrakingDecelerationFalling = 0.f;        // keep slide-jump speed in the air
}

void UAegisCharacterMovementComponent::SetTuning(const UAegisMovementTuning* InTuning)
{
	Tuning = InTuning;
	if (!Tuning)
	{
		UE_LOG(LogAegisGameplay, Warning, TEXT("%s: no movement tuning, engine defaults are used."), *GetName());
		return;
	}

	MaxWalkSpeed = Tuning->RunSpeed;
	MaxWalkSpeedCrouched = Tuning->CrouchSpeed;
	MaxAcceleration = Tuning->GroundAcceleration;
	GroundFriction = Tuning->GroundFriction;
	BrakingDecelerationWalking = Tuning->BrakingDeceleration;
	BrakingFrictionFactor = Tuning->BrakingFrictionFactor;
	GravityScale = Tuning->GravityScale;
	AirControl = Tuning->AirControl;
	JumpZVelocity = Tuning->FirstJumpZVelocity;
	DashCharges = GetMaxDashCharges();

	// GDD §4.2: the camera drops 40 cm while sliding. The camera hangs on the capsule center,
	// so a crouched capsule that is 40 cm shorter (half height) lowers it by exactly that much.
	if (CharacterOwner)
	{
		const UCapsuleComponent* Capsule = CharacterOwner->GetCapsuleComponent();
		const float StandingHalfHeight = CharacterOwner->bIsCrouched ? Capsule->GetUnscaledCapsuleHalfHeight() + Tuning->SlideCameraDrop : Capsule->GetUnscaledCapsuleHalfHeight();
		SetCrouchedHalfHeight(FMath::Max(StandingHalfHeight - Tuning->SlideCameraDrop, Capsule->GetUnscaledCapsuleRadius()));
	}

	UE_LOG(LogAegisGameplay, Log, TEXT("Movement tuning applied from %s: Run=%.0f Crouch=%.0f Accel=%.0f AirControl=%.2f JumpZ=%.0f/%.0f Dash=%d x %.0f cm"),
		*Tuning->GetName(), MaxWalkSpeed, MaxWalkSpeedCrouched, MaxAcceleration, AirControl,
		Tuning->FirstJumpZVelocity, Tuning->SecondJumpZVelocity, Tuning->DashCharges, Tuning->DashDistance);
}

// ---------------------------------------------------------------- state helpers

bool UAegisCharacterMovementComponent::IsCustomMode(EAegisMoveMode Mode) const
{
	return MovementMode == MOVE_Custom && CustomMovementMode == static_cast<uint8>(Mode);
}

void UAegisCharacterMovementComponent::SetAegisMode(EAegisMoveMode Mode)
{
	SetMovementMode(MOVE_Custom, static_cast<uint8>(Mode));
}

bool UAegisCharacterMovementComponent::IsSliding() const { return IsCustomMode(EAegisMoveMode::Slide); }
bool UAegisCharacterMovementComponent::IsDashing() const { return IsCustomMode(EAegisMoveMode::Dash); }
bool UAegisCharacterMovementComponent::IsMantling() const { return IsCustomMode(EAegisMoveMode::Mantle); }

bool UAegisCharacterMovementComponent::IsDashInvulnerable() const
{
	return Tuning && IsDashing() && DashElapsed <= Tuning->DashInvulnerableTime;
}

float UAegisCharacterMovementComponent::GetDashRechargeTime() const
{
	if (!Tuning)
	{
		return 0.f;
	}
	const UAbilitySystemComponent* ASC = UAbilitySystemGlobals::GetAbilitySystemComponentFromActor(GetOwner());
	const bool bOverdrive = ASC && ASC->HasMatchingGameplayTag(AegisTags::State_Overdrive_Active);
	return bOverdrive ? Tuning->DashRechargeTimeOverdrive : Tuning->DashRechargeTime;
}

int32 UAegisCharacterMovementComponent::GetMaxDashCharges() const
{
	return Tuning ? Tuning->DashCharges + UAegisModSubsystem::GetArmorStatsFor(this).ExtraDashCharges : 0;   // Dash Cell
}

float UAegisCharacterMovementComponent::GetDashRechargeAlpha() const
{
	const float RechargeTime = GetDashRechargeTime();
	if (!Tuning || DashCharges >= GetMaxDashCharges() || RechargeTime <= 0.f)
	{
		return 1.f;
	}
	return FMath::Clamp(DashRechargeProgress / RechargeTime, 0.f, 1.f);
}

bool UAegisCharacterMovementComponent::IsMovingOnGround() const
{
	return Super::IsMovingOnGround() || IsSliding();
}

float UAegisCharacterMovementComponent::GetMaxSpeed() const
{
	if (Tuning)
	{
		if (IsSliding())
		{
			return Tuning->SlideJumpMaxSpeed;
		}
		if (IsDashing())
		{
			return Tuning->DashDistance / FMath::Max(Tuning->DashDuration, KINDA_SMALL_NUMBER);
		}
	}
	return Super::GetMaxSpeed() * GetExternalSpeedMultiplier();
}

float UAegisCharacterMovementComponent::GetExternalSpeedMultiplier() const
{
	float M = 1.f;
	for (const TPair<FName, float>& P : SpeedMultipliers) { M = FMath::Min(M, P.Value); }
	return M;
}

// ---------------------------------------------------------------- tick

void UAegisCharacterMovementComponent::TickComponent(float DeltaTime, ELevelTick TickType, FActorComponentTickFunction* ThisTickFunction)
{
	LocalTime += DeltaTime;

	// Dash charges refill one at a time.
	if (Tuning && DashCharges < GetMaxDashCharges())
	{
		DashRechargeProgress += DeltaTime;
		if (DashRechargeProgress >= GetDashRechargeTime())
		{
			++DashCharges;
			DashRechargeProgress = 0.f;
		}
	}
	else
	{
		DashRechargeProgress = 0.f;
	}

	UpdateGlide(DeltaTime);
	Super::TickComponent(DeltaTime, TickType, ThisTickFunction);
	if (bGliding && !IsFalling()) { UpdateGlide(0.f); }   // landed, dashed or climbed this frame: the jets stop at once

	if (IsFalling() && UpdatedComponent)
	{
		// The jets take the energy out of the fall: only the height after a glide counts for the landing.
		const float Z = static_cast<float>(UpdatedComponent->GetComponentLocation().Z);
		FallApexZ = bGliding ? Z : FMath::Max(FallApexZ, Z);
	}

	// Jump buffer: a press kept for JumpBufferTime is used as soon as a jump is possible (e.g. on landing).
	if (bJumpBuffered && Tuning)
	{
		if (LocalTime - JumpPressTime > Tuning->JumpBufferTime)
		{
			bJumpBuffered = false;
		}
		else
		{
			TryJump();
		}
	}
}

void UAegisCharacterMovementComponent::UpdateCharacterStateBeforeMovement(float DeltaSeconds)
{
	Super::UpdateCharacterStateBeforeMovement(DeltaSeconds);

	if (Tuning && !IsMantling() && !IsDashing() && !IsSliding())
	{
		TryStartMantle();
	}
}

void UAegisCharacterMovementComponent::OnMovementModeChanged(EMovementMode PreviousMovementMode, uint8 PreviousCustomMode)
{
	const bool bWasSliding = PreviousMovementMode == MOVE_Custom && PreviousCustomMode == static_cast<uint8>(EAegisMoveMode::Slide);
	const bool bWasOnGround = PreviousMovementMode == MOVE_Walking || PreviousMovementMode == MOVE_NavWalking || bWasSliding;

	Super::OnMovementModeChanged(PreviousMovementMode, PreviousCustomMode);

	if (bWasSliding && !IsSliding())
	{
		OnSlideEnded.Broadcast();
	}

	if (IsFalling() && UpdatedComponent)
	{
		FallApexZ = UpdatedComponent->GetComponentLocation().Z;
		if (bWasOnGround && !bLeavingGroundByJump)
		{
			// Walked or slid off a ledge: coyote time starts.
			bCoyoteAvailable = true;
			LeftGroundTime = LocalTime;
		}
	}
	bLeavingGroundByJump = false;
}

void UAegisCharacterMovementComponent::PhysCustom(float DeltaTime, int32 Iterations)
{
	Super::PhysCustom(DeltaTime, Iterations);

	switch (static_cast<EAegisMoveMode>(CustomMovementMode))
	{
	case EAegisMoveMode::Slide:  PhysSlide(DeltaTime, Iterations); break;
	case EAegisMoveMode::Dash:   PhysDash(DeltaTime, Iterations); break;
	case EAegisMoveMode::Mantle: PhysMantle(DeltaTime, Iterations); break;
	default: SetMovementMode(MOVE_Walking); break;
	}
}

// ---------------------------------------------------------------- jump (double jump, coyote time, buffer)

void UAegisCharacterMovementComponent::JumpPressed()
{
	bJumpHeld = true;
	bJumpBuffered = true;
	JumpPressTime = LocalTime;
	TryJump();
}

bool UAegisCharacterMovementComponent::TryJump()
{
	if (!Tuning || !UpdatedComponent || IsMantling())
	{
		return false;
	}

	const bool bOnGround = IsMovingOnGround();
	const bool bCoyote = !bOnGround && bCoyoteAvailable && JumpsUsed == 0 && (LocalTime - LeftGroundTime) <= Tuning->CoyoteTime;

	int32 JumpIndex = INDEX_NONE;
	if (bOnGround || bCoyote)
	{
		JumpIndex = 0;
	}
	else if (FMath::Max(JumpsUsed, 1) < Tuning->MaxJumpCount)
	{
		// In the air without the first jump (fell off a ledge after coyote time): only the air jump is left.
		JumpIndex = FMath::Max(JumpsUsed, 1);
	}
	if (JumpIndex == INDEX_NONE)
	{
		return false;
	}

	FVector NewVelocity = Velocity;

	if (IsSliding())
	{
		// GDD §4.2: a slide-jump keeps all horizontal speed; each chained slide-jump adds +5 %, up to the max.
		const bool bChained = (LocalTime - LastSlideJumpLandTime) <= Tuning->SlideJumpChainWindow;
		if (bChained)
		{
			FVector Horizontal(NewVelocity.X, NewVelocity.Y, 0.f);
			Horizontal = (Horizontal * (1.f + Tuning->SlideJumpChainBonus)).GetClampedToMaxSize(Tuning->SlideJumpMaxSpeed);
			NewVelocity.X = Horizontal.X;
			NewVelocity.Y = Horizontal.Y;
		}
		bInSlideJump = true;
	}

	if (JumpIndex == 0)
	{
		NewVelocity.Z = FMath::Max(static_cast<float>(NewVelocity.Z), Tuning->FirstJumpZVelocity);
	}
	else
	{
		NewVelocity.Z = Tuning->SecondJumpZVelocity;   // vertical speed reset, then the thruster push
	}

	bJumpBuffered = false;
	bCoyoteAvailable = false;
	bSlamming = false;
	JumpsUsed = JumpIndex + 1;

	bLeavingGroundByJump = true;
	Velocity = NewVelocity;
	SetMovementMode(MOVE_Falling);
	Velocity = NewVelocity;   // leaving walking/slide may touch Z; set it again

	if (AegisMoveDebug())
	{
		UE_LOG(LogAegisGameplay, Log, TEXT("[Move] Jump %d%s Vz=%.0f H=%.0f"), JumpIndex + 1, bCoyote ? TEXT(" (coyote)") : TEXT(""), Velocity.Z, Velocity.Size2D());
	}
	OnJumped.Broadcast(JumpIndex);
	return true;
}

// ---------------------------------------------------------------- jet glide (Not in GDD, Emrecan 22.12.2026)

bool UAegisCharacterMovementComponent::HasGlideHeight() const
{
	const float HalfHeight = CharacterOwner->GetCapsuleComponent()->GetScaledCapsuleHalfHeight();
	const FVector Start = UpdatedComponent->GetComponentLocation();
	FCollisionQueryParams Params(SCENE_QUERY_STAT(AegisGlide), false, CharacterOwner);
	return !GetWorld()->LineTraceTestByChannel(Start, Start - FVector(0.f, 0.f, HalfHeight + Tuning->GlideMinHeight), UpdatedComponent->GetCollisionObjectType(), Params);
}

void UAegisCharacterMovementComponent::UpdateGlide(float DeltaTime)
{
	// Opens high above the ground, then stays open down to the landing while Space is held.
	const bool bCan = Tuning && Tuning->bGlideEnabled && bJumpHeld && CharacterOwner && UpdatedComponent && IsFalling() && !bSlamming;
	const bool bWant = bCan && (bGliding ? Velocity.Z < 50.f : (Velocity.Z <= -Tuning->GlideStartFallSpeed && HasGlideHeight()));
	if (bWant != bGliding)
	{
		bGliding = bWant;
		if (Tuning) { AirControl = bGliding ? Tuning->GlideAirControl : Tuning->AirControl; }
		if (AegisMoveDebug())
		{
			UE_LOG(LogAegisGameplay, Log, TEXT("[Move] Glide %s Vz=%.0f"), bGliding ? TEXT("start") : TEXT("end"), Velocity.Z);
		}
		OnGlideChanged.Broadcast(bGliding);
	}
	if (bGliding)
	{
		const float Speed = Velocity.Size2D();
		if (Speed > Tuning->GlideMaxSpeed)
		{
			const float Scale = FMath::Max(Tuning->GlideMaxSpeed, Speed - Tuning->GlideSpeedEase * DeltaTime) / Speed;
			Velocity.X *= Scale;
			Velocity.Y *= Scale;
		}
	}
}

FVector UAegisCharacterMovementComponent::NewFallVelocity(const FVector& InitialVelocity, const FVector& Gravity, float DeltaTime) const
{
	FVector Result = Super::NewFallVelocity(InitialVelocity, Gravity, DeltaTime);
	if (bGliding && Tuning && Result.Z < -Tuning->GlideFallSpeed)
	{
		// Faster than the sink speed: the jets push back. Otherwise gravity just stops at the sink speed.
		Result.Z = FMath::Min(-Tuning->GlideFallSpeed, FMath::Max(Result.Z, InitialVelocity.Z + Tuning->GlideBrake * DeltaTime));
	}
	return Result;
}

// ---------------------------------------------------------------- slide / crouch / slam

void UAegisCharacterMovementComponent::SlidePressed()
{
	bSlideHeld = true;
	if (!Tuning)
	{
		return;
	}

	if (IsFalling())
	{
		if (!bSlamming)
		{
			StartGroundSlam();   // GDD §4.2: Ctrl in the air = hydraulic slam
		}
		return;
	}

	if (IsMovingOnGround() && !IsSliding())
	{
		if (Velocity.Size2D() >= Tuning->SlideMinEnterSpeed)
		{
			StartSlide();
		}
		else
		{
			bWantsToCrouch = true;   // too slow to slide: stealth crouch
		}
	}
}

void UAegisCharacterMovementComponent::SlideReleased()
{
	bSlideHeld = false;
	bWantsToCrouch = false;   // a slide stops on its next physics step (CanKeepSliding)
}

void UAegisCharacterMovementComponent::StartSlide()
{
	// Crouch while still walking so the capsule shrinks with the feet on the floor.
	bWantsToCrouch = true;
	Crouch(false);

	Velocity += Velocity.GetSafeNormal2D() * Tuning->SlideEntryBoost;
	SetAegisMode(EAegisMoveMode::Slide);
	bCrouchMaintainsBaseLocation = true;
	FindFloor(UpdatedComponent->GetComponentLocation(), CurrentFloor, false);

	if (AegisMoveDebug())
	{
		UE_LOG(LogAegisGameplay, Log, TEXT("[Move] Slide start H=%.0f"), Velocity.Size2D());
	}
	OnSlideStarted.Broadcast();
}

void UAegisCharacterMovementComponent::StopSlide()
{
	bWantsToCrouch = bSlideHeld;   // still holding: keep crouch-walking
	SetMovementMode(MOVE_Walking);
}

bool UAegisCharacterMovementComponent::CanKeepSliding() const
{
	return Tuning && bSlideHeld && Velocity.Size2D() >= Tuning->SlideMinSpeed;
}

void UAegisCharacterMovementComponent::PhysSlide(float DeltaTime, int32 Iterations)
{
	if (DeltaTime < MIN_TICK_TIME)
	{
		return;
	}
	if (!CanKeepSliding())
	{
		StopSlide();
		StartNewPhysics(DeltaTime, Iterations);
		return;
	}

	// Gravity along the floor: speeds up downhill, slows uphill, nothing on flat ground.
	if (CurrentFloor.IsWalkableFloor())
	{
		const FVector Gravity(0.f, 0.f, GetGravityZ());
		Velocity += FVector::VectorPlaneProject(Gravity, CurrentFloor.HitResult.ImpactNormal) * DeltaTime;
	}

	// Very low friction.
	const float Speed = Velocity.Size();
	if (Speed > KINDA_SMALL_NUMBER)
	{
		Velocity *= FMath::Max(0.f, Speed - Tuning->SlideFriction * DeltaTime) / Speed;
	}
	Velocity = Velocity.GetClampedToMaxSize(Tuning->SlideJumpMaxSpeed);

	++Iterations;
	bJustTeleported = false;

	const FVector Delta = Velocity * DeltaTime;
	FHitResult Hit(1.f);
	SafeMoveUpdatedComponent(Delta, UpdatedComponent->GetComponentQuat(), true, Hit);
	if (Hit.IsValidBlockingHit())
	{
		HandleImpact(Hit, DeltaTime, Delta);
		SlideAlongSurface(Delta, 1.f - Hit.Time, Hit.Normal, Hit, true);
		if (!IsWalkable(Hit))
		{
			Velocity = FVector::VectorPlaneProject(Velocity, Hit.Normal.GetSafeNormal2D());
		}
	}

	FFindFloorResult NewFloor;
	FindFloor(UpdatedComponent->GetComponentLocation(), NewFloor, false);
	if (!NewFloor.IsWalkableFloor())
	{
		SetMovementMode(MOVE_Falling);   // slid off a ledge: keep the speed, coyote time starts
		return;
	}

	CurrentFloor = NewFloor;
	AdjustFloorHeight();
	Velocity = FVector::VectorPlaneProject(Velocity, CurrentFloor.HitResult.ImpactNormal);
}

void UAegisCharacterMovementComponent::StartGroundSlam()
{
	bSlamming = true;
	Velocity = FVector(0.f, 0.f, -Tuning->GroundSlamSpeed);

	if (AegisMoveDebug())
	{
		UE_LOG(LogAegisGameplay, Log, TEXT("[Move] Ground slam"));
	}
	OnGroundSlamStarted.Broadcast();
}

void UAegisCharacterMovementComponent::ProcessLanded(const FHitResult& Hit, float RemainingTime, int32 Iterations)
{
	const float FallHeight = UpdatedComponent ? FallApexZ - static_cast<float>(UpdatedComponent->GetComponentLocation().Z) : 0.f;
	const bool bWasSlam = bSlamming;

	bSlamming = false;
	JumpsUsed = 0;
	bCoyoteAvailable = false;
	if (bInSlideJump)
	{
		LastSlideJumpLandTime = LocalTime;
		bInSlideJump = false;
	}

	Super::ProcessLanded(Hit, RemainingTime, Iterations);

	// GDD §4.2: no fall damage; 600+ cm or a slam makes a shock wave.
	LastFallHeight = FallHeight;
	const bool bShockwave = Tuning && (bWasSlam || FallHeight >= Tuning->ShockwaveMinFallHeight);
	if (bShockwave)
	{
		TriggerShockwave(bWasSlam, FallHeight);
	}
	OnLandedFrom.Broadcast(FallHeight, bShockwave);

	// Holding the slide key on landing: slide if fast enough, else crouch.
	if (Tuning && bSlideHeld && IsMovingOnGround() && !IsSliding())
	{
		bWantsToCrouch = true;
		if (Velocity.Size2D() >= Tuning->SlideMinEnterSpeed)
		{
			StartSlide();
		}
	}
}

float UAegisCharacterMovementComponent::GetShockwavePowerForHeight(float FallHeight) const
{
	if (!Tuning || Tuning->ShockwaveFullPowerHeight <= Tuning->ShockwaveMinFallHeight)
	{
		return 0.f;
	}
	return FMath::Clamp((FallHeight - Tuning->ShockwaveMinFallHeight) / (Tuning->ShockwaveFullPowerHeight - Tuning->ShockwaveMinFallHeight), 0.f, 1.f);
}

void UAegisCharacterMovementComponent::TriggerShockwave(bool bFromSlam, float FallHeight)
{
	const float HalfHeight = CharacterOwner ? CharacterOwner->GetCapsuleComponent()->GetScaledCapsuleHalfHeight() : 0.f;
	const FVector Feet = UpdatedComponent->GetComponentLocation() - FVector(0.f, 0.f, HalfHeight);
	// Not in GDD (Karahan 13.12.2026): stronger and wider with the fall height.
	LastShockwavePower = GetShockwavePowerForHeight(FallHeight);
	LastShockwaveRadius = Tuning->ShockwaveRadius * FMath::Lerp(1.f, Tuning->ShockwaveMaxRadiusScale, LastShockwavePower);

	if (AegisMoveDebug())
	{
		UE_LOG(LogAegisGameplay, Log, TEXT("[Move] Shock wave %s fall=%.0f power=%.2f radius=%.0f"), bFromSlam ? TEXT("(slam)") : TEXT("(fall)"), FallHeight, LastShockwavePower, LastShockwaveRadius);
		DrawDebugSphere(GetWorld(), Feet, LastShockwaveRadius, 24, FColor::Orange, false, 2.f);
	}
	OnLandingShockwave.Broadcast(Feet, LastShockwaveRadius, bFromSlam);
	if (bFromSlam && CharacterOwner && CharacterOwner->IsPlayerControlled())
	{
		UAegisDetectionComponent::ReportNoise(this, Feet, EAegisNoiseType::GroundSlam, CharacterOwner);   // GDD §4.9: 2000 cm
	}
}

// ---------------------------------------------------------------- dash

void UAegisCharacterMovementComponent::DashPressed()
{
	if (!Tuning || !UpdatedComponent || DashCharges <= 0 || IsDashing() || IsMantling())
	{
		return;
	}

	// GDD §4.2: in the move direction, not the look direction; forward if there is no input.
	FVector Direction = GetCurrentAcceleration().GetSafeNormal2D();
	if (Direction.IsNearlyZero())
	{
		Direction = UpdatedComponent->GetForwardVector().GetSafeNormal2D();
	}

	DashDirection = Direction;
	DashElapsed = 0.f;
	bDashFromGround = IsMovingOnGround();
	bSlamming = false;
	--DashCharges;

	SetAegisMode(EAegisMoveMode::Dash);

	if (AegisMoveDebug())
	{
		UE_LOG(LogAegisGameplay, Log, TEXT("[Move] Dash charges left=%d"), DashCharges);
	}
	OnDashStarted.Broadcast();
	if (CharacterOwner && CharacterOwner->IsPlayerControlled())
	{
		UAegisDetectionComponent::ReportNoise(this, UpdatedComponent->GetComponentLocation(), EAegisNoiseType::Dash, CharacterOwner);   // GDD §4.9: 800 cm
	}
}

void UAegisCharacterMovementComponent::PhysDash(float DeltaTime, int32 Iterations)
{
	if (DeltaTime < MIN_TICK_TIME)
	{
		return;
	}

	// Only the part of this frame that is still inside the dash moves at dash speed.
	const float Remaining = Tuning->DashDuration - DashElapsed;
	const float Step = FMath::Min(DeltaTime, FMath::Max(Remaining, 0.f));
	DashElapsed += DeltaTime;

	Velocity = DashDirection * (Tuning->DashDistance / FMath::Max(Tuning->DashDuration, KINDA_SMALL_NUMBER));   // no gravity during the dash

	if (Step > 0.f)
	{
		++Iterations;
		const FVector Delta = Velocity * Step;
		FHitResult Hit(1.f);
		SafeMoveUpdatedComponent(Delta, UpdatedComponent->GetComponentQuat(), true, Hit);
		if (Hit.IsValidBlockingHit())
		{
			HandleImpact(Hit, Step, Delta);
			SlideAlongSurface(Delta, 1.f - Hit.Time, Hit.Normal, Hit, true);
		}
	}

	if (DashElapsed >= Tuning->DashDuration)
	{
		EndDash();
		StartNewPhysics(DeltaTime - Step, Iterations);
	}
}

void UAegisCharacterMovementComponent::EndDash()
{
	Velocity = DashDirection * Tuning->DashExitSpeed;   // fall speed stays zero (GDD: an air dash resets the fall)
	SetMovementMode(MOVE_Falling);
	if (bDashFromGround)
	{
		// A dash that started on the ground and left a ledge still gets the first jump.
		bCoyoteAvailable = true;
		LeftGroundTime = LocalTime;
	}
}

// ---------------------------------------------------------------- mantle

bool UAegisCharacterMovementComponent::TryStartMantle()
{
	if (!CharacterOwner || !UpdatedComponent || !(IsFalling() || MovementMode == MOVE_Walking))
	{
		return false;
	}

	// Only while pushing toward where we look.
	const FVector InputDirection = GetCurrentAcceleration().GetSafeNormal2D();
	const FVector Forward = UpdatedComponent->GetForwardVector().GetSafeNormal2D();
	if (InputDirection.IsNearlyZero() || FVector::DotProduct(InputDirection, Forward) < 0.5f)
	{
		return false;
	}

	const UCapsuleComponent* Capsule = CharacterOwner->GetCapsuleComponent();
	const float Radius = Capsule->GetScaledCapsuleRadius();
	const float HalfHeight = Capsule->GetScaledCapsuleHalfHeight();
	const FVector Location = UpdatedComponent->GetComponentLocation();
	const float FeetZ = Location.Z - HalfHeight;
	const float HandZ = FeetZ + Tuning->MantleHandHeight;
	const float MaxTopZ = HandZ + Tuning->MantleReachAboveHand;

	FCollisionQueryParams Params(SCENE_QUERY_STAT(AegisMantle), false, CharacterOwner);
	const ECollisionChannel Channel = UpdatedComponent->GetCollisionObjectType();
	UWorld* World = GetWorld();

	// 1) A wall right in front, just above step height (lower things are normal steps).
	const FVector WallStart(Location.X, Location.Y, FeetZ + MaxStepHeight + 5.f);
	const FVector WallEnd = WallStart + Forward * (Radius + Tuning->MantleCheckDistance);
	FHitResult WallHit;
	if (!World->LineTraceSingleByChannel(WallHit, WallStart, WallEnd, Channel, Params) || WallHit.ImpactNormal.Z > 0.3f)
	{
		return false;
	}

	// 2) The top of that wall, no higher than the reach above the hands.
	const FVector Into = -WallHit.ImpactNormal.GetSafeNormal2D();
	const FVector TopStart = FVector(WallHit.ImpactPoint.X, WallHit.ImpactPoint.Y, MaxTopZ + 1.f) + Into * (Radius + 5.f);
	const FVector TopEnd(TopStart.X, TopStart.Y, FeetZ + MaxStepHeight);
	FHitResult TopHit;
	if (!World->LineTraceSingleByChannel(TopHit, TopStart, TopEnd, Channel, Params) || TopHit.bStartPenetrating || !IsWalkable(TopHit))
	{
		return false;
	}

	// 3) The capsule must fit on top and on the way up.
	const FVector Target = TopHit.ImpactPoint + FVector(0.f, 0.f, HalfHeight + 2.f);
	const FVector UpPoint(Location.X, Location.Y, Target.Z);
	const FCollisionShape Shape = Capsule->GetCollisionShape();
	if (World->OverlapBlockingTestByChannel(Target, FQuat::Identity, Channel, Shape, Params) ||
		World->OverlapBlockingTestByChannel(UpPoint, FQuat::Identity, Channel, Shape, Params))
	{
		return false;
	}

	MantleStart = Location;
	MantleUp = UpPoint;
	MantleTarget = Target;
	MantleElapsed = 0.f;
	Velocity = FVector::ZeroVector;
	bSlamming = false;
	SetAegisMode(EAegisMoveMode::Mantle);

	if (AegisMoveDebug())
	{
		UE_LOG(LogAegisGameplay, Log, TEXT("[Move] Mantle ledge=%.0f cm above feet"), TopHit.ImpactPoint.Z - FeetZ);
		DrawDebugCapsule(World, Target, HalfHeight, Radius, FQuat::Identity, FColor::Green, false, 2.f);
	}
	OnMantleStarted.Broadcast();
	return true;
}

void UAegisCharacterMovementComponent::PhysMantle(float DeltaTime, int32 Iterations)
{
	if (DeltaTime < MIN_TICK_TIME)
	{
		return;
	}

	MantleElapsed += DeltaTime;
	const float Alpha = FMath::Clamp(MantleElapsed / Tuning->MantleDuration, 0.f, 1.f);
	const float UpShare = Tuning->MantleUpPortion;

	const FVector NewLocation = Alpha < UpShare
		? FMath::Lerp(MantleStart, MantleUp, Alpha / UpShare)
		: FMath::Lerp(MantleUp, MantleTarget, (Alpha - UpShare) / (1.f - UpShare));

	// Path was checked when the mantle started, so no sweep here.
	UpdatedComponent->SetWorldLocation(NewLocation, false, nullptr, ETeleportType::None);
	Velocity = FVector::ZeroVector;

	if (Alpha >= 1.f)
	{
		SetMovementMode(MOVE_Walking);
		JumpsUsed = 0;
	}
}
