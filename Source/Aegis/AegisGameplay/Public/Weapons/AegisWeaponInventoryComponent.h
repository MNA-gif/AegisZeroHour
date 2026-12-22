// GDD §4.10 Weapon system (general)
// Carries every collected weapon (max 5, slots in pickup order), two shared ammo pools (Kinetic / Energy),
// 0.25 s switching, dry-fire click + automatic switch to the next weapon with ammo, universal magazine 60/40 split.

#pragma once

#include "CoreMinimal.h"
#include "Components/ActorComponent.h"
#include "Data/AegisWeaponData.h"
#include "AegisWeaponInventoryComponent.generated.h"

class AAegisWeaponBase;
class UAegisWeaponRules;

DECLARE_DYNAMIC_MULTICAST_DELEGATE_TwoParams(FAegisWeaponEquippedSignature, AAegisWeaponBase*, Weapon, int32, SlotIndex);
DECLARE_DYNAMIC_MULTICAST_DELEGATE_OneParam(FAegisDryFireSignature, AAegisWeaponBase*, Weapon);

UCLASS(ClassGroup = (Aegis), meta = (BlueprintSpawnableComponent))
class AEGISGAMEPLAY_API UAegisWeaponInventoryComponent : public UActorComponent
{
	GENERATED_BODY()

public:
	UAegisWeaponInventoryComponent();

	/** Adds a weapon to the next free slot with a full magazine and its reserve (no-op if already carried). */
	UFUNCTION(BlueprintCallable, Category = "Aegis|Weapons")
	AAegisWeaponBase* AddWeapon(const UAegisWeaponData* WeaponData);

	/** Adds the weapon with this WeaponId from AllWeapons (saves, cheats). */
	UFUNCTION(BlueprintCallable, Category = "Aegis|Weapons") AAegisWeaponBase* AddWeaponById(FName WeaponId);
	UFUNCTION(BlueprintPure, Category = "Aegis|Weapons") TArray<FName> GetWeaponIds() const;
	UFUNCTION(BlueprintCallable, Category = "Aegis|Ammo") void SetReserve(EAegisAmmoPool Pool, int32 Amount);

	/** GDD §14.6 aegis.GiveAllWeapons. */
	UFUNCTION(BlueprintCallable, Category = "Aegis|Weapons")
	void GiveAllWeapons();

	/** The always carried pistol and knife (UAegisWeaponRules::Sidearms) sit in slots SidearmSlot, SidearmSlot + 1, ...: outside the
	 *  collected weapons, so saves, the workbench and the slot order know nothing about them. */
	static constexpr int32 SidearmSlot = 100;

	/** Slot index is 0-based (collected weapons 0.., pistol and knife from SidearmSlot). Takes SwitchTime. */
	UFUNCTION(BlueprintCallable, Category = "Aegis|Weapons")
	bool EquipSlot(int32 SlotIndex);
	/** Number key: 1 = first weapon, 2 = pistol, 3 = knife, 4.. = the other collected weapons. */
	UFUNCTION(BlueprintCallable, Category = "Aegis|Weapons") bool EquipKey(int32 Key) { return EquipSlot(KeyToSlot(Key)); }
	UFUNCTION(BlueprintPure, Category = "Aegis|Weapons") int32 KeyToSlot(int32 Key) const;
	UFUNCTION(BlueprintPure, Category = "Aegis|Weapons") int32 SlotToKey(int32 SlotIndex) const;
	UFUNCTION(BlueprintPure, Category = "Aegis|Weapons") int32 GetSidearmCount() const { return SidearmWeapons.Num(); }

	// Input entry points (called by the owner).
	void StartFire();
	void StopFire();
	void Reload();
	void AltFirePressed();
	void AltFireReleased();

