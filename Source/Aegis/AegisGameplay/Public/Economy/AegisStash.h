// GDD §4.12 stash: a hidden cache with whole Nano-Alloy or Bio-Polymer units (most on the Shadow route, GDD §4.9).
// Hold E (IAegisInteractable) to open it once. The case (DA_EconomyTuning.StashMesh) has LED strips in
// the resource colour (blue Nano, green Bio) that flicker out when it is taken. Without a mesh: a coloured cube.

#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "Interaction/AegisInteractable.h"
#include "Data/AegisEconomyTuning.h"
#include "AegisStash.generated.h"

class UStaticMeshComponent;
class UPointLightComponent;
class UMaterialInstanceDynamic;

UCLASS()
class AEGISGAMEPLAY_API AAegisStash : public AActor, public IAegisInteractable
{
	GENERATED_BODY()

public:
	AAegisStash();

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Aegis|Stash") EAegisResourceType Resource = EAegisResourceType::NanoAlloy;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Aegis|Stash", meta = (ClampMin = "1")) int32 Units = 1;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Aegis|Stash") EAegisStashRoute Route = EAegisStashRoute::Shadow;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Aegis|Stash") FText PromptOpen = NSLOCTEXT("Aegis", "StashOpen", "Open stash");

	UFUNCTION(BlueprintPure, Category = "Aegis|Stash") bool IsOpened() const { return bOpened; }
	/** True while the LEDs, glow overlay or light belong to a full stash (tests). */
	UFUNCTION(BlueprintPure, Category = "Aegis|Stash") bool IsGlowing() const;
	/** Brightness of the LED strips now: 1 = full stash, 0 = taken (or no LEDs on the mesh). */
	UFUNCTION(BlueprintPure, Category = "Aegis|Stash") float GetLedLevel() const { return Leds ? LedLevel : 0.f; }
	/** Gives the units to UAegisEconomySubsystem (also used by tests). */
	UFUNCTION(BlueprintCallable, Category = "Aegis|Stash") bool Open();
	/** Change what a spawned stash holds (boss drops, tests); also updates its colour. */
	UFUNCTION(BlueprintCallable, Category = "Aegis|Stash") void SetContents(EAegisResourceType InResource, int32 InUnits);

	// IAegisInteractable
	virtual bool CanInteract(const AAegisPlayerCharacter* Player) const override { return !bOpened; }
	virtual float GetInteractHoldTime(const AAegisPlayerCharacter* Player) const override;
	virtual FText GetInteractPrompt(const AAegisPlayerCharacter* Player) const override { return PromptOpen; }
	virtual void Interact(AAegisPlayerCharacter* Player) override { Open(); }

protected:
	virtual void BeginPlay() override;
	virtual void OnConstruction(const FTransform& Transform) override;
	void UpdateLook();
	void SetLedLevel(float Level);
	void TickLedsOff();

	UPROPERTY(VisibleAnywhere, Category = "Aegis|Stash") TObjectPtr<UStaticMeshComponent> Mesh;
	UPROPERTY(VisibleAnywhere, Category = "Aegis|Stash") TObjectPtr<UPointLightComponent> Light;

private:
	UPROPERTY(Transient) TObjectPtr<UMaterialInstanceDynamic> Leds;
	FTimerHandle LedTimer;
	double LedOffStart = 0.0;
	float LedLevel = 0.f;
	bool bOpened = false;
};
