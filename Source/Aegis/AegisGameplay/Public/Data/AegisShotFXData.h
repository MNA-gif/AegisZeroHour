// GDD §21.12 Effects (§21.0: every hit has a flash, particles and dust, and carries light) · UAegisShotFXData (DA_ShotFX):
// muzzle flashes per weapon, impacts per surface and named bursts (explosions, thrusters). Built by Tools/Content/setup_shot_fx.py.

#pragma once

#include "CoreMinimal.h"
#include "Engine/DataAsset.h"
#include "AegisShotFXData.generated.h"

class UAegisPuffData;

/** What a weapon shows when it fires. Sizes in cm at the muzzle. */
USTRUCT(BlueprintType)
struct FAegisMuzzleLook
{
	GENERATED_BODY()

	/** Weapon id (DA_Weapon_*), "Enemy" or "Companion". */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Muzzle") FName Id;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Muzzle") FLinearColor Core = FLinearColor(14.f, 9.f, 4.f);
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Muzzle") FLinearColor Flame = FLinearColor(9.f, 3.6f, 0.8f);
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Muzzle") float Size = 42.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Muzzle") float Life = 0.05f;
	/** Flame along the barrel, and the jets of a muzzle brake across it. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Muzzle") float Tongue = 60.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Muzzle") int32 SideJets = 0;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Muzzle") float SideJet = 34.f;
	/** Lightning around the muzzle (energy weapons). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Muzzle") float Arcs = 0.f;
	/** Ring that runs off the muzzle. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Muzzle") float Ring = 0.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Muzzle") int32 Sparks = 3;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Muzzle") float SparkSpeed = 900.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Muzzle") float SparkCone = 22.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Muzzle") int32 Smoke = 1;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Muzzle") float SmokeSize = 34.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Muzzle") float SmokeOpacity = 0.16f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Muzzle") FLinearColor SmokeColor = FLinearColor(0.42f, 0.42f, 0.44f);
	/** Streak of the bullet: cm/s, length, width; 0 speed = none. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Tracer") float TracerSpeed = 26000.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Tracer") float TracerLength = 520.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Tracer") float TracerWidth = 2.2f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Tracer") FLinearColor TracerColor = FLinearColor(9.f, 4.4f, 1.3f);
	/** Energy that stays at the hit point for a moment (cm, 0 = none). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Impact") float HitGlow = 0.f;
	/** Light of its own in candela (others than the player: his weapon has a light). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Muzzle") float Light = 0.f;
};

/** What a bullet throws out of a surface. Names are those of DA_BulletHoles, plus Glass. */
USTRUCT(BlueprintType)
struct FAegisSurfaceLook
{
	GENERATED_BODY()

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Surface") FName Name;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Dust") FLinearColor Dust = FLinearColor(0.42f, 0.4f, 0.37f);
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Dust") int32 DustCount = 4;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Dust") float DustSize0 = 12.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Dust") float DustSize1 = 70.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Dust") float DustSpeed = 260.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Dust") float DustLife = 1.1f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Dust") float DustOpacity = 0.5f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Dust") float DustLift = -20.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Dust") float DustCone = 26.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Chips") FLinearColor Chip = FLinearColor(0.3f, 0.29f, 0.27f);
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Chips") int32 Chips = 6;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Chips") float ChipMin = 0.8f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Chips") float ChipMax = 4.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Chips") float ChipSpeed = 420.f;
	/** The pieces glow this much when they leave (metal). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Chips") float ChipHeat = 0.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Sparks") FLinearColor Spark = FLinearColor(10.f, 4.f, 0.9f);
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Sparks") int32 Sparks = 2;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Sparks") float SparkSpeed = 700.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Sparks") float SparkLength = 26.f;
	/** One of these is heard (quieter for a pellet of many). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Sound") TArray<TObjectPtr<class USoundBase>> Sounds;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Sound") float Volume = 0.5f;
	/** Flash at the hit point. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Flash") FLinearColor Flash = FLinearColor(5.f, 2.6f, 0.9f);
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Flash") float FlashSize = 22.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Flash") float Light = 0.f;
};

/** An explosion or a thrust. Sizes and speeds are shares of the radius it is played with, so one look fits every size. */
USTRUCT(BlueprintType)
struct FAegisBurstLook
{
	GENERATED_BODY()

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Burst") FName Name;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Flash") FLinearColor Flash = FLinearColor(16.f, 9.f, 4.f);
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Flash") float FlashSize = 0.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Flash") float FlashLife = 0.1f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Flash") int32 Arcs = 0;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Flash") float ArcLife = 0.35f;
	/** Ring across the direction of the burst (on the ground for an explosion). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Ring") FLinearColor Ring = FLinearColor(3.f, 1.8f, 0.9f);
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Ring") float RingSize = 0.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Ring") float RingLife = 0.35f;
	/** Clouds that glow from inside while they are young. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Fire") int32 Fire = 0;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Fire") FLinearColor FireColor = FLinearColor(0.5f, 0.32f, 0.2f);
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Fire") float FireGlow = 14.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Fire") float FireSize = 0.5f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Fire") float FireSpeed = 1.6f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Fire") float FireLife = 0.9f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Smoke") int32 Smoke = 0;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Smoke") FLinearColor SmokeColor = FLinearColor(0.07f, 0.065f, 0.06f);
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Smoke") float SmokeSize0 = 0.3f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Smoke") float SmokeSize1 = 0.9f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Smoke") float SmokeSpeed = 0.9f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Smoke") float SmokeLife = 3.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Smoke") float SmokeOpacity = 0.6f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Smoke") float SmokeLift = 60.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Smoke") float SmokeCone = 80.f;
	/** Dust that rolls over the ground, away from the centre; without a ground there is none. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Dust") int32 Dust = 0;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Dust") FLinearColor DustColor = FLinearColor(0.38f, 0.34f, 0.3f);
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Dust") float DustSpeed = 2.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Dust") float DustSize = 0.5f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Dust") float DustLife = 1.8f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Dust") float DustOpacity = 0.4f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Sparks") int32 Sparks = 0;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Sparks") FLinearColor SparkColor = FLinearColor(12.f, 4.6f, 0.9f);
	/** cm/s: sparks look the same at every size. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Sparks") float SparkSpeed = 1500.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Sparks") float SparkCone = 80.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Sparks") float SparkLength = 60.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Chips") int32 Chips = 0;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Chips") FLinearColor ChipColor = FLinearColor(0.12f, 0.11f, 0.1f);
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Chips") float ChipHeat = 0.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Light") FLinearColor LightColor = FLinearColor(1.f, 0.55f, 0.22f);
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Light") float Light = 0.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Light") float LightLife = 0.3f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Sound") TArray<TObjectPtr<class USoundBase>> Sounds;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Sound") float Volume = 1.f;
};

UCLASS(BlueprintType)
class AEGISGAMEPLAY_API UAegisShotFXData : public UPrimaryDataAsset
{
	GENERATED_BODY()

public:
	/** The pool all of this is drawn with (its own one: a boss's clouds do not push it out). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Look") TObjectPtr<UAegisPuffData> Puffs;
	/** The first one is the default. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Look") TArray<FAegisMuzzleLook> Muzzles;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Look") TArray<FAegisSurfaceLook> Surfaces;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Look") TArray<FAegisBurstLook> Bursts;
	/** How far bullet impacts are heard. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Sound") TObjectPtr<class USoundAttenuation> ImpactAttenuation;
	/** Flash and smoke of a suppressed shot (shares of the open one). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Look") float SuppressedFlash = 0.22f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Look") float SuppressedSmoke = 1.7f;

	/** Kodiak's shock grenade (cm size, tumbles) and the heart of the ARC-9 singularity. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Projectiles") TObjectPtr<class UStaticMesh> GrenadeMesh;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Projectiles") TObjectPtr<class UStaticMesh> SingularityMesh;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Projectiles") float SingularityFlightScale = 0.28f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Projectiles") float SingularityPullScale = 0.75f;

	/** Post process picture of the thermal sight (M_ThermalView, parameter Amount). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Look") TObjectPtr<class UMaterialInterface> ThermalMaterial;

	const FAegisMuzzleLook* FindMuzzle(FName Id) const;
	const FAegisSurfaceLook* FindSurface(FName Name) const;
	const FAegisBurstLook* FindBurst(FName Name) const;
};
