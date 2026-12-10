// GDD §14.3 Core classes · UAegisWeaponData (DA_Weapon_*), GDD §6 Weapons [AYAR]
// Fields marked "Not in GDD" have no number in the GDD yet; they start from a play-test guess.
// Weapon mods (GDD §6.2) arrive with the workbench (M1, UAegisWeaponModData).

#pragma once

#include "CoreMinimal.h"
#include "Engine/DataAsset.h"
#include "GameplayTagContainer.h"
#include "AegisWeaponData.generated.h"

/** GDD §4.10: two shared ammo pools. */
UENUM(BlueprintType)
enum class EAegisAmmoPool : uint8
{
	Kinetic,
	Energy
};

UENUM(BlueprintType)
enum class EAegisFireMode : uint8
{
	Automatic,
	SemiAuto
};

/** What the right mouse button (IA_AltFire) does on this weapon. */
UENUM(BlueprintType)
enum class EAegisAltFire : uint8
{
	None,
	/** Light zoom (Wraith 1.3x). */
	AimZoom,
	/** Switch semi <-> full auto (Breacher). */
	ToggleFullAuto
};

UCLASS(BlueprintType)
class AEGISGAMEPLAY_API UAegisWeaponData : public UPrimaryDataAsset
{
	GENERATED_BODY()

public:
	/** Development id (Wraith, Breacher, ...). Player-facing names come from ST_UI (GDD §16.1.8). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Weapon")
	FName WeaponId;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Weapon")
	EAegisAmmoPool AmmoPool = EAegisAmmoPool::Kinetic;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Weapon")
	FGameplayTag DamageType;

	/** GDD §4.9: a suppressed shot is heard 500 cm away instead of 4000 cm (radii in DA_DetectionTuning). Built-in, always on. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Weapon")
	bool bSuppressed = false;

	/** GDD §5 mods / §7.1: the weapon comes with the removable suppressor (V toggles it). Wraith: the temporary Chapter 1 one. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Weapon")
	bool bStartsWithSuppressor = false;

	/** GDD mod table "Çıkarılabilir Susturucu": damage -10 % while the removable suppressor is on. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Weapon", meta = (ClampMin = "0", ClampMax = "1"))
	float SuppressorDamageMultiplier = 0.9f;

	// ---------- Firing ----------

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Firing")
	EAegisFireMode FireMode = EAegisFireMode::Automatic;

	/** Rounds per minute in FireMode. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Firing", meta = (ClampMin = "1"))
	float RPM = 600.f;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Firing")
	EAegisAltFire AltFire = EAegisAltFire::None;

	/** RPM while full auto is switched on (AltFire = ToggleFullAuto). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Firing", meta = (ClampMin = "1", EditCondition = "AltFire == EAegisAltFire::ToggleFullAuto"))
	float FullAutoRPM = 300.f;

	/** Zoom factor while aiming (AltFire = AimZoom). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Firing", meta = (ClampMin = "1", EditCondition = "AltFire == EAegisAltFire::AimZoom"))
	float AimZoom = 1.f;

	// ---------- Damage ----------

	/** Damage of one bullet / one pellet. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Damage", meta = (ClampMin = "0"))
	float Damage = 10.f;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Damage", meta = (ClampMin = "1"))
	int32 PelletsPerShot = 1;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Damage", meta = (ClampMin = "1"))
	float HeadshotMultiplier = 2.f;

	/** Full damage up to this distance, cm. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Damage", meta = (ClampMin = "0", Units = "cm"))
	float FalloffStartRange = 2000.f;

	/** Damage reaches FalloffMinMultiplier at this distance and stays there, cm. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Damage", meta = (ClampMin = "0", Units = "cm"))
	float FalloffEndRange = 5000.f;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Damage", meta = (ClampMin = "0", ClampMax = "1"))
	float FalloffMinMultiplier = 0.5f;

	/** Not in GDD: trace length, cm. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Damage", meta = (ClampMin = "0", Units = "cm"))
	float MaxRange = 10000.f;

	// ---------- Ammo ----------

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Ammo", meta = (ClampMin = "1"))
	int32 MagazineSize = 30;

	/** This weapon's reserve limit (GDD §4.10). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Ammo", meta = (ClampMin = "0"))
	int32 ReserveMax = 180;

	/** Reload time. Wraith 2.0 s comes from GDD §6.2 (Double Magazine mod text); others are "Not in GDD". */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Ammo", meta = (ClampMin = "0", Units = "s"))
	float ReloadTime = 2.f;

	// ---------- Handling ----------

	/** Not in GDD: hip-fire cone half angle, degrees (whole cone for pellets). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Handling", meta = (ClampMin = "0", Units = "deg"))
	float SpreadDegrees = 1.f;

	/** Not in GDD: camera kick per shot, degrees ("near zero" for the Wraith). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Handling", meta = (ClampMin = "0", Units = "deg"))
	float RecoilPitch = 0.1f;

	// ---------- View (first-person model and effects) ----------

	/** Weapon model held in front of the camera. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "View")
	TObjectPtr<class UStaticMesh> ViewMesh;

	/** Model placement relative to the camera (X forward, Y right, Z up). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "View")
	FVector ViewOffset = FVector(30.f, 12.f, -14.f);

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "View")
	FRotator ViewRotation = FRotator::ZeroRotator;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "View")
	FVector ViewScale = FVector(1.f);

	/** Muzzle point in the model's own space. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "View")
	FVector MuzzleOffset = FVector::ZeroVector;

	/** Not in GDD: model kick back per shot, cm, and how fast it returns (per second). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "View", meta = (ClampMin = "0", Units = "cm"))
	float ViewKickBack = 2.f;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "View", meta = (ClampMin = "0", Units = "deg"))
	float ViewKickPitch = 2.f;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "View", meta = (ClampMin = "0"))
	float ViewKickRecovery = 12.f;

	/** Niagara (Lyra): User.Trigger, User.Direction. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "View")
	TObjectPtr<class UNiagaraSystem> MuzzleFlashFX;

	/** Niagara (Lyra): User.MuzzlePosition, User.ImpactPositions (one per pellet), User.Trigger. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "View")
	TObjectPtr<class UNiagaraSystem> TracerFX;

	/** Niagara (Lyra): User.ImpactPositions / ImpactNormals / NumberOfHits / MuzzlePosition. World hits. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "View")
	TObjectPtr<class UNiagaraSystem> ImpactFX;

	/** Same parameters; hits on characters. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "View")
	TObjectPtr<class UNiagaraSystem> CharacterImpactFX;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "View")
	FLinearColor MuzzleLightColor = FLinearColor(1.f, 0.7f, 0.35f);

	/** Not in GDD: muzzle light strength (0 = no light) and how long it lasts. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "View", meta = (ClampMin = "0"))
	float MuzzleLightIntensity = 20000.f;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "View", meta = (ClampMin = "0", Units = "s"))
	float MuzzleLightTime = 0.05f;
};
