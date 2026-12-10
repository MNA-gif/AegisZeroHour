// GDD §14.6 Debug console commands · aegis.God 0|1, aegis.GiveAllWeapons, aegis.GiveResources N B, aegis.Economy.Report [chapter], aegis.Chrono.Infinite 0|1,
// aegis.Overdrive 0|1, aegis.Arena.Skip

#include "AegisGameplay.h"
#include "Economy/AegisEconomySubsystem.h"
#include "AegisGameplayTags.h"
#include "Weapons/AegisWeaponInventoryComponent.h"
#include "Combat/AegisChronoComponent.h"
#include "Arena/AegisArenaDirector.h"
#include "AegisPlayerCharacter.h"
#include "AbilitySystemComponent.h"
#include "AbilitySystemGlobals.h"
#include "Engine/World.h"
#include "GameFramework/PlayerController.h"
#include "GameFramework/Pawn.h"
#include "HAL/IConsoleManager.h"

static UAbilitySystemComponent* AegisLocalPlayerASC(UWorld* World)
{
	APlayerController* PC = World ? World->GetFirstPlayerController() : nullptr;
	return PC ? UAbilitySystemGlobals::GetAbilitySystemComponentFromActor(PC->GetPawn()) : nullptr;
}

static FAutoConsoleCommandWithWorldAndArgs GAegisGodCommand(
	TEXT("aegis.God"),
	TEXT("aegis.God 0|1 - player takes no damage (State.Invulnerable.Cheat). No argument toggles."),
	FConsoleCommandWithWorldAndArgsDelegate::CreateLambda([](const TArray<FString>& Args, UWorld* World)
	{
		UAbilitySystemComponent* ASC = AegisLocalPlayerASC(World);
		if (!ASC)
		{
			UE_LOG(LogAegisGameplay, Warning, TEXT("aegis.God: no local player with an ability system."));
			return;
		}

		const bool bCurrently = ASC->HasMatchingGameplayTag(AegisTags::State_Invulnerable_Cheat);
		const bool bEnable = Args.Num() > 0 ? FCString::Atoi(*Args[0]) != 0 : !bCurrently;
		ASC->SetLooseGameplayTagCount(AegisTags::State_Invulnerable_Cheat, bEnable ? 1 : 0);
		UE_LOG(LogAegisGameplay, Log, TEXT("aegis.God %d"), bEnable ? 1 : 0);
	}),
	ECVF_Cheat);

static FAutoConsoleCommandWithWorldAndArgs GAegisGiveAllWeaponsCommand(
	TEXT("aegis.GiveAllWeapons"),
	TEXT("aegis.GiveAllWeapons - every weapon in the game, both ammo pools full."),
	FConsoleCommandWithWorldAndArgsDelegate::CreateLambda([](const TArray<FString>& Args, UWorld* World)
	{
		APlayerController* PC = World ? World->GetFirstPlayerController() : nullptr;
		APawn* Pawn = PC ? PC->GetPawn() : nullptr;
		UAegisWeaponInventoryComponent* Inventory = Pawn ? Pawn->FindComponentByClass<UAegisWeaponInventoryComponent>() : nullptr;
		if (!Inventory)
		{
			UE_LOG(LogAegisGameplay, Warning, TEXT("aegis.GiveAllWeapons: no local player with a weapon inventory."));
			return;
		}
		Inventory->GiveAllWeapons();
		UE_LOG(LogAegisGameplay, Log, TEXT("aegis.GiveAllWeapons: %d weapons"), Inventory->GetWeaponCount());
	}),
	ECVF_Cheat);

static FAutoConsoleCommandWithWorldAndArgs GAegisChronoInfiniteCommand(
	TEXT("aegis.Chrono.Infinite"),
	TEXT("aegis.Chrono.Infinite 0|1 - the Chrono-Reflex bar stays full and never drains. No argument toggles."),
	FConsoleCommandWithWorldAndArgsDelegate::CreateLambda([](const TArray<FString>& Args, UWorld* World)
	{
		const bool bEnable = Args.Num() > 0 ? FCString::Atoi(*Args[0]) != 0 : !UAegisChronoComponent::bInfiniteEnergy;
		UAegisChronoComponent::bInfiniteEnergy = bEnable;
		UE_LOG(LogAegisGameplay, Log, TEXT("aegis.Chrono.Infinite %d"), bEnable ? 1 : 0);
	}),
	ECVF_Cheat);

