// GDD §12 Menus / §4.15 Save · UAegisFrontEndSubsystem (see header).

#include "Menu/AegisFrontEndSubsystem.h"
#include "AssetRegistry/AssetRegistryModule.h"

#include "AegisPlayerCharacter.h"
#include "Data/AegisDifficultySubsystem.h"
#include "Data/AegisGpuFeatures.h"
#include "Data/AegisSaveSubsystem.h"
#include "Data/AegisUserOptions.h"
#include "Engine/GameInstance.h"
#include "Engine/World.h"
#include "Kismet/GameplayStatics.h"
#include "Kismet/KismetSystemLibrary.h"
#include "Menu/SAegisLoadingScreen.h"
#include "Misc/PackageName.h"
#include "MoviePlayer.h"
#include "TimerManager.h"
#include "UObject/UObjectGlobals.h"

DEFINE_LOG_CATEGORY_STATIC(LogAegisFrontEnd, Log, All);

const TCHAR* UAegisFrontEndSubsystem::MainMenuMap = TEXT("/Game/Aegis/Levels/L_MainMenu");
static constexpr int32 LastChapter = 4;
/** After the credits the menu shows the platform with the sign "AEGIS" (Tools/Env/build_menu_end.py). */
static const TCHAR* EndMenuMap = TEXT("/Game/Aegis/Levels/L_MainMenu_End");
const TCHAR* UAegisFrontEndSubsystem::FirstChapterMap = TEXT("/Game/Aegis/Levels/L_Ch1_RustyRain/L_Ch1_RustyRain");

UAegisFrontEndSubsystem* UAegisFrontEndSubsystem::Get(const UObject* WorldContext)
{
	const UGameInstance* GI = UGameplayStatics::GetGameInstance(WorldContext);
	return GI ? GI->GetSubsystem<UAegisFrontEndSubsystem>() : nullptr;
}

void UAegisFrontEndSubsystem::Initialize(FSubsystemCollectionBase& Collection)
{
	Super::Initialize(Collection);
	PreLoadHandle = FCoreUObjectDelegates::PreLoadMap.AddUObject(this, &UAegisFrontEndSubsystem::HandlePreLoadMap);
	PostLoadHandle = FCoreUObjectDelegates::PostLoadMapWithWorld.AddUObject(this, &UAegisFrontEndSubsystem::HandlePostLoadMap);
	UAegisUserOptions::ApplyAudio(GetGameInstance());
	// GDD 19.10. In a packaged game the DLSS plugin loads after this subsystem: there the first map load applies it.
	if (GIsEditor) { UAegisGpuFeatures::Apply(); }
}

void UAegisFrontEndSubsystem::Deinitialize()
{
	FCoreUObjectDelegates::PreLoadMap.Remove(PreLoadHandle);
	FCoreUObjectDelegates::PostLoadMapWithWorld.Remove(PostLoadHandle);
	Super::Deinitialize();
}

void UAegisFrontEndSubsystem::StartNewGame(int32 Difficulty)
{
	if (UAegisSaveSubsystem* Save = GetGameInstance()->GetSubsystem<UAegisSaveSubsystem>()) { Save->NewGame(); }
	if (UAegisDifficultySubsystem* Diff = GetGameInstance()->GetSubsystem<UAegisDifficultySubsystem>()) { Diff->SetDifficulty(Difficulty); }
	PendingLoadSlot = -1;
	UE_LOG(LogAegisFrontEnd, Log, TEXT("[FrontEnd] New game, difficulty %d"), Difficulty);
	OpenMap(FirstChapterMap);
}

int32 UAegisFrontEndSubsystem::GetLatestSlot() const
{
	const UAegisSaveSubsystem* Save = GetGameInstance()->GetSubsystem<UAegisSaveSubsystem>();
	if (!Save) { return -1; }
	int32 Best = -1;
	FDateTime BestTime = FDateTime::MinValue();
	for (int32 Slot = 0; Slot <= UAegisSaveSubsystem::AutoSlot; ++Slot)
	{
		const FAegisSaveSlotInfo Info = Save->GetSlotInfo(Slot);
		if (Info.bExists && Info.SavedAt > BestTime) { BestTime = Info.SavedAt; Best = Slot; }
	}
	return Best;
}

