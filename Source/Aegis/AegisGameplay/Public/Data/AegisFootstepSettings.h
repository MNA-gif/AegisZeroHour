// GDD §10 Sound · footstep surfaces: which sounds a step makes on each physical surface (metal deck, wet concrete, planks, water).
// Project Settings > Game > Aegis Footsteps. The surface comes from the physical material under the feet (PM_Surface_*).

#pragma once

#include "CoreMinimal.h"
#include "Chaos/ChaosEngineInterface.h"
#include "Engine/DeveloperSettings.h"
#include "AegisFootstepSettings.generated.h"

class USoundBase;

USTRUCT(BlueprintType)
struct FAegisSurfaceFootsteps
{
	GENERATED_BODY()

	UPROPERTY(EditAnywhere, Config, Category = "Footsteps") TEnumAsByte<EPhysicalSurface> Surface = SurfaceType_Default;

	/** Replace the enemy's own step sounds on this surface (e.g. wading in water). Empty = keep them. */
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

	static const UAegisFootstepSettings* Get() { return GetDefault<UAegisFootstepSettings>(); }
	const FAegisSurfaceFootsteps* Find(EPhysicalSurface Surface) const;
};
