// GDD §12 HUD, GDD §4.3 armor feedback · DA_HUD: every size, colour, time and player-facing text of the helmet HUD.
// Sizes are pixels at 1080p (scaled with the screen height). All values are Not in GDD (look values) unless noted.

#pragma once

#include "CoreMinimal.h"
#include "Engine/DataAsset.h"
#include "Data/AegisLootTuning.h"
#include "AegisHUDData.generated.h"

/** One card of the workbench screen (GDD §4.11). */
USTRUCT(BlueprintType)
struct FAegisWorkbenchCard
{
	GENERATED_BODY()
	/** Side view drawn as an illustration, 2:1, barrel to the right. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Workbench") TObjectPtr<class UTexture2D> Art;
	/** White shape of the same picture: weapons the player has not found yet. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Workbench") TObjectPtr<class UTexture2D> Shape;
	/** What it is, e.g. "SUBMACHINE GUN". */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Workbench") FText TypeName;
	/** Short name on the card, e.g. "WRAITH". */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Workbench") FText ShortName;
};

UCLASS(BlueprintType)
class AEGISUI_API UAegisHUDData : public UPrimaryDataAsset
{
	GENERATED_BODY()

public:
	// ---------- General ----------
	/** Distance of the corner blocks (vitals, ammo) from the screen edge. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "General", meta = (ClampMin = "0")) float Margin = 48.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "General") FLinearColor TextColor = FLinearColor(0.85f, 0.95f, 1.f, 1.f);
	/** Empty part of bars and notches. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "General") FLinearColor EmptyColor = FLinearColor(0.1f, 0.14f, 0.18f, 0.55f);
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "General") FLinearColor WarningColor = FLinearColor(1.f, 0.3f, 0.15f, 1.f);

	// ---------- Hologram panels (GDD §21.12, Karahan 23.12.2026) ----------
	/** Turn of the side panels toward the middle of the screen. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Panels", meta = (ClampMin = "0", ClampMax = "45", Units = "deg")) float HoloYaw = 23.f;
	/** Outer lower corner of the side panels, from the screen edges (1080p px). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Panels") FVector2D HoloMargin = FVector2D(92.f, 74.f);
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Panels") FLinearColor HoloAccent = FLinearColor(0.16f, 0.72f, 1.f, 1.f);
	/** Pixels they hang back per degree / s of camera turn, and the most. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Panels", meta = (ClampMin = "0")) float HoloLagPerTurn = 0.17f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Panels", meta = (ClampMin = "1")) float HoloLagMax = 58.f;
	/** Spring that brings them back (1 / s^2) and its damping (1 = no swing). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Panels", meta = (ClampMin = "1")) float HoloSpring = 135.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Panels", meta = (ClampMin = "0.05", ClampMax = "2")) float HoloDamping = 0.5f;
	/** Loot card (GDD §21.12): seconds on the screen, words. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Panels", meta = (ClampMin = "0.5", Units = "s")) float LootCardTime = 3.4f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Panels") FText CacheTitle = NSLOCTEXT("AegisHUD", "CacheOpened", "CACHE OPENED");
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Panels") FText CacheTotalFormat = NSLOCTEXT("AegisHUD", "CacheTotal", "IN STOCK: {0}");
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Panels") FText NewWeaponTitle = NSLOCTEXT("AegisHUD", "NewWeapon", "NEW WEAPON");
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Panels") FText NanoAlloyName = NSLOCTEXT("AegisHUD", "NanoAlloy", "NANO-ALLOY");
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Panels") FText BioPolymerName = NSLOCTEXT("AegisHUD", "BioPolymer", "BIO-POLYMER");

	// ---------- Detection meter over enemies (GDD §4.9: white -> yellow -> red arc) ----------
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Detection") FLinearColor DetectionNoticeColor = FLinearColor(1.f, 1.f, 1.f, 0.9f);
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Detection") FLinearColor DetectionSuspiciousColor = FLinearColor(1.f, 0.85f, 0.1f, 0.95f);
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Detection") FLinearColor DetectionDetectedColor = FLinearColor(1.f, 0.12f, 0.08f, 1.f);
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Detection", meta = (ClampMin = "0")) float DetectionArcRadius = 16.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Detection", meta = (ClampMin = "0")) float DetectionArcThickness = 4.f;
	/** World height of the arc above the enemy's capsule top (cm). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Detection", meta = (ClampMin = "0")) float DetectionArcHeight = 45.f;

	// ---------- Prompts under the crosshair (GDD §4.1 F takedown, E hold interact; GDD §4.9) ----------
	/** {0} = the interactable's action ("Lights off"). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Prompts") FText InteractPromptFormat = NSLOCTEXT("Aegis", "HUDInteractPrompt", "[E] {0}");
	/** GDD §7.1: over a dying boss; {0} = the fire key. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Prompts") FText BossDeathPromptFormat = NSLOCTEXT("Aegis", "HUDBossDeathPrompt", "[{0}] Bitir");
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Prompts") FText TakedownPromptText = NSLOCTEXT("Aegis", "HUDTakedownPrompt", "[F] Takedown");
	/** GDD §4.8: shown when a glory-staggered enemy is in reach. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Prompts") FText GloryKillPromptText = NSLOCTEXT("Aegis", "HUDGloryPrompt", "[F] Glory Kill");
	/** GDD §4.8: flickering diamond icon over a glory-staggered enemy. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Glory Kill") FLinearColor GloryIconColor = FLinearColor(1.f, 0.45f, 0.05f, 1.f);
	/** GDD §18.8: half size of the execution marker (1080p px): far away / in reach. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Glory Kill", meta = (ClampMin = "1")) float GloryIconSize = 14.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Glory Kill", meta = (ClampMin = "1")) float GloryMarkerSizeFar = 20.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Glory Kill", meta = (ClampMin = "1")) float GloryMarkerSizeNear = 42.f;
	/** Turns per second of the outer frame. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Glory Kill") float GloryMarkerSpin = 0.35f;
	/** Silent takedown marker (same shape, quieter colour). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Glory Kill") FLinearColor TakedownMarkerColor = FLinearColor(0.45f, 0.9f, 1.f, 1.f);
	/** Played once when an enemy comes into execution reach. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Glory Kill") TObjectPtr<class USoundBase> GloryLockSound;
	/** Flicker speed (Hz) and how far above the head (cm). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Glory Kill", meta = (ClampMin = "0")) float GloryIconFlickerHz = 9.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Glory Kill", meta = (ClampMin = "0")) float GloryIconHeight = 35.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Glory Kill", meta = (ClampMin = "0", Units = "cm")) float GloryIconMaxDistance = 4000.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Prompts", meta = (ClampMin = "0.1")) float PromptTextScale = 1.1f;
	/** Distance of the prompt below the screen centre. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Prompts", meta = (ClampMin = "0")) float PromptOffsetY = 70.f;
	/** Ring around the crosshair that fills while E is held. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Prompts", meta = (ClampMin = "0")) float HoldArcRadius = 26.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Prompts", meta = (ClampMin = "0")) float HoldArcThickness = 3.f;

	// ---------- Crosshair (centre) ----------
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Crosshair") FLinearColor CrosshairColor = FLinearColor(0.85f, 0.95f, 1.f, 0.9f);
	/** Gap from the centre at 0° spread. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Crosshair", meta = (ClampMin = "0")) float CrosshairBaseGap = 6.f;
	/** Extra gap per degree of weapon spread. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Crosshair", meta = (ClampMin = "0")) float CrosshairGapPerDegree = 6.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Crosshair", meta = (ClampMin = "0")) float CrosshairLength = 9.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Crosshair", meta = (ClampMin = "0")) float CrosshairThickness = 2.f;
	/** Aiming multiplies the spread used for the gap. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Crosshair", meta = (ClampMin = "0", ClampMax = "1")) float CrosshairAimSpreadScale = 0.5f;

	// ---------- Weapon, magazine, pool (bottom right) ----------
	/** Magazine at or below this share turns WarningColor. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Ammo", meta = (ClampMin = "0", ClampMax = "1")) float AmmoLowFraction = 0.25f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Ammo", meta = (ClampMin = "0.1")) float AmmoTextScale = 1.6f;
	/** Weapon name size relative to the count. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Ammo", meta = (ClampMin = "0.1")) float AmmoNameScale = 0.6f;
	/** Not in GDD (Emrecan 22.12.2026): the carried weapons with their keys, shown this long after a weapon change. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Ammo", meta = (ClampMin = "0", Units = "s")) float SlotListTime = 2.2f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Ammo", meta = (ClampMin = "0", Units = "s")) float SlotListFade = 0.4f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Ammo", meta = (ClampMin = "0.1")) float SlotListScale = 0.5f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Ammo") FText ReloadingText = NSLOCTEXT("AegisHUD", "Reloading", "RELOADING");
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Ammo") FText EmptyText = NSLOCTEXT("AegisHUD", "EmptyMag", "EMPTY");

	// ---------- Health + armor plates (bottom left) ----------
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Vitals", meta = (ClampMin = "1")) float VitalsWidth = 320.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Vitals", meta = (ClampMin = "1")) float HealthBarHeight = 14.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Vitals", meta = (ClampMin = "1")) float PlateHeight = 9.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Vitals", meta = (ClampMin = "0")) float PlateGap = 6.f;
	/** Space between the plate row and the health bar. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Vitals", meta = (ClampMin = "0")) float VitalsRowGap = 6.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Vitals", meta = (ClampMin = "0.1")) float VitalsTextScale = 1.1f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Vitals") FLinearColor HealthColor = FLinearColor(0.75f, 0.95f, 1.f, 1.f);
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Vitals") FLinearColor ArmorColor = FLinearColor(0.2f, 0.6f, 1.f, 1.f);
	/** GDD §4.3: below 25 % health the visor pulses. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Vitals", meta = (ClampMin = "0", ClampMax = "1")) float LowHealthFraction = 0.25f;
	/** Pulses per second of the low-health bar. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Vitals", meta = (ClampMin = "0")) float LowHealthPulseRate = 2.f;
	/** GDD §4.3 "PLATE LOST" icon: how long the lost plate flashes and the text shows (real seconds). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Vitals", meta = (ClampMin = "0", Units = "s")) float PlateLostTime = 1.5f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Vitals") FText PlateLostText = NSLOCTEXT("AegisHUD", "PlateLost", "PLATE LOST");

	// ---------- Chrono bar + dash notches (arc under the crosshair, GDD §12) ----------
	/** Radius of the arc around the crosshair. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Chrono", meta = (ClampMin = "1")) float ChronoArcRadius = 70.f;
	/** Half of the arc's opening angle, measured from straight down. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Chrono", meta = (ClampMin = "1", ClampMax = "180", Units = "deg")) float ChronoArcHalfAngle = 55.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Chrono", meta = (ClampMin = "1")) float ChronoArcThickness = 4.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Chrono", meta = (ClampMin = "4")) int32 ChronoArcSegments = 40;
	/** Bar below the activation percent. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Chrono") FLinearColor ChronoChargingColor = FLinearColor(0.35f, 0.5f, 0.6f, 0.8f);
	/** Bar at or above the activation percent (Chrono can start). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Chrono") FLinearColor ChronoReadyColor = FLinearColor(0.2f, 0.95f, 1.f, 0.95f);
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Chrono") FLinearColor ChronoActiveColor = FLinearColor(1.f, 0.8f, 0.2f, 1.f);
	/** Tick on the arc at the activation percent (ChronoMinActivatePercent of DA_CombatTuning). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Chrono", meta = (ClampMin = "0")) float ChronoMarkLength = 8.f;
	/** Dash notches sit on a smaller arc inside the Chrono arc. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Dash", meta = (ClampMin = "1")) float DashArcRadius = 58.f;
	/** Angle one notch covers, and the angle between notches. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Dash", meta = (ClampMin = "1", Units = "deg")) float DashNotchAngle = 14.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Dash", meta = (ClampMin = "0", Units = "deg")) float DashNotchGapAngle = 5.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Dash", meta = (ClampMin = "1")) float DashNotchThickness = 5.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Dash") FLinearColor DashReadyColor = FLinearColor(0.85f, 0.95f, 1.f, 0.95f);

	// ---------- Pickup messages (above the vitals, GDD §4.7) ----------
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Pickups", meta = (ClampMin = "1")) int32 MaxPickupMessages = 4;
	/** Real seconds a message stays; the same type within this time adds "x2", "x3". */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Pickups", meta = (ClampMin = "0.1", Units = "s")) float PickupMessageTime = 2.f;
	/** Last part of the time in which the message fades out. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Pickups", meta = (ClampMin = "0", Units = "s")) float PickupFadeTime = 0.5f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Pickups", meta = (ClampMin = "0.1")) float PickupTextScale = 1.f;
	/** Name and colour per pickup type (GDD §4.7: Bio-Gel green, ammo orange, armor shard blue). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Pickups") TMap<EAegisLootType, FText> PickupNames;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Pickups") TMap<EAegisLootType, FLinearColor> PickupColors;

	// ---------- Overdrive (GDD §4.6) ----------
	/** Full-screen tint while State.Overdrive.Active is on. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Overdrive") FLinearColor OverdriveTint = FLinearColor(1.f, 0.f, 0.f, 0.12f);

	// ---------- Player hurt (Nebil 20.12.2026, Doom style) ----------
	/** White mask, opaque at the screen edges and clear in the middle (Tools/Content/make_hurt_textures.py). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Hurt") TObjectPtr<class UTexture2D> HurtEdgeTexture;
	/** Runtime font (sharp at any size) for big cards: boss names. Typeface "Bold". */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Look") TObjectPtr<class UFont> CardFont;
	/** Edge flash: blue while the plates take the hit, red when health does. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Hurt", meta = (ClampMin = "0.05", Units = "s")) float HurtFlashTime = 0.4f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Hurt") FLinearColor HurtArmorFlashColor = FLinearColor(0.35f, 0.75f, 1.f, 0.6f);
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Hurt") FLinearColor HurtHealthFlashColor = FLinearColor(1.f, 0.06f, 0.03f, 0.75f);
	/** A hit of this damage flashes at full strength; smaller hits at least HurtFlashMinStrength. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Hurt", meta = (ClampMin = "1")) float HurtFlashFullDamage = 30.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Hurt", meta = (ClampMin = "0", ClampMax = "1")) float HurtFlashMinStrength = 0.35f;
	/** Direction arcs around the crosshair pointing at the attacker (they follow him while they last). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Hurt", meta = (ClampMin = "0.1", Units = "s")) float DamageArrowTime = 1.2f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Hurt", meta = (ClampMin = "1")) float DamageArrowRadius = 130.f;
	/** Half the width of one arc. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Hurt", meta = (ClampMin = "1", ClampMax = "90", Units = "deg")) float DamageArrowHalfAngle = 22.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Hurt", meta = (ClampMin = "1")) float DamageArrowThickness = 8.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Hurt") FLinearColor DamageArrowColor = FLinearColor(1.f, 0.12f, 0.05f, 0.9f);
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Hurt", meta = (ClampMin = "1")) int32 MaxDamageArrows = 6;
	/** Low health: red edge that beats with the heartbeat (strength from the player's low health alpha). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Hurt") FLinearColor LowHealthEdgeColor = FLinearColor(0.85f, 0.f, 0.f, 0.55f);
	/** Share of the edge that stays between two beats. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Hurt", meta = (ClampMin = "0", ClampMax = "1")) float LowHealthEdgeRest = 0.45f;
	/** Visor crack shown when a plate breaks (white lines on transparent). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Hurt") TObjectPtr<class UTexture2D> VisorCrackTexture;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Hurt", meta = (ClampMin = "0.1", Units = "s")) float VisorCrackTime = 1.2f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Hurt") FLinearColor VisorCrackColor = FLinearColor(0.8f, 0.92f, 1.f, 0.75f);
	/** Visor interference when the last plate breaks. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Hurt", meta = (ClampMin = "0", Units = "s")) float VisorGlitchTime = 0.4f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Hurt") FLinearColor VisorGlitchColor = FLinearColor(0.4f, 0.8f, 1.f, 0.3f);

	// ---------- Workbench screen (GDD §4.11; Tools/Content/setup_workbench_ui.py) ----------
	/** By tab: WeaponId or "Armor". */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Workbench") TMap<FName, FAegisWorkbenchCard> WorkbenchCards;
};
