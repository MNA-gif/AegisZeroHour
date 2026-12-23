// GDD §4.13 / §18.1 Emre companion AI 2.0 · AAegisCompanion: an armed partner in the Elizabeth / Ellie mould.
//  - Fights (§18.1.1): a visible gun, scored target choice (who shoots the player, flankers, a lit sniper laser), human
//    bursts and misses, real damage (he can kill), reloads in cover; keeps a covered spot beside the player, never in
//    the player's aim cone or walking line. A glory-staggered enemy is left to the player.
//  - Supplies (§18.1.2): a health pack under 35 % health, an ammo box under 20 % ammo; the player's view locks on him
//    for the throw (no damage while it lasts, UAegisPlayerAssistComponent).
//  - Revives (§18.1.3): runs to a downed player, throws an EMP that stuns and pushes the enemies away, picks him up.
//  - Calls out threats, ducks with the player in stealth, hacks terminals. Enemies never target him.

#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Character.h"
#include "Companion/AegisPlayerAssistComponent.h"
#include "Combat/AegisFootsteps.h"
#include "AegisCompanion.generated.h"

class UAegisCompanionTuning;
class AAegisPlayerCharacter;
class AAegisEnemyBase;
class USkeletalMeshComponent;
class UStaticMeshComponent;
class UAegisLocomotionAnim;
class UPointLightComponent;

UENUM(BlueprintType)
enum class EAegisEmreMode : uint8
{
	Follow,    // out of combat: walks beside / behind the player
	Combat,    // fights from a covered spot near the player
	Supply,    // throwing a pack to the player
	Revive,    // getting a downed player back up
	Task       // scripted (hack terminal, scene): not following
};

UCLASS()
class AEGISGAMEPLAY_API AAegisCompanion : public ACharacter
{
	GENERATED_BODY()

public:
	AAegisCompanion();
	virtual void Tick(float DeltaSeconds) override;
	virtual void BeginPlay() override;
	virtual void OnConstruction(const FTransform& Transform) override;
	/** Below KillZ (he followed the player off an edge): back next to the player instead of being destroyed (no hacker = soft lock). */
	virtual void FellOutOfWorld(const class UDamageType& DmgType) override;
	/** Puts him on the navmesh near the player; false if there is no navmesh there. */
	bool TeleportNearPlayer();

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Aegis|Companion") TObjectPtr<UAegisCompanionTuning> Tuning;
	/** Small talk of this chapter; empty = the lines of the tuning (nobody freezes in the desert). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Aegis|Companion") TArray<FText> OwnChatter;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Aegis|Companion") FName Speaker = TEXT("Emre");
	/** Scripted tasks (hack) switch following off. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Aegis|Companion") bool bFollowing = true;
	/** Combat help off (cutscenes): no shooting, no supplies, no revive. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Aegis|Companion") bool bHelpInCombat = true;

	UFUNCTION(BlueprintPure, Category = "Aegis|Companion") const UAegisCompanionTuning* GetTuning() const;
	UFUNCTION(BlueprintPure, Category = "Aegis|Companion") bool IsCrouching() const { return bIsCrouched; }
	/** The spot he wants right now (tests). */
	UFUNCTION(BlueprintPure, Category = "Aegis|Companion") FVector GetDesiredLocation() const { return DesiredLocation; }
	UFUNCTION(BlueprintCallable, Category = "Aegis|Companion") void MoveToHack(const FVector& Where);
	/** Stops following and walks to the navmesh spot nearest Where (searched within 1.5 m); false if there is none or no path. */
	UFUNCTION(BlueprintCallable, Category = "Aegis|Companion") bool MoveNear(const FVector& Where);
	UFUNCTION(BlueprintCallable, Category = "Aegis|Companion") void Say(const FText& Text);
	UFUNCTION(BlueprintCallable, Category = "Aegis|Companion") void SayRandom(const TArray<FText>& Lines);
	/** True when Where is inside the player's aim cone (the forbidden zone). */
	UFUNCTION(BlueprintPure, Category = "Aegis|Companion") bool IsInAimLine(const FVector& Where) const;
	/** Scripted death (GDD §7.5.4): he is hidden, Overdrive starts. */
	UFUNCTION(BlueprintCallable, Category = "Aegis|Companion") void ScriptedDeath();
	bool IsScriptedDead() const { return bDead; }

