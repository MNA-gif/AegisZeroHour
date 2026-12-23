// GDD §4.9 Stealth · fuse box: hold E (1.5 s) to turn the area's lights off. Its light volumes go dark (enemy sight range
// 2500 -> 1200 cm, about -50 %, and slower detection, see DA_DetectionTuning) and its lights switch off. 1-2 nearby enemies
// that are not in Combat become Suspicious and walk to the box (a trap chance). Hold E again to turn the lights back on.

#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "Interaction/AegisInteractable.h"
#include "Data/AegisProgress.h"
#include "AegisFuseBox.generated.h"

class UStaticMeshComponent;
class AAegisLightVolume;
class AAegisEnemyBase;

DECLARE_DYNAMIC_MULTICAST_DELEGATE_OneParam(FAegisFuseBoxSignature, bool, bLightsOn);

UCLASS()
class AEGISGAMEPLAY_API AAegisFuseBox : public AActor, public IAegisInteractable, public IAegisProgress
{
	GENERATED_BODY()

public:
	virtual int32 GetProgressState() const override { return bLightsOn ? 0 : 1; }
	virtual void RestoreProgressState(int32 State) override { bRestoring = true; SetLightsOn(false); bRestoring = false; }

	AAegisFuseBox();

	/** Volumes this box darkens (their LightLevel goes to DA_DetectionTuning.FuseOffLightLevel). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Aegis|Fuse") TArray<TObjectPtr<AAegisLightVolume>> LightVolumes;
	/** Light actors switched off with it (every light component on them is hidden). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Aegis|Fuse") TArray<TObjectPtr<AActor>> Lights;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Aegis|Fuse") FText PromptLightsOff = NSLOCTEXT("Aegis", "FuseLightsOff", "Lights off");
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Aegis|Fuse") FText PromptLightsOn = NSLOCTEXT("Aegis", "FuseLightsOn", "Lights on");

	UFUNCTION(BlueprintPure, Category = "Aegis|Fuse") bool AreLightsOn() const { return bLightsOn; }
	/** Switches the lights (also used by tests); returns the enemies sent to check the box when turned off. */
	UFUNCTION(BlueprintCallable, Category = "Aegis|Fuse") TArray<AAegisEnemyBase*> SetLightsOn(bool bOn);
	UFUNCTION(BlueprintPure, Category = "Aegis|Fuse") TArray<AAegisEnemyBase*> GetLastCheckers() const;
	/** Where checkers walk to (in front of the box). */
	UFUNCTION(BlueprintPure, Category = "Aegis|Fuse") FVector GetCheckPoint() const;

	UPROPERTY(BlueprintAssignable, Category = "Aegis|Fuse") FAegisFuseBoxSignature OnSwitched;

	// IAegisInteractable
	virtual float GetInteractHoldTime(const AAegisPlayerCharacter* Player) const override;
	virtual FText GetInteractPrompt(const AAegisPlayerCharacter* Player) const override { return bLightsOn ? PromptLightsOff : PromptLightsOn; }
	virtual void Interact(AAegisPlayerCharacter* Player) override { SetLightsOn(!bLightsOn); }

protected:
	UPROPERTY(VisibleAnywhere, Category = "Aegis|Fuse") TObjectPtr<UStaticMeshComponent> Mesh;

private:
	bool bLightsOn = true;
	bool bRestoring = false;   // a reloaded level: nobody comes to look
	TMap<TWeakObjectPtr<AAegisLightVolume>, float> SavedLevels;
	TArray<TWeakObjectPtr<AAegisEnemyBase>> LastCheckers;
	FRandomStream Stream;
};
