// GDD §4.2 Movement system · UAegisCharacterMovementComponent
// Run, double jump, coyote time, jump buffer, slide (+ slide-jump chain), dash (charges + i-frame),
// hydraulic ground slam, landing shock wave, automatic mantle. Every number comes from UAegisMovementTuning.
// Single-player game (GDD §1.4), so there is no network prediction for the custom modes.

#pragma once

#include "CoreMinimal.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "AegisCharacterMovementComponent.generated.h"

class UAegisMovementTuning;

UENUM(BlueprintType)
enum class EAegisMoveMode : uint8
{
	None = 0,
	Slide,
	Dash,
	Mantle
};

DECLARE_DYNAMIC_MULTICAST_DELEGATE_OneParam(FAegisJumpedSignature, int32, JumpIndex);
DECLARE_DYNAMIC_MULTICAST_DELEGATE(FAegisMoveEventSignature);
DECLARE_DYNAMIC_MULTICAST_DELEGATE_OneParam(FAegisGlideSignature, bool, bGliding);
DECLARE_DYNAMIC_MULTICAST_DELEGATE_ThreeParams(FAegisShockwaveSignature, FVector, Location, float, Radius, bool, bFromSlam);
DECLARE_DYNAMIC_MULTICAST_DELEGATE_TwoParams(FAegisLandedSignature, float, FallHeight, bool, bShockwave);

UCLASS()
class AEGISGAMEPLAY_API UAegisCharacterMovementComponent : public UCharacterMovementComponent
{
	GENERATED_BODY()

public:
	UAegisCharacterMovementComponent();

	/** Applies DA_MovementTuning (speeds, crouch height, dash charges). */
	void SetTuning(const UAegisMovementTuning* InTuning);
	const UAegisMovementTuning* GetTuning() const { return Tuning; }
	/** DashRechargeTime, or the Overdrive value while State.Overdrive.Active is on (GDD §4.6). */
	float GetDashRechargeTime() const;

	// Input entry points, called by the character.
	void JumpPressed();
	void JumpReleased() { bJumpHeld = false; }
	void SlidePressed();
	void SlideReleased();
	void DashPressed();

	UFUNCTION(BlueprintPure, Category = "Aegis|Movement") bool IsSliding() const;
	UFUNCTION(BlueprintPure, Category = "Aegis|Movement") bool IsDashing() const;
	UFUNCTION(BlueprintPure, Category = "Aegis|Movement") bool IsMantling() const;
	UFUNCTION(BlueprintPure, Category = "Aegis|Movement") bool IsGroundSlamming() const { return bSlamming; }
	/** Not in GDD (Emrecan 22.12.2026): floating down on the suit jets, Space held. */
	UFUNCTION(BlueprintPure, Category = "Aegis|Movement") bool IsGliding() const { return bGliding; }
	/** GDD §4.2: the first part of a dash ignores damage. */
	UFUNCTION(BlueprintPure, Category = "Aegis|Movement") bool IsDashInvulnerable() const;
	UFUNCTION(BlueprintPure, Category = "Aegis|Movement") int32 GetDashCharges() const { return DashCharges; }
	/** 0..1 progress of the charge that is filling (for the HUD notches). */
	UFUNCTION(BlueprintPure, Category = "Aegis|Movement") float GetDashRechargeAlpha() const;
	/** Tuning dash charges + Dash Cell mod (GDD §4.12). */
	UFUNCTION(BlueprintPure, Category = "Aegis|Movement") int32 GetMaxDashCharges() const;
	UFUNCTION(BlueprintPure, Category = "Aegis|Movement") int32 GetJumpsUsed() const { return JumpsUsed; }