	UFUNCTION(BlueprintPure, Category = "Aegis|Weapons") AAegisWeaponBase* GetCurrentWeapon() const;
	UFUNCTION(BlueprintPure, Category = "Aegis|Weapons") int32 GetCurrentSlot() const { return CurrentIndex; }
	UFUNCTION(BlueprintPure, Category = "Aegis|Weapons") int32 GetWeaponCount() const { return Weapons.Num(); }
	UFUNCTION(BlueprintPure, Category = "Aegis|Weapons") AAegisWeaponBase* GetWeaponInSlot(int32 SlotIndex) const;
	UFUNCTION(BlueprintPure, Category = "Aegis|Weapons") bool IsSwitching() const { return bSwitching; }
	UFUNCTION(BlueprintPure, Category = "Aegis|Weapons") bool IsFireHeld() const { return bFireHeld; }

	// ---------- Ammo pools ----------

	UFUNCTION(BlueprintPure, Category = "Aegis|Ammo") int32 GetReserve(EAegisAmmoPool Pool) const;
	/** Pool limit = the largest ReserveMax of the carried weapons that use the pool. */
	UFUNCTION(BlueprintPure, Category = "Aegis|Ammo") int32 GetReserveCap(EAegisAmmoPool Pool) const;
	/** GDD §4.7 need check: held weapon (magazine + pool) / (magazine size + pool cap), 0..1. */
	UFUNCTION(BlueprintPure, Category = "Aegis|Ammo") float GetCurrentAmmoFraction() const;
	UFUNCTION(BlueprintCallable, Category = "Aegis|Ammo") int32 AddAmmo(EAegisAmmoPool Pool, int32 Amount);
	/** GDD §4.10 universal magazine: 60 % to the held weapon's pool, 40 % to the other. */
	UFUNCTION(BlueprintCallable, Category = "Aegis|Ammo") void AddUniversalAmmo(int32 Amount);
	/** Takes up to Amount from the pool, returns what was taken. */
	int32 ConsumeReserve(EAegisAmmoPool Pool, int32 Amount);

	/** Called by a weapon that has no ammo at all: click, then switch to the next weapon with ammo. */
	void HandleOutOfAmmo(AAegisWeaponBase* Weapon);

	const UAegisWeaponRules* GetRules() const { return Rules; }

	UPROPERTY(BlueprintAssignable, Category = "Aegis|Weapons") FAegisWeaponEquippedSignature OnWeaponEquipped;
	UPROPERTY(BlueprintAssignable, Category = "Aegis|Weapons") FAegisDryFireSignature OnDryFire;

	virtual void TickComponent(float DeltaTime, ELevelTick TickType, FActorComponentTickFunction* ThisTickFunction) override;

protected:
	virtual void BeginPlay() override;
	virtual void EndPlay(const EEndPlayReason::Type EndPlayReason) override;

	UPROPERTY(EditDefaultsOnly, Category = "Aegis|Weapons")
	TObjectPtr<UAegisWeaponRules> Rules;

	/** Weapons at the start (Wraith; GDD §6.1). */
	UPROPERTY(EditDefaultsOnly, Category = "Aegis|Weapons")
	TArray<TObjectPtr<UAegisWeaponData>> StartingWeapons;

	/** Every weapon in the game, in slot order (for aegis.GiveAllWeapons). */
	UPROPERTY(EditDefaultsOnly, Category = "Aegis|Weapons")
	TArray<TObjectPtr<UAegisWeaponData>> AllWeapons;

	UPROPERTY(EditDefaultsOnly, Category = "Aegis|Weapons")
	TSubclassOf<AAegisWeaponBase> WeaponClass;

private:
	void FinishSwitch();
	AAegisWeaponBase* SpawnWeapon(const UAegisWeaponData* WeaponData);
	/** The weapon whose ammo matters: the one in hand, or the last collected one while the pistol or the knife is out. */
	AAegisWeaponBase* GetAmmoWeapon() const;

	UPROPERTY(Transient) TArray<TObjectPtr<AAegisWeaponBase>> Weapons;
	UPROPERTY(Transient) TArray<TObjectPtr<AAegisWeaponBase>> SidearmWeapons;
	int32 LastMainIndex = INDEX_NONE;
	TMap<EAegisAmmoPool, int32> Reserve;

	int32 CurrentIndex = INDEX_NONE;
	int32 PendingIndex = INDEX_NONE;
	bool bSwitching = false;
	bool bFireHeld = false;
	double LocalTime = 0.0;
	double SwitchEndTime = 0.0;
};
