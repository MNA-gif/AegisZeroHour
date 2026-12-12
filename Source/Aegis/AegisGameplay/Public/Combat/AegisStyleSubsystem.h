// GDD §4.14 Style and chapter report · UAegisStyleSubsystem: live style rank (D C B A S VALKYRIE) and the end-of-chapter report.
// Listens to UAegisCombatEventsSubsystem (kills), the player (damage taken), the economy (stashes) and the alarm states.

#pragma once

#include "CoreMinimal.h"
#include "Subsystems/WorldSubsystem.h"
#include "Data/AegisStyleTuning.h"
#include "Enemies/AegisEnemyBase.h"
#include "AegisStyleSubsystem.generated.h"

UENUM(BlueprintType)
enum class EAegisStyleAction : uint8
{
	Kill, Headshot, GloryKill, StealthKill, AirKill, SlideKick, ChronoKill, WeakPoint
};

USTRUCT(BlueprintType)
struct FAegisChapterReport
{
	GENERATED_BODY()
	UPROPERTY(BlueprintReadOnly) float TimeSeconds = 0.f;
	UPROPERTY(BlueprintReadOnly) int32 Kills = 0;
	UPROPERTY(BlueprintReadOnly) int32 StealthKills = 0;
	UPROPERTY(BlueprintReadOnly) int32 GloryKills = 0;
	UPROPERTY(BlueprintReadOnly) int32 Alarms = 0;
	UPROPERTY(BlueprintReadOnly) int32 Stashes = 0;
	UPROPERTY(BlueprintReadOnly) int32 Intel = 0;
	UPROPERTY(BlueprintReadOnly) EAegisStyleRank BestRank = EAegisStyleRank::D;
	UPROPERTY(BlueprintReadOnly) EAegisStyleRank AverageRank = EAegisStyleRank::D;
	/** Letter grade of the chapter: D C B A S or V. */
	UPROPERTY(BlueprintReadOnly) FString Grade = TEXT("D");
	/** "Hayalet": no alarm. */
	UPROPERTY(BlueprintReadOnly) bool bGhostMedal = false;
	/** "Firtina": average style at S or better. */
	UPROPERTY(BlueprintReadOnly) bool bStormMedal = false;
};

DECLARE_DYNAMIC_MULTICAST_DELEGATE_TwoParams(FAegisStyleRankChangedSignature, EAegisStyleRank, OldRank, EAegisStyleRank, NewRank);
DECLARE_DYNAMIC_MULTICAST_DELEGATE_TwoParams(FAegisStyleActionSignature, EAegisStyleAction, Action, float, Points);

UCLASS()
class AEGISGAMEPLAY_API UAegisStyleSubsystem : public UTickableWorldSubsystem
{
	GENERATED_BODY()

public:
	UFUNCTION(BlueprintPure, Category = "Aegis|Style", meta = (WorldContext = "WorldContext"))
	static UAegisStyleSubsystem* Get(const UObject* WorldContext);

	virtual void OnWorldBeginPlay(UWorld& InWorld) override;
	virtual void Deinitialize() override;
	virtual void Tick(float DeltaTime) override;
	virtual TStatId GetStatId() const override { RETURN_QUICK_DECLARE_CYCLE_STAT(UAegisStyleSubsystem, STATGROUP_Tickables); }
	virtual bool IsTickable() const override { return !IsTemplate() && bStarted; }

	UFUNCTION(BlueprintPure, Category = "Aegis|Style") float GetScore() const { return Score; }
	UFUNCTION(BlueprintPure, Category = "Aegis|Style") EAegisStyleRank GetRank() const { return Rank; }
	/** 0..1 inside the current rank (the HUD bar). */
	UFUNCTION(BlueprintPure, Category = "Aegis|Style") float GetRankProgress() const;
	UFUNCTION(BlueprintPure, Category = "Aegis|Style") static FString RankName(EAegisStyleRank InRank);
	UFUNCTION(BlueprintPure, Category = "Aegis|Style") EAegisStyleRank RankForScore(float InScore) const;
	/** Optional HUD element, on by default (GDD §4.14). */
	UFUNCTION(BlueprintCallable, Category = "Aegis|Style") void SetHudVisible(bool bVisible) { bHudVisible = bVisible; }
	UFUNCTION(BlueprintPure, Category = "Aegis|Style") bool IsHudVisible() const { return bHudVisible; }

	/** Adds the points of an action (with the variety rule). Key = what counts as "the same action" (weapon id, "GK" ...). Returns the points given. */
	UFUNCTION(BlueprintCallable, Category = "Aegis|Style") float NoteAction(EAegisStyleAction Action, FName Key, float BasePoints);
	UFUNCTION(BlueprintCallable, Category = "Aegis|Style") void NoteDamageTaken(float Amount);
	UFUNCTION(BlueprintCallable, Category = "Aegis|Style") void NoteIntel() { ++Report.Intel; }
	UFUNCTION(BlueprintCallable, Category = "Aegis|Style") void NoteAlarm() { ++Report.Alarms; }
	UFUNCTION(BlueprintCallable, Category = "Aegis|Style") void ResetChapter();

	/** The chapter report so far (time, counts, best rank, grade, medals). */
	UFUNCTION(BlueprintCallable, Category = "Aegis|Style") FAegisChapterReport BuildReport() const;
	UFUNCTION(BlueprintPure, Category = "Aegis|Style") const UAegisStyleTuning* GetTuning() const;

	UPROPERTY(BlueprintAssignable, Category = "Aegis|Style") FAegisStyleRankChangedSignature OnRankChanged;
	UPROPERTY(BlueprintAssignable, Category = "Aegis|Style") FAegisStyleActionSignature OnStyleAction;

protected:
	UFUNCTION() void HandleEnemyKilled(AAegisEnemyBase* Enemy, AActor* Killer, EAegisKillType KillType, bool bHeadshot);
	UFUNCTION() void HandlePlayerDamaged(const FAegisDamageResult& Result);
	UFUNCTION() void HandleStash(class AAegisStash* Stash);
	void SetScore(float NewScore);
	void BindPlayer();

	UPROPERTY(Transient) TObjectPtr<const UAegisStyleTuning> Tuning;
	UPROPERTY(Transient) TWeakObjectPtr<class AAegisPlayerCharacter> BoundPlayer;
	float Score = 0.f;
	EAegisStyleRank Rank = EAegisStyleRank::D;
	double LastActionTime = 0.0;
	double ChapterStart = 0.0;
	TArray<FName> Memory;
	FAegisChapterReport Report;
	// time-weighted average of the score
	double ScoreTimeSum = 0.0;
	double ElapsedSum = 0.0;
	float BestScore = 0.f;
	bool bStarted = false;
	bool bHudVisible = true;
	bool bAlarmActive = false;
	double ClockSeconds = 0.0;
};
