// GDD §4.9 Hidden state (guards patrol, GDD §7.1 "aşağıda devriyeler"), GDD §14.3 level actors.
// A patrol route placed in a level: the spline points are the stops. An AAegisEnemyBase with PatrolRoute set walks the
// stops in order (closed loop, or back and forth) while its alarm state is Hidden (AAegisAIController::UpdateInvestigate).

#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "AegisPatrolRoute.generated.h"

class USplineComponent;

UCLASS()
class AEGISGAMEPLAY_API AAegisPatrolRoute : public AActor
{
	GENERATED_BODY()

public:
	AAegisPatrolRoute();

	/** true: last stop -> first stop. false: walk back the same way (ping-pong). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Aegis|Patrol")
	bool bLoop = true;

	UFUNCTION(BlueprintPure, Category = "Aegis|Patrol") int32 GetNumStops() const;
	UFUNCTION(BlueprintPure, Category = "Aegis|Patrol") FVector GetStop(int32 Index) const;
	/** The stop nearest to Location (to rejoin the route after a search). */
	UFUNCTION(BlueprintPure, Category = "Aegis|Patrol") int32 FindNearestStop(const FVector& Location) const;
	/** The stop after Index walking in Direction (+1 / -1); flips Direction at the ends when not looping. */
	int32 GetNextStop(int32 Index, int32& Direction) const;

	UFUNCTION(BlueprintPure, Category = "Aegis|Patrol") USplineComponent* GetSpline() const { return Spline; }

protected:
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Aegis|Patrol") TObjectPtr<USplineComponent> Spline;
};