	UFUNCTION(BlueprintPure, Category = "Aegis|Companion") EAegisEmreMode GetMode() const { return Mode; }
	UFUNCTION(BlueprintPure, Category = "Aegis|Companion") AAegisEnemyBase* GetCombatTarget() const { return Target.Get(); }
	UFUNCTION(BlueprintPure, Category = "Aegis|Companion") USkeletalMeshComponent* GetWeaponMesh() const { return Weapon; }
	/** GDD §21.7: the weapon model of GunData on his right hand. */
	UFUNCTION(BlueprintPure, Category = "Aegis|Companion") UStaticMeshComponent* GetGun() const { return Gun; }
	/** His animation (steps, weapon hold, body moves); null with another anim class. */
	UFUNCTION(BlueprintPure, Category = "Aegis|Companion") UAegisLocomotionAnim* GetBody() const;
	/** No weapon in his hands (scenes). */
	UFUNCTION(BlueprintCallable, Category = "Aegis|Companion") void SetUnarmed(bool bUnarmed);
	/** Works on something in front of him (terminal): his left hand types at At. */
	UFUNCTION(BlueprintCallable, Category = "Aegis|Companion") void SetWorking(bool bWork, FVector At);
	/** GDD §21.7: the enemy he has just warned about (for the HUD) and how long the mark stays. */
	UFUNCTION(BlueprintPure, Category = "Aegis|Companion") AAegisEnemyBase* GetMarkedEnemy() const;
	UFUNCTION(BlueprintPure, Category = "Aegis|Companion") float GetMarkLeft() const;
	UFUNCTION(BlueprintCallable, Category = "Aegis|Companion") void MarkEnemy(AAegisEnemyBase* Enemy);
	UFUNCTION(BlueprintPure, Category = "Aegis|Companion") FVector GetMuzzleLocation() const;
	UFUNCTION(BlueprintPure, Category = "Aegis|Companion") int32 GetAmmoInMagazine() const { return AmmoInMag; }
	UFUNCTION(BlueprintPure, Category = "Aegis|Companion") bool IsReloading() const;

	/** The player is on the ground (called by UAegisPlayerAssistComponent). */
	void NotifyPlayerDowned();
	/** Starts a throw now if the player can take it (tests skip the thresholds). */
	UFUNCTION(BlueprintCallable, Category = "Aegis|Companion") bool StartSupply(EAegisSupplyKind Kind);
	/** The EMP went off at Where: stun and push every enemy in EmpRadius. */
	void DetonateEmp(const FVector& Where, const FVector& Device);

	// ---- Test hooks ----
	UFUNCTION(BlueprintPure, Category = "Aegis|Companion") int32 GetCalloutCount() const { return Callouts; }
	/** Shots fired. */
	UFUNCTION(BlueprintPure, Category = "Aegis|Companion") int32 GetSupportShots() const { return ShotsFired; }
	UFUNCTION(BlueprintPure, Category = "Aegis|Companion") int32 GetShotsHit() const { return ShotsHit; }
	UFUNCTION(BlueprintPure, Category = "Aegis|Companion") int32 GetKills() const { return Kills; }
	/** Ammo boxes thrown. */
	UFUNCTION(BlueprintPure, Category = "Aegis|Companion") int32 GetAmmoThrows() const { return AmmoThrows; }
	UFUNCTION(BlueprintPure, Category = "Aegis|Companion") int32 GetHealthThrows() const { return HealthThrows; }
	UFUNCTION(BlueprintPure, Category = "Aegis|Companion") int32 GetEmpThrows() const { return EmpThrows; }
	UFUNCTION(BlueprintPure, Category = "Aegis|Companion") int32 GetRevives() const { return Revives; }
	UFUNCTION(BlueprintPure, Category = "Aegis|Companion") int32 GetEmpStunned() const { return EmpStunned; }
	/** Seconds spent inside the player's aim cone while fighting (GDD §18.1: never more than 1 s at a time). */
	UFUNCTION(BlueprintPure, Category = "Aegis|Companion") float GetLongestAimLineTime() const { return LongestAimLine; }
	/** Tests: allow the next supply / chatter at once. */
	UFUNCTION(BlueprintCallable, Category = "Aegis|Companion") void ResetCooldowns();

protected:
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Aegis|Companion") TObjectPtr<USkeletalMeshComponent> Weapon;
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Aegis|Companion") TObjectPtr<UStaticMeshComponent> Gun;
	/** What he holds in the left hand: a pack before the throw, the EMP before the slam. */
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Aegis|Companion") TObjectPtr<UStaticMeshComponent> HandProp;
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Aegis|Companion") TObjectPtr<UPointLightComponent> PropGlow;
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Aegis|Companion") TObjectPtr<UPointLightComponent> MuzzleFlash;

