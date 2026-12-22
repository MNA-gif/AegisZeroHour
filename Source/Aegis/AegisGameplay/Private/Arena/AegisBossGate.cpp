// AAegisBossGate (see header).

#include "Arena/AegisBossGate.h"

#include "Arena/AegisArenaDoor.h"
#include "Data/AegisBossData.h"
#include "Enemies/AegisBossComponent.h"
#include "Enemies/AegisEnemyBase.h"
#include "Environment/AegisElevator.h"
#include "Interaction/AegisStoryTrigger.h"
#include "Kismet/GameplayStatics.h"
#include "Loot/AegisWeaponPickup.h"

AAegisBossGate::AAegisBossGate()
{
	PrimaryActorTick.bCanEverTick = true;
	PrimaryActorTick.TickInterval = 0.2f;
	RootComponent = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
}

void AAegisBossGate::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	if (bWon || Bosses.Num() == 0) { return; }
	auto Boss = [](const AAegisEnemyBase* E) { return E ? E->FindComponentByClass<UAegisBossComponent>() : nullptr; };
	if (!bLinked)
	{
		bLinked = true;
		if (Lift) { Lift->bLocked = true; }
		if (AmbushAfter)
		{
			bWaiting = true;
			for (AAegisEnemyBase* E : Bosses) { if (E) { E->SetStandby(true); } }
		}
		if (Bosses.Num() == 2)
		{
			UAegisBossComponent* A = Boss(Bosses[0]);
			UAegisBossComponent* B = Boss(Bosses[1]);
			if (A && B && A->GetData() && A->GetData()->bTwin) { A->LinkTwin(Bosses[1]); B->LinkTwin(Bosses[0]); }
		}
	}
	if (bWaiting)
	{
		if (!AmbushAfter->IsFinished()) { return; }
		bWaiting = false;
		bFight = true;
		for (AAegisArenaDoor* D : Entry) { if (D) { D->SetOpen(false); } }
		for (AAegisEnemyBase* E : Bosses) { if (E) { E->SetStandby(false); E->Alert(UGameplayStatics::GetPlayerPawn(this, 0)); } }
	}
	bool bAll = true, bAny = false;
	for (const TObjectPtr<AAegisEnemyBase>& E : Bosses)
	{
		// A dead boss may already be gone from the level.
		if (IsValid(E) && !E->IsDead()) { bAll = false; }
		if (IsValid(E)) { if (const UAegisBossComponent* C = Boss(E)) { bAny |= C->IsEngaged() && !C->IsInIntro(); } }
	}
	if (bAny && !bFight && !bAll)
	{
		bFight = true;
		for (AAegisArenaDoor* D : Entry) { if (D) { D->SetOpen(false); } }
	}
	if (bAll)
	{
		bWon = true;
		for (AAegisArenaDoor* D : Entry) { if (D) { D->SetOpen(true); } }
		for (AAegisArenaDoor* D : Exit) { if (D) { D->SetOpen(true); } }
		if (Reward) { Reward->Unlock(); }
		if (Lift) { Lift->bLocked = false; }
	}
}