bool UAegisFrontEndSubsystem::LoadSlot(int32 Slot)
{
	const FString Name = UAegisSaveSubsystem::SlotName(Slot);
	const UAegisSaveGame* Data = Cast<UAegisSaveGame>(UGameplayStatics::LoadGameFromSlot(Name, 0));
	if (!Data || Data->ChapterMap.IsNone())
	{
		UE_LOG(LogAegisFrontEnd, Warning, TEXT("[FrontEnd] Slot %d has no chapter map"), Slot);
		return false;
	}
	PendingLoadSlot = Slot;
	PendingTries = 0;
	UE_LOG(LogAegisFrontEnd, Log, TEXT("[FrontEnd] Load slot %d -> %s"), Slot, *Data->ChapterMap.ToString());
	OpenMap(Data->ChapterMap.ToString());
	return true;
}

void UAegisFrontEndSubsystem::ReturnToMainMenu()
{
	PendingLoadSlot = -1;
	OpenMap(MainMenuMap);
}

FString UAegisFrontEndSubsystem::GetNextChapterMap() const
{
	const int32 Current = GetChapterInfo(FString()).Number;
	if (Current <= 0 || Current >= LastChapter) { return FString(); }
	const FString Prefix = FString::Printf(TEXT("L_Ch%d_"), Current + 1);
	IAssetRegistry& Registry = FModuleManager::LoadModuleChecked<FAssetRegistryModule>(TEXT("AssetRegistry")).Get();
	TArray<FAssetData> Maps;
	Registry.GetAssetsByPath(FName(TEXT("/Game/Aegis/Levels")), Maps, /*bRecursive*/ true);
	for (const FAssetData& A : Maps)
	{
		if (A.AssetClassPath == UWorld::StaticClass()->GetClassPathName() && A.AssetName.ToString().StartsWith(Prefix))
		{
			return A.PackageName.ToString();
		}
	}
	return FString();
}

void UAegisFrontEndSubsystem::FinishGame()
{
	if (UAegisDifficultySubsystem* D = UAegisDifficultySubsystem::Get(this)) { D->SetGameFinished(true); }
	PendingLoadSlot = -1;
	bCreditsPending = true;
	bTitleSeen = true;
	OpenMap(FPackageName::DoesPackageExist(EndMenuMap) ? EndMenuMap : MainMenuMap);
}

void UAegisFrontEndSubsystem::OpenNextChapter()
{
	const int32 Current = GetChapterInfo(FString()).Number;
	if (Current >= LastChapter)
	{
		if (UAegisDifficultySubsystem* D = UAegisDifficultySubsystem::Get(this)) { D->SetGameFinished(true); }
	}
	const FString Next = GetNextChapterMap();
	PendingLoadSlot = -1;
	// The player's weapons, ammo and vitals go with him (GDD §7.2: the Breacher from Chapter 1 is Chapter 2's main weapon).
	if (!Next.IsEmpty())
	{
		UWorld* World = GetGameInstance()->GetWorld();
		UAegisSaveSubsystem* Save = GetGameInstance()->GetSubsystem<UAegisSaveSubsystem>();
		AAegisPlayerCharacter* Player = World ? Cast<AAegisPlayerCharacter>(UGameplayStatics::GetPlayerCharacter(World, 0)) : nullptr;
		if (Save && Player) { Save->CaptureCarryOver(Player); }
	}
	OpenMap(Next.IsEmpty() ? FString(MainMenuMap) : Next);
}

void UAegisFrontEndSubsystem::QuitGame()
{
	UWorld* World = GetGameInstance()->GetWorld();
	UKismetSystemLibrary::QuitGame(World, World ? World->GetFirstPlayerController() : nullptr, EQuitPreference::Quit, false);
}

