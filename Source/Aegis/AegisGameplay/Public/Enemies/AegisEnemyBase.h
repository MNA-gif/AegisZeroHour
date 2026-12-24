// GDD §14.3 Core classes · AAegisEnemyBase (+ UAegisEnemyData), GDD §5 Enemies, GDD §4.8 Glory Kill stagger, GDD §5.1 Support bond +
// Glass Cannon laser, GDD §5.2 off-screen attack rule, GDD §5.3 Ch1 Elite chain pull, GDD §4.9 detection meter
// Gray box body for M0: cylinder + head sphere (component tag "Head"), colour shows the state.
// Decisions live in the StateTree run by AAegisAIController (AegisAI); this class only does what it is told
// (attack, stagger, die) and reports what happened.

#pragma once

#include "CoreMinimal.h"
#include "AbilitySystemInterface.h"
#include "GameFramework/Character.h"
#include "GAS/AegisCombatant.h"
#include "Enemies/AegisDetectionComponent.h"
#include "Combat/AegisFootsteps.h"
#include "Data/AegisProgress.h"
#include "AegisEnemyBase.generated.h"

class UStaticMeshComponent;
class UMaterialInstanceDynamic;
class UAbilitySystemComponent;
class UAegisAttributeSet_Vitals;
class UAegisEnemyData;
class UAegisCombatTuning;
class UAudioComponent;
class UAegisDetectionComponent;
class UAegisEnemyAbilityComponent;
class UAegisBossComponent;

UENUM(BlueprintType)
enum class EAegisKillType : uint8
{
	Normal,
	GloryKill,
	StealthTakedown
};

UENUM(BlueprintType)
enum class EAegisAttackPhase : uint8
{
	None,
	/** GDD §5.1: 0.5 s scream before a Rusher hit. */
	Telegraph,
	Recovery
};

class AAegisEnemyBase;
DECLARE_DYNAMIC_MULTICAST_DELEGATE_OneParam(FAegisEnemyDamagedSignature, const FAegisDamageResult&, Result);
DECLARE_DYNAMIC_MULTICAST_DELEGATE_TwoParams(FAegisEnemyStaggerSignature, float, Duration, bool, bGloryStagger);
DECLARE_DYNAMIC_MULTICAST_DELEGATE_ThreeParams(FAegisEnemyDiedSignature, AAegisEnemyBase*, Enemy, AActor*, Killer, EAegisKillType, KillType);
DECLARE_DYNAMIC_MULTICAST_DELEGATE_OneParam(FAegisEnemyAttackSignature, bool, bHit);
DECLARE_DYNAMIC_MULTICAST_DELEGATE(FAegisEnemyEventSignature);
DECLARE_DYNAMIC_MULTICAST_DELEGATE_TwoParams(FAegisPlateBrokenSignature, int32, PlateIndex, FVector, Location);
UENUM(BlueprintType)
enum class EAegisChainPhase : uint8
{
	None,
	/** Telegraph: glow + sound, aim follows the target. */
	Windup,
	/** The chain head flies along the locked line. */
	Throw,
	/** Hooked: the target is pulled to the enemy. */
	Pull
};

DECLARE_DYNAMIC_MULTICAST_DELEGATE_OneParam(FAegisEnemyAlertSignature, AActor*, AlertTarget);

UCLASS()
class AEGISGAMEPLAY_API AAegisEnemyBase : public ACharacter, public IAbilitySystemInterface, public IAegisCombatant, public IAegisProgress
{
	GENERATED_BODY()

public:
	virtual int32 GetProgressState() const override { return GetStoryState(); }
	virtual void RestoreProgressState(int32 State) override;

	AAegisEnemyBase();

	virtual void Tick(float DeltaSeconds) override;

	// IAbilitySystemInterface / IAegisCombatant
	virtual UAbilitySystemComponent* GetAbilitySystemComponent() const override { return AbilitySystem; }
	virtual const UAegisVitalsTuning* GetVitalsTuning() const override;
	virtual void HandleDamageResult(const FAegisDamageResult& Result) override;
	virtual bool TryPreventDeath(const FAegisDamageResult& Result) override;

	UFUNCTION(BlueprintPure, Category = "Aegis|Enemy") const UAegisEnemyData* GetEnemyData() const { return EnemyData; }
	UFUNCTION(BlueprintPure, Category = "Aegis|Enemy") const UAegisCombatTuning* GetCombatTuning() const { return CombatTuning; }
	UFUNCTION(BlueprintPure, Category = "Aegis|Enemy") float GetHealth() const;
	UFUNCTION(BlueprintPure, Category = "Aegis|Enemy") float GetMaxHealth() const;
	UFUNCTION(BlueprintPure, Category = "Aegis|Enemy") float GetArmor() const;
	UFUNCTION(BlueprintPure, Category = "Aegis|Enemy") float GetMaxArmor() const;
	UFUNCTION(BlueprintPure, Category = "Aegis|Enemy") bool IsDead() const { return bDead; }
	/** GDD §4.9 detection meter. */
	UFUNCTION(BlueprintPure, Category = "Aegis|Enemy") UAegisDetectionComponent* GetDetection() const { return Detection; }

