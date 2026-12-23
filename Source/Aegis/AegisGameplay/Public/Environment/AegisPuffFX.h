// GDD §21.9 KOLOS / §21.12 effects · AAegisPuffFX: one pool of soft clouds (dust, steam, smoke, sand), glowing sparks and stone chunks
// for a whole level. Everything is moved on the CPU and drawn with instanced meshes: cheap, no Niagara asset needed, same look everywhere.
// Clouds are cards that turn to the camera; per instance data: age 0..1, seed, colour rgb, opacity, glow. Look: DA_PuffFX.

#pragma once

#include "CoreMinimal.h"
#include "Engine/DataAsset.h"
#include "GameFramework/Actor.h"
#include "AegisPuffFX.generated.h"

class UInstancedStaticMeshComponent;
class UPointLightComponent;
class UMaterialInterface;
class UStaticMesh;

UCLASS(BlueprintType)
class AEGISGAMEPLAY_API UAegisPuffData : public UDataAsset
{
	GENERATED_BODY()

public:
	/** Flat card, 100 cm, facing +Z. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Puffs") TObjectPtr<UStaticMesh> Card;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Puffs") TObjectPtr<UMaterialInterface> CloudMaterial;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Puffs") TObjectPtr<UMaterialInterface> SparkMaterial;
	/** About 100 cm each. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Puffs") TArray<TObjectPtr<UStaticMesh>> ChunkMeshes;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Puffs") TObjectPtr<UMaterialInterface> ChunkMaterial;
	/** Flashes, rings, flame jets, lightning (M_PuffGlow). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Puffs") TObjectPtr<UMaterialInterface> GlowMaterial;
	/** Small pieces with a colour of their own (M_PuffChip); they use ChipMeshes. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Puffs") TArray<TObjectPtr<UStaticMesh>> ChipMeshes;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Puffs") TObjectPtr<UMaterialInterface> ChipMaterial;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Puffs") int32 MaxGlows = 160;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Puffs") int32 MaxLights = 6;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Puffs") int32 MaxClouds = 420;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Puffs") int32 MaxSparks = 320;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Puffs") int32 MaxChunks = 240;
};

/** One cloud. Speeds in cm/s. */
struct FAegisPuff
{
	FVector P = FVector::ZeroVector;
	FVector V = FVector::ZeroVector;
	float Size0 = 100.f;
	float Size1 = 300.f;
	float Life = 2.f;
	/** Share of the speed lost in a second (as a rate). */
	float Drag = 1.2f;
	/** Upward acceleration (steam) or weight (sand, negative). */
	float Lift = 0.f;
	float Opacity = 0.6f;
	float Glow = 0.f;
	float Delay = 0.f;
	FLinearColor Color = FLinearColor(0.55f, 0.36f, 0.2f);
	// set by the pool
	float Age = 0.f, Seed = 0.f, Roll = 0.f, Spin = 0.f;
};

/** Shapes of M_PuffGlow. */
enum class EAegisGlow : uint8 { Star, Soft, Ring, Tongue, Arcs, Swirl, Bolt };

/** One glowing card. */
struct FAegisGlow
{
	EAegisGlow Kind = EAegisGlow::Star;
	FVector P = FVector::ZeroVector;
	/** Tongue and Bolt run along it from P (Length cm), Ring and Swirl lie across it; zero = the card looks at the camera. */
	FVector Axis = FVector::ZeroVector;
	float Size0 = 40.f;
	float Size1 = 50.f;
	float Length = 0.f;
	float Life = 0.05f;
	float Delay = 0.f;
	FLinearColor Color = FLinearColor(10.f, 5.f, 2.f);
	/** P and Axis are in the space of this component. */
	TWeakObjectPtr<USceneComponent> Follow;
	// set by the pool
	float Age = 0.f, Seed = 0.f, Roll = 0.f;
	bool bFollows = false;
};

UCLASS(NotPlaceable)
class AEGISGAMEPLAY_API AAegisPuffFX : public AActor
{
	GENERATED_BODY()

public:
	AAegisPuffFX();
	virtual void Tick(float DeltaSeconds) override;

	/** The pool of this level (made on the first call). */
	static AAegisPuffFX* Get(UWorld* World, const UAegisPuffData* Data);

	/** DA_ShotFX, kept in memory as long as the level runs. */
	UPROPERTY(Transient) TObjectPtr<const UObject> Looks;

