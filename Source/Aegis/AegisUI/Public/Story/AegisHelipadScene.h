// GDD §7.1 Chapter 1 · "Bölüm geçiş ara sahnesi (17:30-18:00)" · AAegisHelipadScene: the Aegis evac helicopter flies in
// over the sea and lands on the helipad, Emre jumps out, slips on the wet pad, gets up, walks to the player and reports,
// Vural speaks on the radio; then the screen goes black for the cut to Vural's office ("Yemi yuttular. Sibirya'yı
// hazırlayın.", receiver never shown) and the chapter report opens. Playable: the camera stays with the player (GDD §7.0).
// Starts when the player walks into Trigger after WaitForDead (Malik) is dead. Locks ChapterExit until it is over.
// Numbers and assets: UAegisHelipadSceneData (DA_HelipadScene_Ch1).

#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "AegisHelipadScene.generated.h"

class UBoxComponent;
class UStaticMeshComponent;
class UAudioComponent;
class UAegisHelipadSceneData;
class AAegisChapterExit;
class AAegisEnemyBase;
class AAegisCompanion;
class AAegisStoryTrigger;

UENUM(BlueprintType)
enum class EAegisHelipadPhase : uint8
{
	Waiting,     // nothing yet (helicopter hidden)
	Approach,    // flying in to the hover point
	Settle,      // hover -> skids on the pad
	EmreOut,     // Emre jumps, slips, walks to the player
	Lines,       // Emre's report, Vural on the radio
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
	UFUNCTION(BlueprintPure, Category = "Aegis|Story") AAegisCompanion* GetEmre() const { return Emre; }
	UFUNCTION(BlueprintPure, Category = "Aegis|Story") int32 GetLinesSaid() const { return NextLine; }
	/** Height of the skids above the pad (0 = landed). */
	UFUNCTION(BlueprintPure, Category = "Aegis|Story") float GetHeightAbovePad() const;

	/** For the HUD: alpha of the black card (0 = not shown). */
	float GetCutAlpha() const;
	/** For the HUD: the part of the message typed so far, and whether "sent" shows. */
	FString GetCutTyped(bool& bOutSent) const;
	FText GetCutSentText() const;
	/** The running scene in this world, if any (the HUD draws its card). */
	static const AAegisHelipadScene* FindActive(const UObject* WorldContext);

protected:
	virtual void BeginPlay() override;
	void ApplyLook();
	void SetPhase(EAegisHelipadPhase NewPhase);
	void TickFlight(float Dt, double T);
	void TickEmre(double T);
	void TickLines(double T);
	void TickCut(double T);
	void SpawnEmre();
	FVector PlayerLocation() const;
	bool StoryClear() const;
	void StartLines();

private:
	EAegisHelipadPhase Phase = EAegisHelipadPhase::Waiting;
	double PhaseStart = 0.0;
	bool bPlayerInside = false;
	UPROPERTY() TObjectPtr<AAegisCompanion> Emre;
	void TickWind(float Dt);
	UPROPERTY(Transient) TArray<TObjectPtr<UStaticMeshComponent>> WashMeshes;
	UPROPERTY(Transient) TArray<TObjectPtr<class UMaterialInstanceDynamic>> WashMIDs;
	UPROPERTY(Transient) TObjectPtr<class UAegisRotorWashData> WashData;
	bool bOwnHelicopter = false;
	float Wash = 0.f;
	float WashJolt = 0.f;
	float WashClock = 0.f;
	bool bTouchedDown = false;
	bool bEmreLanded = false;
	bool bEmreAirborne = false;               // seen in the air after the jump (landing counts only after that)
	double EmreLandedAt = 0.0;
	bool bEmreWalking = false;
	FVector MeetFrom = FVector::ZeroVector;   // player location the last walk order was aimed at
	double MeetOrderAt = 0.0;
	int32 NextLine = 0;
	double NextLineAt = 0.0;
	double LinesDoneAt = -1.0;
	int32 TypedChars = 0;
	double CutStart = -1.0;
	bool bReportOpened = false;
};
