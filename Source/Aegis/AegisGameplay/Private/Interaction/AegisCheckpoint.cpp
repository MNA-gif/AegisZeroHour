// GDD §4.15 Checkpoint · AAegisCheckpoint

#include "Interaction/AegisCheckpoint.h"
#include "AegisPlayerCharacter.h"
#include "Data/AegisSaveSubsystem.h"
#include "Components/BoxComponent.h"

AAegisCheckpoint::AAegisCheckpoint()
{
	Trigger = CreateDefaultSubobject<UBoxComponent>(TEXT("Trigger"));
	Trigger->SetBoxExtent(FVector(150.f, 150.f, 120.f));
	Trigger->SetCollisionProfileName(TEXT("OverlapOnlyPawn"));
	// The engine profile still blocks Visibility: the box stopped bullets, AI sight and aim traces at checkpoints.
	Trigger->SetCollisionResponseToAllChannels(ECR_Ignore);
	Trigger->SetCollisionResponseToChannel(ECC_Pawn, ECR_Overlap);
	Trigger->SetGenerateOverlapEvents(true);
	RootComponent = Trigger;
	Trigger->OnComponentBeginOverlap.AddDynamic(this, &AAegisCheckpoint::HandleOverlap);
}

void AAegisCheckpoint::HandleOverlap(UPrimitiveComponent*, AActor* OtherActor, UPrimitiveComponent*, int32, bool, const FHitResult&)
{
	Activate(Cast<AAegisPlayerCharacter>(OtherActor));
}

bool AAegisCheckpoint::Activate(AAegisPlayerCharacter* Player)
{
	if (bActivated || !Player) { return false; }
	UAegisSaveSubsystem* Save = UAegisSaveSubsystem::Get(this);
	if (!Save) { return false; }
	bActivated = true;
	Save->ActivateCheckpoint(CheckpointId, GetActorTransform(), bChapterStart, Player);
	return true;
}
