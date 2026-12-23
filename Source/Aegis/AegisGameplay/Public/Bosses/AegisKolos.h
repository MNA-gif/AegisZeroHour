// GDD §21.9 KOLOS (Karahan 23.12.2026) · AAegisKolos: the colossus behind the drill pit of Chapter 3.
// About 40 rigid pieces (Nanite static meshes), posed every frame from key frames (DA_Kolos) with a heavy spring on the body and two-bone
// arms that reach for a point on the ground, so a fist lands exactly where the warning was. Gears, flywheel, turbine, pistons and bellows run
// with Power. It is an AAegisEnemyBase, so weapons, hit markers, the boss bar and the damage rules work on every piece of it.
//  - rocks torn out of the ground, fist, two fists, sweeping arm, eye beam (phase 3); shock rings to jump over
//  - after a few attacks it overheats: it leans on both hands and a spike with the energy core comes out of its back (x 1.5 damage)
//  - damage to it drops health or ammo now and then
//  - the end: pistons burst, the eyes die, it slides into the deep

#pragma once

#include "CoreMinimal.h"
#include "Bosses/AegisKolosData.h"
#include "Enemies/AegisEnemyBase.h"
#include "AegisKolos.generated.h"

class AAegisPickup;
class AAegisPuffFX;
class AAegisPlayerCharacter;
class UAudioComponent;
class UDecalComponent;
class UPointLightComponent;
class USoundAttenuation;

UCLASS()
class AEGISGAMEPLAY_API AAegisKolos : public AAegisEnemyBase
{
	GENERATED_BODY()

public:
	AAegisKolos();
	virtual void Tick(float DeltaSeconds) override;
	virtual float ProcessPelletHit(const FHitResult& Hit, const FVector& ShotDirection, float Damage) override;
	virtual void HandleDamageResult(const FAegisDamageResult& Result) override;
	virtual bool TryPreventDeath(const FAegisDamageResult& Result) override;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Aegis|Kolos") TObjectPtr<UAegisKolosData> Data;

	// ---------- Scenes ----------
	/** The awakening from second From of the scene; the horn runs with it. */
	void BeginAwakening(float From);
	/** The scene was left early: the fight starts now. */
	void EndAwakening();
	/** Rig space (see UAegisKolosData) to the world. */
	FVector ToWorld(const FVector& Rig) const;
	FVector ToRig(const FVector& World) const;
	/** Between the eyes. */
	UFUNCTION(BlueprintPure, Category = "Aegis|Kolos") FVector GetFace() const;
	/** 0..1 what still shakes the picture. */
	float GetSceneShake() const { return SceneShake; }

