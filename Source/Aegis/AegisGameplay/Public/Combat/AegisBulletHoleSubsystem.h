// GDD §19.4 Bullet holes with depth (Karahan 22.12.2026): a fixed pool of parallax decals, one look per surface.

#pragma once

#include "CoreMinimal.h"
#include "Engine/HitResult.h"
#include "Subsystems/WorldSubsystem.h"
#include "AegisBulletHoleSubsystem.generated.h"

class UAegisBulletHoleSettings;
class UDecalComponent;
struct FAegisBulletHoleSet;

UCLASS()
class AEGISGAMEPLAY_API UAegisBulletHoleSubsystem : public UTickableWorldSubsystem
{
	GENERATED_BODY()

public:
	/** Settings come from DA_WeaponRules with the first shot; later callers may pass none. Null when there are none yet. */
	static UAegisBulletHoleSubsystem* Get(const UObject* WorldContext, const UAegisBulletHoleSettings* InSettings = nullptr);

	/** A mark where a bullet hit the world (characters and things that fly around take none). Trace with bReturnPhysicalMaterial. */
	bool AddHole(const FHitResult& Hit, const FVector& ShotDir, float Scale = 1.f);

	UFUNCTION(BlueprintPure, Category = "Aegis|Holes") int32 GetHolesMade() const { return Made; }
	UFUNCTION(BlueprintPure, Category = "Aegis|Holes") int32 GetPoolSize() const { return Holes.Num(); }
	UFUNCTION(BlueprintPure, Category = "Aegis|Holes") FName GetLastSurface() const { return LastSurface; }
	/** The subsystem of a world (tests). */
	UFUNCTION(BlueprintPure, Category = "Aegis|Holes", meta = (WorldContext = "WorldContext")) static UAegisBulletHoleSubsystem* GetHoles(const UObject* WorldContext) { return Get(WorldContext); }

	/** Name of the surface (a set of DA_BulletHoles, or Glass). */
	FName SurfaceOf(const FHitResult& Hit) const;

	virtual void Tick(float DeltaTime) override;
	virtual TStatId GetStatId() const override;
	virtual bool DoesSupportWorldType(const EWorldType::Type WorldType) const override;
	/** Loads the looks of shots and impacts behind the loading screen, not at the first shot. */
	virtual void OnWorldBeginPlay(UWorld& InWorld) override;

private:
	struct FHot { TWeakObjectPtr<UDecalComponent> Decal; FLinearColor Axis; float Left; float Total; };
	const FAegisBulletHoleSet* FindSet(const FHitResult& Hit) const;

	UPROPERTY(Transient) TObjectPtr<const UAegisBulletHoleSettings> Settings;
	UPROPERTY(Transient) TObjectPtr<AActor> Host;
	UPROPERTY(Transient) TArray<TObjectPtr<UDecalComponent>> Holes;
	TSet<TWeakObjectPtr<UDecalComponent>> OnMovers;
	TArray<FHot> Hot;
	int32 Next = 0;
	int32 Made = 0;
	FName LastSurface;
};
