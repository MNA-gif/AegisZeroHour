// GDD §4.2 Movement system · look of the landing shock wave: crack decal, dust / water ring, debris, flash, sound.
// Not in GDD (Karahan 13.12.2026): the strength of the look follows the shock wave power (fall height, 0..1).

#pragma once

#include "CoreMinimal.h"
#include "Engine/DataAsset.h"
#include "AegisSlamFXSettings.generated.h"

class UStaticMesh;
class UMaterialInterface;
class USoundBase;

UCLASS(BlueprintType)
class AEGISGAMEPLAY_API UAegisSlamFXSettings : public UDataAsset
{
	GENERATED_BODY()

public:
	// ---------- Ring (flat disc on the floor, 100 cm radius) + dust wall (open cylinder, 100 cm radius and height) ----------
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Ring") TObjectPtr<UStaticMesh> RingMesh;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Ring") TObjectPtr<UStaticMesh> WallMesh;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Ring") TObjectPtr<UMaterialInterface> DustRingMaterial;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Ring") TObjectPtr<UMaterialInterface> DustWallMaterial;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Ring") TObjectPtr<UMaterialInterface> WaterRingMaterial;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Ring") TObjectPtr<UMaterialInterface> WaterWallMaterial;
	/** The ring reaches the shock wave radius in this time (ease out), then fades. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Ring", meta = (ClampMin = "0.05", Units = "s")) float RingTime = 0.55f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Ring", meta = (ClampMin = "0.05", Units = "s")) float RingFadeTime = 0.45f;
	/** The dust wall rolls out slower and hangs in the air. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Ring", meta = (ClampMin = "0.05", Units = "s")) float WallTime = 1.1f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Ring", meta = (ClampMin = "0", ClampMax = "2")) float WallRadiusShare = 0.85f;
	/** Wall height at power 0 / 1, cm. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Ring", meta = (ClampMin = "0")) float WallHeightMin = 100.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Ring", meta = (ClampMin = "0")) float WallHeightMax = 280.f;

	// ---------- Debris (concrete bits; water drops on water) ----------
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Debris") TArray<TObjectPtr<UStaticMesh>> DebrisMeshes;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Debris") TObjectPtr<UMaterialInterface> DebrisMaterial;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Debris") TObjectPtr<UStaticMesh> WaterDropMesh;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Debris") TObjectPtr<UMaterialInterface> WaterDropMaterial;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Debris", meta = (ClampMin = "0")) int32 DebrisCountMin = 10;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Debris", meta = (ClampMin = "0")) int32 DebrisCountMax = 32;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Debris", meta = (ClampMin = "0")) float DebrisSpeedMin = 300.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Debris", meta = (ClampMin = "0")) float DebrisSpeedMax = 950.f;
	/** Mesh scale range (the debris meshes are about 10 cm). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Debris", meta = (ClampMin = "0")) float DebrisScaleMin = 0.35f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Debris", meta = (ClampMin = "0")) float DebrisScaleMax = 1.4f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Debris", meta = (ClampMin = "0.1", Units = "s")) float DebrisLife = 2.2f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Debris", meta = (ClampMin = "0")) float DebrisGravity = 1800.f;

	// ---------- Crack decal (not on water) ----------
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Crack") TObjectPtr<UMaterialInterface> CrackDecal;
	/** Crack radius = shock wave radius x this. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Crack", meta = (ClampMin = "0")) float CrackSizeShare = 0.5f;
	/** Smallest crack (a slam from low height still cracks the floor), cm radius. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Crack", meta = (ClampMin = "0")) float CrackSizeMin = 130.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Crack", meta = (ClampMin = "0")) float CrackDepth = 80.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Crack", meta = (ClampMin = "0", Units = "s")) float CrackLife = 20.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Crack", meta = (ClampMin = "0", Units = "s")) float CrackFadeTime = 4.f;

	// ---------- Flash (hot light at the impact) ----------
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Flash") FLinearColor FlashColor = FLinearColor(1.f, 0.62f, 0.3f);
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Flash", meta = (ClampMin = "0")) float FlashIntensityMin = 6000.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Flash", meta = (ClampMin = "0")) float FlashIntensityMax = 22000.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Flash", meta = (ClampMin = "0.01", Units = "s")) float FlashTime = 0.16f;

	// ---------- Sound + camera ----------
	/** Hydraulic "puff" + impact (GDD §4.2). Louder and deeper with power. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Sound") TObjectPtr<USoundBase> ShockSound;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Sound", meta = (ClampMin = "0")) float VolumeMin = 0.8f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Sound", meta = (ClampMin = "0")) float VolumeMax = 1.3f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Sound", meta = (ClampMin = "0.1")) float PitchMin = 1.05f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Sound", meta = (ClampMin = "0.1")) float PitchMax = 0.82f;
	/** Camera shake = FeelTuning SlamShake x lerp(min, max, power). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Sound", meta = (ClampMin = "0")) float ShakeScaleMin = 0.8f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Sound", meta = (ClampMin = "0")) float ShakeScaleMax = 1.6f;

	/** Floors with this actor or component tag (or a water physics volume) get the water look. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Water") FName WaterTag = TEXT("Water");
};
