// GDD §14.3 Core classes · AAegisWeaponBase (+ UAegisWeaponData), GDD §6 Weapons, GDD §4.10 Weapon system
// Hitscan weapon: one trace per bullet/pellet from the owner's view point, damage through UAegisDamageLibrary.
// First-person model on the owner's camera + Niagara muzzle flash / tracer / impact (data in UAegisWeaponData "View").

#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "Data/AegisModData.h"
#include "AegisWeaponBase.generated.h"

class UAegisWeaponData;
class UAegisWeaponRules;
class UAegisWeaponInventoryComponent;
struct FAegisModStats;
class AAegisAltProjectile;

DECLARE_DYNAMIC_MULTICAST_DELEGATE_TwoParams(FAegisShotFiredSignature, int32, PelletsHit, int32, Headshots);
DECLARE_DYNAMIC_MULTICAST_DELEGATE_OneParam(FAegisSuppressorChangedSignature, bool, bAttached);

UCLASS()
class AEGISGAMEPLAY_API AAegisWeaponBase : public AActor
{
	GENERATED_BODY()

public:
	AAegisWeaponBase();

	void InitWeapon(const UAegisWeaponData* InData, UAegisWeaponInventoryComponent* InInventory);

	/** Equipped weapons tick (fire rate, reload); holstered ones do not. */
	void SetEquipped(bool bInEquipped, bool bKeepVisible = false);

	void StartFire();
	void StopFire();
	void StartReload();
	void CancelReload();
	void AltFirePressed();
	void AltFireReleased();

	UFUNCTION(BlueprintPure, Category = "Aegis|Weapon") const UAegisWeaponData* GetWeaponData() const { return Data; }
	UFUNCTION(BlueprintPure, Category = "Aegis|Weapon") int32 GetAmmoInMagazine() const { return AmmoInMagazine; }
	/** Cheats and tests. */
	UFUNCTION(BlueprintCallable, Category = "Aegis|Weapon") void SetAmmoInMagazine(int32 Amount) { AmmoInMagazine = FMath::Max(0, Amount); }
	UFUNCTION(BlueprintPure, Category = "Aegis|Weapon") bool IsReloading() const { return bReloading; }
	UFUNCTION(BlueprintPure, Category = "Aegis|Weapon") bool IsFullAuto() const;
	UFUNCTION(BlueprintPure, Category = "Aegis|Weapon") bool IsAiming() const { return bAiming; }
	/** Not in GDD (Karahan 21.12.2026): 0 = hip, 1 = looking through the sights. */
	UFUNCTION(BlueprintPure, Category = "Aegis|Weapon") float GetAimAlpha() const { return AimAlpha; }
	/** Current spread half angle (degrees), with bloom, aim and slide. */
	UFUNCTION(BlueprintPure, Category = "Aegis|Weapon") float GetCurrentSpread() const;
	/** Pitch (deg) still waiting to settle back after a burst. */
	UFUNCTION(BlueprintPure, Category = "Aegis|Weapon") float GetRecoilToRecover() const { return RecoilToRecover; }
	/** Where the model's sight point is in camera space (for tests: Y and Z near 0 while aiming). */
	UFUNCTION(BlueprintPure, Category = "Aegis|Weapon") FVector GetSightInCamera() const;
	UFUNCTION(BlueprintPure, Category = "Aegis|Weapon") int32 GetShotsFired() const { return ShotsFired; }
	UFUNCTION(BlueprintPure, Category = "Aegis|Weapon") UStaticMeshComponent* GetViewMesh() const { return ViewMesh; }
	/** First-person motion (bob, sway, moves) from UAegisFPRigComponent, camera space, pivot at the view offset. */
	void SetProceduralOffset(const FVector& Location, const FRotator& Rotation) { ProcLocation = Location; ProcRotation = Rotation; }
	/** Puts the view model where it belongs this frame (kick + procedural offset); the rig calls it before reading grips. */
	void ApplyViewTransform();
	/** Moving parts, driven by the rig after the hands are placed: slide 0..1 pulled back by a move; magazine 0 = in the weapon,
	 *  1 = falling (Fall seconds), 2 = in the left hand (HandWorld), 3 = gone. */
	void UpdateParts(float DeltaSeconds, float MoveSlide, int32 MagazineState, float Fall, const FTransform& HandWorld, float MoveHeat = 0.f);
	UFUNCTION(BlueprintPure, Category = "Aegis|Weapon") float GetSlideBack() const { return SlideBack; }
	/** GDD §21.4: 0 cold .. 1 hot, and how far the part in the left hand (pump) has moved (model space). */
	UFUNCTION(BlueprintPure, Category = "Aegis|Weapon") float GetHeat() const { return Heat; }
	UFUNCTION(BlueprintPure, Category = "Aegis|Weapon") FVector GetHandFollow() const { return HandFollow; }
	UFUNCTION(BlueprintPure, Category = "Aegis|Weapon") TArray<UStaticMeshComponent*> GetPartMeshes() const { return ObjectPtrDecay(PartMeshes); }
	/** Where a point of the first-person model is seen in the world (the model is drawn with its own field of view). */
	FVector SeenInWorld(const FVector& ModelWorld) const;
	const UAegisWeaponRules* GetRules() const;
	/** GDD §21.4: right mouse button = sights on every weapon. */
	void AimPressed();
	void AimReleased();
	/** The second function (own key): shock grenade, full auto, gravity wave / grab, singularity. */
	void SpecialPressed();
	void SpecialReleased();
	bool HasSpecial() const;
	/** A new weapon: the rig plays its inspect move the first time it comes into the hands. */
	void RequestInspect() { bInspectWanted = true; }
	bool TakeInspectRequest() { const bool b = bInspectWanted; bInspectWanted = false; return b; }
	/** 0..1 progress of the running reload (0 when not reloading). */
	UFUNCTION(BlueprintPure, Category = "Aegis|Weapon") float GetReloadProgress() const;
	/** Effects spawned so far (muzzle flash, tracer, impacts): for tests. */
	UFUNCTION(BlueprintPure, Category = "Aegis|Weapon") int32 GetEffectsSpawned() const { return EffectsSpawned; }
	UFUNCTION(BlueprintPure, Category = "Aegis|Weapon") FVector GetMuzzleLocation() const;

