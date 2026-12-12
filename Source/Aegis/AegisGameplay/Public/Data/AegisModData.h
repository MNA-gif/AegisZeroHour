// GDD §4.11 / §4.12 / §6.2 Workbench mods · DA_Mod_*: one weapon mod (Nano-Alloy) or armor mod (Bio-Polymer).
// Every effect is a number in FAegisModStats (neutral value = off); owned mods add up into one FAegisModStats per weapon / for the armor.
// Costs: weapon mods 2 / 3 / 4 Nano-Alloy (5 weapons x 9 = 45), armor mods see §4.12 (32 Bio-Polymer).

#pragma once

#include "CoreMinimal.h"
#include "Engine/DataAsset.h"
#include "AegisModData.generated.h"

UENUM(BlueprintType)
enum class EAegisModCategory : uint8
{
	Weapon,
	Armor
};

/** Everything a mod can change. Multipliers: 1 = no change; counts / amounts: 0 = no change. */
USTRUCT(BlueprintType)
struct AEGISGAMEPLAY_API FAegisModStats
{
	GENERATED_BODY()

	// ---------- Weapon: damage and shots ----------
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Weapon") float DamageMultiplier = 1.f;
	/** Armor Piercing Core: against enemies that still have armor or plates. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Weapon") float ArmoredDamageMultiplier = 1.f;
	/** Shots go through this many enemies. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Weapon") int32 PierceEnemies = 0;
	/** Shots go through thin cover (components tagged "Thin": wood, thin metal, glass). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Weapon") bool bPierceThinCover = false;
	/** Shots bounce off hard surfaces this many times. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Weapon") int32 Ricochets = 0;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Weapon") float SpreadMultiplier = 1.f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Weapon") float RecoilMultiplier = 1.f;
	/** Shortens the time to zoom in (interp speed x 1 / this). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Weapon") float AimTimeMultiplier = 1.f;
	/** Aim zoom replaces the weapon's (Thermal Scope 2.5x); 0 = keep. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Weapon") float AimZoomOverride = 0.f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Weapon") bool bThermalVision = false;

	// ---------- Weapon: magazine and reload ----------
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Ammo") int32 MagazineSizeOverride = 0;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Ammo") float ReloadTimeMultiplier = 1.f;
	/** Reload time of the drum / replacement, 0 = keep the multiplier. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Ammo") float ReloadTimeOverride = 0.f;
	/** Double Magazine: every this many reloads is a fast one (0 = off). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Ammo") int32 FastReloadEvery = 0;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Ammo") float FastReloadTime = 0.9f;

	// ---------- Weapon: effects on enemies ----------
	/** Dragon's Breath: burn damage per second for BurnDuration. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Effects") float BurnDPS = 0.f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Effects") float BurnDuration = 0.f;
	/** Shock Choke: this many pellets of one shot hit -> the enemy staggers StaggerTime. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Effects") int32 StaggerPelletThreshold = 0;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Effects") float StaggerTime = 0.f;

	// ---------- Weapon: Vektor ----------
	/** Resonance Core: enemies caught by the gravity wave are stunned this long. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Vektor") float GravityWaveStun = 0.f;
	/** Gravity Hook: holding the secondary pulls one enemy to the player. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Vektor") bool bGravityHook = false;

	// ---------- Weapon: ARC-9 ----------
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "ARC-9") int32 ChainExtraTargets = 0;
	/** Event Horizon: pull radius x, duration override (0 = keep). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "ARC-9") float SingularityRadiusMultiplier = 1.f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "ARC-9") float SingularityDurationOverride = 0.f;
	/** Capacitor Discharge: an enemy killed by the arc bursts for this damage in this radius. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "ARC-9") float CapacitorBlastDamage = 0.f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "ARC-9") float CapacitorBlastRadius = 0.f;

	// ---------- Armor ----------
	/** Seconds added to the Chrono bar duration (4 s base). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Armor") float ChronoDurationBonus = 0.f;
	/** Extra Chrono bar gain (0.15 = +15 %). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Armor") float ChronoGainBonus = 0.f;
	/** Armor points added to the maximum (one plate = MaxArmor / plate count). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Armor") float ExtraArmor = 0.f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Armor") float ShockwaveRadiusMultiplier = 1.f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Armor") float ShockwaveDamageMultiplier = 1.f;
	/** Silent Servos: noise radius of dash and landing x (0.4 = -60 %), slide is silent. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Armor") float MovementNoiseMultiplier = 1.f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Armor") float BioGelMultiplier = 1.f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Armor") int32 ExtraDashCharges = 0;

	/** Adds Other on top of this (multipliers multiply, amounts add, flags OR). */
	void Combine(const FAegisModStats& Other);
};

UCLASS(BlueprintType)
class AEGISGAMEPLAY_API UAegisModData : public UPrimaryDataAsset
{
	GENERATED_BODY()

public:
	/** Unique id, e.g. Wraith.ArmorPiercing, Armor.ChronoI. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Mod") FName ModId;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Mod") FText DisplayName;
	/** "What it does" line shown at the workbench (GDD §12). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Mod") FText Description;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Mod") EAegisModCategory Category = EAegisModCategory::Weapon;
	/** UAegisWeaponData::WeaponId the mod belongs to (weapon mods). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Mod", meta = (EditCondition = "Category == EAegisModCategory::Weapon")) FName WeaponId;
	/** Nano-Alloy for weapon mods, Bio-Polymer for armor mods. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Mod", meta = (ClampMin = "0")) int32 Cost = 2;
	/** Mod that must be owned first (Chrono Duration II needs I). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Mod") FName RequiredMod;
	/** Removable mods (the suppressor) can be switched on and off in the game. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Mod") bool bRemovable = false;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Mod") FAegisModStats Stats;
};
