// GDD §12 Menus · not in GDD (Emrecan 22.12.2026): the opening sequence before the title screen. A countdown runs through a team card and three
// camera shots of the port and the Valkyrie suit; at zero the Aegis logo draws itself. Any key skips it. Numbers: UAegisIntroSettings.

#pragma once

#include "CoreMinimal.h"
#include "Widgets/SLeafWidget.h"

class AEGISUI_API SAegisIntro : public SLeafWidget
{
public:
	SLATE_BEGIN_ARGS(SAegisIntro) {}
	SLATE_END_ARGS()

	void Construct(const FArguments& InArgs);
	virtual void Tick(const FGeometry& Geo, const double Time, const float Delta) override;
	virtual int32 OnPaint(const FPaintArgs& Args, const FGeometry& Geo, const FSlateRect& Cull, FSlateWindowElementList& Out, int32 Layer, const FWidgetStyle& Style, bool bParentEnabled) const override;
	virtual FVector2D ComputeDesiredSize(float) const override { return FVector2D(1920.0, 1080.0); }

	bool IsPlaying() const { return bPlaying; }
	/** The first frames after the start are one long load: the clock starts when the frame rate is steady. */
	bool HasStarted() const { return bStarted; }
	float GetTime() const { return Clock; }
	bool IsPastZero() const;
	/** The camera shot that is up (-1 = none) and how far it is (0..1). */
	int32 GetShot(float& OutAlpha) const;
	void Skip() { bPlaying = false; }
	/** Test: jump to a moment. */
	void Seek(float Seconds) { Clock = Seconds; bStarted = true; }

private:
	float Clock = 0.f;
	int32 SteadyFrames = 0;
	float Waited = 0.f;
	bool bStarted = false;
	bool bPlaying = true;
};
