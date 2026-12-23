// GDD §7.0 Telsiz / §7.1-7.2 brifingler · AAegisStoryTrigger: walk into the box and a short radio or spoken exchange plays
// as subtitles (GDD §7.0: briefings are playable, the player keeps walking). Lines play in order, each after its delay;
// the trigger can wait for an enemy (a boss) to be dead first. Plays once.

#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "Data/AegisProgress.h"
#include "AegisStoryTrigger.generated.h"

class UBoxComponent;
class AAegisEnemyBase;
class USoundBase;

USTRUCT(BlueprintType)
struct FAegisStoryLine
{
	GENERATED_BODY()
	/** Kaelen, Vural, Emre, Valkyrie, Malik ... (the HUD shows the speaker). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite) FName Speaker;
	UPROPERTY(EditAnywhere, BlueprintReadWrite) FText Text;
	/** Silence before this line (GDD §7.2: Vural's 1.5 s pause). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, meta = (Units = "s")) float Delay = 0.4f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, meta = (Units = "s")) float Duration = 3.5f;
	/** Optional voice / radio sound played with the line. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite) TObjectPtr<USoundBase> Sound;
};

UCLASS()
class AEGISGAMEPLAY_API AAegisStoryTrigger : public AActor, public IAegisProgress
{
	GENERATED_BODY()

public:
	virtual int32 GetProgressState() const override { return bStarted ? 1 : 0; }
	virtual void RestoreProgressState(int32 State) override { bStarted = true; Next = Lines.Num(); SetActorTickEnabled(false); }

	AAegisStoryTrigger();
	virtual void Tick(float DeltaSeconds) override;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Aegis|Story") TObjectPtr<UBoxComponent> Trigger;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Aegis|Story") TArray<FAegisStoryLine> Lines;
	/** Play only after this enemy is dead (e.g. the chapter boss). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Aegis|Story") TObjectPtr<AAegisEnemyBase> WaitForDead;
	/** Play at the start of the level instead of on overlap. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Aegis|Story") bool bPlayOnStart = false;

	/** Starts the lines now (tests). */
	UFUNCTION(BlueprintCallable, Category = "Aegis|Story") void Play();
	UFUNCTION(BlueprintPure, Category = "Aegis|Story") bool HasStarted() const { return bStarted; }
	UFUNCTION(BlueprintPure, Category = "Aegis|Story") bool IsFinished() const { return bStarted && Next >= Lines.Num(); }
	UFUNCTION(BlueprintPure, Category = "Aegis|Story") int32 GetLinesSaid() const { return Next; }

protected:
	virtual void BeginPlay() override;

private:
	bool bStarted = false;
	bool bPlayerInside = false;
	int32 Next = 0;
	double NextAt = 0.0;
};
