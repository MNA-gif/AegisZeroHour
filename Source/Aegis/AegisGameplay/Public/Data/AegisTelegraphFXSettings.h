// GDD §5.3 Plasma Mortar / boss area attacks · look of the ground warning (projected ring decal) and of the blast
// when it goes off (Niagara explosion tinted by the attack colour, burning fuel for the fuel throw). Values: DA_TelegraphFX.
// Not in GDD (Nebil 20.12.2026): the warning was two flat engine cylinders; this replaces them.

#pragma once

#include "CoreMinimal.h"
#include "Engine/DataAsset.h"
#include "AegisTelegraphFXSettings.generated.h"

class UMaterialInterface;
class UNiagaraSystem;
class UAegisExplosiveData;
class UAegisFireData;
class USoundBase;
class USoundAttenuation;

UCLASS(BlueprintType)
class AEGISGAMEPLAY_API UAegisTelegraphFXSettings : public UDataAsset
{
	GENERATED_BODY()

public:
	// ---------- Warning ring (decal projected down onto the floor) ----------
	/** Decal material with the parameters Color (vector), Progress (0..1 fill), Blink (0..1) and Glow (scalar). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Ring") TObjectPtr<UMaterialInterface> DecalMaterial;
	/** Half height of the decal box: floors this far above or below the ground point still show the ring. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Ring", meta = (ClampMin = "10", Units = "cm")) float DecalDepth = 200.f;
	/** Brightness of the ring edge (Glow parameter). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Ring", meta = (ClampMin = "0")) float Glow = 6.f;
	/** The ring blinks fast in the last seconds before the blast. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Ring", meta = (ClampMin = "0", Units = "s")) float BlinkSeconds = 0.5f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Ring", meta = (ClampMin = "0.1")) float BlinkRate = 9.f;

	// ---------- Blast ----------
	/** Niagara system with the user parameters FlameDistance (float, cm), BurnDuration (float, s) and FlameColor (colour). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Blast") TObjectPtr<UNiagaraSystem> BlastSystem;
	/** FlameDistance = attack radius x this. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Blast", meta = (ClampMin = "0")) float BlastSizePerRadius = 1.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Blast", meta = (ClampMin = "0.1", Units = "s")) float BlastSeconds = 1.6f;
	/** Alpha of FlameColor (the pack's default is 0.25). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Blast", meta = (ClampMin = "0", ClampMax = "1")) float BlastColorAlpha = 0.25f;
	/** Pale attack colours (ice blue) burn almost white: the blast colour is pushed away from grey by this (1 = attack colour as is). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Blast", meta = (ClampMin = "0", ClampMax = "4")) float BlastSaturation = 1.8f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Blast") TObjectPtr<USoundBase> BlastSound;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Blast", meta = (ClampMin = "0")) float BlastVolume = 0.8f;

	/** The blast without BlastSystem (it lives in a marketplace pack outside the repo): our own fireball, tinted by the attack colour. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Blast") TSoftObjectPtr<UAegisExplosiveData> OwnBlast = TSoftObjectPtr<UAegisExplosiveData>(FSoftObjectPath(TEXT("/Game/Aegis/Data/DA_ExplosiveBarrel.DA_ExplosiveBarrel")));
	/** Attack radius (cm) at which our own fireball is as big as a barrel's. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Blast", meta = (ClampMin = "1", Units = "cm")) float OwnBlastRadius = 380.f;

	// ---------- Burning fuel (fuel throw only, look only: no damage) ----------
	/** The fuel fire without FireSystem (same reason): our own flames. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Fire") TSoftObjectPtr<UAegisFireData> OwnFire = TSoftObjectPtr<UAegisFireData>(FSoftObjectPath(TEXT("/Game/Aegis/Data/Environment/DA_Fire_BarrelWreck.DA_Fire_BarrelWreck")));
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Fire") TObjectPtr<UNiagaraSystem> FireSystem;
	/** Flames placed in the blast area: one in the middle, the rest on a circle at FireSpread x radius. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Fire", meta = (ClampMin = "0")) int32 FireCount = 4;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Fire", meta = (ClampMin = "0", ClampMax = "1")) float FireSpread = 0.55f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Fire", meta = (ClampMin = "0.1")) float FireScale = 1.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Fire", meta = (ClampMin = "0", Units = "s")) float FireSeconds = 4.f;
	/** Looping fire sound on the middle flame (3D). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Fire") TObjectPtr<USoundBase> FireSound;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Fire") TObjectPtr<USoundAttenuation> FireAttenuation;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Fire", meta = (ClampMin = "0")) float FireVolume = 0.35f;
};
