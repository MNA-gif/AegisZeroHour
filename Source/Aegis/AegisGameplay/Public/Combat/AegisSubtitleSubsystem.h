// GDD §13 Subtitles / §4.6 Valkyrie lines / §4.13 Emre barks · UAegisSubtitleSubsystem: every spoken line goes through here (HUD draws it).

#pragma once

#include "CoreMinimal.h"
#include "Subsystems/WorldSubsystem.h"
#include "AegisSubtitleSubsystem.generated.h"

USTRUCT(BlueprintType)
struct FAegisSubtitleLine
{
	GENERATED_BODY()
	UPROPERTY(BlueprintReadOnly) FName Speaker;
	UPROPERTY(BlueprintReadOnly) FText Text;
	UPROPERTY(BlueprintReadOnly) double EndTime = 0.0;
};

DECLARE_DYNAMIC_MULTICAST_DELEGATE_OneParam(FAegisSubtitleSignature, const FAegisSubtitleLine&, Line);

UCLASS()
class AEGISGAMEPLAY_API UAegisSubtitleSubsystem : public UWorldSubsystem
{
	GENERATED_BODY()

public:
	UFUNCTION(BlueprintPure, Category = "Aegis|Subtitles", meta = (WorldContext = "WorldContext"))
	static UAegisSubtitleSubsystem* Get(const UObject* WorldContext);

	/** Shows a line (also when subtitles are off: the event still fires, audio hooks listen to it). */
	UFUNCTION(BlueprintCallable, Category = "Aegis|Subtitles") void Push(FName Speaker, const FText& Text, float Duration = 3.f);
	/** Lines that are still on screen (the HUD reads this; empty when the Subtitles option is off). */
	UFUNCTION(BlueprintCallable, Category = "Aegis|Subtitles") TArray<FAegisSubtitleLine> GetActiveLines() const;
	/** Every line spoken since the world began (tests). */
	UFUNCTION(BlueprintPure, Category = "Aegis|Subtitles") const TArray<FAegisSubtitleLine>& GetHistory() const { return History; }
	UFUNCTION(BlueprintCallable, Category = "Aegis|Subtitles") void ClearHistory() { History.Reset(); }

	UPROPERTY(BlueprintAssignable, Category = "Aegis|Subtitles") FAegisSubtitleSignature OnSubtitle;

private:
	TArray<FAegisSubtitleLine> History;
};
