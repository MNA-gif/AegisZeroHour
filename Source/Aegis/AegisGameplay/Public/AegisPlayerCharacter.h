// GDD §14.3 Core classes · AAegisPlayerCharacter (first-person player)
// GDD §4.1 Controls: Move / Look / Jump / Slide / Dash are bound here; the rest arrive with their systems.
// GDD §4.2 Movement: the movement itself lives in UAegisCharacterMovementComponent.
// GDD §14.1.3 / §14.3: the player owns its Ability System Component (Vitals + Combat attribute sets).
// GDD §4.8: F (IA_Execute) runs UGA_GloryKill, else UGA_StealthTakedown (GDD §4.9); GDD §4.2: slide kick and landing shock wave hit enemies here.
// GDD §4.1: E held (IA_Interact) uses the IAegisInteractable in front of the camera (fuse boxes, GDD §4.9).
// GDD §4.10: weapons live in UAegisWeaponInventoryComponent; Fire / AltFire / Reload / WeaponSlot are bound here.
// GDD §4.5: Q (IA_Chrono) runs UGA_ChronoReflex; the bar and the slow-motion live in UAegisChronoComponent.
// GDD §4.4 / §4.7: Heal, AddArmor and resource fragments are what pickups give.

#pragma once

#include "CoreMinimal.h"
#include "AbilitySystemInterface.h"
#include "GameFramework/Character.h"
#include "GAS/AegisCombatant.h"
#include "Data/AegisLootTuning.h"
#include "Data/AegisFPRigData.h"
#include "InputCoreTypes.h"
#include "AegisPlayerCharacter.generated.h"

class UCameraComponent;
class UInputAction;
class UAbilitySystemComponent;
class UAegisMovementTuning;
class UAegisVitalsTuning;
class UAegisCharacterMovementComponent;
class UAegisAttributeSet_Vitals;
class UAegisAttributeSet_Combat;
class UAegisWeaponInventoryComponent;
class UAegisCombatTuning;
class UAegisChronoComponent;
class UGameplayAbility;
class AAegisEnemyBase;
class UAegisFeelTuning;
class UAegisFPRigComponent;
class UAegisFPRigData;
class UAegisPlayerAssistComponent;
struct FInputActionValue;

DECLARE_DYNAMIC_MULTICAST_DELEGATE_OneParam(FAegisDamagedSignature, const FAegisDamageResult&, Result);
DECLARE_DYNAMIC_MULTICAST_DELEGATE_OneParam(FAegisPlateLostSignature, int32, PlatesLeft);
DECLARE_DYNAMIC_MULTICAST_DELEGATE(FAegisDiedSignature);
DECLARE_DYNAMIC_MULTICAST_DELEGATE_OneParam(FAegisGloryKillSignature, AAegisEnemyBase*, Enemy);
/** GDD §4.3 feel: a hit of the player landed on an enemy (damage result, enemy, hit a weak point / armor plate). */
DECLARE_DYNAMIC_MULTICAST_DELEGATE_ThreeParams(FAegisHitConfirmSignature, const FAegisDamageResult&, Result, AAegisEnemyBase*, Enemy, EAegisHitKind, Kind);

/** GDD §19.6: what the controls card lists. */
UENUM(BlueprintType)
enum class EAegisControl : uint8 { Move, Jump, Slide, Dash, Fire, AltFire, Reload, Weapons, Interact, Execute, Chrono, Suppressor, Special, Inspect };

UCLASS()
class AEGISGAMEPLAY_API AAegisPlayerCharacter : public ACharacter, public IAbilitySystemInterface, public IAegisCombatant
{
	GENERATED_BODY()

public:
	AAegisPlayerCharacter(const FObjectInitializer& ObjectInitializer);

	virtual void OnStartCrouch(float HalfHeightAdjust, float ScaledHalfHeightAdjust) override;
	virtual void OnEndCrouch(float HalfHeightAdjust, float ScaledHalfHeightAdjust) override;
	virtual void Tick(float DeltaSeconds) override;

	UFUNCTION(BlueprintPure, Category = "Aegis|Movement")
	UAegisCharacterMovementComponent* GetAegisMovement() const;

