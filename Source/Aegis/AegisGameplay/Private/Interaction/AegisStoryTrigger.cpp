// GDD §7.0 Telsiz / §7.1-7.2 brifingler · AAegisStoryTrigger

#include "Interaction/AegisStoryTrigger.h"
#include "AegisGameplay.h"
#include "AegisPlayerCharacter.h"
#include "Combat/AegisSubtitleSubsystem.h"
#include "Enemies/AegisEnemyBase.h"
#include "Components/BoxComponent.h"
#include "Engine/World.h"
#include "Kismet/GameplayStatics.h"
#include "Sound/SoundBase.h"

AAegisStoryTrigger::AAegisStoryTrigger()
{
	PrimaryActorTick.bCanEverTick = true;
	Trigger = CreateDefaultSubobject<UBoxComponent>(TEXT("Trigger"));
	Trigger->SetBoxExtent(FVector(300.f, 300.f, 200.f));
	Trigger->SetCollisionResponseToAllChannels(ECR_Ignore);   // never stops bullets or sight (see AAegisCheckpoint)
	Trigger->SetCollisionResponseToChannel(ECC_Pawn, ECR_Overlap);
	Trigger->SetGenerateOverlapEvents(true);
	Trigger->SetCanEverAffectNavigation(false);
	RootComponent = Trigger;
	Tags.Add(TEXT("StoryTrigger"));
}

void AAegisStoryTrigger::BeginPlay()
{
	Super::BeginPlay();
	if (bPlayOnStart) { Play(); }
}

void AAegisStoryTrigger::Play()
{
	if (bStarted || Lines.Num() == 0) { return; }
	bStarted = true;
	Next = 0;
	NextAt = GetWorld()->GetTimeSeconds() + Lines[0].Delay;
	UE_LOG(LogAegisGameplay, Log, TEXT("%s: story starts (%d lines)"), *GetName(), Lines.Num());
}

void AAegisStoryTrigger::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	if (!bStarted)
	{
		const APawn* P = UGameplayStatics::GetPlayerPawn(this, 0);
		if (P && Trigger->IsOverlappingActor(P)) { bPlayerInside = true; }
		if (bPlayerInside && (!WaitForDead || WaitForDead->IsDead())) { Play(); }
		return;
	}
	const double Now = GetWorld()->GetTimeSeconds();
	while (Next < Lines.Num() && Now >= NextAt)
	{
		const FAegisStoryLine& L = Lines[Next];
		float Hold = L.Duration;
		if (UAegisSubtitleSubsystem* Subs = UAegisSubtitleSubsystem::Get(this))
		{
			Subs->Push(L.Speaker, L.Text, L.Duration);
			if (!L.Sound) { Hold = FMath::Max(Hold, Subs->GetVoiceDuration(L.Text)); }	// wait for the voice before the next line
		}
		if (L.Sound) { UGameplayStatics::PlaySound2D(this, L.Sound); }
		++Next;
		NextAt = Now + Hold + (Lines.IsValidIndex(Next) ? Lines[Next].Delay : 0.f);
	}
	if (Next >= Lines.Num()) { SetActorTickEnabled(false); }
}
