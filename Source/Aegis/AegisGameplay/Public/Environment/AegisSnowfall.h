// GDD §7.2 Atmosfer · AAegisSnowfall: snow and ice crystals in the air around the camera (Chapter 2). Flakes are instanced
// meshes that drift with the wind, swirl, and wrap round a box that follows the camera, so a few thousand of them fill
// the view at any speed. One actor per area: the blizzard over the snowfield and down the shaft (streaks in the wind,
// hidden under a roof), slow ice dust inside the facility. It also drives the cold visor: frost on the visor edges and
// the player's breath fogging it every few seconds (GDD: "Oyuncunun nefesi vizörde buğu yapar"); the HUD draws it.

#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "AegisSnowfall.generated.h"

class UInstancedStaticMeshComponent;
class UStaticMesh;
class UMaterialInterface;

UCLASS()
class AEGISGAMEPLAY_API AAegisSnowfall : public AActor
{
	GENERATED_BODY()

public:
	AAegisSnowfall();
	virtual void Tick(float DeltaSeconds) override;

	/** World box where this snowfall shows (the camera must be inside). Zero extent = everywhere. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Aegis|Snow") FVector AreaCenter = FVector::ZeroVector;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Aegis|Snow") FVector AreaExtent = FVector::ZeroVector;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Aegis|Snow", meta = (ClampMin = "16", ClampMax = "12000")) int32 FlakeCount = 3000;
	/** Size of the box round the camera the flakes wrap in (cm). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Aegis|Snow") FVector BoxSize = FVector(2600.f, 2600.f, 1600.f);
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Aegis|Snow", meta = (Units = "cm/s")) float FallSpeed = 280.f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Aegis|Snow") FVector Wind = FVector(420.f, 160.f, 0.f);
	/** Gusts: the wind swells by this factor over GustPeriod seconds. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Aegis|Snow") float GustStrength = 0.6f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Aegis|Snow", meta = (Units = "s")) float GustPeriod = 7.f;
	/** Swirl of each flake (cm/s). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Aegis|Snow") float Turbulence = 90.f;
	/** Flake size (cm) and how much the speed stretches it into a streak. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Aegis|Snow") float FlakeSize = 2.4f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Aegis|Snow") float StreakPerSpeed = 0.006f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Aegis|Snow") bool bHideUnderRoof = true;
	/** Anything higher than this above the camera is no shelter (the wing of the cargo plane). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Aegis|Snow", meta = (Units = "cm")) float RoofHeight = 700.f;
	/** 0..1: how strongly the visor frosts over while the camera is in this area. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Aegis|Snow", meta = (ClampMin = "0", ClampMax = "1")) float VisorFrost = 0.6f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Aegis|Snow", meta = (Units = "s")) float BreathPeriod = 4.2f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Aegis|Snow") TObjectPtr<UStaticMesh> FlakeMesh;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Aegis|Snow") TObjectPtr<UMaterialInterface> FlakeMaterial;

	UFUNCTION(BlueprintPure, Category = "Aegis|Snow") bool IsActiveForCamera() const { return bActive; }
	UFUNCTION(BlueprintPure, Category = "Aegis|Snow") int32 GetVisibleFlakes() const { return bActive ? Pos.Num() : 0; }
	/** Visor frost (0..1) and breath fog (0..1) for the HUD: the strongest snowfall the camera is in. */
	UFUNCTION(BlueprintPure, Category = "Aegis|Snow", meta = (WorldContext = "WorldContext"))
	static void GetVisorCold(const UObject* WorldContext, float& OutFrost, float& OutBreath);

protected:
	virtual void BeginPlay() override;

	UPROPERTY(VisibleAnywhere, Category = "Aegis|Snow") TObjectPtr<UInstancedStaticMeshComponent> Flakes;

private:
	bool CameraInArea(const FVector& Cam) const;
	TArray<FVector> Pos;
	TArray<float> Phase;
	TArray<FTransform> Xf;
	bool bActive = false;
	bool bSheltered = false;
	float NextShelterCheck = 0.f;
	float Frost = 0.f;
	float Time = 0.f;
};
