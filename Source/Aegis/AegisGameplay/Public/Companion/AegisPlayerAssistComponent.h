// GDD §18.1 Emre companion 2.0 · UAegisPlayerAssistComponent: the player's side of Emre's help.
//  - Supply lock (§18.1.2): the view turns to Emre while he throws a health pack or an ammo box. No damage, no shooting,
//    no turning until the pack is caught; then the view goes back to where it looked before.
//  - Downed (§18.1.3): a lethal hit puts the player on the ground instead, when Emre is there and his revive is ready
//    (300 s cooldown). On the ground: no weapons, a slow crawl, no damage, a bleed-out timer. Emre's EMP + revive gets
//    the player back up with half health.
// Values: Emre's DA_CompanionTuning.

#pragma once

#include "CoreMinimal.h"
#include "Components/ActorComponent.h"
#include "AegisPlayerAssistComponent.generated.h"

class AAegisCompanion;
class AAegisPlayerCharacter;
class UAegisCompanionTuning;

UENUM(BlueprintType)
enum class EAegisSupplyKind : uint8
{
	Health,
	Ammo
};

UCLASS(ClassGroup = (Aegis), meta = (BlueprintSpawnableComponent))
class AEGISGAMEPLAY_API UAegisPlayerAssistComponent : public UActorComponent
{
	GENERATED_BODY()

public:
	UAegisPlayerAssistComponent();
	virtual void TickComponent(float DeltaTime, ELevelTick TickType, FActorComponentTickFunction* ThisTickFunction) override;

	// ---------- Supply lock (§18.1.2) ----------
	/** Emre starts a throw: the view locks on Giver. False when the player cannot take it now (downed, execution, dead). */
	bool BeginSupplyLock(AActor* Giver);
	/** The pack arrived: applies it (heal / ammo), plays the catch and starts the way back of the view. */
	void CatchSupply(EAegisSupplyKind Kind);
	/** Ends the lock at once (Emre was interrupted). */
	void CancelSupplyLock();
	UFUNCTION(BlueprintPure, Category = "Aegis|Assist") bool IsSupplyLocked() const { return LockPhase != ELockPhase::None; }
	/** 0..1 for the HUD's blue edge glow (no damage while it shows). */
	UFUNCTION(BlueprintPure, Category = "Aegis|Assist") float GetSupplyGlow() const { return SupplyGlow; }
	/** Where the pack flies to (in front of the camera, a little low and left: the catching hand). */
	FVector GetCatchPoint() const;

	// ---------- Downed (§18.1.3) ----------
	/** Called on a lethal hit. True = the player goes down instead of dying. */
	bool TryEnterDowned();
	UFUNCTION(BlueprintPure, Category = "Aegis|Assist") bool IsDowned() const { return bDowned; }
	UFUNCTION(BlueprintPure, Category = "Aegis|Assist") float GetBleedOutLeft() const;
	UFUNCTION(BlueprintPure, Category = "Aegis|Assist") float GetBleedOutFraction() const;
	/** 0..1 how far the view has dropped to the ground (camera, post process, HUD). */
	UFUNCTION(BlueprintPure, Category = "Aegis|Assist") float GetDownedAlpha() const { return DownedAlpha; }
	void SetReviveProgress(float P) { ReviveProgress = P; }
	/** GDD §21.7: Emre holds out his hand; the view turns to him, the player's own hand takes it and the pull lifts the view. */
	void SetHelper(AAegisCompanion* InHelper);
	bool IsHelped() const { return bDowned && Helper.IsValid(); }
	/** Where the two hands meet (world). */
	UFUNCTION(BlueprintPure, Category = "Aegis|Assist") FVector GetHelpPoint() const;
	UFUNCTION(BlueprintPure, Category = "Aegis|Assist") float GetReviveProgress() const { return ReviveProgress; }
	/** Back on the feet with HealthFraction of max health and InvulnTime of no damage. Starts the revive cooldown. */
	UFUNCTION(BlueprintCallable, Category = "Aegis|Assist") void Revive(float HealthFraction, float InvulnTime);
	UFUNCTION(BlueprintPure, Category = "Aegis|Assist") float GetReviveCooldownLeft() const;
	UFUNCTION(BlueprintPure, Category = "Aegis|Assist") bool IsReviveReady() const { return GetReviveCooldownLeft() <= 0.f; }
	/** An Emre is in this level and can help (not dead in a scene, help not switched off). */
	UFUNCTION(BlueprintPure, Category = "Aegis|Assist") bool HasCompanion() const;
	UFUNCTION(BlueprintPure, Category = "Aegis|Assist") AAegisCompanion* GetCompanion() const;
	/** Tests: the next lethal hit can put the player down again. */
	UFUNCTION(BlueprintCallable, Category = "Aegis|Assist") void ResetReviveCooldown() { LastReviveTime = -1.0e6; }

