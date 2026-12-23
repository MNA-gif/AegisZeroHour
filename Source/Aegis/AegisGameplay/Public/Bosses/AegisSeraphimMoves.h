// GDD §21.10 Final boss SERAPHIM · his attacks: the dive out of the sky, the wave of the charged sword, orbs of light from the palm,
// three cuts, a step through the light behind the player, and (phase 2) swords that rain from the sky. All of them use AAegisSeraphimRig.

#pragma once

#include "CoreMinimal.h"
#include "Bosses/AegisBossMove.h"
#include "AegisSeraphimMoves.generated.h"

class AAegisSeraphimRig;
class UAegisSeraphimData;
class UPointLightComponent;
class UStaticMeshComponent;

UCLASS(Abstract)
class AEGISGAMEPLAY_API AAegisSeraphMove : public AAegisBossMove
{
	GENERATED_BODY()

public:
	virtual void Abort() override;
	UFUNCTION(BlueprintPure, Category = "Aegis|Boss") int32 GetStage() const { return Stage; }

protected:
	const UAegisSeraphimData* D() const;
	AAegisSeraphimRig* Rig() const;
	/** Next part of the move; Since() counts from here. */
	void Next() { ++Stage; StageAt = Clock; }
	float Since() const { return Clock - StageAt; }
	void Finish(float Rest = 0.1f) { bBusy = false; SetLifeSpan(FMath::Max(0.05f, Rest)); }
	/** Blow around the player from At: true when it reached him. */
	bool Blast(const FVector& At, float Radius, float Damage, float Push, float Lift, float MaxFeet = 1.e6f);
	/** In front of him, in reach. */
	bool Cut(float Reach, float HalfAngle, float Damage, float Push);

	int32 Stage = 0;
	float StageAt = 0.f;
};

/** Up, a mark on the floor, then head first down on it with the blade ahead. He stands stuck in the floor afterwards: open. */
UCLASS()
class AEGISGAMEPLAY_API AAegisSeraphDive : public AAegisSeraphMove
{
	GENERATED_BODY()

public:
	virtual void Abort() override;

protected:
	virtual void Begin() override;
	virtual void Step(float Dt) override;

private:
	FAegisFloorMark Spot;
	FVector Goal = FVector::ZeroVector, Start = FVector::ZeroVector;
	void Impact();
};

/** The blade drinks light, then throws it as a crescent along the floor (phase 2: more of them). Jump over it. */
UCLASS()
class AEGISGAMEPLAY_API AAegisSeraphCharge : public AAegisSeraphMove
{
	GENERATED_BODY()

public:
	virtual void Abort() override;

protected:
	virtual void Begin() override;
	virtual void Step(float Dt) override;

private:
	int32 Thrown = 0;
	float NextMote = 0.f, NextThrow = 0.f;
	bool bCutStarted = false;
};

/** One flying crescent. */
UCLASS()
class AEGISGAMEPLAY_API AAegisSeraphCrescent : public AActor
{
	GENERATED_BODY()

public:
	AAegisSeraphCrescent();
	void Fire(AAegisSeraphimRig* InRig, const UAegisSeraphimData* InData, const FVector& From, const FVector& To, float InFloor, float InSpeed, float InDamage, float InRoll);
	virtual void Tick(float Dt) override;
	UFUNCTION(BlueprintPure, Category = "Aegis|Boss") bool HasHit() const { return bHit; }

private:
	UPROPERTY() TObjectPtr<UStaticMeshComponent> Mesh;
	UPROPERTY() TObjectPtr<UPointLightComponent> Light;
	UPROPERTY(Transient) TObjectPtr<UMaterialInstanceDynamic> Mat;
	UPROPERTY(Transient) TObjectPtr<const UAegisSeraphimData> D;
	TWeakObjectPtr<AAegisSeraphimRig> Rig;
	FVector Dir = FVector::ForwardVector;
	float FloorZ = 0.f, Speed = 1500.f, Damage = 25.f, Roll = 0.f, Age = 0.f, Run = 0.f, DropOver = 1.f, StartZ = 0.f, Dying = -1.f, NextSpark = 0.f;
	bool bHit = false;
};

/** The open palm: small hard orbs of light, one after another. */
UCLASS()
class AEGISGAMEPLAY_API AAegisSeraphPalm : public AAegisSeraphMove
{
	GENERATED_BODY()

public:
	virtual void Abort() override;
	virtual bool HoldsBoss() const override { return bBusy; }

protected:
	virtual void Begin() override;
	virtual void Step(float Dt) override;

private:
	FVector Palm() const;
	UPROPERTY(Transient) TObjectPtr<UStaticMeshComponent> Core;
	UPROPERTY(Transient) TObjectPtr<UStaticMeshComponent> Aura;
	UPROPERTY(Transient) TObjectPtr<UPointLightComponent> Light;
	int32 Shots = 0;
	float NextShot = 0.f, Kick = 0.f;
};

UCLASS()
class AEGISGAMEPLAY_API AAegisSeraphOrb : public AActor
{
	GENERATED_BODY()

public:
	AAegisSeraphOrb();
	void Fire(AAegisSeraphimRig* InRig, const UAegisSeraphimData* InData, const FVector& Velocity, float InDamage);
	virtual void Tick(float Dt) override;

private:
	void Burst(const FVector& Normal);
	UPROPERTY() TObjectPtr<UStaticMeshComponent> Core;
	UPROPERTY() TObjectPtr<UStaticMeshComponent> Aura;
	UPROPERTY() TObjectPtr<UPointLightComponent> Light;
	UPROPERTY(Transient) TObjectPtr<const UAegisSeraphimData> D;
	TWeakObjectPtr<AAegisSeraphimRig> Rig;
	FVector V = FVector::ZeroVector;
	float Damage = 8.f, Age = 0.f;
};

/** Two cuts and one from above; he comes down for it. */
UCLASS()
class AEGISGAMEPLAY_API AAegisSeraphCombo : public AAegisSeraphMove
{
	GENERATED_BODY()

public:
	virtual void Abort() override;

protected:
	virtual void Begin() override;
	virtual void Step(float Dt) override;
};

/** Gone in a burst of feathers, there again behind the player, one hard cut. */
UCLASS()
class AEGISGAMEPLAY_API AAegisSeraphBlink : public AAegisSeraphMove
{
	GENERATED_BODY()

public:
	virtual void Abort() override;

protected:
	virtual void Begin() override;
	virtual void Step(float Dt) override;

private:
	void Vanish();
	void Appear();
	int32 Left = 1;
	bool bAway = false;
};

/** Arms wide, high over the hall: swords of light appear in the air and fall on their marks, one after another. */
UCLASS()
class AEGISGAMEPLAY_API AAegisSeraphRain : public AAegisSeraphMove
{
	GENERATED_BODY()

public:
	virtual void Abort() override;
	UFUNCTION(BlueprintPure, Category = "Aegis|Boss") int32 GetFallen() const { return Fallen; }

protected:
	virtual void Begin() override;
	virtual void Step(float Dt) override;

private:
	struct FSword { FAegisFloorMark Spot; FVector At, Lean; float Born = 0.f, Fall = 0.f, Hit = -1.f; bool bMarked = false, bFalling = false; };
	void Draw();
	UPROPERTY(Transient) TObjectPtr<UInstancedStaticMeshComponent> Blades;
	TArray<FSword> Swords;
	float NextSword = 0.f;
	int32 Made = 0, Fallen = 0;
	bool bEnding = false;
};