	/** GDD §4.9 Hidden: the route this guard walks (set on the placed instance). None = stands at its post. */
	UPROPERTY(EditInstanceOnly, BlueprintReadWrite, Category = "Aegis|Enemy")
	TObjectPtr<class AAegisPatrolRoute> PatrolRoute;
	/** The killing hit was a headshot (GDD §4.5 Chrono +15 %). */
	UFUNCTION(BlueprintPure, Category = "Aegis|Enemy") bool WasKilledByHeadshot() const { return bKilledByHeadshot; }
	/** AttackTelegraphTime scaled by the difficulty (GDD §4.15). */
	UFUNCTION(BlueprintPure, Category = "Aegis|Enemy") float GetAttackTelegraphTime() const;
	UFUNCTION(BlueprintPure, Category = "Aegis|Enemy") bool WasKilledByWeakPoint() const { return bKilledByWeakPoint; }

	// ---------- Gore ----------

	/** A bullet / pellet hit this enemy (called by the weapon before the damage of that shot). If the shot kills, the hit limbs come off. */
	void NoteBulletHit(const FHitResult& Hit, const FVector& ShotDirection);
	/** Limb bones that came off (for tests). */
	UFUNCTION(BlueprintPure, Category = "Aegis|Enemy") TArray<FName> GetDetachedLimbs() const { return DetachedLimbs; }
	/** GDD §18.5: a barrel blast. A kill tears limbs off and throws the body away; a survivor is staggered and pushed. True = it died. */
	bool ApplyBlast(AActor* Source, const FVector& Centre, float Damage, const class UAegisExplosiveData* Blast);
	/** Which gib bone a hit belongs to (NAME_None = torso / no piece). */
	UFUNCTION(BlueprintPure, Category = "Aegis|Enemy") FName GetLimbForHit(const FHitResult& Hit) const;
	UFUNCTION(BlueprintCallable, Category = "Aegis|Enemy") bool SeverLimb(FName Bone, FVector Dir, float SpeedScale = 1.f);
	/** Blood + cybernetic fluid + sparks burst at Location, spraying along Dir (gore subsystem; sparks only with the
	 *  violence filter / aegis.Gore 0). */
	void SpawnWoundFX(const FVector& Location, const FVector& Dir, float Strength, float CyberShareOverride = -1.f) const;
	/** Gore is on for this enemy (aegis.Gore > 0, no violence filter, a character model). */
	UFUNCTION(BlueprintPure, Category = "Aegis|Enemy") bool IsGoreAllowed() const;
	/** Stump / neck caps put on the body (tests). */
	UFUNCTION(BlueprintPure, Category = "Aegis|Enemy") int32 GetGoreCapCount() const { return GoreCaps; }

	// ---------- Armor plates + weak points (Not in GDD; Nebil 12.12.2026) ----------

	/** One pellet / bullet reached this enemy: a plate absorbs it, a weak point turns it lethal. Returns the damage that
	 *  goes on to the enemy (the weapon sums this per target). Also remembers the kind of hit for the hit marker. */
	virtual float ProcessPelletHit(const FHitResult& Hit, const FVector& ShotDirection, float Damage);
	UFUNCTION(BlueprintPure, Category = "Aegis|Enemy") int32 GetPlatesLeft() const;
	UFUNCTION(BlueprintPure, Category = "Aegis|Enemy") int32 GetPlateCount() const { return Plates.Num(); }
	UFUNCTION(BlueprintPure, Category = "Aegis|Enemy") int32 GetArmorChipsSpawned() const { return ArmorChipsSpawned; }
	UFUNCTION(BlueprintPure, Category = "Aegis|Enemy") int32 GetWeakPointsOpen() const;
	UFUNCTION(BlueprintPure, Category = "Aegis|Enemy") int32 GetShardsDropped() const { return ShardsDropped; }
	/** World position of the weak point of plate Index (broken plates only), for tests / aiming. */
	UFUNCTION(BlueprintPure, Category = "Aegis|Enemy") FVector GetWeakPointLocation(int32 Index) const;
	UFUNCTION(BlueprintPure, Category = "Aegis|Enemy") FVector GetPlateLocation(int32 Index) const;
	/** Breaks a plate at once (tests, scripted events). */
	UFUNCTION(BlueprintCallable, Category = "Aegis|Enemy") void BreakPlate(int32 Index, FVector ShotDirection);
	UPROPERTY(BlueprintAssignable, Category = "Aegis|Enemy") FAegisPlateBrokenSignature OnPlateBroken;

	// ---------- Effects from weapons (GDD §6.2) ----------

