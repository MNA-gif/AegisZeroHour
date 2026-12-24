// GDD §10 Sound and music · dynamic chapter music (see header).

#include "Menu/AegisMusicSubsystem.h"

#include "Combat/AegisScriptedMusicSubsystem.h"
#include "Arena/AegisArenaDirector.h"
#include "AegisPlayerCharacter.h"
#include "Combat/AegisSubtitleSubsystem.h"
#include "Companion/AegisPlayerAssistComponent.h"
#include "Components/AudioComponent.h"
#include "Enemies/AegisDetectionComponent.h"
#include "Environment/AegisSandstorm.h"
#include "Sound/AmbientSound.h"
#include "Story/AegisStoryScene.h"
#include "Enemies/AegisEnemyBase.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/PlayerController.h"
#include "Kismet/GameplayStatics.h"
#include "Menu/AegisFrontEndSubsystem.h"
#include "Menu/AegisMenuGameMode.h"
#include "Sound/SoundBase.h"

UAegisAudioSettings::UAegisAudioSettings()
{
	MainMenuMusic = TSoftObjectPtr<USoundBase>(FSoftObjectPath(TEXT("/Game/Aegis/Audio/Music/MUS_MainMenu.MUS_MainMenu")));
	MainMenuAmbience = TSoftObjectPtr<USoundBase>(FSoftObjectPath(TEXT("/Game/Aegis/Audio/Ambience/AMB_Rain_Loop.AMB_Rain_Loop")));
	ChapterCompleteStinger = TSoftObjectPtr<USoundBase>(FSoftObjectPath(TEXT("/Game/Aegis/Audio/Music/MUS_Stinger_ChapterComplete.MUS_Stinger_ChapterComplete")));
	FAegisChapterAudio Ch1;
	Ch1.Chapter = 1;
	Ch1.Explore = TSoftObjectPtr<USoundBase>(FSoftObjectPath(TEXT("/Game/Aegis/Audio/Music/MUS_Ch1_Explore.MUS_Ch1_Explore")));
	Ch1.Combat = TSoftObjectPtr<USoundBase>(FSoftObjectPath(TEXT("/Game/Aegis/Audio/Music/MUS_Ch1_Combat.MUS_Ch1_Combat")));
	Ch1.Ambience = TSoftObjectPtr<USoundBase>(FSoftObjectPath(TEXT("/Game/Aegis/Audio/Ambience/AMB_Rain_Loop.AMB_Rain_Loop")));
	Chapters.Add(Ch1);
	// GDD §7.2: sparse metallic echoes; in combat heavy drums and percussion made from cracking ice (Emrecan 17.12.2026,
	// Tools/Content/make_ch2_music.py).
	FAegisChapterAudio Ch2;
	Ch2.Chapter = 2;
	Ch2.Explore = TSoftObjectPtr<USoundBase>(FSoftObjectPath(TEXT("/Game/Aegis/Audio/Music/MUS_Ch2_Explore.MUS_Ch2_Explore")));
	Ch2.Combat = TSoftObjectPtr<USoundBase>(FSoftObjectPath(TEXT("/Game/Aegis/Audio/Music/MUS_Ch2_Combat.MUS_Ch2_Combat")));
	Ch2.Ambience = TSoftObjectPtr<USoundBase>(FSoftObjectPath(TEXT("/Game/Aegis/Audio/Ambience/AMB_Ch2_Facility.AMB_Ch2_Facility")));
	Ch2.AmbienceVolume = 0.5f;
	Chapters.Add(Ch2);
	// GDD §7.3: throat singing over desert wind; in combat the same voice over an industrial rhythm (Tools/Content/make_ch3_audio.py).
	FAegisChapterAudio Ch3;
	Ch3.Chapter = 3;
	Ch3.Explore = TSoftObjectPtr<USoundBase>(FSoftObjectPath(TEXT("/Game/Aegis/Audio/Music/MUS_Ch3_Explore.MUS_Ch3_Explore")));
	Ch3.Combat = TSoftObjectPtr<USoundBase>(FSoftObjectPath(TEXT("/Game/Aegis/Audio/Music/MUS_Ch3_Combat.MUS_Ch3_Combat")));
	Ch3.Ambience = TSoftObjectPtr<USoundBase>(FSoftObjectPath(TEXT("/Game/Aegis/Audio/Ambience/AMB_Ch3_Desert.AMB_Ch3_Desert")));
	Ch3.AmbienceVolume = 0.45f;
	Chapters.Add(Ch3);
	// Chapter 4: deep synth and heartbeat under the storm; in combat fast industrial (Tools/Content/make_ch4_audio.py).
	FAegisChapterAudio Ch4;
	Ch4.Chapter = 4;
	Ch4.Explore = TSoftObjectPtr<USoundBase>(FSoftObjectPath(TEXT("/Game/Aegis/Audio/Music/MUS_Ch4_Explore.MUS_Ch4_Explore")));
	Ch4.Combat = TSoftObjectPtr<USoundBase>(FSoftObjectPath(TEXT("/Game/Aegis/Audio/Music/MUS_Ch4_Combat.MUS_Ch4_Combat")));
	Ch4.Ambience = TSoftObjectPtr<USoundBase>(FSoftObjectPath(TEXT("/Game/Aegis/Audio/Ambience/AMB_Ch4_Platform.AMB_Ch4_Platform")));
	Ch4.AmbienceVolume = 0.45f;
	Chapters.Add(Ch4);
}

