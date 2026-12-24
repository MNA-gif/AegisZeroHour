// GDD §7.1 Chapter 1 · "Bölüm geçiş ara sahnesi (17:30-18:00)": the Aegis evac helicopter lands on the helipad with Emre in the
// cabin. The player walks up to it and the cutscene starts: take-off, then Emre's report and Vural on the radio during the ride
// (Nebil 22.12.2026; before, Emre jumped out and walked to the player); cut to Vural's dark office ("Yemi yuttular.") and the
// chapter report. All numbers and assets of the scene (AAegisHelipadScene) live here. Values: DA_HelipadScene_Ch1.
// Helicopter model MH-6 (Fab, Hephaestus Studio, Standard License).

#pragma once

#include "CoreMinimal.h"
#include "Engine/DataAsset.h"
#include "Data/AegisHeliCabin.h"
#include "Interaction/AegisStoryTrigger.h"
#include "AegisHelipadSceneData.generated.h"

class UStaticMesh;
class USoundBase;
class USoundAttenuation;
class USkeletalMesh;
class UAnimSequence;
class UMaterialInterface;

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

	// ---------- On board ----------
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "On board") TObjectPtr<USkeletalMesh> EmreMesh;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "On board") TObjectPtr<UAnimSequence> EmreIdle;
	/** Played once with each of his lines, then back to the idle. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "On board") TObjectPtr<UAnimSequence> EmreTalk;
	/** The player character, seen from outside during the ride. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "On board") TObjectPtr<USkeletalMesh> KaelenMesh;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "On board") TObjectPtr<UAnimSequence> KaelenIdle;
	/** Played once with each line on the radio (Vural): hand to the helmet. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "On board") TObjectPtr<UAnimSequence> KaelenRadio;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "On board") TObjectPtr<USkeletalMesh> PilotMesh;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "On board") TObjectPtr<UAnimSequence> PilotIdle;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "On board") TObjectPtr<UMaterialInterface> PilotMaterial;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "On board", meta = (ClampMin = "0.1")) float PeopleScale = 1.72f;
	/** Seats and shots in the MH-6 (the Kestrel's are in DA_RotorWash). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "On board") FAegisHeliCabin Cabin;

	// ---------- Ride ----------
	/** The cutscene starts when the player is this close to the landed helicopter. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Ride", meta = (ClampMin = "100", Units = "cm")) float BoardDistance = 480.f;
	/** Fade to black before, and out of black after the first cut. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Ride", meta = (ClampMin = "0.05", Units = "s")) float BoardFade = 0.5f;
	/** Seen from the pad: straight up, then away over the sea. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Ride", meta = (ClampMin = "0.5", Units = "s")) float TakeoffTime = 5.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Ride", meta = (Units = "cm")) float TakeoffHeight = 900.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Ride", meta = (Units = "cm")) float TakeoffForward = 2600.f;
	/** Way it leaves (world). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Ride", meta = (Units = "deg")) float TakeoffYaw = 0.f;
	/** Cruise: a straight line along the coast (world space), under the cut after the take-off. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Ride", meta = (Units = "cm")) FVector RideStart = FVector(30000.f, 13000.f, 3200.f);
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Ride", meta = (Units = "deg")) float RideYaw = 0.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Ride", meta = (Units = "cm/s")) float RideSpeed = 2600.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Ride", meta = (Units = "deg")) float RidePitch = -4.f;
	/** Slow swaying of the helicopter, and the small shake of the camera in it (degrees). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Ride", meta = (Units = "deg")) float RideSway = 2.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Ride", meta = (Units = "deg")) float RideCameraShake = 0.25f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Ride") float RideFstop = 5.6f;
	/** Light on the faces (cd). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Ride", meta = (ClampMin = "0")) float RideLight = 60.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Ride") FLinearColor RideLightColor = FLinearColor(0.75f, 0.87f, 1.f);
	/** City lights sweeping through the open door (cd), one every CityLightEvery seconds. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Ride", meta = (ClampMin = "0")) float CityLight = 70.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Ride") FLinearColor CityLightColor = FLinearColor(1.f, 0.62f, 0.3f);
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Ride", meta = (ClampMin = "0.2", Units = "s")) float CityLightEvery = 2.8f;
	/** Light on the helicopter in the shots from outside (cd), and where it stands (from the helicopter, its heading; always on the camera's side). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Ride", meta = (ClampMin = "0")) float HullLight = 9000.f;
	/** Share of it in the shots from the pad, and in the cabin. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Ride", meta = (ClampMin = "0")) float HullLightOnPad = 0.3f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Ride", meta = (ClampMin = "0")) float HullLightInCabin = 0.12f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Ride", meta = (Units = "cm")) FVector HullLightAt = FVector(700.f, -900.f, 900.f);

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
	/** Confirmation when "sent" appears (2D, optional). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Cut") TObjectPtr<USoundBase> SentSound;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Cut", meta = (ClampMin = "0")) float SentVolume = 0.6f;
	/** Chapter report this long after the card. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Cut", meta = (ClampMin = "0", Units = "s")) float ReportDelay = 0.3f;

	// ---------- Sound ----------
	/** Looping rotor sound on the helicopter (3D). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Sound") TObjectPtr<USoundBase> RotorSound;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Sound") TObjectPtr<USoundAttenuation> RotorAttenuation;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Sound", meta = (ClampMin = "0")) float RotorVolume = 0.8f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Sound", meta = (ClampMin = "0", Units = "s")) float RotorFadeIn = 2.f;
	/** During the ride the rotor goes to the background: level, muffling (low pass) and how long the change takes. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Sound", meta = (ClampMin = "0", ClampMax = "1")) float RotorVolumeInRide = 0.28f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Sound", meta = (ClampMin = "100", Units = "Hz")) float RotorLowPassInRide = 1100.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Sound", meta = (ClampMin = "0", Units = "s")) float RotorRideFade = 1.2f;
	/** Rotor sound level once the black card is up (the office is quiet). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Sound", meta = (ClampMin = "0", ClampMax = "1")) float RotorVolumeInCut = 0.f;
};
