// GDD §14.3 Core classes · UAegisWeaponData (DA_Weapon_*), GDD §6 Weapons [AYAR]
// Fields marked "Not in GDD" have no number in the GDD yet; they start from a play-test guess.
// Weapon mods (GDD §6.2) arrive with the workbench (M1, UAegisWeaponModData).

#pragma once

#include "CoreMinimal.h"
#include "Engine/DataAsset.h"
#include "GameplayTagContainer.h"
#include "Data/AegisFPRigData.h"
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
	ToggleFullAuto,
	/** Hold = aim (zoom), double tap while aiming = under-barrel shock grenade (Kodiak, GDD §6.2). */
	AimGrenade,
	/** Tap = gravity wave cone, hold = grab a physics object / enemy (Vektor, GDD §6.2). */
	GravityWave,
	/** Throws a singularity sphere (ARC-9, GDD §6.2). */
	Singularity,
	/** Knife: the slow, strong stab. */
	HeavyMelee
};

/** How the primary fire finds its targets. */
UENUM(BlueprintType)
enum class EAegisWeaponKind : uint8
{
	/** One trace per bullet / pellet. */
	Hitscan,
	/** Chain arc: the first target takes full damage, the arc jumps on (ARC-9, GDD §6.2). */
	Arc,
	/** Not in GDD (Emrecan 22.12.2026): a blade; the fire button swings it (LightMoves), no ammo. */
	Melee
};

/** One blow in front of the player: the stock bash (from DA_CombatTuning) or a knife swing. */
USTRUCT(BlueprintType)
struct FAegisMeleeStrike
{
	GENERATED_BODY()

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Melee", meta = (ClampMin = "0")) float Damage = 40.f;
	/** Multiplier for a blow from behind. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Melee", meta = (ClampMin = "1")) float BackMultiplier = 1.f;
	/** From the eye to the body (cm) and the half angle of the cone. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Melee", meta = (ClampMin = "0", Units = "cm")) float Range = 190.f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Melee", meta = (ClampMin = "1", ClampMax = "90", Units = "deg")) float ConeAngle = 35.f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Melee", meta = (ClampMin = "1")) int32 MaxTargets = 1;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Melee", meta = (ClampMin = "0", Units = "s")) float StaggerTime = 0.f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Melee", meta = (ClampMin = "0", Units = "cm/s")) float Knockback = 0.f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Melee", meta = (ClampMin = "0", Units = "cm/s")) float KnockUp = 0.f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Melee", meta = (ClampMin = "0", Units = "s")) float HitStop = 0.03f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Melee", meta = (ClampMin = "0")) float Shake = 0.3f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Melee") float FovPunch = 0.f;
	/** Wound size; 0 = no blood (blunt). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Melee", meta = (ClampMin = "0")) float Blood = 0.f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Melee", meta = (ClampMin = "0")) float PropDamage = 40.f;
	/** Blade: a killing blow takes off up to this many limbs that lie on the line of the cut (half length of the line in degrees). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Melee", meta = (ClampMin = "1")) int32 CutLimbs = 1;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Melee", meta = (ClampMin = "0", Units = "deg")) float CutSpread = 0.f;
	/** One is picked at random. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Melee") TArray<TObjectPtr<USoundBase>> HitSounds;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Melee") TArray<TObjectPtr<USoundBase>> WorldHitSounds;
};

/** Not in GDD (Emrecan 22.12.2026): the crescent of plasma the heavy cleave of the greatsword throws forward (AAegisBladeWave). No mesh = no wave. */
USTRUCT(BlueprintType)
struct FAegisBladeWaveData
{
	GENERATED_BODY()

