// GDD §4.11 Workbench / §4.12 Mods · AAegisWorkbench

#include "Economy/AegisWorkbench.h"
#include "AegisPlayerCharacter.h"
#include "AegisGameplay.h"
#include "Data/AegisEconomyTuning.h"
#include "Economy/AegisEconomySubsystem.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "GameFramework/PlayerController.h"
#include "InputCoreTypes.h"
#include "Kismet/GameplayStatics.h"
#include "UObject/ConstructorHelpers.h"

TWeakObjectPtr<AAegisWorkbench> AAegisWorkbench::OpenBench;

AAegisWorkbench::AAegisWorkbench()
{
	PrimaryActorTick.bCanEverTick = true;
	PrimaryActorTick.bTickEvenWhenPaused = true;
	Mesh = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Mesh"));
	RootComponent = Mesh;
	static ConstructorHelpers::FObjectFinder<UStaticMesh> Cube(TEXT("/Engine/BasicShapes/Cube.Cube"));
	if (Cube.Succeeded())
	{
		Mesh->SetStaticMesh(Cube.Object);
	}
	Mesh->SetRelativeScale3D(FVector(1.6f, 0.8f, 0.9f));
	Mesh->SetCollisionProfileName(TEXT("BlockAll"));
	Mesh->SetCollisionResponseToChannel(ECC_Visibility, ECR_Block);
	Tabs = { FName("Wraith"), FName("Breacher"), FName("Kodiak"), FName("Vektor"), FName("ARC9"), FName("Armor") };
}

void AAegisWorkbench::BeginPlay()
{
	Super::BeginPlay();
}

void AAegisWorkbench::EndPlay(const EEndPlayReason::Type Reason)
{
	if (bOpen) { CloseMenu(); }
	Super::EndPlay(Reason);
}

float AAegisWorkbench::GetInteractHoldTime(const AAegisPlayerCharacter* Player) const
{
	return 0.4f;
}

AAegisWorkbench* AAegisWorkbench::GetOpenBench(const UObject* /*WorldContext*/)
{
	return OpenBench.Get();
}

FText AAegisWorkbench::GetTabName(int32 Index) const
{
	if (!Tabs.IsValidIndex(Index)) { return FText::GetEmpty(); }
	static const TMap<FName, FText> Names = {
		{ FName("Wraith"), NSLOCTEXT("Aegis", "TabWraith", "VX-9 WRAITH") }, { FName("Breacher"), NSLOCTEXT("Aegis", "TabBreacher", "BREACHER") },
		{ FName("Kodiak"), NSLOCTEXT("Aegis", "TabKodiak", "KODIAK") }, { FName("Vektor"), NSLOCTEXT("Aegis", "TabVektor", "VEKTOR") },
		{ FName("ARC9"), NSLOCTEXT("Aegis", "TabArc9", "ARC-9") }, { FName("Armor"), NSLOCTEXT("Aegis", "TabArmor", "ARMOR") } };
	const FText* N = Names.Find(Tabs[Index]);
	return N ? *N : FText::FromName(Tabs[Index]);
}

TArray<FAegisWorkbenchRow> AAegisWorkbench::GetRows() const
{
	TArray<FAegisWorkbenchRow> Rows;
	UAegisModSubsystem* Mods = UAegisModSubsystem::Get(this);
	if (!Mods || !Tabs.IsValidIndex(Tab)) { return Rows; }
	const FName TabId = Tabs[Tab];
	const TArray<UAegisModData*> List = TabId == FName("Armor") ? Mods->GetArmorMods() : Mods->GetModsForWeapon(TabId);
	for (const UAegisModData* Mod : List)
	{
		FAegisWorkbenchRow Row;
		Row.ModId = Mod->ModId;
		Row.Name = Mod->DisplayName;
		Row.Description = Mod->Description;
		Row.Cost = Mod->Cost;
		Row.bArmor = Mod->Category == EAegisModCategory::Armor;
		Row.bOwned = Mods->IsOwned(Mod->ModId);
		Row.bActive = Mods->IsActive(Mod->ModId);
		Row.bLocked = !Mod->RequiredMod.IsNone() && !Mods->IsOwned(Mod->RequiredMod);
		Row.bAffordable = Mods->CanBuy(Mod) == EAegisModBuyResult::Bought;
		Rows.Add(Row);
	}
	return Rows;
}

