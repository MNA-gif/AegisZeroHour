// GDD §11 Visual direction (§7.1 burning port) · AAegisFireFX: a burning fire - flame cards, a smoke column, embers and a
// flickering light (Not in GDD, Karahan 21.12.2026). Look values come from UAegisFireData.

#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "AegisFireFX.generated.h"

class UAegisFireData;
class UMaterialBillboardComponent;
class UInstancedStaticMeshComponent;
class UPointLightComponent;
class UMaterialInstanceDynamic;

UCLASS()
class AEGISGAMEPLAY_API AAegisFireFX : public AActor
{
	GENERATED_BODY()

public:
	AAegisFireFX();

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Aegis|Fire") TObjectPtr<UAegisFireData> Data;
	/** Size of this fire (1 = a barrel fire). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Aegis|Fire", meta = (ClampMin = "0.1")) float Scale = 1.f;
	/** Spread of a wide fire (fuel on water), cm; 0 = one tight fire. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Aegis|Fire", meta = (ClampMin = "0", Units = "cm")) float Radius = 0.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Aegis|Fire") bool bSmoke = true;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Aegis|Fire") int32 Seed = 0;

	/** This fire dies down and removes itself after Seconds (GDD §18.5: what is left of a barrel). */
	UFUNCTION(BlueprintCallable, Category = "Aegis|Fire") void BurnOut(float Seconds);
	UFUNCTION(BlueprintPure, Category = "Aegis|Fire") int32 GetFlameCount() const { return Flames.Num(); }
	UFUNCTION(BlueprintPure, Category = "Aegis|Fire") int32 GetEmberCount() const;
	UFUNCTION(BlueprintPure, Category = "Aegis|Fire") UPointLightComponent* GetLight() const { return Light; }

	virtual void OnConstruction(const FTransform& Transform) override;
	virtual void BeginPlay() override;
	virtual void Tick(float DeltaSeconds) override;

private:
	void Build();
	void UpdateEmbers(float DeltaSeconds);

	UPROPERTY(VisibleAnywhere, Category = "Aegis|Fire") TObjectPtr<USceneComponent> Root;
	UPROPERTY(VisibleAnywhere, Category = "Aegis|Fire") TObjectPtr<UPointLightComponent> Light;
	UPROPERTY(VisibleAnywhere, Category = "Aegis|Fire") TObjectPtr<UInstancedStaticMeshComponent> Embers;
	UPROPERTY(Transient) TArray<TObjectPtr<UMaterialBillboardComponent>> Flames;
	UPROPERTY(Transient) TArray<TObjectPtr<UMaterialInstanceDynamic>> FlameMaterials;

	struct FEmber
	{
		FVector P;
		FVector V;
		float Age;
		float Life;
	};
	TArray<FEmber> EmberState;
	FRandomStream Rng;
	float Time = 0.f;
	float FlickerSeed = 0.f;
	TArray<float> CardIntensity;
	float BurnFor = 0.f;   // 0 = burns for ever
	float BurnAge = 0.f;
};
