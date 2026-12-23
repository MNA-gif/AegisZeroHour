// GDD §14.3 Core classes · UAegisEnemyData (DA_Enemy_*), GDD §5.1 roles [AYAR], GDD §5.3 Ch1 Elite chain, GDD §4.9 sight
// Fields marked "Not in GDD" start from a play-test guess. Health scaling per chapter and the loot table arrive later (M1).

#pragma once

#include "CoreMinimal.h"
#include "Engine/DataAsset.h"
#include "GameplayTagContainer.h"
#include "AegisGameplayTags.h"
#include "Enemies/AegisActiveRagdollComponent.h"
#include "AegisEnemyData.generated.h"

class UAegisVitalsTuning;
class UStateTree;

/** One limb that can come off: the bone it hangs from and the piece cut from the model (Tools/Content/make_gibs.py). */
USTRUCT(BlueprintType)
struct FAegisGibPiece
{
	GENERATED_BODY()

	/** Limb root bone, e.g. upperarm_l, thigh_r, head. Hidden on the body (with its children) when the limb comes off. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Gore") FName Bone;

	/** Static mesh whose pivot is that bone in the reference pose. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Gore") TObjectPtr<class UStaticMesh> Mesh;
};

/** One armor plate on an enemy (Not in GDD; Nebil 12.12.2026): it takes the hits, breaks off and leaves a glowing yellow weak point. */
USTRUCT(BlueprintType)
struct FAegisArmorPlateDef
{
	GENERATED_BODY()

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Plate") FName Id;
	/** Bone (model) the plate sits on. With a gray box body: the actor root. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Plate") FName Bone;
	/** In the bone's space (cm / degrees). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Plate") FVector Offset = FVector::ZeroVector;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Plate") FRotator Rotation = FRotator::ZeroRotator;
	/** Size of the plate in cm (X, Y, Z of the cube mesh). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Plate") FVector Size = FVector(30.f, 30.f, 30.f);
	/** Damage the plate takes before it breaks. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Plate", meta = (ClampMin = "1")) float Health = 60.f;
	/** Own mesh; empty = the engine cube. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Plate") TObjectPtr<class UStaticMesh> Mesh;
};

UENUM(BlueprintType)
enum class EAegisRangedMode : uint8
{
	/** One hitscan shot (Glass Cannon, Support). */
	Hitscan,
	/** GDD §5.3 Plasma Mortar Gunner / Arc Bomber: a shell with a ground marker, explodes after the flight time. */
	Mortar,
	/** GDD §5.3 Solar Spear Gunner: a beam that tracks the target for BeamDuration. */
	Beam
};

/** GDD §5.3 chapter variants and elites: special abilities, all off by default. Every number here is Not in GDD (play-test guesses). */
USTRUCT(BlueprintType)
struct FAegisEnemySpecial
{
	GENERATED_BODY()

