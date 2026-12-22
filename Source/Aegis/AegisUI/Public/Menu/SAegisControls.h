// GDD §19.6 Controls (Karahan 22.12.2026) · key caps read from the real bindings:
//  - SAegisControlsCard: the list. In play it slides in at the start of Chapter 1 and ticks off every action the player has
//    tried; the pause menu shows the same list without the ticks.
//  - SAegisKeyHint: one big key with one line under the crosshair ("[Q] CHRONO-REFLEX").

#pragma once

#include "CoreMinimal.h"
#include "InputCoreTypes.h"
#include "Widgets/SCompoundWidget.h"

class APlayerController;

/** One keyboard key or mouse button drawn as a cap. */
class SAegisKeyCap : public SCompoundWidget
{
public:
	SLATE_BEGIN_ARGS(SAegisKeyCap) : _Size(16.f), _Glow(false) {}
		SLATE_ARGUMENT(FString, Label)
		SLATE_ARGUMENT(float, Size)
		SLATE_ARGUMENT(bool, Glow)
		SLATE_ATTRIBUTE(bool, Down)
	SLATE_END_ARGS()
	void Construct(const FArguments& InArgs);
};

class AEGISUI_API SAegisControlsCard : public SCompoundWidget
{
public:
	SLATE_BEGIN_ARGS(SAegisControlsCard) : _Live(false) {}
		SLATE_ARGUMENT(TWeakObjectPtr<APlayerController>, Owner)
		/** In play: slides in, ticks actions off, leaves by itself. */
		SLATE_ARGUMENT(bool, Live)
	SLATE_END_ARGS()

	void Construct(const FArguments& InArgs);
	virtual void Tick(const FGeometry& Geo, const double Time, const float Delta) override;

	void Hide() { bLeaving = true; }
	bool IsGone() const { return bLeaving && Alpha <= 0.f; }
	bool IsLeaving() const { return bLeaving; }
	int32 GetDone() const;
	/** "CHRONO-REFLEX = Q" per row (tests). */
	TArray<FString> GetRows() const;

private:
	struct FRow { FString Name; TArray<FKey> Keys; int32 Need = 1; int32 Count = 0; double DoneAt = -1.0; };
	TWeakObjectPtr<APlayerController> Owner;
	TArray<FRow> Rows;
	bool bLive = false;
	bool bLeaving = false;
	float Alpha = 0.f;
	float Shown = 0.f;
	int32 AllDoneFrames = 0;
	float AllDoneTime = 0.f;
};

class SAegisKeyHint : public SCompoundWidget
{
public:
	SLATE_BEGIN_ARGS(SAegisKeyHint) : _Seconds(6.f) {}
		SLATE_ARGUMENT(FString, Key)
		SLATE_ARGUMENT(FText, Title)
		SLATE_ARGUMENT(FText, Line)
		SLATE_ARGUMENT(float, Seconds)
	SLATE_END_ARGS()
	void Construct(const FArguments& InArgs);
	virtual void Tick(const FGeometry& Geo, const double Time, const float Delta) override;
	void Hide() { Left = FMath::Min(Left, 0.25f); }
	bool IsGone() const { return Left <= 0.f; }
	const FString& GetText() const { return Text; }

private:
	float Left = 0.f;
	float Age = 0.f;
	FString Text;
};
