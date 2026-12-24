// GDD §7.1 Chapter 1 · "Bölüm geçiş ara sahnesi (17:30-18:00)" · AAegisHelipadScene: the Aegis evac helicopter flies in
// over the sea and lands on the helipad; Emre sits in the cabin. When the player walks up to it the cutscene takes over
// (Nebil 22.12.2026): take-off, then Emre reports and Vural speaks on the radio while they fly along the coast, the rotor
// only in the background; then the screen goes black for the cut to Vural's office ("Yemi yuttular. Sibirya'yı
// hazırlayın.", receiver never shown) and the chapter report opens. The jump key skips a line.
// Starts when the player walks into Trigger after WaitForDead (Malik) is dead. Locks ChapterExit until it is over.
// Numbers and assets: UAegisHelipadSceneData (DA_HelipadScene_Ch1); seats and shots: FAegisHeliCabin.

#pragma once

#include "CoreMinimal.h"
#include "Combat/AegisHoldSkip.h"
#include "GameFramework/Actor.h"
#include "AegisHelipadScene.generated.h"

class UBoxComponent;
class UStaticMeshComponent;
class UAudioComponent;
class UAegisHelipadSceneData;
class AAegisChapterExit;
class AAegisEnemyBase;
class USkeletalMeshComponent;
class UCameraComponent;
class UPointLightComponent;
struct FAegisHeliCabin;
struct FAegisRideShot;
class AAegisStoryTrigger;

UENUM(BlueprintType)
enum class EAegisHelipadPhase : uint8
{
	Waiting,     // nothing yet (helicopter hidden)
	Approach,    // flying in to the hover point
	Settle,      // hover -> skids on the pad
	Boarding,    // on the pad, Emre in the cabin: waits for the player to come close
	Takeoff,     // cutscene: fade, then away from the pad
	Lines,       // the ride: Emre's report, Vural on the radio
	Cut,         // black card: Vural types his message
	Done         // report opened
};

UCLASS()
class AEGISUI_API AAegisHelipadScene : public AActor
{
	GENERATED_BODY()

public:
	AAegisHelipadScene();
	virtual void Tick(float DeltaSeconds) override;
	virtual void OnConstruction(const FTransform& Transform) override;

	/** Walk in here to start (relative to the landing spot; placed on the way onto the pad). */
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Aegis|Story") TObjectPtr<UBoxComponent> Trigger;
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Aegis|Story") TObjectPtr<USceneComponent> Flight;
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Aegis|Story") TObjectPtr<UStaticMeshComponent> Body;
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Aegis|Story") TObjectPtr<USceneComponent> MainRotorPivot;
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Aegis|Story") TObjectPtr<UStaticMeshComponent> MainRotor;
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Aegis|Story") TObjectPtr<UStaticMeshComponent> RotorHub;
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Aegis|Story") TObjectPtr<USceneComponent> TailRotorPivot;
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Aegis|Story") TObjectPtr<UStaticMeshComponent> TailRotor;
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Aegis|Story") TObjectPtr<UAudioComponent> RotorAudio;
	/** §19.7: search light under the nose, red strobe on the tail. */
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Aegis|Story") TObjectPtr<class USpotLightComponent> SearchLight;
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Aegis|Story") TObjectPtr<class UPointLightComponent> Strobe;
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Aegis|Story") TObjectPtr<class UPointLightComponent> CabinLight;
	/** On board: Emre from the start, Kaelen once the player is in. */
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Aegis|Story") TObjectPtr<USkeletalMeshComponent> Emre;
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Aegis|Story") TObjectPtr<USkeletalMeshComponent> Kaelen;
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Aegis|Story") TObjectPtr<USkeletalMeshComponent> Pilot;
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Aegis|Story") TObjectPtr<UPointLightComponent> RideLight;
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Aegis|Story") TObjectPtr<class USpotLightComponent> HullLight;
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Aegis|Story") TObjectPtr<UCameraComponent> Camera;
	/** Rotor wind on the ground now, 0..1 (1.6 for a moment at touch-down). */
	UFUNCTION(BlueprintPure, Category = "Aegis|Story") float GetWash() const { return Wash; }

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Aegis|Story") TObjectPtr<UAegisHelipadSceneData> Data;
	/** §19.7: rotor wind and our own helicopter. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Aegis|Story") TSoftObjectPtr<class UAegisRotorWashData> WashAsset;
	/** True while the MH-6 is missing on this machine and the Kestrel flies. */
	UFUNCTION(BlueprintPure, Category = "Aegis|Story") bool UsesOwnHelicopter() const { return bOwnHelicopter; }
	/** Locked while the scene runs; the scene ends the chapter itself. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Aegis|Story") TObjectPtr<AAegisChapterExit> ChapterExit;
	/** The scene waits for this enemy to be dead (the chapter boss). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Aegis|Story") TObjectPtr<AAegisEnemyBase> WaitForDead;
	/** Emre's lines wait until this story trigger has said all its lines (Malik's last words), so subtitles never overlap. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Aegis|Story") TObjectPtr<AAegisStoryTrigger> WaitForStory;

	/** Starts now (tests). */
	UFUNCTION(BlueprintCallable, Category = "Aegis|Story") void Play();
	UFUNCTION(BlueprintPure, Category = "Aegis|Story") EAegisHelipadPhase GetPhase() const { return Phase; }
	/** The cutscene has the camera (from the first cut to the report). */
	UFUNCTION(BlueprintPure, Category = "Aegis|Story") bool IsRiding() const { return bOnBoard; }
	/** Camera shot on screen (-1 = none yet). */
	UFUNCTION(BlueprintPure, Category = "Aegis|Story") int32 GetShot() const { return Shot; }
	UFUNCTION(BlueprintPure, Category = "Aegis|Story") int32 GetLinesSaid() const { return NextLine; }
	/** Height of the skids above the pad (0 = landed). */
	UFUNCTION(BlueprintPure, Category = "Aegis|Story") float GetHeightAbovePad() const;

