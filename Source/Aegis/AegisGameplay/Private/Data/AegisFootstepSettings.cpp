// GDD §10 Sound · footstep surfaces (see header).

#include "Data/AegisFootstepSettings.h"

#include "Sound/SoundBase.h"

namespace
{
	TSoftObjectPtr<USoundBase> Snd(const TCHAR* Name)
	{
		return TSoftObjectPtr<USoundBase>(FSoftObjectPath(FString::Printf(TEXT("/Game/Aegis/Audio/Footsteps/%s.%s"), Name, Name)));
	}

	TArray<TSoftObjectPtr<USoundBase>> Set(const TCHAR* Kind, int32 Num)
	{
		TArray<TSoftObjectPtr<USoundBase>> Out;
		for (int32 i = 1; i <= Num; ++i)
		{
			Out.Add(Snd(*FString::Printf(TEXT("SFX_%s_%02d"), Kind, i)));
		}
		return Out;
	}
}

UAegisFootstepSettings::UAegisFootstepSettings()
{
	// Types match DefaultEngine.ini [/Script/Engine.PhysicsSettings]: 1 Metal, 2 Concrete, 3 Wood, 4 Water, 5 Glass, 6 WetConcrete, 7 Snow, 8 Sand.
	// Sounds: Tools/Content/make_footsteps.py (all sets are mastered to one level).
	auto Add = [this](EPhysicalSurface Type, const TCHAR* Kind, int32 Num, float Volume)
	{
		FAegisSurfaceFootsteps S;
		S.Surface = Type; S.Sounds = Set(Kind, Num); S.Volume = Volume;
		Surfaces.Add(S);
	};
	Add(SurfaceType1, TEXT("Foot_Metal"), 8, 0.95f);
	Add(SurfaceType2, TEXT("Foot_Concrete"), 8, 1.f);
	Add(SurfaceType3, TEXT("Foot_Wood"), 8, 1.f);
	Add(SurfaceType4, TEXT("Step_Water"), 6, 0.75f);
	Add(SurfaceType5, TEXT("Foot_Concrete"), 8, 1.f);
	Add(SurfaceType6, TEXT("Foot_Wet"), 8, 1.f);
	Add(SurfaceType7, TEXT("Foot_Snow"), 8, 1.f);
	Add(SurfaceType8, TEXT("Foot_Sand"), 8, 1.f);

	HeavySounds = Set(TEXT("Foot_Heavy"), 8);
	LandSounds = Set(TEXT("Foot_Land"), 4);
	GearSounds = Set(TEXT("Foot_Gear"), 8);
	JumpSounds = Set(TEXT("Foot_Jump"), 4);
}

const FAegisSurfaceFootsteps* UAegisFootstepSettings::Find(EPhysicalSurface Surface) const
{
	return Surfaces.FindByPredicate([Surface](const FAegisSurfaceFootsteps& S) { return S.Surface == Surface; });
}