	UFUNCTION(BlueprintPure, Category = "Aegis|Chrono")
	UAegisChronoComponent* GetChrono() const { return Chrono; }
	UFUNCTION(BlueprintPure, Category = "Aegis|FP") UAegisFPRigComponent* GetFPRig() const { return FPRig; }
	/** A scene films the place where the player stands: no floating arms in the shot. */
	void SetSceneHidesRig(bool bHide) { bSceneHidesRig = bHide; }
	/** Look input multiplier from the aim zoom (1 at the hip; below 1 while zoomed, see UAegisWeaponRules::AimLookScaleStrength). */
	UFUNCTION(BlueprintPure, Category = "Aegis|FP") float GetAimLookScale() const;

	/** Q pressed: starts Chrono-Reflex (UGA_ChronoReflex) or, if it runs, stops it and keeps the rest of the bar. */
	UFUNCTION(BlueprintCallable, Category = "Aegis|Chrono")
	bool ToggleChrono();

	UCameraComponent* GetFirstPersonCamera() const { return FirstPersonCamera; }
	void SetHeldInteractable(AActor* Thing) { HeldInteractable = Thing; }

	UFUNCTION(BlueprintPure, Category = "Aegis|Weapons")
	UAegisWeaponInventoryComponent* GetWeaponInventory() const { return WeaponInventory; }

	UFUNCTION(BlueprintPure, Category = "Aegis|Combat")
	const UAegisCombatTuning* GetCombatTuning() const { return CombatTuning; }

	/** GDD §18.1: Emre's help on the player's side (supply lock, downed state, revive). */
	UFUNCTION(BlueprintPure, Category = "Aegis|Assist") UAegisPlayerAssistComponent* GetAssist() const { return Assist; }
	/** No shooting / abilities now: glory kill, takedown, downed, Emre's supply lock. */
	UFUNCTION(BlueprintPure, Category = "Aegis|Combat") bool IsActionLocked() const;
	/** True while UGA_GloryKill runs (State.Invulnerable.Execution). */
	UFUNCTION(BlueprintPure, Category = "Aegis|Combat")
	bool IsInGloryKill() const;

	/** F pressed: runs UGA_GloryKill if a staggered enemy is within range. */
	UFUNCTION(BlueprintCallable, Category = "Aegis|Combat")
	bool TryGloryKill();
	/** Stock bash (F with nothing to execute). */
	UFUNCTION(BlueprintCallable, Category = "Aegis|Combat") bool TryMelee();
	UFUNCTION(BlueprintPure, Category = "Aegis|Combat") int32 GetMeleeHits() const { return MeleeHits; }

	/** GDD §4.9: F behind an unalerted enemy runs UGA_StealthTakedown. */
	UFUNCTION(BlueprintCallable, Category = "Aegis|Combat") bool TryStealthTakedown();
	/** The enemy F would take down now (HUD prompt), or null. */
	UFUNCTION(BlueprintPure, Category = "Aegis|Combat") AAegisEnemyBase* GetStealthTakedownTarget() const;

	/** The interactable under the crosshair within InteractRange, or null. */
	UFUNCTION(BlueprintPure, Category = "Aegis|Interact") AActor* GetFocusedInteractable() const { return FocusedInteractable.Get(); }
	/** 0..1 while E is held on it. */
	UFUNCTION(BlueprintPure, Category = "Aegis|Interact") float GetInteractProgress() const;
	UFUNCTION(BlueprintPure, Category = "Aegis|Interact") FText GetInteractPrompt() const;
	/** E pressed / released (input, tests). */
	UFUNCTION(BlueprintCallable, Category = "Aegis|Interact") void StartInteract();
	UFUNCTION(BlueprintCallable, Category = "Aegis|Interact") void StopInteract();