const FAegisChapterAudio* UAegisAudioSettings::FindChapter(int32 Chapter) const
{
	return Chapters.FindByPredicate([Chapter](const FAegisChapterAudio& A) { return A.Chapter == Chapter; });
}

UAegisMusicSubsystem* UAegisMusicSubsystem::Get(const UObject* WorldContext)
{
	const UWorld* World = GEngine ? GEngine->GetWorldFromContextObject(WorldContext, EGetWorldErrorMode::ReturnNull) : nullptr;
	return World ? World->GetSubsystem<UAegisMusicSubsystem>() : nullptr;
}

bool UAegisMusicSubsystem::ShouldCreateSubsystem(UObject* Outer) const
{
	const UWorld* World = Cast<UWorld>(Outer);
	return World && World->IsGameWorld() && Super::ShouldCreateSubsystem(Outer);
}

void UAegisMusicSubsystem::OnWorldBeginPlay(UWorld& InWorld)
{
	Super::OnWorldBeginPlay(InWorld);
	const UAegisFrontEndSubsystem* FE = UAegisFrontEndSubsystem::Get(&InWorld);
	const int32 Chapter = FE ? FE->GetChapterInfo(FString()).Number : 0;
	const FAegisChapterAudio* Audio = UAegisAudioSettings::Get()->FindChapter(Chapter);
	if (!Audio) { return; }   // menu, test maps

	auto Make = [&InWorld](const TSoftObjectPtr<USoundBase>& Soft, float Volume, bool bMusic) -> UAudioComponent*
	{
		USoundBase* Sound = Soft.LoadSynchronous();
		if (!Sound) { return nullptr; }
		UAudioComponent* C = UGameplayStatics::CreateSound2D(&InWorld, Sound, Volume, 1.f, 0.f, nullptr, /*persist*/ false, /*auto destroy*/ false);
		if (C)
		{
			// Music keeps playing (ducked) under the pause menu; the ambience pauses with the world.
			C->bIsUISound = bMusic;
		}
		return C;
	};
	ExploreComp = Make(Audio->Explore, 1.f, true);
	CombatComp = Make(Audio->Combat, 0.f, true);
	AmbienceComp = Make(Audio->Ambience, Audio->AmbienceVolume, false);
	// Both layers start on the same frame so they stay in time.
	if (ExploreComp) { ExploreComp->Play(); }
	if (CombatComp) { CombatComp->Play(); CombatComp->SetVolumeMultiplier(0.001f); }
	if (AmbienceComp) { AmbienceBase = AmbienceComp->VolumeMultiplier; AmbienceComp->FadeIn(3.f, Audio->AmbienceVolume); }
	MasterFade = 0.f;
	bStarted = ExploreComp || CombatComp || AmbienceComp;
}