	/** GDD §4.9 / mod table: shots are heard 500 cm away (built-in suppressor or the removable one attached). */
	UFUNCTION(BlueprintPure, Category = "Aegis|Weapon") bool IsSuppressed() const;
	UFUNCTION(BlueprintPure, Category = "Aegis|Weapon") bool HasRemovableSuppressor() const { return bHasSuppressor; }
	UFUNCTION(BlueprintPure, Category = "Aegis|Weapon") bool IsSuppressorAttached() const { return bHasSuppressor && bSuppressorAttached; }
	/** V (IA_ToggleSuppressor): attach / remove the removable suppressor; does nothing without one. */
	UFUNCTION(BlueprintCallable, Category = "Aegis|Weapon") void ToggleSuppressor();
	/** GDD §7.4: the temporary Chapter 1 suppressor breaks (also for tests). */
	UFUNCTION(BlueprintCallable, Category = "Aegis|Weapon") void SetHasSuppressor(bool bHas, bool bAttached);
	UPROPERTY(BlueprintAssignable, Category = "Aegis|Weapon") FAegisSuppressorChangedSignature OnSuppressorChanged;

	// ---------- Mods (GDD §6.2, DA_Mod_*) ----------
	/** The combined stats of the mods owned for this weapon. */
	UFUNCTION(BlueprintPure, Category = "Aegis|Weapon") FAegisModStats GetModStats() const;
	UFUNCTION(BlueprintPure, Category = "Aegis|Weapon") int32 GetMagazineSize() const;
	/** Upgrade feel: number of active mods (0..3). */
	UFUNCTION(BlueprintPure, Category = "Aegis|Weapon") int32 GetPowerLevel() const;
	UFUNCTION(BlueprintPure, Category = "Aegis|Weapon") int32 GetPowerStripCount() const { return PowerStrips.Num(); }
	UFUNCTION(BlueprintPure, Category = "Aegis|Weapon") int32 GetShotSoundsPlayed() const { return ShotSoundsPlayed; }
	UFUNCTION(BlueprintPure, Category = "Aegis|Weapon") float GetLastShotPitch() const { return LastShotPitch; }
	UFUNCTION(BlueprintPure, Category = "Aegis|Weapon") float GetAimZoom() const;
	UFUNCTION(BlueprintPure, Category = "Aegis|Weapon") float GetAimSpeedScale() const;
	UFUNCTION(BlueprintPure, Category = "Aegis|Weapon") bool IsThermalActive() const;
	/** Re-reads the mods (bought at the workbench): suppressor mod, magazine size. */
	void RefreshMods();