	/** Dragon's Breath: damage per second for Duration (refreshes). */
	UFUNCTION(BlueprintCallable, Category = "Aegis|Enemy") void ApplyBurn(float DPS, float Duration, AActor* InInstigator);
	UFUNCTION(BlueprintPure, Category = "Aegis|Enemy") bool IsBurning() const { return LocalTime < BurnEnd; }
	/** GDD §18.1.3 Emre's EMP: stunned (a stagger even for enemies that never stagger), pushed away, sparking.
	 *  A boss only loses its attack for Duration (PushVelocity is ignored). */
	UFUNCTION(BlueprintCallable, Category = "Aegis|Enemy") void ApplyEmpStun(float Duration, FVector PushVelocity, class UNiagaraSystem* SparkFX);
	UFUNCTION(BlueprintPure, Category = "Aegis|Enemy") bool IsEmpStunned() const { return LocalTime < EmpEnd; }
	/** Vektor gravity wave: armor and plates off at once. */
	UFUNCTION(BlueprintCallable, Category = "Aegis|Enemy") void StripArmor();
	/** Vektor gravity wave: breaks the Support bond (both ways). */
	UFUNCTION(BlueprintCallable, Category = "Aegis|Enemy") void BreakBonds();

	// ---------- Stagger ----------

	/** Short stagger (slide kick, shock wave). Ignored by enemies that cannot stagger and during a glory stagger. */
	UFUNCTION(BlueprintCallable, Category = "Aegis|Enemy") void ApplyStagger(float Duration);
	UFUNCTION(BlueprintPure, Category = "Aegis|Enemy") bool IsStaggered() const;
	/** On his knees until the player executes him (GDD 7.3 Haddad); call it again to keep him there. */
	UFUNCTION(BlueprintCallable, Category = "Aegis|Enemy") void HoldForExecution(float Seconds);
	UFUNCTION(BlueprintPure, Category = "Aegis|Enemy") bool IsGloryStaggered() const { return bGloryStaggered; }
	UFUNCTION(BlueprintPure, Category = "Aegis|Enemy") float GetStaggerTimeLeft() const;

	// ---------- Glory Kill (GDD §4.8) ----------

	UFUNCTION(BlueprintPure, Category = "Aegis|Enemy") bool IsGloryKillable() const;
	/** Locks the enemy for the execution animation (the stagger clock stops). */
	void BeginGloryKill(AActor* Executor);
	void FinishGloryKill(AActor* Executor);
	void AbortGloryKill();
	/** GDD §4.8: the body turns (ExecutionTurnSpeed) to face Dir (world) while it is executed. */
	void SetExecutionFacing(const FVector& Dir);
	/** GDD §4.8: one blow of the execution lands at Bone travelling along Dir: flinch montage (front / back), wound
	 *  burst, hit flash. */
	void ReactToBlow(FName Bone, const FVector& Dir, float Strength);
	UFUNCTION(BlueprintPure, Category = "Aegis|Enemy") int32 GetBlowsTaken() const { return BlowsTaken; }
	/** GDD §4.9: alive, not in Combat, not staggered or already being executed. */
	UFUNCTION(BlueprintPure, Category = "Aegis|Enemy") bool CanBeTakenDown() const;
	UFUNCTION(BlueprintPure, Category = "Aegis|Enemy") bool IsBeingExecuted() const { return bBeingExecuted; }
	void BeginStealthTakedown(AActor* Executor) { BeginGloryKill(Executor); }
	void FinishStealthTakedown(AActor* Executor);
	/** GDD §18.7 / §18.8: moves the model with the executioner's hands (see FAegisFPMove::Body). */
	void SetExecutionBody(const FVector& ExecutorLocation, const FVector& Offset, const FRotator& Turn);
	/** GDD §19.9: thrown to the floor by the executor, lies after TimeToFloor seconds. False without a fall animation. */
	bool FallInExecution(bool bOnFace, float TimeToFloor);
	bool CanFallInExecution(bool bOnFace) const;
	/** Boss death scene (GDD §7.1): falls on the back and stays down, bleeding, until FinishDying. */
	void FallDying(float TimeToFloor, float BodyBloodAmount, float WoundBlood);
	void PlayDyingLoop(class UAnimMontage* Montage);
	/** Dying on the floor: lifts the mesh when hips, back or knees of the clip go below the floor. Call it after the pose of the frame. */
	void RestOnFloor(float DeltaSeconds);
	/** Moves the face of the detailed head (mouth of a voice line). Null = back to the resting face. */
	void PlayFaceAnim(class UAnimSequenceBase* Anim);
	/** The detailed head (EnemyData->HeadActorClass), null for enemies without one. */
	UFUNCTION(BlueprintPure, Category = "Aegis|Enemy") AActor* GetHeadActor() const { return HeadActor; }
	/** The last shot: through the head along Dir (zero = he just dies). */
	void FinishDying(AActor* Killer, const FVector& Dir);
	/** The head bursts into chunks and blood (point-blank Breacher, a stomp); no piece is left. */
	void BurstHead(FVector Dir);
	/** Where that bone is once the body stands upright in the executioner's grip (from the reference pose). */
	FVector GetExecutionBonePoint(FName Bone) const;
	/** The piece the last SeverLimb made (may be gone). */
	class AAegisGib* GetLastGib() const { return LastGib.Get(); }

	// ---------- Attack ----------