	// ---------- Game feel (DA_FeelTuning) ----------
	/** Called by enemies when this player damaged them: marker, FOV punch, hit-stop, shake. */
	void NotifyHitConfirmed(const FAegisDamageResult& Result, AAegisEnemyBase* Enemy, EAegisHitKind Kind = EAegisHitKind::Normal);
	/** Camera shake in degrees (decays). */
	UFUNCTION(BlueprintCallable, Category = "Aegis|Feel") void AddCameraShake(float Degrees);
	/** FOV kick in degrees (added on top, decays). */
	UFUNCTION(BlueprintCallable, Category = "Aegis|Feel") void AddFovPunch(float Degrees);
	/** Workbench: "WRAITH - POWER II" for a few seconds after an upgrade. */
	UFUNCTION(BlueprintCallable, Category = "Aegis|Feel") void ShowUpgradeBanner(const FText& Text);
	UFUNCTION(BlueprintPure, Category = "Aegis|Feel") FText GetUpgradeBanner() const;
	UFUNCTION(BlueprintPure, Category = "Aegis|Feel") float GetUpgradeBannerAlpha() const;
	UFUNCTION(BlueprintPure, Category = "Aegis|Feel") int32 GetSlideSparksSpawned() const { return SlideSparksSpawned; }
	/** Real-time freeze (skipped during Chrono-Reflex). */
	/** GDD §4.12 armor mods: raises max armor (Extra Plate I / II). Called at start and when a mod is bought. */
	UFUNCTION(BlueprintCallable, Category = "Aegis|Mods") void ApplyArmorMods();
	UFUNCTION() void HandleModBought(const class UAegisModData* Mod);
	/** Player and weapons run at Scale x the world's speed, from the NEXT frame on: the world's own dilation also changes then. Set at once, the
	 *  movement of the running frame ran 20 frames long and threw the player metres in his walking direction (Karahan 23.12.2026, shotgun). */
	void SetOwnTimeScale(float Scale);
	UFUNCTION(BlueprintCallable, Category = "Aegis|Feel") void StartHitStop(float Seconds);
	/** Not in GDD (Karahan 22.12.2026): a hit-stop at least this long (heavy weapons on top of the normal one). */
	void ExtendHitStop(float Seconds);
	UFUNCTION(BlueprintPure, Category = "Aegis|Feel") const UAegisFeelTuning* GetFeelTuning() const;
	UFUNCTION(BlueprintPure, Category = "Aegis|Feel") bool IsInHitStop() const { return HitStopRemaining > 0.f; }
	/** How many hit-stops have started (tests and HUD read this; a stop can be shorter than a frame). */
	UFUNCTION(BlueprintPure, Category = "Aegis|Feel") int32 GetHitStopCount() const { return HitStopCount; }
	UFUNCTION(BlueprintPure, Category = "Aegis|Feel") float GetFovPunch() const { return FovPunch; }
	UFUNCTION(BlueprintPure, Category = "Aegis|Feel") float GetCameraShake() const { return CameraShake; }
	/** 0..1: how strong the low health look is (fades in below FeelTuning LowHealthFraction). */
	UFUNCTION(BlueprintPure, Category = "Aegis|Feel") float GetLowHealthAlpha() const { return LowHealthAlpha; }
	/** 1 right on a heartbeat, falls to 0 before the next one (HUD pulse). */
	UFUNCTION(BlueprintPure, Category = "Aegis|Feel") float GetHeartbeatPulse() const { return FMath::Exp(-5.f * HeartbeatPhase); }
	/** Size of the current hurt view punch in degrees. */
	UFUNCTION(BlueprintPure, Category = "Aegis|Feel") float GetHurtPunch() const { return FMath::Sqrt(HurtPunchPitch * HurtPunchPitch + HurtPunchYaw * HurtPunchYaw); }
	/** Test hooks: grunts / armor ticks / plate cracks played, heartbeats played. */
	UFUNCTION(BlueprintPure, Category = "Aegis|Feel") int32 GetHurtGruntCount() const { return HurtGruntCount; }
	UFUNCTION(BlueprintPure, Category = "Aegis|Feel") int32 GetArmorHitSoundCount() const { return ArmorHitSoundCount; }
	UFUNCTION(BlueprintPure, Category = "Aegis|Feel") int32 GetHeartbeatCount() const { return HeartbeatCount; }
	/** 0..1 how strong the speed lines are now (HUD). */
	UFUNCTION(BlueprintPure, Category = "Aegis|Feel") float GetSpeedLines() const { return SpeedLines; }
	/** 0..1 dash streak (HUD): jumps to 1 when a dash starts and fades. */
	UFUNCTION(BlueprintPure, Category = "Aegis|Feel") float GetDashStreak() const { return DashStreak; }
	UFUNCTION(BlueprintPure, Category = "Aegis|Feel") FVector GetDashStreakDirection() const { return DashStreakDir; }
	UPROPERTY(BlueprintAssignable, Category = "Aegis|Feel") FAegisHitConfirmSignature OnHitConfirmed;