	// ---------- Alt fire (GDD §6.2) ----------
	UFUNCTION(BlueprintPure, Category = "Aegis|Weapon") int32 GetAltCharges() const { return FMath::FloorToInt(AltChargeCount); }
	/** 0..1 how close the next charge / cooldown is to ready (HUD "secondary charge"). */
	UFUNCTION(BlueprintPure, Category = "Aegis|Weapon") float GetAltReadyAlpha() const;
	UFUNCTION(BlueprintPure, Category = "Aegis|Weapon") bool IsAltReady() const;
	/** The alt fire is an aim (zoom / zoom + grenade): the toggle-aim option applies. */
	UFUNCTION(BlueprintPure, Category = "Aegis|Weapon") bool UsesAimAlt() const;
	UFUNCTION(BlueprintPure, Category = "Aegis|Weapon") bool IsHolding() const { return bHolding; }
	UFUNCTION(BlueprintPure, Category = "Aegis|Weapon") AActor* GetHeldActor() const;
	/** Under-barrel shock grenade (Kodiak). Used by the double tap; also for tests. */
	UFUNCTION(BlueprintCallable, Category = "Aegis|Weapon") bool ThrowShockGrenade();
	/** Gravity wave cone (Vektor). */
	UFUNCTION(BlueprintCallable, Category = "Aegis|Weapon") bool FireGravityWave();
	/** Singularity sphere (ARC-9). */
	UFUNCTION(BlueprintCallable, Category = "Aegis|Weapon") bool LaunchSingularity();
	/** Hold: grab a physics object (or, with the hook mod, an enemy); release throws it. */
	UFUNCTION(BlueprintCallable, Category = "Aegis|Weapon") bool TryGrab();
	UFUNCTION(BlueprintCallable, Category = "Aegis|Weapon") void ReleaseGrab(bool bThrow);
	UFUNCTION(BlueprintPure, Category = "Aegis|Weapon") int32 GetReloadsDone() const { return ReloadsDone; }

	/** True if the magazine or the pool still has ammo for this weapon. */
	bool HasAnyAmmo() const;
	/** One shot of a scene (GDD §7.1): works in the middle of a reload and with an empty magazine. */
	bool FireSceneShot();

	/** One shot (all pellets). Hits are summed per target into one damage event. */
	UPROPERTY(BlueprintAssignable, Category = "Aegis|Weapon") FAegisShotFiredSignature OnShotFired;

	virtual void Tick(float DeltaSeconds) override;

protected:
	void TryFire();
	/** Returns false if no shot left the barrel (empty magazine). */
	bool FireShot();
	void ResyncFireClock();
	void FinishReload();
	float CurrentRPM() const;
	float DamageFalloff(float Distance) const;
	/** Spare rounds for this weapon (a very large number with bInfiniteReserve). */
	int32 GetSpareAmmo() const;
	void InitView();
	void UpdateView(float DeltaSeconds);
	void PlayShotEffects(const FVector& Aim, const TArray<FHitResult>& Hits, const TArray<FVector>& TraceEnds);

