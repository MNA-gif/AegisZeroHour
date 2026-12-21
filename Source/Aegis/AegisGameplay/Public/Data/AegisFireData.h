// GDD §11 Visual direction (§7.1 burning port) · UAegisFireData: look of a burning fire (barrel fire, fuel burning on water).
// Not in GDD (Karahan 21.12.2026): the chapter "fires" were bare point lights; AAegisFireFX draws real flames from this.

#pragma once

#include "CoreMinimal.h"
#include "Engine/DataAsset.h"
#include "AegisFireData.generated.h"

class UMaterialInterface;
class UStaticMesh;

UCLASS(BlueprintType)
class AEGISGAMEPLAY_API UAegisFireData : public UPrimaryDataAsset
{
	GENERATED_BODY()

public:
	// ---------- Flames (camera-facing cards with an animated flame material: "Seed", "Intensity") ----------
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Flames") TObjectPtr<UMaterialInterface> FlameMaterial;
	/** Flame cards per fire at Radius 0; a wider fire (Radius) gets one more per FlamesPerMetre of radius. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Flames", meta = (ClampMin = "1")) int32 FlameCount = 4;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Flames", meta = (ClampMin = "0")) float FlamesPerMetre = 2.5f;
	/** Card width / height (cm) at Scale 1; each card varies by +-FlameSizeJitter. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Flames", meta = (ClampMin = "1", Units = "cm")) float FlameWidth = 70.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Flames", meta = (ClampMin = "1", Units = "cm")) float FlameHeight = 120.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Flames", meta = (ClampMin = "0", ClampMax = "1")) float FlameSizeJitter = 0.3f;
	/** Card brightness ("Intensity"); keep it near the level's exposure or the flames burn out to white. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Flames", meta = (ClampMin = "0")) float FlameIntensity = 6.f;

	// ---------- Smoke column ----------
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Smoke") TObjectPtr<UMaterialInterface> SmokeMaterial;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Smoke", meta = (ClampMin = "0")) int32 SmokeCards = 3;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Smoke", meta = (ClampMin = "1", Units = "cm")) float SmokeSize = 260.f;
	/** Height of the lowest smoke card above the flames (cm) and the step between cards. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Smoke", meta = (Units = "cm")) float SmokeBase = 150.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Smoke", meta = (Units = "cm")) float SmokeStep = 170.f;

	// ---------- Embers ----------
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Embers") TObjectPtr<UStaticMesh> EmberMesh;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Embers") TObjectPtr<UMaterialInterface> EmberMaterial;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Embers", meta = (ClampMin = "0")) int32 EmberCount = 18;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Embers", meta = (ClampMin = "0", Units = "cm/s")) float EmberRiseSpeed = 160.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Embers", meta = (ClampMin = "0", Units = "cm/s")) float EmberDrift = 45.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Embers", meta = (ClampMin = "0.1", Units = "s")) float EmberLife = 2.2f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Embers", meta = (ClampMin = "0", Units = "cm")) float EmberSize = 1.2f;
	/** Embers are only moved while a player is this close (cm). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Embers", meta = (ClampMin = "0", Units = "cm")) float EmberTickDistance = 5000.f;

	// ---------- Light ----------
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Light") FLinearColor LightColor = FLinearColor(1.f, 0.42f, 0.12f);
	/** Average intensity (candelas) at Scale 1 and the flicker around it (share, 0..1) and its speed (1/s). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Light", meta = (ClampMin = "0", Units = "cd")) float LightIntensity = 30.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Light", meta = (ClampMin = "0", ClampMax = "1")) float FlickerAmount = 0.35f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Light", meta = (ClampMin = "0")) float FlickerSpeed = 9.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Light", meta = (ClampMin = "0", Units = "cm")) float LightRadius = 900.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Light", meta = (Units = "cm")) float LightHeight = 70.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Light", meta = (ClampMin = "0")) float VolumetricScattering = 0.25f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Light") bool bCastShadows = true;
};
