// GDD §4.2 Movement system · tuning values [AYAR]
// The real values live in DA_MovementTuning. The defaults below are only safe fallbacks (GDD §16.1.3).
// Fields marked "Not in GDD" have no number in the GDD yet; they start from a play-test guess.

#pragma once

#include "CoreMinimal.h"
#include "Engine/DataAsset.h"
#include "AegisMovementTuning.generated.h"

UCLASS(BlueprintType)
class AEGISGAMEPLAY_API UAegisMovementTuning : public UPrimaryDataAsset
{
	GENERATED_BODY()

public:
	// ---------- Ground ----------

	/** Default run speed, cm/s. There is no walk mode; the player always runs. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Ground", meta = (ClampMin = "0", Units = "cm/s"))
	float RunSpeed = 950.f;

	/** Stealth walk (crouch) speed, cm/s. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Ground", meta = (ClampMin = "0", Units = "cm/s"))
	float CrouchSpeed = 400.f;

	/** Ground acceleration, cm/s^2. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Ground", meta = (ClampMin = "0"))
	float GroundAcceleration = 6000.f;

	/** Not in GDD (feel, Nebil 13.12.2026: "Ultrakill-native"): turning friction on the ground. Higher = the velocity
	 *  follows a new input direction faster (UE default 8 felt like sliding on ice). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Ground", meta = (ClampMin = "0"))
	float GroundFriction = 14.f;

	/** Not in GDD: deceleration when the move keys are released, cm/s^2 (stops in a few frames). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Ground", meta = (ClampMin = "0"))
	float BrakingDeceleration = 9000.f;

	/** Not in GDD: friction factor while braking (UE default 2). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Ground", meta = (ClampMin = "0"))
	float BrakingFrictionFactor = 1.f;

	/** Not in GDD: gravity scale. Heavier gravity + faster jumps keep the same jump height with less floating. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Air", meta = (ClampMin = "0.1"))
	float GravityScale = 1.75f;

	// ---------- Air / jump ----------

	/** Share of direction change allowed in the air (0..1). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Air", meta = (ClampMin = "0", ClampMax = "1"))
	float AirControl = 0.65f;

	/** Time after leaving a ledge in which the first jump is still allowed. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Air", meta = (ClampMin = "0", Units = "s"))
	float CoyoteTime = 0.12f;

	/** A jump press is kept this long before landing. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Air", meta = (ClampMin = "0", Units = "s"))
	float JumpBufferTime = 0.10f;

	/** Z speed of the first jump, cm/s. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Air", meta = (ClampMin = "0", Units = "cm/s"))
	float FirstJumpZVelocity = 480.f;

	/** Z speed of the second (air) jump, cm/s. Vertical speed is reset first. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Air", meta = (ClampMin = "0", Units = "cm/s"))
	float SecondJumpZVelocity = 560.f;

	/** Jumps before landing (first + double jump). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Air", meta = (ClampMin = "1"))
	int32 MaxJumpCount = 2;

	// ---------- Jet glide (Not in GDD, Emrecan 22.12.2026: hold Space while falling from a height to float down) ----------

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Glide")
	bool bGlideEnabled = true;

	/** The glide opens only when the ground is at least this far below the feet, so a normal jump never floats. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Glide", meta = (ClampMin = "0", Units = "cm"))
	float GlideMinHeight = 280.f;

	/** It opens once the player falls at least this fast, cm/s. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Glide", meta = (ClampMin = "0", Units = "cm/s"))
	float GlideStartFallSpeed = 60.f;

	/** Sink speed while gliding, cm/s. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Glide", meta = (ClampMin = "1", Units = "cm/s"))
	float GlideFallSpeed = 330.f;

	/** How hard the jets catch a fast fall, cm/s^2 (soft catch, not a dead stop). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Glide", meta = (ClampMin = "1"))
	float GlideBrake = 4200.f;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Glide", meta = (ClampMin = "0", ClampMax = "1"))
	float GlideAirControl = 1.f;

	/** Horizontal speed limit while gliding, cm/s; faster entries (dash, slide-jump) ease down to it. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Glide", meta = (ClampMin = "0", Units = "cm/s"))
	float GlideMaxSpeed = 820.f;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Glide", meta = (ClampMin = "0"))
	float GlideSpeedEase = 900.f;

	// ---------- Mantle ----------

	/** Ledges up to this height above the hands are climbed automatically. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Mantle", meta = (ClampMin = "0", Units = "cm"))
	float MantleReachAboveHand = 120.f;

	/** Mantle animation time. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Mantle", meta = (ClampMin = "0.01", Units = "s"))
	float MantleDuration = 0.35f;

	/** Not in GDD: hand height above the feet, cm. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Mantle", meta = (ClampMin = "0", Units = "cm"))
	float MantleHandHeight = 140.f;

	/** Not in GDD: how far in front of the capsule a wall is looked for, cm. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Mantle", meta = (ClampMin = "0", Units = "cm"))
	float MantleCheckDistance = 30.f;

	/** Not in GDD: share of the mantle time spent going up before moving forward. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Mantle", meta = (ClampMin = "0.05", ClampMax = "0.95"))
	float MantleUpPortion = 0.6f;

	// ---------- Slide ----------

	/** Slide starts only at or above this horizontal speed, cm/s. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Slide", meta = (ClampMin = "0", Units = "cm/s"))
	float SlideMinEnterSpeed = 600.f;

	/** Instant push when the slide starts, cm/s. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Slide", meta = (ClampMin = "0", Units = "cm/s"))
	float SlideEntryBoost = 350.f;

	/** The slide continues while the key is held and speed stays at or above this, cm/s. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Slide", meta = (ClampMin = "0", Units = "cm/s"))
	float SlideMinSpeed = 350.f;

	/** Not in GDD ("very low friction"): slide deceleration on flat ground, cm/s^2. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Slide", meta = (ClampMin = "0"))
	float SlideFriction = 250.f;

	/** Speed bonus for each chained slide-jump (0.05 = +5 %). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Slide", meta = (ClampMin = "0"))
	float SlideJumpChainBonus = 0.05f;

	/** Max horizontal speed of slides and slide-jump chains, cm/s. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Slide", meta = (ClampMin = "0", Units = "cm/s"))
	float SlideJumpMaxSpeed = 1500.f;

	/** Not in GDD: a slide-jump counts as chained if the last slide-jump landed this recently. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Slide", meta = (ClampMin = "0", Units = "s"))
	float SlideJumpChainWindow = 0.4f;

	/** Camera drop while sliding (and crouching), cm. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Slide", meta = (ClampMin = "0", Units = "cm"))
	float SlideCameraDrop = 40.f;

	/** Camera side tilt while sliding, degrees. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Slide", meta = (Units = "deg"))
	float SlideCameraTilt = 3.f;

	/** Not in GDD: how fast the camera tilt blends in and out. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Slide", meta = (ClampMin = "0"))
	float SlideCameraTiltSpeed = 12.f;

	// ---------- Dash ----------

	/** Horizontal dash distance, cm. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Dash", meta = (ClampMin = "0", Units = "cm"))
	float DashDistance = 750.f;

	/** Dash time. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Dash", meta = (ClampMin = "0.01", Units = "s"))
	float DashDuration = 0.18f;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Dash", meta = (ClampMin = "1"))
	int32 DashCharges = 2;

	/** Time to refill one charge. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Dash", meta = (ClampMin = "0", Units = "s"))
	float DashRechargeTime = 1.2f;

	/** GDD §4.6: dash charge time while in Overdrive (State.Overdrive.Active). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Dash", meta = (ClampMin = "0", Units = "s"))
	float DashRechargeTimeOverdrive = 0.8f;

	/** The first part of the dash gives damage immunity (i-frame). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Dash", meta = (ClampMin = "0", Units = "s"))
	float DashInvulnerableTime = 0.15f;

	/** Not in GDD: horizontal speed kept when the dash ends, cm/s. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Dash", meta = (ClampMin = "0", Units = "cm/s"))
	float DashExitSpeed = 950.f;

	// ---------- Ground slam and landing shock wave ----------

	/** Hydraulic slam: downward speed, cm/s. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Slam", meta = (ClampMin = "0", Units = "cm/s"))
	float GroundSlamSpeed = 2500.f;

	/** Falls from this height or more make a shock wave, cm. There is no fall damage. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Slam", meta = (ClampMin = "0", Units = "cm"))
	float ShockwaveMinFallHeight = 600.f;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Slam", meta = (ClampMin = "0", Units = "cm"))
	float ShockwaveRadius = 400.f;

	/** Damage at the center / at the edge (applied by the damage system, M0 step 4). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Slam", meta = (ClampMin = "0"))
	float ShockwaveDamageCenter = 40.f;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Slam", meta = (ClampMin = "0"))
	float ShockwaveDamageEdge = 15.f;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Slam", meta = (ClampMin = "0", Units = "s"))
	float ShockwaveStaggerTime = 0.8f;

	// Not in GDD (Karahan 13.12.2026): the shock wave grows with the fall height. At ShockwaveMinFallHeight (and for a
	// slam started low) the GDD values hold (power 0); at ShockwaveFullPowerHeight and above, power 1.
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Slam", meta = (ClampMin = "0", Units = "cm"))
	float ShockwaveFullPowerHeight = 2400.f;

	/** Radius and damage multipliers at power 1. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Slam", meta = (ClampMin = "1"))
	float ShockwaveMaxRadiusScale = 1.75f;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Slam", meta = (ClampMin = "1"))
	float ShockwaveMaxDamageScale = 2.f;

	/** Enemies near the centre are thrown up and out (cm/s at power 0 / 1, less toward the edge; bosses are not). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Slam", meta = (ClampMin = "0"))
	float ShockwaveLaunchMin = 260.f;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Slam", meta = (ClampMin = "0"))
	float ShockwaveLaunchMax = 820.f;

	/** Loose physics objects, gibs and corpses get this velocity change at the centre (cm/s, x (1 + power)). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Slam", meta = (ClampMin = "0"))
	float ShockwavePhysicsImpulse = 700.f;
};
