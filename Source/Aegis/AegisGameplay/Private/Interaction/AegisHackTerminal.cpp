// GDD §4.13 Hack points · AAegisHackTerminal

#include "Interaction/AegisHackTerminal.h"
#include "Companion/AegisCompanion.h"
#include "Data/AegisCompanionTuning.h"
#include "Enemies/AegisEnemyBase.h"
#include "Enemies/AegisDetectionComponent.h"
#include "Components/StaticMeshComponent.h"
#include "EngineUtils.h"
#include "Kismet/GameplayStatics.h"

AAegisHackTerminal::AAegisHackTerminal()
{
	PrimaryActorTick.bCanEverTick = true;
	Mesh = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Mesh"));
	Mesh->SetMobility(EComponentMobility::Movable);
	RootComponent = Mesh;
}

void AAegisHackTerminal::Tick(float Dt)
{
	Super::Tick(Dt);
	if (bDone) { return; }
	bBlocked = false;
	if (!Hacker.IsValid())
	{
		for (TActorIterator<AAegisCompanion> It(GetWorld()); It; ++It) { Hacker = *It; break; }
	}
	AAegisCompanion* H = Hacker.Get();
	const AActor* Player = UGameplayStatics::GetPlayerPawn(this, 0);
	if (!H || !Player) { return; }
	const UAegisCompanionTuning* T = H->GetTuning();
	const bool bPlayerNear = bManaged ? bCalled : FVector::Dist(Player->GetActorLocation(), GetActorLocation()) < CallRadius;
	if (!bAnnounced && bPlayerNear)
	{
		bAnnounced = true;
		H->SayRandom(T->HackStartLines);
	}
	if (!bAnnounced) { return; }
	bHacking = false;
	if (FVector::Dist2D(H->GetActorLocation(), GetActorLocation()) > T->HackRadius)
	{
		// walk (again) to the terminal whenever the player is near: scripted moves or following may have pulled him away
		if (bPlayerNear && GetWorld()->GetTimeSeconds() >= NextMoveOrder)
		{
			NextMoveOrder = GetWorld()->GetTimeSeconds() + 1.0;
			H->MoveToHack(GetActorLocation() + GetActorForwardVector() * 80.f);
		}
		return;
	}
	// the player has to keep the area clear
	for (TActorIterator<AAegisEnemyBase> It(GetWorld()); It; ++It)
	{
		// A boss is the fight's own threat (GDD §7.2 Frost phase 1: he waits behind the laser next to the terminals).
		if (!It->IsDead() && !It->GetBoss() && It->GetDetection() && It->GetDetection()->GetAlarmState() == EAegisAlarmState::Combat
			&& FVector::Dist(It->GetActorLocation(), GetActorLocation()) < ProtectRadius) { bBlocked = true; break; }
	}
	bHacking = true;
	H->SetWorking(H->GetVelocity().Size2D() < 60.f, GetActorLocation());
	Progress += Dt * (bBlocked ? BlockedRate : 1.f);
	if (Progress >= HackSeconds)
	{
		bDone = true;
		bHacking = false;
		H->SayRandom(T->HackDoneLines);
		H->bFollowing = true;
		H->SetWorking(false, FVector::ZeroVector);
		OnHacked.Broadcast();
	}
}