	// ---------- Glory kill motion (GDD §4.8) ----------
	/** Slides the player to To and turns the view to Look in LungeTime; Variant 0..5 picks the camera style. */
	void StartExecutionMotion(const FVector& To, const FRotator& Look, float LungeTime, int32 Variant, bool bCameraFromMove = false);
	/** The killing blow of an execution: FOV punch, shake, hit-stop. */
	void ExecutionStrike();
	/** One blow of an animated execution (Strength 1 = a full ExecutionStrike's punch). */
	void ExecutionBlow(float Strength);
	/** Turns the control rotation to To in Time seconds (back from the execution). */
	/** GDD §18.8: the execution camera follows the target bone up and down (bodies crouch and are pulled around). */
	void SetExecutionLookPitch(float Pitch, float DeltaSeconds);
	/** GDD §19.9: turn to a point and walk to it during an execution (the lunge is over by then). */
	void SetExecutionLookYaw(float Yaw, float DeltaSeconds);
	bool IsExecutionLungeOver() const { return ExecMoveTime >= ExecMoveDuration; }
	/** GDD §19.6: keys bound to an action now (keyboard and mouse, or the gamepad ones), in the order of the mapping context. */
	UFUNCTION(BlueprintPure, Category = "Aegis|Input") TArray<FKey> GetControlKeys(EAegisControl Control, bool bGamepad = false) const;
	/** Short upper-case name for a key cap: "SHIFT", "LMB", "Q" (the engine's names are long and follow the editor language). */
	UFUNCTION(BlueprintPure, Category = "Aegis|Input") static FString GetKeyLabel(const FKey& Key);
	/** Name of the key bound to the execution action ("F"). */
	UFUNCTION(BlueprintPure, Category = "Aegis|Combat") FString GetExecuteKeyName() const;
	void StartControlBlend(const FRotator& To, float Time);
	UFUNCTION(BlueprintPure, Category = "Aegis|Combat") int32 GetLastExecutionVariant() const { return LastExecutionVariant; }
	UFUNCTION(BlueprintPure, Category = "Aegis|Combat") bool IsExecutionMoving() const { return ExecMoveTime < ExecMoveDuration; }

	// IAbilitySystemInterface
	virtual UAbilitySystemComponent* GetAbilitySystemComponent() const override { return AbilitySystem; }

	// IAegisCombatant
	virtual const UAegisVitalsTuning* GetVitalsTuning() const override { return VitalsTuning; }
	virtual void HandleDamageResult(const FAegisDamageResult& Result) override;
	virtual bool TryPreventDeath(const FAegisDamageResult& Result) override;

	UFUNCTION(BlueprintPure, Category = "Aegis|Vitals") float GetHealth() const;
	UFUNCTION(BlueprintPure, Category = "Aegis|Vitals") float GetArmor() const;
	UFUNCTION(BlueprintPure, Category = "Aegis|Vitals") bool IsDead() const;
	UFUNCTION(BlueprintPure, Category = "Aegis|Vitals") float GetMaxHealth() const;
	UFUNCTION(BlueprintPure, Category = "Aegis|Vitals") float GetMaxArmor() const;
	/** GDD §4.3 / §12: armor is shown in plates (ArmorPlateCount of DA_Vitals). A started plate counts as a plate. */
	UFUNCTION(BlueprintPure, Category = "Aegis|Vitals") int32 GetArmorPlateCount() const;
	UFUNCTION(BlueprintPure, Category = "Aegis|Vitals") int32 GetArmorPlatesLeft() const;
	/** GDD §4.6: State.Overdrive.Active is on. */
	UFUNCTION(BlueprintPure, Category = "Aegis|Combat") bool IsInOverdrive() const;
	/** GDD §4.6: starts Overdrive (end of Emre's death scene) with the visor warning. */
	UFUNCTION(BlueprintCallable, Category = "Aegis|Combat") void BeginOverdrive();
	/** GDD §4.6: Vural is dead - visor turns blue, VALKYRIE speaks. */
	UFUNCTION(BlueprintCallable, Category = "Aegis|Combat") void EndOverdrive();
	/** GDD §4.3: a VALKYRIE line by key (DA_CombatTuning ValkyrieLines), never the same within 30 s. */
	UFUNCTION(BlueprintCallable, Category = "Aegis|Combat") bool SayValkyrie(FName Key);
	/** GDD §6 Ch1 end: the temporary suppressor shorts out and falls off ("Suppressor module failure"). */
	UFUNCTION(BlueprintCallable, Category = "Aegis|Combat") void BreakTemporarySuppressor();
	/** True for a moment after Overdrive ended (the HUD tints blue). */
	UFUNCTION(BlueprintPure, Category = "Aegis|Combat") float GetOverdriveEndAlpha() const;

