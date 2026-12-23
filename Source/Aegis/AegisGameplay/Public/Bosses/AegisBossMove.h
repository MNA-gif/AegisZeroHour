// GDD §21.8 Boss signatures · AAegisBossMove: one signature attack of a boss while it runs (what only this boss can do).
// UAegisBossComponent spawns it (FAegisBossAttack::MoveClass) and waits while IsBusy(). The actor may live on after that: a container on the
// ground, a burning floor, ice that melts. Looks and numbers: UAegisBossMoveData (DA_Moves_*), body language: UAegisLocomotionAnim moves.

#pragma once

#include "CoreMinimal.h"
#include "Data/AegisBossData.h"
#include "Engine/DataAsset.h"
#include "GameFramework/Actor.h"
#include "GameplayTagContainer.h"
#include "AegisBossMove.generated.h"

class AAegisEnemyBase;
class AAegisPlayerCharacter;
class AAegisPuffFX;
class UAegisBossComponent;
class UAegisPuffData;
class UDecalComponent;
class UInstancedStaticMeshComponent;
class UMaterialInstanceDynamic;
class UMaterialInterface;
class USoundBase;
class UStaticMesh;

UCLASS(Abstract, BlueprintType)
class AEGISGAMEPLAY_API UAegisBossMoveData : public UPrimaryDataAsset
{
	GENERATED_BODY()

public:
	/** Clouds, sparks and chunks of this boss (ice for Frost). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Look") TObjectPtr<UAegisPuffData> Puffs;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Look") TObjectPtr<class UAegisSlamFXSettings> SlamFX;
	/** Glowing ring on the floor (Color, Glow, Progress, Blink). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Look") TObjectPtr<UMaterialInterface> MarkMaterial;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Look") float MarkGlow = 6.f;
};

/** A ring on the floor that fills up until the strike. */
USTRUCT()
struct FAegisFloorMark
{
	GENERATED_BODY()
	UPROPERTY() TObjectPtr<UDecalComponent> Decal;
	UPROPERTY() TObjectPtr<UMaterialInstanceDynamic> Mat;
	void Set(float Progress, bool bBlink = false) const;
	void MoveTo(const FVector& At) const;
	void Hide();
};

/** Chain links between two points (drawn with one instanced mesh, hangs through a little). */
UCLASS()
class AEGISGAMEPLAY_API UAegisChainComponent : public USceneComponent
{
	GENERATED_BODY()

public:
	void Setup(UStaticMesh* Link, UMaterialInterface* Material, float InLength, float InScale = 1.f);
	/** What hangs at the far end; lies along +x from its eye. */
	void SetTip(UStaticMesh* Mesh);
	/** Draws the chain; Sag in cm at the middle, Wave = side swing. */
	void Draw(const FVector& From, const FVector& To, float Sag = 0.f, float Wave = 0.f);
	void Clear();
	int32 GetLinkCount() const { return Shown; }

private:
	UPROPERTY(Transient) TObjectPtr<UInstancedStaticMeshComponent> Links;
	UPROPERTY(Transient) TObjectPtr<UStaticMeshComponent> Tip;
	float Length = 9.f, Scale = 1.f;
	int32 Shown = 0;
};

UCLASS(Abstract, NotPlaceable)
class AEGISGAMEPLAY_API AAegisBossMove : public AActor
{
	GENERATED_BODY()

public:
	AAegisBossMove();
	virtual void Tick(float DeltaSeconds) override;
	void Init(UAegisBossComponent* InBoss, const FAegisBossAttack& InAttack);

	/** The boss is still occupied with it. */
	UFUNCTION(BlueprintPure, Category = "Aegis|Boss") bool IsBusy() const { return bBusy; }
	/** He stands where he is while it runs. */
	virtual bool HoldsBoss() const { return bBusy; }
	/** The boss dies, changes his phase or is taken out of it. */
	virtual void Abort();
	/** What reached the player (counts also when they cannot be hurt: tests). */
	UFUNCTION(BlueprintPure, Category = "Aegis|Boss") int32 GetHits() const { return Hits; }
	UFUNCTION(BlueprintPure, Category = "Aegis|Boss") float GetMoveTime() const { return Clock; }

protected:
	virtual void Begin() {}
	virtual void Step(float Dt) {}

	AAegisEnemyBase* Boss() const { return BossPawn.Get(); }
	UAegisBossComponent* BossComp() const { return Comp.Get(); }
	AAegisPlayerCharacter* Player() const;
	AAegisPuffFX* Puffs() const;
	/** One blow on the player: damage of the current phase, push, count. */
	bool Hurt(float Damage, const FVector& Launch, const FGameplayTag& Type);
	bool Body(FName Move, float Time = 0.f) const;
	void Shake(const FVector& At, float Degrees, float Reach = 3500.f) const;
	void Sound(USoundBase* S, const FVector& At, float Volume = 1.f, float Pitch = 1.f) const;
	/** The floor under (or a little over) a point. */
	FVector Floor(const FVector& At, float Up = 250.f, float Down = 1500.f) const;
	FAegisFloorMark Mark(const FVector& At, float Radius, const FLinearColor& Color, UMaterialInterface* Other = nullptr);
	void Face(const FVector& At, float Dt, float DegreesPerSecond = 240.f) const;
	/** Drives him along the floor (his own AI waits). */
	void Drive(const FVector& Velocity) const;
	/** Feet of the player over a floor height. */
	float FeetOver(float FloorZ) const;
	static bool Passed(float Before, float Now, float At) { return Before < At && Now >= At; }

	UPROPERTY(Transient) TObjectPtr<const UAegisBossMoveData> BaseData;
	FAegisBossAttack Attack;
	TWeakObjectPtr<AAegisEnemyBase> BossPawn;
	TWeakObjectPtr<UAegisBossComponent> Comp;
	float Clock = 0.f, Last = 0.f;
	int32 Hits = 0;
	bool bBusy = true, bReady = false;
};
