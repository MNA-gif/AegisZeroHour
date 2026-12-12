// GDD §4.3 / §4.2 / §4.8 Game feel · DA_FeelTuning: hit feedback, camera kicks, hit-stop, movement juice. All values are Not in GDD (feel values).
// The player falls back to the class defaults when no asset is set, so the feel always works.

#pragma once

#include "CoreMinimal.h"
#include "Engine/DataAsset.h"
#include "Sound/SoundBase.h"
#include "NiagaraSystem.h"
#include "AegisFeelTuning.generated.h"

UCLASS(BlueprintType)
class AEGISGAMEPLAY_API UAegisFeelTuning : public UPrimaryDataAsset
{
	GENERATED_BODY()

public:
	// ---------- Hit confirmation ----------
	/** FOV kick (degrees, added, decays) on a normal / head / kill hit. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Hit", meta = (ClampMin = "0")) float HitFovPunch = 0.4f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Hit", meta = (ClampMin = "0")) float HeadshotFovPunch = 0.9f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Hit", meta = (ClampMin = "0")) float KillFovPunch = 2.2f;
	/** FOV punch recovery speed (1/s, exponential). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Hit", meta = (ClampMin = "0.1")) float FovPunchRecovery = 12.f;
	/** Real-time freeze when a shot kills (0 = off). Skipped while Chrono-Reflex runs. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Hit", meta = (ClampMin = "0", Units = "s")) float KillHitStop = 0.045f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Hit", meta = (ClampMin = "0", Units = "s")) float HeadshotKillHitStop = 0.07f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Hit", meta = (ClampMin = "0", Units = "s")) float GloryKillHitStop = 0.12f;
	/** World time scale during hit-stop. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Hit", meta = (ClampMin = "0.01", ClampMax = "1")) float HitStopTimeScale = 0.04f;
	/** Camera shake strength (degrees) from a kill. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Hit", meta = (ClampMin = "0")) float KillShake = 0.35f;

	// ---------- Marker on the crosshair (HUD) ----------
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Marker", meta = (ClampMin = "0", Units = "s")) float MarkerTime = 0.18f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Marker", meta = (ClampMin = "0", Units = "s")) float KillMarkerTime = 0.4f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Marker") FLinearColor MarkerColor = FLinearColor(1.f, 1.f, 1.f, 1.f);
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Marker") FLinearColor HeadshotMarkerColor = FLinearColor(1.f, 0.85f, 0.1f, 1.f);
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Marker") FLinearColor KillMarkerColor = FLinearColor(1.f, 0.15f, 0.1f, 1.f);
	/** Armor plate hit (GDD armor shedding): blue. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Marker") FLinearColor ArmorMarkerColor = FLinearColor(0.3f, 0.7f, 1.f, 1.f);
	/** Weak point hit: yellow. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Marker") FLinearColor WeakPointMarkerColor = FLinearColor(1.f, 0.9f, 0.1f, 1.f);

	// ---------- Shots ----------
	/** Camera shake per degree of weapon recoil. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Shot", meta = (ClampMin = "0")) float ShotShakePerRecoil = 0.25f;
	/** Shake decay (1/s). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Shot", meta = (ClampMin = "0.1")) float ShakeDecay = 14.f;
	/** Camera shake per point of damage taken (degrees), capped. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Shot", meta = (ClampMin = "0")) float DamageShakePerPoint = 0.04f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Shot", meta = (ClampMin = "0")) float MaxShake = 2.5f;

	// ---------- Movement juice (dash / slide / double jump / landing) ----------
	/** Dash: FOV widening (decays back), camera roll toward the dash side, shake. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Movement", meta = (ClampMin = "0")) float DashFov = 14.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Movement", meta = (ClampMin = "0")) float DashRoll = 4.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Movement", meta = (ClampMin = "0")) float DashShake = 0.5f;
	/** Slide start / double jump / landing kicks. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Movement", meta = (ClampMin = "0")) float SlideStartFov = 5.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Movement", meta = (ClampMin = "0")) float DoubleJumpFov = 4.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Movement", meta = (ClampMin = "0")) float SlamShake = 2.f;
	/** Speed lines: overlay shows above this speed (cm/s) and is full at SpeedLinesFullSpeed. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Movement", meta = (ClampMin = "0")) float SpeedLinesStartSpeed = 900.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Movement", meta = (ClampMin = "1")) float SpeedLinesFullSpeed = 1500.f;
	/** Ghost / trail effect of the dash (HUD edge streak time). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Movement", meta = (ClampMin = "0", Units = "s")) float DashStreakTime = 0.28f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Movement") FLinearColor DashStreakColor = FLinearColor(0.4f, 0.85f, 1.f, 0.55f);

	// ---------- Glory kill (GDD §4.8 execution feel) ----------
	/** The player slides to the enemy in this time (replaces the old teleport). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "GloryKill", meta = (ClampMin = "0.01", Units = "s")) float GloryKillLungeTime = 0.18f;
	/** The killing blow lands at this share of GloryKillDuration. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "GloryKill", meta = (ClampMin = "0", ClampMax = "1")) float GloryKillStrikeAt = 0.55f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "GloryKill", meta = (ClampMin = "0")) float GloryKillFovPunch = 7.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "GloryKill", meta = (ClampMin = "0")) float GloryKillShake = 1.4f;
	/** GDD §4.8: back to the old look direction in 0.15 s. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "GloryKill", meta = (ClampMin = "0", Units = "s")) float GloryKillBlendBack = 0.15f;
	/** Camera dip (pitch down, degrees) and roll per variant 0..5 (front a/b, back a/b, air a/b). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "GloryKill") TArray<FVector2D> GloryKillVariantDipRoll = { FVector2D(-12.f, 4.f), FVector2D(-9.f, -5.f), FVector2D(-14.f, 7.f), FVector2D(-10.f, -7.f), FVector2D(-28.f, 3.f), FVector2D(-24.f, -3.f) };

	// ---------- Sounds + effects (assets; empty = silent) ----------
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Audio") TObjectPtr<USoundBase> HitSound;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Audio") TObjectPtr<USoundBase> HeadshotSound;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Audio") TObjectPtr<USoundBase> KillSound;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Audio") TObjectPtr<USoundBase> ArmorHitSound;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Audio") TObjectPtr<USoundBase> WeakPointSound;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Audio") TObjectPtr<USoundBase> DashSound;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Audio") TObjectPtr<USoundBase> SlideSound;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Audio") TObjectPtr<USoundBase> DoubleJumpSound;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Audio") TObjectPtr<USoundBase> LandSound;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Audio") TObjectPtr<USoundBase> SlamSound;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Audio") TObjectPtr<USoundBase> PlateBreakSound;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Effects") TObjectPtr<UNiagaraSystem> DashFX;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Effects") TObjectPtr<UNiagaraSystem> DoubleJumpFX;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Effects") TObjectPtr<UNiagaraSystem> SlamFX;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Effects") TObjectPtr<UNiagaraSystem> SlideFX;
};