	/** Telegraph -> hit (if the target is still in range) -> recovery. False if the enemy cannot attack now. */
	UFUNCTION(BlueprintCallable, Category = "Aegis|Enemy") bool StartAttack(AActor* Target);
	void CancelAttack();
	UFUNCTION(BlueprintPure, Category = "Aegis|Enemy") bool IsAttacking() const { return AttackPhase != EAegisAttackPhase::None; }
	UFUNCTION(BlueprintPure, Category = "Aegis|Enemy") EAegisAttackPhase GetAttackPhase() const { return AttackPhase; }
	/** Ranged shots fired and how many hit the target (tests, aegis debug). */
	UFUNCTION(BlueprintPure, Category = "Aegis|Enemy") int32 GetRangedShots() const { return RangedShots; }
	UFUNCTION(BlueprintPure, Category = "Aegis|Enemy") int32 GetRangedHits() const { return RangedHits; }
	/** Where the ranged attack aims right now (follows the target during the telegraph until AimLockTime before the shot). */
	UFUNCTION(BlueprintPure, Category = "Aegis|Enemy") FVector GetAimPoint() const { return AimPoint; }
	UFUNCTION(BlueprintPure, Category = "Aegis|Enemy") bool IsAimLocked() const { return bAimLocked; }
	/** GDD §5.1 Glass Cannon red laser is showing. */
	UFUNCTION(BlueprintPure, Category = "Aegis|Enemy") bool IsAimLaserOn() const;
	/** The telegraph sound is playing. */
	UFUNCTION(BlueprintPure, Category = "Aegis|Enemy") bool IsTelegraphSoundPlaying() const;

	// ---------- Chain pull (GDD §5.3 Ch1 Elite) ----------

	/** True if the enemy has a chain and it is ready (no cooldown, not attacking, staggered or dead). */
	UFUNCTION(BlueprintPure, Category = "Aegis|Enemy") bool CanStartChain() const;
	/** Starts the wind-up. False if CanStartChain() is false. */
	bool StartChain(AActor* Target);
	/** The next throw may start at once (UAegisBossComponent::ForceAttack). */
	void ClearChainCooldown() { ChainReadyTime = 0.0; }
	void CancelChain();
	UFUNCTION(BlueprintPure, Category = "Aegis|Enemy") bool IsChaining() const { return ChainPhase != EAegisChainPhase::None; }
	UFUNCTION(BlueprintPure, Category = "Aegis|Enemy") EAegisChainPhase GetChainPhase() const { return ChainPhase; }
	/** Where the chain head is (during Throw / Pull). */
	UFUNCTION(BlueprintPure, Category = "Aegis|Enemy") FVector GetChainHead() const { return ChainHead; }
	/** Throws made and how many hooked the target (tests). */
	UFUNCTION(BlueprintPure, Category = "Aegis|Enemy") int32 GetChainThrows() const { return ChainThrows; }
	UFUNCTION(BlueprintPure, Category = "Aegis|Enemy") int32 GetChainHooks() const { return ChainHooks; }
	/** Seconds until the next throw is allowed (0 = ready). */
	UFUNCTION(BlueprintPure, Category = "Aegis|Enemy") float GetChainCooldownLeft() const;
	UFUNCTION(BlueprintPure, Category = "Aegis|Enemy") bool IsChainLineVisible() const;

	// ---------- Off-screen rule (GDD §5.2) ----------

	/** True when this enemy is inside the screen of the viewer's player controller (always true for non-player viewers). */
	UFUNCTION(BlueprintPure, Category = "Aegis|Enemy") bool IsOnScreenFor(const AActor* Viewer) const;
	/** Sound warnings given before an off-screen shot (tests). */
	UFUNCTION(BlueprintPure, Category = "Aegis|Enemy") int32 GetOffScreenWarnings() const { return OffScreenWarnings; }
	/** Shots fired from off screen (x0.5 damage). */
	UFUNCTION(BlueprintPure, Category = "Aegis|Enemy") int32 GetOffScreenShots() const { return OffScreenShots; }

	// ---------- Support bond (GDD §5.1) ----------

	/** The Support this enemy is bonded to (null = not bonded). */
	UFUNCTION(BlueprintPure, Category = "Aegis|Enemy") AAegisEnemyBase* GetBondSource() const { return BondSource.Get(); }
	UFUNCTION(BlueprintPure, Category = "Aegis|Enemy") bool IsBonded() const { return BondSource.IsValid(); }
	/** Allies this Support bonds right now. */
	UFUNCTION(BlueprintPure, Category = "Aegis|Enemy") TArray<AAegisEnemyBase*> GetBondTargets() const;
	/** 1 normally; 1 - BondDamageResistance of the bonding Support while bonded (UAegisDamageLibrary applies it). */
	UFUNCTION(BlueprintPure, Category = "Aegis|Enemy") float GetDamageTakenMultiplier() const;
	/** 1 normally; 1 + BondFireRateBonus while bonded (the pause after an attack is divided by it). */
	UFUNCTION(BlueprintPure, Category = "Aegis|Enemy") float GetAttackRateMultiplier() const;

	// ---------- Chapter variants (GDD §5.3) ----------

