// GDD §10 Sound and music · dynamic chapter music (vertical layering: an explore layer and a combat layer that play in sync and
// crossfade with the alarm state / arena fights), the chapter ambience bed, and the chapter-complete stinger.
// UAegisAudioSettings (Project Settings > Game > Aegis Audio): which tracks each chapter uses and the fade times.

#pragma once

#include "CoreMinimal.h"
#include "Engine/DeveloperSettings.h"
#include "Subsystems/WorldSubsystem.h"
#include "AegisMusicSubsystem.generated.h"

class UAudioComponent;
class USoundBase;

USTRUCT(BlueprintType)
struct FAegisChapterAudio
{
	GENERATED_BODY()
	/** 1..5 (GDD §7). */
	UPROPERTY(EditAnywhere, Config, Category = "Audio") int32 Chapter = 1;
	/** Calm / stealth layer (looping). */
	UPROPERTY(EditAnywhere, Config, Category = "Audio") TSoftObjectPtr<USoundBase> Explore;
	/** Combat layer, same tempo and length as Explore (looping, started together). */
	UPROPERTY(EditAnywhere, Config, Category = "Audio") TSoftObjectPtr<USoundBase> Combat;
	/** 2D ambience bed (rain, wind, machines; looping). */
	UPROPERTY(EditAnywhere, Config, Category = "Audio") TSoftObjectPtr<USoundBase> Ambience;
	UPROPERTY(EditAnywhere, Config, Category = "Audio", meta = (ClampMin = 0, ClampMax = 2)) float AmbienceVolume = 0.55f;
};

UCLASS(Config = Game, DefaultConfig, meta = (DisplayName = "Aegis Audio"))
class AEGISUI_API UAegisAudioSettings : public UDeveloperSettings
{
	GENERATED_BODY()
public:
	UAegisAudioSettings();
	virtual FName GetCategoryName() const override { return TEXT("Game"); }

	UPROPERTY(EditAnywhere, Config, Category = "Music") TArray<FAegisChapterAudio> Chapters;
	UPROPERTY(EditAnywhere, Config, Category = "Music") TSoftObjectPtr<USoundBase> MainMenuMusic;
	/** Rain under the main menu (the menu scene is the Chapter 1 port). */
	UPROPERTY(EditAnywhere, Config, Category = "Music") TSoftObjectPtr<USoundBase> MainMenuAmbience;
	UPROPERTY(EditAnywhere, Config, Category = "Music", meta = (ClampMin = 0, ClampMax = 2)) float MainMenuAmbienceVolume = 0.35f;
	UPROPERTY(EditAnywhere, Config, Category = "Music") TSoftObjectPtr<USoundBase> ChapterCompleteStinger;

	/** Seconds for the combat layer to come in / go out, and how long combat must be over before it goes out. */
	UPROPERTY(EditAnywhere, Config, Category = "Music", meta = (ClampMin = 0.05)) float CombatFadeIn = 1.2f;
	UPROPERTY(EditAnywhere, Config, Category = "Music", meta = (ClampMin = 0.05)) float CombatFadeOut = 5.f;
	UPROPERTY(EditAnywhere, Config, Category = "Music", meta = (ClampMin = 0)) float CombatHold = 4.f;
	/** Combat layer level while enemies only search (tension). */
	UPROPERTY(EditAnywhere, Config, Category = "Music", meta = (ClampMin = 0, ClampMax = 1)) float SearchLevel = 0.3f;
	/** Explore layer level under full combat. */
	UPROPERTY(EditAnywhere, Config, Category = "Music", meta = (ClampMin = 0, ClampMax = 1)) float ExploreUnderCombat = 0.25f;
	/** Music level while a full-screen menu pauses the game. */
	UPROPERTY(EditAnywhere, Config, Category = "Music", meta = (ClampMin = 0, ClampMax = 1)) float PausedLevel = 0.45f;

