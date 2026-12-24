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
	/** A sound caption ("[Chain rattle]"), drawn with a direction arrow (GDD §13 SFX subtitles). */
	UPROPERTY(BlueprintReadOnly) bool bSfx = false;
	UPROPERTY(BlueprintReadOnly) FVector Location = FVector::ZeroVector;
	UPROPERTY(BlueprintReadOnly) FName Key;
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
	/** A line that is not part of the story: it is dropped while somebody else speaks, and the next story line cuts it off. */
	bool PushBark(FName Speaker, const FText& Text, float Duration = 3.f);
	/** Says a line unless the same Key was said less than RepeatSeconds ago (GDD §4.3: VALKYRIE never repeats a line within 30 s). */
	UFUNCTION(BlueprintCallable, Category = "Aegis|Subtitles") bool SayOnce(FName Speaker, FName Key, const FText& Text, float Duration, float RepeatSeconds);
	/** A sound caption at a world location (shown only with the SFX captions option). */
	UFUNCTION(BlueprintCallable, Category = "Aegis|Subtitles") bool PushSfx(FName Key, const FText& Text, FVector Where, float Duration = 2.f, float RepeatSeconds = 2.f);
	/** Length in seconds of the voice recording for this line text (0 when the line has none). Story sequences wait for it. */
	UFUNCTION(BlueprintPure, Category = "Aegis|Subtitles") float GetVoiceDuration(const FText& Text) const;
	/** A recorded line is audible right now (music and ambience go down under it, GDD §18.10). */
	UFUNCTION(BlueprintPure, Category = "Aegis|Subtitles") bool IsVoicePlaying() const;
	/** Cuts the line Speaker is saying (skipped, or killed in the middle of it). */
	void StopVoice(FName Speaker);
	/** How many voice recordings were started (tests). */
	UFUNCTION(BlueprintPure, Category = "Aegis|Subtitles") int32 GetVoicePlayCount() const { return VoicePlays; }
	/** How many times a key was said (tests). */
	UFUNCTION(BlueprintPure, Category = "Aegis|Subtitles") int32 GetSaidCount(FName Key) const;
	/** Lines that are still on screen (the HUD reads this; empty when the Subtitles option is off). */
	UFUNCTION(BlueprintCallable, Category = "Aegis|Subtitles") TArray<FAegisSubtitleLine> GetActiveLines() const;
	/** Every line spoken since the world began (tests). */
	UFUNCTION(BlueprintPure, Category = "Aegis|Subtitles") const TArray<FAegisSubtitleLine>& GetHistory() const { return History; }
	UFUNCTION(BlueprintCallable, Category = "Aegis|Subtitles") void ClearHistory() { History.Reset(); }

	UPROPERTY(BlueprintAssignable, Category = "Aegis|Subtitles") FAegisSubtitleSignature OnSubtitle;

	/** Caption for a sound made by Source (key from UAegisCombatTuning::SfxCaptions), if the player is in range. */
	static void CaptionSound(const AActor* Source, const class UAegisCombatTuning* Tuning, FName Key);

private:
	/** Plays Text's recording (if any) and returns its length; also used to keep the subtitle up while it plays. */
	float PlayVoice(FName Speaker, const FText& Text);
	const class UAegisVoiceTable* GetVoiceTable() const;

	UPROPERTY(Transient) mutable TObjectPtr<UAegisVoiceTable> VoiceTable;
	mutable bool bVoiceTableLoaded = false;
	TMap<FName, TWeakObjectPtr<class UAudioComponent>> ActiveVoices;
	FName BarkSpeaker;
	int32 VoicePlays = 0;
	TArray<FAegisSubtitleLine> History;
	TMap<FName, double> LastSaid;
	TMap<FName, int32> SaidCount;
};