	/** Damage multiplier for a hit from Source: bond, dome, front shield, buried / invulnerable. */
	UFUNCTION(BlueprintPure, Category = "Aegis|Enemy") float GetDamageTakenMultiplierFrom(const AActor* Source) const;
	void SetExternalDamageMultiplier(const UObject* Key, float Mult);
	void ClearExternalDamageMultiplier(const UObject* Key);
	void ClearExternalDamageMultipliers();
	UFUNCTION(BlueprintCallable, Category = "Aegis|Enemy") float HealHealth(float Amount);
	/** Buried: hidden, cannot be hit or attack, does not move (Sand Hunter ambush, Sand Claw tunnel). */
	UFUNCTION(BlueprintPure, Category = "Aegis|Enemy") bool IsBuried() const { return bBuried; }
	UFUNCTION(BlueprintCallable, Category = "Aegis|Enemy") void SetBuried(bool bInBuried);
	/** Brings a dead enemy back with a fraction of its health (once). */
	UFUNCTION(BlueprintCallable, Category = "Aegis|Enemy") bool Revive(float HealthFraction);
	UFUNCTION(BlueprintPure, Category = "Aegis|Enemy") bool WasRevived() const { return bRevived; }
	/** A Medic is bringing this corpse back: the corpse stays and the arena still counts it. */
	void SetRevivePending(bool bPending, float KeepSeconds);
	UFUNCTION(BlueprintPure, Category = "Aegis|Enemy") bool IsRevivePending() const { return bRevivePending; }
	UFUNCTION(BlueprintPure, Category = "Aegis|Enemy") FVector GetMuzzleLocationPublic() const { return GetMuzzleLocation(); }
	UFUNCTION(BlueprintPure, Category = "Aegis|Enemy") UAegisEnemyAbilityComponent* GetAbilities() const { return Abilities; }
	UFUNCTION(BlueprintPure, Category = "Aegis|Enemy") UAegisBossComponent* GetBoss() const { return BossComp; }
	/** Boss intro (GDD §18.2): no AI decisions, no walking, no attacks; the animation keeps breathing. */
	void SetCinematicHold(bool bHold);
	/** Not there yet: invisible, no collision, does nothing until it is switched off (ambush, story scene). */
	/** GDD §21.1: 1 = dead, 10 + phase for a boss in a later phase. */
	int32 GetStoryState() const;
	UFUNCTION(BlueprintCallable, Category = "Aegis|Enemy") void SetStandby(bool bStandby);
	UFUNCTION(BlueprintPure, Category = "Aegis|Enemy") bool IsCinematicHold() const { return bCinematicHold; }
	UPROPERTY(BlueprintAssignable, Category = "Aegis|Enemy") FAegisEnemyEventSignature OnRevived;

	// ---------- Alert (arena spawns, GDD §5.2) ----------

	/** Tells the enemy where its target is without perception (the AI controller listens). */
	UFUNCTION(BlueprintCallable, Category = "Aegis|Enemy") void Alert(AActor* InTarget);
	UFUNCTION(BlueprintPure, Category = "Aegis|Enemy") AActor* GetAlertTarget() const { return AlertTarget.Get(); }

	// ---------- Events (AI, HUD, loot, Chrono listen) ----------

	UPROPERTY(BlueprintAssignable, Category = "Aegis|Enemy") FAegisEnemyAlertSignature OnAlerted;

	UPROPERTY(BlueprintAssignable, Category = "Aegis|Enemy") FAegisEnemyDamagedSignature OnDamaged;
	UPROPERTY(BlueprintAssignable, Category = "Aegis|Enemy") FAegisEnemyStaggerSignature OnStaggered;
	UPROPERTY(BlueprintAssignable, Category = "Aegis|Enemy") FAegisEnemyEventSignature OnStaggerEnded;
	UPROPERTY(BlueprintAssignable, Category = "Aegis|Enemy") FAegisEnemyEventSignature OnAttackTelegraph;
	UPROPERTY(BlueprintAssignable, Category = "Aegis|Enemy") FAegisEnemyAttackSignature OnAttackStrike;
	/** GDD §5.2: the sound warning before an off-screen shot was given. */
	UPROPERTY(BlueprintAssignable, Category = "Aegis|Enemy") FAegisEnemyEventSignature OnOffScreenWarning;
	/** Chain: wind-up started / chain thrown / thrown chain ended (bHit = it hooked the target). */
	UPROPERTY(BlueprintAssignable, Category = "Aegis|Enemy") FAegisEnemyEventSignature OnChainWindup;
	UPROPERTY(BlueprintAssignable, Category = "Aegis|Enemy") FAegisEnemyEventSignature OnChainThrown;
	UPROPERTY(BlueprintAssignable, Category = "Aegis|Enemy") FAegisEnemyAttackSignature OnChainResult;
	UPROPERTY(BlueprintAssignable, Category = "Aegis|Enemy") FAegisEnemyDiedSignature OnDied;

protected:
	virtual void BeginPlay() override;
	virtual void EndPlay(const EEndPlayReason::Type EndPlayReason) override;

