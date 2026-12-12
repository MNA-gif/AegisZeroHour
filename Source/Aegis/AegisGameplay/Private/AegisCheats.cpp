// GDD §14.6 Debug console commands · aegis.God 0|1, aegis.GiveAllWeapons, aegis.GiveResources N B, aegis.Economy.Report [chapter], aegis.Chrono.Infinite 0|1,
// aegis.Overdrive 0|1, aegis.Arena.Skip

#include "AegisGameplay.h"
#include "Companion/AegisCompanion.h"
#include "EngineUtils.h"
#include "Economy/AegisEconomySubsystem.h"
#include "Combat/AegisStyleSubsystem.h"
#include "Data/AegisDifficultySubsystem.h"
#include "Data/AegisSaveSubsystem.h"
#include "Data/AegisModStore.h"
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

static AAegisPlayerCharacter* AegisLocalPlayerChar(UWorld* World)
{
	APlayerController* PC = World ? World->GetFirstPlayerController() : nullptr;
	return PC ? Cast<AAegisPlayerCharacter>(PC->GetPawn()) : nullptr;
}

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

// ---- Phase B commands (GDD §14.6): style, difficulty, saves, mods ----
static FAutoConsoleCommandWithWorldAndArgs GAegisStyleCommand(
	TEXT("aegis.Style"),
	TEXT("aegis.Style [points] - add style points (default 500); prints rank and chapter report."),
	FConsoleCommandWithWorldAndArgsDelegate::CreateLambda([](const TArray<FString>& Args, UWorld* World)
	{
		UAegisStyleSubsystem* Style = UAegisStyleSubsystem::Get(World);
		if (!Style) { return; }
		Style->NoteAction(EAegisStyleAction::Kill, FName(*FString::Printf(TEXT("cheat%d"), FMath::Rand())), Args.Num() > 0 ? FCString::Atof(*Args[0]) : 500.f);
		const FAegisChapterReport R = Style->BuildReport();
		UE_LOG(LogAegisGameplay, Log, TEXT("aegis.Style: score %.0f rank %s | time %.0f s kills %d alarms %d grade %s"), Style->GetScore(), *UAegisStyleSubsystem::RankName(Style->GetRank()), R.TimeSeconds, R.Kills, R.Alarms, *R.Grade);
	}),
	ECVF_Cheat);

static FAutoConsoleCommandWithWorldAndArgs GAegisDifficultyCommand(
	TEXT("aegis.Difficulty"),
	TEXT("aegis.Difficulty 0..3 - Novice, Operator, Valkyrie, Zero Hour (Zero Hour only after the game is finished: aegis.Difficulty 3 force)."),
	FConsoleCommandWithWorldAndArgsDelegate::CreateLambda([](const TArray<FString>& Args, UWorld* World)
	{
		UAegisDifficultySubsystem* D = UAegisDifficultySubsystem::Get(World);
		if (!D || Args.Num() == 0) { return; }
		if (Args.Num() > 1) { D->SetGameFinished(true); }
		UE_LOG(LogAegisGameplay, Log, TEXT("aegis.Difficulty %s"), D->SetDifficulty(FCString::Atoi(*Args[0])) ? TEXT("set") : TEXT("refused"));
	}),
	ECVF_Cheat);

static FAutoConsoleCommandWithWorldAndArgs GAegisSaveCommand(
	TEXT("aegis.Save"),
	TEXT("aegis.Save 0..2 - save to a manual slot."),
	FConsoleCommandWithWorldAndArgsDelegate::CreateLambda([](const TArray<FString>& Args, UWorld* World)
	{
		UAegisSaveSubsystem* Save = UAegisSaveSubsystem::Get(World);
		UE_LOG(LogAegisGameplay, Log, TEXT("aegis.Save %s"), Save && Save->SaveToSlot(Args.Num() > 0 ? FCString::Atoi(*Args[0]) : 0, AegisLocalPlayerChar(World)) ? TEXT("ok") : TEXT("failed"));
	}),
	ECVF_Cheat);

static FAutoConsoleCommandWithWorldAndArgs GAegisLoadCommand(
	TEXT("aegis.Load"),
	TEXT("aegis.Load 0..3 - load a slot (3 = auto save)."),
	FConsoleCommandWithWorldAndArgsDelegate::CreateLambda([](const TArray<FString>& Args, UWorld* World)
	{
		UAegisSaveSubsystem* Save = UAegisSaveSubsystem::Get(World);
		UE_LOG(LogAegisGameplay, Log, TEXT("aegis.Load %s"), Save && Save->LoadFromSlot(Args.Num() > 0 ? FCString::Atoi(*Args[0]) : 3, AegisLocalPlayerChar(World)) ? TEXT("ok") : TEXT("failed"));
	}),
	ECVF_Cheat);

static FAutoConsoleCommandWithWorldAndArgs GAegisGrantAllModsCommand(
	TEXT("aegis.GrantAllMods"),
	TEXT("aegis.GrantAllMods - own every weapon and armor mod."),
	FConsoleCommandWithWorldAndArgsDelegate::CreateLambda([](const TArray<FString>& Args, UWorld* World)
	{
		if (UAegisModSubsystem* M = UAegisModSubsystem::Get(World)) { M->GrantAll(); }
	}),
	ECVF_Cheat);

static FAutoConsoleCommandWithWorldAndArgs GAegisEmreCommand(
	TEXT("aegis.Emre.Death"),
	TEXT("aegis.Emre.Death - plays Emre's scripted death (starts Overdrive). aegis.Emre.End ends Overdrive (Vural dead)."),
	FConsoleCommandWithWorldAndArgsDelegate::CreateLambda([](const TArray<FString>& Args, UWorld* World)
	{
		for (TActorIterator<AAegisCompanion> It(World); It; ++It) { It->ScriptedDeath(); }
	}),
	ECVF_Cheat);

static FAutoConsoleCommandWithWorldAndArgs GAegisOverdriveEndCommand(
	TEXT("aegis.Emre.End"),
	TEXT("aegis.Emre.End - ends Overdrive with the VALKYRIE line."),
	FConsoleCommandWithWorldAndArgsDelegate::CreateLambda([](const TArray<FString>& Args, UWorld* World)
	{
		if (AAegisPlayerCharacter* P = AegisLocalPlayerChar(World)) { P->EndOverdrive(); }
	}),
	ECVF_Cheat);