	/** GDD §4.4 Bio-Gel: adds health up to MaxHealth, returns what was added. */
	UFUNCTION(BlueprintCallable, Category = "Aegis|Vitals") float Heal(float Amount);
	/** After death (checkpoint respawn): full vitals, alive again, standing at Where. */
	UFUNCTION(BlueprintCallable, Category = "Aegis|Vitals") void ReviveAt(const FTransform& Where);
	/** GDD §4.4 armor shard: adds armor up to MaxArmor, returns what was added. */
	UFUNCTION(BlueprintCallable, Category = "Aegis|Vitals") float AddArmor(float Amount);
	/** Chapter carry-over: health and armor as they were at the previous chapter's exit (clamped to the max values). */
	UFUNCTION(BlueprintCallable, Category = "Aegis|Vitals") void SetVitals(float InHealth, float InArmor);
	/** Below the world's KillZ: counts as a death (respawn) instead of the engine destroying the pawn (review 14.12 #2). */
	virtual void FellOutOfWorld(const class UDamageType& DmgType) override;


	/** Every resolved hit (also blocked ones). The HUD listens to these (GDD §4.3 feedback). */
	UPROPERTY(BlueprintAssignable, Category = "Aegis|Vitals") FAegisDamagedSignature OnDamaged;
	/** GDD §4.3: "PLATE LOST" icon. */
	UPROPERTY(BlueprintAssignable, Category = "Aegis|Vitals") FAegisPlateLostSignature OnArmorPlateLost;
	/** GDD §4.4: death restarts from the last checkpoint (checkpoint system: M1). */
	UPROPERTY(BlueprintAssignable, Category = "Aegis|Vitals") FAegisDiedSignature OnDied;

	/** GDD §4.8 execution start / enemy killed (Chrono +25 %, loot x1.5 + 3 armor shards listen to OnGloryKill). */
	UPROPERTY(BlueprintAssignable, Category = "Aegis|Combat") FAegisGloryKillSignature OnGloryKillStarted;
	UPROPERTY(BlueprintAssignable, Category = "Aegis|Combat") FAegisGloryKillSignature OnGloryKill;
	/** GDD §4.2 slide kick landed on an enemy (Chrono +3 % listens, M0 step 7). */
	UPROPERTY(BlueprintAssignable, Category = "Aegis|Combat") FAegisGloryKillSignature OnSlideKick;
	/** GDD §7.2: every enemy a landing shock wave / ground slam hits (frozen enemies shatter). */
	UPROPERTY(BlueprintAssignable, Category = "Aegis|Combat") FAegisGloryKillSignature OnShockwaveHit;
	/** GDD §4.9 takedown start / enemy killed. */
	UPROPERTY(BlueprintAssignable, Category = "Aegis|Combat") FAegisGloryKillSignature OnStealthTakedownStarted;
	UPROPERTY(BlueprintAssignable, Category = "Aegis|Combat") FAegisGloryKillSignature OnStealthTakedown;

protected:
	virtual void BeginPlay() override;
	virtual void SetupPlayerInputComponent(UInputComponent* PlayerInputComponent) override;

