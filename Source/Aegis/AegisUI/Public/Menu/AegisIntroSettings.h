// GDD §12 Menus · not in GDD (Emrecan 22.12.2026): numbers and texts of the opening sequence (Project Settings > Game > Aegis Opening).

#pragma once

#include "CoreMinimal.h"
#include "Engine/DeveloperSettings.h"
#include "AegisIntroSettings.generated.h"

class USoundBase;

/** One camera move of the opening: from the level camera with tag From to the one with tag To, with a line of text. */
USTRUCT()
struct FAegisIntroShot
{
	GENERATED_BODY()
	UPROPERTY(EditAnywhere, Config, Category = "Opening") FName From;
	UPROPERTY(EditAnywhere, Config, Category = "Opening") FName To;
	UPROPERTY(EditAnywhere, Config, Category = "Opening", meta = (ClampMin = "0.2", Units = "s")) float Seconds = 2.8f;
	/** Small line (place, unit) and the sentence under it. */
	UPROPERTY(EditAnywhere, Config, Category = "Opening") FText Kicker;
	UPROPERTY(EditAnywhere, Config, Category = "Opening") FText Line;
};

UCLASS(Config = Game, DefaultConfig, meta = (DisplayName = "Aegis Opening"))
class AEGISUI_API UAegisIntroSettings : public UDeveloperSettings
{
	GENERATED_BODY()

public:
	UAegisIntroSettings();
	static const UAegisIntroSettings* Get() { return GetDefault<UAegisIntroSettings>(); }
	virtual FName GetCategoryName() const override { return TEXT("Game"); }

	UPROPERTY(EditAnywhere, Config, Category = "Opening") bool bPlayOpening = true;
	UPROPERTY(EditAnywhere, Config, Category = "Opening") FText TeamKicker;
	UPROPERTY(EditAnywhere, Config, Category = "Opening") TArray<FText> TeamNames;
	UPROPERTY(EditAnywhere, Config, Category = "Opening") FText EngineLine;
	/** Black before the team card, length of the card. */
	UPROPERTY(EditAnywhere, Config, Category = "Opening", meta = (ClampMin = "0", Units = "s")) float StartBlack = 0.7f;
	UPROPERTY(EditAnywhere, Config, Category = "Opening", meta = (ClampMin = "0.5", Units = "s")) float TeamSeconds = 3.5f;
	UPROPERTY(EditAnywhere, Config, Category = "Opening") TArray<FAegisIntroShot> Shots;
	/** The countdown alone on black, right before zero. */
	UPROPERTY(EditAnywhere, Config, Category = "Opening", meta = (ClampMin = "0", Units = "s")) float CountdownSeconds = 1.6f;
	/** The logo stays this long after zero; the last part of it fades into the title. */
	UPROPERTY(EditAnywhere, Config, Category = "Opening", meta = (ClampMin = "0.5", Units = "s")) float LogoSeconds = 3.9f;
	UPROPERTY(EditAnywhere, Config, Category = "Opening", meta = (ClampMin = "0.1", Units = "s")) float LogoFade = 1.0f;
	/** The whole sound of the sequence in one file (Tools/Content/make_intro_sfx.py is cut to these times). */
	UPROPERTY(EditAnywhere, Config, Category = "Opening") TSoftObjectPtr<USoundBase> Sound;
	UPROPERTY(EditAnywhere, Config, Category = "Opening", meta = (ClampMin = "0", ClampMax = "2")) float SoundVolume = 0.65f;

	/** Seconds from the start to the first shot / to zero / to the end. */
	float ShotsStart() const { return StartBlack + TeamSeconds; }
	float ZeroTime() const;
	float EndTime() const { return ZeroTime() + LogoSeconds; }
};
