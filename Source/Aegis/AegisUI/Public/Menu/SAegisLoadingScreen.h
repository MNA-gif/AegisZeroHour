// GDD §12 Menus · loading screen (movie player, packaged / standalone builds): chapter card, a rotating tip, spinner.

#pragma once

#include "CoreMinimal.h"
#include "Menu/AegisFrontEndSubsystem.h"
#include "Widgets/SCompoundWidget.h"

class AEGISUI_API SAegisLoadingScreen : public SCompoundWidget
{
public:
	SLATE_BEGIN_ARGS(SAegisLoadingScreen) : _IsMenu(false) {}
		SLATE_ARGUMENT(FAegisChapterInfo, Chapter)
		SLATE_ARGUMENT(bool, IsMenu)
	SLATE_END_ARGS()

	void Construct(const FArguments& InArgs);

	/** Gameplay tips (GDD §4: movement, Chrono, glory kills, loot, stealth). */
	static const TArray<FText>& Tips();

private:
	int32 TipIndex = 0;
};