	// ---- Ranged modes ----
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Ranged Mode") EAegisRangedMode RangedMode = EAegisRangedMode::Hitscan;
	/** Mortar: time from the shot to the explosion (the ground marker shows where). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Ranged Mode", meta = (ClampMin = "0.1", Units = "s")) float MortarFlightTime = 1.6f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Ranged Mode", meta = (ClampMin = "0", Units = "cm")) float MortarRadius = 320.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Ranged Mode") FLinearColor MortarColor = FLinearColor(0.2f, 0.6f, 1.f);
	/** Mortar aims where the player will be: velocity x this fraction of the flight time (0 = at the player's feet). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Ranged Mode", meta = (ClampMin = "0", ClampMax = "1")) float MortarLead = 0.6f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Ranged Mode", meta = (ClampMin = "0.1", Units = "s")) float BeamDuration = 1.5f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Ranged Mode", meta = (ClampMin = "0")) float BeamDamagePerSecond = 40.f;
	/** How fast the beam turns towards the target, deg/s (slow = the player can strafe out of it). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Ranged Mode", meta = (ClampMin = "1", Units = "deg/s")) float BeamTurnSpeed = 45.f;

	// ---- Buried ambush (Sand Hunter) and burrowing (Sand Claw) ----
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Burrow") bool bBuriedStart = false;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Burrow", meta = (ClampMin = "0", Units = "cm")) float EmergeRadius = 700.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Burrow", meta = (ClampMin = "0", Units = "cm/s")) float EmergeLungeSpeed = 900.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Burrow") bool bBurrows = false;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Burrow", meta = (ClampMin = "0", Units = "s")) float BurrowInterval = 9.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Burrow", meta = (ClampMin = "0", Units = "s")) float BurrowTravelTime = 1.4f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Burrow", meta = (ClampMin = "0", Units = "cm")) float BurrowMinPlayerDistance = 500.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Burrow", meta = (ClampMin = "0", Units = "cm")) float EmergeSlamRadius = 300.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Burrow", meta = (ClampMin = "0")) float EmergeSlamDamage = 25.f;

	// ---- Support abilities ----
	/** Thermal Shield Medic: brings a dead ally back once with ReviveHealthFraction health. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Support") bool bReviveAllies = false;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Support", meta = (ClampMin = "0", Units = "cm")) float ReviveRadius = 1500.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Support", meta = (ClampMin = "0", Units = "s")) float ReviveCastTime = 1.5f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Support", meta = (ClampMin = "0", ClampMax = "1")) float ReviveHealthFraction = 0.5f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Support", meta = (ClampMin = "0")) int32 ReviveCharges = 1;
	/** Techno-Priest / Angel Relay: allies inside the dome take DomeDamageMultiplier damage (instead of the bond). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Support") bool bShieldDome = false;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Support", meta = (ClampMin = "0", Units = "cm")) float DomeRadius = 650.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Support", meta = (ClampMin = "0", ClampMax = "1")) float DomeDamageMultiplier = 0.4f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Support") FLinearColor DomeColor = FLinearColor(0.3f, 0.8f, 1.f);
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Support") TObjectPtr<class UMaterialInterface> DomeMaterial;
	/** Nano-Repair Drone: heals allies around it. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Support") bool bHealAllies = false;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Support", meta = (ClampMin = "0", Units = "cm")) float HealRadius = 800.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Support", meta = (ClampMin = "0")) float HealPerSecond = 25.f;
	/** Drones and relays hover: the model floats this high (collision stays on the ground). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Support", meta = (ClampMin = "0", Units = "cm")) float HoverHeight = 0.f;

	// ---- Elite / rusher specials ----
	/** Cryo Juggernaut: slows the player inside AuraRadius to AuraSpeedMultiplier (GDD: -30 %). 0 radius = none. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Aura", meta = (ClampMin = "0", Units = "cm")) float AuraRadius = 0.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Aura", meta = (ClampMin = "0", ClampMax = "1")) float AuraSpeedMultiplier = 0.7f;
	/** Ice Breaker: shield on the front. Shots inside this half angle do FrontShieldDamageMultiplier. 0 = no shield. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Shield", meta = (ClampMin = "0", ClampMax = "180", Units = "deg")) float FrontShieldHalfAngle = 0.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Shield", meta = (ClampMin = "0", ClampMax = "1")) float FrontShieldDamageMultiplier = 0.25f;
	/** Shield rush: faster inside ChargeMin..ChargeMax range of the target (1 = none). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Shield", meta = (ClampMin = "1")) float ChargeSpeedMultiplier = 1.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Shield", meta = (ClampMin = "0", Units = "cm")) float ChargeMinRange = 400.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Shield", meta = (ClampMin = "0", Units = "cm")) float ChargeMaxRange = 1800.f;
	/** Faulty Seraphim Prototype: blinks next to the player. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Teleport") bool bTeleports = false;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Teleport", meta = (ClampMin = "0", Units = "s")) float TeleportInterval = 6.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Teleport", meta = (ClampMin = "0", Units = "cm")) float TeleportMinRange = 500.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Teleport", meta = (ClampMin = "0", Units = "cm")) float TeleportMaxRange = 1400.f;
	/** Adrenaline Mutant: after death a blast goes off at the corpse after this delay (0 = none); the ground ring shows it. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Death Blast", meta = (ClampMin = "0", Units = "s")) float DeathBlastDelay = 0.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Death Blast", meta = (ClampMin = "0", Units = "cm")) float DeathBlastRadius = 300.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Death Blast", meta = (ClampMin = "0")) float DeathBlastDamage = 35.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Death Blast") FLinearColor DeathBlastColor = FLinearColor(1.f, 0.2f, 0.05f);

	bool HasAny() const
	{
		return bBuriedStart || bBurrows || bReviveAllies || bShieldDome || bHealAllies || HoverHeight > 0.f || AuraRadius > 0.f || FrontShieldHalfAngle > 0.f
			|| ChargeSpeedMultiplier > 1.f || bTeleports || DeathBlastDelay > 0.f || RangedMode == EAegisRangedMode::Beam;
	}
};

UCLASS(BlueprintType)
class AEGISGAMEPLAY_API UAegisEnemyData : public UPrimaryDataAsset
{
	GENERATED_BODY()

public:
	/** Enemy.Role.Rusher / Support / GlassCannon (GDD §5.1). Behaviour comes from this role. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Enemy", meta = (Categories = "Enemy.Role"))
	FGameplayTag Role;

	/** GDD §5.1 Elite variant of the role (x2.5 health, one new ability; at most 3 per chapter). It costs Elite points
	 *  in the AI Director (GDD §5.2) and rolls the Elite loot row. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Enemy")
	bool bElite = false;

	/** The tag the AI Director and the loot table look up: Enemy.Role.Elite for an Elite, otherwise Role. */
	UFUNCTION(BlueprintPure, Category = "Aegis|Enemy")
	FGameplayTag GetDirectorRole() const { return bElite ? AegisTags::Enemy_Role_Elite.GetTag() : Role; }