	void InitVitals();
	void InitCharacterMesh();
	void UpdateActionMontage();
	void FitBodyToMesh();
	void BeginGloryStagger();
	void EndStagger();
	void UpdateAttack();
	void FireRangedShot(AActor* Target, float DamageMultiplier);
	FVector GetMuzzleLocation() const;
	/** Hitscan line from Muzzle along Dir: true if it reaches the target's capsule with no wall in between. OutEnd = where it stops. */
	bool TraceShot(const FVector& Muzzle, const FVector& Dir, AActor* Target, FVector& OutEnd) const;
	void UpdateAim();
	void UpdateAimLaser();
	void WarnOffScreen();
	void UpdateChain(float DeltaSeconds);
	void UpdateChainLine();
	FVector GetChainStart() const;
	/** Ends the chain (hit or miss) and starts the cooldown. */
	void EndChain();
	void UpdateBonds();
	void UpdateBondBeams();
	void ClearBonds();
	void UpdateLook();
	void SetStaggerTag(bool bOn);
	/** Which kind of hit marker the next damage shows. */
	void SetPendingHitKind(EAegisHitKind Kind) { PendingHitKind = Kind; }
	void Die(AActor* Killer, EAegisKillType KillType, bool bHeadshot = false);
	void DetachHitLimbs();
	void ThrowChunks(const FVector& From, const FVector& Dir, int32 Chunks, float Speed, float ConeDegrees);
	void DetachBlastLimbs();
	UPROPERTY(Transient) TObjectPtr<const class UAegisExplosiveData> PendingBlast;
	FVector BlastCentre = FVector::ZeroVector;

	UPROPERTY(VisibleAnywhere, Category = "Aegis|Enemy") TObjectPtr<UStaticMeshComponent> Body;
	UPROPERTY(VisibleAnywhere, Category = "Aegis|Enemy") TObjectPtr<UStaticMeshComponent> Head;
	UPROPERTY(VisibleAnywhere, Category = "Aegis|GAS") TObjectPtr<UAbilitySystemComponent> AbilitySystem;
	UPROPERTY(VisibleAnywhere, Category = "Aegis|Enemy") TObjectPtr<UAegisDetectionComponent> Detection;
	UPROPERTY(VisibleAnywhere, Category = "Aegis|GAS") TObjectPtr<UAegisAttributeSet_Vitals> VitalsSet;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Aegis|Enemy") TObjectPtr<UAegisEnemyData> EnemyData;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Aegis|Enemy") TObjectPtr<UAegisCombatTuning> CombatTuning;

private:
	UPROPERTY(Transient) TObjectPtr<UMaterialInstanceDynamic> BodyMaterial;
	UPROPERTY(Transient) TObjectPtr<UMaterialInstanceDynamic> HeadMaterial;
	UPROPERTY(Transient) TObjectPtr<UMaterialInstanceDynamic> OverlayMaterial;
	bool bUsesCharacterMesh = false;
	/** 0 none, 1 telegraph, 2 strike, 3 stagger, 4 dead: the montage currently shown. */
	uint8 ShownAnimAction = 0;
	TWeakObjectPtr<AActor> AttackTarget;
	TWeakObjectPtr<AActor> AlertTarget;

	/** Own clock: DeltaSeconds carries this actor's time dilation (Chrono Reflex slows enemies). */
	double LocalTime = 0.0;
	double StaggerEndTime = -1.0;
	double AttackPhaseEndTime = 0.0;
	EAegisAttackPhase AttackPhase = EAegisAttackPhase::None;
	bool bGloryStaggered = false;
	bool bBeingExecuted = false;
	/** A takedown victim sinks down instead of being thrown. */
	bool bLimpRagdoll = false;
	bool bDownInExecution = false;
	bool bHeldInExecution = false;
	/** View direction of the executor when it took hold: the body keeps it when the player walks past. */
	float ExecFrameYaw = 0.f;
	TWeakObjectPtr<class AAegisGib> LastGib;
	/** Execution facing (yaw) the body turns to; flinch montage end (the stagger loop waits until then). */
	bool bHasExecFacing = false;
	float ExecFacingYaw = 0.f;
	double ReactEndTime = -1.0;
	int32 BlowsTaken = 0;
	bool bKilledByHeadshot = false;
	bool bKilledByWeakPoint = false;
	bool bRagdolled = false;
	double BurnEnd = -1.0;
	bool bCinematicHold = false;
	double EmpEnd = -1.0;
	double NextEmpSpark = 0.0;
	UPROPERTY(Transient) TObjectPtr<class UNiagaraSystem> EmpSpark;
	void UpdateEmp();
	float BurnDPS = 0.f;
	float BurnAcc = 0.f;
	TWeakObjectPtr<AActor> BurnInstigator;
	FVector RagdollDirOverride = FVector::ZeroVector;
	bool bHasRagdollDir = false;
	float LastHitDamage = 0.f;
	FVector KillBlowDir = FVector::ZeroVector;
	float KillBlowSpeed = 0.f;
	float KillBlowUp = 0.f;
	bool bKillBlowBurst = false;
	bool bPowerBlow = false;
	/** Turns the model into a ragdoll with the impulse of the last shot (GDD §4.8 feel). */
	void StartRagdoll();
