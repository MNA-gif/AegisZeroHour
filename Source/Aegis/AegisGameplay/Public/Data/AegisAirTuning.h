// GDD §7.1 / §7.2 / §7.3 chapter atmosphere, §19.7 (Karahan 22.12.2026) · what the air of a chapter is full of: rain, snow or
// sand round the camera, splashes, drops on the screen and on the weapon. One asset per chapter (DA_Air_Ch1, ...).

#pragma once

#include "CoreMinimal.h"
#include "Engine/DataAsset.h"
#include "AegisAirTuning.generated.h"

class UMaterialInterface;
class UStaticMesh;

/** One kind of thing in the air: rain streaks, flakes, sheets of mist, scraps. One draw call each. */
USTRUCT(BlueprintType)
struct FAegisAirLayer
{
	GENERATED_BODY()

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Layer") TObjectPtr<UMaterialInterface> Material;
	/** Edge of the box that wraps round the camera. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Layer", meta = (Units = "cm")) float Box = 2400.f;
	/** Share of the chapter's wind (X, Y = sideways, Z = fall). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Layer") FVector WindShare = FVector::OneVector;
	/** Only there from this amount of weather on (0 = always): the thick sheets of a sandstorm. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Layer", meta = (ClampMin = "0")) float FromAmount = 0.f;
};

UCLASS(BlueprintType)
class AEGISGAMEPLAY_API UAegisAirTuning : public UDataAsset
{
	GENERATED_BODY()

public:
	// ---------- Particles round the camera ----------
	/** Quads placed by the material (Tools/Content/Models/build_particle_meshes.py). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Volume") TObjectPtr<UStaticMesh> VolumeMesh;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Volume") TArray<FAegisAirLayer> Layers;
	/** Fall (Z) and world wind (X, Y). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Volume", meta = (Units = "cm/s")) FVector Wind = FVector(250.f, 180.f, -2900.f);
	/** Extra wind that always blows into the player's face, whichever way they look. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Volume", meta = (Units = "cm/s")) float TowardPlayer = 1100.f;
	/** How long that wind needs to turn after the player. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Volume", meta = (ClampMin = "0.05", Units = "s")) float TurnTime = 0.9f;
	/** Gusts: share of the wind that comes and goes, and roughly how often. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Volume", meta = (ClampMin = "0", ClampMax = "1")) float GustShare = 0.45f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Volume", meta = (ClampMin = "0.5", Units = "s")) float GustPeriod = 5.f;
	/** Rain stops at the roofs by the height map in the material; without one the whole volume fades under a roof. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Volume") bool bFadeUnderRoof = false;
	/** Anything higher than this above the player is no shelter (a wing, a crane). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Volume", meta = (Units = "cm")) float RoofHeight = 3000.f;

	// ---------- Splashes ----------
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Splash") TObjectPtr<UStaticMesh> SplashMesh;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Splash") TObjectPtr<UMaterialInterface> SplashMaterial;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Splash", meta = (Units = "cm")) float SplashBox = 1800.f;

	// ---------- Screen ----------
	/** Post process: drops that run down the visor (snow: frost at the rim). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Screen") TObjectPtr<UMaterialInterface> LensMaterial;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Screen", meta = (ClampMin = "0", ClampMax = "1")) float LensAmount = 0.55f;
	/** Added while the player looks up into it. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Screen", meta = (ClampMin = "0", ClampMax = "1")) float LensLookUp = 0.45f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Screen", meta = (ClampMin = "0.1", Units = "s")) float LensInTime = 1.5f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Screen", meta = (ClampMin = "0.1", Units = "s")) float LensDryTime = 5.f;

	// ---------- Weapon and arms ----------
	/** Overlay on the first-person meshes: beads that run down, or snow. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Weapon") TObjectPtr<UMaterialInterface> BodyMaterial;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Weapon", meta = (ClampMin = "0.1", Units = "s")) float BodyInTime = 4.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Weapon", meta = (ClampMin = "0.1", Units = "s")) float BodyDryTime = 12.f;
};