void AAegisWorkbench::OpenMenu(AAegisPlayerCharacter* Player)
{
	if (bOpen || !Player) { return; }
	bOpen = true;
	User = Player;
	Selection = 0;
	Message = FText::GetEmpty();
	OpenBench = this;
	bWasPaused = UGameplayStatics::IsGamePaused(this);
	UGameplayStatics::SetGamePaused(this, true);
	OpenedAt = FPlatformTime::Seconds();
	UE_LOG(LogAegisGameplay, Log, TEXT("[Workbench] opened"));
}

void AAegisWorkbench::CloseMenu()
{
	if (!bOpen) { return; }
	bOpen = false;
	if (!bWasPaused) { UGameplayStatics::SetGamePaused(this, false); }
	if (OpenBench.Get() == this) { OpenBench.Reset(); }
	User.Reset();
	UE_LOG(LogAegisGameplay, Log, TEXT("[Workbench] closed"));
}

void AAegisWorkbench::MoveTab(int32 Delta)
{
	Tab = (Tab + Delta + Tabs.Num()) % FMath::Max(1, Tabs.Num());
	Selection = 0;
	Message = FText::GetEmpty();
}

void AAegisWorkbench::MoveSelection(int32 Delta)
{
	const int32 N = GetRows().Num();
	if (N > 0) { Selection = (Selection + Delta + N) % N; }
	Message = FText::GetEmpty();
}

EAegisModBuyResult AAegisWorkbench::Confirm()
{
	UAegisModSubsystem* Mods = UAegisModSubsystem::Get(this);
	const TArray<FAegisWorkbenchRow> Rows = GetRows();
	if (!Mods || !Rows.IsValidIndex(Selection)) { return EAegisModBuyResult::UnknownMod; }
	const FAegisWorkbenchRow& Row = Rows[Selection];
	if (Row.bOwned)
	{
		Mods->SetActive(Row.ModId, !Row.bActive);
		Message = Row.bActive ? NSLOCTEXT("Aegis", "ModOff", "Switched off") : NSLOCTEXT("Aegis", "ModOn", "Switched on");
		return EAegisModBuyResult::Bought;
	}
	const EAegisModBuyResult Result = Mods->Buy(Mods->FindMod(Row.ModId));
	switch (Result)
	{
	case EAegisModBuyResult::Bought: Message = NSLOCTEXT("Aegis", "ModBought", "Installed"); break;
	case EAegisModBuyResult::NotEnoughResources: Message = Row.bArmor ? NSLOCTEXT("Aegis", "NeedBio", "Not enough Bio-Polymer") : NSLOCTEXT("Aegis", "NeedNano", "Not enough Nano-Alloy"); break;
	case EAegisModBuyResult::MissingRequired: Message = NSLOCTEXT("Aegis", "NeedPrev", "Install the previous level first"); break;
	default: break;
	}
	return Result;
}

void AAegisWorkbench::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	if (!bOpen) { return; }
	APlayerController* PC = UGameplayStatics::GetPlayerController(this, 0);
	if (!PC) { return; }
	// A short grace so the E that opened the menu does not buy something at once.
	if (FPlatformTime::Seconds() - OpenedAt < 0.25) { return; }
	if (PC->WasInputKeyJustPressed(EKeys::Escape) || PC->WasInputKeyJustPressed(EKeys::F) || PC->WasInputKeyJustPressed(EKeys::Tab)) { CloseMenu(); return; }
	if (PC->WasInputKeyJustPressed(EKeys::Left) || PC->WasInputKeyJustPressed(EKeys::A)) { MoveTab(-1); }
	if (PC->WasInputKeyJustPressed(EKeys::Right) || PC->WasInputKeyJustPressed(EKeys::D)) { MoveTab(1); }
	if (PC->WasInputKeyJustPressed(EKeys::Up) || PC->WasInputKeyJustPressed(EKeys::W)) { MoveSelection(-1); }
	if (PC->WasInputKeyJustPressed(EKeys::Down) || PC->WasInputKeyJustPressed(EKeys::S)) { MoveSelection(1); }
	if (PC->WasInputKeyJustPressed(EKeys::Enter) || PC->WasInputKeyJustPressed(EKeys::E)) { Confirm(); }
}
