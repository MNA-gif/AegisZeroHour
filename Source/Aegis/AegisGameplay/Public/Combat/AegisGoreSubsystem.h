// GDD §4.8 Gore rule · UAegisGoreSubsystem: blood + sparks (GDD §19.4: no blue fluid any more).
// Not in GDD (Karahan 13.12.2026): realistic but optimized - droplets are simple ballistic points (gravity, drag, one
// line trace per frame against world geometry only) drawn with one instanced mesh per kind; a droplet that hits a wall
// or floor may leave a splat from a fixed pool of decals (the oldest is reused, runs down walls). Wounds can keep
// pumping (streams), bodies leave a growing pool. Everything runs on world time, so Chrono-Reflex slows the blood too.
// aegis.Gore 0 / the violence filter: the caller sends nothing here (reduced violence = sparks only).
#pragma once

#include "CoreMinimal.h"
#include "Subsystems/WorldSubsystem.h"
#include "AegisGoreSubsystem.generated.h"

class UAegisGoreSettings;
class UInstancedStaticMeshComponent;
class UDecalComponent;
class USceneComponent;

UCLASS()
class AEGISGAMEPLAY_API UAegisGoreSubsystem : public UTickableWorldSubsystem
{
	GENERATED_BODY()

public:
	/** The subsystem of WorldContext's world, set up with Settings on first use (null settings: nothing happens). */
	static UAegisGoreSubsystem* Get(const UObject* WorldContext, const UAegisGoreSettings* Settings);

	/** A spray of droplets from Location along Dir (Strength 1 = BurstDroplets). MachineShare = how much of the hit
	 *  part is machine (sparks fly between the blood). */
	UFUNCTION(BlueprintCallable, Category = "Aegis|Gore") void SpawnBurst(FVector Location, FVector Dir, float Strength, float MachineShare);
	/** Sparks only (reduced violence: machines spark, nothing bleeds). */
	UFUNCTION(BlueprintCallable, Category = "Aegis|Gore") void SpawnSparks(FVector Location, FVector Dir, float Strength);
	/** A wound that keeps pumping for Duration (s; 0 = settings) from Bone of Comp (or Comp's origin), along LocalDir
	 *  (component space of the bone, or world when bWorldDir). */
	void StartStream(USceneComponent* Comp, FName Bone, const FVector& Dir, bool bWorldDir, float Duration, float Strength, float MachineShare);
	/** Not in GDD (Karahan 21.12.2026): blood that went through the body paints the surface behind it (traced along Dir). */
	UFUNCTION(BlueprintCallable, Category = "Aegis|Gore") void SpawnExitSplatter(FVector Location, FVector Dir, float Strength, float MachineShare, AActor* IgnoreActor);
	UFUNCTION(BlueprintPure, Category = "Aegis|Gore") int32 GetExitSplatters() const { return ExitSplatters; }
	/** A pool that grows under a body. */
	UFUNCTION(BlueprintCallable, Category = "Aegis|Gore") bool SpawnPool(FVector Location, float Scale);

	/** GDD §18.6: a wet hit at Location (rate limited, see UAegisGoreSettings::FleshHitInterval). */
	UFUNCTION(BlueprintCallable, Category = "Aegis|Gore") void PlayFleshHit(FVector Location, float Strength);
	UFUNCTION(BlueprintPure, Category = "Aegis|Gore") int32 GetFleshHitSounds() const { return FleshHitSounds; }
	UFUNCTION(BlueprintPure, Category = "Aegis|Gore") int32 GetSpurtSounds() const { return SpurtSounds; }
	UFUNCTION(BlueprintPure, Category = "Aegis|Gore") int32 GetSplatSounds() const { return SplatSounds; }

	UFUNCTION(BlueprintPure, Category = "Aegis|Gore") int32 GetLiveDroplets() const { return Drops.Num(); }
	UFUNCTION(BlueprintPure, Category = "Aegis|Gore") int32 GetDropletsSpawned() const { return DropsSpawned; }
	UFUNCTION(BlueprintPure, Category = "Aegis|Gore") int32 GetSplatsMade() const { return SplatsMade; }
	UFUNCTION(BlueprintPure, Category = "Aegis|Gore") int32 GetSplatPoolSize() const { return Splats.Num(); }
	UFUNCTION(BlueprintPure, Category = "Aegis|Gore") int32 GetActiveStreams() const { return Streams.Num(); }
	UFUNCTION(BlueprintPure, Category = "Aegis|Gore") int32 GetBurstCount() const { return Bursts; }
private:
	int32 ExitSplatters = 0;
public:
	UFUNCTION(BlueprintPure, Category = "Aegis|Gore") int32 GetSparksSpawned() const { return SparksSpawned; }
	UFUNCTION(BlueprintPure, Category = "Aegis|Gore") int32 GetPoolCount() const { return PoolDecals.Num(); }
	UFUNCTION(BlueprintPure, Category = "Aegis|Gore") const UAegisGoreSettings* GetSettings() const { return Settings; }

	// UTickableWorldSubsystem
	virtual void Tick(float DeltaTime) override;
	virtual TStatId GetStatId() const override;
	virtual bool DoesSupportWorldType(const EWorldType::Type WorldType) const override;
	virtual void Deinitialize() override;

private:
	enum EKind : uint8 { Blood, Spark, Mist, KindCount };

	struct FDrop
	{
		FVector P;
		FVector V;
		float Size;
		float Age;
		float Life;
		uint8 Kind;
	};
	struct FStream
	{
		TWeakObjectPtr<USceneComponent> Comp;
		FName Bone;
		FVector Dir;
		bool bWorldDir;
		float Left;
		float Total;
		float Acc;
		float Strength;
		float Cyber;
	};
	/** A stain that is still spreading: the material shows the part whose arrival time is below DecalColor.r. */
	struct FPool
	{
		TWeakObjectPtr<UDecalComponent> Decal;
		float Age;
		float Time;
		FLinearColor Look;
	};
	/** DecalColor of a stain: r = spread 0..1, g = 1 - dryness, b = shade. */
	static FLinearColor StainLook(float Spread);
	void StopSpreading(const UDecalComponent* Decal);

	void EnsureHost();
	void AddDrop(const FVector& P, const FVector& V, float Size, float Life, uint8 Kind);
	void Splat(const FHitResult& Hit, const FVector& Velocity, float Size, uint8 Kind);
	UDecalComponent* NextSplat();
	void Draw();

	UPROPERTY(Transient) TObjectPtr<const UAegisGoreSettings> Settings;
	UPROPERTY(Transient) TObjectPtr<AActor> Host;
	UPROPERTY(Transient) TArray<TObjectPtr<UInstancedStaticMeshComponent>> Meshes;
	UPROPERTY(Transient) TArray<TObjectPtr<UDecalComponent>> Splats;
	UPROPERTY(Transient) TArray<TObjectPtr<UDecalComponent>> PoolDecals;
	int32 NextPoolIndex = 0;
	UDecalComponent* NewDecal();

	TArray<FDrop> Drops;
	TArray<FStream> Streams;
	TArray<FPool> Pools;
	TArray<int32> InstanceCounts;
	int32 NextSplatIndex = 0;
	int32 DropsSpawned = 0;
	int32 SplatsMade = 0;
	int32 Bursts = 0;
	int32 SparksSpawned = 0;
	int32 FleshHitSounds = 0;
	int32 SpurtSounds = 0;
	int32 SplatSounds = 0;
	double LastFleshHit = -1.0;		// real time: slow motion must not thin the sounds out
	double LastSplatSound = -1.0;
};
