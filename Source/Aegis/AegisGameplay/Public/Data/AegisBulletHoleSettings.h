// GDD §19.4 Bullet holes (Karahan 22.12.2026): what a bullet leaves in each surface. DA_BulletHoles, built by
// Tools/Content/setup_bullet_holes.py; the marks are ray-marched decals (M_BulletHole), so they have real depth from every angle.

#pragma once

#include "CoreMinimal.h"
#include "Engine/DataAsset.h"
#include "Engine/EngineTypes.h"
#include "AegisBulletHoleSettings.generated.h"

class UAegisGoreSettings;
class UMaterialInterface;

USTRUCT(BlueprintType)
struct FAegisBulletHoleSet
{
	GENERATED_BODY()

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Hole") FName Name;
	/** Physical surface types that use this set. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Hole") TArray<TEnumAsByte<EPhysicalSurface>> Surfaces;
	/** Without a physical surface: any of these words in the material or mesh name (first match in the list of sets wins). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Hole") TArray<FString> NameWords;
	/** One is picked per hit; none = this surface takes no mark (water). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Hole") TArray<TObjectPtr<UMaterialInterface>> Materials;
	/** Width of the whole mark (cm). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Hole", meta = (ClampMin = "1", Units = "cm")) float SizeMin = 14.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Hole", meta = (ClampMin = "1", Units = "cm")) float SizeMax = 20.f;
	/** A fresh hole glows this long (metal). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Hole", meta = (ClampMin = "0", Units = "s")) float HeatTime = 0.f;
	/** Sparks that fly off (gore subsystem spark burst strength). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Hole", meta = (ClampMin = "0")) float Sparks = 0.f;
	/** The pattern runs along the longest side of the thing that was hit (wood grain). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Hole") bool bAlongGrain = false;
};

UCLASS(BlueprintType)
class AEGISGAMEPLAY_API UAegisBulletHoleSettings : public UPrimaryDataAsset
{
	GENERATED_BODY()

public:
	/** The first set is the default. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Holes") TArray<FAegisBulletHoleSet> Sets;
	/** Decal pool: the oldest mark is reused. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Holes", meta = (ClampMin = "1")) int32 MaxHoles = 180;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Holes", meta = (Units = "s")) float Life = 70.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Holes", meta = (Units = "s")) float Fade = 8.f;
	/** Spark look (shared with the machine sparks). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Holes") TObjectPtr<UAegisGoreSettings> Gore;
};