	void Puff(const FAegisPuff& In);
	/** Clouds that roll away from At over the ground and rise a little. */
	void Burst(const FVector& At, int32 Count, float Radius, float Out, float Up, float Size0, float Size1, float Life, const FLinearColor& Color, float Opacity = 0.6f);
	/** A jet (steam, smoke) along Dir. */
	void Jet(const FVector& At, const FVector& Dir, int32 Count, float Speed, float Size0, float Size1, float Life, const FLinearColor& Color, float Opacity = 0.5f, float Lift = 120.f, float Cone = 12.f);
	void Sparks(const FVector& At, const FVector& Dir, int32 Count, float Speed, float Cone, const FLinearColor& Color, float Length = 60.f, float Life = 0.9f);
	/** Stones; they land on the ground under them (or fall into the deep) and lie there for a while. */
	void Chunks(const FVector& At, int32 Count, float Spread, float Out, float Up, float ScaleMin, float ScaleMax, float Life = 5.f, const FVector& Push = FVector::ZeroVector);

	void Glow(const FAegisGlow& In);
	/** A short light without shadows (candela). */
	void Light(const FVector& At, const FLinearColor& Color, float Candela, float Radius, float Life);
	/** A streak that flies from From to To. */
	void Tracer(const FVector& From, const FVector& To, float Speed, float Length, float Width, const FLinearColor& Color);
	/** Small pieces of a surface (sizes in cm). Heat: they leave glowing. */
	void Chips(const FVector& At, const FVector& Dir, int32 Count, float Speed, float Cone, float SizeMin, float SizeMax, const FLinearColor& Color, float Heat = 0.f, float Life = 2.5f);

	UFUNCTION(BlueprintPure, Category = "Aegis|FX") int32 GetGlowCount() const { return Glows.Num(); }
	UFUNCTION(BlueprintPure, Category = "Aegis|FX") int32 GetCloudCount() const { return Clouds.Num(); }
	UFUNCTION(BlueprintPure, Category = "Aegis|FX") int32 GetChunkCount() const { return Stones.Num(); }
	UFUNCTION(BlueprintPure, Category = "Aegis|FX") int32 GetSparkCount() const { return Bits.Num(); }
	/** Tests and Blueprints: one dust burst. */
	UFUNCTION(BlueprintCallable, Category = "Aegis|FX", meta = (WorldContext = "WorldContext")) static void SpawnDust(const UObject* WorldContext, const UAegisPuffData* Data, FVector At, float Radius);

private:
	struct FSpark { FVector P, V; float Life, Age, Length; FLinearColor Color; };
	struct FStone { FVector P, V; FQuat Q; FVector Axis; float Spin, Scale, Life, Age, Ground; int32 Mesh; bool bRest; FLinearColor Color; float Heat; };
	struct FStreak { FVector From, Dir; float Dist, Travel, Speed, Length, Width; FLinearColor Color; };
	struct FLamp { TWeakObjectPtr<UPointLightComponent> Comp; float Age = 1.f, Life = 0.f, Candela = 0.f; };
	void Init(const UAegisPuffData* InData);
	UInstancedStaticMeshComponent* MakeComp(const TCHAR* Name, UStaticMesh* Mesh, UMaterialInterface* Material, int32 Floats, bool bShadow);
	void DrawClouds(const FVector& Eye);
	void DrawSparks(const FVector& Eye);
	void DrawStones();
	void DrawGlows(const FVector& Eye);

	UPROPERTY(Transient) TObjectPtr<const UAegisPuffData> Data;
	UPROPERTY(Transient) TObjectPtr<UInstancedStaticMeshComponent> CloudComp;
	UPROPERTY(Transient) TObjectPtr<UInstancedStaticMeshComponent> SparkComp;
	UPROPERTY(Transient) TObjectPtr<UInstancedStaticMeshComponent> GlowComp;
	/** Stones first, then the chips from FirstChip on. */
	UPROPERTY(Transient) TArray<TObjectPtr<UInstancedStaticMeshComponent>> StoneComps;
	int32 FirstChip = 0;
	TArray<FAegisPuff> Clouds;
	TArray<FSpark> Bits;
	TArray<FStone> Stones;
	TArray<FAegisGlow> Glows;
	TArray<FStreak> Streaks;
	TArray<FLamp> Lamps;
	bool bDrewGlows = false, bDrewSparks = false;
	FRandomStream Rng;
};
