// GDD §4.9 Stealth · light volumes

#include "Enemies/AegisLightVolume.h"
#include "Components/BoxComponent.h"
#include "EngineUtils.h"
#include "Engine/World.h"

AAegisLightVolume::AAegisLightVolume()
{
	PrimaryActorTick.bCanEverTick = false;
	Box = CreateDefaultSubobject<UBoxComponent>(TEXT("Box"));
	RootComponent = Box;
	Box->SetBoxExtent(FVector(500.f, 500.f, 300.f));
	Box->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Box->SetCanEverAffectNavigation(false);
	Box->ShapeColor = FColor(60, 80, 255);
}

bool AAegisLightVolume::ContainsPoint(FVector Location) const
{
	const FVector Local = Box->GetComponentTransform().InverseTransformPosition(Location);
	const FVector Extent = Box->GetUnscaledBoxExtent();
	return FMath::Abs(Local.X) <= Extent.X && FMath::Abs(Local.Y) <= Extent.Y && FMath::Abs(Local.Z) <= Extent.Z;
}

float AAegisLightVolume::GetLightLevelAt(const UObject* WorldContext, FVector Location, float Default)
{
	const UWorld* World = WorldContext ? WorldContext->GetWorld() : nullptr;
	if (!World)
	{
		return Default;
	}
	const AAegisLightVolume* Best = nullptr;
	for (TActorIterator<AAegisLightVolume> It(World); It; ++It)
	{
		if (!It->ContainsPoint(Location))
		{
			continue;
		}
		if (!Best || It->Priority > Best->Priority || (It->Priority == Best->Priority && It->LightLevel < Best->LightLevel))
		{
			Best = *It;
		}
	}
	return Best ? Best->LightLevel : Default;
}
