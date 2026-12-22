// GDD §12 Menus / §13 Accessibility · UAegisUserOptions: player options that are not accessibility (volumes, view, mouse), saved to
// GameUserSettings.ini next to UAegisAccessibilitySettings. Video options live in the engine's UGameUserSettings.

#pragma once

#include "CoreMinimal.h"
#include "Engine/DeveloperSettings.h"
#include "AegisUserOptions.generated.h"

UCLASS(Config = GameUserSettings, meta = (DisplayName = "Aegis Player Options"))
class AEGISGAMEPLAY_API UAegisUserOptions : public UDeveloperSettings
{
	GENERATED_BODY()

public:
	static UAegisUserOptions* Get() { return GetMutableDefault<UAegisUserOptions>(); }

	// ---------- Audio (0..1) ----------
	UPROPERTY(Config, EditAnywhere, BlueprintReadWrite, Category = "Audio", meta = (ClampMin = "0", ClampMax = "1")) float MasterVolume = 1.f;
	UPROPERTY(Config, EditAnywhere, BlueprintReadWrite, Category = "Audio", meta = (ClampMin = "0", ClampMax = "1")) float MusicVolume = 0.8f;
	UPROPERTY(Config, EditAnywhere, BlueprintReadWrite, Category = "Audio", meta = (ClampMin = "0", ClampMax = "1")) float SfxVolume = 1.f;
	UPROPERTY(Config, EditAnywhere, BlueprintReadWrite, Category = "Audio", meta = (ClampMin = "0", ClampMax = "1")) float VoiceVolume = 1.f;
	UPROPERTY(Config, EditAnywhere, BlueprintReadWrite, Category = "Audio", meta = (ClampMin = "0", ClampMax = "1")) float UIVolume = 0.8f;

	// ---------- View / input (GDD §11: FOV slider 80..120) ----------
	UPROPERTY(Config, EditAnywhere, BlueprintReadWrite, Category = "Gameplay", meta = (ClampMin = "80", ClampMax = "120")) float FieldOfView = 90.f;
	UPROPERTY(Config, EditAnywhere, BlueprintReadWrite, Category = "Gameplay", meta = (ClampMin = "0.1", ClampMax = "3")) float MouseSensitivity = 1.f;
	UPROPERTY(Config, EditAnywhere, BlueprintReadWrite, Category = "Gameplay") bool bInvertY = false;

	// ---------- Video beside UGameUserSettings (GDD §19.10; UAegisGpuFeatures applies them) ----------
	/** EAegisUpscaler: 0 TSR, 1 DLAA, 2 .. 5 DLSS quality .. ultra performance. Falls back to TSR where DLSS cannot run. */
	UPROPERTY(Config, EditAnywhere, BlueprintReadWrite, Category = "Video", meta = (ClampMin = "0", ClampMax = "5")) int32 Upscaler = 2;
	/** The player's own resolution scale, kept while DLSS sets the scale. */
	UPROPERTY(Config, EditAnywhere, BlueprintReadWrite, Category = "Video", meta = (ClampMin = "25", ClampMax = "100")) float TsrScale = 100.f;
	/** EAegisReflex: 0 off, 1 on, 2 on + boost. */
	UPROPERTY(Config, EditAnywhere, BlueprintReadWrite, Category = "Video", meta = (ClampMin = "0", ClampMax = "2")) int32 ReflexMode = 1;

	/** Writes every option to GameUserSettings.ini. */
	UFUNCTION(BlueprintCallable, Category = "Aegis|Options") static void Save();

	/** Pushes the volumes to the audio engine (master volume + sound class volumes). Call after a change and once at start. */
	UFUNCTION(BlueprintCallable, Category = "Aegis|Options", meta = (WorldContext = "WorldContext")) static void ApplyAudio(const UObject* WorldContext);
};
