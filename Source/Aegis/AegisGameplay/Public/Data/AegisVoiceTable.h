// GDD §13 Subtitles / voice · UAegisVoiceTable: one table that maps a spoken line's text to its voice recording.
// UAegisSubtitleSubsystem plays the match whenever the line is pushed, so every line source (story triggers,
// helipad scene, Valkyrie, Emre barks, pickups) is voiced without per-call sound slots.

#pragma once

#include "CoreMinimal.h"
#include "Engine/DataAsset.h"
#include "AegisVoiceTable.generated.h"

class USoundBase;

UCLASS(BlueprintType)
class AEGISGAMEPLAY_API UAegisVoiceTable : public UPrimaryDataAsset
{
	GENERATED_BODY()

public:
	/** Key: the line's source text exactly as the subtitle shows it (trimmed). Value: the recording. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Voice")
	TMap<FString, TObjectPtr<USoundBase>> Lines;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Voice", meta = (ClampMin = "0", ClampMax = "4"))
	float Volume = 1.f;

	/** The subtitle stays at least this long after the voice ends. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Voice", meta = (ClampMin = "0"))
	float SubtitleTail = 0.4f;

	/** A new line of the same speaker stops their previous one (no voice talks over itself). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Voice")
	bool bCutSameSpeaker = true;

	USoundBase* FindVoice(const FText& Text) const
	{
		const TObjectPtr<USoundBase>* S = Lines.Find(Text.ToString().TrimStartAndEnd());
		return S ? S->Get() : nullptr;
	}
};
