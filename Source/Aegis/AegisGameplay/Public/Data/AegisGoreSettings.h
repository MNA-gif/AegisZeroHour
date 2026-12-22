// GDD §4.8 Gore rule (blood + hydraulic fluid + sparks; "Siddet seviyesi: Tam / Azaltilmis") · values of the gore
// subsystem (DA_Gore). Not in GDD (Karahan 13.12.2026): realistic but cheap blood and cybernetic fluid - ballistic
// droplets drawn as instances, wall / floor splats as pooled decals, pulsing streams from wounds, stump caps.
#pragma once

#include "CoreMinimal.h"
#include "Engine/DataAsset.h"
#include "AegisGoreSettings.generated.h"

class UStaticMesh;
class UMaterialInterface;
class USoundBase;

UCLASS(BlueprintType)
class AEGISGAMEPLAY_API UAegisGoreSettings : public UPrimaryDataAsset
{
	GENERATED_BODY()

public:
	// ---------- Droplets ----------
	/** Low-poly sphere, 100 cm across (scaled per droplet). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Droplets") TObjectPtr<UStaticMesh> DropletMesh;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Droplets") TObjectPtr<UMaterialInterface> BloodMaterial;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Droplets") TObjectPtr<UMaterialInterface> SparkMaterial;
	/** Soft translucent puff (opacity = per-instance custom data 0). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Droplets") TObjectPtr<UMaterialInterface> MistMaterial;
	/** Hard cap of live droplets in the world (the oldest go first). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Droplets", meta = (ClampMin = "16")) int32 MaxDroplets = 1500;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Droplets", meta = (Units = "cm/s^2")) float Gravity = 1300.f;
	/** Air drag per second (share of speed lost). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Droplets", meta = (ClampMin = "0")) float Drag = 0.8f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Droplets", meta = (ClampMin = "0.05", Units = "cm")) float DropletSizeMin = 0.5f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Droplets", meta = (ClampMin = "0.05", Units = "cm")) float DropletSizeMax = 2.4f;
	/** Motion stretch: length = size * (1 + speed * this). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Droplets", meta = (ClampMin = "0")) float StretchPerSpeed = 0.006f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Droplets", meta = (ClampMin = "0.1", Units = "s")) float DropletLife = 2.5f;
	/** Droplets that come this close to the player's camera end there (no screen-filling drops on the lens). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Droplets", meta = (Units = "cm")) float EyeClearRadius = 28.f;

	// ---------- Bursts ----------
	/** Droplets of a strength-1 burst. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Burst", meta = (ClampMin = "0")) int32 BurstDroplets = 46;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Burst", meta = (Units = "cm/s")) float BurstSpeedMin = 180.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Burst", meta = (Units = "cm/s")) float BurstSpeedMax = 760.f;
	/** Half-angle of the spray cone around the burst direction. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Burst", meta = (ClampMin = "0", ClampMax = "180", Units = "deg")) float BurstCone = 32.f;
	/** Share of droplets that spray back against the direction (entry splash). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Burst", meta = (ClampMin = "0", ClampMax = "1")) float BackSprayShare = 0.18f;
	/** Of the machine part of a hit, this share are sparks (short, fast, glowing, no splat); the rest is blood like any other. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Burst", meta = (ClampMin = "0", ClampMax = "1")) float SparkShare = 0.3f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Burst", meta = (ClampMin = "0")) float SparkSpeedScale = 1.7f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Burst", meta = (ClampMin = "0.05", Units = "s")) float SparkLife = 0.35f;
	/** Mist puffs per strength-1 burst; their size and life. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Burst", meta = (ClampMin = "0")) int32 MistPuffs = 3;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Burst", meta = (Units = "cm")) float MistSize = 16.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Burst", meta = (Units = "s")) float MistLife = 0.3f;

	// ---------- Splats (decals) ----------
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Splats") TArray<TObjectPtr<UMaterialInterface>> BloodSplats;
	/** Stains of small droplets (narrower than DropStainSize): round drops with beads round the rim. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Splats") TArray<TObjectPtr<UMaterialInterface>> DropStains;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Splats", meta = (Units = "cm")) float DropStainSize = 24.f;
	/** Blood on a wall keeps running down this long (exit splatter). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Splats", meta = (ClampMin = "0.1", Units = "s")) float RunTime = 5.f;
	/** Pool of decals (the oldest is reused). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Splats", meta = (ClampMin = "1")) int32 MaxSplats = 160;
	/** Pools have their own decal pool (small splats never take them over). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Splats", meta = (ClampMin = "1")) int32 MaxPools = 24;
	/** Share of droplet hits that leave a splat (for the biggest droplets; smaller ones scale down with their size). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Splats", meta = (ClampMin = "0", ClampMax = "1")) float SplatChance = 0.55f;
	/** Splat size = droplet size * this (cm), clamped. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Splats", meta = (ClampMin = "0")) float SplatPerDropletSize = 7.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Splats", meta = (Units = "cm")) float SplatSizeMin = 5.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Splats", meta = (Units = "cm")) float SplatSizeMax = 26.f;
	/** On walls the splat runs down this much longer (drip). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Splats", meta = (ClampMin = "1")) float WallStretch = 1.8f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Splats", meta = (Units = "s")) float SplatLife = 45.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Splats", meta = (Units = "s")) float SplatFade = 6.f;
	/** Puddles under a body (one is picked); they spread outwards. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Splats") TArray<TObjectPtr<UMaterialInterface>> BloodPools;
	/** Pool under a body killed with gore: final size (cm) and growth time. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Splats", meta = (Units = "cm")) float PoolSize = 85.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Splats", meta = (Units = "s")) float PoolGrowTime = 3.5f;

	// ---------- Streams (a wound that keeps pumping) ----------
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Streams", meta = (Units = "s")) float StreamInterval = 0.045f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Streams", meta = (Units = "s")) float StreamDuration = 1.6f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Streams", meta = (ClampMin = "1")) int32 StreamDroplets = 3;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Streams", meta = (Units = "cm/s")) float StreamSpeed = 260.f;
	/** Pulses per second (heartbeat / pump). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Streams") float StreamPulseRate = 3.2f;

	// ---------- Caps on cuts ----------
	/** Wound cap (flat face, +Z out) on the body where a limb came off and on the piece's cut end. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Caps") TObjectPtr<UStaticMesh> StumpCap;
	/** Neck cap (body side of a lost head). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Caps") TObjectPtr<UStaticMesh> NeckCap;
	/** Cap radius for arms / legs / the neck (cm); the cap mesh is scaled to it. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Caps") float ArmCapRadius = 6.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Caps") float LegCapRadius = 8.5f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Caps") float NeckCapRadius = 6.5f;
	/** How long the stump keeps pumping (s) after a limb / the head came off, and the piece's own stream. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Caps", meta = (Units = "s")) float StumpStreamTime = 2.2f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Caps", meta = (Units = "s")) float PieceStreamTime = 1.1f;

	// ---------- Chunks (small meat / machine bits on a cut) ----------
	/** GDD §19.1 burst head: pieces, their speed, blood strength, stains on the wall behind. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "HeadBurst", meta = (ClampMin = "0")) int32 HeadBurstChunks = 16;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "HeadBurst", meta = (ClampMin = "0", Units = "cm/s")) float HeadBurstSpeed = 620.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "HeadBurst", meta = (ClampMin = "0")) float HeadBurstBlood = 3.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "HeadBurst", meta = (ClampMin = "0")) int32 HeadBurstSplatters = 4;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Chunks") TArray<TObjectPtr<UStaticMesh>> FleshChunks;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Chunks") TArray<TObjectPtr<UStaticMesh>> CyberChunks;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Chunks", meta = (ClampMin = "0")) int32 ChunksPerCut = 3;
	/** A head that comes off bursts into this many more. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Chunks", meta = (ClampMin = "0")) int32 ChunksPerHead = 5;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Chunks", meta = (Units = "cm/s")) float ChunkSpeed = 420.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Chunks", meta = (Units = "s")) float ChunkLife = 6.f;

	// ---------- Bullet hits ----------
	/** Burst strength of one bullet / pellet that reaches flesh, at HitDamageRef damage (scales with damage, 0.5x..2x). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Hits", meta = (ClampMin = "0")) float HitBurstStrength = 0.32f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Hits", meta = (ClampMin = "1")) float HitDamageRef = 25.f;
	/** A hit on an open weak point (machine core) sprays this much more, mostly fluid + sparks. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Hits", meta = (ClampMin = "0")) float WeakPointBurstScale = 2.5f;
	/** A shot body (corpse) still bleeds, at this share. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Hits", meta = (ClampMin = "0")) float CorpseBurstScale = 0.6f;
	/** Not in GDD (Karahan 21.12.2026): weakest burst of a flesh hit (small calibres still spray). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Hits", meta = (ClampMin = "0")) float MinHitBurstStrength = 0.6f;

	// ---------- Exit splatter: what goes through the body paints the wall / floor behind it ----------
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Exit", meta = (ClampMin = "0", Units = "cm")) float ExitSplatterRange = 380.f;
	/** Splatter size (cm) at burst strength 1, clamped to ExitSplatterSizeMax. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Exit", meta = (ClampMin = "0", Units = "cm")) float ExitSplatterSize = 75.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Exit", meta = (ClampMin = "0", Units = "cm")) float ExitSplatterSizeMax = 150.f;
	/** Chance per hit and the cone (degrees) the splatter rays spread in; ExitSplatterRays rays per hit. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Exit", meta = (ClampMin = "0", ClampMax = "1")) float ExitSplatterChance = 0.8f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Exit", meta = (ClampMin = "0", Units = "deg")) float ExitSplatterCone = 14.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Exit", meta = (ClampMin = "1")) int32 ExitSplatterRays = 2;
	/** Big directional spatter decals (streaks); empty = the normal splats. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Exit") TArray<TObjectPtr<UMaterialInterface>> ExitSplats;

	// ---------- Blood on the body (overlay material on the character model) ----------
	/** Wet blood layer drawn over the model (scalar "BloodAmount" 0..1, "BloodSeed"); used with skeletal meshes. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Body") TObjectPtr<UMaterialInterface> BodyBloodOverlay;
	/** Coverage added per flesh hit (scaled by damage / HitDamageRef), on death, on a glory kill; and the most it gets. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Body", meta = (ClampMin = "0", ClampMax = "1")) float BodyBloodPerHit = 0.07f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Body", meta = (ClampMin = "0", ClampMax = "1")) float BodyBloodOnDeath = 0.35f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Body", meta = (ClampMin = "0", ClampMax = "1")) float BodyBloodOnGloryKill = 0.6f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Body", meta = (ClampMin = "0", ClampMax = "1")) float BodyBloodMax = 0.92f;
	/** Each flesh hit leaves a wound on the layer ("Wound0".."Wound7": model-space position + radius, newest 8 kept):
	 *  blood soaks round it and runs down. Radius (cm) at HitDamageRef damage, scaled 0.7..1.6 by damage. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Body", meta = (ClampMin = "0", Units = "cm")) float BodyWoundRadius = 11.f;
	/** The layer spreads to its new coverage over this time (blood running down). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Body", meta = (ClampMin = "0.01", Units = "s")) float BodyBloodSpreadTime = 0.6f;

	// ---------- Sounds ----------
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Sounds") TObjectPtr<USoundBase> LimbOffSound;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Sounds") TObjectPtr<USoundBase> HeadOffSound;
	/** GDD §18.6: a bullet or blade in flesh (at most one per FleshHitInterval: a shotgun blast is one sound). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Sounds") TObjectPtr<USoundBase> FleshHitSound;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Sounds", meta = (ClampMin = "0", Units = "s")) float FleshHitInterval = 0.06f;
	/** Blood pumping out of a stump (streams at least SpurtMinStrength strong). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Sounds") TObjectPtr<USoundBase> SpurtSound;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Sounds", meta = (ClampMin = "0")) float SpurtMinStrength = 1.f;
	/** Blood landing on a floor or wall within SplatSoundRange of the camera. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Sounds") TObjectPtr<USoundBase> SplatSound;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Sounds", meta = (ClampMin = "0", Units = "s")) float SplatSoundInterval = 0.14f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Sounds", meta = (ClampMin = "0", Units = "cm")) float SplatSoundRange = 1200.f;

	// ---------- Pools ----------
	/** A corpse starts a pool this long after death (lets the ragdoll settle); 0 = no pools. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Splats", meta = (Units = "s")) float PoolDelay = 1.2f;
};
