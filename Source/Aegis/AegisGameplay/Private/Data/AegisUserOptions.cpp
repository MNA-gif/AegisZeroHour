// GDD §12 Menus · UAegisUserOptions (see header).

#include "Data/AegisUserOptions.h"

#include "AudioDevice.h"
#include "Engine/Engine.h"
#include "Engine/World.h"
#include "Sound/SoundClass.h"

namespace
{
	void SetClassVolume(const TCHAR* Path, float Volume)
	{
		if (USoundClass* Class = LoadObject<USoundClass>(nullptr, Path, nullptr, LOAD_NoWarn | LOAD_Quiet))
		{
			Class->Properties.Volume = Volume;
		}
	}
}

void UAegisUserOptions::Save()
{
	Get()->SaveConfig();
}

void UAegisUserOptions::ApplyAudio(const UObject* WorldContext)
{
	const UAegisUserOptions* O = Get();

	// Sound classes (missing ones are skipped). SFX = world + player sounds.
	SetClassVolume(TEXT("/Game/Aegis/Audio/Mix/SC_World.SC_World"), O->SfxVolume);
	SetClassVolume(TEXT("/Game/Aegis/Audio/Mix/SC_Player.SC_Player"), O->SfxVolume);
	SetClassVolume(TEXT("/Game/Aegis/Audio/Mix/SC_Music.SC_Music"), O->MusicVolume);
	SetClassVolume(TEXT("/Game/Aegis/Audio/Mix/SC_Voice.SC_Voice"), O->VoiceVolume);
	SetClassVolume(TEXT("/Game/Aegis/Audio/Mix/SC_UI.SC_UI"), O->UIVolume);

	// Master volume on the main audio device.
	UWorld* World = GEngine ? GEngine->GetWorldFromContextObject(WorldContext, EGetWorldErrorMode::ReturnNull) : nullptr;
	FAudioDeviceHandle Device = World ? World->GetAudioDevice() : (GEngine ? GEngine->GetMainAudioDevice() : FAudioDeviceHandle());
	if (Device)
	{
		Device->SetTransientPrimaryVolume(O->MasterVolume);
	}
}
