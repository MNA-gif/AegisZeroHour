// GDD §4.12 Workbench economy · UAegisEconomySubsystem (game instance: the resources stay across chapters).
// Holds the Nano-Alloy and Bio-Polymer units and the loose fragments (3 fragments = 1 unit, GDD §4.7: enemies drop
// only fragments). Stashes (AAegisStash) give whole units. The workbench (M1 step 9) spends units here.
// aegis.Economy.Report [chapter] prints every stash of the level and compares the totals with the GDD §4.12 budget.

#pragma once

#include "CoreMinimal.h"
#include "Subsystems/GameInstanceSubsystem.h"
#include "Data/AegisEconomyTuning.h"
#include "AegisEconomySubsystem.generated.h"

class AAegisStash;

DECLARE_DYNAMIC_MULTICAST_DELEGATE_TwoParams(FAegisResourcesChangedSignature, int32, NanoAlloy, int32, BioPolymer);
DECLARE_DYNAMIC_MULTICAST_DELEGATE_OneParam(FAegisUnitCompletedSignature, EAegisResourceType, Type);
DECLARE_DYNAMIC_MULTICAST_DELEGATE_OneParam(FAegisStashOpenedSignature, AAegisStash*, Stash);

UCLASS()
class AEGISGAMEPLAY_API UAegisEconomySubsystem : public UGameInstanceSubsystem
{
	GENERATED_BODY()

public:
	UFUNCTION(BlueprintPure, Category = "Aegis|Economy", meta = (WorldContext = "WorldContext"))
	static UAegisEconomySubsystem* Get(const UObject* WorldContext);

	UFUNCTION(BlueprintPure, Category = "Aegis|Economy") int32 GetUnits(EAegisResourceType Type) const;
	/** Loose fragments towards the next unit (0 .. FragmentsPerUnit - 1). */
	UFUNCTION(BlueprintPure, Category = "Aegis|Economy") int32 GetFragments(EAegisResourceType Type) const;
	/** Every fragment picked up so far (chapter report). */
	UFUNCTION(BlueprintPure, Category = "Aegis|Economy") int32 GetFragmentsCollected(EAegisResourceType Type) const;
	UFUNCTION(BlueprintPure, Category = "Aegis|Economy") int32 GetStashesOpened() const { return StashesOpened; }

	/** GDD §4.7: one fragment; every FragmentsPerUnit fragments become a unit. */
	UFUNCTION(BlueprintCallable, Category = "Aegis|Economy") void AddFragment(EAegisResourceType Type);
	/** Whole units (stashes, bosses, aegis.GiveResources). */
	UFUNCTION(BlueprintCallable, Category = "Aegis|Economy") void AddUnits(int32 NanoAlloy, int32 BioPolymer);
	UFUNCTION(BlueprintPure, Category = "Aegis|Economy") bool CanAfford(int32 NanoAlloy, int32 BioPolymer) const;
	/** Workbench purchase: false (nothing spent) if there is not enough. */
	UFUNCTION(BlueprintCallable, Category = "Aegis|Economy") bool Spend(int32 NanoAlloy, int32 BioPolymer);
	/** New game (tests; the save system later). */
	UFUNCTION(BlueprintCallable, Category = "Aegis|Economy") void ResetEconomy();

	void NotifyStashOpened(AAegisStash* Stash);

	// ---- Save / load (GDD §4.15) ----
	/** Stashes already opened: their names (level-unique), so a loaded level keeps them closed. */
	const TSet<FName>& GetOpenedStashIds() const { return OpenedStashIds; }
	UFUNCTION(BlueprintPure, Category = "Aegis|Economy") bool IsStashOpened(FName StashId) const { return OpenedStashIds.Contains(StashId); }
	/** Sets everything at once from a save. */
	void RestoreState(const int32 InUnits[2], const int32 InFragments[2], const int32 InCollected[2], int32 InStashesOpened, const TArray<FName>& InOpenedStashIds);
	void CaptureState(int32 OutUnits[2], int32 OutFragments[2], int32 OutCollected[2], int32& OutStashesOpened) const;

	/** aegis.Economy.Report text: every stash of the world, totals, GDD §4.12 budget of the chapter (1-based). */
	UFUNCTION(BlueprintCallable, Category = "Aegis|Economy", meta = (WorldContext = "WorldContext"))
	static FString BuildReport(const UObject* WorldContext, int32 Chapter);

	const UAegisEconomyTuning* GetTuning() const;

	UPROPERTY(BlueprintAssignable, Category = "Aegis|Economy") FAegisResourcesChangedSignature OnResourcesChanged;
	UPROPERTY(BlueprintAssignable, Category = "Aegis|Economy") FAegisUnitCompletedSignature OnUnitCompleted;
	UPROPERTY(BlueprintAssignable, Category = "Aegis|Economy") FAegisStashOpenedSignature OnStashOpened;

private:
	void Broadcast();

	int32 Units[2] = { 0, 0 };
	int32 Fragments[2] = { 0, 0 };
	int32 FragmentsCollected[2] = { 0, 0 };
	int32 StashesOpened = 0;
	TSet<FName> OpenedStashIds;
};
