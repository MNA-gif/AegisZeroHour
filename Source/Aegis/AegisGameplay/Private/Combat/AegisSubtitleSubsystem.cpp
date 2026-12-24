// GDD §13 Subtitles · UAegisSubtitleSubsystem

#include "Combat/AegisSubtitleSubsystem.h"
#include "Data/AegisAccessibilitySettings.h"
#include "Engine/World.h"
#include "Data/AegisCombatTuning.h"
#include "Kismet/GameplayStatics.h"
#include "GameFramework/Pawn.h"
#include "AegisGameplaySettings.h"
#include "Data/AegisVoiceTable.h"
#include "Components/AudioComponent.h"
#include "Sound/SoundBase.h"

UAegisSubtitleSubsystem* UAegisSubtitleSubsystem::Get(const UObject* WorldContext)
{
	const UWorld* World = WorldContext ? WorldContext->GetWorld() : nullptr;
	return World ? World->GetSubsystem<UAegisSubtitleSubsystem>() : nullptr;
}

bool UAegisSubtitleSubsystem::PushBark(FName Speaker, const FText& Text, float Duration)
{
	for (const TPair<FName, TWeakObjectPtr<UAudioComponent>>& V : ActiveVoices)
	{
		if (V.Key != Speaker && V.Value.IsValid() && V.Value->IsPlaying()) { return false; }
	}
	BarkSpeaker = NAME_None;
	Push(Speaker, Text, Duration);
	BarkSpeaker = Speaker;
	return true;
}

void UAegisSubtitleSubsystem::Push(FName Speaker, const FText& Text, float Duration)
{
	if (!BarkSpeaker.IsNone())
	{
		if (BarkSpeaker != Speaker) { StopVoice(BarkSpeaker); }
		BarkSpeaker = NAME_None;
	}
	FAegisSubtitleLine Line;
	Line.Speaker = Speaker;
	Line.Text = Text;
	const float Voice = PlayVoice(Speaker, Text);
	Line.EndTime = GetWorld()->GetRealTimeSeconds() + FMath::Max(Duration, Voice);
	History.Add(Line);
	if (History.Num() > 200) { History.RemoveAt(0); }
	OnSubtitle.Broadcast(Line);
}

TArray<FAegisSubtitleLine> UAegisSubtitleSubsystem::GetActiveLines() const
{
	TArray<FAegisSubtitleLine> Out;
	const UAegisAccessibilitySettings* A = UAegisAccessibilityLibrary::Get();
	const double Now = GetWorld()->GetRealTimeSeconds();
	int32 Speech = 0, Sfx = 0;
	for (int32 i = History.Num() - 1; i >= 0; --i)
	{
		const FAegisSubtitleLine& L = History[i];
		if (L.EndTime <= Now) { continue; }
		if (L.bSfx ? (!A->bSfxCaptions || ++Sfx > 3) : (!A->bSubtitles || ++Speech > 3)) { continue; }
		Out.Insert(L, 0);
	}
	return Out;
}

bool UAegisSubtitleSubsystem::SayOnce(FName Speaker, FName Key, const FText& Text, float Duration, float RepeatSeconds)
{
	const double Now = GetWorld()->GetRealTimeSeconds();
	if (const double* Last = LastSaid.Find(Key)) { if (Now - *Last < RepeatSeconds) { return false; } }
	LastSaid.Add(Key, Now);
	++SaidCount.FindOrAdd(Key);
	FAegisSubtitleLine Line;
	Line.Speaker = Speaker;
	Line.Text = Text;
	Line.Key = Key;
	const float Voice = PlayVoice(Speaker, Text);
	Line.EndTime = Now + FMath::Max(Duration, Voice);
	History.Add(Line);
	if (History.Num() > 200) { History.RemoveAt(0); }
	OnSubtitle.Broadcast(Line);
	return true;
}

