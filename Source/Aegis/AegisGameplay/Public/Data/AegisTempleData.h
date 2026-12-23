// GDD §7.3 Chapter 3 "Crimson Temple" · UAegisTempleData (DA_CrimsonTemple): sandstorm, quicksand, sun mirrors, server defence,
// Haddad's drill pit. [AYAR]

#pragma once

#include "CoreMinimal.h"
#include "Engine/DataAsset.h"
#include "AegisTempleData.generated.h"

class AAegisEnemyBase;
class UAegisExplosiveData;
class UAegisSlamFXSettings;
class UMaterialInterface;
class USoundBase;
class UStaticMesh;

UCLASS(BlueprintType)
class AEGISGAMEPLAY_API UAegisTempleData : public UDataAsset
{
	GENERATED_BODY()

public:
	// ---------- Sandstorm (GDD §7.3: every 90 s, 20 s long, 10 m of sight) ----------
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Storm", meta = (ClampMin = "1", Units = "s")) float StormInterval = 90.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Storm", meta = (ClampMin = "1", Units = "s")) float StormLength = 20.f;
	/** The first one comes early: the player has to meet it on the way down. Not in GDD. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Storm", meta = (ClampMin = "0", Units = "s")) float FirstStormAfter = 32.f;
	/** The wall of sand is seen and heard this long before. Not in GDD. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Storm", meta = (ClampMin = "0", Units = "s")) float StormWarning = 6.f;
	/** Enemies in the storm see this far. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Storm", meta = (Units = "cm")) float StormSight = 1000.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Storm") float StormFogDensity = 0.35f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Storm") FLinearColor StormFogColor = FLinearColor(0.52f, 0.25f, 0.10f);
	/** UAegisAirComponent amount in the storm (1 = calm day). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Storm") float StormAir = 2.6f;
	/** Share of the sun that comes through. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Storm", meta = (ClampMin = "0", ClampMax = "1")) float StormSun = 0.22f;
	/** Sand Hunters that come out of the sand in one storm. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Storm") TSubclassOf<AAegisEnemyBase> HunterClass;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Storm", meta = (ClampMin = "0")) int32 HuntersPerStorm = 4;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Storm", meta = (ClampMin = "0")) int32 MaxHuntersAlive = 3;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Storm", meta = (Units = "cm")) float HunterMinDistance = 550.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Storm", meta = (Units = "cm")) float HunterMaxDistance = 950.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Storm") TObjectPtr<USoundBase> StormSound;
	/** Comes in with the first storm and stays until the player leaves the dig; quieter while the air is clear. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Storm") TObjectPtr<USoundBase> StormMusic;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Storm", meta = (ClampMin = "0", ClampMax = "2")) float StormMusicVolume = 0.9f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Storm", meta = (ClampMin = "0", ClampMax = "2")) float StormMusicCalmVolume = 0.55f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Storm") TObjectPtr<USoundBase> StormWarningSound;

	// ---------- Quicksand (GDD §7.3: pulls within 8 m of the drill) ----------
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Quicksand", meta = (Units = "cm")) float PullRadius = 800.f;
	/** Pull at the drill; it fades out to the rim. A walk (600) gets out of the outer half, the inner half needs a dash or a double jump. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Quicksand", meta = (Units = "cm/s")) float PullSpeed = 640.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Quicksand", meta = (Units = "cm")) float CoreRadius = 170.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Quicksand") float CoreDamage = 28.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Quicksand", meta = (Units = "cm/s")) float CoreThrow = 1150.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Quicksand") float DrillDegreesPerSecond = 210.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Quicksand") TObjectPtr<USoundBase> DrillSound;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Quicksand") TObjectPtr<USoundBase> DrillHitSound;

	// ---------- Sun mirrors ----------
	/** Fastest turn of a mirror in the player's hands, and how quickly it follows his look. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Mirrors", meta = (Units = "deg")) float MirrorTurnSpeed = 85.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Mirrors", meta = (ClampMin = "0.5")) float MirrorFollow = 7.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Mirrors", meta = (ClampMin = "0", Units = "s")) float MirrorHold = 0.15f;
	/** Further away than this the hands let go. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Mirrors", meta = (Units = "cm")) float MirrorReach = 330.f;
	/** A goal closer to the look than this angle pulls the light in. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Mirrors", meta = (Units = "deg")) float MirrorAssist = 4.f;
	/** So much light an eye wants before it burns. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Mirrors", meta = (Units = "s")) float EyeDrinks = 1.3f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Mirrors", meta = (Units = "s")) float MirrorRiseTime = 2.6f;
	/** Dust when a mirror breaks out of the floor, smoke and mark where the light burns stone. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Mirrors") TObjectPtr<class UAegisPuffData> RiseDust;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Mirrors") TObjectPtr<class UAegisPuffData> ScorchSmoke;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Mirrors") TObjectPtr<UMaterialInterface> ScorchDecal;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Mirrors") TObjectPtr<USoundBase> EyeSound;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Mirrors") TObjectPtr<USoundBase> GrindSound;
	/** The door opens this long after the light has reached the seal. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Mirrors", meta = (Units = "s")) float SealDelay = 1.1f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Mirrors", meta = (Units = "s")) float SealOpenTime = 5.f;
	/** Emre gives a hint after this long in the hall. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Mirrors", meta = (Units = "s")) float MirrorHintAfter = 25.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Mirrors") TObjectPtr<UStaticMesh> BeamMesh;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Mirrors") TObjectPtr<UMaterialInterface> BeamMaterial;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Mirrors") TObjectPtr<USoundBase> MirrorTurnSound;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Mirrors") TObjectPtr<USoundBase> MirrorLitSound;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Mirrors") TObjectPtr<USoundBase> SealSound;

	// ---------- Server defence (GDD §7.3: 3 minutes, elite at minute 2) ----------
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Defence", meta = (ClampMin = "5", Units = "s")) float DownloadSeconds = 180.f;
	/** Enemy fire on the tower stops the download for this long. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Defence", meta = (Units = "s")) float HitPause = 2.5f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Defence", meta = (Units = "s")) float EliteAfter = 120.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Defence") TSubclassOf<AAegisEnemyBase> EliteClass;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Defence") TObjectPtr<USoundBase> TowerHitSound;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Defence") TObjectPtr<USoundBase> DownloadDoneSound;
	/** The overload that ends the siege. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Defence") TObjectPtr<UAegisSlamFXSettings> PulseFX;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Defence", meta = (Units = "cm")) float PulseRadius = 3600.f;
	/** The elite breaks out of the sand. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Defence") TObjectPtr<UAegisSlamFXSettings> SandBurstFX;
};