	void AttachWeapon();
	void UpdateFollow(float Dt);
	void UpdateCallouts();
	void UpdateStealth();
	bool IsCombatNear() const;
	bool IsQuietTime() const;
	void UpdateTarget();
	float ScoreTarget(const AAegisEnemyBase* E) const;
	void UpdateShooting();
	void FireShot(AAegisEnemyBase* At);
	void UpdateCombatPosition();
	void UpdatePose();
	void UpdateSupply();
	void UpdateRevive();
	void PlantEmp();
	/** Kneels at the player and holds out a hand. */
	void BeginHelp();
	void ShowProp(class UStaticMesh* Prop, UMaterialInterface* Material, float Scale, const FLinearColor& Glow, bool bShow = true);
	/** Picks a line whose words about the direction are true for the player's view. */
	FText PickTrueLine(const TArray<FText>& Lines, const FVector& Where) const;
	void UpdateBody(float Dt);
	bool IsEmpNeeded() const;
	void SetFacing(AActor* Focus);
	void EndRevive();
	bool CanSee(const AActor* Target) const;
	bool CanSeePoint(const FVector& From, const FVector& To, const AActor* IgnoreA = nullptr) const;
	/** Says one of Lines unless this bark was said within BarkRepeatGap. */
	bool Bark(const TArray<FText>& Lines, FName Key);
	FVector GetHandLocation() const;
	AAegisPlayerCharacter* GetPlayer() const;
	UAegisPlayerAssistComponent* GetAssist() const;

	UPROPERTY() TMap<TWeakObjectPtr<AAegisEnemyBase>, double> LastCallout;
	TMap<FName, double> LastBark;
	EAegisEmreMode Mode = EAegisEmreMode::Follow;
	FVector DesiredLocation = FVector::ZeroVector;
	double NextRepath = 0.0;
	double NextChatter = 0.0;
	double NextLine = 0.0;
	bool bStealthCrouch = false;
	bool bAlarmQuipped = false;
	bool bDead = false;
	bool bCombat = false;

	// combat
	TWeakObjectPtr<AAegisEnemyBase> Target;
	TWeakObjectPtr<AAegisEnemyBase> LeftToPlayer;
	double LeftToPlayerSince = 0.0;
	/** Emre may shoot E now (a glory-staggered enemy only after the player had his chance). */
	bool MayShoot(const AAegisEnemyBase* E) const;
	/** Eye point as if standing, also while he kneels behind cover. */
	FVector GetStandingEye() const;
	double NextTargetScore = 0.0;
	double TargetAcquired = 0.0;
	double NextShot = 0.0;
	double NextBurst = 0.0;
	double ReloadEnd = 0.0;
	double MuzzleFlashEnd = 0.0;
	double NextPosition = 0.0;
	double TargetHiddenSince = -1.0;
	int32 BurstLeft = 0;
	int32 AmmoInMag = 30;
	bool bCoverSpot = false;
	bool bHaveCombatSpot = false;
	FVector CombatSpot = FVector::ZeroVector;
	float AimLineTime = 0.f;
	float LongestAimLine = 0.f;

	// supply
	EAegisSupplyKind SupplyKind = EAegisSupplyKind::Health;
	double SupplyStart = 0.0;
	double NextHealthSupply = 0.0;
	double NextAmmoSupply = 0.0;
	double NextSupplyCheck = 0.0;
	bool bSupplyThrown = false;

	// revive
	enum class EReviveStep : uint8 { Approach, Planting, Reviving };
	EReviveStep ReviveStep = EReviveStep::Approach;
	double ReviveStepStart = 0.0;
	double NextReviveMove = 0.0;
	double ReviveStartTime = 0.0;
	bool bEmpThrown = false;
	bool bEmpBlown = false;
	bool bClasped = false;
	FVector HelpFrom = FVector::ZeroVector;
	double PropHideAt = -1.0;
	bool bUnarmedNow = false;
	float FallTime = 0.f;
	TWeakObjectPtr<AAegisEnemyBase> Marked;
	double MarkedUntil = 0.0;
	bool bResumeTask = false;
	bool bHaveTaskSpot = false;
	float TaskNearest = MAX_flt;
	double TaskNearestAt = 0.0;
	double NextTaskCatchUp = 0.0;
	FVector TaskSpot = FVector::ZeroVector;
	float LastPlayerHealthFrac = 1.f;

	int32 Callouts = 0;
	int32 ShotsFired = 0;
	int32 ShotsHit = 0;
	int32 Kills = 0;
	int32 AmmoThrows = 0;
	int32 HealthThrows = 0;
	int32 EmpThrows = 0;
	int32 Revives = 0;
	int32 EmpStunned = 0;

	/** GDD §10 footsteps, on the feet of the animation. */
	void UpdateFootsteps(float Dt);
	FAegisFootPlants FootPlants;
	double LastStepTime = -100.0;
	int32 StepCount = 0;
public:
	UFUNCTION(BlueprintPure, Category = "Aegis|Sound") int32 GetStepCount() const { return StepCount; }
};
