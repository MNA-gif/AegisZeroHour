// GDD §4.9 Hidden state patrols, GDD §14.3 level actors.

#include "Enemies/AegisPatrolRoute.h"
#include "Components/SplineComponent.h"

AAegisPatrolRoute::AAegisPatrolRoute()
{
	PrimaryActorTick.bCanEverTick = false;
	Spline = CreateDefaultSubobject<USplineComponent>(TEXT("Spline"));
	RootComponent = Spline;
#if WITH_EDITORONLY_DATA
	Spline->SetDrawDebug(true);
#endif
}

int32 AAegisPatrolRoute::GetNumStops() const
{
	return Spline ? Spline->GetNumberOfSplinePoints() : 0;
}

FVector AAegisPatrolRoute::GetStop(int32 Index) const
{
	const int32 Num = GetNumStops();
	if (Num == 0)
	{
		return GetActorLocation();
	}
	return Spline->GetLocationAtSplinePoint(FMath::Clamp(Index, 0, Num - 1), ESplineCoordinateSpace::World);
}

int32 AAegisPatrolRoute::FindNearestStop(const FVector& Location) const
{
	int32 Best = 0;
	float BestDist = TNumericLimits<float>::Max();
	for (int32 i = 0; i < GetNumStops(); ++i)
	{
		const float D = FVector::DistSquared(GetStop(i), Location);
		if (D < BestDist)
		{
			BestDist = D;
			Best = i;
		}
	}
	return Best;
}

int32 AAegisPatrolRoute::GetNextStop(int32 Index, int32& Direction) const
{
	const int32 Num = GetNumStops();
	if (Num <= 1)
	{
		return 0;
	}
	if (bLoop)
	{
		return (Index + 1) % Num;
	}
	if (Direction == 0)
	{
		Direction = 1;
	}
	int32 Next = Index + Direction;
	if (Next < 0 || Next >= Num)
	{
		Direction = -Direction;
		Next = Index + Direction;
	}
	return Next;
}