	// ---------- State (tests, HUD) ----------
	UFUNCTION(BlueprintPure, Category = "Aegis|Kolos") FName GetMove() const { return Move ? Move->Name : NAME_None; }
	UFUNCTION(BlueprintPure, Category = "Aegis|Kolos") float GetMoveTime() const { return MoveTime; }
	UFUNCTION(BlueprintPure, Category = "Aegis|Kolos") bool IsAwake() const { return bAwake; }
	UFUNCTION(BlueprintPure, Category = "Aegis|Kolos") bool IsFalling() const { return bFalling; }
	UFUNCTION(BlueprintPure, Category = "Aegis|Kolos") bool IsCoreOpen() const;
	/** 1 = the core has just come out, 0 = it goes back in (0 while it is in). */
	UFUNCTION(BlueprintPure, Category = "Aegis|Kolos") float GetCoreTime() const { return IsCoreOpen() && Data ? FMath::Clamp(CoreLeft / FMath::Max(0.1f, bCoreTouched ? Data->CoreAfterHit : Data->CoreUntouched), 0.f, 1.f) : 0.f; }
	UFUNCTION(BlueprintPure, Category = "Aegis|Kolos") FVector GetCore() const;
	UFUNCTION(BlueprintPure, Category = "Aegis|Kolos") FVector GetHand(bool bLeft) const;
	UFUNCTION(BlueprintPure, Category = "Aegis|Kolos") int32 GetRingCount() const { return Rings.Num(); }
	UFUNCTION(BlueprintPure, Category = "Aegis|Kolos") int32 GetRockCount() const { return Rocks.Num(); }
	UFUNCTION(BlueprintPure, Category = "Aegis|Kolos") int32 GetDropCount() const { return DropsGiven; }
	UFUNCTION(BlueprintPure, Category = "Aegis|Kolos") int32 GetHitsOnPlayer() const { return HitsOnPlayer; }
	UFUNCTION(BlueprintPure, Category = "Aegis|Kolos") int32 GetAttacksDone() const { return AttacksDone; }
	UFUNCTION(BlueprintPure, Category = "Aegis|Kolos") int32 GetCoreHits() const { return CoreHits; }
	UFUNCTION(BlueprintPure, Category = "Aegis|Kolos") FVector GetTargetPoint() const { return ToWorld(AimRig); }
	/** Tests and tuning: runs this move now; the brain waits until ReleaseBrain. */
	UFUNCTION(BlueprintCallable, Category = "Aegis|Kolos") bool ForceMove(FName Name, bool bMirror = false, float From = 0.f);
	UFUNCTION(BlueprintCallable, Category = "Aegis|Kolos") void ReleaseBrain() { bForced = false; }
	UFUNCTION(BlueprintCallable, Category = "Aegis|Kolos") void HoldBrain() { bForced = true; }

protected:
	virtual void BeginPlay() override;
	virtual void EndPlay(const EEndPlayReason::Type Reason) override;

private:
	enum class EKind : uint8 { Fixed, Hips, Belly, Chest, Turbine, Bellows, Head, Jaw, Eyes, Pauldron, Flywheel, Gear, Piston, Spike1, Spike2, Spike3, Claw, Core, Upper, Fore, Hand, FingerA, FingerB, ThumbA, ThumbB };
	struct FPart { EKind Kind = EKind::Fixed; int32 Parent = INDEX_NONE; int32 N = 0; bool bLeft = false; FVector Pivot; bool bFlip = false; TObjectPtr<UStaticMeshComponent> Comp; FTransform World; };
	struct FRing { FVector Centre; float R = 0.f, Reach = 0.f, Damage = 0.f, PuffAt = 0.f; bool bHit = false; TWeakObjectPtr<UStaticMeshComponent> Comp; };
	struct FRock { FVector P, V; FQuat Q; FVector Axis; float Left = 0.f, Radius = 0.f, Damage = 0.f, Size = 1.f; bool bHeld = false, bLeft = false; TWeakObjectPtr<UStaticMeshComponent> Comp; };
	struct FMark { TWeakObjectPtr<UDecalComponent> Decal, Shadow; TObjectPtr<UMaterialInstanceDynamic> Mid; float Age = 0.f, Time = 1.f; };
	template <typename T> struct TSpring { T X, V; };

	// pose
	FAegisKolosPose Evaluate(const FAegisKolosMove& M, float T, bool bMirror) const;
	void ResolveAim(FAegisKolosPose& P) const;
	void UpdateSprings(const FAegisKolosPose& Want, float Dt);
	void SolveRig(float Dt);
	void SolveArm(bool bLeft);
	void ApplyLook(float Dt);

	// moves
	bool StartMove(FName Name, bool bMirror = false, float From = 0.f);
	void AdvanceMove(float Dt);
	void FireCue(const FAegisKolosCue& C);
	void MoveEnded(FName Name);
	void Think(float Dt);
	void ChooseAttack();
	void BeginFight();
	UFUNCTION() void HandlePhase(int32 NewPhase);
	UFUNCTION() void HandleGone(AAegisEnemyBase* Enemy, AActor* Killer, EAegisKillType KillType);

	// attacks
	void Impact(const FVector& At, float Radius, float Damage, float RingDamage, float Strength, bool bRock);
	void AddRing(const FVector& At, float Start, float Damage);
	void UpdateRings(float Dt);
	void GrabRock(bool bLeft);
	void ThrowRock(const FAegisKolosCue& C, bool bLeft);
	void LaunchRock(FRock& R, const FVector& To, float Seconds);
	void UpdateRocks(float Dt);
	void UpdateSweep(float Dt);
	void UpdateBeam(float Dt);
	void SetBeam(bool bOn);
	void AddMark(const FVector& At, float Radius, float Seconds, bool bShadow);
	void UpdateMarks(float Dt);
	void UpdateDrops(float Dt);
	bool HurtPlayer(float Damage, const FVector& Launch, const struct FGameplayTag& Type);
	void ClearAttacks();

