// GDD §4.7 Dynamic loot algorithm, GDD §4.4 pickups · DT_LootRules (per enemy role) + DA_LootTuning (everything else) [AYAR]
// Fields marked "Not in GDD" start from a play-test guess.

#pragma once

#include "CoreMinimal.h"
#include "Engine/DataAsset.h"
#include "Engine/DataTable.h"
#include "GameplayTagContainer.h"
#include "AegisLootTuning.generated.h"

class AAegisPickup;
class UMaterialInterface;

/** Every kind of pickup an enemy can drop. */
UENUM(BlueprintType)
enum class EAegisLootType : uint8
{
	BioGelSmall,
	BioGelLarge,
	AmmoSmall,
	AmmoUniversal,
	ArmorShard,
	NanoFragment,
	BioPolymerFragment
};

/** DT_LootRules row: step 1 of the algorithm, "RollBaseTable(enemy.Role)". */
USTRUCT(BlueprintType)
struct AEGISGAMEPLAY_API FAegisLootBaseRow : public FTableRowBase
{
	GENERATED_BODY()

	/** Enemy.Role.* this row is for. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Loot", meta = (Categories = "Enemy.Role"))
	FGameplayTag Role;

	/** Chance of one small ammo pickup. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Loot", meta = (ClampMin = "0", ClampMax = "1"))
	float AmmoSmallChance = 0.3f;

	/** Chance of one small Bio-Gel. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Loot", meta = (ClampMin = "0", ClampMax = "1"))
	float BioGelSmallChance = 0.15f;

	/** Not in GDD (Nebil 20.12.2026): chance of one armor shard on any kill. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Loot", meta = (ClampMin = "0", ClampMax = "1"))
	float ArmorShardChance = 0.f;

	/** Not in GDD (Nebil 20.12.2026): chance of one Bio-Polymer fragment (1/3 unit), the only enemy source of Bio-Polymer. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Loot", meta = (ClampMin = "0", ClampMax = "1"))
	float BioFragmentChance = 0.f;
};

/** How one pickup type looks and what it gives. */
USTRUCT(BlueprintType)
struct AEGISGAMEPLAY_API FAegisPickupLook
{
	GENERATED_BODY()

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Loot") FLinearColor Color = FLinearColor::White;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Loot", meta = (ClampMin = "0")) float Glow = 4.f;
	/** Mesh scale (the gray box sphere is 100 cm). Used without a Mesh. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Loot", meta = (ClampMin = "0.01")) float Scale = 0.25f;
	/** Not in GDD (Karahan 13.12.2026): the Blender pickup model (SM_Loot_*). Its pivot sits at the bottom centre. Empty = gray box sphere. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Loot") TObjectPtr<UStaticMesh> Mesh;
	/** Scale of the model (it is built at real size; pickups read bigger). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Loot", meta = (ClampMin = "0.01")) float MeshScale = 2.f;
	/** Material slots whose name contains this get the type colour as glow (GDD §4.7 colour code). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Loot") FString GlowSlotMatch = TEXT("Glow");
	/** Strength of that glow on the model (EmissiveStrength). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Loot", meta = (ClampMin = "0")) float MeshGlow = 25.f;
};

UCLASS(BlueprintType)
class AEGISGAMEPLAY_API UAegisLootTuning : public UPrimaryDataAsset
{
	GENERATED_BODY()

public:
	/** DT_LootRules (rows of FAegisLootBaseRow). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Rules", meta = (RequiredAssetDataTags = "RowStructure=/Script/AegisGameplay.AegisLootBaseRow"))
	TObjectPtr<UDataTable> LootRules;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Rules")
	TSubclassOf<AAegisPickup> PickupClass;

	// ---------- Step 2: need-based drops ----------

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Need", meta = (ClampMin = "0", ClampMax = "1"))
	float NeedHealthThreshold = 0.35f;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Need", meta = (ClampMin = "0", ClampMax = "1"))
	float NeedAmmoThreshold = 0.30f;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Need", meta = (ClampMin = "0", ClampMax = "1"))
	float NeedChance = 0.85f;

	/** Count before the glory kill multiplier (ceil(2 x 1.5) = 3). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Need", meta = (ClampMin = "0"))
	int32 NeedCount = 2;

	/** GDD §4.8 resource multiplier for glory kills. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Need", meta = (ClampMin = "1"))
	float GloryKillMultiplier = 1.5f;

	// ---------- Step 3: glory kill / takedown ----------

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Glory Kill", meta = (ClampMin = "0"))
	int32 GloryKillArmorShards = 3;

	/** Chance of one Nano-Alloy fragment (1/3 unit) per glory kill. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Glory Kill", meta = (ClampMin = "0", ClampMax = "1"))
	float GloryKillNanoChance = 0.12f;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Glory Kill", meta = (ClampMin = "0"))
	int32 TakedownArmorShards = 1;

	// ---------- Step 4: pity ----------

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Pity", meta = (ClampMin = "0", ClampMax = "1"))
	float PityHealthThreshold = 0.20f;

	/** Seconds since the last Bio-Gel drop before pity gives another one. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Pity", meta = (ClampMin = "0", Units = "s"))
	float PityCooldown = 6.f;

	// ---------- Step 5: scarcity + magnet ----------

	/** Most pickups on the ground at once; the oldest goes when a new one would pass it (Not in GDD: which one goes). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Pickups", meta = (ClampMin = "1"))
	int32 MaxPickupsOnGround = 12;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Pickups", meta = (ClampMin = "0", Units = "cm"))
	float MagnetRadius = 350.f;

	/** Not in GDD. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Pickups", meta = (ClampMin = "0", Units = "cm/s"))
	float MagnetSpeed = 1200.f;

	/** Not in GDD: distance at which a pulled pickup is collected. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Pickups", meta = (ClampMin = "0", Units = "cm"))
	float CollectRadius = 70.f;

	/** Not in GDD: drops spread around the body. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Pickups", meta = (ClampMin = "0", Units = "cm"))
	float ScatterRadius = 90.f;

	// ---------- What a pickup gives (GDD §4.4) ----------

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Amounts", meta = (ClampMin = "0")) float BioGelSmallHealth = 10.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Amounts", meta = (ClampMin = "0")) float BioGelLargeHealth = 25.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Amounts", meta = (ClampMin = "0")) float ArmorShardArmor = 5.f;
	/** Not in GDD: rounds in a universal magazine (split 60 / 40, GDD §4.10). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Amounts", meta = (ClampMin = "0")) int32 UniversalMagAmmo = 40;
	/** Not in GDD: rounds in a small ammo pickup. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Amounts", meta = (ClampMin = "0")) int32 SmallAmmo = 15;

	// ---------- Look (GDD §4.7: Bio-Gel green, ammo orange, armor shard blue) ----------

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Look") TObjectPtr<UMaterialInterface> GrayboxMaterial;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Look") TMap<EAegisLootType, FAegisPickupLook> Looks;

	// Not in GDD (Karahan 13.12.2026): model pickups float, turn and light the floor in their colour so they read in a fight.
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Look", meta = (Units = "cm")) float HoverHeight = 22.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Look", meta = (Units = "cm")) float BobHeight = 4.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Look", meta = (ClampMin = "0")) float BobSpeed = 2.4f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Look", meta = (Units = "deg")) float SpinSpeed = 75.f;
	/** Small coloured light under each model pickup (no shadows). 0 = off. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Look", meta = (ClampMin = "0")) float LightIntensity = 900.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Look", meta = (Units = "cm")) float LightRadius = 160.f;

	/** Look for a type (white sphere if missing). */
	FAegisPickupLook GetLook(EAegisLootType Type) const
	{
		const FAegisPickupLook* Found = Looks.Find(Type);
		return Found ? *Found : FAegisPickupLook();
	}
};
