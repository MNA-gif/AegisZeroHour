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
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Mirrors", meta = (Units = "deg")) float MirrorStep = 45.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Mirrors", meta = (ClampMin = "0.05", Units = "s")) float MirrorTurnTime = 0.55f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Mirrors", meta = (ClampMin = "0", Units = "s")) float MirrorHold = 0.15f;
	/** The door opens this long after the light has reached the seal. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Mirrors", meta = (Units = "s")) float SealDelay = 1.1f;
	/** All mirrors have light: after this pause the last one turns to the seal by itself (Karahan 22.12.2026). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Mirrors", meta = (ClampMin = "0", Units = "s")) float LastMirrorDelay = 0.7f;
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

	// ---------- Drill pit (GDD §7.3 boss) ----------
	/** On the sand between two dives in phase 2. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Drill pit", meta = (Units = "s")) float SurfaceSeconds = 9.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Drill pit", meta = (Units = "cm/s")) float WaveSpeed = 760.f;
	/** The wave gives up and strikes after this long. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Drill pit", meta = (Units = "s")) float DiveMaxSeconds = 9.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Drill pit", meta = (Units = "s")) float EmergeTelegraph = 1.1f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Drill pit", meta = (Units = "cm")) float EmergeRadius = 460.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Drill pit") float EmergeDamage = 45.f;
	/** The two coolers on his back stay open this long after he comes up. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Drill pit", meta = (Units = "s")) float CoolerSeconds = 7.f;
	/** After he comes up he stands still for this long. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Drill pit", meta = (Units = "s")) float OverheatSeconds = 4.5f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Drill pit") float CoolerHealth = 190.f;
	/** Share of his full health a burst cooler takes. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Drill pit", meta = (ClampMin = "0", ClampMax = "0.5")) float CoolerShare = 0.07f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Drill pit") TObjectPtr<UStaticMesh> CoolerMesh;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Drill pit") TObjectPtr<UAegisExplosiveData> CoolerBlast;
	/** The fires on his back once the cockpit is open. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Drill pit") TObjectPtr<class UAegisFireData> CockpitFire;
	/** Phase 3: a hit on Haddad in the open cockpit counts this much (the head shot factor of the weapons, x2, is part of it). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Drill pit") float CockpitMultiplier = 3.f;
	/** Not in GDD (Karahan 22.12.2026): what his plates let through in phase 1, 2 and 3; the open coolers let everything through. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Drill pit") TArray<float> PlateShare = { 0.42f, 0.30f, 0.30f };
	/** Phase 3 does not start before he has been under the sand this often. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Drill pit", meta = (ClampMin = "0")) int32 MinDives = 2;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Drill pit", meta = (Units = "cm")) float CockpitRadius = 75.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Drill pit", meta = (Units = "cm")) float HeatRadius = 430.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Drill pit") float HeatDamagePerSecond = 9.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Drill pit") TObjectPtr<UAegisSlamFXSettings> SandBurstFX;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Drill pit") TObjectPtr<USoundBase> DiveSound;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Drill pit") TObjectPtr<USoundBase> WaveSound;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Drill pit") TObjectPtr<USoundBase> ScaffoldSound;
	/** Haddad himself, on his knees next to the wreck: one last execution. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Drill pit") TSubclassOf<AAegisEnemyBase> PilotClass;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Drill pit", meta = (Units = "s")) float PilotAfter = 3.2f;
};
