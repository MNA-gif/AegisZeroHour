// GDD §7.1 chapter-end scene, §19.7 (Not in GDD, Karahan 22.12.2026) · what a landing helicopter does to the place: spray, scraps,
// bent rain, push, rumble, search light. Values: DA_RotorWash. Also our own helicopter ("Kestrel", Tools/Content/Models/Vehicles):
// it flies when the MH-6 of DA_HelipadScene_Ch1 is not installed (Fab licence, not in the repo).

#pragma once

#include "CoreMinimal.h"
#include "Engine/DataAsset.h"
#include "Data/AegisHeliCabin.h"
#include "AegisRotorWashData.generated.h"

class UMaterialInterface;
class USoundBase;
class UStaticMesh;

UCLASS(BlueprintType)
class AEGISGAMEPLAY_API UAegisRotorWashData : public UDataAsset
{
	GENERATED_BODY()

public:
	// ---------- Own helicopter: nose +X, pivot under the skids, rotor meshes modelled in place ----------
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Helicopter") TObjectPtr<UStaticMesh> BodyMesh;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Helicopter") TObjectPtr<UStaticMesh> MainRotorMesh;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Helicopter") TObjectPtr<UStaticMesh> TailFanMesh;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Helicopter", meta = (Units = "cm")) FVector TailFanPivot = FVector(-662.f, 0.f, 214.f);

	/** Seats and camera shots of the ride in it. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Helicopter") FAegisHeliCabin Cabin;

	// ---------- Wind ----------
	/** Quads blown outwards over the ground by the material: spray, and scraps of paper and leaves. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Wind") TObjectPtr<UStaticMesh> WashMesh;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Wind") TArray<TObjectPtr<UMaterialInterface>> WashMaterials;
	/** The wind reaches the ground from this height of the skids. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Wind", meta = (Units = "cm")) float WashHeight = 1900.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Wind", meta = (Units = "cm")) float WashRadius = 2400.f;
	/** Left over once it stands on the pad with the rotors turning. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Wind", meta = (ClampMin = "0", ClampMax = "1")) float WashOnPad = 0.45f;
	/** Push on the player next to the pad. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Wind", meta = (Units = "cm/s^2")) float PlayerPush = 1500.f;
	/** Steady camera rumble next to it (degrees), and the jolt when the skids hit the ground. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Wind", meta = (Units = "deg")) float Rumble = 0.42f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Wind", meta = (Units = "deg")) float TouchdownShake = 3.2f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Wind", meta = (Units = "cm")) float ShakeRadius = 5200.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Wind") TObjectPtr<USoundBase> TouchdownSound;
	/** Search light under the nose (cd) and the red strobe on the tail. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Wind", meta = (ClampMin = "0")) float SearchLight = 9000.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Wind", meta = (ClampMin = "0")) float Strobe = 260.f;
};
