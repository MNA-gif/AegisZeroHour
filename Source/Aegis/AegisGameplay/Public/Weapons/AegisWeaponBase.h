// GDD §14.3 Core classes · AAegisWeaponBase (+ UAegisWeaponData), GDD §6 Weapons, GDD §4.10 Weapon system
// Hitscan weapon: one trace per bullet/pellet from the owner's view point, damage through UAegisDamageLibrary.
// First-person model on the owner's camera + Niagara muzzle flash / tracer / impact (data in UAegisWeaponData "View").

#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "AegisWeaponBase.generated.h"

class UAegisWeaponData;
class UAegisWeaponInventoryComponent;

DECLARE_DYNAMIC_MULTICAST_DELEGATE_TwoParams(FAegisShotFiredSignature, int32, PelletsHit, int32, Headshots);
DECLARE_DYNAMIC_MULTICAST_DELEGATE_OneParam(FAegisSuppressorChangedSignature, bool, bAttached);

UCLASS()
class AEGISGAMEPLAY_API AAegisWeaponBase : public AActor
{
	GENERATED_BODY()

public:
	AAegisWeaponBase();

	void InitWeapon(const UAegisWeaponData* InData, UAegisWeaponInventoryComponent* InInventory);

	/** Equipped weapons tick (fire rate, reload); holstered ones do not. */
	void SetEquipped(bool bInEquipped);

	void StartFire();
	void StopFire();
	void StartReload();
	void CancelReload();
	void AltFirePressed();
	void AltFireReleased();

	UFUNCTION(BlueprintPure, Category = "Aegis|Weapon") const UAegisWeaponData* GetWeaponData() const { return Data; }
	UFUNCTION(BlueprintPure, Category = "Aegis|Weapon") int32 GetAmmoInMagazine() const { return AmmoInMagazine; }
	UFUNCTION(BlueprintPure, Category = "Aegis|Weapon") bool IsReloading() const { return bReloading; }
	UFUNCTION(BlueprintPure, Category = "Aegis|Weapon") bool IsFullAuto() const;
	UFUNCTION(BlueprintPure, Category = "Aegis|Weapon") bool IsAiming() const { return bAiming; }
	UFUNCTION(BlueprintPure, Category = "Aegis|Weapon") int32 GetShotsFired() const { return ShotsFired; }
	UFUNCTION(BlueprintPure, Category = "Aegis|Weapon") UStaticMeshComponent* GetViewMesh() const { return ViewMesh; }
	/** Effects spawned so far (muzzle flash, tracer, impacts): for tests. */
	UFUNCTION(BlueprintPure, Category = "Aegis|Weapon") int32 GetEffectsSpawned() const { return EffectsSpawned; }
	UFUNCTION(BlueprintPure, Category = "Aegis|Weapon") FVector GetMuzzleLocation() const;

	/** GDD §4.9 / mod table: shots are heard 500 cm away (built-in suppressor or the removable one attached). */
	UFUNCTION(BlueprintPure, Category = "Aegis|Weapon") bool IsSuppressed() const;
	UFUNCTION(BlueprintPure, Category = "Aegis|Weapon") bool HasRemovableSuppressor() const { return bHasSuppressor; }
	UFUNCTION(BlueprintPure, Category = "Aegis|Weapon") bool IsSuppressorAttached() const { return bHasSuppressor && bSuppressorAttached; }
	/** V (IA_ToggleSuppressor): attach / remove the removable suppressor; does nothing without one. */
	UFUNCTION(BlueprintCallable, Category = "Aegis|Weapon") void ToggleSuppressor();
	/** GDD §7.4: the temporary Chapter 1 suppressor breaks (also for tests). */
	UFUNCTION(BlueprintCallable, Category = "Aegis|Weapon") void SetHasSuppressor(bool bHas, bool bAttached);
	UPROPERTY(BlueprintAssignable, Category = "Aegis|Weapon") FAegisSuppressorChangedSignature OnSuppressorChanged;

	/** True if the magazine or the pool still has ammo for this weapon. */
	bool HasAnyAmmo() const;

	/** One shot (all pellets). Hits are summed per target into one damage event. */
	UPROPERTY(BlueprintAssignable, Category = "Aegis|Weapon") FAegisShotFiredSignature OnShotFired;

	virtual void Tick(float DeltaSeconds) override;

protected:
	void TryFire();
	/** Returns false if no shot left the barrel (empty magazine). */
	bool FireShot();
	void ResyncFireClock();
	void FinishReload();
	float CurrentRPM() const;
	float DamageFalloff(float Distance) const;
	void InitView();
	void UpdateView(float DeltaSeconds);
	void PlayShotEffects(const FVector& Aim, const TArray<FHitResult>& Hits, const TArray<FVector>& TraceEnds);

	UPROPERTY(VisibleAnywhere, Category = "Aegis|Weapon") TObjectPtr<UStaticMeshComponent> ViewMesh;
	UPROPERTY(VisibleAnywhere, Category = "Aegis|Weapon") TObjectPtr<class UPointLightComponent> MuzzleLight;
	float Kick = 0.f;
	double MuzzleLightOffTime = 0.0;
	int32 EffectsSpawned = 0;

	UPROPERTY(Transient) TObjectPtr<const UAegisWeaponData> Data;
	UPROPERTY(Transient) TObjectPtr<UAegisWeaponInventoryComponent> Inventory;

	double LocalTime = 0.0;
	double NextFireTime = 0.0;
	double ReloadEndTime = 0.0;
	int32 AmmoInMagazine = 0;
	int32 ShotsFired = 0;
	bool bHasSuppressor = false;
	bool bSuppressorAttached = false;
	bool bEquipped = false;
	bool bTriggerHeld = false;
	bool bSemiShotPending = false;
	bool bReloading = false;
	bool bFullAuto = false;
	bool bAiming = false;
};
