// GDD §21.11 (§7.3 Mühür salonu) · the way of the light (Karahan 23.12.2026: a real puzzle in place of the 45 degree key press).
// The player takes hold of a mirror (E) and looks: the mirror turns, stone on stone, until its light goes where he looks. Light is
// really thrown back: in on the face, out with the same angle, nothing off the back. Three eyes wait for it, one after the other:
// an eye that has drunk enough light burns for good and wakes the next part of the hall (a mirror rises, the seal opens).
// A wrong angle shows too: the spot glows, smokes and leaves a scorch mark; an eye lit from too far aside only glimmers.

#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "Interaction/AegisInteractable.h"
#include "Data/AegisProgress.h"
#include "AegisSunPuzzle.generated.h"

class UAegisTempleData;
class UAudioComponent;
class UPointLightComponent;
class UMaterialInstanceDynamic;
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
	/** How far it stands below the floor until its eye burns (cm); 0 = it stands there from the start. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Aegis|Mirror", meta = (Units = "cm")) float Sunk = 0.f;
	/** Where it looks at the start (world degrees). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Aegis|Mirror", meta = (Units = "deg")) float StartYaw = 0.f;
	/** Middle of the disc over the base. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Aegis|Mirror", meta = (Units = "cm")) float DiscHeight = 175.f;

	/** Takes hold / lets go. */
	UFUNCTION(BlueprintCallable, Category = "Aegis|Mirror") void Hold(AAegisPlayerCharacter* Player);
	UFUNCTION(BlueprintCallable, Category = "Aegis|Mirror") void Release();
	/** Turns so that the light goes to this point (what the look of the player does while he holds it). */
	UFUNCTION(BlueprintCallable, Category = "Aegis|Mirror") void SendTo(FVector Point);
	UFUNCTION(BlueprintPure, Category = "Aegis|Mirror") bool IsHeld() const { return Holder.IsValid(); }
	UFUNCTION(BlueprintPure, Category = "Aegis|Mirror") bool IsUp() const { return Raised >= 1.f; }
	UFUNCTION(BlueprintPure, Category = "Aegis|Mirror") float GetYaw() const { return Yaw; }
	UFUNCTION(BlueprintPure, Category = "Aegis|Mirror") bool IsTurning() const { return !FMath::IsNearlyEqual(FRotator::NormalizeAxis(Goal - Yaw), 0.f, 0.05f); }
	UFUNCTION(BlueprintPure, Category = "Aegis|Mirror") bool IsLit() const { return bLit; }
	UFUNCTION(BlueprintPure, Category = "Aegis|Mirror") FVector GetDisc() const { return GetActorLocation() + FVector(0.f, 0.f, DiscHeight); }
	/** From the puzzle, every frame: light or none, and where it comes from (flat direction; zero = from the sky, thrown straight on). */
	void SetLit(bool bOn, const FVector& From = FVector::ZeroVector);
	void Rise() { bRise = true; }
	/** The seal is open: no more turning. */
	bool bLocked = false;
	TWeakObjectPtr<class AAegisSunPuzzle> Puzzle;

	virtual bool CanInteract(const AAegisPlayerCharacter* Player) const override { return !bLocked && IsUp(); }
	virtual float GetInteractHoldTime(const AAegisPlayerCharacter* Player) const override;
	virtual FText GetInteractPrompt(const AAegisPlayerCharacter* Player) const override;
	virtual void Interact(AAegisPlayerCharacter* Player) override;

protected:
	virtual void BeginPlay() override;
	virtual void OnConstruction(const FTransform& Transform) override;

private:
	float Yaw = 0.f;
	float Goal = 0.f;
	float Speed = 0.f;
	float Raised = 1.f;
	float RestZ = 0.f;
	bool bLit = false;
	bool bRise = false;
	FVector LightFrom = FVector::ZeroVector;
	TWeakObjectPtr<AAegisPlayerCharacter> Holder;
	UPROPERTY(VisibleAnywhere, Category = "Aegis|Mirror") TObjectPtr<UAudioComponent> Grind;
};

