// GDD §4.12 Workbench economy and scarcity [AYAR] · DA_EconomyTuning: fragment rule, chapter budgets, stash rules.
// GDD numbers: 3 fragments = 1 unit; chapter budgets Nano / Bio 5/4, 5/4, 6/4, 6/4, 5/3 (27 / 19 in total, 60 % of the
// upgrade costs 45 / 32); fragments are ~20 % of a budget; >= 60 % of the stashes on the Shadow route or in exploration areas.

#pragma once

#include "CoreMinimal.h"
#include "Engine/DataAsset.h"
#include "AegisEconomyTuning.generated.h"

class UStaticMesh;
class UMaterialInterface;
class USoundBase;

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

	// Not in GDD (Nebil 20.12.2026): the stash is a real crate with a small glow in its resource colour so it can be found.
	/** Crate model (pivot at the bottom centre). Empty = gray box cube. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Stash|Look") TObjectPtr<UStaticMesh> StashMesh;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Stash|Look", meta = (ClampMin = "0.01")) float StashMeshScale = 0.7f;
	/** Overlay material on the crate (params Color, Glow). Removed when the stash is open. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Stash|Look") TObjectPtr<UMaterialInterface> StashGlowMaterial;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Stash|Look", meta = (ClampMin = "0")) float StashGlow = 3.f;
	/** Not in GDD (Nebil 22.12.2026): material slot of the LED strips on the crate (params Color, Glow). They show the
	    resource colour and go out when the stash is taken. No such slot on the mesh = no LEDs. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Stash|Look") FName StashLedSlot = TEXT("LED");
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Stash|Look", meta = (ClampMin = "0")) float StashLedGlow = 12.f;
	/** The LEDs flicker out in this time after the stash is taken. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Stash|Look", meta = (ClampMin = "0", Units = "s")) float StashLedOffTime = 0.7f;
	/** Brightness of the LEDs in equal steps over StashLedOffTime. StashOpenSound is built on the same steps
	    (FLICKER in Tools/Content/make_stash_sfx.py): the crackle stops when the light does. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Stash|Look") TArray<float> StashLedFlicker = { 1.f, 0.1f, 0.85f, 0.8f, 0.08f, 0.7f, 0.1f, 0.55f, 0.6f, 0.05f, 0.4f, 0.1f, 0.25f, 0.05f };
	/** Plays at the case when it is taken: the lock, then the LEDs shorting out. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Stash|Sound") TObjectPtr<USoundBase> StashOpenSound;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Stash|Sound", meta = (ClampMin = "0")) float StashOpenVolume = 0.8f;
	/** Small light above a closed stash (no shadows). 0 = off. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Stash|Look", meta = (ClampMin = "0")) float StashLightIntensity = 700.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Stash|Look", meta = (ClampMin = "0", Units = "cm")) float StashLightRadius = 250.f;
};
