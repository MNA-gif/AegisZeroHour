// GDD §21.8 Vural, the Wolf · he hunts: smoke with false images of himself (AAegisWolfSmoke), out of sight and down on the mark with the
// knife (AAegisWolfDive), behind the player's back (AAegisWolfBackstab). A false image (AAegisWolfImage) falls apart into smoke when it is hit.

#pragma once

#include "CoreMinimal.h"
#include "Bosses/AegisBossMove.h"
#include "Environment/AegisBreakableProp.h"
#include "AegisWolfMoves.generated.h"

class UAudioComponent;
class USkeletalMeshComponent;

UCLASS(BlueprintType)
class AEGISGAMEPLAY_API UAegisWolfMoveData : public UAegisBossMoveData
{
	GENERATED_BODY()

public:
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Smoke") FLinearColor SmokeColor = FLinearColor(0.07f, 0.075f, 0.09f);
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Smoke", meta = (Units = "s")) float HuntSeconds = 5.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Smoke", meta = (Units = "cm")) float RingRadius = 820.f;
	/** Walking speed of the ring toward the player. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Smoke") float StalkSpeed = 95.f;
	/** Damage on the real one that ends the game early. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Smoke") float FoundDamage = 60.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Dive", meta = (Units = "s")) float LockSeconds = 0.5f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Dive", meta = (Units = "cm")) float DiveHeight = 1050.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Stab", meta = (Units = "cm")) float StabReach = 235.f;
	/** Overlay of the false images (a faint flicker gives them away). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Look") TObjectPtr<UMaterialInterface> ImageMaterial;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Sound") TObjectPtr<USoundBase> VanishSound;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Sound") TObjectPtr<USoundBase> AppearSound;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Sound") TObjectPtr<USoundBase> KnifeSound;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Sound") TObjectPtr<USoundBase> ImageSound;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Sound") TObjectPtr<USoundBase> LandSound;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Sound") TObjectPtr<USoundBase> GrowlSound;
};

/** One false image: the boss's body in his own pose, no substance. */
UCLASS(NotPlaceable)
class AEGISGAMEPLAY_API AAegisWolfImage : public AAegisBreakableProp
{
	GENERATED_BODY()

public:
	AAegisWolfImage();
	void Copy(AAegisEnemyBase* Boss, const UAegisWolfMoveData* InData);
	virtual bool ApplyBreakDamage(float Damage, FVector From, float Force = 1.f) override;
	void Dissolve();
	UFUNCTION(BlueprintPure, Category = "Aegis|Boss") bool IsGone() const { return bGone; }

private:
	UPROPERTY(Transient) TArray<TObjectPtr<USkeletalMeshComponent>> Bodies;
	UPROPERTY(Transient) TObjectPtr<const UAegisWolfMoveData> Look;
	bool bGone = false;
};

/** What the three have in common: he disappears in smoke and comes back somewhere else. */
UCLASS(Abstract)
class AEGISGAMEPLAY_API AAegisWolfMove : public AAegisBossMove
{
	GENERATED_BODY()

public:
	virtual void Abort() override;
	virtual void EndPlay(const EEndPlayReason::Type Reason) override;

protected:
	const UAegisWolfMoveData* D() const { return Cast<UAegisWolfMoveData>(BaseData); }
	void Vanish();
	/** Shows him again at a floor point, turned to the player. */
	void Appear(const FVector& Ground, bool bSmoke = true);
	void Smoke(const FVector& At, int32 Count, float Size) const;
	bool OnFloor(const FVector& Near, FVector& Out, float Reach = 250.f) const;
	bool IsFree(const FVector& Ground) const;
	bool bAway = false;
};

UCLASS()
class AEGISGAMEPLAY_API AAegisWolfSmoke : public AAegisWolfMove
{
	GENERATED_BODY()

public:
	virtual void Abort() override;
	UFUNCTION(BlueprintPure, Category = "Aegis|Boss") int32 GetImagesLeft() const;
	UFUNCTION(BlueprintPure, Category = "Aegis|Boss") bool WasFound() const { return bFound; }

protected:
	virtual void Begin() override;
	virtual void Step(float Dt) override;

private:
	void ClearImages();
	UPROPERTY() TArray<TObjectPtr<AAegisWolfImage>> Images;
	float HealthThen = 0.f, StrikeAt = 0.f, NextFog = 0.f;
	int32 State = 0;
	bool bFound = false;
};

UCLASS()
class AEGISGAMEPLAY_API AAegisWolfDive : public AAegisWolfMove
{
	GENERATED_BODY()

public:
	virtual void Abort() override;

protected:
	virtual void Begin() override;
	virtual void Step(float Dt) override;

private:
	UPROPERTY() FAegisFloorMark Target;
	FVector Start = FVector::ZeroVector, Spot = FVector::ZeroVector;
	float DownAt = 0.f;
	int32 State = 0;
};

UCLASS()
class AEGISGAMEPLAY_API AAegisWolfBackstab : public AAegisWolfMove
{
	GENERATED_BODY()

protected:
	virtual void Begin() override;
	virtual void Step(float Dt) override;

private:
	float Since = 0.f;
	int32 State = 0, Left = 1;
	bool bAnyHit = false;
};
