// GDD §13 Accessibility: AAegisObjectiveMarker

#include "Interaction/AegisObjectiveMarker.h"
#include "Components/SceneComponent.h"

AAegisObjectiveMarker::AAegisObjectiveMarker()
{
	PrimaryActorTick.bCanEverTick = false;
	RootComponent = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
}
