// GDD §4.13 Hack points / §7.2 Chapter 2 · AAegisHackBarrier: a security door or a laser grid that Emre's hack terminals
// open. Each segment is tied to one terminal: when that terminal is done, the segment goes down (a door panel sinks into
// the floor, a laser strip switches off). While up, a segment blocks pawns and bullets (Visibility), so a boss behind a
// laser grid cannot be shot or reached (Frost phase 1). Lasers hurt whoever touches them.

#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "Data/AegisProgress.h"
#include "AegisHackBarrier.generated.h"

class AAegisHackTerminal;
class UBoxComponent;
class UStaticMeshComponent;
class UPointLightComponent;
class UMaterialInstanceDynamic;

UENUM(BlueprintType)
enum class EAegisBarrierStyle : uint8
{
	Door,    // a solid panel
	Laser    // glowing red beams, damage on touch
};

USTRUCT(BlueprintType)
struct FAegisBarrierSegment
{
	GENERATED_BODY()
	/** Local centre of the segment (actor space). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite) FVector Center = FVector(0.f, 0.f, 200.f);
	/** Half size (actor space): X thickness, Y width, Z height. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite) FVector Extent = FVector(25.f, 200.f, 200.f);
	/** The terminal that opens this segment; none = opens with the first done terminal of the barrier. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite) TObjectPtr<AAegisHackTerminal> Terminal;
};

DECLARE_DYNAMIC_MULTICAST_DELEGATE_OneParam(FAegisBarrierSegmentSignature, int32, Segment);
DECLARE_DYNAMIC_MULTICAST_DELEGATE(FAegisBarrierOpenSignature);

UCLASS()
class AEGISGAMEPLAY_API AAegisHackBarrier : public AActor, public IAegisProgress
{
	GENERATED_BODY()

public:
	virtual int32 GetProgressState() const override { return GetOpenMask(); }
	virtual void RestoreProgressState(int32 State) override;

	AAegisHackBarrier();
	virtual void Tick(float DeltaSeconds) override;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Aegis|Barrier") EAegisBarrierStyle Style = EAegisBarrierStyle::Door;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Aegis|Barrier") TArray<FAegisBarrierSegment> Segments;
	/** Laser damage per second while touching (player and enemies). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Aegis|Barrier") float LaserDamagePerSecond = 40.f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Aegis|Barrier", meta = (Units = "s")) float OpenSeconds = 1.2f;

	// ---- GDD §18.3: what to do is always clear ----
	/** HUD line while the objective runs ("... 1/3" is added). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Aegis|Barrier") FText ObjectiveText;
	/** HUD line for a moment when a strip goes down / when the last one goes down. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Aegis|Barrier") FText StripDownText;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Aegis|Barrier") FText AllDownText;
	/** Glowing cable on the floor from every terminal to its segment; it fills up with the hack. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Aegis|Barrier") bool bCables = true;
	/** The fight at this barrier is on: Emre goes from terminal to terminal by himself, the HUD shows the objective. */
	UFUNCTION(BlueprintCallable, Category = "Aegis|Barrier") void SetObjectiveActive(bool bActive);
	UFUNCTION(BlueprintPure, Category = "Aegis|Barrier") bool IsObjectiveActive() const { return bObjective && !IsFullyOpen(); }
	/** The terminal Emre works on (or walks to); none while the objective is off. */
	UFUNCTION(BlueprintPure, Category = "Aegis|Barrier") AAegisHackTerminal* GetCurrentTerminal() const { return Current.Get(); }
	/** Seconds since the last strip went down while the objective ran (large = none). */
	UFUNCTION(BlueprintPure, Category = "Aegis|Barrier") float GetTimeSinceStrip() const;
	/** The barrier whose objective is running or just ended (HUD). */
	static AAegisHackBarrier* GetObjectiveBarrier(const UObject* WorldContext);

	UFUNCTION(BlueprintCallable, Category = "Aegis|Barrier") void OpenSegment(int32 Index);
	UFUNCTION(BlueprintCallable, Category = "Aegis|Barrier") void OpenAll();
	/** Back to closed (tests). */
	UFUNCTION(BlueprintCallable, Category = "Aegis|Barrier") void ResetBarrier();
	UFUNCTION(BlueprintPure, Category = "Aegis|Barrier") bool IsSegmentOpen(int32 Index) const;
	int32 GetOpenMask() const;
	UFUNCTION(BlueprintPure, Category = "Aegis|Barrier") int32 GetOpenCount() const;
	UFUNCTION(BlueprintPure, Category = "Aegis|Barrier") bool IsFullyOpen() const { return GetOpenCount() == Segments.Num(); }

	UPROPERTY(BlueprintAssignable, Category = "Aegis|Barrier") FAegisBarrierSegmentSignature OnSegmentOpened;
	UPROPERTY(BlueprintAssignable, Category = "Aegis|Barrier") FAegisBarrierOpenSignature OnFullyOpen;

protected:
	virtual void BeginPlay() override;
	void BuildParts();

	UPROPERTY(VisibleAnywhere, Category = "Aegis|Barrier") TObjectPtr<USceneComponent> Root;
	UPROPERTY(Transient) TArray<TObjectPtr<UBoxComponent>> Blockers;
	UPROPERTY(Transient) TArray<TObjectPtr<UStaticMeshComponent>> Visuals;
	UPROPERTY(Transient) TArray<TObjectPtr<UPointLightComponent>> Lights;
	UPROPERTY(Transient) TArray<TObjectPtr<UMaterialInstanceDynamic>> MIDs;
	/** Two legs per segment, each with a filled and an empty part. */
	UPROPERTY(Transient) TArray<TObjectPtr<UStaticMeshComponent>> Cables;
	UPROPERTY(Transient) TObjectPtr<UMaterialInstanceDynamic> CableDone;
	UPROPERTY(Transient) TArray<TObjectPtr<UMaterialInstanceDynamic>> CableRest;

private:
	TArray<float> OpenAlpha;   // 0 closed .. 1 open
	TArray<bool> bOpen;
	float DamageTick = 0.f;
	void BuildCables();
	void UpdateCables();
	void PickTerminal();
	void SparkSegment(int32 Index) const;
	TArray<FVector> CablePoints;   // 3 per segment: terminal, corner, segment
	TArray<float> CableShown;
	TWeakObjectPtr<AAegisHackTerminal> Current;
	double LastStrip = -1000.0;
	bool bObjective = false;
};
