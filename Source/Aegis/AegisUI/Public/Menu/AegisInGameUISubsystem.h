// GDD §12 Menus / §4.14 Chapter report · UAegisInGameUISubsystem: the full-screen menus of a chapter level.
// Opens the pause menu on Esc / P / gamepad Start (not while a workbench is open: Esc closes the bench there), pauses the game,
// and shows the end-of-chapter report (AAegisChapterExit) before the next chapter opens.
// AAegisChapterExit: the trigger at the end of a chapter level.

#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "Subsystems/WorldSubsystem.h"
#include "AegisInGameUISubsystem.generated.h"

class SAegisPauseMenu;
class SAegisChapterReport;
class UBoxComponent;

UCLASS()
class AEGISUI_API UAegisInGameUISubsystem : public UTickableWorldSubsystem
{
	GENERATED_BODY()

public:
	UFUNCTION(BlueprintPure, Category = "Aegis|UI", meta = (WorldContext = "WorldContext"))
	static UAegisInGameUISubsystem* Get(const UObject* WorldContext);

	virtual bool ShouldCreateSubsystem(UObject* Outer) const override;
	virtual void Initialize(FSubsystemCollectionBase& Collection) override;
	virtual void Deinitialize() override;
	virtual void Tick(float DeltaTime) override;
	virtual bool IsTickableWhenPaused() const override { return true; }
	virtual TStatId GetStatId() const override { RETURN_QUICK_DECLARE_CYCLE_STAT(UAegisInGameUISubsystem, STATGROUP_Tickables); }

	/** GDD §19.6: the controls card in play (H toggles it; Chapter 1 opens it by itself at the start). */
	UFUNCTION(BlueprintCallable, Category = "Aegis|UI") void ShowControls(bool bShow);
	UFUNCTION(BlueprintPure, Category = "Aegis|UI") bool IsControlsShown() const;
	UFUNCTION(BlueprintPure, Category = "Aegis|UI") TArray<FString> GetControlRows() const;
	UFUNCTION(BlueprintPure, Category = "Aegis|UI") int32 GetControlsDone() const;
	/** The Chrono-Reflex reminder on screen now ("" = none), and how many came up in this level. */
	UFUNCTION(BlueprintPure, Category = "Aegis|UI") FString GetKeyHint() const;
	UFUNCTION(BlueprintPure, Category = "Aegis|UI") int32 GetKeyHintCount() const { return ChronoHints; }
	UFUNCTION(BlueprintCallable, Category = "Aegis|UI") bool OpenPauseMenu();
	/** Plays the close animation (the game resumes when it ends). */
	UFUNCTION(BlueprintCallable, Category = "Aegis|UI") void ClosePauseMenu();
	UFUNCTION(BlueprintPure, Category = "Aegis|UI") bool IsPauseMenuOpen() const;

	/** Chapter done: pauses the game and shows the report; CONTINUE opens the next chapter (or the main menu). */
	UFUNCTION(BlueprintCallable, Category = "Aegis|UI") bool ShowChapterReport();
	UFUNCTION(BlueprintPure, Category = "Aegis|UI") bool IsReportOpen() const { return Report.IsValid(); }

	// ---------- Tests / automation (Python) ----------
	UFUNCTION(BlueprintPure, Category = "Aegis|UI") int32 GetPauseScreen() const;
	UFUNCTION(BlueprintPure, Category = "Aegis|UI") TArray<FString> GetPauseEntries() const;
	UFUNCTION(BlueprintCallable, Category = "Aegis|UI") bool PauseActivate(const FString& Label);
	UFUNCTION(BlueprintCallable, Category = "Aegis|UI") void PauseBack();
	/** First call: skips the report animation; second call: CONTINUE. */
	UFUNCTION(BlueprintCallable, Category = "Aegis|UI") void ReportAdvance();

	/** Called by the Slate input pre-processor for every key press, before focus routing (so Esc works in PIE too,
	 *  and the menu keys work whatever has focus). Returns true when the key was used. */
	bool HandleMenuKey(const FKey& Key);

private:
	APlayerController* LocalPC() const;
	bool CanOpenPause() const;
	void HandlePauseClosed();
	void HandleReportContinue();
	void EnterMenuMode(TSharedRef<SWidget> Focus);
	void LeaveMenuMode();

	TSharedPtr<SAegisPauseMenu> Pause;
	TSharedPtr<SAegisChapterReport> Report;
	void UpdateControls(float DeltaTime);
	void ShowKeyHint(const FText& Title, const FText& Line, float Seconds);
	void RemoveWidget(TSharedPtr<class SWidget>& Holder);
	TSharedPtr<class SAegisControlsCard> Card;
	TSharedPtr<class SWidget> CardHolder;
	TSharedPtr<class SAegisKeyHint> Hint;
	TSharedPtr<class SWidget> HintHolder;
	float LevelTime = 0.f;       // s with a living pawn, not paused
	float SinceHint = 1000.f;
	int32 ChronoHints = 0;
	int32 ChronoUses = 0;
	bool bChronoWasActive = false;
	bool bReadyHintGiven = false;
	bool bCardOffered = false;
	bool bBenchWasOpen = false;
	TSharedPtr<class FAegisMenuKeyProcessor> KeyProcessor;
	double LastClosed = -100.0;
};

/** Put one at the end of a chapter level: the player walking in ends the chapter (report, then the next chapter). */
UCLASS()
class AEGISUI_API AAegisChapterExit : public AActor
{
	GENERATED_BODY()

public:
	AAegisChapterExit();

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Aegis|Chapter") TObjectPtr<UBoxComponent> Trigger;

	/** Seconds between walking in and the report (lets the moment land). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Aegis|Chapter") float Delay = 0.6f;

	/** Walking in does nothing while locked (a scene like AAegisHelipadScene runs and ends the chapter itself). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Aegis|Chapter") bool bLocked = false;

	/** Ends the chapter now (tests, scripted endings). */
	UFUNCTION(BlueprintCallable, Category = "Aegis|Chapter") void EndChapter();
	UFUNCTION(BlueprintPure, Category = "Aegis|Chapter") bool HasFired() const { return bFired; }

protected:
	UFUNCTION() void HandleOverlap(UPrimitiveComponent* OverlappedComponent, AActor* OtherActor, UPrimitiveComponent* OtherComp, int32 OtherBodyIndex, bool bFromSweep, const FHitResult& SweepResult);

private:
	bool bFired = false;
	FTimerHandle Timer;
};
