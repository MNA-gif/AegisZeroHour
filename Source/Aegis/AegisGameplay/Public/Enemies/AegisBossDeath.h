// GDD §7.1 (Nebil 22.12.2026) Boss death scene · AAegisBossDeath: a boss with DeathLines does not die at zero health. He falls
// on his back, the camera goes down to him and he says his last words bleeding out; then the view returns to the player, who
// stands over him with the weapon on his head. The trigger (or DeathAimWait seconds) ends him. All enemies hold and the
// player cannot be hurt or act meanwhile. The jump key skips a line. Values: DA_Boss_* "Death Scene".

#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "AegisBossDeath.generated.h"

class UAegisBossComponent;
class UAegisBossData;
class UCameraComponent;
class USpotLightComponent;
class AAegisEnemyBase;
class AAegisPlayerCharacter;

UENUM(BlueprintType)
enum class EAegisBossDeathPhase : uint8 { Fall, Lines, Aim, Shot, Done };

UCLASS(NotPlaceable)
class AEGISGAMEPLAY_API AAegisBossDeath : public AActor
{
	GENERATED_BODY()

public:
	AAegisBossDeath();
	virtual void Tick(float DeltaSeconds) override;
	virtual void EndPlay(const EEndPlayReason::Type Reason) override;

	static AAegisBossDeath* Begin(UAegisBossComponent* Boss);
	UFUNCTION(BlueprintPure, Category = "Aegis|Boss", meta = (WorldContext = "WorldContext")) static AAegisBossDeath* GetActive(const UObject* WorldContext);

	/** 0..1 cinema bars. */
	UFUNCTION(BlueprintPure, Category = "Aegis|Boss") float GetLetterbox() const;
	UFUNCTION(BlueprintPure, Category = "Aegis|Boss") EAegisBossDeathPhase GetPhase() const { return Phase; }
	/** The line he is saying (-1 = none yet). */
	UFUNCTION(BlueprintPure, Category = "Aegis|Boss") int32 GetLineIndex() const { return Phase == EAegisBossDeathPhase::Fall ? -1 : LineIndex; }
	/** The weapon is on his head: the trigger works and the HUD shows the prompt. */
	UFUNCTION(BlueprintPure, Category = "Aegis|Boss") bool IsWaitingForShot() const;
	/** The player pulled the trigger (also for tests). Ignored until the weapon is on the head. */
	UFUNCTION(BlueprintCallable, Category = "Aegis|Boss") void FirePressed();
	const UAegisBossData* GetData() const { return Data; }

private:
	void SetPhase(EAegisBossDeathPhase To);
	void SetHold(bool bHold);
	void StartLine(int32 Index);
	void StartAim();
	void Shoot();
	void Finish();
	void UpdateCamera(float Dt);
	void UpdateAim(float Dt);
	bool WantsSkip() const;
	FVector HeadLocation() const;
	/** Flat direction from his head to his feet. */
	FVector FeetDirection() const;
	/** Turns him so that he falls on solid floor (not over the edge of the pier), as near to facing the player as possible. */
	float FindFallYaw(float Wanted) const;
	bool FindStandSpot(FVector& Out) const;

	UPROPERTY(VisibleAnywhere, Category = "Aegis") TObjectPtr<UCameraComponent> Camera;
	UPROPERTY(VisibleAnywhere, Category = "Aegis") TObjectPtr<USpotLightComponent> Key;
	UPROPERTY(Transient) TObjectPtr<const UAegisBossData> Data;
	TWeakObjectPtr<UAegisBossComponent> Boss;
	TWeakObjectPtr<AAegisEnemyBase> BossPawn;
	TWeakObjectPtr<AAegisPlayerCharacter> Player;

	EAegisBossDeathPhase Phase = EAegisBossDeathPhase::Fall;
	float Elapsed = 0.f;
	float PhaseTime = 0.f;
	int32 LineIndex = 0;
	float LineTime = 0.f;
	float LineLength = 0.f;
	bool bSaid = false;
	float FallYaw = 0.f;
	FRotator AimFrom = FRotator::ZeroRotator;
	bool bFinished = false;
};
