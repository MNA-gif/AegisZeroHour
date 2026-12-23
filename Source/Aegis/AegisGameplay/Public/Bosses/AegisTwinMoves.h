// GDD §21.8 Kastor and Polluks · the bond: lightning runs between them a hand's breadth over the floor and sweeps the room while they circle
// the player (AAegisTwinChain; jump over it). When one of them falls, the other one pulls his weapon to himself and fights with both
// (AAegisTwinTake, UAegisBossComponent::Inherit). UAegisArcComponent draws the lightning.

#pragma once

#include "CoreMinimal.h"
#include "Bosses/AegisBossMove.h"
#include "AegisTwinMoves.generated.h"

class UAudioComponent;
class UPointLightComponent;

UCLASS(BlueprintType)
class AEGISGAMEPLAY_API UAegisTwinMoveData : public UAegisBossMoveData
{
	GENERATED_BODY()

public:
	/** Cylinder, 100 cm high and wide, pivot in the middle. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Arc") TObjectPtr<UStaticMesh> ArcMesh;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Arc") TObjectPtr<UMaterialInterface> ArcMaterial;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Arc") FLinearColor ArcColor = FLinearColor(0.35f, 0.7f, 1.f);
	/** Height of the lightning over the floor; feet higher than Clear are safe. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Arc", meta = (Units = "cm")) float ArcHeight = 34.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Arc", meta = (Units = "cm")) float Clear = 40.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Arc", meta = (Units = "s")) float SweepSeconds = 6.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Arc", meta = (Units = "cm")) float OrbitRadius = 620.f;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Sound") TObjectPtr<USoundBase> ChargeSound;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Sound") TObjectPtr<USoundBase> ArcLoop;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Sound") TObjectPtr<USoundBase> ZapSound;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Sound") TObjectPtr<USoundBase> TakeSound;
};

/** Jagged lightning through a row of points, new shape twenty times a second, with side branches. */
UCLASS()
class AEGISGAMEPLAY_API UAegisArcComponent : public USceneComponent
{
	GENERATED_BODY()

public:
	void Setup(UStaticMesh* Cylinder, UMaterialInterface* Material, const FLinearColor& Color, float Glow = 13.f);
	void Draw(const TArray<FVector>& Path, float Width, float Jitter, float Dt, int32 Strands = 2);
	void Clear();

private:
	UPROPERTY(Transient) TObjectPtr<UInstancedStaticMeshComponent> Bolts;
	float Next = 0.f;
};

UCLASS()
class AEGISGAMEPLAY_API AAegisTwinChain : public AAegisBossMove
{
	GENERATED_BODY()

public:
	virtual void Abort() override;
	UFUNCTION(BlueprintPure, Category = "Aegis|Boss") bool IsLive() const { return bLive; }

protected:
	virtual void Begin() override;
	virtual void Step(float Dt) override;

private:
	const UAegisTwinMoveData* D() const { return Cast<UAegisTwinMoveData>(BaseData); }
	void Circle(AAegisEnemyBase* E, float Side, float Dt);
	void End();
	UPROPERTY() TObjectPtr<UAegisArcComponent> Arc;
	UPROPERTY() TObjectPtr<UAudioComponent> Hum;
	UPROPERTY() TArray<TObjectPtr<UPointLightComponent>> Lights;
	TWeakObjectPtr<AAegisEnemyBase> Other;
	float Orbit = 0.f, Turn = 1.f, NextZap = 0.f, Width = 0.f;
	bool bLive = false, bDone = false;
};

/** The survivor takes the fallen one's weapon. */
UCLASS()
class AEGISGAMEPLAY_API AAegisTwinTake : public AAegisBossMove
{
	GENERATED_BODY()

public:
	virtual void Abort() override;

protected:
	virtual void Begin() override;
	virtual void Step(float Dt) override;

private:
	const UAegisTwinMoveData* D() const { return Cast<UAegisTwinMoveData>(BaseData); }
	UPROPERTY() TObjectPtr<UAegisArcComponent> Arc;
	UPROPERTY() TObjectPtr<UStaticMeshComponent> Weapon;
	FVector From = FVector::ZeroVector;
	FQuat FromQ = FQuat::Identity;
	bool bTaken = false;
};
