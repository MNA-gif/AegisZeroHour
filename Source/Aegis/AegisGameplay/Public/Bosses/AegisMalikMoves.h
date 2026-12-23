// GDD §21.8 Malik · the harbour fights for him: the crane over the pier drops containers on the player (AAegisMalikContainer), and he swings
// a fuel barrel on his chain and throws it, the pier burns (AAegisMalikBarrel). AAegisPortCrane is the crane that stands in the level.

#pragma once

#include "CoreMinimal.h"
#include "Bosses/AegisBossMove.h"
#include "AegisMalikMoves.generated.h"

class AAegisExplosiveBarrel;
class AAegisFireFX;
class UAudioComponent;
class USpotLightComponent;

UCLASS(BlueprintType)
class AEGISGAMEPLAY_API UAegisMalikMoveData : public UAegisBossMoveData
{
	GENERATED_BODY()

public:
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Container") TArray<TObjectPtr<UStaticMesh>> Containers;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Container") TArray<TObjectPtr<UMaterialInterface>> Paints;
	/** The frame that holds the container by its corners. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Container") TObjectPtr<UStaticMesh> Spreader;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Container") TObjectPtr<UStaticMesh> Cable;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Container") TObjectPtr<UMaterialInterface> CableMaterial;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Container", meta = (Units = "cm")) float HangHeight = 1150.f;
	/** How fast the crane follows the player before it lets go. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Container") float FollowSpeed = 560.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Container", meta = (Units = "s")) float LockSeconds = 0.55f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Container", meta = (Units = "s")) float StaySeconds = 7.f;
	/** Under his own container: he takes this much and is open. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Container") float SelfDamage = 220.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Container") float SelfWeak = 4.f;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Barrel") TObjectPtr<UStaticMesh> ChainLink;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Barrel") TObjectPtr<UMaterialInterface> ChainMaterial;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Barrel", meta = (Units = "cm")) float LinkLength = 11.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Barrel") TObjectPtr<class UAegisFireData> Fire;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Barrel", meta = (Units = "s")) float FireSeconds = 5.5f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Barrel") float FireDamage = 7.f;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Sound") TObjectPtr<USoundBase> CraneSound;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Sound") TObjectPtr<USoundBase> ReleaseSound;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Sound") TObjectPtr<USoundBase> CrashSound;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Sound") TObjectPtr<USoundBase> ChainSound;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Sound") TObjectPtr<USoundBase> SwingSound;
};

/** The gantry crane: the bridge runs along X on its rails, the trolley along the bridge (Y). Origin on the floor in the middle. */
UCLASS()
class AEGISGAMEPLAY_API AAegisPortCrane : public AActor
{
	GENERATED_BODY()

public:
	AAegisPortCrane();
	virtual void Tick(float DeltaSeconds) override;
	/** The trolley goes over this point (as far as the rails reach). Returns where it is now. */
	void SetTarget(const FVector& World, float Speed);
	FVector GetHook() const;
	UFUNCTION(BlueprintPure, Category = "Aegis|Crane") float GetLight() const { return Lamp; }
	void SetLight(float Amount) { WantLamp = Amount; }
	static AAegisPortCrane* Find(const UWorld* World);

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Aegis|Crane") float HalfTravel = 1250.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Aegis|Crane") float HalfSpan = 1100.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Aegis|Crane") float Height = 1500.f;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Aegis|Crane") TObjectPtr<UStaticMeshComponent> Rails;
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Aegis|Crane") TObjectPtr<UStaticMeshComponent> Bridge;
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Aegis|Crane") TObjectPtr<UStaticMeshComponent> Trolley;
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Aegis|Crane") TObjectPtr<USpotLightComponent> Flood;

private:
	FVector Want = FVector::ZeroVector;
	float Rate = 400.f, Lamp = 0.f, WantLamp = 0.f;
};

UCLASS()
class AEGISGAMEPLAY_API AAegisMalikContainer : public AAegisBossMove
{
	GENERATED_BODY()

public:
	AAegisMalikContainer();
	virtual void Abort() override;
	UFUNCTION(BlueprintPure, Category = "Aegis|Boss") int32 GetLanded() const { return Landed; }
	/** He was under it himself. */
	UFUNCTION(BlueprintPure, Category = "Aegis|Boss") bool HasHitHimself() const { return bSelf; }

protected:
	virtual void Begin() override;
	virtual void Step(float Dt) override;

private:
	struct FDrop { TWeakObjectPtr<UStaticMeshComponent> Box, Frame; FVector Ground = FVector::ZeroVector; float Start = 0.f, Z = 0.f, V = 0.f, Yaw = 0.f, LandedAt = 0.f; int32 State = 0; };
	const UAegisMalikMoveData* D() const { return Cast<UAegisMalikMoveData>(BaseData); }
	void Spawn(float Start);
	void Land(FDrop& Drop);
	/** Moves a character out of the space of the box to its nearer side. */
	void PushOut(class ACharacter* C, const FDrop& Drop) const;
	UPROPERTY() TArray<FAegisFloorMark> Marks;
	UPROPERTY() TArray<TObjectPtr<class UAegisChainComponent>> Cables;
	UPROPERTY() TObjectPtr<UAudioComponent> Motor;
	TArray<FDrop> Drops;
	FVector Half = FVector(303.f, 122.f, 130.f);
	int32 Landed = 0;
	bool bSelf = false;
};

UCLASS()
class AEGISGAMEPLAY_API AAegisMalikBarrel : public AAegisBossMove
{
	GENERATED_BODY()

public:
	virtual void Abort() override;
	UFUNCTION(BlueprintPure, Category = "Aegis|Boss") AAegisExplosiveBarrel* GetBarrel() const { return Barrel; }
	UFUNCTION(BlueprintPure, Category = "Aegis|Boss") bool WasShotDown() const { return bShotDown; }
	UFUNCTION(BlueprintPure, Category = "Aegis|Boss") bool IsBurning() const { return bBurning; }

protected:
	virtual void Begin() override;
	virtual void Step(float Dt) override;

private:
	const UAegisMalikMoveData* D() const { return Cast<UAegisMalikMoveData>(BaseData); }
	void Burn(const FVector& At);
	UPROPERTY() TObjectPtr<AAegisExplosiveBarrel> Barrel;
	UPROPERTY() TObjectPtr<UAegisChainComponent> Chain;
	UPROPERTY() FAegisFloorMark Target;
	FVector From = FVector::ZeroVector, To = FVector::ZeroVector, FireAt = FVector::ZeroVector;
	float Angle = 0.f, Flight = 0.f, FlyFor = 0.7f, BurnAt = 0.f, NextBurn = 0.f, NextWhoosh = 0.f;
	int32 State = 0;
	bool bShotDown = false, bBurning = false;
};