FAegisChapterInfo UAegisFrontEndSubsystem::GetChapterInfo(const FString& MapPackage) const
{
	FString Map = MapPackage;
	if (Map.IsEmpty())
	{
		const UWorld* World = GetGameInstance()->GetWorld();
		Map = World ? UWorld::RemovePIEPrefix(World->GetOutermost()->GetName()) : FString();
	}

	// Chapter 4 ends the story: the headquarters of GDD §7.5 stands on top of the ocean platform (Nebil 22.12.2026).
	struct FRow { const TCHAR* Key; int32 Number; const TCHAR* Title; const TCHAR* Location; };
	static const FRow Rows[] = {
		{ TEXT("L_Ch1"), 1, TEXT("RUSTY RAIN"),            TEXT("Abandoned container port  //  midnight") },
		{ TEXT("L_Ch2"), 2, TEXT("WHITE SILENCE"),         TEXT("Siberian cryogenic foundry  //  underground") },
		{ TEXT("L_Ch3"), 3, TEXT("CRIMSON TEMPLE"),        TEXT("Gobi Desert dig site  //  noon") },
		{ TEXT("L_Ch4"), 4, TEXT("NEON ABATTOIR"),         TEXT("Helios ocean platform  //  storm") },
	};
	FAegisChapterInfo Info;
	for (const FRow& R : Rows)
	{
		if (Map.Contains(R.Key))
		{
			Info.Number = R.Number;
			Info.Title = FText::FromString(R.Title);
			Info.Location = FText::FromString(R.Location);
			break;
		}
	}
	return Info;
}

void UAegisFrontEndSubsystem::OpenMap(const FString& MapPackage)
{
	LoadingTarget = MapPackage;
	UWorld* World = GetGameInstance()->GetWorld();
	if (!World) { return; }
	UGameplayStatics::SetGamePaused(World, false);
	UGameplayStatics::OpenLevel(World, FName(*MapPackage));
}

void UAegisFrontEndSubsystem::HandlePreLoadMap(const FString& MapName)
{
	// The movie player loading screen only exists outside the editor (PIE loads maps without it).
	if (GIsEditor || IsRunningDedicatedServer() || !IsMoviePlayerEnabled()) { return; }
	const FString Target = LoadingTarget.IsEmpty() ? MapName : LoadingTarget;
	LoadingTarget.Reset();

	FLoadingScreenAttributes Attr;
	Attr.bAutoCompleteWhenLoadingCompletes = true;
	Attr.bWaitForManualStop = false;
	Attr.MinimumLoadingScreenDisplayTime = 1.5f;
	Attr.WidgetLoadingScreen = SNew(SAegisLoadingScreen).Chapter(GetChapterInfo(Target)).IsMenu(Target.Contains(TEXT("L_MainMenu")));
	GetMoviePlayer()->SetupLoadingScreen(Attr);
}

void UAegisFrontEndSubsystem::HandlePostLoadMap(UWorld* World)
{
	static bool bGpuApplied = false;
	if (!bGpuApplied) { bGpuApplied = true; UAegisGpuFeatures::Apply(); }
	if (!World || PendingLoadSlot < 0) { return; }
	PendingWorld = World;
	PendingTries = 0;
	World->GetTimerManager().SetTimer(PendingTimer, FTimerDelegate::CreateUObject(this, &UAegisFrontEndSubsystem::TryApplyPendingLoad), 0.1f, true);
}

void UAegisFrontEndSubsystem::TryApplyPendingLoad()
{
	UWorld* World = PendingWorld.Get();
	if (!World || PendingLoadSlot < 0) { return; }
	AAegisPlayerCharacter* Player = Cast<AAegisPlayerCharacter>(UGameplayStatics::GetPlayerCharacter(World, 0));
	if (!Player && ++PendingTries < 100) { return; }   // wait up to 10 s for the pawn
	World->GetTimerManager().ClearTimer(PendingTimer);

	const int32 Slot = PendingLoadSlot;
	PendingLoadSlot = -1;
	UAegisSaveSubsystem* Save = GetGameInstance()->GetSubsystem<UAegisSaveSubsystem>();
	const bool bOk = Player && Save && Save->LoadFromSlot(Slot, Player);
	UE_LOG(LogAegisFrontEnd, Log, TEXT("[FrontEnd] Applied slot %d: %s"), Slot, bOk ? TEXT("ok") : TEXT("FAILED"));
}