void UAegisMusicSubsystem::Deinitialize()
{
	for (UAudioComponent* C : { ExploreComp.Get(), CombatComp.Get(), AmbienceComp.Get() })
	{
		if (C) { C->Stop(); C->DestroyComponent(); }
	}
	ExploreComp = CombatComp = AmbienceComp = nullptr;
	Super::Deinitialize();
}

bool UAegisMusicSubsystem::IsMusicPlaying() const
{
	return (ExploreComp && ExploreComp->IsPlaying()) || (CombatComp && CombatComp->IsPlaying());
}

float UAegisMusicSubsystem::MeasureThreat() const
{
	const UWorld* World = GetWorld();
	if (!World) { return 0.f; }
	for (TActorIterator<AAegisArenaDirector> It(World); It; ++It)
	{
		if (It->GetState() == EAegisArenaState::Active) { return 1.f; }
	}
	float Threat = 0.f;
	for (TActorIterator<AAegisEnemyBase> It(World); It; ++It)
	{
		if (It->IsDead() || !It->GetDetection()) { continue; }
		switch (It->GetDetection()->GetAlarmState())
		{
		case EAegisAlarmState::Combat: return 1.f;
		case EAegisAlarmState::Search: Threat = FMath::Max(Threat, UAegisAudioSettings::Get()->SearchLevel); break;
		default: break;
		}
	}
	return Threat;
}

void UAegisMusicSubsystem::Tick(float DeltaTime)
{
	if (!bStarted) { return; }
	const UAegisAudioSettings* S = UAegisAudioSettings::Get();
	const float Dt = FMath::Min(FApp::GetDeltaTime(), 0.1);   // real time: also while paused

	// Threat is measured 4 times a second (enemy scan).
	ThreatTimer -= Dt;
	if (ThreatTimer <= 0.f && !bEnding)
	{
		ThreatTimer = 0.25f;
		const float Threat = Override >= 0.f ? Override : MeasureThreat();
		const double Now = FPlatformTime::Seconds();
		if (Threat >= CombatTarget) { CombatTarget = Threat; LastThreat = Now; }
		else if (Now - LastThreat > S->CombatHold) { CombatTarget = Threat; }
	}

	const float Rate = CombatTarget > CombatLevel ? 1.f / S->CombatFadeIn : 1.f / S->CombatFadeOut;
	CombatLevel = FMath::FInterpConstantTo(CombatLevel, CombatTarget, Dt, Rate);

	const bool bPaused = GetWorld() && GetWorld()->IsPaused();
	PauseDuck = FMath::FInterpConstantTo(PauseDuck, bPaused ? S->PausedLevel : 1.f, Dt, 2.f);
	// A scene or a boss has its own music (GDD §21.9): ours steps back quickly and returns slowly.
	UAegisScriptedMusicSubsystem* Scripted = UAegisScriptedMusicSubsystem::Get(this);
	const AAegisStoryScene* Story = AAegisStoryScene::FindActive(this);
	const bool bQuiet = bEnding || (Scripted && Scripted->IsHolding()) || (Story && Story->HasOwnMusic());
	MasterFade = FMath::FInterpConstantTo(MasterFade, bQuiet ? 0.f : 1.f, Dt, bQuiet ? 0.8f : 0.4f);

	UpdateScene(Dt);
	// Speech comes first: music and ambience step back while a line plays.
	const UAegisSubtitleSubsystem* Voice = UAegisSubtitleSubsystem::Get(this);
	if (Voice && Voice->IsVoicePlaying()) { VoiceHold = S->VoiceDuckHold; }
	else { VoiceHold -= Dt; }
	const float DuckTarget = VoiceHold > 0.f ? 1.f : 0.f;
	VoiceDuck = FMath::FInterpConstantTo(VoiceDuck, DuckTarget, Dt, 1.f / (DuckTarget > VoiceDuck ? S->VoiceDuckAttack : S->VoiceDuckRelease));
	if (Scripted) { Scripted->SetDuck(PauseDuck * FMath::Lerp(1.f, 0.6f, VoiceDuck)); }
	ApplyVolumes();
}

