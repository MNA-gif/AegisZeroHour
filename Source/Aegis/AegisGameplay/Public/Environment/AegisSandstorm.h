// GDD §7.3 dış kazı · AAegisSandstorm: every 90 seconds the wind brings the desert: 20 seconds of 10 m sight. Gunners on the scaffolds
// go blind, but Sand Hunters come out of the sand. The clock only runs while the player is in the area.

#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "AegisSandstorm.generated.h"

class AAegisEnemyBase;
class AExponentialHeightFog;
class ADirectionalLight;
class UAegisTempleData;
class UAudioComponent;
class UBoxComponent;

UENUM(BlueprintType)
enum class EAegisStormState : uint8
{
	Calm,
	Warning,   // the wall of sand comes closer
	Storm
};

UCLASS()
class AEGISGAMEPLAY_API AAegisSandstorm : public AActor
{
	GENERATED_BODY()

public:
	AAegisSandstorm();
	virtual void Tick(float DeltaSeconds) override;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Aegis|Storm") TObjectPtr<UAegisTempleData> Data;
	/** Where it blows. */
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Aegis|Storm") TObjectPtr<UBoxComponent> Area;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Aegis|Storm") TObjectPtr<AExponentialHeightFog> Fog;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Aegis|Storm") TObjectPtr<ADirectionalLight> Sun;

	UFUNCTION(BlueprintPure, Category = "Aegis|Storm") EAegisStormState GetState() const { return State; }
	/** 0 = clear, 1 = in the middle of it. */
	UFUNCTION(BlueprintPure, Category = "Aegis|Storm") float GetStrength() const { return Strength; }
	UFUNCTION(BlueprintPure, Category = "Aegis|Storm") float GetTimeLeft() const { return Left; }
	UFUNCTION(BlueprintPure, Category = "Aegis|Storm") int32 GetStorms() const { return Storms; }
	UFUNCTION(BlueprintPure, Category = "Aegis|Storm") int32 GetHuntersSent() const { return HuntersSent; }
	/** Goes on to the next state now (tests, story). */
	UFUNCTION(BlueprintCallable, Category = "Aegis|Storm") void SkipToNext() { Left = 0.f; bForced = true; }

	/** How far anybody can see from here: the storm's sight, or a very large number. */
	static float GetSightLimit(const UWorld* World, const FVector& At);

protected:
	virtual void BeginPlay() override;
	virtual void EndPlay(const EEndPlayReason::Type Reason) override;

private:
	void Enter(EAegisStormState NewState);
	void SendHunter(const FVector& PlayerAt);

	EAegisStormState State = EAegisStormState::Calm;
	float Left = 0.f;
	float Strength = 0.f;
	float NextHunter = 0.f;
	float Outside = 0.f;
	int32 HuntersLeft = 0;
	int32 HuntersSent = 0;
	int32 Storms = 0;
	bool bForced = false;
	float BaseDensity = 0.f, BaseSun = 0.f, BaseStart = 0.f;
	FLinearColor BaseColor = FLinearColor::Black;
	TArray<TWeakObjectPtr<AAegisEnemyBase>> Hunters;
	UPROPERTY(Transient) TObjectPtr<UAudioComponent> Wind;
};