	UPROPERTY(VisibleAnywhere, Category = "Aegis|Weapon") TObjectPtr<UStaticMeshComponent> ViewMesh;
	UPROPERTY(VisibleAnywhere, Category = "Aegis|Weapon") TObjectPtr<class UPointLightComponent> MuzzleLight;
	UPROPERTY(Transient) TObjectPtr<UStaticMeshComponent> SlidePart;
	UPROPERTY(Transient) TObjectPtr<UStaticMeshComponent> MagazinePart;
	UStaticMeshComponent* MakePart(UStaticMesh* Mesh);
	float SlideBack = 0.f;
	UPROPERTY(Transient) TArray<TObjectPtr<UStaticMeshComponent>> PartMeshes;
	TArray<float> PartAngles;
	float ShotClock = 100.f;        // seconds since the last shot
	float Heat = 0.f;
	float HeatShown = 0.f;          // eased, moves the parts
	float ShotGlow = 0.f;
	float TriggerAlpha = 0.f;
	FVector HandFollow = FVector::ZeroVector;
	void UpdateDrivenParts(float DeltaSeconds, float MoveSlide, bool bHeldBack, float MoveHeat);
	struct FCasing { TWeakObjectPtr<UStaticMeshComponent> Mesh; FVector Velocity; FVector Spin; float Age = 1000.f; };
	TArray<FCasing> Casings;
	int32 CasingsDue = 0;
	void UpdateCasings(float DeltaSeconds);
	float Kick = 0.f;
	// Not in GDD (Karahan 21.12.2026): recoil / bloom / sights state.
	FRotator KickRot = FRotator::ZeroRotator;       // random model roll / yaw of the last shot
	FRotator RecoilPending = FRotator::ZeroRotator; // view kick still to apply
	float RecoilPendingTime = 0.f;
	float RecoilToRecover = 0.f;                    // pitch (deg) the view settles back after the burst
	float RecoilYawToRecover = 0.f;
	int32 BurstShots = 0;
	double LastShotLocalTime = -10.0;
	float Bloom = 0.f;
	float AimAlpha = 0.f;
	void UpdateRecoil(float DeltaSeconds);
	FVector ProcLocation = FVector::ZeroVector;
	FRotator ProcRotation = FRotator::ZeroRotator;
	float ReloadDuration = 1.f;
	UPROPERTY(Transient) TArray<TObjectPtr<UStaticMeshComponent>> PowerStrips;
	int32 ShownPowerLevel = -1;
	int32 ShotSoundsPlayed = 0;
	double NextDryFireTime = 0.0;
	float LastShotPitch = 1.f;
	void UpdatePowerStrips();
	void PlayFireSound(int32 Power);
	double MuzzleLightOffTime = 0.0;
	int32 EffectsSpawned = 0;

	UFUNCTION() void HandleModBought(const UAegisModData* Mod);
	void UpdateAlt(float DeltaSeconds);
	void ApplyArcShot(const FVector& Start, const FVector& Dir, const FAegisModStats& Mods);
	FVector GetAimDirection() const;

	// Alt fire state
	float AltChargeCount = 0.f;
	double AltReadyTime = 0.0;
	double AltPressTime = 0.0;
	bool bAltHeld = false;
	bool bHolding = false;
	bool bHeldIsEnemy = false;
	/** The holding beam is redrawn in steps; the first one has its own flash and sound. */
	double NextTetherTime = 0.0;
	bool bTethered = false;
	TWeakObjectPtr<UPrimitiveComponent> HeldComponent;
	TWeakObjectPtr<class AAegisEnemyBase> HeldEnemy;
	float HeldMass = 0.f;
	TWeakObjectPtr<UPrimitiveComponent> ThrownComponent;
	double ThrownEnd = 0.0;
	float ThrownDamage = 0.f;
	TSet<TWeakObjectPtr<AActor>> ThrownHit;
	int32 ReloadsDone = 0;

	UPROPERTY(Transient) TObjectPtr<const UAegisWeaponData> Data;
	UPROPERTY(Transient) TObjectPtr<UAegisWeaponInventoryComponent> Inventory;

	double LocalTime = 0.0;
	double NextFireTime = 0.0;
	double ReloadEndTime = 0.0;
	int32 AmmoInMagazine = 0;
	int32 ShotsFired = 0;
	bool bHasSuppressor = false;
	bool bSuppressorAttached = false;
	bool bEquipped = false;
	bool bTriggerHeld = false;
	bool bSemiShotPending = false;
	bool bReloading = false;
	bool bFullAuto = false;
	bool bAiming = false;
	bool bInspectWanted = false;
};