void UAegisMusicSubsystem::UpdateScene(float Dt)
{
	const AAegisPlayerCharacter* P = Cast<AAegisPlayerCharacter>(UGameplayStatics::GetPlayerPawn(GetWorld(), 0));
	const bool bScene = P && P->GetAssist() && P->GetAssist()->IsCinematicLocked();
	const UAegisAudioSettings* S = UAegisAudioSettings::Get();
	SceneLevel = FMath::FInterpConstantTo(SceneLevel, bScene ? S->AmbienceInScene : 1.f, Dt, bScene ? 1.f / S->SceneFadeOut : 1.f / S->SceneFadeIn);
	if (bScene == bSceneQuiet) { return; }
	bSceneQuiet = bScene;
	// The placed rain, wind and sea of the level.
	const float To = FMath::Max(bScene ? S->AmbienceInScene : 1.f, 0.0001f), Fade = bScene ? S->SceneFadeOut : S->SceneFadeIn;
	for (TActorIterator<AAmbientSound> It(GetWorld()); It; ++It) { if (UAudioComponent* C = It->GetAudioComponent()) { C->AdjustVolume(Fade, To); } }
	for (TActorIterator<AAegisSandstorm> It(GetWorld()); It; ++It) { if (UAudioComponent* C = It->FindComponentByClass<UAudioComponent>()) { if (C->IsPlaying()) { C->AdjustVolume(Fade, To); } } }
}

void UAegisMusicSubsystem::ApplyVolumes()
{
	const UAegisAudioSettings* S = UAegisAudioSettings::Get();
	// Equal-power crossfade.
	const float C = FMath::Clamp(CombatLevel, 0.f, 1.f);
	const float CombatGain = FMath::Sin(C * HALF_PI);
	const float ExploreGain = FMath::Lerp(1.f, S->ExploreUnderCombat, FMath::Sin(C * HALF_PI));
	const float M = MasterFade * PauseDuck * FMath::Lerp(1.f, S->MusicUnderVoice, VoiceDuck);
	MusicGain = M;
	if (AmbienceComp && !bEnding) { AmbienceComp->SetVolumeMultiplier(FMath::Max(0.001f, AmbienceBase * SceneLevel * FMath::Lerp(1.f, S->AmbienceUnderVoice, VoiceDuck))); }
	if (ExploreComp) { ExploreComp->SetVolumeMultiplier(FMath::Max(0.001f, ExploreGain * M)); }
	if (CombatComp) { CombatComp->SetVolumeMultiplier(FMath::Max(0.001f, CombatGain * M)); }
}

void UAegisMusicSubsystem::PlayChapterComplete()
{
	bEnding = true;
	if (AmbienceComp) { AmbienceComp->FadeOut(3.f, 0.f); }
	if (USoundBase* Stinger = UAegisAudioSettings::Get()->ChapterCompleteStinger.LoadSynchronous())
	{
		if (UAudioComponent* C = UGameplayStatics::CreateSound2D(GetWorld(), Stinger, 1.f, 1.f, 0.f, nullptr, false, true))
		{
			C->bIsUISound = true;   // the report pauses the game
			C->Play();
		}
	}
}
