// GDD §19.3 Ragdoll, revision 2 (Karahan 22.12.2026): a dying body with weight and muscles, that comes to rest and stays there.
//  - Muscles: the joints pull toward the death animation, strong at first and fading out, then only joint friction is left.
//  - Balance: the legs carry part of the weight for a moment, so the body buckles and sinks instead of dropping like a sack;
//    a hand goes to the wound.
//  - Energy guard: with slowed time (hit-stop, Chrono-Reflex, glory kill) the solver's position corrections turn into huge
//    velocities (a corpse falling at 195 cm/s was thrown up at 813 cm/s). A corpse can only lose momentum or fall.
//  - Rest: the bodies are put to sleep where they lie, only when they are slow and carried by something. They never turn
//    kinematic (that put the bones back into the animation pose: the corpse jumped into the air or into the floor).

#pragma once

#include "CoreMinimal.h"
#include "Components/ActorComponent.h"
#include "AegisActiveRagdollComponent.generated.h"

class USkeletalMeshComponent;

USTRUCT(BlueprintType)
struct FAegisActiveRagdollTuning
{
	GENERATED_BODY()

	/** Joint muscles: spring and damping at death, and what is left when they have faded (joint friction = weight). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Muscles", meta = (ClampMin = "0")) float MuscleSpring = 700.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Muscles", meta = (ClampMin = "0")) float MuscleDamping = 60.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Muscles", meta = (ClampMin = "0")) float LimpDamping = 6.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Muscles", meta = (ClampMin = "0.01", Units = "s")) float MuscleTime = 0.9f;
	/** Head shots and stealth kills switch the muscles off this much faster. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Muscles", meta = (ClampMin = "1")) float InstantDeathFactor = 3.5f;

	/** Share of the body weight the legs still carry at death (fades over BalanceTime); 0 = none. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Balance", meta = (ClampMin = "0", ClampMax = "1")) float BalanceShare = 0.62f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Balance", meta = (ClampMin = "0.01", Units = "s")) float BalanceTime = 0.55f;
	/** Bodies thrown faster than this get no balance (blast, shotgun). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Balance", meta = (ClampMin = "0", Units = "cm/s")) float BalanceMaxSpeed = 420.f;
	/** The nearer hand is pulled to the wound with this acceleration (cm/s2) during the first second. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Balance", meta = (ClampMin = "0")) float WoundReach = 2600.f;

	/** Rest: slower than this (cm/s) for RestTime = asleep. After CalmTime the damping grows, so nothing twitches for long. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Rest", meta = (ClampMin = "0", Units = "cm/s")) float RestSpeed = 14.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Rest", meta = (ClampMin = "0", Units = "s")) float RestTime = 0.3f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Rest", meta = (ClampMin = "0", Units = "s")) float CalmTime = 1.6f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Rest", meta = (ClampMin = "0")) float CalmDampingPerSecond = 3.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Rest", meta = (ClampMin = "0")) float LinearDamping = 0.05f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Rest", meta = (ClampMin = "0")) float AngularDamping = 0.7f;
};

UCLASS()
class AEGISGAMEPLAY_API UAegisActiveRagdollComponent : public UActorComponent
{
	GENERATED_BODY()

public:
	UAegisActiveRagdollComponent();

	/** The mesh simulates already and has its death push. bInstant: the brain is gone (head shot, takedown), no muscles to speak of. */
	void Begin(USkeletalMeshComponent* InMesh, const FAegisActiveRagdollTuning& InTuning, const FVector& WoundPoint, bool bHasWound, float PushSpeed, bool bInstant);
	void Stop();
	/** A blast or shock wave pushed the corpse from outside: let it fly and settle again. */
	void Disturb();

	virtual void TickComponent(float DeltaTime, ELevelTick TickType, FActorComponentTickFunction* ThisTickFunction) override;

	UFUNCTION(BlueprintPure, Category = "Aegis|Ragdoll") bool IsActiveRagdoll() const { return bRunning; }
	UFUNCTION(BlueprintPure, Category = "Aegis|Ragdoll") bool IsSettled() const { return bSettled; }
	UFUNCTION(BlueprintPure, Category = "Aegis|Ragdoll") float GetAge() const { return Age; }
	/** How often the energy guard had to take speed away (tests). */
	UFUNCTION(BlueprintPure, Category = "Aegis|Ragdoll") int32 GetGuardHits() const { return GuardHits; }
	UFUNCTION(BlueprintPure, Category = "Aegis|Ragdoll") float GetTopSpeed() const { return LastFastest; }

private:
	bool MeasureBodies(FVector& OutMomentumVelocity, float& OutFastest) const;
	void GuardEnergy(float Dt);
	bool IsCarried() const;
	void ApplyMuscles(float Alpha);
	void SetDamping(float Linear, float Angular);

	UPROPERTY(Transient) TObjectPtr<USkeletalMeshComponent> Mesh;
	FAegisActiveRagdollTuning Tuning;
	FVector WoundLocal = FVector::ZeroVector;
	FName WoundBone;
	FName ReachHand;
	float Age = 0.f;
	float SlowFor = 0.f;
	float MuscleScale = 1.f;
	float MuscleSeconds = 1.f;
	float TotalMass = 0.f;
	float StandHeight = 90.f;
	float LastFastest = 0.f;
	float LastMuscle = -1.f;
	float LastCalm = -1.f;
	FVector LastVelocity = FVector::ZeroVector;
	float LastSpread = 0.f;
	int32 GuardHits = 0;
	int32 GuardSkip = 0;
	float PushLimit = 900.f;
	bool bBalance = false;
	bool bRunning = false;
	bool bSettled = false;
};
