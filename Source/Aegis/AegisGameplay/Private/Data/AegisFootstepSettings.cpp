// GDD §10 Sound · footstep surfaces (see header).

#include "Data/AegisFootstepSettings.h"

#include "Sound/SoundBase.h"

namespace
{
	TSoftObjectPtr<USoundBase> Snd(const TCHAR* Name)
	{
		return TSoftObjectPtr<USoundBase>(FSoftObjectPath(FString::Printf(TEXT("/Game/Aegis/Audio/Footsteps/%s.%s"), Name, Name)));
	}

	TArray<TSoftObjectPtr<USoundBase>> Set(const TCHAR* Kind)
	{
		TArray<TSoftObjectPtr<USoundBase>> Out;
		for (int32 i = 1; i <= 6; ++i)
		{
			Out.Add(Snd(*FString::Printf(TEXT("SFX_Step_%s_%02d"), Kind, i)));
		}
		return Out;
	}
}

UAegisFootstepSettings::UAegisFootstepSettings()
{
	// Types match DefaultEngine.ini [/Script/Engine.PhysicsSettings]: 1 Metal, 2 Concrete, 3 Wood, 4 Water, 5 Glass, 6 WetConcrete.
	FAegisSurfaceFootsteps Metal;
	Metal.Surface = SurfaceType1; Metal.Layer = Set(TEXT("Metal")); Metal.Volume = 0.8f; Metal.LayerVolume = 0.75f;
	Surfaces.Add(Metal);

	FAegisSurfaceFootsteps Concrete;
	Concrete.Surface = SurfaceType2;
	Surfaces.Add(Concrete);

	FAegisSurfaceFootsteps Wood;
	Wood.Surface = SurfaceType3; Wood.Layer = Set(TEXT("Wood")); Wood.Volume = 0.8f; Wood.LayerVolume = 0.8f;
	Surfaces.Add(Wood);

	FAegisSurfaceFootsteps Water;
	Water.Surface = SurfaceType4; Water.Sounds = Set(TEXT("Water")); Water.Volume = 0.9f;
	Surfaces.Add(Water);

	FAegisSurfaceFootsteps Wet;
	Wet.Surface = SurfaceType6; Wet.Layer = Set(TEXT("Splash")); Wet.LayerVolume = 0.45f;
	Surfaces.Add(Wet);
}

const FAegisSurfaceFootsteps* UAegisFootstepSettings::Find(EPhysicalSurface Surface) const
{
	return Surfaces.FindByPredicate([Surface](const FAegisSurfaceFootsteps& S) { return S.Surface == Surface; });
}