	void Input_Move(const FInputActionValue& Value);
	void Input_Look(const FInputActionValue& Value);
	void Input_JumpPressed();
	void Input_JumpReleased();
	void Input_SlidePressed();
	void Input_SlideReleased();
	void Input_DashPressed();
	void Input_FirePressed();
	/** Fire still held after a glory kill / execution that swallowed the press: start shooting again. */
	void Input_FireHeld();
	void Input_FireReleased();
	void Input_AltFirePressed();
	void Input_AltFireReleased();
	void Input_SpecialPressed();
	void Input_SpecialReleased();
	void Input_Inspect();
	void Input_Reload();
	void Input_WeaponSlot(const FInputActionValue& Value);
	void Input_ToggleSuppressor();
	void Input_Execute();
	void Input_InteractStarted() { StartInteract(); }
	void Input_InteractCompleted() { StopInteract(); }
	void UpdateInteract(float DeltaSeconds);
	void Input_Chrono();
	void Input_ChronoReleased();
	UFUNCTION() void HandleChronoGain(float Gained, float NewEnergy);
	FText UpgradeBanner;
	double UpgradeBannerStart = -100.0;
	double NextSlideSpark = 0.0;
	int32 SlideSparksSpawned = 0;
	void UpdateSlideSparks();
	bool bValkyrieLowHealth = false;

	/** GDD §4.2: sliding into an enemy -> damage + stagger, once per enemy per slide. */
	void UpdateSlideKick();

	/** GDD §4.2: landing shock wave damage (centre -> edge) and stagger. */
	UFUNCTION() void HandleLandingShockwave(FVector Location, float Radius, bool bFromSlam);

	/** Aim zoom: FOV = base FOV / weapon AimZoom while aiming. */
	void UpdateAimZoom(float DeltaSeconds);

	/** GDD §4.2: the camera tilts sideways while sliding. */
	void UpdateCameraTilt(float DeltaSeconds);

	/** Sets Health/Armor/Max values from DA_VitalsTuning and the Combat set start values. */
	void InitAttributes();

	/** Keeps State.Invulnerable.Dash and the DashCharges attribute in step with the movement component. */
	void SyncMovementToAbilitySystem();

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Aegis|Camera")
	TObjectPtr<UCameraComponent> FirstPersonCamera;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Aegis|Chrono")
	TObjectPtr<UAegisChronoComponent> Chrono;

	/** Low health look (pale colours, vignette); its own post process so it does not fight Chrono's camera settings. */
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Aegis|Feel")
	TObjectPtr<class UPostProcessComponent> HurtPostProcess;

	/** First-person arms + weapon motion + melee / reload / glory kill moves. */
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Aegis|FP")
	TObjectPtr<UAegisFPRigComponent> FPRig;
	/** GDD §10: the player's own steps. */
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Aegis|Sound")
	TObjectPtr<class UAegisPlayerFootstepComponent> Footsteps;
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Aegis|Assist")
	TObjectPtr<UAegisPlayerAssistComponent> Assist;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Aegis|GAS")
	TObjectPtr<UAbilitySystemComponent> AbilitySystem;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Aegis|Weapons")
	TObjectPtr<UAegisWeaponInventoryComponent> WeaponInventory;

	UPROPERTY(VisibleAnywhere, Category = "Aegis|GAS")
	TObjectPtr<UAegisAttributeSet_Vitals> VitalsSet;

	UPROPERTY(VisibleAnywhere, Category = "Aegis|GAS")
	TObjectPtr<UAegisAttributeSet_Combat> CombatSet;

	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Aegis|Tuning")
	TObjectPtr<UAegisMovementTuning> MovementTuning;

	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Aegis|Tuning")
	TObjectPtr<UAegisVitalsTuning> VitalsTuning;

	UPROPERTY(EditDefaultsOnly, Category = "Aegis|Input")
	TObjectPtr<UInputAction> MoveAction;

	UPROPERTY(EditDefaultsOnly, Category = "Aegis|Input")
	TObjectPtr<UInputAction> LookAction;

	UPROPERTY(EditDefaultsOnly, Category = "Aegis|Input")
	TObjectPtr<UInputAction> JumpAction;

	UPROPERTY(EditDefaultsOnly, Category = "Aegis|Input")
	TObjectPtr<UInputAction> SlideAction;

	UPROPERTY(EditDefaultsOnly, Category = "Aegis|Input")
	TObjectPtr<UInputAction> DashAction;

