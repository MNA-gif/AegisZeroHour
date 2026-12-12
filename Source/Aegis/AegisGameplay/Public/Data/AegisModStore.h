// GDD §4.11 / §4.12 Workbench · UAegisModSubsystem (game instance: the mods stay across chapters and are saved).
// Knows every DA_Mod_* (scanned from /Game/Aegis/Data/Mods), which ones are owned, buys them with the economy units
// (GDD §4.12: a bought mod is never refunded) and gives the combined stats to weapons, movement, Chrono and loot.

#pragma once

#include "CoreMinimal.h"
#include "Subsystems/GameInstanceSubsystem.h"
#include "Data/AegisModData.h"
#include "AegisModStore.generated.h"

DECLARE_DYNAMIC_MULTICAST_DELEGATE_OneParam(FAegisModBoughtSignature, const UAegisModData*, Mod);

UENUM(BlueprintType)
enum class EAegisModBuyResult : uint8
{
	Bought,
	AlreadyOwned,
	MissingRequired,
	NotEnoughResources,
	UnknownMod
};

UCLASS()
class AEGISGAMEPLAY_API UAegisModSubsystem : public UGameInstanceSubsystem
{
	GENERATED_BODY()

public:
	UFUNCTION(BlueprintPure, Category = "Aegis|Mods", meta = (WorldContext = "WorldContext"))
	static UAegisModSubsystem* Get(const UObject* WorldContext);

	/** Armor mod stats of the world's game instance, or defaults (all x1 / +0) when there is no mod subsystem. */
	static FAegisModStats GetArmorStatsFor(const UObject* WorldContext);

	virtual void Initialize(FSubsystemCollectionBase& Collection) override;

	/** Every mod in the game, sorted: weapons first (by weapon, cost), then armor. */
	UFUNCTION(BlueprintPure, Category = "Aegis|Mods") const TArray<UAegisModData*>& GetAllMods() const { return AllMods; }
	UFUNCTION(BlueprintPure, Category = "Aegis|Mods") TArray<UAegisModData*> GetModsForWeapon(FName WeaponId) const;
	UFUNCTION(BlueprintPure, Category = "Aegis|Mods") TArray<UAegisModData*> GetArmorMods() const;
	UFUNCTION(BlueprintPure, Category = "Aegis|Mods") UAegisModData* FindMod(FName ModId) const;
	UFUNCTION(BlueprintPure, Category = "Aegis|Mods") bool IsOwned(FName ModId) const { return Owned.Contains(ModId); }
	UFUNCTION(BlueprintPure, Category = "Aegis|Mods") int32 GetOwnedCount() const { return Owned.Num(); }
	/** Removable mods: on / off (default on once bought). */
	UFUNCTION(BlueprintPure, Category = "Aegis|Mods") bool IsActive(FName ModId) const { return Owned.Contains(ModId) && !Disabled.Contains(ModId); }
	UFUNCTION(BlueprintCallable, Category = "Aegis|Mods") void SetActive(FName ModId, bool bActive);

	UFUNCTION(BlueprintPure, Category = "Aegis|Mods") EAegisModBuyResult CanBuy(const UAegisModData* Mod) const;
	/** Spends the units (Nano-Alloy / Bio-Polymer) and owns the mod. Nothing is spent unless it succeeds. */
	UFUNCTION(BlueprintCallable, Category = "Aegis|Mods") EAegisModBuyResult Buy(const UAegisModData* Mod);
	/** Cheat / tests / load: own a mod without paying. */
	UFUNCTION(BlueprintCallable, Category = "Aegis|Mods") void Grant(FName ModId);
	UFUNCTION(BlueprintCallable, Category = "Aegis|Mods") void GrantAll();
	UFUNCTION(BlueprintCallable, Category = "Aegis|Mods") void ResetMods();

	/** The combined stats of the owned (and active) mods of one weapon / of the armor. */
	UFUNCTION(BlueprintPure, Category = "Aegis|Mods") FAegisModStats GetWeaponStats(FName WeaponId) const;
	UFUNCTION(BlueprintPure, Category = "Aegis|Mods") FAegisModStats GetArmorStats() const;
	/** The stats as they would be with one more mod (workbench preview). */
	UFUNCTION(BlueprintPure, Category = "Aegis|Mods") FAegisModStats GetStatsWith(FName WeaponIdOrArmor, FName ExtraModId) const;
	/** Upgrade feel: how many mods of this weapon are owned and on (0..3). */
	UFUNCTION(BlueprintPure, Category = "Aegis|Mods") int32 GetWeaponPowerLevel(FName WeaponId) const;

	/** For saves. */
	TArray<FName> GetOwnedIds() const { return Owned.Array(); }
	void SetOwnedIds(const TArray<FName>& Ids);

	UPROPERTY(BlueprintAssignable, Category = "Aegis|Mods") FAegisModBoughtSignature OnModBought;

private:
	void ScanMods();

	UPROPERTY() TArray<TObjectPtr<UAegisModData>> AllMods;
	TSet<FName> Owned;
	TSet<FName> Disabled;
};