	/** GDD §8: set on bosses; the enemy gets a UAegisBossComponent. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Boss")
	TObjectPtr<class UAegisBossData> Boss;

	/** GDD §5.3 chapter variants and elite specials. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Special")
	FAegisEnemySpecial Special;

	/** Health and armor (Rusher 150 / 50). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Enemy")
	TObjectPtr<UAegisVitalsTuning> Vitals;

	/** Decision logic (ST_*), run by AAegisAIController. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Enemy")
	TObjectPtr<UStateTree> StateTree;

	/** Speed in Combat. Not in GDD. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Movement", meta = (ClampMin = "0", Units = "cm/s"))
	float RunSpeed = 650.f;

	/** Speed outside Combat (GDD §4.9 alarm states: Suspicious walks to the noise, Search walks the area). Not in GDD. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Movement", meta = (ClampMin = "0", Units = "cm/s"))
	float WalkSpeed = 250.f;

	// ---------- Perception (GDD §4.9) ----------

	/** Sight range in a lit place (in the dark it drops to DA_DetectionTuning.DarkSightRadius). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Perception", meta = (ClampMin = "0", Units = "cm"))
	float SightRadius = 2500.f;

	/** Whole cone (70 degrees = 35 to each side). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Perception", meta = (ClampMin = "0", ClampMax = "360", Units = "deg"))
	float SightConeDegrees = 70.f;

	// ---------- Melee attack (GDD §5.1) ----------

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Attack", meta = (ClampMin = "0"))
	float MeleeDamage = 40.f;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Attack")
	FGameplayTag MeleeDamageType;

	/** Scream / howl before the hit lands. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Attack", meta = (ClampMin = "0", Units = "s"))
	float AttackTelegraphTime = 0.5f;

	/** Not in GDD: starts an attack within this distance (actor centres). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Attack", meta = (ClampMin = "0", Units = "cm"))
	float AttackRange = 180.f;

	/** Not in GDD: the hit lands if the target is still within this distance. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Attack", meta = (ClampMin = "0", Units = "cm"))
	float AttackHitRange = 230.f;

	/** Not in GDD: pause after the hit. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Attack", meta = (ClampMin = "0", Units = "s"))
	float AttackRecoveryTime = 0.8f;

	/** Not in GDD: without an attack token the enemy waits at this distance. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Attack", meta = (ClampMin = "0", Units = "cm"))
	float HoldDistance = 450.f;

	// ---------- Ranged attack (GDD §5.1, §5.2; M1 decision: hitscan + visible tracer) ----------
	// Same telegraph -> shot -> recovery phases as the melee attack (AttackTelegraphTime = aim time,
	// AttackRecoveryTime = pause after the shot). Needs a ranged attack token (DA_CombatTuning.MaxRangedAttackers).

	/** True: the attack is a hitscan shot instead of a melee hit (driven by the "Aegis Ranged Combat" StateTree task). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Ranged")
	bool bRangedAttack = false;

	/** Support: "weak damage" (GDD §5.1); the number is Not in GDD. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Ranged", meta = (ClampMin = "0"))
	float RangedDamage = 8.f;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Ranged")
	FGameplayTag RangedDamageType;

	/** Not in GDD: random cone around the aim line (half angle). A shot outside the target's capsule misses. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Ranged", meta = (ClampMin = "0", Units = "deg"))
	float RangedSpreadDegrees = 2.f;

	/** Not in GDD: longest shot. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Ranged", meta = (ClampMin = "0", Units = "cm"))
	float RangedMaxRange = 3000.f;

	/** Not in GDD: GDD §5.1 "stays back" = keeps about this far from the target (holds and shoots up to 25 % farther). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Ranged", meta = (ClampMin = "0", Units = "cm"))
	float PreferredRange = 1600.f;

	/** Not in GDD: GDD §5.1 Support "flees when the player comes close" = closer than this. 0 = never flees. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Ranged", meta = (ClampMin = "0", Units = "cm"))
	float FleeDistance = 700.f;

	/** Not in GDD: one flight goes to a NavMesh point about this far away from the player. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Ranged", meta = (ClampMin = "0", Units = "cm"))
	float FleeStep = 900.f;

	/** Muzzle on the model (socket or bone); without it the shot starts at the head. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Ranged")
	FName MuzzleSocket;

	/** Lyra tracer (User.Trigger, User.MuzzlePosition, User.ImpactPositions). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Ranged")
	TObjectPtr<class UNiagaraSystem> TracerFX;

	/** Not in GDD: the aim stops following the target this long before the shot, so a dash out of the line dodges it
	 *  (GDD §5.1 Glass Cannon counter: "dodge with Dash"). 0 = aims at the target when it fires. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Ranged", meta = (ClampMin = "0", Units = "s"))
	float AimLockTime = 0.f;

	/** Not in GDD: aims this high above the target's centre (upper body), so the laser points at the player's view. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Ranged", meta = (Units = "cm"))
	float AimHeightOffset = 0.f;

	/** GDD §5.1 Glass Cannon: red laser along the aim line during the telegraph. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Ranged|Laser")
	bool bAimLaser = false;

	/** Material with vector "Color" and scalar "Glow" on a stretched cylinder (M_SupportBond works). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Ranged|Laser")
	TObjectPtr<class UMaterialInterface> AimLaserMaterial;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Ranged|Laser")
	FLinearColor AimLaserColor = FLinearColor(1.f, 0.02f, 0.01f);

	/** Not in GDD. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Ranged|Laser", meta = (ClampMin = "0", Units = "cm"))
	float AimLaserWidth = 1.5f;

	/** Not in GDD: brightness at the start of the telegraph; it doubles up to the shot (and blinks once the aim is locked). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Ranged|Laser", meta = (ClampMin = "0"))
	float AimLaserGlow = 10.f;

	/** GDD §5.1 Glass Cannon: rising electronic sound over the telegraph (attached to the enemy, stopped if the shot is cancelled). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Ranged|Sound")
	TObjectPtr<class USoundBase> TelegraphSound;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Ranged|Sound")
	TObjectPtr<class USoundBase> ShotSound;

	// ---------- GDD §10 enemy voice (efforts and barks; any may be empty) ----------

	/** Grunt when hit (only some hits: PainVoiceChance, and never more often than VoiceCooldown). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Voice")
	TObjectPtr<class USoundBase> PainSound;

	/** Death cry (not played on a headshot kill). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Voice")
	TObjectPtr<class USoundBase> DeathSound;

	/** Effort at the start of a melee attack (the telegraph), so the player hears it coming. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Voice")
	TObjectPtr<class USoundBase> AttackSound;

	/** Bark when the alarm reaches Combat (the enemy has seen the player). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Voice")
	TObjectPtr<class USoundBase> AlertSound;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Voice", meta = (ClampMin = "0", ClampMax = "1"))
	float PainVoiceChance = 0.4f;

	/** Seconds between two voice lines of the same enemy (death ignores it). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Voice", meta = (ClampMin = "0", Units = "s"))
	float VoiceCooldown = 1.6f;

	/** Distance falloff for the voice (the Paragon cues have none, so without it they play as 2D sound). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Voice")
	TObjectPtr<class USoundAttenuation> VoiceAttenuation;

	/** Mix class for the voice (SC_Voice, so the Voice volume slider controls it). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Voice")
	TObjectPtr<class USoundClass> VoiceSoundClass;

	// ---------- GDD §10 footsteps (one step per stride while moving on the ground; heard before the enemy is seen) ----------

	/** Off = silent feet (hovering machines). The sounds come from the surface: Project Settings > Aegis Footsteps. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Footsteps")
	bool bFootsteps = true;

	/** 0 = a person, 1 = a giant: heavy layer, deeper surface, the ground shakes a little near the player. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Footsteps", meta = (ClampMin = "0", ClampMax = "1"))
	float StepWeight = 0.f;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Footsteps")
	TObjectPtr<class USoundAttenuation> FootstepAttenuation;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Footsteps")
	TObjectPtr<class USoundConcurrency> FootstepConcurrency;

	/** Only for models without foot bones (the others step when a foot of the animation lands): distance between two
	 *  steps at WalkSpeed and at RunSpeed (blended by speed). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Footsteps", meta = (ClampMin = "10", Units = "cm"))
	float StepStrideWalk = 110.f;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Footsteps", meta = (ClampMin = "10", Units = "cm"))
	float StepStrideRun = 200.f;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Footsteps", meta = (ClampMin = "0"))
	float StepVolumeWalk = 0.55f;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Footsteps", meta = (ClampMin = "0"))
	float StepVolumeRun = 1.f;

	/** Heavy enemies: below 1 (deeper steps). A small random spread is added. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Footsteps", meta = (ClampMin = "0.2", ClampMax = "3"))
	float StepPitch = 1.f;

	/** No steps below this ground speed (turning on the spot, shuffling). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Footsteps", meta = (ClampMin = "0", Units = "cm/s"))
	float StepMinSpeed = 60.f;

	// ---------- High ground (GDD §5.1 Glass Cannon "takes high points or the back line") ----------

	/** Looks for a free AAegisPerchPoint (high point placed in the level) that sees the target, walks there and shoots from it. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Ranged|High Ground")
	bool bUsesPerches = false;

	/** Not in GDD: perches farther than this from the enemy are ignored. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Ranged|High Ground", meta = (ClampMin = "0", Units = "cm"))
	float PerchSearchRadius = 3000.f;

	/** Not in GDD: a perch must be at least this far from the target ("back line"). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Ranged|High Ground", meta = (ClampMin = "0", Units = "cm"))
	float PerchMinTargetDistance = 1000.f;

	/** Not in GDD: on its perch, it looks for another one after not seeing the target this long. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Ranged|High Ground", meta = (ClampMin = "0", Units = "s"))
	float PerchNoSightTime = 3.f;

	// ---------- Chain pull (GDD §5.3 Ch1 Elite "Zincirli Fedai": throws a chain and pulls the player) ----------
	// Wind-up (telegraph, aim follows the target until ChainAimLockTime before the throw) -> the chain head flies
	// along the locked line -> on a hit the player is pulled to the enemy -> cooldown. A stagger stops it;
	// a dash i-frame (State.Invulnerable) lets the chain pass through. All numbers Not in GDD.

	/** True: the "Aegis Chase Target" task throws the chain when the target is between ChainMinRange and ChainMaxRange. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Chain")
	bool bChainPull = false;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Chain", meta = (ClampMin = "0", Units = "cm"))
	float ChainMinRange = 600.f;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Chain", meta = (ClampMin = "0", Units = "cm"))
	float ChainMaxRange = 1800.f;

	/** Telegraph before the throw (attack glint at the hand, ChainWindupSound plays). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Chain", meta = (ClampMin = "0", Units = "s"))
	float ChainWindupTime = 0.8f;

	/** The aim stops following the target this long before the throw. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Chain", meta = (ClampMin = "0", Units = "s"))
	float ChainAimLockTime = 0.25f;

	/** Flight speed of the chain head. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Chain", meta = (ClampMin = "1", Units = "cm/s"))
	float ChainSpeed = 4000.f;

	/** Extra radius of the chain head around the flight line (added to the target's capsule radius). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Chain", meta = (ClampMin = "0", Units = "cm"))
	float ChainHitRadius = 30.f;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Chain", meta = (ClampMin = "0"))
	float ChainDamage = 10.f;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Chain")
	FGameplayTag ChainDamageType;

	/** Speed the hooked player is pulled with. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Chain", meta = (ClampMin = "0", Units = "cm/s"))
	float ChainPullSpeed = 1800.f;

	/** The pull stops this close to the enemy (then the normal melee attack follows). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Chain", meta = (ClampMin = "0", Units = "cm"))
	float ChainPullStopDistance = 220.f;

	/** The pull never lasts longer than this. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Chain", meta = (ClampMin = "0", Units = "s"))
	float ChainPullMaxTime = 1.2f;

	/** Time after a throw (hit or miss) before the next one. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Chain", meta = (ClampMin = "0", Units = "s"))
	float ChainCooldown = 6.f;

	/** Hand socket or bone the chain starts at; without it the chain starts at the head. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Chain")
	FName ChainSocket;

	/** Real chain links instead of the glowing line (GDD 21.8). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Chain") TObjectPtr<UStaticMesh> ChainLinkMesh;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Chain", meta = (Units = "cm")) float ChainLinkLength = 11.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Chain", meta = (ClampMin = "0.1")) float ChainLinkScale = 1.f;
	/** Hangs at the end of the links; lies along +x from its eye. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Chain") TObjectPtr<UStaticMesh> ChainHookMesh;

	/** Chain line look (same material parameters as the aim laser: Color, Glow). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Chain")
	TObjectPtr<UMaterialInterface> ChainMaterial;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Chain")
	FLinearColor ChainColor = FLinearColor(0.35f, 0.3f, 0.25f);

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Chain", meta = (ClampMin = "0", Units = "cm"))
	float ChainWidth = 5.f;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Chain", meta = (ClampMin = "0"))
	float ChainGlow = 1.f;

	/** Played on the enemy during the wind-up (stopped if the throw is cancelled). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Chain")
	TObjectPtr<USoundBase> ChainWindupSound;

	/** Played at the player when the chain hooks. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Chain")
	TObjectPtr<USoundBase> ChainHitSound;

	// ---------- Support bond (GDD §5.1) ----------

	/** GDD §5.1 Support: bonds at most 4 allies. 0 = this enemy gives no bond. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Bond", meta = (ClampMin = "0"))
	int32 BondMaxTargets = 0;

	/** GDD §5.1: allies within 1500 cm. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Bond", meta = (ClampMin = "0", Units = "cm"))
	float BondRadius = 1500.f;

	/** GDD §5.1: +30 % damage resistance for a bonded ally (damage taken x 0.7). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Bond", meta = (ClampMin = "0", ClampMax = "1"))
	float BondDamageResistance = 0.3f;

	/** GDD §5.1: +25 % fire rate for a bonded ally. The pause after an attack is divided by 1.25; the telegraph keeps
	 *  its length so the player can still read it. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Bond", meta = (ClampMin = "0"))
	float BondFireRateBonus = 0.25f;

	/** Visible beam (GDD §5.1): material with vector "Color" and scalar "Glow" on a stretched cylinder. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Bond")
	TObjectPtr<class UMaterialInterface> BondBeamMaterial;

	/** Not in GDD. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Bond", meta = (ClampMin = "0", Units = "cm"))
	float BondBeamWidth = 4.f;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Bond")
	FLinearColor BondColor = FLinearColor(0.1f, 0.6f, 1.f);

	/** Not in GDD: beam brightness, and the "light glow" of a bonded ally (GDD §5.1). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Bond", meta = (ClampMin = "0"))
	float BondBeamGlow = 8.f;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Bond", meta = (ClampMin = "0"))
	float BondedGlow = 1.5f;

	// ---------- Stagger (GDD §4.2, §4.8) ----------

	/** False for heavy enemies and bosses. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Stagger")
	bool bCanBeStaggered = true;

	/** False for bosses. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Stagger")
	bool bCanBeGloryKilled = true;

	/** Rusher 0.6 s, Support and Glass Cannon 1.0 s. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Stagger", meta = (ClampMin = "0", Units = "s"))
	float SlideKickStaggerTime = 0.6f;

	// ---------- Character model ----------

	/** Skinned model. When set, the gray box body and head become invisible hit volumes (the head follows HeadBone). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Character")
	TObjectPtr<class USkeletalMesh> CharacterMesh;

	/** ABP_<Enemy>: locomotion only (reads the pawn velocity). Actions below play as montages on top. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Character")
	TSubclassOf<class UAnimInstance> AnimClass;

	/** Set = the body runs on UAegisLocomotionAnim with these clips and moves instead of AnimClass (bosses, GDD 21.8). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Aegis|Model")
	TObjectPtr<class UAegisLocomotionSet> Locomotion;

	/** GDD §5.1: played over AttackTelegraphTime (the rate is fitted). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Character")
	TObjectPtr<class UAnimMontage> TelegraphMontage;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Character")
	TObjectPtr<class UAnimMontage> StrikeMontage;

	/** Loops while staggered (glory stagger and execution too); stopped when the stagger ends. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Character")
	TObjectPtr<class UAnimMontage> StaggerMontage;

	/** Holds its last frame (auto blend-out off on the asset). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Character")
	TObjectPtr<class UAnimMontage> DeathMontage;

	/** GDD §4.8: flinch on every blow of a glory kill - hit from the front / from behind (the stagger loop resumes after). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Character")
	TObjectPtr<class UAnimMontage> GloryHitFrontMontage;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Character")
	TObjectPtr<class UAnimMontage> GloryHitBackMontage;

	/** GDD §19.9: thrown to the floor in an execution - on its back / on its face (holds its last frame, setup_glory_falls.py). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Character")
	TObjectPtr<class UAnimMontage> GloryFallBackMontage;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Character")
	TObjectPtr<class UAnimMontage> GloryFallFaceMontage;

	/** Turn speed of the body to the execution facing (deg/s). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Character", meta = (ClampMin = "0"))
	float ExecutionTurnSpeed = 900.f;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Character")
	FName HeadBone = TEXT("head");

	/** Detailed head (e.g. a MetaHuman face with hair) carried by HeadBone; CharacterMesh is then a version without a head.
	 *  The first skeletal mesh in it is the face that talks. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Character")
	TSubclassOf<AActor> HeadActorClass;

	/** Place of the detailed head relative to HeadBone. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Character", meta = (EditCondition = "HeadActorClass != nullptr"))
	FTransform HeadActorTransform;

	/** Mesh placement in the capsule (feet at the capsule bottom, facing +X). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Character")
	FVector MeshOffset = FVector(0.f, 0.f, -90.f);

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Character")
	float MeshYaw = -90.f;

	/** Uniform scale of the model. Tripo exports are 100 cm tall (GDD §11 human = 180 cm): 1.8 (Nebil 14.12.2026). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Character", meta = (ClampMin = "0.01"))
	float MeshScale = 1.f;

	/** Radius of the torso hit cylinder ("Body") in cm. It must stay inside the arms, or arm shots hit the torso and no
	 *  limb comes off. Paragon models 35; Tripo models (slimmer, arms close to the chest) 22 (Nebil 14.12.2026). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Character", meta = (ClampMin = "5.0"))
	float BodyRadius = 35.f;

	/** Translucent fresnel overlay (vector "Color", scalar "Glow") for telegraph / stagger / glory stagger on the model. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Character")
	TObjectPtr<class UMaterialInterface> StateOverlayMaterial;

	// ---------- Gray box look ----------

	/** Not in GDD: body stays this long after death (the blood subsystem also caps the number of bodies). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Look", meta = (ClampMin = "0", Units = "s"))
	float CorpseLifeSpan = 25.f;

	/** M_Graybox (vector "Color", scalar "Glow"); body and head use it. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Look")
	TObjectPtr<class UMaterialInterface> GrayboxMaterial;

	/** Not in GDD: emissive strength of the glory-stagger glow. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Look", meta = (ClampMin = "0"))
	float GloryStaggerGlow = 6.f;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Look")
	FLinearColor BodyColor = FLinearColor(0.5f, 0.08f, 0.06f);

	/** GDD §4.8: orange neural glow while glory-stagger. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Look")
	FLinearColor GloryStaggerColor = FLinearColor(1.f, 0.35f, 0.f);

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Look")
	FLinearColor StaggerColor = FLinearColor(0.55f, 0.55f, 0.6f);

	// ---------- Gore (GDD §4.8 gore rule; dismemberment itself is Not in GDD) ----------

	/** Limbs that come off when the killing shot hits them (aegis.Gore 0 = reduced violence, nothing comes off). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Gore")
	TArray<FAegisGibPiece> GibPieces;

	/** Not in GDD: speed of a piece along the shot, and upward, cm/s. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Gore", meta = (ClampMin = "0", Units = "cm/s"))
	float GibSpeed = 450.f;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Gore", meta = (ClampMin = "0", Units = "cm/s"))
	float GibUpSpeed = 250.f;

	/** Not in GDD: random spin of a piece, deg/s. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Gore", meta = (ClampMin = "0"))
	float GibSpin = 540.f;

	/** Not in GDD: how long a piece stays. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Gore", meta = (ClampMin = "0", Units = "s"))
	float GibLifeTime = 6.f;

	/** Burst at the wound (GDD §4.8: blood + hydraulic fluid + sparks). Niagara with User.ImpactPositions / ImpactNormals / NumberOfHits. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Gore")
	TObjectPtr<class UNiagaraSystem> GibFX;

	// ---------- Hit feel + ragdoll (Not in GDD: feel values) ----------

	/** A shot kill turns the model into a physics ragdoll (glory kills and takedowns keep their animation). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Feel") bool bRagdollOnDeath = true;
	/** Speed given to the ragdoll along the killing shot (cm/s), scaled by 1 + damage / max health. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Feel", meta = (ClampMin = "0", Units = "cm/s")) float RagdollImpulse = 520.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Feel", meta = (ClampMin = "0", Units = "cm/s")) float RagdollUpImpulse = 160.f;
	/** Ragdoll physics asset (main-bone capsules + human joint limits, Tools/Content/build_ragdolls.py). Also the hit bodies while alive. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Feel") TObjectPtr<class UPhysicsAsset> RagdollPhysicsAsset;
	/** Share of the death push every body gets (the rest goes to the hit bone, which twists the body). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Feel", meta = (ClampMin = "0", ClampMax = "1")) float RagdollWholeBodyShare = 0.7f;
	/** Share of the enemy's own run velocity the ragdoll keeps (momentum). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Feel", meta = (ClampMin = "0", ClampMax = "1")) float RagdollKeepVelocity = 1.f;
	/** Overkill push: the death push grows by damage / max health, up to this much extra (0.6 = x1.6 at most). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Feel", meta = (ClampMin = "0")) float RagdollOverkillMax = 0.6f;
	/** Most speed a fresh corpse may have (cm/s); stops a running enemy + shotgun blast from sliding across the map. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Feel", meta = (ClampMin = "0", Units = "cm/s")) float RagdollMaxSpeed = 1100.f;
	/** High-friction, no-bounce material for the corpse (bodies grip the floor instead of sliding). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Feel") TObjectPtr<class UPhysicalMaterial> RagdollPhysMaterial;
	/** GDD §19.3: muscles, balance and rest of the dying body. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Feel") FAegisActiveRagdollTuning ActiveRagdoll;
	/** Not in GDD (Karahan 21.12.2026): a hit jolts the body physically (partial physics blend from HitReactBone down). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Feel") FName HitReactBone = TEXT("spine_01");
	/** Physics blend weight right after a hit (0 = off) and how long it takes to fade back to the animation. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Feel", meta = (ClampMin = "0", ClampMax = "1")) float HitReactBlend = 0.45f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Feel", meta = (ClampMin = "0.01", Units = "s")) float HitReactTime = 0.28f;
	/** Push on the hit bone per hit (cm/s, velocity change), scaled by damage / 20 (clamped 0.5..2.5). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Feel", meta = (ClampMin = "0", Units = "cm/s")) float HitReactImpulse = 380.f;
	/** How much of this enemy is machine: sparks between the blood and metal bits in a cut (0 = all flesh). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Gore", meta = (ClampMin = "0", ClampMax = "1")) float MachineShare = 0.3f;
	/** Blood amount scale for this enemy (bigger bodies bleed more). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Gore", meta = (ClampMin = "0")) float BloodScale = 1.f;
	/** The blood layer on the model never covers more than this (a long boss fight would paint light armour black). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Gore", meta = (ClampMin = "0", ClampMax = "1")) float BodyBloodLimit = 1.f;
	/** Size of the wet patch round each wound on the model. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Gore", meta = (ClampMin = "0")) float BodyWoundScale = 1.f;
	/** Limb roots a shot may still take after entering the Body hit volume (it covers the legs; arms stay torso hits). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Gore") TArray<FName> LimbsThroughBodyVolume = { TEXT("thigh_l"), TEXT("thigh_r") };
	/** Glory kill: the executioner's eye stays at least this far (flat) from the body's centre, so the camera never ends
	 *  up inside a crouched / leaning body or its back armour; the move's hands reach further to make up for it. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Glory Kill", meta = (Units = "cm")) float ExecutionEyeClearance = 54.f;
	/** Blood / fluid droplets, splats, stump caps and chunks (DA_Gore). Without it the GibFX burst is used. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Gore") TObjectPtr<class UAegisGoreSettings> Gore;
	/** Push (cm/s) a normal hit gives while alive; 0 = heavy enemy, no flinch. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Feel", meta = (ClampMin = "0", Units = "cm/s")) float HitKnockback = 90.f;

	// ---------- Armor plates and weak points (Not in GDD; Nebil 12.12.2026) ----------

	/** Plates on the body. Shots on a plate hurt the plate (and only PlateDamagePassThrough of it the enemy); a broken plate
	 *  falls off and its spot glows yellow: one hit on it kills. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Armor") TArray<FAegisArmorPlateDef> ArmorPlates;
	/** Share of a plate hit that still reaches the enemy's own health / armor. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Armor", meta = (ClampMin = "0", ClampMax = "1")) float PlateDamagePassThrough = 0.1f;
	/** A weak point hit kills the enemy in one hit. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Armor") bool bWeakPointKills = true;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Armor", meta = (ClampMin = "1", Units = "cm")) float WeakPointRadius = 16.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Armor") FLinearColor WeakPointColor = FLinearColor(1.f, 0.42f, 0.06f);
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Armor", meta = (ClampMin = "0")) float WeakPointGlow = 8.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Armor") FLinearColor PlateColor = FLinearColor(0.35f, 0.38f, 0.42f);
	/** Armored soldiers (Rusher etc.): the plates show the armor bar. They take no hits of their own; when the armor value
	 *  falls they break off one by one (the one nearest the shot first) and leave no weak point. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Armor") bool bPlatesFollowArmor = false;
	/** Small plate chips that fly off at the hit point on every armor hit (feel). 0 = none. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Armor", meta = (ClampMin = "0")) int32 ArmorChipsPerHit = 3;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Armor", meta = (ClampMin = "0.5", Units = "cm")) float ArmorChipSize = 5.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Armor", meta = (ClampMin = "0.1", Units = "s")) float ArmorChipLifeTime = 2.5f;
	/** Not in GDD (Karahan 13.12.2026): Blender chip models (SM_ArmorFrag_Shard_*), longest side scaled to ArmorChipSize; empty = cubes. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Armor") TArray<TObjectPtr<UStaticMesh>> ArmorChipMeshes;
	/** Blender models for a shed plate that has no own Mesh (SM_ArmorFrag_Plate_*), sized to the plate; empty = the plate cube. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Armor") TArray<TObjectPtr<UStaticMesh>> ShedPlateMeshes;
	/** A shed plate stays on the floor this long. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Armor", meta = (ClampMin = "0.1", Units = "s")) float ShedPlateLifeTime = 6.f;
	/** Armor shards (pickups, GDD §4.4) that fall off while the enemy loses plate or armor: one per this much damage. 0 = none. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Armor", meta = (ClampMin = "0")) float DamagePerArmorShard = 45.f;
	/** At most this many shard pickups per enemy (the loot scarcity cap still applies). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Armor", meta = (ClampMin = "0")) int32 MaxArmorShards = 3;
};