	/** Stands upright in the YZ plane and flies along +X; its material reads Fade (1 = whole, 0 = gone). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Wave") TObjectPtr<class UStaticMesh> Mesh;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Wave", meta = (ClampMin = "0")) float Damage = 70.f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Wave", meta = (ClampMin = "1", Units = "cm/s")) float Speed = 2600.f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Wave", meta = (ClampMin = "0", Units = "cm")) float Range = 1100.f;
	/** Last part of the range over which it fades out (it still cuts until it is gone). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Wave", meta = (ClampMin = "0", ClampMax = "1")) float FadeShare = 0.35f;
	/** Reach beside the plane of the cut, and up / down along it (cm). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Wave", meta = (ClampMin = "0", Units = "cm")) float HalfWidth = 22.f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Wave", meta = (ClampMin = "0", Units = "cm")) float HalfHeight = 95.f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Wave", meta = (ClampMin = "0", Units = "cm")) float StartDistance = 90.f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Wave", meta = (ClampMin = "0", Units = "s")) float StaggerTime = 0.5f;
	/** A killing wave cuts off up to this many limbs, looked for this far (degrees) to both sides along the cut. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Wave", meta = (ClampMin = "0")) int32 CutLimbs = 2;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Wave", meta = (ClampMin = "0", ClampMax = "80", Units = "deg")) float CutSpread = 35.f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Wave", meta = (ClampMin = "0")) float LightIntensity = 6000.f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Wave", meta = (ClampMin = "0", Units = "cm")) float LightRadius = 700.f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Wave") TObjectPtr<USoundBase> LaunchSound;
};

UCLASS(BlueprintType)
class AEGISGAMEPLAY_API UAegisWeaponData : public UPrimaryDataAsset
{
	GENERATED_BODY()

public:
	/** Development id (Wraith, Breacher, ...). Player-facing names come from ST_UI (GDD §16.1.8). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Weapon")
	FName WeaponId;
	/** Name in the HUD; empty = the id. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Weapon") FText DisplayName;
	FString GetHUDName() const { return (DisplayName.IsEmpty() ? WeaponId.ToString() : DisplayName.ToString()).ToUpper(); }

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

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Firing")
	EAegisWeaponKind Kind = EAegisWeaponKind::Hitscan;

	/** Energy used per shot from the magazine (ARC-9: 1 unit per pulse). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Firing", meta = (ClampMin = "1"))
	int32 AmmoPerShot = 1;

	// ---------- Alt fire: Kodiak shock grenade / Vektor wave / ARC-9 sphere (GDD §6.2; values from the GDD) ----------

	/** Second tap within this time (while aiming) throws the grenade. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "AltFire", meta = (ClampMin = "0", Units = "s"))
	float AltDoubleTapWindow = 0.3f;
	/** Charges (Kodiak 3) and the time one charge takes to come back (8 s). 0 charges = cooldown based alt fire. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "AltFire", meta = (ClampMin = "0"))
	int32 AltCharges = 0;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "AltFire", meta = (ClampMin = "0", Units = "s"))
	float AltRechargeTime = 8.f;
	/** Vektor 4 s, ARC-9 12 s. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "AltFire", meta = (ClampMin = "0", Units = "s"))
	float AltCooldown = 0.f;
	/** ARC-9: 25 energy units. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "AltFire", meta = (ClampMin = "0"))
	int32 AltEnergyCost = 0;
	/** Grenade / explosion radius and damage (Kodiak 400 cm / 60, ARC-9 explosion 600 cm / 250). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "AltFire", meta = (ClampMin = "0", Units = "cm"))
	float AltRadius = 400.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "AltFire", meta = (ClampMin = "0"))
	float AltDamage = 60.f;
	/** Knock back speed (cm/s) for enemies in the radius. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "AltFire", meta = (ClampMin = "0", Units = "cm/s"))
	float AltKnockback = 900.f;
	/** Thrown projectile speed (cm/s) and fuse (s). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "AltFire", meta = (ClampMin = "0", Units = "cm/s"))
	float AltProjectileSpeed = 2200.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "AltFire", meta = (ClampMin = "0", Units = "s"))
	float AltFuseTime = 1.2f;
	/** Vektor gravity wave: cone length (1200 cm), half angle, throw speed of light enemies, held object mass limit (150 kg), hold time before it grabs. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "AltFire", meta = (ClampMin = "0", Units = "cm"))
	float WaveRange = 1200.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "AltFire", meta = (ClampMin = "1", ClampMax = "90", Units = "deg"))
	float WaveHalfAngle = 30.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "AltFire", meta = (ClampMin = "0", Units = "kg"))
	float HoldMaxMass = 150.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "AltFire", meta = (ClampMin = "0", Units = "s"))
	float HoldDelay = 0.3f;
	/** A thrown object deals 80 (light) .. 300 (heavy) damage. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "AltFire", meta = (ClampMin = "0"))
	float ThrowDamageMin = 80.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "AltFire", meta = (ClampMin = "0"))
	float ThrowDamageMax = 300.f;
	/** ARC-9 singularity: pull radius (1000 cm) and time (3 s). The explosion uses AltRadius / AltDamage. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "AltFire", meta = (ClampMin = "0", Units = "cm"))
	float SingularityPullRadius = 1000.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "AltFire", meta = (ClampMin = "0", Units = "s"))
	float SingularityDuration = 3.f;

	// ---------- Arc chain (Kind = Arc; ARC-9: 800 cm, 3 more targets, -20 % per jump) ----------

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Arc", meta = (ClampMin = "0", Units = "cm"))
	float ChainRange = 800.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Arc", meta = (ClampMin = "0"))
	int32 ChainTargets = 3;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Arc", meta = (ClampMin = "0", ClampMax = "1"))
	float ChainFalloffPerJump = 0.2f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Arc")
	FLinearColor ArcColor = FLinearColor(0.35f, 0.7f, 1.f);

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

	// ---------- Close-range power (Not in GDD §6.1, GDD §19.1, Karahan 22.12.2026: the Breacher) ----------

	/** Inside this range a medium enemy (health + armor up to MediumMaxHealth, no elite, no boss) dies from
	 *  MediumBodyShots good body shots, or from one shot aimed at the head. 0 = off. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Power", meta = (ClampMin = "0", Units = "cm")) float PowerRange = 0.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Power", meta = (ClampMin = "0")) float MediumMaxHealth = 320.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Power", meta = (ClampMin = "1")) int32 MediumBodyShots = 2;
	/** Pellets that must reach the body (not a shield or plate) for a good body shot. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Power", meta = (ClampMin = "1")) int32 MediumBodyPellets = 4;
	/** A lethal shot throws the body back at this speed (cm/s) and up at the second one. 0 = the enemy's own values. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Power", meta = (ClampMin = "0", Units = "cm/s")) float KillThrowSpeed = 0.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Power", meta = (ClampMin = "0", Units = "cm/s")) float KillThrowUp = 120.f;
	/** A lethal head shot bursts the head instead of knocking it off in one piece. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Power") bool bBurstHead = false;
	/** Impact on an enemy: camera shake (degrees), hit-stop (s) on a hit / on a kill, blood cloud size, heavy sound. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Power", meta = (ClampMin = "0")) float ImpactShake = 0.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Power", meta = (ClampMin = "0", Units = "s")) float ImpactHitStop = 0.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Power", meta = (ClampMin = "0", Units = "s")) float KillHitStop = 0.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Power", meta = (ClampMin = "0")) float ImpactBlood = 0.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Power") TObjectPtr<USoundBase> ImpactSound;

	// ---------- Ammo ----------

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Ammo", meta = (ClampMin = "1"))
	int32 MagazineSize = 30;

	// ---------- Audio (Not in GDD: weapon sounds, Nebil 12.12.2026) ----------
	/** One is picked at random for every shot (the "punch" of the shot). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Audio") TArray<TObjectPtr<USoundBase>> FireSounds;
	/** Room / tail layer of the shot, random pick. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Audio") TArray<TObjectPtr<USoundBase>> FireTailSounds;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Audio", meta = (ClampMin = "0")) float FireVolume = 1.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Audio", meta = (ClampMin = "0.1")) float FirePitch = 1.f;
	/** Volume and pitch with the suppressor on. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Audio", meta = (ClampMin = "0")) float SuppressedVolume = 0.35f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Audio", meta = (ClampMin = "0.1")) float SuppressedPitch = 1.35f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Audio") TObjectPtr<USoundBase> ReloadOutSound;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Audio") TObjectPtr<USoundBase> ReloadInSound;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Audio") TObjectPtr<USoundBase> DryFireSound;

	/** This weapon's reserve limit (GDD §4.10). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Ammo", meta = (ClampMin = "0"))
	int32 ReserveMax = 180;

	/** Not in GDD (Emrecan 22.12.2026): the pistol never runs out of spare magazines (it still has to be reloaded). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Ammo")
	bool bInfiniteReserve = false;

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

	// Not in GDD (Karahan 21.12.2026): recoil you have to control, spread that blooms, aiming down the sights.
	/** Random sideways kick per shot (degrees, +-), with a slight bias to one side (RecoilYawBias -1..1). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Handling", meta = (ClampMin = "0", Units = "deg")) float RecoilYaw = 0.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Handling", meta = (ClampMin = "-1", ClampMax = "1")) float RecoilYawBias = 0.f;
	/** Kick grows over a burst: x(1 + RecoilRamp * shots so far), up to x RecoilRampMax. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Handling", meta = (ClampMin = "0")) float RecoilRamp = 0.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Handling", meta = (ClampMin = "1")) float RecoilRampMax = 1.f;
	/** The kick is applied over this time (a short push, not a snap). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Handling", meta = (ClampMin = "0.001", Units = "s")) float RecoilKickTime = 0.04f;
	/** After the trigger is released the view settles back by this share of the climb, at RecoilRecoverySpeed deg/s. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Handling", meta = (ClampMin = "0", ClampMax = "1")) float RecoilRecoveryShare = 0.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Handling", meta = (ClampMin = "0", Units = "deg")) float RecoilRecoverySpeed = 10.f;
	/** Spread added per shot (degrees) up to SpreadMax, shrinking at SpreadRecovery deg/s. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Handling", meta = (ClampMin = "0", Units = "deg")) float SpreadPerShot = 0.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Handling", meta = (ClampMin = "0", Units = "deg")) float SpreadMax = 0.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Handling", meta = (ClampMin = "0", Units = "deg")) float SpreadRecovery = 6.f;
	/** Aiming down the sights: spread and recoil multipliers. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Handling", meta = (ClampMin = "0")) float AimSpreadMultiplier = 0.35f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Handling", meta = (ClampMin = "0")) float AimRecoilMultiplier = 0.7f;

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

	/** First upgrade strip on the left side of the model (model space, cm). Zero = the share of the bounds in DA_FeelTuning. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "View")
	FVector UpgradeStripPoint = FVector::ZeroVector;

	/** Not in GDD: model kick back per shot, cm, and how fast it returns (per second). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "View", meta = (ClampMin = "0", Units = "cm"))
	float ViewKickBack = 2.f;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "View", meta = (ClampMin = "0", Units = "deg"))
	float ViewKickPitch = 2.f;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "View", meta = (ClampMin = "0"))
	float ViewKickRecovery = 12.f;

	/** Not in GDD (Karahan 21.12.2026): random roll / yaw of the model per shot (degrees, +-). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "View", meta = (ClampMin = "0", Units = "deg")) float ViewKickRoll = 0.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "View", meta = (ClampMin = "0", Units = "deg")) float ViewKickYaw = 0.f;

	/** Not in GDD (Karahan 21.12.2026): aiming down the sights. The point of the model the eye looks through (the sight
	 *  window centre, model space); zero = the weapon only zooms. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "View|Aim") FVector SightOffset = FVector::ZeroVector;
	/** Model rotation while aiming (the barrel straight along the view). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "View|Aim") FRotator AimRotation = FRotator(0.f, -90.f, 0.f);
	/** Model kick (back / pitch) left while aiming, so the recoil never pushes the model through the eye. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "View|Aim", meta = (ClampMin = "0", ClampMax = "1")) float AimViewKick = 0.45f;
	/** Eye to sight distance (cm) and the time to raise the sights. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "View|Aim", meta = (ClampMin = "0", Units = "cm")) float AimEyeDistance = 14.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "View|Aim", meta = (ClampMin = "0.01", Units = "s")) float AimRaiseTime = 0.16f;

	/** Not in GDD (first-person arms): where the hand bones sit on the model, in the model's own space
	 *  (Tools/Content/setup_fp_arms.py). The right hand holds the pistol grip, the left the handguard / pump / magazine. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "View|Hands")
	FTransform RightHandGrip;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "View|Hands")
	FTransform LeftHandGrip;
	/** Left hand during the reload's "magazine out" part (on the magazine well). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "View|Hands")
	FTransform LeftHandMagazine;
	/** Pistol-size weapon: uses the rig's pistol reload. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "View|Hands")
	bool bPistolGrip = false;

	// ---------- Moving parts, own moves, knife (Not in GDD, Emrecan 22.12.2026: the pistol and the knife) ----------

	/** Slide of a pistol (same origin as ViewMesh): jumps back by SlideTravel with every shot, stays back on an empty magazine. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "View|Parts") TObjectPtr<class UStaticMesh> SlideMesh;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "View|Parts") FVector SlideTravel = FVector(0.f, -3.f, 0.f);
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "View|Parts", meta = (ClampMin = "0.01", Units = "s")) float SlideReturnTime = 0.07f;
	/** Magazine (same origin): falls out and comes back in the left hand during the reload move. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "View|Parts") TObjectPtr<class UStaticMesh> MagazineMesh;

	/** Played when the weapon comes into the hands (only its Sound events fire). No keys = the plain raise. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "View|Moves") FAegisFPMove EquipMove;
	/** Own reload move instead of the rig's (normalised 0..1). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "View|Moves") FAegisFPMove ReloadMove;

	/** One-handed weapon: the left hand does not hold it but stays here (camera space, cm). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "View|Hands") bool bOneHanded = false;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "View|Hands", meta = (EditCondition = "bOneHanded")) FTransform LeftHandRest;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "View|Hands", meta = (EditCondition = "bOneHanded")) float LeftHandCurl = 1.5f;
	/** One-handed: how tight the fist closes round the handle (1 = as round the pistol grip). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "View|Hands", meta = (EditCondition = "bOneHanded")) float RightHandCurl = 1.f;
	/** One-handed: how far the elbows follow the turn of the hand (0 = always down and out, 1 = as in the rifle grip). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "View|Hands", meta = (EditCondition = "bOneHanded", ClampMin = "0", ClampMax = "1")) float ElbowFromGrip = 0.1f;

	/** Kind = Melee: swings of the fire button, one after another; the next one may start RPM apart. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Melee") TArray<FAegisFPMove> LightMoves;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Melee") FAegisFPMove HeavyMove;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Melee") FAegisMeleeStrike LightStrike;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Melee") FAegisMeleeStrike HeavyStrike;
	/** Both fists hold it (the left one at LeftHandGrip); curl and elbows as for a one-handed weapon. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "View|Hands") bool bTwoHandedHilt = false;
	/** 0 = elbows where the rig wants them, 1 = straight below the hands (raised arms come from the lower edge of the screen, not from the sides). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "View|Hands", meta = (ClampMin = "0", ClampMax = "1")) float ElbowDrop = 0.f;
	/** Executions with this weapon in the hands, instead of those of the rig (Direction must be set; at least one for each of 0, 1, 2). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Melee|Executions") TArray<FAegisFPMove> GloryKills;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Melee|Executions") TArray<FAegisFPMove> Takedowns;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Melee|Beam") FAegisBladeWaveData HeavyWave;
	/** Plasma blade: the burning edge (same origin as ViewMesh). It ignites along the blade after the draw; its material reads Ignite and Swing. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Melee|Beam") TObjectPtr<class UStaticMesh> BeamMesh;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Melee|Beam", meta = (ClampMin = "0", Units = "s")) float BeamIgniteDelay = 0.14f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Melee|Beam", meta = (ClampMin = "0.01", Units = "s")) float BeamIgniteTime = 0.18f;
	/** Root and tip of the edge (model space): light and trail run between them. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Melee|Beam") FVector BeamRoot = FVector(0.f, 11.f, -2.f);
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Melee|Beam") FVector BeamTip = FVector(0.f, 45.f, -3.f);
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Melee|Beam") FLinearColor BeamLightColor = FLinearColor(1.f, 0.16f, 0.05f);
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Melee|Beam", meta = (ClampMin = "0")) float BeamLightIntensity = 0.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Melee|Beam", meta = (ClampMin = "0", Units = "cm")) float BeamLightRadius = 320.f;
	/** A hit makes the light flare up to this multiple; it falls back within BeamFlashTime. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Melee|Beam", meta = (ClampMin = "1")) float BeamFlash = 5.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Melee|Beam", meta = (ClampMin = "0.01", Units = "s")) float BeamFlashTime = 0.16f;
	/** Loop while it burns; a swing raises pitch and volume by up to these shares. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Melee|Beam") TObjectPtr<USoundBase> BeamHum;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Melee|Beam", meta = (ClampMin = "0")) float BeamHumVolume = 0.3f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Melee|Beam", meta = (ClampMin = "0")) float BeamHumSwingPitch = 0.5f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Melee|Beam", meta = (ClampMin = "0")) float BeamHumSwingVolume = 1.2f;
	/** Light trail of a swing: how long it hangs in the air, and the tip speed (cm/s) at which it starts / is full. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Melee|Beam") TObjectPtr<class UMaterialInterface> BeamTrailMaterial;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Melee|Beam", meta = (ClampMin = "0.01", Units = "s")) float BeamTrailTime = 0.13f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Melee|Beam", meta = (ClampMin = "0")) float BeamTrailMinSpeed = 220.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Melee|Beam", meta = (ClampMin = "1")) float BeamTrailFullSpeed = 700.f;

	/** After this pause the combo starts again with the first swing. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Melee", meta = (ClampMin = "0", Units = "s")) float ComboResetTime = 0.9f;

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
