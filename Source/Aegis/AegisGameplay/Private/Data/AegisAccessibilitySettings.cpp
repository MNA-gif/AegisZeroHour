// GDD §13 Accessibility · UAegisAccessibilityLibrary

#include "Data/AegisAccessibilitySettings.h"
#include "Data/AegisDifficultySubsystem.h"
#include "Kismet/GameplayStatics.h"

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
	return D->bGameSpeedAllowed ? FMath::Clamp(Get()->GameSpeed, 0.5f, 1.f) : 1.f;
}

void UAegisAccessibilityLibrary::ApplyGameSpeed(const UObject* WorldContext)
{
	UGameplayStatics::SetGlobalTimeDilation(WorldContext, GetEffectiveGameSpeed(WorldContext));
}
