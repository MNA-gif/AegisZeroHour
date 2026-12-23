// GDD §2 glossary "Arena" (doors lock), GDD §14.3 AAegisArenaDirector · gray box arena door
// Closed = panel up and blocking, red light. Open = panel sunk into the floor, green light.

#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "Data/AegisProgress.h"
#include "AegisArenaDoor.generated.h"

class UStaticMeshComponent;
class UPointLightComponent;
class UMaterialInstanceDynamic;
class UAegisArenaData;

UCLASS()
class AEGISGAMEPLAY_API AAegisArenaDoor : public AActor, public IAegisProgress
{
	GENERATED_BODY()

public:
	virtual int32 GetProgressState() const override { return !bStateSet ? 0 : bTargetOpen ? 1 : 2; }
	virtual void RestoreProgressState(int32 State) override { SetOpen(State == 1, true); }

	AAegisArenaDoor();

	virtual void Tick(float DeltaSeconds) override;

	/** Called by the director at BeginPlay: look and timing from the arena data. */
	void InitDoor(const UAegisArenaData* InData);

	UFUNCTION(BlueprintCallable, Category = "Aegis|Arena") void SetOpen(bool bOpen, bool bInstant = false);
	UFUNCTION(BlueprintPure, Category = "Aegis|Arena") bool IsOpen() const { return bTargetOpen; }
	/** 0 = closed, 1 = fully open. */
	UFUNCTION(BlueprintPure, Category = "Aegis|Arena") float GetOpenAlpha() const { return OpenAlpha; }

	/** Open before the arena starts (entry door) or closed (exit door). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Aegis|Arena") bool bOpenAtStart = true;
	/** Seconds to open or close for a door that belongs to no arena (0 = at once). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Aegis|Arena") float OwnMoveTime = 0.f;

protected:
	virtual void BeginPlay() override;
	void ApplyAlpha();

	UPROPERTY(VisibleAnywhere, Category = "Aegis|Arena") TObjectPtr<USceneComponent> Root;
	UPROPERTY(VisibleAnywhere, Category = "Aegis|Arena") TObjectPtr<UStaticMeshComponent> Panel;
	UPROPERTY(VisibleAnywhere, Category = "Aegis|Arena") TObjectPtr<UPointLightComponent> Light;

private:
	UPROPERTY(Transient) TObjectPtr<const UAegisArenaData> Data;
	UPROPERTY(Transient) TObjectPtr<UMaterialInstanceDynamic> PanelMaterial;
	FVector ClosedLocation = FVector::ZeroVector;
	float PanelHeight = 0.f;
	float OpenAlpha = 1.f;
	bool bTargetOpen = true;
	bool bStateSet = false;
	bool bLayoutCached = false;
};
