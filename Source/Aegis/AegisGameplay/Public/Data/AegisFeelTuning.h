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

	/** Death (Not in GDD, Emrecan 22.12.2026): the view sinks this far (cm) and tips over within DeathFallTime while the weapon drops out of view. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Death", meta = (ClampMin = "0", Units = "cm")) float DeathCameraDrop = 105.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Death") FRotator DeathCameraTilt = FRotator(9.f, -6.f, 34.f);
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Death", meta = (ClampMin = "0.05", Units = "s")) float DeathFallTime = 0.55f;
	/** Death: the weapon and the hands are gone from the picture after this long (s), before the view falls. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Death", meta = (ClampMin = "0.01", Units = "s")) float DeathWeaponDropTime = 0.12f;
	/** Camera shake is smooth noise at this speed (random values per frame looked like jitter, Karahan 22.12.2026). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Shot", meta = (ClampMin = "1", Units = "Hz")) float ShakeFrequency = 17.f;

	// ---------- Movement juice (dash / slide / double jump / landing) ----------
	/** Dash: FOV widening (decays back), camera roll toward the dash side, shake. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Movement", meta = (ClampMin = "0")) float DashFov = 14.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Movement", meta = (ClampMin = "0")) float DashRoll = 4.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Movement", meta = (ClampMin = "0")) float DashShake = 0.5f;
	/** Slide start / double jump / landing kicks. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Movement", meta = (ClampMin = "0")) float SlideStartFov = 5.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Movement", meta = (ClampMin = "0")) float DoubleJumpFov = 4.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Movement", meta = (ClampMin = "0")) float SlamShake = 2.f;
	/** GDD §4.2: landings under the shock wave height give a metallic step (LandSound) from this fall height, full volume at LandSoundFullHeight. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Movement", meta = (ClampMin = "0", Units = "cm")) float LandSoundMinHeight = 90.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Movement", meta = (ClampMin = "1", Units = "cm")) float LandSoundFullHeight = 500.f;
	/** Look of the landing shock wave (crack, ring, debris, flash, hydraulic puff). Empty = SlamFX / SlamSound only. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Movement") TObjectPtr<class UAegisSlamFXSettings> SlamFXSettings;
	/** GDD §4.2 slide: sparks from the floor all through the slide (one burst every this many seconds). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Movement", meta = (ClampMin = "0.02", Units = "s")) float SlideSparkInterval = 0.07f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Movement") TObjectPtr<class UNiagaraSystem> SlideSparkFX;

	// ---------- Jet glide (Not in GDD, Emrecan 22.12.2026) ----------
	/** One-shot when the jets open, and the air loop while they run (faded with the glide). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Glide") TObjectPtr<USoundBase> GlideStartSound;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Glide", meta = (ClampMin = "0", ClampMax = "4")) float GlideStartVolume = 0.55f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Glide") TObjectPtr<USoundBase> GlideLoopSound;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Glide", meta = (ClampMin = "0", ClampMax = "4")) float GlideLoopVolume = 0.6f;
	/** Puffs from the boots, one every GlideFXInterval seconds. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Glide") TObjectPtr<class UNiagaraSystem> GlideFX;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Glide", meta = (ClampMin = "0.05", Units = "s")) float GlideFXInterval = 0.32f;
	/** Wider view while gliding, degrees, and how fast every part of the glide look blends (1/s). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Glide", meta = (ClampMin = "0")) float GlideFov = 6.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Glide", meta = (ClampMin = "0.1")) float GlideBlendSpeed = 7.f;
	/** Jet light under the boots. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Glide") FLinearColor GlideLightColor = FLinearColor(0.35f, 0.75f, 1.f);
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Glide", meta = (ClampMin = "0")) float GlideLightIntensity = 1200.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Glide", meta = (ClampMin = "0", Units = "cm")) float GlideLightRadius = 900.f;

	// ---------- Upgrade feel (Not in GDD: "the upgraded weapon must feel stronger", Nebil 12.12.2026) ----------
	// Power level = number of active mods on the weapon (0..3). Each level adds these on top of the base feel.
	/** Shot pitch change per level (negative = deeper, heavier shot). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Upgrade") float UpgradeFirePitchPerLevel = -0.05f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Upgrade", meta = (ClampMin = "0")) float UpgradeFireVolumePerLevel = 0.12f;
	/** Extra low "power" layer on every shot; its volume = level x this. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Upgrade") TArray<TObjectPtr<USoundBase>> UpgradeShotLayer;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Upgrade", meta = (ClampMin = "0")) float UpgradeShotLayerVolumePerLevel = 0.3f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Upgrade", meta = (ClampMin = "0")) float UpgradeShotShakePerLevel = 0.25f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Upgrade", meta = (ClampMin = "0")) float UpgradeViewKickPerLevel = 0.15f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Upgrade", meta = (ClampMin = "0")) float UpgradeMuzzleLightPerLevel = 0.4f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Upgrade", meta = (ClampMin = "0")) float UpgradeHitFovPerLevel = 0.3f;
	/** Glowing power strips on top of the weapon, one per level. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Upgrade") FLinearColor UpgradeStripColor = FLinearColor(1.f, 0.55f, 0.1f);
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Upgrade", meta = (ClampMin = "0")) float UpgradeStripGlow = 12.f;
	/** Strip size: X = share of the weapon mesh length, Y = thickness (cm), Z = height (cm). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Upgrade") FVector UpgradeStripSize = FVector(0.1f, 0.3f, 1.8f);
	/** Where the first strip sits inside the weapon mesh bounds (0..1 per axis, barrel axis = Y for Lyra meshes; X 1 = the side the camera sees). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Upgrade") FVector UpgradeStripAnchor = FVector(1.f, 0.55f, 0.62f);
	/** Step between strips along the barrel axis, as a share of the mesh length (negative = toward the stock). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Upgrade") float UpgradeStripStep = -0.13f;
	/** Workbench: the install moment. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Upgrade") TObjectPtr<USoundBase> ModInstallSound;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Upgrade", meta = (ClampMin = "0", Units = "s")) float UpgradeBannerTime = 2.5f;
	/** Speed-line overlay on/off (Karahan 13.12.2026: off - read as a cheap effect while running; the dash keeps its FOV kick, roll and shake). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Movement") bool bSpeedLines = false;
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

	// ---------- Player hurt feedback (Nebil 20.12.2026: "hasar alınca geri bildirim yok", Doom style) ----------
	/** Kaelen's short pain grunts; one is picked at random (never the same twice in a row). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Hurt") TArray<TObjectPtr<USoundBase>> HurtGrunts;
	/** Grunts for a hit that takes at least HeavyHitDamage health. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Hurt") TArray<TObjectPtr<USoundBase>> HeavyHurtGrunts;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Hurt", meta = (ClampMin = "0")) float HeavyHitDamage = 25.f;
	/** Real seconds between two grunts (a grunt on every bullet is noise). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Hurt", meta = (ClampMin = "0", Units = "s")) float HurtGruntCooldown = 2.5f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Hurt", meta = (ClampMin = "0", ClampMax = "4")) float HurtGruntVolume = 0.9f;
	/** Metal tick when a hit lands on the player's plates. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Hurt") TObjectPtr<USoundBase> PlayerArmorHitSound;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Hurt", meta = (ClampMin = "0", ClampMax = "4")) float PlayerArmorHitVolume = 0.45f;
	/** Shortest real time between two armor ticks (shotgun pellets arrive in one frame). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Hurt", meta = (ClampMin = "0", Units = "s")) float PlayerArmorHitInterval = 0.08f;
	/** Crack when one of the player's plates breaks. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Hurt") TObjectPtr<USoundBase> PlayerPlateBreakSound;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Hurt", meta = (ClampMin = "0", ClampMax = "4")) float PlayerPlateBreakVolume = 0.9f;
	/** View punch away from the attacker: degrees per damage point, only for hits of at least HurtPunchMinDamage. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Hurt", meta = (ClampMin = "0")) float HurtPunchPerPoint = 0.08f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Hurt", meta = (ClampMin = "0")) float HurtPunchMinDamage = 12.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Hurt", meta = (ClampMin = "0", Units = "deg")) float MaxHurtPunch = 3.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Hurt", meta = (ClampMin = "0.1")) float HurtPunchRecovery = 9.f;
	/** Low health state below this part of max health: heartbeat, breathing, red pulse, pale colours, muffled world. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Hurt", meta = (ClampMin = "0", ClampMax = "1")) float LowHealthFraction = 0.25f;
	/** How fast the low health look comes and goes (1 / s). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Hurt", meta = (ClampMin = "0.1")) float LowHealthFadeSpeed = 3.f;
	/** Seconds between two heartbeats (the HUD pulse follows them). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Hurt", meta = (ClampMin = "0.2", Units = "s")) float HeartbeatInterval = 0.85f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Hurt") TObjectPtr<USoundBase> HeartbeatSound;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Hurt", meta = (ClampMin = "0", ClampMax = "4")) float HeartbeatVolume = 0.7f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Hurt") TObjectPtr<USoundBase> LowHealthBreathSound;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Hurt", meta = (ClampMin = "0", ClampMax = "4")) float LowHealthBreathVolume = 0.6f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Hurt", meta = (ClampMin = "1", Units = "s")) float LowHealthBreathInterval = 7.f;
	/** Pushed while health is low: world sounds (SC_World) muffled, own sounds stay clear. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Hurt") TObjectPtr<class USoundMix> LowHealthMix;
	/** Colour saturation at full low health (1 = normal). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Hurt", meta = (ClampMin = "0", ClampMax = "1")) float LowHealthSaturation = 0.55f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Hurt", meta = (ClampMin = "0", ClampMax = "2")) float LowHealthVignette = 0.9f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Hurt") FLinearColor LowHealthTint = FLinearColor(1.f, 0.86f, 0.84f);
};
