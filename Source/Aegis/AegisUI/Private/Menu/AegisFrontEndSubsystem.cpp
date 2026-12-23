// GDD §12 Menus / §4.15 Save · UAegisFrontEndSubsystem (see header).

#include "Menu/AegisFrontEndSubsystem.h"
#include "Algo/Reverse.h"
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
#include "Engine/AssetManager.h"
#include "Engine/GameInstance.h"
#include "Engine/GameViewportClient.h"
#include "Engine/StreamableManager.h"
#include "Engine/Texture2D.h"
#include "Engine/World.h"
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
	if (LoadTicker.IsValid()) { FTSTicker::GetCoreTicker().RemoveTicker(LoadTicker); LoadTicker.Reset(); }
	HideLoadingScreen();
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

// =====================================================================================================================
// Loading (GDD §21.12)
// =====================================================================================================================

namespace AegisLoad
{
	/** Shares of the bar: streaming, opening the map, its first frames. */
	constexpr float AssetsShare = 0.86f, WorldShare = 0.95f;
	/** Nobody can read the name of a chapter in half a second. */
	constexpr float MinSeconds = 3.2f, MaxStreamSeconds = 90.f, MaxSettleSeconds = 6.f, FadeSeconds = 0.6f;
	constexpr int32 GroupSize = 24, GroupsAtOnce = 6;

	/** Everything the map needs, also through other assets: with many small steps the bar moves instead of standing still for seconds. */
	TArray<FSoftObjectPath> AssetsOf(const FString& MapPackage)
	{
		TArray<FSoftObjectPath> Out;
		IAssetRegistry& AR = FModuleManager::LoadModuleChecked<FAssetRegistryModule>("AssetRegistry").Get();
		TArray<FName> Packages = { FName(*MapPackage) };
		TSet<FName> Seen(Packages);
		for (int32 i = 0; i < Packages.Num() && i < 8000; ++i)
		{
			const FName P = Packages[i];
			TArray<FName> Next;
			AR.GetDependencies(P, Next, UE::AssetRegistry::EDependencyCategory::Package, UE::AssetRegistry::EDependencyQuery::Hard);
			for (const FName& N : Next)
			{
				const FString Name = N.ToString();
				if (Name.StartsWith(TEXT("/Script/")) || Name.StartsWith(TEXT("/Engine/")) || Seen.Contains(N)) { continue; }
				Seen.Add(N);
				Packages.Add(N);
			}
			if (i == 0) { continue; }
			TArray<FAssetData> Assets;
			AR.GetAssetsByPackageName(P, Assets, true);
			for (const FAssetData& A : Assets)
			{
				if (A.IsUAsset() && !A.IsInstanceOf(UWorld::StaticClass())) { Out.Add(A.GetSoftObjectPath()); }
			}
		}
		return Out;
	}
}

float UAegisFrontEndSubsystem::GetLoadProgress() { return SAegisLoadingScreen::State().Progress.load(); }

UTexture2D* UAegisFrontEndSubsystem::LoadingPicture(const FString& MapPackage)
{
	const int32 Chapter = GetChapterInfo(MapPackage).Number;
	const FString Name = Chapter > 0 ? FString::Printf(TEXT("T_Loading_Ch%d"), Chapter) : FString(TEXT("T_Loading_Menu"));
	const FString Path = TEXT("/Game/Aegis/UI/Loading/") + Name;
	LoadPicture = FPackageName::DoesPackageExist(Path) ? LoadObject<UTexture2D>(nullptr, *(Path + TEXT(".") + Name)) : nullptr;
	if (LoadPicture)
	{
		LoadPicture->SetForceMipLevelsToBeResident(30.f);
		LoadPicture->WaitForStreaming();
	}
	return LoadPicture;
}

void UAegisFrontEndSubsystem::ShowLoadingScreen(const FString& MapPackage)
{
	HideLoadingScreen();
	FAegisLoadState& S = SAegisLoadingScreen::State();
	S.Progress = 0.f; S.Loaded = 0; S.Total = 0; S.Stage = 0; S.Opacity = 1.f;
	S.StartTime = FPlatformTime::Seconds();
	S.FirstTip = FMath::RandHelper(SAegisLoadingScreen::Tips().Num());
	UTexture2D* Picture = LoadingPicture(MapPackage);
	if (UGameViewportClient* VC = GetGameInstance()->GetGameViewportClient())
	{
		LoadWidget = SNew(SAegisLoadingScreen).Chapter(GetChapterInfo(MapPackage)).IsMenu(MapPackage.Contains(TEXT("L_MainMenu"))).Picture(Picture);
		VC->AddViewportWidgetContent(LoadWidget.ToSharedRef(), 10000);
		LoadViewport = VC;
	}
}

