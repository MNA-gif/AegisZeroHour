// GDD §4.12 Workbench economy and scarcity [AYAR] · DA_EconomyTuning: fragment rule, chapter budgets, stash rules.
// GDD numbers: 3 fragments = 1 unit; chapter budgets Nano / Bio 5/4, 5/4, 6/4, 6/4, 5/3 (27 / 19 in total, 60 % of the
// upgrade costs 45 / 32); fragments are ~20 % of a budget; >= 60 % of the stashes on the Shadow route or in exploration areas.

#pragma once

#include "CoreMinimal.h"
#include "Engine/DataAsset.h"
#include "AegisEconomyTuning.generated.h"

/** GDD §4.12 workbench resources. */
UENUM(BlueprintType)
enum class EAegisResourceType : uint8
{
	NanoAlloy,
	BioPolymer
};

/** GDD §4.9 / §4.12: where a stash lies. */
UENUM(BlueprintType)
enum class EAegisStashRoute : uint8
{
	Shadow,
	Storm,
	Exploration
};

USTRUCT(BlueprintType)
struct AEGISGAMEPLAY_API FAegisChapterBudget
{
	GENERATED_BODY()

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Economy") int32 NanoAlloy = 0;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Economy") int32 BioPolymer = 0;
};

UCLASS(BlueprintType)
class AEGISGAMEPLAY_API UAegisEconomyTuning : public UPrimaryDataAsset
{
	GENERATED_BODY()

public:
	UAegisEconomyTuning()
	{
		ChapterBudgets = { {5, 4}, {5, 4}, {6, 4}, {6, 4}, {5, 3} };
	}

	/** GDD: 3 fragments = 1 unit. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Fragments", meta = (ClampMin = "1"))
	int32 FragmentsPerUnit = 3;

	/** GDD table "Distribution per chapter" (index 0 = chapter 1). Stashes + the expected fragment value. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Budget")
	TArray<FAegisChapterBudget> ChapterBudgets;

	/** GDD: the expected fragment share of a chapter budget (~20 %); stashes carry the rest. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Budget", meta = (ClampMin = "0", ClampMax = "1"))
	float FragmentShareOfBudget = 0.2f;

	/** GDD: at least this share of a chapter's stashes on the Shadow route or in exploration areas. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Budget", meta = (ClampMin = "0", ClampMax = "1"))
	float MinHiddenStashShare = 0.6f;

	/** Seconds E is held to open a stash. Not in GDD. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Stash", meta = (ClampMin = "0", Units = "s"))
	float StashOpenTime = 0.5f;

	/** Gray box stash colours (Not in GDD look values). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Stash") FLinearColor NanoStashColor = FLinearColor(0.02f, 0.25f, 1.f);
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Stash") FLinearColor BioStashColor = FLinearColor(0.05f, 0.7f, 0.05f);
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Stash") FLinearColor OpenStashColor = FLinearColor(0.1f, 0.1f, 0.1f);
};
