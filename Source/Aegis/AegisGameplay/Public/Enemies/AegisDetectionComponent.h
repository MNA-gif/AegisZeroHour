// GDD §4.9 Stealth · UAegisDetectionComponent: the detection meter and alarm state of one enemy.
// Sight: the player inside the enemy's cone (SightConeDegrees) and range (SightRadius, down to DarkSightRadius in the dark),
// with a clear line, fills the meter: faster up close, x stance (crouch 0.5, run 1.0, slide/dash 1.5), x light.
// Noise (gunshot, dash, ground slam) inside its radius adds NoiseGain. Full meter = detected: OnDetected fires once.
// Without sight or noise the meter drains after a delay. The HUD draws the meter as a white -> yellow -> red arc.
// Alarm states (GDD §4.9 table):
//   Hidden     -> Suspicious when the meter starts to fill or a noise is heard; -> Search when it sees a corpse.
//   Suspicious -> walks to the last sight / noise point with its flashlight on; -> Combat when detected;
//                 -> Hidden 15 s after the last stimulus.
//   Search     -> walks random points around the search centre, flashlight on; -> Combat when detected;
//                 -> Suspicious after 60 s (a new corpse starts it again).
//   Combat     -> the AI has the player as target; the zone (AAegisAlarmZone) goes to Combat and starts its Storm arena;
//                 -> Search after 45 s without contact (sight or a hit), shared by the zone.

#pragma once

#include "CoreMinimal.h"
#include "Components/ActorComponent.h"
#include "Data/AegisDetectionTuning.h"
#include "AegisDetectionComponent.generated.h"

class AAegisEnemyBase;
class AAegisAlarmZone;
class USpotLightComponent;
struct FAegisDamageResult;

UENUM(BlueprintType)
enum class EAegisDetectionStage : uint8
{
	/** Meter empty. */
	None,
	/** White arc. */
	Noticing,
	/** Yellow arc (meter >= SuspiciousThreshold). */
	Suspicious,
	/** Red arc: the meter is full. */
	Detected
};

/** GDD §4.9 alarm states (order = how alarmed). */
UENUM(BlueprintType)
enum class EAegisAlarmState : uint8
{
	Hidden,
	Suspicious,
	Search,
	Combat
};

DECLARE_DYNAMIC_MULTICAST_DELEGATE_OneParam(FAegisDetectedSignature, AActor*, DetectedActor);
DECLARE_DYNAMIC_MULTICAST_DELEGATE_TwoParams(FAegisNoiseHeardSignature, FVector, Location, EAegisNoiseType, Type);
DECLARE_DYNAMIC_MULTICAST_DELEGATE_TwoParams(FAegisAlarmStateSignature, EAegisAlarmState, OldState, EAegisAlarmState, NewState);

UCLASS(ClassGroup = (Aegis), meta = (BlueprintSpawnableComponent))
class AEGISGAMEPLAY_API UAegisDetectionComponent : public UActorComponent
{
	GENERATED_BODY()

public:
	UAegisDetectionComponent();

	virtual void BeginPlay() override;
	virtual void EndPlay(const EEndPlayReason::Type Reason) override;
	virtual void TickComponent(float DeltaTime, ELevelTick TickType, FActorComponentTickFunction* ThisTickFunction) override;

	// ---------- Meter ----------

	/** 0..1. */
	UFUNCTION(BlueprintPure, Category = "Aegis|Detection") float GetMeter() const { return Meter; }
	UFUNCTION(BlueprintPure, Category = "Aegis|Detection") bool IsDetected() const { return bDetected; }
	UFUNCTION(BlueprintPure, Category = "Aegis|Detection") AActor* GetDetectedActor() const { return DetectedActor.Get(); }
	UFUNCTION(BlueprintPure, Category = "Aegis|Detection") EAegisDetectionStage GetStage() const;
	/** The player was in sight this frame. */
	UFUNCTION(BlueprintPure, Category = "Aegis|Detection") bool CanSeePlayer() const { return bSeesPlayer; }
	/** Sight range right now (blended by the light level at the player). */
	UFUNCTION(BlueprintPure, Category = "Aegis|Detection") float GetSightRadiusNow() const { return SightRadiusNow; }
	/** Light level at the player and stance multiplier used this frame (tests, aegis.AI.ShowDetection). */
	UFUNCTION(BlueprintPure, Category = "Aegis|Detection") float GetLightLevelNow() const { return LightLevelNow; }
	UFUNCTION(BlueprintPure, Category = "Aegis|Detection") float GetStanceMultiplierNow() const { return StanceMultiplierNow; }
	/** Where the last sight or noise came from (Suspicious walks there). */
	UFUNCTION(BlueprintPure, Category = "Aegis|Detection") FVector GetLastStimulusLocation() const { return LastStimulusLocation; }
	UFUNCTION(BlueprintPure, Category = "Aegis|Detection") int32 GetNoisesHeard() const { return NoisesHeard; }
	/** The HUD draws the arc (meter above 0, or a short while after detection). */
	UFUNCTION(BlueprintPure, Category = "Aegis|Detection") bool ShouldShowMeter() const;

