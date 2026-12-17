// GDD §4.13 Hack points / §7.2 Chapter 2 · AAegisHackBarrier: a security door or a laser grid that Emre's hack terminals
// open. Each segment is tied to one terminal: when that terminal is done, the segment goes down (a door panel sinks into
// the floor, a laser strip switches off). While up, a segment blocks pawns and bullets (Visibility), so a boss behind a
// laser grid cannot be shot or reached (Frost phase 1). Lasers hurt whoever touches them.

#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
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
class AEGISGAMEPLAY_API AAegisHackBarrier : public AActor
{
	GENERATED_BODY()

public:
	AAegisHackBarrier();
	virtual void Tick(float DeltaSeconds) override;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Aegis|Barrier") EAegisBarrierStyle Style = EAegisBarrierStyle::Door;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Aegis|Barrier") TArray<FAegisBarrierSegment> Segments;
	/** Laser damage per second while touching (player and enemies). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Aegis|Barrier") float LaserDamagePerSecond = 40.f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Aegis|Barrier", meta = (Units = "s")) float OpenSeconds = 1.2f;

	UFUNCTION(BlueprintCallable, Category = "Aegis|Barrier") void OpenSegment(int32 Index);
	UFUNCTION(BlueprintCallable, Category = "Aegis|Barrier") void OpenAll();
	/** Back to closed (tests). */
	UFUNCTION(BlueprintCallable, Category = "Aegis|Barrier") void ResetBarrier();
	UFUNCTION(BlueprintPure, Category = "Aegis|Barrier") bool IsSegmentOpen(int32 Index) const;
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

private:
	TArray<float> OpenAlpha;   // 0 closed .. 1 open
	TArray<bool> bOpen;
	float DamageTick = 0.f;
};
