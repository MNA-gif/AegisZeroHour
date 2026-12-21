// GDD §4.12 stash: a hidden cache with whole Nano-Alloy or Bio-Polymer units (most on the Shadow route, GDD §4.9).
// Hold E (IAegisInteractable) to open it once. Gray box: a coloured cube (blue Nano, green Bio, dark when open).

#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "Interaction/AegisInteractable.h"
#include "Data/AegisEconomyTuning.h"
#include "AegisStash.generated.h"

class UStaticMeshComponent;
class UPointLightComponent;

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
	/** True while the glow overlay and light are on (tests). */
	UFUNCTION(BlueprintPure, Category = "Aegis|Stash") bool IsGlowing() const;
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

	UPROPERTY(VisibleAnywhere, Category = "Aegis|Stash") TObjectPtr<UStaticMeshComponent> Mesh;
	UPROPERTY(VisibleAnywhere, Category = "Aegis|Stash") TObjectPtr<UPointLightComponent> Light;

private:
	bool bOpened = false;
};