static FAutoConsoleCommandWithWorldAndArgs GAegisArenaSkipCommand(
	TEXT("aegis.Arena.Skip"),
	TEXT("aegis.Arena.Skip - ends the current arena: its living enemies are removed and the doors open."),
	FConsoleCommandWithWorldAndArgsDelegate::CreateLambda([](const TArray<FString>& Args, UWorld* World)
	{
		const int32 Count = World ? AAegisArenaDirector::SkipActiveArenas(World) : 0;
		UE_LOG(LogAegisGameplay, Log, TEXT("aegis.Arena.Skip: %d arena(s) ended"), Count);
	}),
	ECVF_Cheat);

static FAutoConsoleCommandWithWorldAndArgs GAegisOverdriveCommand(
	TEXT("aegis.Overdrive"),
	TEXT("aegis.Overdrive 0|1 - Overdrive on/off (State.Overdrive.Active: +40 % damage, glory kill at 35 %, Chrono x2, dash 0.8 s). No argument toggles."),
	FConsoleCommandWithWorldAndArgsDelegate::CreateLambda([](const TArray<FString>& Args, UWorld* World)
	{
		UAbilitySystemComponent* ASC = AegisLocalPlayerASC(World);
		if (!ASC)
		{
			UE_LOG(LogAegisGameplay, Warning, TEXT("aegis.Overdrive: no local player with an ability system."));
			return;
		}
		const bool bCurrently = ASC->HasMatchingGameplayTag(AegisTags::State_Overdrive_Active);
		const bool bEnable = Args.Num() > 0 ? FCString::Atoi(*Args[0]) != 0 : !bCurrently;
		ASC->SetLooseGameplayTagCount(AegisTags::State_Overdrive_Active, bEnable ? 1 : 0);
		UE_LOG(LogAegisGameplay, Log, TEXT("aegis.Overdrive %d"), bEnable ? 1 : 0);
	}),
	ECVF_Cheat);

static FAutoConsoleCommandWithWorldAndArgs GAegisGiveResourcesCommand(
	TEXT("aegis.GiveResources"),
	TEXT("aegis.GiveResources N B - add N Nano-Alloy and B Bio-Polymer units."),
	FConsoleCommandWithWorldAndArgsDelegate::CreateLambda([](const TArray<FString>& Args, UWorld* World)
	{
		UAegisEconomySubsystem* Economy = UAegisEconomySubsystem::Get(World);
		if (!Economy)
		{
			UE_LOG(LogAegisGameplay, Warning, TEXT("aegis.GiveResources: no game instance."));
			return;
		}
		const int32 Nano = Args.Num() > 0 ? FCString::Atoi(*Args[0]) : 0;
		const int32 Bio = Args.Num() > 1 ? FCString::Atoi(*Args[1]) : 0;
		Economy->AddUnits(Nano, Bio);
		UE_LOG(LogAegisGameplay, Log, TEXT("aegis.GiveResources %d %d -> Nano-Alloy %d, Bio-Polymer %d"), Nano, Bio,
			Economy->GetUnits(EAegisResourceType::NanoAlloy), Economy->GetUnits(EAegisResourceType::BioPolymer));
	}),
	ECVF_Cheat);

static FAutoConsoleCommandWithWorldAndArgs GAegisEconomyReportCommand(
	TEXT("aegis.Economy.Report"),
	TEXT("aegis.Economy.Report [chapter] - print every stash of the level and compare the totals with the GDD 4.12 chapter budget."),
	FConsoleCommandWithWorldAndArgsDelegate::CreateLambda([](const TArray<FString>& Args, UWorld* World)
	{
		const int32 Chapter = Args.Num() > 0 ? FCString::Atoi(*Args[0]) : 1;
		TArray<FString> Lines;
		UAegisEconomySubsystem::BuildReport(World, Chapter).ParseIntoArrayLines(Lines);
		for (const FString& L : Lines)
		{
			UE_LOG(LogAegisGameplay, Display, TEXT("%s"), *L);
		}
	}),
	ECVF_Default);
