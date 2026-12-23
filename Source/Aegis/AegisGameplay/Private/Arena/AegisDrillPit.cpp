// GDD §21.9 KOLOS · AAegisDrillPit, AAegisPitScaffold (see header)

#include "Arena/AegisDrillPit.h"
#include "AegisGameplay.h"
#include "Arena/AegisArenaDoor.h"
#include "Bosses/AegisKolos.h"
#include "Components/StaticMeshComponent.h"
#include "Enemies/AegisBossComponent.h"
#include "Enemies/AegisEnemyBase.h"
#include "Interaction/AegisObjectiveSubsystem.h"

#define LOCTEXT_NAMESPACE "AegisDrillPit"

AAegisPitScaffold::AAegisPitScaffold()
{
	PrimaryActorTick.bCanEverTick = true;
	PrimaryActorTick.bStartWithTickEnabled = false;
	RootComponent = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
	for (int32 i = 0; i < 3; ++i)
	{
		UStaticMeshComponent* C = CreateDefaultSubobject<UStaticMeshComponent>(*FString::Printf(TEXT("Storey%d"), i + 1));
		C->SetupAttachment(RootComponent);
		C->SetMobility(EComponentMobility::Movable);
		C->SetCollisionProfileName(TEXT("BlockAll"));
		Storeys.Add(C);
	}
	Wreck = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Wreck"));
	Wreck->SetupAttachment(RootComponent);
	Wreck->SetMobility(EComponentMobility::Movable);
	Wreck->SetVisibility(false);
	Wreck->SetCollisionProfileName(TEXT("NoCollision"));
	Wreck->SetCanEverAffectNavigation(false);
}

void AAegisPitScaffold::OnConstruction(const FTransform& Transform)
{
	Super::OnConstruction(Transform);
	for (int32 i = 0; i < Storeys.Num(); ++i) { Storeys[i]->SetRelativeLocation(FVector(0.f, 0.f, StoreyHeight * i)); }
}

void AAegisPitScaffold::BeginPlay()
{
	Super::BeginPlay();
	Rng.Initialize(GetFName());
}

void AAegisPitScaffold::Collapse()
{
	if (bDown) { return; }
	bDown = true;
	Age = 0.f;
	for (UStaticMeshComponent* C : Storeys)
	{
		Tilt.Add(FRotator(Rng.FRandRange(-34.f, 34.f), Rng.FRandRange(-14.f, 14.f), Rng.FRandRange(-34.f, 34.f)));
		C->SetCollisionResponseToChannel(ECC_Pawn, ECR_Ignore);
		C->SetCanEverAffectNavigation(false);
	}
	SetActorTickEnabled(true);
}

void AAegisPitScaffold::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	if (!bDown) { return; }
	Age += DeltaSeconds;
	bool bMoving = false;
	for (int32 i = 0; i < Storeys.Num(); ++i)
	{
		const float T = FMath::Max(0.f, Age - 0.10f * i), Fall = 490.f * T * T, Room = StoreyHeight * (i + 1);
		const float K = FMath::Min(1.f, Fall / Room);
		bMoving |= K < 1.f;
		Storeys[i]->SetRelativeLocationAndRotation(FVector(0.f, 0.f, StoreyHeight * i - Room * K), Tilt[i] * K);
		if (K >= 1.f) { Storeys[i]->SetVisibility(false); Storeys[i]->SetCollisionEnabled(ECollisionEnabled::NoCollision); }
		if (i == 0 && K > 0.55f) { Wreck->SetVisibility(true); }
	}
	if (!bMoving) { SetActorTickEnabled(false); }
}

AAegisDrillPit::AAegisDrillPit()
{
	PrimaryActorTick.bCanEverTick = true;
	RootComponent = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
}

void AAegisDrillPit::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	const UAegisBossComponent* BC = Boss ? Boss->GetBoss() : nullptr;
	if (bOver || !Boss) { return; }
	if (Boss->IsDead() || (BC && BC->IsDefeated()))
	{
		bOver = true;
		if (ExitDoor) { ExitDoor->SetOpen(true); }
		if (EntryDoor) { EntryDoor->SetOpen(true); }
		UE_LOG(LogAegisGameplay, Log, TEXT("%s: the colossus is down, the vault is open"), *GetName());
		return;
	}
	if (!BC || !BC->IsEngaged()) { return; }
	if (!bLocked)
	{
		bLocked = true;
		if (EntryDoor) { EntryDoor->SetOpen(false); }
	}
	const AAegisKolos* K = Cast<AAegisKolos>(Boss);
	if (K && K->IsCoreOpen() && K->GetCoreTime() > 0.f)
	{
		FAegisObjective O;
		O.Line = LOCTEXT("CoreGoal", "SIRTINDAK\u0130 ENERJ\u0130 \u00C7EK\u0130RDE\u011E\u0130NE ATE\u015E ET");
		O.Progress = K->GetCoreTime();
		O.Color = FLinearColor(1.f, 0.42f, 0.1f, 1.f);
		O.Priority = 6;
		UAegisObjectiveSubsystem::Show(this, TEXT("Pit"), O);
	}
}

#undef LOCTEXT_NAMESPACE
