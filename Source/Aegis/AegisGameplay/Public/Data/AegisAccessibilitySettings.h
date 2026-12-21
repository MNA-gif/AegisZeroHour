// GDD §13 Accessibility · UAegisAccessibilitySettings: player options (saved to GameUserSettings.ini) + UAegisAccessibilityLibrary helpers.

#pragma once

#include "CoreMinimal.h"
#include "Engine/DeveloperSettings.h"
#include "Kismet/BlueprintFunctionLibrary.h"
#include "AegisAccessibilitySettings.generated.h"

UENUM(BlueprintType)
enum class EAegisColorblindMode : uint8 { Off, Deuteranopia, Protanopia, Tritanopia };

UCLASS(Config = GameUserSettings, meta = (DisplayName = "Aegis Accessibility"))
class AEGISGAMEPLAY_API UAegisAccessibilitySettings : public UDeveloperSettings
{
	GENERATED_BODY()

public:
	/** 0 = no camera shake, 1 = normal. */
	UPROPERTY(Config, EditAnywhere, BlueprintReadWrite, Category = "Accessibility", meta = (ClampMin = "0", ClampMax = "1")) float CameraShakeScale = 1.f;
	/** 0 = no chromatic aberration (Chrono edges), 1 = normal. */
	UPROPERTY(Config, EditAnywhere, BlueprintReadWrite, Category = "Accessibility", meta = (ClampMin = "0", ClampMax = "1")) float ChromaticScale = 1.f;
	/** Fewer flashes: hit-stop, muzzle and damage flashes are reduced. */
	UPROPERTY(Config, EditAnywhere, BlueprintReadWrite, Category = "Accessibility") bool bReduceFlicker = false;
	/** 0.5 .. 1.0, only on Novice and Operator. */
	UPROPERTY(Config, EditAnywhere, BlueprintReadWrite, Category = "Accessibility", meta = (ClampMin = "0.5", ClampMax = "1")) float GameSpeed = 1.f;
	/** Violence filter: no limb gibs. */
	UPROPERTY(Config, EditAnywhere, BlueprintReadWrite, Category = "Accessibility") bool bViolenceFilter = false;
	UPROPERTY(Config, EditAnywhere, BlueprintReadWrite, Category = "Accessibility") bool bProfanityFilter = false;
	UPROPERTY(Config, EditAnywhere, BlueprintReadWrite, Category = "Accessibility") EAegisColorblindMode Colorblind = EAegisColorblindMode::Off;
	UPROPERTY(Config, EditAnywhere, BlueprintReadWrite, Category = "Accessibility") bool bSubtitles = true;
	/** GDD §13 subtitle size, background and speaker name; SFX captions with a direction arrow. */
	UPROPERTY(Config, EditAnywhere, BlueprintReadWrite, Category = "Accessibility", meta = (ClampMin = "0.75", ClampMax = "2")) float SubtitleScale = 1.f;
	UPROPERTY(Config, EditAnywhere, BlueprintReadWrite, Category = "Accessibility", meta = (ClampMin = "0", ClampMax = "1")) float SubtitleBackgroundOpacity = 0.55f;
	UPROPERTY(Config, EditAnywhere, BlueprintReadWrite, Category = "Accessibility") bool bSubtitleSpeakerNames = true;
	UPROPERTY(Config, EditAnywhere, BlueprintReadWrite, Category = "Accessibility") bool bSfxCaptions = false;
	/** GDD §13: role colours are also told apart by shape icons over enemies (always on in a colourblind mode). */
	UPROPERTY(Config, EditAnywhere, BlueprintReadWrite, Category = "Accessibility") bool bRoleIcons = false;
	UPROPERTY(Config, EditAnywhere, BlueprintReadWrite, Category = "Accessibility") bool bToggleAim = false;
	UPROPERTY(Config, EditAnywhere, BlueprintReadWrite, Category = "Accessibility") bool bToggleSlide = false;
	UPROPERTY(Config, EditAnywhere, BlueprintReadWrite, Category = "Accessibility") bool bHoldChrono = false;   // Chrono only while Q is held
	/** An objective marker on the HUD (on by default). */
	/** GDD §4.15 / §13: a checkpoint at the start of each boss phase from phase 2 on (not on Zero Hour). */
	UPROPERTY(Config, EditAnywhere, BlueprintReadWrite, Category = "Accessibility") bool bBossPhaseCheckpoints = false;
	UPROPERTY(Config, EditAnywhere, BlueprintReadWrite, Category = "Accessibility") bool bObjectiveMarker = false;   // GDD §13: off by default
};

UCLASS()
class AEGISGAMEPLAY_API UAegisAccessibilityLibrary : public UBlueprintFunctionLibrary
{
	GENERATED_BODY()

public:
	UFUNCTION(BlueprintPure, Category = "Aegis|Accessibility") static const UAegisAccessibilitySettings* Get();
	/** Writes the options to GameUserSettings.ini. */
	UFUNCTION(BlueprintCallable, Category = "Aegis|Accessibility") static void SaveOptions();
	/** Game speed after the difficulty rule: 1.0 when the difficulty does not allow slowing down. */
	UFUNCTION(BlueprintPure, Category = "Aegis|Accessibility", meta = (WorldContext = "WorldContext")) static float GetEffectiveGameSpeed(const UObject* WorldContext);
	/** Applies the effective game speed to the world (call after changing the option or the difficulty). */
	UFUNCTION(BlueprintCallable, Category = "Aegis|Accessibility", meta = (WorldContext = "WorldContext")) static void ApplyGameSpeed(const UObject* WorldContext);
	/** The one owner of the world time dilation (game-feel skill: one owner, restore the speed that was there before).
	 *  Sets it to the effective game speed times EffectScale: 1 = normal play, hit-stop and Chrono pass their own scale. */
	UFUNCTION(BlueprintCallable, Category = "Aegis|Accessibility", meta = (WorldContext = "WorldContext")) static void SetWorldTimeScale(const UObject* WorldContext, float EffectScale = 1.f);
	/** GDD §13: protanopia / deuteranopia / tritanopia correction on the whole picture (engine colour vision filter). */
	UFUNCTION(BlueprintCallable, Category = "Aegis|Accessibility") static void ApplyColorblind();
	/** The mode last handed to the renderer (tests). */
	UFUNCTION(BlueprintPure, Category = "Aegis|Accessibility") static int32 GetAppliedColorblind();
};