	/** Detected without the meter (damage, arena alert, zone alarm): the meter is full, no arc is shown, state Combat. */
	void MarkDetected(AActor* Actor);
	/** Back to unseen and Hidden (tests). */
	UFUNCTION(BlueprintCallable, Category = "Aegis|Detection") void ResetDetection();
	/** This enemy hears a noise if it is inside the noise radius from its DA_DetectionTuning. */
	void HearNoise(FVector Location, EAegisNoiseType Type, AActor* NoiseInstigator);

	/** GDD §4.9: a player noise; every living enemy in range hears it. */
	UFUNCTION(BlueprintCallable, Category = "Aegis|Detection", meta = (WorldContext = "WorldContext"))
	static void ReportNoise(const UObject* WorldContext, FVector Location, EAegisNoiseType Type, AActor* NoiseInstigator);

	const UAegisDetectionTuning* GetTuning() const;

	// ---------- Alarm state ----------

	UFUNCTION(BlueprintPure, Category = "Aegis|Alarm") EAegisAlarmState GetAlarmState() const { return AlarmState; }
	/** Seconds until the current state times out (Suspicious / Search / Combat), 0 in Hidden. */
	UFUNCTION(BlueprintPure, Category = "Aegis|Alarm") float GetAlarmTimeLeft() const;
	/** Search walks around this point (the corpse, or where the player was last seen). */
	UFUNCTION(BlueprintPure, Category = "Aegis|Alarm") FVector GetSearchCenter() const { return SearchCenter; }
	UFUNCTION(BlueprintPure, Category = "Aegis|Alarm") AAegisAlarmZone* GetZone() const { return Zone.Get(); }
	void SetZone(AAegisAlarmZone* InZone);
	UFUNCTION(BlueprintPure, Category = "Aegis|Alarm") bool IsFlashlightOn() const;
	UFUNCTION(BlueprintPure, Category = "Aegis|Alarm") int32 GetCorpsesFound() const { return CorpsesSeen.Num(); }
	/** Contact in Combat (sight or a hit): the 45 s Combat timer starts again. The zone shares it. */
	void NoteContact(bool bShareWithZone = true);
	/** The zone went to Combat: this enemy joins with the player as target. */
	void JoinCombat(AActor* Target);
	/** GDD §4.9 takedown witness: if it sees Location, it turns Suspicious (the victim does not count as a found corpse). */
	void WitnessTakedown(FVector Location, AActor* Victim);
	/** A stimulus without meter (fuse box lights out): Hidden / Suspicious enemies walk to Location. False in Combat. */
	bool Investigate(FVector Location);
	UFUNCTION(BlueprintPure, Category = "Aegis|Alarm") int32 GetTakedownsWitnessed() const { return TakedownsWitnessed; }

	/** Sets the state (tests, cheats); Search uses the last stimulus location as its centre. */
	UFUNCTION(BlueprintCallable, Category = "Aegis|Alarm") void ForceAlarmState(EAegisAlarmState NewState);

	UPROPERTY(BlueprintAssignable, Category = "Aegis|Detection") FAegisDetectedSignature OnDetected;
	UPROPERTY(BlueprintAssignable, Category = "Aegis|Detection") FAegisNoiseHeardSignature OnNoiseHeard;
	UPROPERTY(BlueprintAssignable, Category = "Aegis|Alarm") FAegisAlarmStateSignature OnAlarmStateChanged;

private:
	bool CheckSight(const APawn* Player, float& OutDistance) const;
	bool CanSeePoint(const FVector& Point, float Range, const AActor* IgnoreActor) const;
	float GetStanceMultiplier(const APawn* Player) const;
	void AddMeter(float Amount, AActor* Source);
	void SetAlarmState(EAegisAlarmState NewState);
	void LookForCorpses();
	void UpdateAlarm();
	void UpdateFlashlight();
	AAegisEnemyBase* GetEnemy() const;
	UFUNCTION() void HandleOwnerDamaged(const FAegisDamageResult& Result);

	float Meter = 0.f;
	bool bDetected = false;
	bool bShowDetected = false;
	bool bSeesPlayer = false;
	TWeakObjectPtr<AActor> DetectedActor;
	/** Own clock (the owner's time dilation applies: Chrono Reflex and aegis.AI.Freeze slow it). */
	double LocalTime = 0.0;
	double LastStimulusTime = -1000.0;
	double DetectedTime = -1000.0;
	FVector LastStimulusLocation = FVector::ZeroVector;
	float SightRadiusNow = 0.f;
	float LightLevelNow = 1.f;
	float StanceMultiplierNow = 1.f;
	int32 NoisesHeard = 0;
	int32 TakedownsWitnessed = 0;

	EAegisAlarmState AlarmState = EAegisAlarmState::Hidden;
	/** The state's timer runs from here (entering, or the last stimulus / contact). */
	double AlarmClock = 0.0;
	FVector SearchCenter = FVector::ZeroVector;
	TSet<TWeakObjectPtr<AActor>> CorpsesSeen;
	TWeakObjectPtr<AAegisAlarmZone> Zone;

	UPROPERTY(Transient) TObjectPtr<USpotLightComponent> Flashlight;
};
