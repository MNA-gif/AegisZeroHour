// GDD §7.1 Chapter 1 · "Bölüm geçiş ara sahnesi (17:30-18:00)": the Aegis evac helicopter lands on the helipad, Emre jumps
// out, slips, gets up and reports; Vural on the radio; cut to Vural's dark office ("Yemi yuttular.") and the chapter report.
// All numbers and assets of the scene (AAegisHelipadScene) live here. Values: DA_HelipadScene_Ch1.
// Not in GDD (Nebil 20.12.2026): helicopter model MH-6 (Fab, Hephaestus Studio, Standard License); the scene is playable
// (GDD §7.0: the camera is never taken away, the player keeps walking).

#pragma once

#include "CoreMinimal.h"
#include "Engine/DataAsset.h"
#include "Interaction/AegisStoryTrigger.h"
#include "AegisHelipadSceneData.generated.h"

class UStaticMesh;
class USoundBase;
class USoundAttenuation;
class UAnimMontage;
class AAegisCompanion;

UCLASS(BlueprintType)
class AEGISGAMEPLAY_API UAegisHelipadSceneData : public UDataAsset
{
	GENERATED_BODY()

public:
	// ---------- Helicopter look ----------
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Helicopter") TObjectPtr<UStaticMesh> BodyMesh;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Helicopter") TObjectPtr<UStaticMesh> MainRotorMesh;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Helicopter") TObjectPtr<UStaticMesh> RotorHubMesh;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Helicopter") TObjectPtr<UStaticMesh> TailRotorMesh;
	/** The meshes share one pivot (the ground under the skids); these are the rotor centres in mesh space. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Helicopter", meta = (Units = "cm")) FVector MainRotorPivot = FVector(-12.f, 4.f, 203.f);
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Helicopter", meta = (Units = "cm")) FVector TailRotorPivot = FVector(4.f, -381.f, 178.f);
	/** Yaw that turns the model's nose onto the actor's +X (the MH-6 nose points along mesh +Y). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Helicopter") float MeshYaw = -90.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Helicopter", meta = (ClampMin = "0.1")) float MeshScale = 1.3f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Helicopter", meta = (Units = "deg")) float MainRotorSpeed = 1500.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Helicopter", meta = (Units = "deg")) float TailRotorSpeed = 2800.f;

	// ---------- Flight ----------
	/** Where the approach starts, from the landing spot in the scene actor's space (over the sea, high). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Flight", meta = (Units = "cm")) FVector ApproachOffset = FVector(-5000.f, 2500.f, 2600.f);
	/** Fly-in to the hover point above the pad. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Flight", meta = (ClampMin = "0.1", Units = "s")) float ApproachTime = 6.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Flight", meta = (Units = "cm")) float HoverHeight = 350.f;
	/** Hover point -> skids on the pad. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Flight", meta = (ClampMin = "0.1", Units = "s")) float SettleTime = 2.5f;
	/** Nose down while flying in, nose up (flare) just before the hover. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Flight", meta = (Units = "deg")) float ApproachPitch = -12.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Flight", meta = (Units = "deg")) float FlarePitch = 10.f;
	/** Bank into the turn onto the pad. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Flight", meta = (Units = "deg")) float ApproachBank = 14.f;
	/** Small bob while hovering and sitting on the pad with the rotors on. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Flight", meta = (Units = "cm")) float HoverBob = 12.f;

	// ---------- Emre ----------
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Emre") TSubclassOf<AAegisCompanion> EmreClass;
	/** Where he stands in the open cabin before the jump (scene actor space, from the landing spot). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Emre", meta = (Units = "cm")) FVector DoorOffset = FVector(40.f, -170.f, 140.f);
	/** Seconds on the pad before he jumps. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Emre", meta = (ClampMin = "0", Units = "s")) float JumpDelay = 0.8f;
	/** Jump speed out of the door (scene actor space). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Emre", meta = (Units = "cm/s")) FVector JumpVelocity = FVector(0.f, -380.f, 260.f);
	/** The slip on the wet pad (GDD: "yağmurda kayar, toparlanır"). Empty = a short stop instead. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Emre") TObjectPtr<UAnimMontage> SlipMontage;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Emre", meta = (ClampMin = "0", Units = "s")) float SlipTime = 1.2f;
	/** He walks up to this distance in front of the player and faces him. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Emre", meta = (ClampMin = "50", Units = "cm")) float MeetDistance = 230.f;
	/** He stops this far off the player's line of sight, never in front of the gun (GDD §4.13 [YASAK]). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Emre", meta = (ClampMin = "0", ClampMax = "90", Units = "deg")) float MeetSideAngle = 40.f;
	/** The lines start when he is there, or after this long at the latest. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Emre", meta = (ClampMin = "0", Units = "s")) float MeetMaxWait = 4.f;

	// ---------- Lines ----------
	/** Emre's report and Vural on the radio (GDD §7.1). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Lines") TArray<FAegisStoryLine> Lines;

	// ---------- Cut to Vural (GDD §7.1 "Kesme") ----------
	/** Seconds after the last line before the screen goes black. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Cut", meta = (ClampMin = "0", Units = "s")) float CutDelay = 1.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Cut", meta = (ClampMin = "0.1", Units = "s")) float CutFadeTime = 0.6f;
	/** How long the black card stays (typing included). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Cut", meta = (ClampMin = "0.5", Units = "s")) float CutDuration = 5.5f;
	/** The encrypted message Vural types. The receiver is never shown (GDD [ZORUNLU]). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Cut") FText CutMessage;
	/** Shown under the message once it is typed. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Cut") FText CutSent;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Cut", meta = (ClampMin = "1")) float CutTypeRate = 18.f;
	/** Typing starts this long after the card is black. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Cut", meta = (ClampMin = "0", Units = "s")) float CutTypeDelay = 0.8f;
	/** Key clicks while he types (2D, optional). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Cut") TObjectPtr<USoundBase> TypeSound;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Cut", meta = (ClampMin = "0")) float TypeVolume = 0.25f;
	/** Chapter report this long after the card. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Cut", meta = (ClampMin = "0", Units = "s")) float ReportDelay = 0.3f;

	// ---------- Sound ----------
	/** Looping rotor sound on the helicopter (3D). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Sound") TObjectPtr<USoundBase> RotorSound;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Sound") TObjectPtr<USoundAttenuation> RotorAttenuation;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Sound", meta = (ClampMin = "0")) float RotorVolume = 0.8f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Sound", meta = (ClampMin = "0", Units = "s")) float RotorFadeIn = 2.f;
	/** Rotor sound level once the black card is up (the office is quiet). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Sound", meta = (ClampMin = "0", ClampMax = "1")) float RotorVolumeInCut = 0.f;
};