	UPROPERTY(BlueprintAssignable, Category = "Aegis|Movement") FAegisJumpedSignature OnJumped;
	UPROPERTY(BlueprintAssignable, Category = "Aegis|Movement") FAegisMoveEventSignature OnSlideStarted;
	UPROPERTY(BlueprintAssignable, Category = "Aegis|Movement") FAegisMoveEventSignature OnSlideEnded;
	UPROPERTY(BlueprintAssignable, Category = "Aegis|Movement") FAegisMoveEventSignature OnDashStarted;
	UPROPERTY(BlueprintAssignable, Category = "Aegis|Movement") FAegisMoveEventSignature OnGroundSlamStarted;
	UPROPERTY(BlueprintAssignable, Category = "Aegis|Movement") FAegisMoveEventSignature OnMantleStarted;
	UPROPERTY(BlueprintAssignable, Category = "Aegis|Movement") FAegisGlideSignature OnGlideChanged;
	/** Landing from 600+ cm or after a ground slam. Damage is applied by the damage system (M0 step 4). */
	UPROPERTY(BlueprintAssignable, Category = "Aegis|Movement") FAegisShockwaveSignature OnLandingShockwave;
	/** Every landing (fall height from the apex, cm; true when it made a shock wave). */
	UPROPERTY(BlueprintAssignable, Category = "Aegis|Movement") FAegisLandedSignature OnLandedFrom;
	/** The last shock wave: power 0..1 by fall height, radius (before armor mods) and fall height. */
	UFUNCTION(BlueprintPure, Category = "Aegis|Movement") float GetLastShockwavePower() const { return LastShockwavePower; }
	UFUNCTION(BlueprintPure, Category = "Aegis|Movement") float GetLastShockwaveRadius() const { return LastShockwaveRadius; }
	UFUNCTION(BlueprintPure, Category = "Aegis|Movement") float GetLastFallHeight() const { return LastFallHeight; }
	/** Power 0..1 a landing from this height would have. */
	UFUNCTION(BlueprintPure, Category = "Aegis|Movement") float GetShockwavePowerForHeight(float FallHeight) const;

	// UCharacterMovementComponent
	virtual void TickComponent(float DeltaTime, ELevelTick TickType, FActorComponentTickFunction* ThisTickFunction) override;
	virtual bool IsMovingOnGround() const override;
	virtual float GetMaxSpeed() const override;
	/** Slows from outside (GDD §5.3 Cryo Juggernaut aura: x0.7). The strongest slow counts. */
	void SetSpeedMultiplier(FName Source, float Mult) { SpeedMultipliers.Add(Source, Mult); }
	void ClearSpeedMultiplier(FName Source) { SpeedMultipliers.Remove(Source); }
	UFUNCTION(BlueprintPure, Category = "Aegis|Movement") float GetExternalSpeedMultiplier() const;
	virtual void ProcessLanded(const FHitResult& Hit, float RemainingTime, int32 Iterations) override;
	virtual FVector NewFallVelocity(const FVector& InitialVelocity, const FVector& Gravity, float DeltaTime) const override;

protected:
	TMap<FName, float> SpeedMultipliers;
	virtual void PhysCustom(float DeltaTime, int32 Iterations) override;
	virtual void OnMovementModeChanged(EMovementMode PreviousMovementMode, uint8 PreviousCustomMode) override;
	virtual void UpdateCharacterStateBeforeMovement(float DeltaSeconds) override;

private:
	bool IsCustomMode(EAegisMoveMode Mode) const;
	void SetAegisMode(EAegisMoveMode Mode);

	bool TryJump();
	void UpdateGlide(float DeltaTime);
	bool HasGlideHeight() const;

	void StartSlide();
	void StopSlide();
	bool CanKeepSliding() const;
	void PhysSlide(float DeltaTime, int32 Iterations);

	void StartGroundSlam();
	void TriggerShockwave(bool bFromSlam, float FallHeight);

	void EndDash();
	void PhysDash(float DeltaTime, int32 Iterations);

	bool TryStartMantle();
	void PhysMantle(float DeltaTime, int32 Iterations);

	UPROPERTY(Transient)
	TObjectPtr<const UAegisMovementTuning> Tuning;

	/** Own clock (scaled by the owner's time dilation, so Chrono-Reflex compensation also covers it). */
	double LocalTime = 0.0;

	// Jump
	int32 JumpsUsed = 0;
	bool bJumpBuffered = false;
	double JumpPressTime = 0.0;
	bool bCoyoteAvailable = false;
	double LeftGroundTime = 0.0;
	bool bLeavingGroundByJump = false;
	float FallApexZ = 0.f;

	// Jet glide
	bool bJumpHeld = false;
	bool bGliding = false;

	// Slide
	bool bSlideHeld = false;
	bool bInSlideJump = false;
	double LastSlideJumpLandTime = -1000.0;

	// Slam
	bool bSlamming = false;
	float LastShockwavePower = 0.f;
	float LastShockwaveRadius = 0.f;
	float LastFallHeight = 0.f;

	// Dash
	int32 DashCharges = 0;
	float DashRechargeProgress = 0.f;
	float DashElapsed = 0.f;
	FVector DashDirection = FVector::ForwardVector;
	bool bDashFromGround = false;

	// Mantle
	float MantleElapsed = 0.f;
	FVector MantleStart = FVector::ZeroVector;
	FVector MantleUp = FVector::ZeroVector;
	FVector MantleTarget = FVector::ZeroVector;
};
