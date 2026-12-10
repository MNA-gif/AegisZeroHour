// GDD §4.9 Stealth · detection model and alarm state numbers [AYAR] (DA_DetectionTuning): light, stance, fill speed, noise radii, alarm timers.
// GDD numbers: dark sight range 1200 cm, crouch x0.5 / run x1.0 / slide-dash x1.5, noise radii 500 / 4000 / 800 / 2000 cm,
// alarm timers Suspicious 15 s, Search 60 s, Combat 45 s without contact.
// Everything else is Not in GDD. The sight range and cone (2500 cm, 70 degrees) live in each DA_Enemy_*.

#pragma once

#include "CoreMinimal.h"
#include "Engine/DataAsset.h"
#include "AegisDetectionTuning.generated.h"

/** GDD §4.9 noise sources. */
UENUM(BlueprintType)
enum class EAegisNoiseType : uint8
{
	Gunshot,
	SuppressedGunshot,
	Dash,
	GroundSlam
};

UCLASS(BlueprintType)
class AEGISGAMEPLAY_API UAegisDetectionTuning : public UPrimaryDataAsset
{
	GENERATED_BODY()

public:
	// ---------- Light (GDD §4.9; M1 decision: designer-placed AAegisLightVolume) ----------

	/** Sight range when the player stands in full darkness (light level 0). Lit = the enemy's SightRadius; in between is blended. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Light", meta = (ClampMin = "0", Units = "cm"))
	float DarkSightRadius = 1200.f;

	/** Light level where no light volume is (1 = lit, 0 = dark). Not in GDD. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Light", meta = (ClampMin = "0", ClampMax = "1"))
	float DefaultLightLevel = 1.f;

	/** GDD "light is a multiplier": fill speed x this in full darkness, x1 when lit (blended). Not in GDD. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Light", meta = (ClampMin = "0", ClampMax = "1"))
	float DarkFillMultiplier = 0.5f;

	// ---------- Stance (GDD §4.9) ----------

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Stance", meta = (ClampMin = "0"))
	float CrouchMultiplier = 0.5f;

	/** Standing, walking and running. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Stance", meta = (ClampMin = "0"))
	float RunMultiplier = 1.f;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Stance", meta = (ClampMin = "0"))
	float SlideDashMultiplier = 1.5f;

	// ---------- Meter (Not in GDD) ----------

	/** Inside this distance the meter fills in FillTimeNear. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Meter", meta = (ClampMin = "0", Units = "cm"))
	float NearDistance = 500.f;

	/** Seconds to fill the meter (0 -> 1) up close, standing, lit. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Meter", meta = (ClampMin = "0.01", Units = "s"))
	float FillTimeNear = 0.5f;

	/** Seconds to fill the meter at the edge of the sight range (blended in between). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Meter", meta = (ClampMin = "0.01", Units = "s"))
	float FillTimeFar = 3.f;

	/** From this meter value the arc is yellow (suspicious); white below it, red when full (detected). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Meter", meta = (ClampMin = "0", ClampMax = "1"))
	float SuspiciousThreshold = 0.5f;

	/** The meter starts to go down this long after the last sight or noise. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Meter", meta = (ClampMin = "0", Units = "s"))
	float DrainDelay = 2.f;

	/** Meter lost per second while draining. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Meter", meta = (ClampMin = "0"))
	float DrainPerSecond = 0.2f;

	/** A full red arc stays this long after detection, then hides. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Meter", meta = (ClampMin = "0", Units = "s"))
	float DetectedShowTime = 2.f;

	// ---------- Noise (GDD §4.9) ----------

	/** Meter added by one heard noise. Not in GDD. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Noise", meta = (ClampMin = "0", ClampMax = "1"))
	float NoiseGain = 0.5f;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Noise", meta = (ClampMin = "0", Units = "cm"))
	float GunshotNoiseRadius = 4000.f;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Noise", meta = (ClampMin = "0", Units = "cm"))
	float SuppressedGunshotNoiseRadius = 500.f;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Noise", meta = (ClampMin = "0", Units = "cm"))
	float DashNoiseRadius = 800.f;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Noise", meta = (ClampMin = "0", Units = "cm"))
	float GroundSlamNoiseRadius = 2000.f;

	// ---------- Alarm states (GDD §4.9) ----------

	/** Suspicious -> Hidden after this long without a new sight or noise. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Alarm", meta = (ClampMin = "0", Units = "s"))
	float SuspiciousTimeout = 15.f;

	/** Search -> Suspicious after this long (a new corpse starts it again). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Alarm", meta = (ClampMin = "0", Units = "s"))
	float SearchTimeout = 60.f;

	/** Combat -> Search after this long without contact (seeing the player or being hit); shared by the whole zone. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Alarm", meta = (ClampMin = "0", Units = "s"))
	float CombatNoContactTimeout = 45.f;

	/** Search walks to random points this far around the search centre. Not in GDD. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Alarm", meta = (ClampMin = "0", Units = "cm"))
	float SearchRadius = 1500.f;

	/** Search: stand this long at each point before the next one. Not in GDD. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Alarm", meta = (ClampMin = "0", Units = "s"))
	float SearchPointWait = 2.f;

	/** Hidden: stand this long at each patrol stop before the next one. Not in GDD. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Patrol", meta = (ClampMin = "0", Units = "s"))
	float PatrolStopWait = 2.5f;

	/** Hidden, after a search: a guard without a route walks back to its post if it is farther than this. Not in GDD. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Patrol", meta = (ClampMin = "0", Units = "cm"))
	float ReturnToPostDistance = 150.f;

	/** Suspicious / Search: the walk ends this close to the point. Not in GDD. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Alarm", meta = (ClampMin = "0", Units = "cm"))
	float InvestigateAcceptRadius = 120.f;

	/** GDD "a seen corpse -> Search": a body killed outside Combat stays this long so it can be found. Not in GDD. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Alarm", meta = (ClampMin = "0", Units = "s"))
	float StealthCorpseLifeSpan = 90.f;

	// ---------- Flashlight (GDD §4.9: Suspicious "turns its flashlight on"; also on in Search). Not in GDD look values. ----------

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Flashlight", meta = (ClampMin = "0")) float FlashlightIntensity = 40000.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Flashlight") FLinearColor FlashlightColor = FLinearColor(1.f, 0.95f, 0.8f, 1.f);
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Flashlight", meta = (ClampMin = "0", Units = "cm")) float FlashlightRange = 1800.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Flashlight", meta = (ClampMin = "0", ClampMax = "80", Units = "deg")) float FlashlightConeDegrees = 22.f;
	/** Light position on the body (forward, right, up from the actor centre) and pitch down. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Flashlight") FVector FlashlightOffset = FVector(30.f, 15.f, 50.f);
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Flashlight", meta = (Units = "deg")) float FlashlightPitch = -12.f;

	// ---------- Fuse boxes (GDD §4.9) ----------

	/** GDD: hold E 1.5 s. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Fuse", meta = (ClampMin = "0", Units = "s"))
	float FuseHoldTime = 1.5f;

	/** Light level of the box's volumes while off (0 = dark: sight 2500 -> 1200 cm, GDD "sight range -50 %"). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Fuse", meta = (ClampMin = "0", ClampMax = "1"))
	float FuseOffLightLevel = 0.f;

	/** GDD: "1-2 enemies come to check the box" (random in this range, nearest first). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Fuse", meta = (ClampMin = "0")) int32 FuseCheckersMin = 1;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Fuse", meta = (ClampMin = "0")) int32 FuseCheckersMax = 2;

	/** Only enemies this close notice the lights going out. Not in GDD. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Fuse", meta = (ClampMin = "0", Units = "cm"))
	float FuseCheckRadius = 3000.f;

	float GetNoiseRadius(EAegisNoiseType Type) const
	{
		switch (Type)
		{
		case EAegisNoiseType::Gunshot: return GunshotNoiseRadius;
		case EAegisNoiseType::SuppressedGunshot: return SuppressedGunshotNoiseRadius;
		case EAegisNoiseType::Dash: return DashNoiseRadius;
		case EAegisNoiseType::GroundSlam: return GroundSlamNoiseRadius;
		default: return 0.f;
		}
	}
};
