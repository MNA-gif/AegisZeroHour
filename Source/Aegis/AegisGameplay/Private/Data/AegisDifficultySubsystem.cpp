// GDD §4.15 Difficulty · UAegisDifficultySubsystem

#include "Data/AegisDifficultySubsystem.h"
#include "AegisGameplaySettings.h"
#include "AegisGameplay.h"
#include "Engine/GameInstance.h"
#include "Engine/World.h"

UAegisDifficultySubsystem* UAegisDifficultySubsystem::Get(const UObject* WorldContext)
{
	const UWorld* World = WorldContext ? WorldContext->GetWorld() : nullptr;
	const UGameInstance* GI = World ? World->GetGameInstance() : nullptr;
	return GI ? GI->GetSubsystem<UAegisDifficultySubsystem>() : nullptr;
}

const UAegisDifficultyData* UAegisDifficultySubsystem::GetCurrentData(const UObject* WorldContext)
{
	const UAegisDifficultySubsystem* Sub = Get(WorldContext);
	return Sub ? Sub->GetData() : GetDefault<UAegisDifficultyData>();
}

const UAegisDifficultyData* UAegisDifficultySubsystem::GetData() const
{
	const UAegisGameplaySettings* Settings = GetDefault<UAegisGameplaySettings>();
	if (Settings && Settings->Difficulties.IsValidIndex(Index))
	{
		if (const UAegisDifficultyData* D = Settings->Difficulties[Index].LoadSynchronous()) { return D; }
	}
	return GetDefault<UAegisDifficultyData>();
}

bool UAegisDifficultySubsystem::SetDifficulty(int32 NewIndex)
{
	const UAegisGameplaySettings* Settings = GetDefault<UAegisGameplaySettings>();
	if (!Settings || !Settings->Difficulties.IsValidIndex(NewIndex)) { return false; }
	const UAegisDifficultyData* D = Settings->Difficulties[NewIndex].LoadSynchronous();
	if (!D || (D->bLockedUntilGameFinished && !bGameFinished)) { return false; }
	Index = NewIndex;
	UE_LOG(LogAegisGameplay, Log, TEXT("[Difficulty] %s (damage x%.1f, enemies x%.1f, telegraph %.1f s)"), *D->DifficultyId.ToString(), D->DamageTakenMultiplier, D->EnemyCountMultiplier, D->TelegraphSeconds);
	return true;
}
