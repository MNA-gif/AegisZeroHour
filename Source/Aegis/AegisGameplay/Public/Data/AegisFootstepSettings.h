// GDD §10 Sound · footstep surfaces: which sounds a step makes on each physical surface (metal deck, wet concrete, planks, water).
// Project Settings > Game > Aegis Footsteps. The surface comes from the physical material under the feet (PM_Surface_*).

#pragma once

#include "CoreMinimal.h"
#include "Chaos/ChaosEngineInterface.h"
#include "Engine/DeveloperSettings.h"
#include "Sound/SoundAttenuation.h"
#include "AegisFootstepSettings.generated.h"

class USoundBase;

USTRUCT(BlueprintType)
struct FAegisSurfaceFootsteps
{
	GENERATED_BODY()

	UPROPERTY(EditAnywhere, Config, Category = "Footsteps") TEnumAsByte<EPhysicalSurface> Surface = SurfaceType_Default;

	/** The steps on this surface, one picked at random. */
	UPROPERTY(EditAnywhere, Config, Category = "Footsteps") TArray<TSoftObjectPtr<USoundBase>> Sounds;

	/** Played on top of the step (metal ring, plank thud, rain splash); one picked at random. */
	UPROPERTY(EditAnywhere, Config, Category = "Footsteps") TArray<TSoftObjectPtr<USoundBase>> Layer;

	/** Multiplies the step volume on this surface. */
	UPROPERTY(EditAnywhere, Config, Category = "Footsteps", meta = (ClampMin = "0")) float Volume = 1.f;

	/** Layer volume, relative to the step. */
	UPROPERTY(EditAnywhere, Config, Category = "Footsteps", meta = (ClampMin = "0")) float LayerVolume = 0.7f;
};

UCLASS(Config = Game, DefaultConfig, meta = (DisplayName = "Aegis Footsteps"))
class AEGISGAMEPLAY_API UAegisFootstepSettings : public UDeveloperSettings
{
	GENERATED_BODY()

public:
	UAegisFootstepSettings();
	virtual FName GetCategoryName() const override { return TEXT("Game"); }

	UPROPERTY(EditAnywhere, Config, Category = "Footsteps") TArray<FAegisSurfaceFootsteps> Surfaces;

	/** How far below the feet the ground is searched for its surface. */
	UPROPERTY(EditAnywhere, Config, Category = "Footsteps", meta = (ClampMin = "1", Units = "cm")) float TraceDepth = 60.f;

	/** Used for ground without a surface type of its own. */
	UPROPERTY(EditAnywhere, Config, Category = "Footsteps") TEnumAsByte<EPhysicalSurface> FallbackSurface = SurfaceType2;

	/** Small random differences between two steps. */
	UPROPERTY(EditAnywhere, Config, Category = "Footsteps", meta = (ClampMin = "0", ClampMax = "0.3")) float PitchSpread = 0.04f;
	UPROPERTY(EditAnywhere, Config, Category = "Footsteps", meta = (ClampMin = "0", ClampMax = "0.5")) float VolumeSpread = 0.14f;

	/** Giants (UAegisEnemyData::StepWeight): this layer on top, the surface sound pitched down. */
	UPROPERTY(EditAnywhere, Config, Category = "Heavy") TArray<TSoftObjectPtr<USoundBase>> HeavySounds;
	UPROPERTY(EditAnywhere, Config, Category = "Heavy", meta = (ClampMin = "0.3", ClampMax = "1")) float HeavySurfacePitch = 0.78f;
	/** Camera shake (degrees) of a full-weight step right next to the player, gone at HeavyShakeRadius. */
	UPROPERTY(EditAnywhere, Config, Category = "Heavy", meta = (ClampMin = "0")) float HeavyShake = 0.28f;
	UPROPERTY(EditAnywhere, Config, Category = "Heavy", meta = (ClampMin = "1", Units = "cm")) float HeavyShakeRadius = 1400.f;

	/** Landing on both feet (any character), and how loud the surface under it is. */
	UPROPERTY(EditAnywhere, Config, Category = "Footsteps") TArray<TSoftObjectPtr<USoundBase>> LandSounds;
	UPROPERTY(EditAnywhere, Config, Category = "Footsteps", meta = (ClampMin = "0")) float LandSurfaceVolume = 0.6f;

