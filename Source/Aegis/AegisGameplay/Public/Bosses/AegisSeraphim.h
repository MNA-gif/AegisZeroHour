// GDD §21.10 Final boss SERAPHIM · AAegisSeraphimRig: the wings of light (every feather by itself), the halo, the hanging plates of his skirt,
// the sword of light with its trail, his flight, his throne and the wind in the hall. Moves: AegisSeraphimMoves.h. Looks, numbers: DA_Moves_Seraphim.

#pragma once

#include "CoreMinimal.h"
#include "Bosses/AegisBossMove.h"
#include "Bosses/AegisBossRig.h"
#include "AegisSeraphim.generated.h"

class UAudioComponent;
class UInstancedStaticMeshComponent;
class UMaterialParameterCollection;
class UPointLightComponent;
class UProceduralMeshComponent;
class UStaticMeshComponent;

/** How he holds his wings. */
UENUM(BlueprintType)
enum class EAegisWingPose : uint8 { None, Rest, Ready, Hover, Beat, Dive, Glory };

USTRUCT(BlueprintType)
struct FAegisWingShape
{
	GENERATED_BODY()
	/** 0 closed along the back .. 1 spread. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite) float Open = 1.f;
	/** Turned to the back (deg). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite) float Sweep = 25.f;
	/** Lifted (deg). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite) float Lift = 0.f;
	/** Beat: height (deg) and times a second. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite) float Flap = 3.f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite) float Rate = 0.35f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite) float Glow = 1.f;
};

UCLASS(BlueprintType)
class AEGISGAMEPLAY_API UAegisSeraphimData : public UAegisBossMoveData
{
	GENERATED_BODY()

public:

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Wings") TObjectPtr<UStaticMesh> Feather;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Wings") TObjectPtr<UMaterialInterface> FeatherMaterial;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Wings") TMap<EAegisWingPose, FAegisWingShape> Shapes;
	/** Where they grow out of the back (figure of 190 cm: x ahead, y half distance, z). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Wings") FVector WingRoot = FVector(-15.f, 7.f, 148.f);
	/** Three arm parts of one wing, cm in the world. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Wings") FVector WingArm = FVector(74.f, 92.f, 70.f);
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Wings") int32 Primaries = 10;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Wings") int32 Secondaries = 10;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Wings") int32 Coverts = 14;
	/** Length of the longest feather of each row. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Wings") FVector FeatherLength = FVector(235.f, 165.f, 78.f);
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Wings") FLinearColor LightColor = FLinearColor(0.25f, 0.55f, 1.f);
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Wings") float WingLight = 60.f;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Halo") TObjectPtr<UStaticMesh> Halo;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Halo") FVector HaloAt = FVector(-13.f, 0.f, 176.f);
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Halo") float HaloSpin = 9.f;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Skirt") TObjectPtr<UStaticMesh> SkirtUpper;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Skirt") TObjectPtr<UStaticMesh> SkirtLower;
	/** Half axes of the hip (x, y) and the height of the hinges, figure of 190 cm. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Skirt") FVector SkirtHip = FVector(16.5f, 20.5f, 100.5f);
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Skirt") float SkirtUpperLength = 23.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Skirt") float SkirtLowerLength = 33.f;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Sword") TObjectPtr<UStaticMesh> Hilt;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Sword") TObjectPtr<UStaticMesh> Blade;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Sword") TObjectPtr<UMaterialInterface> BladeMaterial;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Sword") TObjectPtr<UMaterialInterface> AuraMaterial;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Sword") TObjectPtr<UMaterialInterface> TrailMaterial;
	/** The hilt on hand_r (real cm). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Sword") FTransform Grip;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Sword") float BladeStart = 29.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Sword") float BladeLength = 205.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Sword") float BladeWidth = 1.35f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Sword") float BladeLight = 90.f;
	/** Fill light on his armour (0 = only the lamps of the hall). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Body") float ArmourLight = 0.6f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Sword") float TrailTime = 0.2f;

	/** The hall: petals and dust that the wind of his wings lifts, curtains (collection: Wind, WindFrom). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Wind") TObjectPtr<UStaticMesh> Petal;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Wind") TObjectPtr<UMaterialInterface> PetalMaterial;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Wind") int32 PetalCount = 220;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Wind") float PetalReach = 1700.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Wind") TObjectPtr<UMaterialParameterCollection> WindCollection;
	/** Disc of light his throne sinks into. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Throne") TObjectPtr<UStaticMesh> Disc;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Throne") TObjectPtr<UMaterialInterface> DiscMaterial;
	/** Actors of the level with this tag belong to the throne. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Throne") FName ThroneTag = TEXT("SeraphimThrone");
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Throne") float ThroneHeight = 520.f;
	/** From the seat to where he stands in front of it. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Throne") float RiseStep = 58.f;
	/** Seated he is placed this much over the step his feet come to stand on. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Throne") float RiseDrop = 20.f;
	/** The sword stands in the floor beside the seat (his axes, from his feet), before he takes it. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Throne") FVector SwordStand = FVector(62.f, 96.f, 118.f);

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Flight") float HoverHeight = 430.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Flight") float HoverDistance = 1150.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Flight") float FlySpeed = 1050.f;
	/** Seconds on the ground / in the air between two changes. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Flight") FVector2D GroundTime = FVector2D(6.f, 9.f);
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Flight") FVector2D AirTime = FVector2D(8.f, 12.f);

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Moves") TObjectPtr<UStaticMesh> Wave;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Moves") TObjectPtr<UMaterialInterface> WaveMaterial;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Moves") TObjectPtr<UStaticMesh> Orb;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Moves") TObjectPtr<UMaterialInterface> OrbMaterial;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Moves") TObjectPtr<UMaterialInterface> OrbAuraMaterial;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Moves") TObjectPtr<UStaticMesh> LightSword;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Moves") TObjectPtr<UMaterialInterface> LightSwordMaterial;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Moves") float DiveHeight = 1000.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Moves") float DiveSpeed = 5200.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Moves") float ComboReach = 390.f;

	/** Name -> sound: Ignite, Hum, WingOpen, WingBeat, Ascend, Charge, Wave, Orb, OrbHit, Swing, Heavy, DiveFall, DiveHit, Blink, Rain, RainFall, RainHit, Throne. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Sound") TMap<FName, TObjectPtr<USoundBase>> Sounds;
};

UCLASS()
class AEGISGAMEPLAY_API AAegisSeraphimRig : public AAegisBossRig
{
	GENERATED_BODY()

public:
	AAegisSeraphimRig();
	virtual void Tick(float Dt) override;
	/** Seat, Grab, Ignite, Rise, Wings, Ascend, Throne, Calm */
	virtual void Cue(FName Name, float Seconds) override;
	virtual bool IsAloft() const override { return bAir; }
	virtual void EndFight() override;
	const UAegisSeraphimData* GetData() const { return D; }

