// GDD §19.2 Attack glint (Karahan 22.12.2026): the only warning on an enemy's body before its attack is a small yellow lens
// flare at the weapon or the striking hand. The model itself never changes colour for a hit or an attack.

#pragma once

#include "CoreMinimal.h"
#include "Components/MaterialBillboardComponent.h"
#include "AegisAttackGlintComponent.generated.h"

class UMaterialInstanceDynamic;
class UMaterialInterface;
class USkeletalMeshComponent;

UCLASS()
class AEGISGAMEPLAY_API UAegisAttackGlintComponent : public UMaterialBillboardComponent
{
	GENERATED_BODY()

public:
	UAegisAttackGlintComponent();

	/** One flash of Seconds at a bone or socket of the mesh (Size = full width of the flare, cm). */
	void Flash(USkeletalMeshComponent* Mesh, FName Socket, UMaterialInterface* Material, const FLinearColor& Color, float InSize, float InSeconds);
	void Cancel();

	virtual void TickComponent(float DeltaTime, ELevelTick TickType, FActorComponentTickFunction* ThisTickFunction) override;

	UFUNCTION(BlueprintPure, Category = "Aegis|Enemy") bool IsFlashing() const { return Seconds > 0.f; }
	UFUNCTION(BlueprintPure, Category = "Aegis|Enemy") int32 GetFlashCount() const { return Flashes; }

private:
	void Apply(float Alpha);

	UPROPERTY(Transient) TObjectPtr<UMaterialInstanceDynamic> Dynamic;
	float Size = 40.f;
	float Seconds = 0.f;
	float Age = 0.f;
	int32 Flashes = 0;
};
