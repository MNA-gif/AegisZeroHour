// GDD §18.3, §7.3 · UAegisObjectiveSubsystem

#include "Interaction/AegisObjectiveSubsystem.h"
#include "Engine/Engine.h"
#include "Engine/World.h"

UAegisObjectiveSubsystem* UAegisObjectiveSubsystem::Get(const UObject* WorldContext)
{
	const UWorld* World = GEngine ? GEngine->GetWorldFromContextObject(WorldContext, EGetWorldErrorMode::ReturnNull) : nullptr;
	return World ? World->GetSubsystem<UAegisObjectiveSubsystem>() : nullptr;
}

void UAegisObjectiveSubsystem::Show(const UObject* WorldContext, FName Key, const FAegisObjective& Objective, float Hold)
{
	if (UAegisObjectiveSubsystem* S = Get(WorldContext))
	{
		FEntry& E = S->Entries.FindOrAdd(Key);
		E.Objective = Objective;
		E.Until = S->GetWorld()->GetTimeSeconds() + Hold;
	}
}

bool UAegisObjectiveSubsystem::GetTop(FAegisObjective& Out) const
{
	const double Now = GetWorld()->GetTimeSeconds();
	const FAegisObjective* Best = nullptr;
	for (const TPair<FName, FEntry>& E : Entries)
	{
		if (E.Value.Until >= Now && (!Best || E.Value.Objective.Priority > Best->Priority)) { Best = &E.Value.Objective; }
	}
	if (Best) { Out = *Best; }
	return Best != nullptr;
}

bool UAegisObjectiveSubsystem::IsShown(FName Key) const
{
	const FEntry* E = Entries.Find(Key);
	return E && E->Until >= GetWorld()->GetTimeSeconds();
}
