// GDD §4.8 Glory Kill, GDD §4.2 slide kick, GDD §5.2 attack tokens, GDD §4.5 Chrono-Reflex, GDD §4.9 detection · shared combat values [AYAR] (DA_CombatTuning)
// Fields marked "Not in GDD" start from a play-test guess.

#pragma once

#include "CoreMinimal.h"
#include "Engine/DataAsset.h"
#include "AegisCombatTuning.generated.h"

class USoundMix;
class USoundBase;
class UMaterialInterface;
class UAegisDetectionTuning;
class UAegisTelegraphFXSettings;

UCLASS(BlueprintType)
class AEGISGAMEPLAY_API UAegisCombatTuning : public UPrimaryDataAsset
{
	GENERATED_BODY()

public:
	// ---------- Glory Kill (GDD §4.8) ----------

	/** Enemy health share below which it staggers and can be glory killed. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Glory Kill", meta = (ClampMin = "0", ClampMax = "1"))
	float GloryKillHealthThreshold = 0.2f;

	/** Same while the player is in Overdrive (State.Overdrive.Active). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Glory Kill", meta = (ClampMin = "0", ClampMax = "1"))
	float GloryKillHealthThresholdOverdrive = 0.35f;

	// ---------- VALKYRIE voice lines (GDD §4.3) ----------

	/** Key -> line. Keys used by code: ArmorPlateLost, ArmorDepleted, VitalsCritical, ChronoFull, BondDetected, SuppressorFailed. Turkish text set in DA_CombatTuning. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Valkyrie") TMap<FName, FText> ValkyrieLines;
	/** GDD §4.3: the same line is not repeated within 30 s. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Valkyrie", meta = (ClampMin = "0", Units = "s")) float ValkyrieRepeatSeconds = 30.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Valkyrie", meta = (ClampMin = "0.5", Units = "s")) float ValkyrieLineSeconds = 3.f;
	/** "Vitals critical" under this health share (GDD §4.3 feedback table: health under 25 %). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Valkyrie", meta = (ClampMin = "0", ClampMax = "1")) float ValkyrieLowHealthFraction = 0.25f;
	/** A bond is announced when it forms this close to the player. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Valkyrie", meta = (Units = "cm")) float ValkyrieBondRange = 3500.f;

	// ---------- SFX captions (GDD §13) ----------

	/** Key -> caption. Keys: AttackTelegraph, ChainWindup, OffScreenShot, Explosion, Alarm. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Captions") TMap<FName, FText> SfxCaptions;
	/** Sounds farther than this from the player get no caption. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Captions", meta = (Units = "cm")) float SfxCaptionRange = 3500.f;

	// ---------- Overdrive (GDD §4.6) ----------

	/** Visor warning when Overdrive starts (GDD §4.6; the Turkish text is set in DA_CombatTuning). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Overdrive") FText OverdriveStartText = FText::FromString(TEXT("WARNING: LIMITERS DISABLED - OVERDRIVE ACTIVE"));
	/** VALKYRIE line when Overdrive ends. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Overdrive") FText OverdriveEndText = FText::FromString(TEXT("Limiters back online."));
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Overdrive", meta = (ClampMin = "0", Units = "s")) float OverdriveTextSeconds = 4.f;

	/** Damage dealt by the player while in Overdrive (State.Overdrive.Active): +40 %. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Overdrive", meta = (ClampMin = "0"))
	float OverdriveDamageMultiplier = 1.4f;

	/** How long the glory stagger lasts. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Glory Kill", meta = (ClampMin = "0", Units = "s"))
	float GloryStaggerWindow = 3.f;

	/** Health share the enemy gets back if the window runs out. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Glory Kill", meta = (ClampMin = "0", ClampMax = "1"))
	float GloryStaggerRecoverHealth = 0.25f;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Glory Kill", meta = (ClampMin = "0", Units = "cm"))
	float GloryKillRange = 250.f;

	/** Animation time; the player is invulnerable the whole time. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Glory Kill", meta = (ClampMin = "0", Units = "s"))
	float GloryKillDuration = 0.8f;

	/** Not in GDD: gap between the two capsules in the placeholder animation. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Glory Kill", meta = (ClampMin = "0", Units = "cm"))
	float GloryKillStandOff = 40.f;

	// ---------- Slide kick (GDD §4.2) ----------

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Slide Kick", meta = (ClampMin = "0"))
	float SlideKickDamage = 15.f;

	/** Not in GDD: how far past the player's capsule the kick reaches. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Slide Kick", meta = (ClampMin = "0", Units = "cm"))
	float SlideKickReach = 40.f;

	// ---------- Attack tokens (GDD §5.2) ----------

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Attack Tokens", meta = (ClampMin = "0"))
	int32 MaxMeleeAttackers = 2;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Attack Tokens", meta = (ClampMin = "0"))
	int32 MaxRangedAttackers = 3;

	/** GDD §5.1: an Elite is used at most 3 times per chapter (arena directors of one level stop sending more). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Director", meta = (ClampMin = "0"))
	int32 MaxElitesPerChapter = 3;

	// ---------- Stealth takedown (GDD §4.9) ----------

	/** F within this distance of the enemy (GDD: 150 cm). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Takedown", meta = (ClampMin = "0", Units = "cm"))
	float StealthTakedownRange = 150.f;

	/** GDD: 1.2 s silent takedown. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Takedown", meta = (ClampMin = "0", Units = "s"))
	float StealthTakedownDuration = 1.2f;

	/** "Behind the enemy" = inside this arc around its back. Not in GDD. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Takedown", meta = (ClampMin = "0", ClampMax = "360", Units = "deg"))
	float StealthTakedownRearAngle = 120.f;

	/** Gap between the two capsules during the placeholder animation. Not in GDD. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Takedown", meta = (ClampMin = "0", Units = "cm"))
	float StealthTakedownStandOff = 10.f;

	// ---------- Interaction (GDD §4.1 E hold) ----------

	/** E reaches things this far from the camera. Not in GDD. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Interaction", meta = (ClampMin = "0", Units = "cm"))
	float InteractRange = 220.f;

	/** Not in GDD (Karahan 22.12.2026): radius of the sphere that finds a thin interactable next to the crosshair. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Interact", meta = (ClampMin = "0", Units = "cm"))
	float InteractAssistRadius = 16.f;

	/** GDD §4.9 stealth: DA_DetectionTuning (light, stance, meter speed, noise radii). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Detection")
	TObjectPtr<UAegisDetectionTuning> DetectionTuning;

	// ---------- Off-screen attack rule (GDD §5.2) ----------

	/** GDD §5.2: enemies outside the player's screen fire with damage x0.5. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Off-Screen", meta = (ClampMin = "0", ClampMax = "1"))
	float OffScreenDamageMultiplier = 0.5f;

	/** GDD §5.2: a sound warning always comes before the first shot from off screen (played at the shooter). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Off-Screen")
	TObjectPtr<class USoundBase> OffScreenWarningSound;

	/** Not in GDD: when the shooter goes off screen only at the moment of the shot, the shot waits this long after the warning. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Off-Screen", meta = (ClampMin = "0", Units = "s"))
	float OffScreenWarningLeadTime = 0.6f;

	/** Not in GDD: the enemy counts as on screen when its centre is inside the view, shrunk by this fraction on every side. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Off-Screen", meta = (ClampMin = "0", ClampMax = "0.4"))
	float OffScreenEdgeMargin = 0.02f;

	// ---------- Stock melee (Not in GDD, Karahan 13.12.2026: F with no glory kill / takedown target = rifle-stock bash) ----------

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Melee", meta = (ClampMin = "0")) float MeleeDamage = 35.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Melee", meta = (ClampMin = "0", Units = "cm")) float MeleeRange = 190.f;
	/** Half-angle of the hit cone. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Melee", meta = (ClampMin = "0", ClampMax = "90", Units = "deg")) float MeleeConeAngle = 40.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Melee", meta = (ClampMin = "1")) int32 MeleeMaxTargets = 2;
	/** Push on a hit enemy (cm/s), along the look and up. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Melee", meta = (ClampMin = "0")) float MeleeKnockback = 900.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Melee", meta = (ClampMin = "0")) float MeleeKnockUp = 220.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Melee", meta = (ClampMin = "0", Units = "s")) float MeleeStaggerTime = 0.9f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Melee", meta = (ClampMin = "0", Units = "s")) float MeleeHitStop = 0.07f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Melee", meta = (ClampMin = "0", Units = "deg")) float MeleeShake = 2.2f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Melee", meta = (ClampMin = "0", Units = "deg")) float MeleeFovPunch = 3.f;
	/** Time between bashes (from the start of one). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Melee", meta = (ClampMin = "0", Units = "s")) float MeleeCooldown = 0.55f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Melee") TObjectPtr<USoundBase> MeleeHitSound;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Melee") TObjectPtr<USoundBase> MeleeWorldHitSound;

	// ---------- Chrono-Reflex (GDD §4.5) ----------

	/** World speed while Chrono is on (0.25 = the world is 75 % slower). The player and its weapons stay at real time. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Chrono", meta = (ClampMin = "0.05", ClampMax = "1"))
	float ChronoWorldTimeScale = 0.25f;

	/** A full bar lasts this long in real time. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Chrono", meta = (ClampMin = "0.1", Units = "s"))
	float ChronoFullBarDuration = 4.f;

	/** Bar percent needed to switch Chrono on (25 % = 1 s). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Chrono", meta = (ClampMin = "0", ClampMax = "100"))
	float ChronoMinActivatePercent = 25.f;

	/** Real-time wait after Chrono ends before it can start again. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Chrono", meta = (ClampMin = "0", Units = "s"))
	float ChronoCooldown = 1.f;

	/** Bar percent gained per event. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Chrono|Gain", meta = (ClampMin = "0", ClampMax = "100"))
	float ChronoGainKill = 10.f;

	/** Replaces ChronoGainKill when the killing hit was a headshot. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Chrono|Gain", meta = (ClampMin = "0", ClampMax = "100"))
	float ChronoGainHeadshotKill = 15.f;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Chrono|Gain", meta = (ClampMin = "0", ClampMax = "100"))
	float ChronoGainGloryKill = 25.f;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Chrono|Gain", meta = (ClampMin = "0", ClampMax = "100"))
	float ChronoGainStealthTakedown = 15.f;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Chrono|Gain", meta = (ClampMin = "0", ClampMax = "100"))
	float ChronoGainSlideKick = 3.f;

	/** GDD §4.6: the bar fills 2x faster in Overdrive (State.Overdrive.Active). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Chrono|Gain", meta = (ClampMin = "0"))
	float ChronoGainMultiplierOverdrive = 2.f;

	/** Screen saturation while Chrono is on (0.7 = 30 % less). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Chrono|Look", meta = (ClampMin = "0", ClampMax = "1"))
	float ChronoSaturation = 0.7f;

	/** Not in GDD: chromatic aberration strength at the screen edges. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Chrono|Look", meta = (ClampMin = "0", ClampMax = "5"))
	float ChronoFringeIntensity = 3.f;

	/** Not in GDD: ice-blue colour gain (1,1,1 = no tint). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Chrono|Look")
	FLinearColor ChronoTint = FLinearColor(0.85f, 0.95f, 1.15f, 1.f);

	/** Not in GDD: real-time blend of the look in and out. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Chrono|Look", meta = (ClampMin = "0", Units = "s"))
	float ChronoLookBlendTime = 0.15f;

	/** Pushed while Chrono is on: world sounds (SC_World) low-pass and lower pitch, the player's own sounds (SC_Player) stay clear. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Chrono|Sound")
	TObjectPtr<USoundMix> ChronoSoundMix;

	// Not in GDD (Karahan 13.12.2026, F.E.A.R. / Trepang2 reference): the bar starts full and refills on its own, slowly.
	/** Bar at the start of a level / after a respawn (%). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Chrono", meta = (ClampMin = "0", ClampMax = "100"))
	float ChronoStartPercent = 100.f;
	/** Passive refill (% per real second) after ChronoRegenDelay; kills still fill it much faster. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Chrono", meta = (ClampMin = "0"))
	float ChronoRegenPerSecond = 3.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Chrono", meta = (ClampMin = "0", Units = "s"))
	float ChronoRegenDelay = 2.5f;

	/** Edge darkening, motion blur, film grain and bloom while Chrono is on. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Chrono|Look", meta = (ClampMin = "0", ClampMax = "1"))
	float ChronoVignette = 0.75f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Chrono|Look", meta = (ClampMin = "0", ClampMax = "1"))
	float ChronoMotionBlur = 0.8f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Chrono|Look", meta = (ClampMin = "0", ClampMax = "1"))
	float ChronoGrain = 0.22f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Chrono|Look", meta = (ClampMin = "0"))
	float ChronoBloom = 1.6f;
	/** Contrast while on (1 = none). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Chrono|Look", meta = (ClampMin = "0.5", ClampMax = "2"))
	float ChronoContrast = 1.12f;

	/** Entry: a shock ring runs out from the centre of the screen (post-process material, scalar Pulse 0..1, Strength), the
	 *  fringe spikes and the view punches in (FOV). Exit: a short white-blue visor flash (GDD §4.5). Real seconds. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Chrono|Look")
	TObjectPtr<UMaterialInterface> ChronoPulseMaterial;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Chrono|Look", meta = (ClampMin = "0.05", Units = "s"))
	float ChronoPulseTime = 0.5f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Chrono|Look", meta = (ClampMin = "0"))
	float ChronoPulseStrength = 1.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Chrono|Look", meta = (ClampMin = "0"))
	float ChronoPulseFringe = 9.f;
	/** FOV change at the peak of the entry punch (negative = zoom in), degrees. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Chrono|Look")
	float ChronoPulseFov = -9.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Chrono|Look", meta = (ClampMin = "0.05", Units = "s"))
	float ChronoExitFlashTime = 0.25f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Chrono|Look", meta = (ClampMin = "0"))
	float ChronoExitFlash = 2.2f;

	/** GDD §4.5: "vuuum" in, reverse "vuuum" out, slow deep heartbeat (looping) while on. 2D, player sound class. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Chrono|Sound") TObjectPtr<USoundBase> ChronoEnterSound;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Chrono|Sound") TObjectPtr<USoundBase> ChronoExitSound;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Chrono|Sound") TObjectPtr<USoundBase> ChronoHeartbeatSound;

	// --- Ledge drop (melee enemies on a ledge with no path down to the target). Not in GDD. ---

	/** The target must be at least this much lower than the enemy's feet. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "AI|Ledge Drop", meta = (ClampMin = "0", Units = "cm"))
	float LedgeDropMinHeight = 150.f;

	/** No drop when the target is lower than this (the enemy would fall into a pit or the sea). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "AI|Ledge Drop", meta = (ClampMin = "0", Units = "cm"))
	float LedgeDropMaxHeight = 900.f;

	/** The enemy drops when it is this close to the end of its partial path (the ledge). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "AI|Ledge Drop", meta = (ClampMin = "0", Units = "cm"))
	float LedgeDropEdgeRadius = 150.f;

	/** The jump goes straight up (clears a rail ~1 m high: 550 cm/s peaks ~150 cm), then near the top it is pushed
	 *  forward toward the target (2D) once the upward speed falls below LedgeDropPushBelowUpSpeed. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "AI|Ledge Drop", meta = (ClampMin = "0", Units = "cm/s"))
	float LedgeDropForwardSpeed = 400.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "AI|Ledge Drop", meta = (ClampMin = "0", Units = "cm/s"))
	float LedgeDropUpSpeed = 550.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "AI|Ledge Drop", meta = (ClampMin = "0", Units = "cm/s"))
	float LedgeDropPushBelowUpSpeed = 100.f;

	/** At most one drop per enemy in this time (it may land on another ledge). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "AI|Ledge Drop", meta = (ClampMin = "0", Units = "s"))
	float LedgeDropCooldown = 2.f;

	// --- Area attack look (mortar shells, boss slams / fuel throw / mortar rain, death blasts). Not in GDD. ---

	/** GDD §19.2: small yellow lens flare at the weapon or striking hand, shown this long before the attack lands. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Telegraph") TObjectPtr<class UMaterialInterface> AttackGlintMaterial;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Telegraph") FLinearColor AttackGlintColor = FLinearColor(1.f, 0.72f, 0.18f);
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Telegraph", meta = (ClampMin = "1", Units = "cm")) float AttackGlintSize = 46.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Telegraph", meta = (ClampMin = "0.05", Units = "s")) float AttackGlintTime = 0.3f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Telegraph", meta = (ClampMin = "0.05", Units = "s")) float AttackGlintLead = 0.45f;

	/** Ground warning ring + blast look for AAegisMortarShell (DA_TelegraphFX). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Telegraph") TObjectPtr<UAegisTelegraphFXSettings> TelegraphFX;
};