	// ---------- Shared ----------
	/** No shooting, no abilities, no jumping (downed or locked). */
	bool IsActionLocked() const { return bDowned || IsSupplyLocked() || bCinematic; }
	/** Mouse look ignored (the view is driven). */
	bool IsLookLocked() const { return IsSupplyLocked() || bCinematic || IsHelped(); }
	bool IsMoveLocked() const { return IsSupplyLocked() || bCinematic || IsHelped(); }
	/** Boss intro (GDD §18.2): the player stands still, cannot act and takes no damage. */
	void SetCinematicLock(bool bLock);
	UFUNCTION(BlueprintPure, Category = "Aegis|Assist") bool IsCinematicLocked() const { return bCinematic; }
	/** No damage until this many seconds from now (boss intro, after a revive). */
	UFUNCTION(BlueprintCallable, Category = "Aegis|Assist") void AddInvulnerability(float Seconds);
	UFUNCTION(BlueprintPure, Category = "Aegis|Assist") bool IsAssistInvulnerable() const;
	/** Camera offsets added by the player (downed: low and tilted). */
	FVector GetCameraLocationOffset() const;
	FRotator GetCameraRotationOffset() const;
	/** 0..1 the first-person weapon is lowered out of view. */
	float GetWeaponHide() const { return WeaponHide; }

	/** FellOutOfWorld sets this while it kills the player: no downed state then. */
	bool bNoDownedNow = false;

	UFUNCTION(BlueprintPure, Category = "Aegis|Assist") int32 GetDownedCount() const { return DownedCount; }
	UFUNCTION(BlueprintPure, Category = "Aegis|Assist") int32 GetReviveCount() const { return ReviveCount; }
	UFUNCTION(BlueprintPure, Category = "Aegis|Assist") int32 GetSuppliesCaught() const { return SuppliesCaught; }
	/** Damage hits blocked by the assist invulnerability (tests). */
	UFUNCTION(BlueprintPure, Category = "Aegis|Assist") int32 GetBlockedHits() const { return BlockedHits; }
	void NoteBlockedHit() { ++BlockedHits; }

protected:
	virtual void BeginPlay() override;

private:
	enum class ELockPhase : uint8 { None, Turn, Hold, Return };

	AAegisPlayerCharacter* GetPlayer() const;
	const UAegisCompanionTuning* GetTuning() const;
	void UpdateLock(float Dt);
	void UpdateDowned(float Dt);
	void SyncInvulnerableTag();
	void BleedOut();

	mutable TWeakObjectPtr<AAegisCompanion> Companion;
	mutable double NextCompanionSearch = 0.0;

	// lock
	ELockPhase LockPhase = ELockPhase::None;
	TWeakObjectPtr<AActor> LockGiver;
	FRotator LockStartRot = FRotator::ZeroRotator;
	FRotator PreLockRot = FRotator::ZeroRotator;
	FRotator ReturnFrom = FRotator::ZeroRotator;
	float LockTime = 0.f;
	float SupplyGlow = 0.f;

	// downed
	bool bDowned = false;
	bool bCinematic = false;
	double DownedStart = 0.0;
	double LastReviveTime = -1.0e6;
	float DownedAlpha = 0.f;
	float ReviveProgress = 0.f;
	TWeakObjectPtr<AAegisCompanion> Helper;
	/** Light of the player's visor on Emre's face while he helps (levels at night have no other). */
	UPROPERTY(Transient) TObjectPtr<class UPointLightComponent> VisorLight;
	float SavedCrouchSpeed = 0.f;
	float SavedCrouchHalfHeight = 0.f;
	float WeaponHide = 0.f;

	double InvulnUntil = 0.0;
	int32 DownedCount = 0;
	int32 ReviveCount = 0;
	int32 SuppliesCaught = 0;
	int32 BlockedHits = 0;
};