const UAegisVoiceTable* UAegisSubtitleSubsystem::GetVoiceTable() const
{
	if (!bVoiceTableLoaded)
	{
		bVoiceTableLoaded = true;
		VoiceTable = GetDefault<UAegisGameplaySettings>()->VoiceTable.LoadSynchronous();
	}
	return VoiceTable;
}

float UAegisSubtitleSubsystem::GetVoiceDuration(const FText& Text) const
{
	const UAegisVoiceTable* Table = GetVoiceTable();
	const USoundBase* Sound = Table ? Table->FindVoice(Text) : nullptr;
	return Sound ? Sound->GetDuration() + Table->SubtitleTail : 0.f;
}

bool UAegisSubtitleSubsystem::IsVoicePlaying() const
{
	for (const TPair<FName, TWeakObjectPtr<UAudioComponent>>& V : ActiveVoices)
	{
		if (V.Value.IsValid() && V.Value->IsPlaying()) { return true; }
	}
	return false;
}

void UAegisSubtitleSubsystem::StopVoice(FName Speaker)
{
	if (TWeakObjectPtr<UAudioComponent>* V = ActiveVoices.Find(Speaker)) { if (V->IsValid()) { (*V)->FadeOut(0.05f, 0.f); } }
	const double Now = GetWorld()->GetRealTimeSeconds();
	for (FAegisSubtitleLine& L : History) { if (L.Speaker == Speaker) { L.EndTime = FMath::Min(L.EndTime, Now); } }
}

float UAegisSubtitleSubsystem::PlayVoice(FName Speaker, const FText& Text)
{
	const UAegisVoiceTable* Table = GetVoiceTable();
	USoundBase* Sound = Table ? Table->FindVoice(Text) : nullptr;
	if (!Sound) { return 0.f; }
	if (Table->bCutSameSpeaker)
	{
		if (TWeakObjectPtr<UAudioComponent>* Old = ActiveVoices.Find(Speaker)) { if (Old->IsValid()) { (*Old)->Stop(); } }
	}
	if (UAudioComponent* Comp = UGameplayStatics::SpawnSound2D(this, Sound, Table->Volume))
	{
		ActiveVoices.Add(Speaker, Comp);
		++VoicePlays;
	}
	return Sound->GetDuration() + Table->SubtitleTail;
}

bool UAegisSubtitleSubsystem::PushSfx(FName Key, const FText& Text, FVector Where, float Duration, float RepeatSeconds)
{
	if (Text.IsEmpty()) { return false; }
	const double Now = GetWorld()->GetRealTimeSeconds();
	if (const double* Last = LastSaid.Find(Key)) { if (Now - *Last < RepeatSeconds) { return false; } }
	LastSaid.Add(Key, Now);
	++SaidCount.FindOrAdd(Key);
	FAegisSubtitleLine Line;
	Line.Speaker = TEXT("SFX");
	Line.Text = Text;
	Line.Key = Key;
	Line.bSfx = true;
	Line.Location = Where;
	Line.EndTime = Now + Duration;
	History.Add(Line);
	if (History.Num() > 200) { History.RemoveAt(0); }
	OnSubtitle.Broadcast(Line);
	return true;
}

int32 UAegisSubtitleSubsystem::GetSaidCount(FName Key) const
{
	const int32* N = SaidCount.Find(Key);
	return N ? *N : 0;
}

void UAegisSubtitleSubsystem::CaptionSound(const AActor* Source, const UAegisCombatTuning* Tuning, FName Key)
{
	if (!Source || !Tuning) { return; }
	const FText* Text = Tuning->SfxCaptions.Find(Key);
	const APawn* P = UGameplayStatics::GetPlayerPawn(Source, 0);
	UAegisSubtitleSubsystem* Sub = Get(Source);
	if (!Text || !P || !Sub || FVector::Dist(P->GetActorLocation(), Source->GetActorLocation()) > Tuning->SfxCaptionRange) { return; }
	Sub->PushSfx(FName(*FString::Printf(TEXT("%s_%s"), *Key.ToString(), *Source->GetName())), *Text, Source->GetActorLocation());
}