	UPROPERTY(EditDefaultsOnly, Category = "Aegis|Input")
	TObjectPtr<UInputAction> FireAction;

	UPROPERTY(EditDefaultsOnly, Category = "Aegis|Input")
	TObjectPtr<UInputAction> AltFireAction;

	/** GDD §21.4: the second function of the weapon (C / middle mouse), and looking the weapon over (T). */
	UPROPERTY(EditDefaultsOnly, Category = "Aegis|Input")
	TObjectPtr<UInputAction> SpecialAction;

	UPROPERTY(EditDefaultsOnly, Category = "Aegis|Input")
	TObjectPtr<UInputAction> InspectAction;

	UPROPERTY(EditDefaultsOnly, Category = "Aegis|Input")
	TObjectPtr<UInputAction> ReloadAction;

	/** F: glory kill / takedown / interact (GDD §4.1). */
	UPROPERTY(EditDefaultsOnly, Category = "Aegis|Input")
	TObjectPtr<UInputAction> ExecuteAction;

	/** E held: interact (GDD §4.1). */
	UPROPERTY(EditDefaultsOnly, Category = "Aegis|Input")
	TObjectPtr<UInputAction> InteractAction;

	/** Q: Chrono-Reflex (GDD §4.1). */
	UPROPERTY(EditDefaultsOnly, Category = "Aegis|Input")
	TObjectPtr<UInputAction> ChronoAction;

	/** V: attach / remove the suppressor of the held weapon (GDD §4.1, IA_ToggleSuppressor). */
	UPROPERTY(EditDefaultsOnly, Category = "Aegis|Input")
	TObjectPtr<UInputAction> ToggleSuppressorAction;

	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Aegis|Tuning")
	TObjectPtr<UAegisCombatTuning> CombatTuning;

	/** DA_FeelTuning; the class defaults are used when empty. */
	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Aegis|Tuning")
	TObjectPtr<UAegisFeelTuning> FeelTuning;

	/** DA_FPRig: arms, weapon motion and the move library (melee, reloads, glory kills). */
	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Aegis|Tuning")
	TObjectPtr<UAegisFPRigData> FPRigData;

	UFUNCTION() void HandleDashStarted();
	UFUNCTION() void HandleRigEvent(EAegisFPEvent Event, FName Bone, float Strength, AActor* Target);
	void DoMeleeHit(const struct FAegisMeleeStrike& Strike);
	double MeleeReadyTime = 0.0;
	int32 MeleeHits = 0;
	UFUNCTION() void HandleSlideStarted();
	UFUNCTION() void HandleJumped(int32 JumpIndex);
	UFUNCTION() void HandleGroundSlam();
	/** Jet glide look and sound (Not in GDD, Emrecan 22.12.2026). */
	UFUNCTION() void HandleGlideChanged(bool bGliding);
	void UpdateGlideFeel(float DeltaSeconds);
	UPROPERTY(Transient) TObjectPtr<class UAudioComponent> GlideAudio;
	UPROPERTY(Transient) TObjectPtr<class UPointLightComponent> GlideLight;
	float GlideAlpha = 0.f;
	float NextGlidePuff = 0.f;
	UFUNCTION() void HandleShockwaveFeel(FVector Location, float Radius, bool bFromSlam);
	UFUNCTION() void HandleLandedFrom(float FallHeight, bool bShockwave);
	TWeakObjectPtr<class AAegisShockwaveFX> LastShockwaveFX;
	int32 LastShockwaveBreaks = 0;
	int32 LastShockwaveEnemies = 0;
public:
	/** Test hooks: the look of the last shock wave, and how many props / enemies it hit. */
	UFUNCTION(BlueprintPure, Category = "Aegis|Movement") class AAegisShockwaveFX* GetLastShockwaveFX() const { return LastShockwaveFX.Get(); }
	UFUNCTION(BlueprintPure, Category = "Aegis|Movement") int32 GetLastShockwaveBreaks() const { return LastShockwaveBreaks; }
	UFUNCTION(BlueprintPure, Category = "Aegis|Movement") int32 GetLastShockwaveEnemies() const { return LastShockwaveEnemies; }
private:
	void UpdateFeel(float DeltaSeconds);
	/** Grunts, armor tick, plate crack and the view punch for one hit. */
	void PlayHurtFeedback(const FAegisDamageResult& Result);
	/** Low health state: heartbeat, breathing, sound mix, post process. */
	void UpdateLowHealth(float DeltaSeconds);
	float HurtPunchPitch = 0.f;
	/** 0 = alive .. 1 = lying on the ground. */
	float DeathFall = 0.f;
	/** A key held at the moment of death never sends its release: let go of everything the player was doing. */
	void ReleaseEverything();
	float HurtPunchYaw = 0.f;
	double LastGruntTime = -100.0;
	double LastArmorHitTime = -100.0;
	int32 LastGruntIndex = -1;
	int32 HurtGruntCount = 0;
	int32 ArmorHitSoundCount = 0;
	float LowHealthAlpha = 0.f;
	float HeartbeatPhase = 1.f;
	float BreathTimer = 0.f;
	int32 HeartbeatCount = 0;
	bool bLowHealthMixOn = false;
	void EndHitStop();