	// look and sound
	AAegisPuffFX* Puffs() const;
	void Steam(float Strength);
	void ShakePlayer(const FVector& From, float Degrees);
	void PlayAt(USoundBase* Sound, const FVector& At, float Volume = 1.f, float Pitch = 1.f) const;
	UAudioComponent* MakeLoop(USoundBase* Sound, USceneComponent* On);
	FVector PartWorld(FName Name, const FVector& Local = FVector::ZeroVector) const;
	AAegisPlayerCharacter* Player() const;
	int32 Phase() const;

	UPROPERTY(VisibleAnywhere, Category = "Aegis|Kolos") TObjectPtr<USceneComponent> Rig;
	UPROPERTY(VisibleAnywhere, Category = "Aegis|Kolos") TObjectPtr<UPointLightComponent> EyeLight;
	UPROPERTY(VisibleAnywhere, Category = "Aegis|Kolos") TObjectPtr<UPointLightComponent> FurnaceLight;
	UPROPERTY(VisibleAnywhere, Category = "Aegis|Kolos") TObjectPtr<UPointLightComponent> CoreLight;
	UPROPERTY(Transient) TArray<TObjectPtr<UStaticMeshComponent>> PartComps;
	UPROPERTY(Transient) TArray<TObjectPtr<UMaterialInstanceDynamic>> Keep;
	UPROPERTY(Transient) TObjectPtr<UStaticMeshComponent> BeamCore;
	UPROPERTY(Transient) TObjectPtr<UAudioComponent> EngineAudio;
	UPROPERTY(Transient) TObjectPtr<UAudioComponent> CoreAudio;
	UPROPERTY(Transient) TObjectPtr<UAudioComponent> BeamAudio;
	UPROPERTY(Transient) TObjectPtr<USoundAttenuation> Far;
	TArray<FPart> Parts;
	TMap<FName, int32> Index;

	const FAegisKolosMove* Move = nullptr;
	float MoveTime = 0.f, BlendAge = 0.f;
	/** The whole body leans after a hand that cannot reach. */
	FVector ReachShift = FVector::ZeroVector;
	int32 NextCue = 0;
	bool bMirrored = false;
	float HoldLeft = 0.f;
	FAegisKolosPose Pose;       // what is shown (hands resolved)
	FAegisKolosPose From;       // where the running move blends from
	TSpring<FVector> SWaist, SHip, SChest, SHead, SHand[2];
	TSpring<float> SKick;       // the whole body shudders after a blow
	float Turn = 0.f;
	float Clock = 0.f, SpinA = 0.f, SpinB = 0.f, Pump = 0.f, Breath = 0.f;
	float HeatNow = 0.f, SandNow = 1.f, Soot = 0.f, HitFlash = 0.f;
	float EyeFlare = 0.f, SceneShake = 0.f, SteamClock = 0.f, SandClock = 0.f, CreakClock = 0.f;
	float LastHand[2] = { 0.f, 0.f };

	FVector AimRig = FVector(3000.f, 0.f, 0.f);
	bool bLocked = false, bSweepAim = false;

	TArray<FRing> Rings;
	TArray<FRock> Rocks;
	TArray<FMark> Marks;
	bool bSweeping = false, bSweepLeft = false, bSweepHit = false, bSweepLow = false;
	bool bBeam = false;
	FVector BeamAt = FVector::ZeroVector;
	float BeamClock = 0.f, BurnClock = 0.f;

	bool bAwake = false, bAwakening = false, bFalling = false, bForced = false;
	float PauseLeft = 0.f;
	int32 SinceHeat = 0, AttacksDone = 0, CoreHits = 0, HitsOnPlayer = 0;
	FName LastAttack, BeforeLast;
	float CoreLeft = 0.f;
	bool bCoreTouched = false;
	bool bRage = false;
	float DropBank = 0.f, DropClock = 100.f;
	int32 DropsGiven = 0;
	TArray<TWeakObjectPtr<AAegisPickup>> Drops;
	TWeakObjectPtr<AActor> FallKiller;
};