	/** For the HUD: 0..1 cinema bars, and the black of the boarding fade. */
	float GetLetterbox() const;
	float GetBoardBlack() const;
	/** For the HUD: alpha of the black card (0 = not shown). */
	float GetCutAlpha() const;
	/** For the HUD: the part of the message typed so far, and whether "sent" shows. */
	UFUNCTION(BlueprintPure, Category = "Story") FString GetCutTyped(bool& bOutSent) const;
	FText GetCutSentText() const;
	/** The scene that has the screen in this world, if any (the HUD draws its bars and card). */
	static const AAegisHelipadScene* FindActive(const UObject* WorldContext);

protected:
	virtual void BeginPlay() override;
	void ApplyLook();
	void SetPhase(EAegisHelipadPhase NewPhase);
	void TickFlight(float Dt, double T);
	void TickBoarding();
	void TickTakeoff(double T);
	void TickLines(double T);
	void TickCut(double T);
	void BeginCut();
	FAegisHoldSkip SkipKey;
	/** Player out of the way and safe, camera to this actor (and back). */
	void HoldWorld(bool bHold);
	void StartRide();
	void UpdateCamera(float Dt);
	bool WantsSkip() const;
	const FAegisHeliCabin& Cabin() const;
	FVector PlayerLocation() const;
	bool StoryClear() const;
	void StartLines();

private:
	EAegisHelipadPhase Phase = EAegisHelipadPhase::Waiting;
	double PhaseStart = 0.0;
	bool bPlayerInside = false;
	void TickWind(float Dt);
	UPROPERTY(Transient) TArray<TObjectPtr<UStaticMeshComponent>> WashMeshes;
	UPROPERTY(Transient) TArray<TObjectPtr<class UMaterialInstanceDynamic>> WashMIDs;
	UPROPERTY(Transient) TObjectPtr<class UAegisRotorWashData> WashData;
	bool bOwnHelicopter = false;
	float Wash = 0.f;
	float WashJolt = 0.f;
	float WashClock = 0.f;
	bool bTouchedDown = false;
	bool bOnBoard = false;
	double BoardStart = -1.0;
	double RideClock = -1.0;                  // seconds into the cruise, -1 = still at the pad
	int32 Shot = -1;
	float ShotTime = 0.f;
	double LineStart = 0.0;                   // when the last line began
	bool bEmreTalking = false;
	bool bKaelenRadio = false;
	int32 NextLine = 0;
	double NextLineAt = 0.0;
	int32 TypedChars = 0;
	bool bSentPlayed = false;
	double CutStart = -1.0;
	bool bReportOpened = false;
};