public:
	/** The corpse falls this way if the enemy dies this frame (shock wave, blast). */
	/** GDD §19.1: what the blow of this frame does if it kills (throw speed of the body, burst head). */
	void SetKillBlow(const FVector& Dir, float Speed, float Up, bool bInBurstHead) { KillBlowDir = Dir.GetSafeNormal2D(); KillBlowSpeed = Speed; KillBlowUp = Up; bKillBlowBurst = bInBurstHead; }
	void ClearKillBlow() { KillBlowSpeed = 0.f; bKillBlowBurst = false; bPowerBlow = false; }
	/** GDD §19.1: this hit goes through a front shield (Ice Breaker). */
	void SetPowerBlow() { bPowerBlow = true; }
	void SetRagdollDirection(const FVector& Dir) { RagdollDirOverride = Dir.GetSafeNormal(); bHasRagdollDir = !RagdollDirOverride.IsNearlyZero(); }
private:
	void ApplyHitReaction(const FAegisDamageResult& Result);
	bool bDead = false;
	FVector LastShotPoint = FVector::ZeroVector;
	FVector LastShotDir = FVector::ForwardVector;
	double LastShotTime = -100.0;
	int32 ArmorChipsSpawned = 0;
	double NextChipTime = 0.0;
	void SyncPlatesToArmor();
	void SpawnArmorChips(const FVector& Where, const FVector& Dir, int32 Count);
	bool bBuried = false;
	bool bRevived = false;
	bool bRevivePending = false;
	float RevivePendingLife = 0.f;
	UPROPERTY(Transient) TObjectPtr<UAegisEnemyAbilityComponent> Abilities;
	UPROPERTY(Transient) TObjectPtr<UAegisBossComponent> BossComp;
	TMap<TWeakObjectPtr<const UObject>, float> ExternalMultipliers;
	ECollisionEnabled::Type SavedCapsuleColl = ECollisionEnabled::QueryAndPhysics;
	ECollisionEnabled::Type SavedBodyColl = ECollisionEnabled::QueryAndPhysics;
	ECollisionEnabled::Type SavedHeadColl = ECollisionEnabled::QueryAndPhysics;
	ECollisionResponse SavedCapsuleVis = ECR_Block;
	ECollisionResponse SavedCapsulePawn = ECR_Block;

	// Armor plates (GDD armor shedding)
	struct FPlateState
	{
		int32 Def = 0;
		float Health = 0.f;
		bool bBroken = false;
		/** Hit box of the plate (the shot's ray is tested against it). Hidden when Look is set. */
		TObjectPtr<UStaticMeshComponent> Plate;
		/** The armor model the player sees; null = the box itself is shown. */
		TObjectPtr<UStaticMeshComponent> Look;
		TObjectPtr<UStaticMeshComponent> Weak;
	};
	TArray<FPlateState> Plates;
	EAegisHitKind PendingHitKind = EAegisHitKind::Normal;
	int32 ShardsDropped = 0;
	float ShardDamageBank = 0.f;
	void InitArmorPlates();
	void DropArmorShards(float Damage, const FVector& Location);
	void UpdateWeakPoints();

	/** Hits of the shot in progress (only hits from the current frame count). */
	TArray<TPair<FHitResult, FVector>> ShotHits;
	/** The limb each of this frame's shot hits would take, found when the hit lands (Die turns the collision off). */
	TArray<FName> ShotLimbs;
	uint64 ShotHitsFrame = 0;
	TArray<FName> DetachedLimbs;
	int32 GoreCaps = 0;
	FTimerHandle PoolTimer;
	void BleedOut(float Scale, int32 Try);

	// Not in GDD (Karahan 21.12.2026): ragdoll freeze, physical hit jolt, blood on the body.
	UPROPERTY(VisibleAnywhere, Category = "Aegis|Enemy") TObjectPtr<class UAegisActiveRagdollComponent> ActiveRagdoll;
	UPROPERTY(Transient) TObjectPtr<class UAegisAttackGlintComponent> AttackGlint;
	bool bGlintShown = false;
	void UpdateAttackGlint();
	double HitReactStart = -1.0;
	void StartHitReact(const FHitResult& Hit, const FVector& Dir, float Damage);
	void UpdateHitReact();
	void StopHitReact();
	UPROPERTY(Transient) TObjectPtr<UMaterialInstanceDynamic> BloodOverlay;
	/** The blood layer is drawn by a copy of the model that follows its pose (the overlay slot stays free for the state
	 *  glow, so a staggered enemy shows both). */
	UPROPERTY(Transient) TObjectPtr<USkeletalMeshComponent> BloodShell;
	UPROPERTY(Transient) TObjectPtr<AActor> HeadActor;
	void SpawnHeadActor();
	float BodyBlood = 0.f;
	float BodyBloodShown = 0.f;
	void AddBodyBlood(float Amount);
	void AddBodyWound(const FHitResult& Hit, float Scale);
	int32 NextWound = 0;
	void UpdateBodyBlood(float DeltaSeconds);
	void RefreshOverlay();
	bool bStateOverlayWanted = false;