	/** Foot contact from the pose: a foot is up above FootUpShare of its own lift and lands below FootDownShare. */
	UPROPERTY(EditAnywhere, Config, Category = "Pose", meta = (ClampMin = "0", Units = "cm")) float MinFootLift = 6.f;
	UPROPERTY(EditAnywhere, Config, Category = "Pose", meta = (ClampMin = "0", ClampMax = "1")) float FootUpShare = 0.45f;
	UPROPERTY(EditAnywhere, Config, Category = "Pose", meta = (ClampMin = "0", ClampMax = "1")) float FootDownShare = 0.16f;
	/** Shortest time between two steps of one character, s. */
	UPROPERTY(EditAnywhere, Config, Category = "Pose", meta = (ClampMin = "0", Units = "s")) float MinStepInterval = 0.16f;

	/** Everybody but the player: brings the steps up to the level of the rain and the voices (measured in the game). */
	UPROPERTY(EditAnywhere, Config, Category = "Footsteps", meta = (ClampMin = "0")) float WorldVolume = 3.2f;

	/** Emre. */
	UPROPERTY(EditAnywhere, Config, Category = "Companion", meta = (ClampMin = "0")) float CompanionVolume = 0.4f;
	UPROPERTY(EditAnywhere, Config, Category = "Companion") TSoftObjectPtr<class USoundAttenuation> CompanionAttenuation = TSoftObjectPtr<USoundAttenuation>(FSoftObjectPath(TEXT("/Game/Aegis/Audio/Mix/ATT_Footstep.ATT_Footstep")));

	// ---------- The player ----------
	/** Suit and gear moving with every step. */
	UPROPERTY(EditAnywhere, Config, Category = "Player") TArray<TSoftObjectPtr<USoundBase>> GearSounds;
	UPROPERTY(EditAnywhere, Config, Category = "Player") TArray<TSoftObjectPtr<USoundBase>> JumpSounds;
	UPROPERTY(EditAnywhere, Config, Category = "Player", meta = (ClampMin = "0")) float PlayerVolume = 1.7f;
	UPROPERTY(EditAnywhere, Config, Category = "Player", meta = (ClampMin = "0")) float PlayerGearVolume = 1.7f;
	UPROPERTY(EditAnywhere, Config, Category = "Player", meta = (ClampMin = "0")) float PlayerJumpVolume = 1.7f;
	/** Steps per second at crouch speed and at run speed (blended by the real speed). */
	UPROPERTY(EditAnywhere, Config, Category = "Player", meta = (ClampMin = "0.1")) float PlayerStepsCrouch = 1.75f;
	UPROPERTY(EditAnywhere, Config, Category = "Player", meta = (ClampMin = "0.1")) float PlayerStepsRun = 2.95f;
	UPROPERTY(EditAnywhere, Config, Category = "Player", meta = (ClampMin = "0")) float PlayerCrouchVolume = 0.32f;
	UPROPERTY(EditAnywhere, Config, Category = "Player", meta = (ClampMin = "0", Units = "cm/s")) float PlayerMinSpeed = 90.f;
	UPROPERTY(EditAnywhere, Config, Category = "Player", meta = (ClampMin = "0.1")) float PlayerBackRate = 0.9f;
	UPROPERTY(EditAnywhere, Config, Category = "Player", meta = (ClampMin = "0")) float PlayerBackVolume = 0.85f;
	UPROPERTY(EditAnywhere, Config, Category = "Player", meta = (ClampMin = "0.1")) float PlayerStrafeRate = 0.95f;
	UPROPERTY(EditAnywhere, Config, Category = "Player", meta = (ClampMin = "0")) float PlayerStrafeVolume = 0.92f;
	/** Landing volume for a small hop and from PlayerLandFullHeight on (600 cm and more is the shock wave). */
	UPROPERTY(EditAnywhere, Config, Category = "Player", meta = (ClampMin = "0")) float PlayerLandMinVolume = 0.7f;
	UPROPERTY(EditAnywhere, Config, Category = "Player", meta = (ClampMin = "0")) float PlayerLandMaxVolume = 1.5f;
	UPROPERTY(EditAnywhere, Config, Category = "Player", meta = (ClampMin = "1", Units = "cm")) float PlayerLandFullHeight = 500.f;

	static const UAegisFootstepSettings* Get() { return GetDefault<UAegisFootstepSettings>(); }
	const FAegisSurfaceFootsteps* Find(EPhysicalSurface Surface) const;
};