	// ----- for the moves -----
	UFUNCTION(BlueprintCallable, Category = "Aegis|Boss") void TakeOff();
	/** Comes down where he is (or on the next free floor) and walks again. */
	UFUNCTION(BlueprintCallable, Category = "Aegis|Boss") void Land(bool bNow = false);
	/** This frame he flies like this (else he circles around the player). */
	void Steer(const FVector& Velocity) { Wanted = Velocity; bSteered = true; }
	/** Body along this direction (dive): 0 off .. 1. */
	void SetAlong(const FVector& Dir, float Alpha) { Along = Dir; AlongWant = Alpha; }
	void SetWings(EAegisWingPose Pose, float Seconds = 0.f);
	void SetTrail(bool bOn) { bTrail = bOn; }
	/** The blade drinks light: longer, brighter. */
	void SetCharge(float C) { ChargeWant = FMath::Clamp(C, 0.f, 1.5f); }
	void SetWind(float W) { WindWant = W; }
	/** Loose feathers: thrown out from a point, or drawn into the blade. */
	void Shed(const FVector& At, int32 Count, float Speed, const FVector& Push = FVector::ZeroVector);
	void Gather(int32 Count, float Radius, float Time);
	void Flash(const FVector& At, float Power, float Seconds);
	FVector SwordPoint(float Alpha) const;     // 0 guard .. 1 point
	FVector SwordDir() const;
	float FloorZ() const { return GroundZ; }
	class AAegisPuffFX* Puffs() const;
	float Half() const;
	void Say(FName Sound, const FVector& At, float Volume = 1.f, float Pitch = 1.f) const;
	/** Free floor under a place in the hall. */
	bool Ground(const FVector& Near, FVector& Out, float Reach = 500.f) const;
	UFUNCTION(BlueprintPure, Category = "Aegis|Boss") float GetWingOpen() const { return Spread; }
	UFUNCTION(BlueprintPure, Category = "Aegis|Boss") float GetBlade() const { return BladeNow; }
	UFUNCTION(BlueprintPure, Category = "Aegis|Boss") bool IsSeated() const { return bSeat; }
	/** Keeps him up or down until it is called with 0 (tests, films): 1 air, -1 ground. */
	UFUNCTION(BlueprintCallable, Category = "Aegis|Boss") void Pin(int32 Where);

protected:
	virtual void Setup(UDataAsset* InData) override;
	virtual void EndPlay(const EEndPlayReason::Type Reason) override;

private:
	struct FLoose { FVector P, V, From; FQuat Q; FVector Axis; float Spin = 0.f, Length = 40.f, Age = 0.f, Life = 1.f, Seed = 0.f; bool bIn = false; };
	struct FPetal { FVector P, V; FQuat Q; FVector Axis; float Spin = 0.f, Size = 1.f, Phase = 0.f; bool bRest = false; };
	struct FPlate { TObjectPtr<UStaticMeshComponent> A, B; FVector P1, P2, L1, L2; float Yaw = 0.f; };
	struct FSample { FVector A, B; float Age = 0.f; };

