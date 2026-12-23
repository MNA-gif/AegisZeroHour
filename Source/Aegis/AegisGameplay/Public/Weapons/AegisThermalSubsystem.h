// GDD §6.2 Kodiak thermal mod / §21.12: while the player aims with it the camera shows a real heat picture: the world cold and blue,
// enemies glowing by shape, also behind walls and dust (custom depth + M_ThermalView, set in DA_ShotFX).

#pragma once

#include "CoreMinimal.h"
#include "Subsystems/WorldSubsystem.h"
#include "AegisThermalSubsystem.generated.h"

class AAegisEnemyBase;
class UCameraComponent;
class UMaterialInstanceDynamic;

UCLASS()
class AEGISGAMEPLAY_API UAegisThermalSubsystem : public UTickableWorldSubsystem
{
	GENERATED_BODY()

public:
	virtual void Tick(float DeltaTime) override;
	virtual TStatId GetStatId() const override;
	virtual bool DoesSupportWorldType(const EWorldType::Type WorldType) const override;

	UFUNCTION(BlueprintPure, Category = "Aegis|Thermal") float GetAmount() const { return Amount; }
	UFUNCTION(BlueprintPure, Category = "Aegis|Thermal") int32 GetWarmBodies() const { return Warm.Num(); }
	UFUNCTION(BlueprintPure, Category = "Aegis|Thermal", meta = (WorldContext = "WorldContext")) static UAegisThermalSubsystem* GetThermal(const UObject* WorldContext);

private:
	void SetWarm(AAegisEnemyBase* Enemy, bool bOn);

	UPROPERTY(Transient) TObjectPtr<UMaterialInstanceDynamic> View;
	TWeakObjectPtr<UCameraComponent> Camera;
	TSet<TWeakObjectPtr<AAegisEnemyBase>> Warm;
	float Amount = 0.f;
};
