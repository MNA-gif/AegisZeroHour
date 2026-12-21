// GDD §13 Accessibility · UAegisAccessibilityLibrary

#include "Data/AegisAccessibilitySettings.h"
#include "Data/AegisDifficultySubsystem.h"
#include "Kismet/GameplayStatics.h"
#include "Framework/Application/SlateApplication.h"
#include "Rendering/SlateRenderer.h"

const UAegisAccessibilitySettings* UAegisAccessibilityLibrary::Get()
{
	return GetDefault<UAegisAccessibilitySettings>();
}

void UAegisAccessibilityLibrary::SaveOptions()
{
	GetMutableDefault<UAegisAccessibilitySettings>()->SaveConfig();
}

float UAegisAccessibilityLibrary::GetEffectiveGameSpeed(const UObject* WorldContext)
{
	const UAegisDifficultyData* D = UAegisDifficultySubsystem::GetCurrentData(WorldContext);
	return (!D || D->bGameSpeedAllowed) ? FMath::Clamp(Get()->GameSpeed, 0.5f, 1.f) : 1.f;
}

void UAegisAccessibilityLibrary::ApplyGameSpeed(const UObject* WorldContext)
{
	SetWorldTimeScale(WorldContext, 1.f);
}

void UAegisAccessibilityLibrary::SetWorldTimeScale(const UObject* WorldContext, float EffectScale)
{
	UGameplayStatics::SetGlobalTimeDilation(WorldContext, GetEffectiveGameSpeed(WorldContext) * FMath::Max(EffectScale, 0.0001f));
}

static int32 GAppliedColorblind = 0;

void UAegisAccessibilityLibrary::ApplyColorblind()
{
	const EAegisColorblindMode M = Get()->Colorblind;
	GAppliedColorblind = (int32)M;
	if (!FSlateApplication::IsInitialized() || !FSlateApplication::Get().GetRenderer()) { return; }
	EColorVisionDeficiency Type = EColorVisionDeficiency::NormalVision;
	switch (M)
	{
	case EAegisColorblindMode::Protanopia: Type = EColorVisionDeficiency::Protanope; break;
	case EAegisColorblindMode::Deuteranopia: Type = EColorVisionDeficiency::Deuteranope; break;
	case EAegisColorblindMode::Tritanopia: Type = EColorVisionDeficiency::Tritanope; break;
	default: break;
	}
	FSlateApplication::Get().GetRenderer()->SetColorVisionDeficiencyType(Type, 10, M != EAegisColorblindMode::Off, false);
}

int32 UAegisAccessibilityLibrary::GetAppliedColorblind() { return GAppliedColorblind; }
