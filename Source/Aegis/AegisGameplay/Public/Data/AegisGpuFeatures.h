// GDD §19.10 NVIDIA DLSS and Reflex · UAegisGpuFeatures: picks the upscaler (TSR or DLSS / DLAA) and the Reflex mode, and says
// what this PC can do. Both plugins are reached by name at runtime, so the game builds and runs without them:
//   DLSS   = NVIDIA's plugin for UE 5.8. Its licence does not allow it in a source repository, so every member installs it with
//            Tools/Setup/install_dlss.ps1 (README). Without it, or on another GPU, the game uses the engine's TSR.
//   Reflex = the plugin that ships with the engine (Win64).
// The choice is saved in UAegisUserOptions.

#pragma once

#include "CoreMinimal.h"
#include "Kismet/BlueprintFunctionLibrary.h"
#include "AegisGpuFeatures.generated.h"

UENUM(BlueprintType)
enum class EAegisUpscaler : uint8
{
	TSR,
	DLAA,
	DLSSQuality,
	DLSSBalanced,
	DLSSPerformance,
	DLSSUltraPerformance
};

UENUM(BlueprintType)
enum class EAegisReflex : uint8
{
	Off,
	On,
	OnBoost
};

UCLASS()
class AEGISGAMEPLAY_API UAegisGpuFeatures : public UBlueprintFunctionLibrary
{
	GENERATED_BODY()

public:
	/** The plugin is there and this GPU, driver and OS can run it. */
	UFUNCTION(BlueprintPure, Category = "Aegis|Gpu") static bool IsDLSSAvailable();
	UFUNCTION(BlueprintPure, Category = "Aegis|Gpu") static bool IsReflexAvailable();

	/** Why DLSS cannot be used, for the settings page (empty when it can). */
	UFUNCTION(BlueprintPure, Category = "Aegis|Gpu") static FText GetDLSSProblem();

	/** What is drawn with now: the saved choice, or TSR when DLSS is missing. */
	UFUNCTION(BlueprintPure, Category = "Aegis|Gpu") static EAegisUpscaler GetUpscaler();
	UFUNCTION(BlueprintCallable, Category = "Aegis|Gpu") static void SetUpscaler(EAegisUpscaler Mode);

	/** Render resolution of a mode in % of the screen, as the plugin asks for it. */
	UFUNCTION(BlueprintPure, Category = "Aegis|Gpu") static float GetUpscalerScreenPercentage(EAegisUpscaler Mode);

	UFUNCTION(BlueprintPure, Category = "Aegis|Gpu") static EAegisReflex GetReflex();
	UFUNCTION(BlueprintCallable, Category = "Aegis|Gpu") static void SetReflex(EAegisReflex Mode);
	/** Input to picture on the PC side (ms), 0 while nothing is measured. */
	UFUNCTION(BlueprintPure, Category = "Aegis|Gpu") static float GetLatencyMs();

	/** Hands the saved choice to the plugins. Once at start and after every change of the video settings. */
	UFUNCTION(BlueprintCallable, Category = "Aegis|Gpu") static void Apply();
};