/** An eye of stone and gold in a deep collar: takes light only from the front. */
UCLASS()
class AEGISGAMEPLAY_API AAegisSunEye : public AActor
{
	GENERATED_BODY()

public:
	AAegisSunEye();
	virtual void Tick(float DeltaSeconds) override;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Aegis|Mirror") TObjectPtr<UAegisTempleData> Data;
	/** Looks along +X. */
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Aegis|Mirror") TObjectPtr<UStaticMeshComponent> Mesh;
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Aegis|Mirror") TObjectPtr<UStaticMeshComponent> Iris;
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Aegis|Mirror") TObjectPtr<UPointLightComponent> Glow;
	/** Light from further aside than this only glimmers on the collar. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Aegis|Mirror", meta = (Units = "deg")) float Cone = 34.f;
	/** This mirror comes out of the floor when the eye burns. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Aegis|Mirror") TObjectPtr<AAegisSunMirror> Wakes;

	/** From the puzzle: the beam is on it (Dir = the way the light flies). */
	void Feed(const FVector& Dir, float DeltaSeconds);
	UFUNCTION(BlueprintPure, Category = "Aegis|Mirror") bool IsBurning() const { return bBurning; }
	UFUNCTION(BlueprintPure, Category = "Aegis|Mirror") float GetCharge() const { return Charge; }
	/** Asleep: its lid is closed, no light counts. */
	bool bAwake = false;
	void Burn(bool bAtOnce = false);

protected:
	virtual void BeginPlay() override;

private:
	UPROPERTY(Transient) TObjectPtr<UMaterialInstanceDynamic> IrisLook;
	float Charge = 0.f;
	float Fed = 0.f;
	float Flash = 0.f;
	float Look = 0.f;
	bool bBurning = false;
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
	/** The eyes in the walls, in the order in which they wake; the seal itself is the last one. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Aegis|Mirror") TArray<TObjectPtr<AAegisSunEye>> Eyes;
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
	/** Mirrors that have light now. */
	UFUNCTION(BlueprintPure, Category = "Aegis|Mirror") int32 GetLitCount() const { return Lit; }
	/** Eyes that burn (the seal is not one of them). */
	UFUNCTION(BlueprintPure, Category = "Aegis|Mirror") int32 GetBurning() const;
	/** The point the light of a held mirror should go to: an eye or a mirror close to the look pulls it in. */
	FVector Assist(const AAegisSunMirror* Mirror, const FVector& Point) const;

protected:
	virtual void BeginPlay() override;

private:
	void TraceLight(float DeltaSeconds);
	void SetBeam(int32 Index, const FVector& From, const FVector& To, bool bOn);
	void Burnt(const FVector& At, const FVector& Normal, bool bStone, float DeltaSeconds);

	UPROPERTY(VisibleAnywhere, Category = "Aegis|Mirror") TObjectPtr<USceneComponent> Root;
	UPROPERTY(VisibleAnywhere, Category = "Aegis|Mirror") TObjectPtr<UPointLightComponent> Eye;
	UPROPERTY(Transient) TArray<TObjectPtr<UStaticMeshComponent>> Beams;
	/** Where the light ends on stone. */
	UPROPERTY(VisibleAnywhere, Category = "Aegis|Mirror") TObjectPtr<UPointLightComponent> Spot;
	FVector SpotAt = FVector::ZeroVector;
	FVector ScorchAt = FVector(1.e9);
	float SpotFor = 0.f;
	float SmokeIn = 0.f;
	float SealCharge = 0.f;
	TArray<FVector> DoorStarts;
	int32 Lit = 0;
	int32 HintStage = 0;
	float SolvedFor = 0.f;
	float Opening = 0.f;
	float Inside = 0.f;
	bool bOpen = false;
	bool bRumble = false;
};
