// GDD §7.3 Mühür salonu · three sun mirrors. A shaft of sunlight falls on the first one; E turns a mirror by 45 degrees; a lit mirror
// throws the light on in the direction it looks. When the beam reaches the seal, the door opens;
// the last mirror finds the seal by itself once all three have light.

#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "Interaction/AegisInteractable.h"
#include "Data/AegisProgress.h"
#include "AegisSunPuzzle.generated.h"

class UAegisTempleData;
class UPointLightComponent;
class USpotLightComponent;
class UStaticMeshComponent;

UCLASS()
class AEGISGAMEPLAY_API AAegisSunMirror : public AActor, public IAegisInteractable
{
	GENERATED_BODY()

public:
	AAegisSunMirror();
	virtual void Tick(float DeltaSeconds) override;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Aegis|Mirror") TObjectPtr<UAegisTempleData> Data;
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Aegis|Mirror") TObjectPtr<UStaticMeshComponent> Base;
	/** Turns; looks along +X at yaw 0. */
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Aegis|Mirror") TObjectPtr<UStaticMeshComponent> Disc;
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Aegis|Mirror") TObjectPtr<UPointLightComponent> Glow;
	/** Where it looks at the start (world degrees). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Aegis|Mirror", meta = (Units = "deg")) float StartYaw = 0.f;
	/** Middle of the disc over the base. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Aegis|Mirror", meta = (Units = "cm")) float DiscHeight = 175.f;

	UFUNCTION(BlueprintCallable, Category = "Aegis|Mirror") void Turn();
	UFUNCTION(BlueprintPure, Category = "Aegis|Mirror") float GetYaw() const { return Yaw; }
	UFUNCTION(BlueprintPure, Category = "Aegis|Mirror") bool IsTurning() const { return !FMath::IsNearlyEqual(Yaw, Goal, 0.05f); }
	UFUNCTION(BlueprintPure, Category = "Aegis|Mirror") bool IsLit() const { return bLit; }
	UFUNCTION(BlueprintPure, Category = "Aegis|Mirror") FVector GetDisc() const { return GetActorLocation() + FVector(0.f, 0.f, DiscHeight); }
	void SetLit(bool bOn);
	/** The seal is open: no more turning. */
	bool bLocked = false;

	virtual bool CanInteract(const AAegisPlayerCharacter* Player) const override { return !bLocked && !IsTurning(); }
	virtual float GetInteractHoldTime(const AAegisPlayerCharacter* Player) const override;
	virtual FText GetInteractPrompt(const AAegisPlayerCharacter* Player) const override;
	virtual void Interact(AAegisPlayerCharacter* Player) override { Turn(); }

protected:
	virtual void BeginPlay() override;
	virtual void OnConstruction(const FTransform& Transform) override;

private:
	float Yaw = 0.f;
	float Goal = 0.f;
	bool bLit = false;
};

DECLARE_DYNAMIC_MULTICAST_DELEGATE(FAegisSealSignature);

UCLASS()
class AEGISGAMEPLAY_API AAegisSunPuzzle : public AActor, public IAegisProgress
{
	GENERATED_BODY()

public:
	virtual int32 GetProgressState() const override { return IsSolved() ? 1 : 0; }
	virtual void RestoreProgressState(int32 State) override;

	/** The actor stands where the light has to go (the eye of the seal). */
	AAegisSunPuzzle();
	virtual void Tick(float DeltaSeconds) override;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Aegis|Mirror") TObjectPtr<UAegisTempleData> Data;
	/** The sun shines on the first one. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Aegis|Mirror") TArray<TObjectPtr<AAegisSunMirror>> Mirrors;
	/** The hole in the roof (world). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Aegis|Mirror") FVector SunHole = FVector::ZeroVector;
	/** The seal: slides by DoorMove when the light is there. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Aegis|Mirror") TArray<TObjectPtr<AActor>> Doors;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Aegis|Mirror") TArray<FVector> DoorMoves;
	/** Half size of the hall (world box round the mirrors): the hint clock runs inside. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Aegis|Mirror", meta = (Units = "cm")) float HallRadius = 1550.f;
	UPROPERTY(BlueprintAssignable, Category = "Aegis|Mirror") FAegisSealSignature OnOpened;

	UFUNCTION(BlueprintPure, Category = "Aegis|Mirror") bool IsSolved() const { return SolvedFor > 0.f; }
	UFUNCTION(BlueprintPure, Category = "Aegis|Mirror") bool IsOpen() const { return bOpen; }
	UFUNCTION(BlueprintPure, Category = "Aegis|Mirror") int32 GetLitCount() const { return Lit; }

protected:
	virtual void BeginPlay() override;

private:
	void TraceLight();
	void SetBeam(int32 Index, const FVector& From, const FVector& To, bool bOn);

	UPROPERTY(VisibleAnywhere, Category = "Aegis|Mirror") TObjectPtr<USceneComponent> Root;
	UPROPERTY(VisibleAnywhere, Category = "Aegis|Mirror") TObjectPtr<UPointLightComponent> Eye;
	UPROPERTY(Transient) TArray<TObjectPtr<UStaticMeshComponent>> Beams;
	TArray<FVector> DoorStarts;
	int32 Lit = 0;
	int32 LastLit = 0;
	float SolvedFor = 0.f;
	float AllLitFor = 0.f;
	float Opening = 0.f;
	float Inside = 0.f;
	bool bOpen = false;
	bool bHinted = false;
	bool bRumble = false;
};
