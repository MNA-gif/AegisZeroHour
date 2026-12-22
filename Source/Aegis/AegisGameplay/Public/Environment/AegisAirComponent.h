// GDD §7 chapter atmosphere, §19.7 (Karahan 22.12.2026) · UAegisAirComponent: rain, snow or sand round the camera, drops on the
// screen and on the weapon. The particles live in the vertex shader; this class only moves the wind and feeds the materials.

#pragma once

#include "CoreMinimal.h"
#include "Components/SceneComponent.h"
#include "GameFramework/Actor.h"
#include "AegisAirComponent.generated.h"

class UAegisAirTuning;
class UMaterialInstanceDynamic;
class UMeshComponent;
class UPostProcessComponent;
class UStaticMeshComponent;

UCLASS(ClassGroup = (Aegis), meta = (BlueprintSpawnableComponent))
class AEGISGAMEPLAY_API UAegisAirComponent : public USceneComponent
{
	GENERATED_BODY()

public:
	UAegisAirComponent();

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Air") TObjectPtr<UAegisAirTuning> Tuning;

	/** Builds the particles; BeginPlay does it when Tuning is set by then. */
	void Setup(UAegisAirTuning* InTuning);
	/** The air of this level, or null. */
	UFUNCTION(BlueprintPure, Category = "Air", meta = (WorldContext = "WorldContext")) static UAegisAirComponent* Get(const UObject* WorldContext);

	/** 0 = clear air, 1 = as tuned, more = a storm (sandstorm, blizzard). Blends over BlendTime. */
	UFUNCTION(BlueprintCallable, Category = "Air") void SetAmount(float NewAmount, float BlendTime = 2.f);
	UFUNCTION(BlueprintPure, Category = "Air") float GetAmount() const { return Amount; }
	/** Rotor wind: pushes the particles away from this point on the ground. Strength 0 = off. */
	UFUNCTION(BlueprintCallable, Category = "Air") void SetDownwash(FVector Center, float Strength);

	/** A cutscene camera inside a vehicle: no rain in the picture or on the lens, at once (a trace finds no roof there). */
	void SetIndoors(bool bInside);
	bool IsIndoors() const { return bIndoors; }

	UFUNCTION(BlueprintPure, Category = "Air") FVector GetVelocity() const { return Velocity; }
	UFUNCTION(BlueprintPure, Category = "Air") float GetLensWet() const { return LensWet; }
	UFUNCTION(BlueprintPure, Category = "Air") float GetBodyWet() const { return BodyWet; }
	UFUNCTION(BlueprintPure, Category = "Air") int32 GetLayers() const { return Volumes.Num(); }
	UFUNCTION(BlueprintPure, Category = "Air") bool IsUnderRoof() const { return bRoof; }
	/** First-person meshes that carry the overlay now (tests). */
	UFUNCTION(BlueprintPure, Category = "Air") int32 GetWetMeshes() const { return WetMeshes.Num(); }

	virtual void TickComponent(float DeltaTime, ELevelTick TickType, FActorComponentTickFunction* ThisTickFunction) override;

protected:
	virtual void BeginPlay() override;
	virtual void EndPlay(const EEndPlayReason::Type Reason) override;

private:
	UStaticMeshComponent* MakeVolume(UStaticMesh* Mesh, UMaterialInterface* Material, float Box);
	void DressFirstPerson(APawn* Pawn);
	void Undress();

	UPROPERTY(Transient) TArray<TObjectPtr<UStaticMeshComponent>> Volumes;
	UPROPERTY(Transient) TArray<TObjectPtr<UMaterialInstanceDynamic>> VolumeMIDs;
	UPROPERTY(Transient) TObjectPtr<UPostProcessComponent> Screen;
	UPROPERTY(Transient) TObjectPtr<UMaterialInstanceDynamic> LensMID;
	UPROPERTY(Transient) TObjectPtr<UMaterialInstanceDynamic> BodyMID;
	UPROPERTY(Transient) TArray<TWeakObjectPtr<UMeshComponent>> WetMeshes;

	FVector Velocity = FVector::ZeroVector;
	FVector FaceWind = FVector::ZeroVector;
	/** Per volume: way blown so far, share of the wind, box, amount it starts at. */
	struct FBlown { FVector Offset = FVector::ZeroVector; FVector Share = FVector::OneVector; float Box = 2400.f; float From = 0.f; };
	TArray<FBlown> Blown;
	FVector LastCam = FVector::ZeroVector;
	FVector CamVelocity = FVector::ZeroVector;
	FVector4 Wash = FVector4(0.0, 0.0, 0.0, 0.0);
	float Clock = 0.f;
	float Amount = 1.f, AmountGoal = 1.f, AmountRate = 1.f;
	float Open = 1.f;            // 0 = under a roof
	float LensWet = 0.f, LensClock = 0.f, BodyWet = 0.f, BodyClock = 0.f;
	float NextRoof = 0.f, NextDress = 0.f;
	bool bRoof = false;
	bool bIndoors = false;
	bool bFirst = true;
};

/** Carries the air of a chapter that has no weather controller (Chapter 2, 3). */
UCLASS()
class AEGISGAMEPLAY_API AAegisAirActor : public AActor
{
	GENERATED_BODY()

public:
	AAegisAirActor();
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Air") TObjectPtr<UAegisAirComponent> Air;
};
