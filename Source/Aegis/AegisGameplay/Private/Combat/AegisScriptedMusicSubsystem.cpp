// GDD §21.9 / §21.11 · UAegisScriptedMusicSubsystem (see header)

#include "Combat/AegisScriptedMusicSubsystem.h"
#include "Components/AudioComponent.h"
#include "Engine/Engine.h"
#include "Engine/World.h"
#include "Kismet/GameplayStatics.h"

UAegisScriptedMusicSubsystem* UAegisScriptedMusicSubsystem::Get(const UObject* WorldContext)
{
	const UWorld* World = WorldContext ? WorldContext->GetWorld() : nullptr;
	return World ? World->GetSubsystem<UAegisScriptedMusicSubsystem>() : nullptr;
}

bool UAegisScriptedMusicSubsystem::ShouldCreateSubsystem(UObject* Outer) const
{
	const UWorld* World = Cast<UWorld>(Outer);
	return World && World->IsGameWorld() && Super::ShouldCreateSubsystem(Outer);
}

void UAegisScriptedMusicSubsystem::Deinitialize()
{
	if (Comp) { Comp->Stop(); Comp = nullptr; }
	Super::Deinitialize();
}

void UAegisScriptedMusicSubsystem::Play(USoundBase* Sound, float Volume, float FadeIn, float StartAt)
{
	if (Comp) { Comp->bAutoDestroy = true; Comp->FadeOut(FMath::Max(0.05f, FadeIn), 0.f); Comp = nullptr; }
	bSilence = false;
	if (!Sound) { return; }
	Base = Volume;
	Comp = UGameplayStatics::CreateSound2D(GetWorld(), Sound, Volume, 1.f, 0.f, nullptr, false, false);
	if (!Comp) { return; }
	Comp->bIsUISound = false;      // stops with the pause menu, in time with the scene
	if (FadeIn > 0.f) { Comp->FadeIn(FadeIn, 1.f, StartAt); } else { Comp->Play(StartAt); }
}

void UAegisScriptedMusicSubsystem::Stop(float FadeOut)
{
	bSilence = false;
	if (Comp) { Comp->bAutoDestroy = true; Comp->FadeOut(FMath::Max(0.05f, FadeOut), 0.f); Comp = nullptr; }
}

void UAegisScriptedMusicSubsystem::SetVolume(float Volume, float Time)
{
	if (Comp && Comp->IsPlaying()) { Comp->AdjustVolume(Time, Volume / FMath::Max(0.01f, Base)); }
}

void UAegisScriptedMusicSubsystem::SetDuck(float Gain)
{
	if (Comp && Comp->IsPlaying()) { Comp->SetVolumeMultiplier(FMath::Max(0.001f, Base * Gain)); }
}

bool UAegisScriptedMusicSubsystem::IsHolding() const { return bSilence || (Comp && Comp->IsPlaying()); }
USoundBase* UAegisScriptedMusicSubsystem::GetSound() const { return Comp && Comp->IsPlaying() ? Comp->Sound.Get() : nullptr; }
