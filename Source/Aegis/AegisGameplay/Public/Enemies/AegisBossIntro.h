// GDD §18.2 Boss intro · AAegisBossIntro: the first meeting with a boss. The camera leaves the player, closes in on the
// boss from below, the boss shows who rules here (montage beats, ground impact), the name card slides in, and the view
// goes back to the player before the fight starts. All enemies hold and the player cannot be hurt or act meanwhile.
// A second try of the same boss plays the short cut, which any key skips. Values: DA_Boss_* "Intro".

#pragma once

#include "CoreMinimal.h"
#include "Combat/AegisHoldSkip.h"
#include "GameFramework/Actor.h"
#include "AegisBossIntro.generated.h"

class UAegisBossComponent;
class UAegisBossData;
class UCameraComponent;
class USpotLightComponent;
class AAegisEnemyBase;
class AAegisPlayerCharacter;

UCLASS(NotPlaceable)
class AEGISGAMEPLAY_API AAegisBossIntro : public AActor
{
	GENERATED_BODY()

public:
	AAegisBossIntro();
	virtual void Tick(float DeltaSeconds) override;
	virtual void EndPlay(const EEndPlayReason::Type Reason) override;

	/** True when the player can be taken into the scene right now (on the feet, not in an execution, not downed). */
	static bool CanBegin(const UAegisBossComponent* Boss);
	static AAegisBossIntro* Begin(UAegisBossComponent* Boss);
	UFUNCTION(BlueprintPure, Category = "Aegis|Boss", meta = (WorldContext = "WorldContext")) static AAegisBossIntro* GetActive(const UObject* WorldContext);

	/** 0..1 cinema bars. */
	UFUNCTION(BlueprintPure, Category = "Aegis|Boss") float GetLetterbox() const;
	/** 0..1 name card; it slides in with this and fades with it. */
	UFUNCTION(BlueprintPure, Category = "Aegis|Boss") virtual float GetCardAlpha() const;
	UFUNCTION(BlueprintPure, Category = "Aegis|Boss") bool IsShort() const { return bShort; }
	UFUNCTION(BlueprintPure, Category = "Aegis|Boss") float GetElapsed() const { return Elapsed; }
	const UAegisBossData* GetData() const { return Data; }

protected:
	/** Everything is set (Boss, Player, Data, bShort): a scene of its own changes the times here. */
	virtual void OnBegin() {}
	virtual void UpdateCamera(float Dt);
	virtual void UpdateBeats();
	virtual void FaceBoss(float Dt);
	virtual void OnFinish() {}
	void SetHold(bool bHold);
	void UpdateDrop();
	float ImpactTime() const;
	void BeginReturn();
	void Finish();
	bool WantsSkip() const;

	UPROPERTY(VisibleAnywhere, Category = "Aegis") TObjectPtr<UCameraComponent> Camera;
	UPROPERTY(VisibleAnywhere, Category = "Aegis") TObjectPtr<USpotLightComponent> Key;
	UPROPERTY(Transient) TObjectPtr<const UAegisBossData> Data;
	TWeakObjectPtr<UAegisBossComponent> Boss;
	TWeakObjectPtr<AAegisEnemyBase> BossPawn;
	TWeakObjectPtr<AAegisPlayerCharacter> Player;

	float Length = 4.5f;
	float Elapsed = 0.f;
	FAegisHoldSkip SkipKey;
	float ReturnAt = -1.f;
	float CardAt = -1.f;
	float Trauma = 0.f;
	float CamDistance = -1.f;
	float BaseYaw = 0.f;
	/** Where the boss stands (his own spot): the drop ends here. */
	FVector Ground = FVector::ZeroVector;
	bool bDropping = false;
	int32 NextBeat = 0;
	bool bShort = false;
	bool bFinished = false;
};