	UPROPERTY(EditDefaultsOnly, Category = "Aegis|GAS")
	TSubclassOf<UGameplayAbility> GloryKillAbilityClass;

	UPROPERTY(EditDefaultsOnly, Category = "Aegis|GAS")
	TSubclassOf<UGameplayAbility> ChronoAbilityClass;

	UPROPERTY(EditDefaultsOnly, Category = "Aegis|GAS")
	TSubclassOf<UGameplayAbility> StealthTakedownAbilityClass;

	/** Value 1..5 = slot key (IMC scalar modifiers). */
	UPROPERTY(EditDefaultsOnly, Category = "Aegis|Input")
	TObjectPtr<UInputAction> WeaponSlotAction;

private:
	float CameraRoll = 0.f;
	float FovPunch = 0.f;
	// Execution motion / control blend
	FVector ExecFrom = FVector::ZeroVector, ExecTo = FVector::ZeroVector;
	FRotator ExecLookFrom = FRotator::ZeroRotator, ExecLookTo = FRotator::ZeroRotator;
	float ExecMoveTime = 1.f, ExecMoveDuration = 1.f;
	float ExecDip = 0.f, ExecRoll = 0.f, ExecCamRoll = 0.f;
	int32 LastExecutionVariant = -1;
	FRotator BlendFrom = FRotator::ZeroRotator, BlendTo = FRotator::ZeroRotator;
	float BlendTime = 1.f, BlendDuration = 1.f;
	void UpdateExecutionMotion(float DeltaSeconds);
	float AimFov = 0.f;
	float DashFovKick = 0.f;
	float CameraShake = 0.f;
	bool bSceneHidesRig = false;
	float DashRollKick = 0.f;
	float SpeedLines = 0.f;
	float DashStreak = 0.f;
	FVector DashStreakDir = FVector::ForwardVector;
	int32 HitStopCount = 0;
	float AppliedExtraArmor = 0.f;
	double OverdriveEndedTime = -100.0;
	float HitStopRemaining = 0.f;
	float OwnTimeScale = 1.f;
	bool bOwnTimePending = false;
	TSet<TWeakObjectPtr<AActor>> SlideKickedThisSlide;
	float BaseFieldOfView = 90.f;
	FVector CameraRest = FVector::ZeroVector;
	/** The capsule jumps to its new height when a crouch or slide starts and ends; the eyes follow within a tenth of a second. */
	float CrouchEase = 0.f;
	/** Steps and uneven stones: the eye follows a smoothed height of the feet (GDD 21.11), cm below / above the real one. */
	float StepEase = 0.f;
	float StepFeetZ = 0.f;
	float StepEyeZ = 0.f;
	float StepSpeed = 0.f;
	bool bStepGround = false;
	void UpdateStepEase(float DeltaSeconds);
	bool bDiedBroadcast = false;
	TWeakObjectPtr<AActor> FocusedInteractable;
	/** Something he keeps hold of (a sun mirror): it stays under the interact key wherever he looks. */
	TWeakObjectPtr<AActor> HeldInteractable;
	bool bInteractHeld = false;
	bool bInteractDone = false;
	float InteractHeldTime = 0.f;
};
