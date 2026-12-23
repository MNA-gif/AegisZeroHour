// GDD §12 Menus, §21.12 · loading screen: picture of the chapter, its name, changing tips and the real progress.
// The same widget is shown twice: over the viewport while the assets stream in (works in PIE too), and by the movie player
// while the map itself is opened (packaged / standalone builds; drawn on the loading thread, so it reads only FAegisLoadState).

#pragma once

#include "CoreMinimal.h"
#include "Menu/AegisFrontEndSubsystem.h"
#include "Styling/SlateBrush.h"
#include "Widgets/SLeafWidget.h"
#include <atomic>

/** What the loading screen shows; written by UAegisFrontEndSubsystem on the game thread. */
struct FAegisLoadState
{
	std::atomic<float> Progress{ 0.f };		// 0..1, real: loaded assets, then the open map, then its first frames
	std::atomic<int32> Loaded{ 0 };
	std::atomic<int32> Total{ 0 };
	std::atomic<int32> Stage{ 0 };			// 0 assets, 1 world, 2 first frames
	std::atomic<float> Opacity{ 1.f };
	double StartTime = 0.0;					// both widgets continue the same picture
	int32 FirstTip = 0;
};

class AEGISUI_API SAegisLoadingScreen : public SLeafWidget
{
public:
	SLATE_BEGIN_ARGS(SAegisLoadingScreen) : _IsMenu(false), _Picture(nullptr) {}
		SLATE_ARGUMENT(FAegisChapterInfo, Chapter)
		SLATE_ARGUMENT(bool, IsMenu)
		SLATE_ARGUMENT(class UTexture2D*, Picture)
	SLATE_END_ARGS()

	void Construct(const FArguments& InArgs);
	virtual int32 OnPaint(const FPaintArgs& Args, const FGeometry& Geo, const FSlateRect& Cull, FSlateWindowElementList& Out, int32 Layer, const FWidgetStyle& Style, bool bParentEnabled) const override;
	virtual FVector2D ComputeDesiredSize(float) const override { return FVector2D(1920.0, 1080.0); }

	/** Gameplay tips (GDD §4: movement, Chrono, glory kills, loot, stealth). */
	static const TArray<FText>& Tips();
	static FAegisLoadState& State();

	static constexpr double TipSeconds = 6.0;

private:
	FString Kicker, Title, Place;
	FSlateBrush Brush;
	bool bPicture = false;
	/** The bar never jumps: it runs after the real value. */
	mutable float Shown = 0.f;
	mutable double LastPaint = 0.0;
};
