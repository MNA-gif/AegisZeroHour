// GDD §7.3 katakomplar · AAegisWatchDrone: a Techno-Priest's drone on patrol. It flies along a patrol route and looks through a cone of light
// that everybody can see; whoever stays in it long enough brings the guards there. One bullet takes it down, and so does the death of its priest.

#pragma once

#include "CoreMinimal.h"
#include "Environment/AegisBreakableProp.h"
#include "AegisWatchDrone.generated.h"

class AAegisEnemyBase;
class AAegisPatrolRoute;
class UAudioComponent;
class UMaterialInstanceDynamic;
class USoundBase;
class USpotLightComponent;

UCLASS()
class AEGISGAMEPLAY_API AAegisWatchDrone : public AAegisBreakableProp
{
	GENERATED_BODY()

public:
	AAegisWatchDrone();
	virtual void Tick(float DeltaSeconds) override;
	virtual bool ApplyBreakDamage(float Damage, FVector From, float Force = 1.f) override;

	/** Its way (the spline is on the floor; the drone flies Height above it). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Aegis|Drone") TObjectPtr<AAegisPatrolRoute> Route;
	/** The priest it belongs to: it falls when they die. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Aegis|Drone") TObjectPtr<AAegisEnemyBase> Master;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Aegis|Drone", meta = (Units = "cm")) float Height = 235.f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Aegis|Drone") float Speed = 165.f;
	/** How far it sees, and half the opening of the cone (the mesh is drawn to the same size). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Aegis|Drone", meta = (Units = "cm")) float Range = 950.f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Aegis|Drone", meta = (Units = "deg")) float HalfAngle = 21.f;
	/** Seconds in the light until it calls (standing; crouched takes longer). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Aegis|Drone", meta = (Units = "s")) float SeeSeconds = 0.9f;
	/** Guards this near come to the place. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Aegis|Drone", meta = (Units = "cm")) float CallRadius = 2300.f;
	/** Cone of light, 100 long along +x, radius 40 at its end. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Aegis|Drone") TObjectPtr<UStaticMesh> ConeMesh;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Aegis|Drone") TObjectPtr<USoundBase> AlarmSound;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Aegis|Drone") TObjectPtr<USoundBase> DownSound;

	UFUNCTION(BlueprintPure, Category = "Aegis|Drone") float GetMeter() const { return Meter; }
	UFUNCTION(BlueprintPure, Category = "Aegis|Drone") int32 GetCalls() const { return Calls; }
	UFUNCTION(BlueprintPure, Category = "Aegis|Drone") bool IsDown() const { return bDown; }
	virtual int32 GetProgressState() const override { return bDown ? 1 : 0; }
	virtual void RestoreProgressState(int32 State) override { bDown = true; SetActorHiddenInGame(true); SetActorEnableCollision(false); SetActorTickEnabled(false); }

protected:
	virtual void BeginPlay() override;

private:
	void Fall(const FVector& From);
	bool SeesPlayer(FVector& OutAt, float& OutShare) const;

	UPROPERTY(VisibleAnywhere, Category = "Aegis|Drone") TObjectPtr<UStaticMeshComponent> Cone;
	UPROPERTY(VisibleAnywhere, Category = "Aegis|Drone") TObjectPtr<USpotLightComponent> Lamp;
	UPROPERTY(Transient) TObjectPtr<UMaterialInstanceDynamic> ConeMID;
	float Along = 0.f;
	float Dir = 1.f;
	float Meter = 0.f;
	float Clock = 0.f;
	float Quiet = 0.f;
	float DownFor = 0.f;
	int32 Calls = 0;
	bool bDown = false;
};
