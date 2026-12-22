// GDD §4.11 Workbench / §4.12 Mods · AAegisWorkbench: hold E to open the mod menu. Time is paused while it is open.
// Menu keys: A/D or Left/Right = tab (5 weapons + armor), W/S or Up/Down = mod, Enter or E = buy / switch on-off, Esc / F / Tab = close.
// Gray box: a bench cube. The menu is drawn by AAegisHUD (DrawWorkbench) from GetRows().

#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "Interaction/AegisInteractable.h"
#include "Data/AegisModStore.h"
#include "AegisWorkbench.generated.h"

class UStaticMeshComponent;
class AAegisPlayerCharacter;

USTRUCT(BlueprintType)
struct FAegisWorkbenchRow
{
	GENERATED_BODY()
	UPROPERTY(BlueprintReadOnly) FName ModId;
	UPROPERTY(BlueprintReadOnly) FText Name;
	UPROPERTY(BlueprintReadOnly) FText Description;
	UPROPERTY(BlueprintReadOnly) int32 Cost = 0;
	UPROPERTY(BlueprintReadOnly) bool bArmor = false;   // Bio-Polymer instead of Nano-Alloy
	UPROPERTY(BlueprintReadOnly) bool bOwned = false;
	UPROPERTY(BlueprintReadOnly) bool bActive = false;
	UPROPERTY(BlueprintReadOnly) bool bAffordable = false;
	UPROPERTY(BlueprintReadOnly) bool bLocked = false;  // needs another mod first
};

/** One stat line of the workbench preview: now, and with the selected mod. */
USTRUCT(BlueprintType)
struct FAegisStatLine
{
	GENERATED_BODY()
	UPROPERTY(BlueprintReadOnly) FText Label;
	UPROPERTY(BlueprintReadOnly) float Current = 0.f;
	UPROPERTY(BlueprintReadOnly) float Preview = 0.f;
	/** Full bar. */
	UPROPERTY(BlueprintReadOnly) float Max = 1.f;
	UPROPERTY(BlueprintReadOnly) bool bHigherIsBetter = true;
	/** printf format of the value, e.g. "%.0f" or "%.1f s". */
	UPROPERTY(BlueprintReadOnly) FString Format = TEXT("%.0f");
};

UCLASS()
class AEGISGAMEPLAY_API AAegisWorkbench : public AActor, public IAegisInteractable
{
	GENERATED_BODY()

public:
	AAegisWorkbench();

	UFUNCTION(BlueprintPure, Category = "Aegis|Workbench") bool IsMenuOpen() const { return bOpen; }
	UFUNCTION(BlueprintCallable, Category = "Aegis|Workbench") void OpenMenu(AAegisPlayerCharacter* Player);
	UFUNCTION(BlueprintCallable, Category = "Aegis|Workbench") void CloseMenu();
	UFUNCTION(BlueprintCallable, Category = "Aegis|Workbench") void MoveTab(int32 Delta);
	UFUNCTION(BlueprintCallable, Category = "Aegis|Workbench") void MoveSelection(int32 Delta);
	/** Buys the selected mod, or (owned) switches it on / off. Returns the buy result (Bought also for a toggle). */
	UFUNCTION(BlueprintCallable, Category = "Aegis|Workbench") EAegisModBuyResult Confirm();
	UFUNCTION(BlueprintPure, Category = "Aegis|Workbench") int32 GetTab() const { return Tab; }
	UFUNCTION(BlueprintPure, Category = "Aegis|Workbench") int32 GetSelection() const { return Selection; }
	UFUNCTION(BlueprintPure, Category = "Aegis|Workbench") FText GetTabName(int32 Index) const;
	UFUNCTION(BlueprintPure, Category = "Aegis|Workbench") int32 GetTabCount() const { return Tabs.Num(); }
	/** "Armor" or a WeaponId. */
	UFUNCTION(BlueprintPure, Category = "Aegis|Workbench") FName GetTabId(int32 Index) const { return Tabs.IsValidIndex(Index) ? Tabs[Index] : NAME_None; }
	/** Weapon slot (1 = first) of the tab's weapon on the user, 0 = not found yet or the armor tab. */
	UFUNCTION(BlueprintPure, Category = "Aegis|Workbench") int32 GetTabSlot(int32 Index) const;
	UFUNCTION(BlueprintPure, Category = "Aegis|Workbench") TArray<FAegisWorkbenchRow> GetRows() const;
	UFUNCTION(BlueprintPure, Category = "Aegis|Workbench") FText GetMessage() const { return Message; }
	/** Stats of the open tab now and with the selected (not yet owned) mod: damage, DPS, accuracy, recoil, magazine, reload... */
	UFUNCTION(BlueprintPure, Category = "Aegis|Workbench") TArray<FAegisStatLine> GetStatPreview() const;
	/** Power level (active mods) of the open weapon tab, -1 on the armor tab. */
	UFUNCTION(BlueprintPure, Category = "Aegis|Workbench") int32 GetTabPowerLevel() const;
	/** Seconds since the last install (HUD flash). */
	UFUNCTION(BlueprintPure, Category = "Aegis|Workbench") float GetInstallFlash() const;

	/** The bench whose menu is open now (the HUD draws it). */
	static AAegisWorkbench* GetOpenBench(const UObject* WorldContext);

	// IAegisInteractable
	virtual bool CanInteract(const AAegisPlayerCharacter* Player) const override { return !bOpen; }
	virtual float GetInteractHoldTime(const AAegisPlayerCharacter* Player) const override;
	virtual FText GetInteractPrompt(const AAegisPlayerCharacter* Player) const override { return NSLOCTEXT("Aegis", "WorkbenchPrompt", "Use workbench"); }
	virtual void Interact(AAegisPlayerCharacter* Player) override { OpenMenu(Player); }

	virtual void Tick(float DeltaSeconds) override;

protected:
	virtual void BeginPlay() override;
	virtual void EndPlay(const EEndPlayReason::Type Reason) override;

	UPROPERTY(VisibleAnywhere) TObjectPtr<UStaticMeshComponent> Mesh;
	UPROPERTY(Transient) TArray<FName> Tabs;   // "Armor" or a WeaponId
	UPROPERTY(Transient) FText Message;
	int32 Tab = 0;
	int32 Selection = 0;
	bool bOpen = false;
	bool bWasPaused = false;
	double InstalledAt = -100.0;
	FName LastUpgradedWeapon;
	TWeakObjectPtr<AAegisPlayerCharacter> User;
	double OpenedAt = 0.0;
	static TWeakObjectPtr<AAegisWorkbench> OpenBench;
};