public:
	UFUNCTION(BlueprintPure, Category = "Aegis|Enemy") bool IsRagdollSettled() const;
	UFUNCTION(BlueprintPure, Category = "Aegis|Enemy") UAegisActiveRagdollComponent* GetActiveRagdoll() const { return ActiveRagdoll; }
	UFUNCTION(BlueprintPure, Category = "Aegis|Enemy") UAegisAttackGlintComponent* GetAttackGlint() const { return AttackGlint; }
	/** The state overlay drawn over the whole model right now (glory stagger, burning, EMP, bond). */
	UFUNCTION(BlueprintPure, Category = "Aegis|Enemy") bool IsStateOverlayOn() const { return bStateOverlayWanted; }
	/** A shock wave or blast pushed this corpse: it flies and settles again (GDD §19.3). */
	void OnCorpsePushed();
	UFUNCTION(BlueprintPure, Category = "Aegis|Enemy") float GetBodyBlood() const { return BodyBloodShown; }
	UFUNCTION(BlueprintPure, Category = "Aegis|Enemy") bool IsHitReacting() const { return HitReactStart >= 0.0; }
private:
	/** Wound cap on the body and on the piece, stump stream, chunks, sound (after a limb came off). */
	void DressCut(FName Limb, const FTransform& BoneTransform, const FVector& Dir, class AAegisGib* Gib);
	FLinearColor CurrentColor = FLinearColor::Transparent;
	float CurrentGlow = -1.f;

	/** GDD §5.1 bond: the Support this enemy is bonded to, and (on a Support) the allies it bonds. */
	TWeakObjectPtr<AAegisEnemyBase> BondSource;
	TArray<TWeakObjectPtr<AAegisEnemyBase>> BondTargets;
	UPROPERTY(Transient) TArray<TObjectPtr<UStaticMeshComponent>> BondBeams;
	UPROPERTY(Transient) TArray<TObjectPtr<UMaterialInstanceDynamic>> BondBeamMaterials;
	int32 RangedShots = 0;
	int32 RangedHits = 0;

	/** Ranged aim (GDD §5.1 Glass Cannon: dash out of the locked line to dodge). */
	FVector AimPoint = FVector::ZeroVector;
	bool bAimLocked = false;
	UPROPERTY(Transient) TObjectPtr<UStaticMeshComponent> AimLaser;
	UPROPERTY(Transient) TObjectPtr<UMaterialInstanceDynamic> AimLaserMaterial;
	UPROPERTY(Transient) TObjectPtr<UAudioComponent> TelegraphAudio;
	/** GDD §10: the enemy's voice line now playing (a new line or death replaces it). */
	UPROPERTY(Transient) TObjectPtr<UAudioComponent> VoiceAudio;
	double NextVoiceTime = -100.0;
	void PlayVoice(class USoundBase* Sound, bool bForce = false);
	UFUNCTION() void HandleVoiceAlarm(EAegisAlarmState OldState, EAegisAlarmState NewState);
	/** GDD §10 footsteps: the feet of the animation, distance since the last step (models without feet), time in the air. */
	FAegisFootPlants FootPlants;
	float StepDistance = 0.f;
	float StepAirTime = 0.f;
	double LastStepTime = -100.0;
	void UpdateFootsteps(float DeltaSeconds);
public:
	/** Tests: steps played so far and the surface of the last one (EPhysicalSurface index). */
	UFUNCTION(BlueprintPure, Category = "Aegis|Sound") int32 GetStepCount() const { return StepCount; }
	UFUNCTION(BlueprintPure, Category = "Aegis|Sound") int32 GetLastStepSurface() const { return (int32)LastStepSurface.GetValue(); }
private:
	int32 StepCount = 0;
	TEnumAsByte<EPhysicalSurface> LastStepSurface = SurfaceType_Default;

	/** GDD §5.2: warned since the last time this enemy was on screen. */
	bool bOffScreenWarned = false;
	int32 OffScreenWarnings = 0;
	int32 OffScreenShots = 0;

	/** GDD §5.3 Ch1 Elite chain. */
	EAegisChainPhase ChainPhase = EAegisChainPhase::None;
	double ChainPhaseEndTime = 0.0;
	double ChainReadyTime = 0.0;
	FVector ChainAimPoint = FVector::ZeroVector;
	FVector ChainDir = FVector::ForwardVector;
	FVector ChainHead = FVector::ZeroVector;
	float ChainTravelled = 0.f;
	bool bChainAimLocked = false;
	TWeakObjectPtr<AActor> ChainTarget;
	int32 ChainThrows = 0;
	int32 ChainHooks = 0;
	UPROPERTY(Transient) TObjectPtr<UStaticMeshComponent> ChainLine;
	UPROPERTY(Transient) TObjectPtr<class UAegisChainComponent> ChainLinks;
	UPROPERTY(Transient) TObjectPtr<UMaterialInstanceDynamic> ChainLineMaterial;
	UPROPERTY(Transient) TObjectPtr<UAudioComponent> ChainAudio;
};