void UAegisFrontEndSubsystem::HideLoadingScreen()
{
	if (LoadWidget.IsValid() && LoadViewport.IsValid()) { LoadViewport->RemoveViewportWidgetContent(LoadWidget.ToSharedRef()); }
	LoadWidget.Reset();
}

void UAegisFrontEndSubsystem::OpenMap(const FString& MapPackage)
{
	UWorld* World = GetGameInstance()->GetWorld();
	if (!World || Load == ELoad::Assets) { return; }
	LoadingTarget = MapPackage;
	ShowLoadingScreen(MapPackage);
	// The old level stands still behind the picture: nobody is shot while the next one loads.
	UGameplayStatics::SetGamePaused(World, true);
	Load = ELoad::Assets;
	LoadTime = 0.f;
	LoadQueue = AegisLoad::AssetsOf(MapPackage);
	Algo::Reverse(LoadQueue);   // what others are built from comes first
	LoadNext = 0;
	LoadHandles.Reset();
	SAegisLoadingScreen::State().Total = LoadQueue.Num();
	UE_LOG(LogAegisFrontEnd, Log, TEXT("[FrontEnd] Loading %s: %d assets to stream"), *MapPackage, LoadQueue.Num());
	if (!LoadTicker.IsValid()) { LoadTicker = FTSTicker::GetCoreTicker().AddTicker(FTickerDelegate::CreateUObject(this, &UAegisFrontEndSubsystem::TickLoad)); }
}

bool UAegisFrontEndSubsystem::TickLoad(float Dt)
{
	FAegisLoadState& S = SAegisLoadingScreen::State();
	LoadTime += Dt;
	const float Up = float(FPlatformTime::Seconds() - S.StartTime);
	UWorld* World = GetGameInstance()->GetWorld();
	if (Load == ELoad::Assets)
	{
		// In small groups, a few at a time: one large request reports nothing for many seconds and then everything at once.
		int32 Done = 0, Active = 0;
		const int32 Total = LoadQueue.Num();
		for (const TSharedPtr<FStreamableHandle>& H : LoadHandles)
		{
			if (!H.IsValid()) { continue; }
			int32 Loaded = 0, Wanted = 0;
			H->GetLoadedCount(Loaded, Wanted);
			const bool bOver = H->HasLoadCompleted() || H->WasCanceled();
			Done += bOver ? Wanted : Loaded;
			Active += bOver ? 0 : 1;
		}
		while (Active < AegisLoad::GroupsAtOnce && LoadNext < Total)
		{
			TArray<FSoftObjectPath> Group;
			for (; LoadNext < Total && Group.Num() < AegisLoad::GroupSize; ++LoadNext) { Group.Add(LoadQueue[LoadNext]); }
			LoadHandles.Add(UAssetManager::GetStreamableManager().RequestAsyncLoad(Group, FStreamableDelegate(), FStreamableManager::AsyncLoadHighPriority, true, false, TEXT("AegisChapter")));
			++Active;
		}
		S.Loaded = Done;
		const bool bDone = (Active == 0 && LoadNext >= Total) || LoadTime > AegisLoad::MaxStreamSeconds;
		// With warm files the streaming is over at once: the picture still gets its moment, and the bar runs with it.
		const float Real = bDone ? 1.f : float(Done) / FMath::Max(1, Total);
		S.Progress = AegisLoad::AssetsShare * FMath::Min(Real, Up / (AegisLoad::MinSeconds * 0.7f));
		if (bDone && Up >= AegisLoad::MinSeconds * 0.7f && World)
		{
			UE_LOG(LogAegisFrontEnd, Log, TEXT("[FrontEnd] %d of %d assets after %.1f s, opening the map"), Done, Total, Up);
			S.Loaded = Total;
			S.Progress = AegisLoad::AssetsShare;
			S.Stage = 1;
			Load = ELoad::Opening;
			LoadTime = 0.f;
			GoodFrames = 0;
		}
		return true;
	}
	if (Load == ELoad::Opening)
	{
		// One frame with the new stage on the screen, then the map opens (HandlePostLoadMap goes on).
		if (++GoodFrames == 3 && World)
		{
			UGameplayStatics::SetGamePaused(World, false);
			UGameplayStatics::OpenLevel(World, FName(*LoadingTarget));
		}
		else if (LoadTime > 60.f) { Load = ELoad::Settling; LoadTime = 0.f; }   // the map could not be opened: never leave the picture up
		return true;
	}
	if (Load == ELoad::Settling)
	{
		// Shaders, textures and the first spawns make long frames: the picture stays until the game runs smoothly.
		S.Stage = 2;
		GoodFrames = Dt < 0.05f ? GoodFrames + 1 : 0;
		const bool bReady = (GoodFrames >= 20 && PendingLoadSlot < 0 && Up >= AegisLoad::MinSeconds) || LoadTime > AegisLoad::MaxSettleSeconds;
		if (!bReady && S.Opacity.load() >= 1.f)
		{
			// Nothing happens behind the picture: the first enemies, lines and title cards wait. (A save is applied by a world timer, so not then.)
			if (World && PendingLoadSlot < 0 && LoadTime > 0.3f) { UGameplayStatics::SetGamePaused(World, true); bSettlePause = true; }
			S.Progress = FMath::Max(S.Progress.load(), FMath::Lerp(AegisLoad::WorldShare, 0.99f, FMath::Clamp(FMath::Max(GoodFrames / 20.f, LoadTime / AegisLoad::MaxSettleSeconds), 0.f, 1.f)));
			return true;
		}
		if (bSettlePause && World) { UGameplayStatics::SetGamePaused(World, false); }
		bSettlePause = false;
		S.Progress = 1.f;
		S.Opacity = FMath::Max(0.f, S.Opacity.load() - Dt / AegisLoad::FadeSeconds);
		if (S.Opacity.load() > 0.f) { return true; }
	}
	Load = ELoad::None;
	HideLoadingScreen();
	LoadHandles.Reset();
	LoadQueue.Reset();
	LoadPicture = nullptr;
	LoadTicker.Reset();
	return false;
}

