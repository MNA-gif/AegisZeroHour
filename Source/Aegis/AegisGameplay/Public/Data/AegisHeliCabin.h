// GDD §7.1 (Nebil 22.12.2026) Helicopter ride: who sits where and which camera shots are used. One per helicopter model:
// the MH-6 (DA_HelipadScene_Ch1) and our own Kestrel (DA_RotorWash), used by AAegisHelipadScene.

#pragma once

#include "CoreMinimal.h"
#include "AegisHeliCabin.generated.h"

UENUM(BlueprintType)
enum class EAegisRideSpace : uint8
{
	Cabin,     // fixed to the helicopter (moves and banks with it)
	Follow,    // flies along: the helicopter's position and heading, without its pitch and bank
	Pad        // stands on the ground (scene actor space) and looks at the helicopter
};

USTRUCT(BlueprintType)
struct FAegisRideShot
{
	GENERATED_BODY()
	UPROPERTY(EditAnywhere, BlueprintReadWrite) EAegisRideSpace Space = EAegisRideSpace::Cabin;
	/** The shot starts with this line (-1 = with the take-off) ... */
	UPROPERTY(EditAnywhere, BlueprintReadWrite) int32 Line = -1;
	/** ... plus these seconds. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, meta = (Units = "s")) float At = 0.f;
	/** The camera drifts slowly from From to To, over Seconds. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, meta = (Units = "cm")) FVector From = FVector::ZeroVector;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, meta = (Units = "cm")) FVector To = FVector::ZeroVector;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, meta = (ClampMin = "0.1", Units = "s")) float Seconds = 6.f;
	/** What it looks at (helicopter space). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, meta = (Units = "cm")) FVector Look = FVector::ZeroVector;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, meta = (ClampMin = "5", ClampMax = "120", Units = "deg")) float Fov = 45.f;
};

/** Seats are the point on the cushion under the hips, in helicopter space (nose +X, pivot on the ground under the skids). */
USTRUCT(BlueprintType)
struct FAegisHeliCabin
{
	GENERATED_BODY()
	UPROPERTY(EditAnywhere, BlueprintReadWrite) FVector EmreSeat = FVector::ZeroVector;
	UPROPERTY(EditAnywhere, BlueprintReadWrite) FVector KaelenSeat = FVector::ZeroVector;
	UPROPERTY(EditAnywhere, BlueprintReadWrite) FVector PilotSeat = FVector::ZeroVector;
	/** Way the two passengers face (0 = to the nose). The pilot always faces the nose. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, meta = (Units = "deg")) float PassengerYaw = 0.f;
	/** Soft light on their faces during the ride. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite) FVector LightAt = FVector::ZeroVector;
	UPROPERTY(EditAnywhere, BlueprintReadWrite) TArray<FAegisRideShot> Shots;
};
