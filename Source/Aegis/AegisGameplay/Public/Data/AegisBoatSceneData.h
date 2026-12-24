// GDD §7.3 "Bölüm geçiş ara sahnesi (17:00-18:00)" · UAegisBoatSceneData (DA_BoatScene_Ch3): shots, lines, times and assets of the night
// ride on the attack boat.

#pragma once

#include "CoreMinimal.h"
#include "Engine/DataAsset.h"
#include "AegisBoatSceneData.generated.h"

class AAegisCompanion;
class UAegisAirTuning;
class UMaterialInterface;
class USoundBase;
class UStaticMesh;

USTRUCT(BlueprintType)
struct FAegisBoatShot
{
	GENERATED_BODY()
	UPROPERTY(EditAnywhere, BlueprintReadWrite, meta = (Units = "s")) float At = 0.f;
	/** Camera and what it looks at, from the start of the shot to its end (boat space, cm). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite) FVector From = FVector::ZeroVector;
	UPROPERTY(EditAnywhere, BlueprintReadWrite) FVector To = FVector::ZeroVector;
	UPROPERTY(EditAnywhere, BlueprintReadWrite) FVector LookFrom = FVector::ZeroVector;
	UPROPERTY(EditAnywhere, BlueprintReadWrite) FVector LookTo = FVector::ZeroVector;
	UPROPERTY(EditAnywhere, BlueprintReadWrite) float Fov = 70.f;
	/** Share of the boat's rolling the camera takes along (1 = it stands on the deck). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite) float Ride = 0.6f;
};

USTRUCT(BlueprintType)
struct FAegisBoatLine
{
	GENERATED_BODY()
	UPROPERTY(EditAnywhere, BlueprintReadWrite, meta = (Units = "s")) float At = 0.f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite) FName Speaker;
	UPROPERTY(EditAnywhere, BlueprintReadWrite) FText Text;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, meta = (Units = "s")) float Duration = 3.f;
};

UCLASS(BlueprintType)
class AEGISGAMEPLAY_API UAegisBoatSceneData : public UDataAsset
{
	GENERATED_BODY()

public:
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Assets") TObjectPtr<UStaticMesh> BoatMesh;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Assets") TArray<TObjectPtr<UStaticMesh>> ExtraMeshes;
	/** Sky dome of the night (sphere, unlit "is sky" material). Parameters "Moon" (direction to it), "Flash" (lightning 0..1). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Assets") TObjectPtr<UStaticMesh> SkyMesh;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Assets") TObjectPtr<UMaterialInterface> SkyMaterial;
	/** Cards the material throws off the bow. Parameters "Burst" (0..1, the bow hits the water), "Flash". */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Assets") TObjectPtr<UStaticMesh> SprayMesh;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Assets") TObjectPtr<UMaterialInterface> SprayMaterial;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Assets") TObjectPtr<UStaticMesh> SeaMesh;
	/** Parameter "Travel" (cm sailed), "Rough" (wave height). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Assets") TObjectPtr<UMaterialInterface> SeaMaterial;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Assets") TObjectPtr<UStaticMesh> GunMesh;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Assets") TObjectPtr<UStaticMesh> BottleMesh;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Assets") TObjectPtr<UStaticMesh> BeamMesh;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Assets") TObjectPtr<UMaterialInterface> BeamMaterial;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Boat") float LampGlow = 0.10f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Assets") TSubclassOf<AAegisCompanion> EmreClass;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Assets") TObjectPtr<UAegisAirTuning> Air;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Assets") TObjectPtr<USoundBase> SeaSound;
	/** 0 = no storm noise under the dialogue. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Assets", meta = (ClampMin = 0, ClampMax = 1)) float SeaVolume = 0.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Assets") TObjectPtr<USoundBase> EngineSound;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Assets") TObjectPtr<USoundBase> ThunderSound;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Assets") TObjectPtr<USoundBase> PulseSound;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Assets") TObjectPtr<USoundBase> VisorOnSound;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Assets") TObjectPtr<USoundBase> VisorTickSound;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Boat") FVector EmreAt = FVector(-470.f, 40.f, 136.f);
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Boat") float EmreYaw = -75.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Boat") FName HandBone = TEXT("hand_r");
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Boat") FName OtherHandBone = TEXT("hand_l");
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Boat") FTransform GunInHand;
	/** Places on the gun model (barrel +Y): pistol grip, hand guard, muzzle. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Boat") FVector GunGrip = FVector(0.f, -16.f, -5.f);
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Boat") FVector GunGuard = FVector(0.f, 13.f, -4.f);
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Boat") FVector GunMuzzle = FVector(0.f, 53.f, 2.4f);
	/** How far in front of the gun's origin the bottle floats (gun model space: the hand scales the gun up). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Boat") float BottleAhead = 88.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Boat") FVector BottleAt = FVector(-330.f, 60.f, 200.f);
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Boat") float BottleRise = 95.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Boat") float Speed = 1500.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Boat") float RollDegrees = 5.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Boat") float PitchDegrees = 4.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Boat") float Heave = 60.f;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Night") float MoonIntensity = 1.9f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Night") FLinearColor MoonColor = FLinearColor(0.42f, 0.56f, 1.f);
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Night") FRotator MoonAngle = FRotator(-28.f, 158.f, 0.f);
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Night") float FogDensity = 0.03f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Night") FLinearColor FogColor = FLinearColor(0.006f, 0.010f, 0.018f);
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Night") float SkyLight = 0.12f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Night") float Flash = 9.f;
	/** Glow of the screens in the wheelhouse (candela). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Night") float HelmLight = 1.6f;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Time") TArray<FAegisBoatShot> Shots;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Time") TArray<FAegisBoatLine> Lines;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Time") TArray<float> Lightning;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Time", meta = (Units = "s")) float FadeOut = 1.2f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Time", meta = (Units = "s")) float FadeIn = 1.6f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Time", meta = (Units = "s")) float BottleUp = 7.2f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Time", meta = (Units = "s")) float BottleDown = 11.8f;
	/** Kaelen's visor: the panel, the first trace, the second trace, the red line. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Time", meta = (Units = "s")) float VisorOn = 14.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Time", meta = (Units = "s")) float TraceA = 16.2f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Time", meta = (Units = "s")) float TraceB = 18.4f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Time", meta = (Units = "s")) float Match = 20.2f;
	/** L8: something in the corner, for half a second. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Time", meta = (Units = "s")) float Corner = 21.3f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Time", meta = (Units = "s")) float CornerFor = 0.5f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Time", meta = (Units = "s")) float VisorOff = 24.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Time", meta = (Units = "s")) float End = 32.f;
};