void UAegisFrontEndSubsystem::HandlePreLoadMap(const FString& MapName)
{
	// The game thread stands still while a map opens. The movie player goes on drawing the same picture from another thread; it only
	// exists outside the editor (in PIE the viewport widget keeps its last frame).
	if (GIsEditor || IsRunningDedicatedServer() || !IsMoviePlayerEnabled()) { return; }
	const FString Target = LoadingTarget.IsEmpty() ? MapName : LoadingTarget;
	if (Load == ELoad::None)
	{
		// Opened without the front end (first map of the game, console): no streaming before it.
		FAegisLoadState& S = SAegisLoadingScreen::State();
		S.StartTime = FPlatformTime::Seconds();
		S.Progress = AegisLoad::AssetsShare; S.Stage = 1; S.Opacity = 1.f;
		LoadingPicture(Target);
	}
	FLoadingScreenAttributes Attr;
	Attr.bAutoCompleteWhenLoadingCompletes = true;
	Attr.bWaitForManualStop = false;
	Attr.MinimumLoadingScreenDisplayTime = Load == ELoad::None ? 1.5f : 0.f;
	Attr.WidgetLoadingScreen = SNew(SAegisLoadingScreen).Chapter(GetChapterInfo(Target)).IsMenu(Target.Contains(TEXT("L_MainMenu"))).Picture(LoadPicture);
	GetMoviePlayer()->SetupLoadingScreen(Attr);
}

void UAegisFrontEndSubsystem::HandlePostLoadMap(UWorld* World)
{
	static bool bGpuApplied = false;
	if (!bGpuApplied) { bGpuApplied = true; UAegisGpuFeatures::Apply(); }
	LoadingTarget.Reset();
	if (Load == ELoad::Opening)
	{
		Load = ELoad::Settling;
		LoadTime = 0.f;
		GoodFrames = 0;
		SAegisLoadingScreen::State().Progress = AegisLoad::WorldShare;
	}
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
