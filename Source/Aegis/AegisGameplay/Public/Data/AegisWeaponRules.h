// GDD §4.10 Weapon system (general) · rules shared by all weapons [AYAR] (DA_WeaponRules)

#pragma once

#include "CoreMinimal.h"
#include "Engine/DataAsset.h"
#include "AegisWeaponRules.generated.h"

UCLASS(BlueprintType)
class AEGISGAMEPLAY_API UAegisWeaponRules : public UPrimaryDataAsset
{
	GENERATED_BODY()

public:
	/** Weapon switch time. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Rules", meta = (ClampMin = "0", Units = "s"))
	float SwitchTime = 0.25f;

	/** At most this many weapons are carried (slots 1-5). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Rules", meta = (ClampMin = "1"))
	int32 MaxWeapons = 5;

	/** Universal magazine pickup: share that goes to the held weapon's pool (the rest to the other pool). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Rules", meta = (ClampMin = "0", ClampMax = "1"))
	float UniversalAmmoHeldPoolShare = 0.6f;

	/** GDD §4.2: spread multiplier while sliding (more accurate as a reward). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Rules", meta = (ClampMin = "0"))
	float SlideSpreadMultiplier = 0.85f;

	/** Not in GDD: how fast the aim zoom FOV blends. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Rules", meta = (ClampMin = "0"))
	float AimZoomInterpSpeed = 15.f;

	/** Not in GDD (fps-shooter skill): while zoomed, look speed x tan(aim FOV/2) / tan(hip FOV/2), so the crosshair crosses
	 *  a target at the same screen speed as at the hip. 1 = full formula, 0 = off (same speed zoomed and unzoomed). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Rules", meta = (ClampMin = "0", ClampMax = "1"))
	float AimLookScaleStrength = 1.f;

	/** Not in GDD: first-person depth scale of the held weapon and arms (smaller = drawn closer to the eye, so it does
	 *  not sink into walls). Times the nearest visible forearm part (~25 cm) it must stay above the 5 cm near plane. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "View", meta = (ClampMin = "0.01", ClampMax = "1"))
	float ViewModelDepthScale = 0.45f;

	/** Not in GDD (Karahan 22.12.2026): the same scale while aiming. The stock lies right under the eye then: with the hip
	 *  value the near plane cut it open and the player looked into the model. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "View", meta = (ClampMin = "0.01", ClampMax = "1"))
	float ViewModelAimDepthScale = 0.7f;

	/** GDD §21.3: horizontal field of view the weapon and hands are drawn with (steady while the world's changes: sprint, zoom, settings).
	 *  During a move on an enemy it eases to the world's, so the hands meet the body. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "View", meta = (ClampMin = "30", ClampMax = "120", Units = "deg"))
	float ViewModelFov = 74.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "View", meta = (ClampMin = "30", ClampMax = "120", Units = "deg"))
	float ViewModelAimFov = 60.f;

	/** GDD §19.4: bullet holes per surface (DA_BulletHoles). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Impacts") TObjectPtr<class UAegisBulletHoleSettings> BulletHoles;
};