	/** World frame of a bone in body axes (x ahead, y right, z up), as if it had been made in the reference pose. */
	FTransform Frame(FName Bone) const;
	/** A point of the 190 cm figure, carried by this bone. */
	FVector At(FName Bone, const FVector& Figure) const;
	UStaticMeshComponent* Part(UStaticMesh* Mesh, bool bShadow = true);
	UInstancedStaticMeshComponent* Many(UStaticMesh* Mesh, UMaterialInterface* Mat, int32 Floats);
	void UpdateFlight(float Dt);
	void UpdateWings(float Dt);
	void UpdateHalo(float Dt);
	void UpdateSkirt(float Dt);
	void UpdateSword(float Dt);
	void UpdateTrail(float Dt);
	void UpdateWind(float Dt);
	void UpdateThrone(float Dt);
	void UpdateLights(float Dt);
	void HoldBrain(bool bHold);
	class UAegisLocomotionAnim* Anim() const;

	UPROPERTY(Transient) TObjectPtr<const UAegisSeraphimData> D;
	UPROPERTY(Transient) TObjectPtr<UInstancedStaticMeshComponent> Feathers;
	UPROPERTY(Transient) TObjectPtr<UInstancedStaticMeshComponent> Petals;
	UPROPERTY(Transient) TObjectPtr<UStaticMeshComponent> Halo;
	UPROPERTY(Transient) TObjectPtr<UStaticMeshComponent> Hilt;
	UPROPERTY(Transient) TObjectPtr<UStaticMeshComponent> Blade;
	UPROPERTY(Transient) TObjectPtr<UStaticMeshComponent> Aura;
	UPROPERTY(Transient) TObjectPtr<UStaticMeshComponent> Disc;
	UPROPERTY(Transient) TObjectPtr<UMaterialInstanceDynamic> BladeMat;
	UPROPERTY(Transient) TObjectPtr<UMaterialInstanceDynamic> AuraMat;
	UPROPERTY(Transient) TObjectPtr<UMaterialInstanceDynamic> TrailMat;
	UPROPERTY(Transient) TObjectPtr<UMaterialInstanceDynamic> DiscMat;
	UPROPERTY(Transient) TObjectPtr<UProceduralMeshComponent> Trail;
	UPROPERTY(Transient) TObjectPtr<UPointLightComponent> WingLight;
	UPROPERTY(Transient) TObjectPtr<UPointLightComponent> BladeLight;
	UPROPERTY(Transient) TObjectPtr<UPointLightComponent> FlashLight;
	UPROPERTY(Transient) TObjectPtr<UAudioComponent> Hum;
	UPROPERTY(Transient) TArray<TObjectPtr<AActor>> Throne;
	UPROPERTY(Transient) TArray<TObjectPtr<UStaticMeshComponent>> PlateParts;   // keeps the plates alive

	TMap<FName, FTransform> RefBody;             // bone in the reference pose, body axes, figure cm
	FQuat RefAxes = FQuat::Identity;             // component -> body axes of the reference pose
	TArray<FLoose> Loose;
	TArray<FPetal> Leaves;
	TArray<FPlate> Plates;
	TArray<FSample> Samples;
	TArray<FVector> ThroneAt;
	FRandomStream Rng;

	EAegisWingPose Pose = EAegisWingPose::None;
	FAegisWingShape Shape;
	float Spread = 0.f, SpreadWant = 0.f, SpreadRate = 2.f, Beat = 0.f, LastBeat = 0.f, WingFade = 1.f;
	FVector HaloP = FVector::ZeroVector, HaloV = FVector::ZeroVector; float HaloRoll = 0.f, HaloShow = 0.f;
	float BladeNow = 0.f, BladeWant = 0.f, Charge = 0.f, ChargeWant = 0.f;
	bool bTrail = false, bInHand = false, bAir = false, bSteered = false, bLanding = false, bSeat = false, bSetUp = false, bBrain = false, bOver = false, bShown = true, bThroneGone = false, bScene = false;
	FVector Wanted = FVector::ZeroVector, Along = FVector::UpVector, Home = FVector::ZeroVector, RiseFrom = FVector::ZeroVector;
	float AlongNow = 0.f, AlongWant = 0.f, Orbit = 0.f, OrbitSide = 1.f, Stance = 6.f, GroundZ = 0.f, Clock = 0.f, AscendTo = 0.f;
	float RiseAge = -1.f, RiseFor = 1.f, ThroneAge = -1.f, ThroneFor = 3.f, Wind = 0.f, WindWant = 0.f, FlashLeft = 0.f, FlashFor = 1.f, FlashPower = 0.f, GatherLeft = 0.f;
	int32 PinTo = 0;
	FVector TiltNow = FVector::UpVector;
};
