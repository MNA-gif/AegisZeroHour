// GDD §13 Subtitles · UAegisSubtitleSubsystem

#include "Combat/AegisSubtitleSubsystem.h"
#include "Data/AegisAccessibilitySettings.h"
#include "Engine/World.h"

UAegisSubtitleSubsystem* UAegisSubtitleSubsystem::Get(const UObject* WorldContext)
{
	const UWorld* World = WorldContext ? WorldContext->GetWorld() : nullptr;
	return World ? World->GetSubsystem<UAegisSubtitleSubsystem>() : nullptr;
}

void UAegisSubtitleSubsystem::Push(FName Speaker, const FText& Text, float Duration)
{
	FAegisSubtitleLine Line;
	Line.Speaker = Speaker;
	Line.Text = Text;
	Line.EndTime = GetWorld()->GetRealTimeSeconds() + Duration;
	History.Add(Line);
	if (History.Num() > 200) { History.RemoveAt(0); }
	OnSubtitle.Broadcast(Line);
}

TArray<FAegisSubtitleLine> UAegisSubtitleSubsystem::GetActiveLines() const
{
	TArray<FAegisSubtitleLine> Out;
	if (!UAegisAccessibilityLibrary::Get()->bSubtitles) { return Out; }
	const double Now = GetWorld()->GetRealTimeSeconds();
	for (const FAegisSubtitleLine& L : History)
	{
		if (L.EndTime > Now) { Out.Add(L); }
	}
	if (Out.Num() > 3) { Out.RemoveAt(0, Out.Num() - 3); }
	return Out;
}
