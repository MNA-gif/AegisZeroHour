// GDD §5.2 AI Director spawn points

#include "Arena/AegisArenaSpawnPoint.h"
#include "Components/ArrowComponent.h"

AAegisArenaSpawnPoint::AAegisArenaSpawnPoint()
{
	PrimaryActorTick.bCanEverTick = false;
	RootComponent = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
	Arrow = CreateDefaultSubobject<UArrowComponent>(TEXT("Arrow"));
	Arrow->SetupAttachment(RootComponent);
	Arrow->SetRelativeLocation(FVector(0.f, 0.f, 50.f));
	Arrow->ArrowColor = FColor(255, 80, 0);
	Arrow->ArrowSize = 2.f;
	Arrow->bIsScreenSizeScaled = false;
	Arrow->SetHiddenInGame(true);
	SetActorHiddenInGame(true);
}
