// GDD §12 Menus / §4.15 Save · UAegisFrontEndSubsystem: the flow between the main menu and the chapters.
// New game (difficulty), continue / load a slot (opens the saved chapter map, then applies the save once the player exists),
// back to the main menu, quit, and the loading screen shown while a map loads (packaged / standalone builds).

#pragma once

#include "CoreMinimal.h"
#include "Containers/Ticker.h"
#include "Subsystems/GameInstanceSubsystem.h"
#include "AegisFrontEndSubsystem.generated.h"

/** What the loading screen and the chapter card show for a map. */
USTRUCT(BlueprintType)
struct FAegisChapterInfo
{
	GENERATED_BODY()
	UPROPERTY(BlueprintReadOnly) int32 Number = 0;          // 0 = not a chapter (menu, test map)
	UPROPERTY(BlueprintReadOnly) FText Title;               // "RUSTY RAIN"
	UPROPERTY(BlueprintReadOnly) FText Location;            // "Abandoned container port - midnight"
};

UCLASS()
class AEGISUI_API UAegisFrontEndSubsystem : public UGameInstanceSubsystem
{
	GENERATED_BODY()

public:
	UFUNCTION(BlueprintPure, Category = "Aegis|FrontEnd", meta = (WorldContext = "WorldContext"))
	static UAegisFrontEndSubsystem* Get(const UObject* WorldContext);

	virtual void Initialize(FSubsystemCollectionBase& Collection) override;
	virtual void Deinitialize() override;

	/** Package names of the front end map and the first chapter. */
	static const TCHAR* MainMenuMap;
	static const TCHAR* FirstChapterMap;

	/** GDD §4.15: wipes the run, sets the difficulty (0 Novice .. 3 Zero Hour) and opens Chapter 1. */
	UFUNCTION(BlueprintCallable, Category = "Aegis|FrontEnd") void StartNewGame(int32 Difficulty);
	/** The newest existing save (auto or manual), -1 when there is none. */
	UFUNCTION(BlueprintPure, Category = "Aegis|FrontEnd") int32 GetLatestSlot() const;
	/** Opens the slot's chapter map; the save is applied when the player has spawned. */
	UFUNCTION(BlueprintCallable, Category = "Aegis|FrontEnd") bool LoadSlot(int32 Slot);
	UFUNCTION(BlueprintCallable, Category = "Aegis|FrontEnd") void ReturnToMainMenu();
	/** Package name of the map of the chapter after the current one ("" when it is not built yet, or after Chapter 5). */
	UFUNCTION(BlueprintPure, Category = "Aegis|FrontEnd") FString GetNextChapterMap() const;
	/** Chapter done: opens the next chapter, or the main menu when there is none (after Chapter 5 the game counts as finished). */
	UFUNCTION(BlueprintCallable, Category = "Aegis|FrontEnd") void OpenNextChapter();
	UFUNCTION(BlueprintCallable, Category = "Aegis|FrontEnd") void QuitGame();

	/** Chapter number / title / location for a map package name ("/Game/..."), or the current map when empty. */
	UFUNCTION(BlueprintPure, Category = "Aegis|FrontEnd") FAegisChapterInfo GetChapterInfo(const FString& MapPackage) const;

	/** The title screen ("press any key") is shown once per run; after that the menu opens on the main list. */
	bool HasSeenTitle() const { return bTitleSeen; }
	void MarkTitleSeen() { bTitleSeen = true; }
	/** The story is over: the game counts as finished and the menu level opens on the credits. */
	void FinishGame();
	/** True once after FinishGame. */
	bool TakeCredits() { const bool b = bCreditsPending; bCreditsPending = false; return b; }

	/** Tests: is the loading screen up, and how far is it. */
	UFUNCTION(BlueprintPure, Category = "Aegis|FrontEnd") bool IsLoadingMap() const { return Load != ELoad::None; }
	UFUNCTION(BlueprintPure, Category = "Aegis|FrontEnd") static float GetLoadProgress();
	/** Tests: loads a map the way the menu does. */
	UFUNCTION(BlueprintCallable, Category = "Aegis|FrontEnd") void TravelTo(const FString& MapPackage) { OpenMap(MapPackage); }

	/** Slot waiting to be applied after the next map load (-1 = none; tests). */
	int32 GetPendingLoadSlot() const { return PendingLoadSlot; }

private:
	/** GDD §21.12: the loading screen comes up, everything the map needs is streamed in (real progress), then the map opens. */
	void OpenMap(const FString& MapPackage);
	bool TickLoad(float DeltaSeconds);
	void ShowLoadingScreen(const FString& MapPackage);
	void HideLoadingScreen();
	class UTexture2D* LoadingPicture(const FString& MapPackage);
	void HandlePreLoadMap(const FString& MapName);
	void HandlePostLoadMap(UWorld* World);
	void TryApplyPendingLoad();

	int32 PendingLoadSlot = -1;
	int32 PendingTries = 0;
	bool bTitleSeen = false;
	bool bCreditsPending = false;
	enum class ELoad : uint8 { None, Assets, Opening, Settling };
	ELoad Load = ELoad::None;
	float LoadTime = 0.f;
	int32 GoodFrames = 0;
	bool bSettlePause = false;
	FTSTicker::FDelegateHandle LoadTicker;
	TArray<TSharedPtr<struct FStreamableHandle>> LoadHandles;
	TArray<FSoftObjectPath> LoadQueue;
	int32 LoadNext = 0;
	TSharedPtr<class SAegisLoadingScreen> LoadWidget;
	TWeakObjectPtr<class UGameViewportClient> LoadViewport;
	UPROPERTY(Transient) TObjectPtr<class UTexture2D> LoadPicture;
	FString LoadingTarget;
	FTimerHandle PendingTimer;
	TWeakObjectPtr<UWorld> PendingWorld;
	FDelegateHandle PreLoadHandle;
	FDelegateHandle PostLoadHandle;
};
