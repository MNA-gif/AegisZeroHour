// GDD §21.8 Warden Frost · his two signatures: a wall of cold that freezes the player (AAegisFrostWave) and ice spikes that run
// through the floor (AAegisFrostSpikes). The ice itself: UAegisIceField, crystals that shoot up, stand and sink again.

#pragma once

#include "CoreMinimal.h"
#include "Bosses/AegisBossMove.h"
#include "AegisFrostMoves.generated.h"

UCLASS(BlueprintType)
class AEGISGAMEPLAY_API UAegisFrostMoveData : public UAegisBossMoveData
{
	GENERATED_BODY()

public:
	/** Crystals, pivot at the foot, about 100 cm tall. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Ice") TArray<TObjectPtr<UStaticMesh>> Crystals;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Ice") TObjectPtr<UMaterialInterface> CrystalMaterial;
	/** Crack in the floor along X of the decal (Progress = how far it has run). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Ice") TObjectPtr<UMaterialInterface> CrackMaterial;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Ice") FLinearColor MistColor = FLinearColor(0.66f, 0.82f, 0.95f);

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Wave") float WaveHalfAngle = 34.f;
	/** The wall can be jumped over by feet higher than this (double jump). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Wave", meta = (Units = "cm")) float WaveHeight = 105.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Spikes") float SpikeFan = 17.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Spikes", meta = (Units = "cm")) float SpikeHeight = 230.f;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Sound") TObjectPtr<USoundBase> ChargeSound;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Sound") TObjectPtr<USoundBase> WaveSound;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Sound") TObjectPtr<USoundBase> SpikeSound;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Sound") TObjectPtr<USoundBase> SlamSound;
};

/** Crystals of ice on the floor. */
UCLASS()
class AEGISGAMEPLAY_API UAegisIceField : public USceneComponent
{
	GENERATED_BODY()

public:
	void Setup(const TArray<TObjectPtr<UStaticMesh>>& Meshes, UMaterialInterface* Material);
	/** Height in cm; Lean = tilt of the tip. */
	void Add(const FVector& At, float Height, float Width, const FVector& Lean, float Hold);
	void Update(float Dt);
	/** Everything sinks now. */
	void Melt() { for (FCrystal& C : Crystals) { C.Hold = FMath::Min(C.Hold, C.Age); } }
	int32 Num() const { return Crystals.Num(); }

private:
	struct FCrystal { FVector At; FQuat Q; float Height, Width, Hold, Age; int32 Mesh, Slot; };
	TArray<FCrystal> Crystals;
	UPROPERTY(Transient) TArray<TObjectPtr<UInstancedStaticMeshComponent>> Comps;
};

/** A wall of cold rolls over the floor in a wide arc. Who is caught is frozen; a double jump goes over it, a dash gets out of its side. */
UCLASS()
class AEGISGAMEPLAY_API AAegisFrostWave : public AAegisBossMove
{
	GENERATED_BODY()

public:
	virtual void Abort() override;
	virtual bool HoldsBoss() const override { return bBusy; }
	UFUNCTION(BlueprintPure, Category = "Aegis|Boss") float GetFront() const { return Front; }
	UFUNCTION(BlueprintPure, Category = "Aegis|Boss") bool HasFrozen() const { return bFroze; }

protected:
	virtual void Begin() override;
	virtual void Step(float Dt) override;

private:
	const UAegisFrostMoveData* D() const { return Cast<UAegisFrostMoveData>(BaseData); }
	UPROPERTY() TObjectPtr<UAegisIceField> Ice;
	FVector Origin = FVector::ZeroVector, Dir = FVector::ForwardVector;
	float Front = 0.f, NextRow = 0.f;
	bool bGo = false, bFroze = false, bPassed = false;
};

/** Cracks run out from his fist, then spikes shoot up along them. */
UCLASS()
class AEGISGAMEPLAY_API AAegisFrostSpikes : public AAegisBossMove
{
	GENERATED_BODY()

public:
	virtual void Abort() override;

protected:
	virtual void Begin() override;
	virtual void Step(float Dt) override;

private:
	const UAegisFrostMoveData* D() const { return Cast<UAegisFrostMoveData>(BaseData); }
	UPROPERTY() TObjectPtr<UAegisIceField> Ice;
	UPROPERTY() TArray<FAegisFloorMark> Cracks;
	TArray<FVector> Dirs;
	FVector Origin = FVector::ZeroVector;
	float Run = 0.f, NextRow = 0.f;
	int32 Side = 0;
	bool bGo = false, bHit = false;
};