	/** GDD §18.10: levels while somebody speaks, and how fast they go down / come back. */
	/** Rain, wind and room tone during a cutscene (0 = silent) and how fast they go and come back. */
	UPROPERTY(EditAnywhere, Config, Category = "Scene", meta = (ClampMin = 0, ClampMax = 1)) float AmbienceInScene = 0.f;
	UPROPERTY(EditAnywhere, Config, Category = "Scene", meta = (ClampMin = 0.05)) float SceneFadeOut = 0.6f;
	UPROPERTY(EditAnywhere, Config, Category = "Scene", meta = (ClampMin = 0.05)) float SceneFadeIn = 2.f;
	UPROPERTY(EditAnywhere, Config, Category = "Voice", meta = (ClampMin = 0, ClampMax = 1)) float MusicUnderVoice = 0.35f;
	UPROPERTY(EditAnywhere, Config, Category = "Voice", meta = (ClampMin = 0, ClampMax = 1)) float AmbienceUnderVoice = 0.63f;
	UPROPERTY(EditAnywhere, Config, Category = "Voice", meta = (ClampMin = 0.01)) float VoiceDuckAttack = 0.15f;
	UPROPERTY(EditAnywhere, Config, Category = "Voice", meta = (ClampMin = 0.01)) float VoiceDuckRelease = 0.8f;
	/** The music waits this long after a line, so it does not pump between two lines. */
	UPROPERTY(EditAnywhere, Config, Category = "Voice", meta = (ClampMin = 0)) float VoiceDuckHold = 0.35f;

	static const UAegisAudioSettings* Get() { return GetDefault<UAegisAudioSettings>(); }
	const FAegisChapterAudio* FindChapter(int32 Chapter) const;
};

UCLASS()
class AEGISUI_API UAegisMusicSubsystem : public UTickableWorldSubsystem
{
	GENERATED_BODY()

public:
	UFUNCTION(BlueprintPure, Category = "Aegis|Music", meta = (WorldContext = "WorldContext"))
	static UAegisMusicSubsystem* Get(const UObject* WorldContext);

	virtual bool ShouldCreateSubsystem(UObject* Outer) const override;
	virtual void OnWorldBeginPlay(UWorld& InWorld) override;
	virtual void Deinitialize() override;
	virtual void Tick(float DeltaTime) override;
	virtual bool IsTickableWhenPaused() const override { return true; }
	virtual TStatId GetStatId() const override { RETURN_QUICK_DECLARE_CYCLE_STAT(UAegisMusicSubsystem, STATGROUP_Tickables); }

	/** 0 = explore .. 1 = full combat (what the crossfade aims for now). */
	UFUNCTION(BlueprintPure, Category = "Aegis|Music") float GetCombatTarget() const { return CombatTarget; }
	UFUNCTION(BlueprintPure, Category = "Aegis|Music") float GetCombatLevel() const { return CombatLevel; }
	UFUNCTION(BlueprintPure, Category = "Aegis|Music") bool IsMusicPlaying() const;
	/** 0 = normal, 1 = fully ducked under a voice line. */
	UFUNCTION(BlueprintPure, Category = "Aegis|Music") float GetVoiceDuck() const { return VoiceDuck; }
	/** What the music components play at now (tests). */
	UFUNCTION(BlueprintPure, Category = "Aegis|Music") float GetMusicGain() const { return MusicGain; }
	/** Forces combat music on (>= 0) or back to automatic (< 0) (tests, scripted scenes). */
	UFUNCTION(BlueprintCallable, Category = "Aegis|Music") void SetCombatOverride(float Level) { Override = Level; }

	/** Chapter done: fades the music out and plays the stinger. */
	UFUNCTION(BlueprintCallable, Category = "Aegis|Music") void PlayChapterComplete();

private:
	float MeasureThreat() const;
	void ApplyVolumes();

	UPROPERTY(Transient) TObjectPtr<UAudioComponent> ExploreComp;
	UPROPERTY(Transient) TObjectPtr<UAudioComponent> CombatComp;
	UPROPERTY(Transient) TObjectPtr<UAudioComponent> AmbienceComp;
	float CombatTarget = 0.f;
	float CombatLevel = 0.f;
	float PauseDuck = 1.f;
	float MasterFade = 1.f;
	float VoiceDuck = 0.f;
	float SceneLevel = 1.f;
	bool bSceneQuiet = false;
	void UpdateScene(float Dt);
	float VoiceHold = 0.f;
	float MusicGain = 1.f;
	float AmbienceBase = 1.f;
	float Override = -1.f;
	float ThreatTimer = 0.f;
	double LastThreat = -100.0;
	bool bEnding = false;
	bool bStarted = false;
};
