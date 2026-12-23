// GDD §21.9 KOLOS · UAegisKolosData (DA_Kolos): the pieces of the colossus, its key frames, attacks, core, drops, sounds and shots.
// The key frames are in the space of the colossus: x = forward (to the arena), y = its right, z = up, 0 = its waist when it stands
// (the floor of the arena is z = 0, the edge of the cliff x = EdgeX). All values are written by Tools/Content/setup_kolos.py, so a move can
// be tuned without compiling.

#pragma once

#include "CoreMinimal.h"
#include "Engine/DataAsset.h"
#include "AegisKolosData.generated.h"

class UAegisPuffData;
class UAegisSlamFXSettings;
class UMaterialInterface;
class USoundBase;
class UStaticMesh;

USTRUCT(BlueprintType)
struct AEGISGAMEPLAY_API FAegisKolosPart
{
	GENERATED_BODY()

	UPROPERTY(EditAnywhere, BlueprintReadWrite) FName Name;
	UPROPERTY(EditAnywhere, BlueprintReadWrite) FName Parent;
	UPROPERTY(EditAnywhere, BlueprintReadWrite) TObjectPtr<UStaticMesh> Mesh;
	UPROPERTY(EditAnywhere, BlueprintReadWrite) FVector Pivot = FVector::ZeroVector;
	/** Drawn mirrored (left side). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite) bool bFlip = false;
};

USTRUCT(BlueprintType)
struct AEGISGAMEPLAY_API FAegisKolosPose
{
	GENERATED_BODY()

	/** Waist, from where it stands. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite) FVector Waist = FVector::ZeroVector;
	/** Lean forward = negative pitch. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite) FRotator Hip = FRotator::ZeroRotator;
	UPROPERTY(EditAnywhere, BlueprintReadWrite) FRotator Chest = FRotator::ZeroRotator;
	UPROPERTY(EditAnywhere, BlueprintReadWrite) FRotator Head = FRotator::ZeroRotator;
	/** Wrists; with Aim the aimed ground point is added (times Aim). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite) FVector HandR = FVector(1500.f, 1900.f, 400.f);
	UPROPERTY(EditAnywhere, BlueprintReadWrite) FVector HandL = FVector(1500.f, -1900.f, 400.f);
	UPROPERTY(EditAnywhere, BlueprintReadWrite) float AimR = 0.f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite) float AimL = 0.f;
	/** Where the fingers point and where the back of the hand looks. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite) FVector FingersR = FVector(0.f, 0.f, -1.f);
	UPROPERTY(EditAnywhere, BlueprintReadWrite) FVector BackR = FVector(0.f, 1.f, 0.f);
	UPROPERTY(EditAnywhere, BlueprintReadWrite) FVector FingersL = FVector(0.f, 0.f, -1.f);
	UPROPERTY(EditAnywhere, BlueprintReadWrite) FVector BackL = FVector(0.f, -1.f, 0.f);
	/** 0 open, 1 fist. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite) float CurlR = 0.3f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite) float CurlL = 0.3f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite) float Jaw = 0.f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite) float Eyes = 1.f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite) float Heat = 0.f;
	/** Speed of gears, pistons, turbine, bellows (0 = dead). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite) float Power = 1.f;
	/** The spike with the core, 0 in, 1 out. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite) float Spike = 0.f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite) float Sand = 0.f;
	/** How much the body turns to its target. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite) float Track = 1.f;
};

UENUM(BlueprintType)
enum class EAegisKolosEase : uint8 { Smooth, In, Out, Linear };

USTRUCT(BlueprintType)
struct AEGISGAMEPLAY_API FAegisKolosKey
{
	GENERATED_BODY()

	UPROPERTY(EditAnywhere, BlueprintReadWrite) float Time = 0.f;
	/** The way INTO this key. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite) EAegisKolosEase Ease = EAegisKolosEase::Smooth;
	UPROPERTY(EditAnywhere, BlueprintReadWrite) FAegisKolosPose Pose;
};

UENUM(BlueprintType)
enum class EAegisKolosEvent : uint8
{
	Lock,       // the target point stays; Radius = warning on the ground, Value = seconds until it lands
	Hit,        // the hand strikes the ground: Damage in Radius, Value = damage of the shock ring (0 = none)
	Plant,      // a hand comes down without harm (dust, shake Value)
	Grab,       // the hand tears a rock out of the ground
	Throw,      // the rock flies to the target: Value = seconds in the air, Damage, Radius
	SweepOn,
	SweepOff,
	BeamOn,
	BeamOff,
	Steam,      // from the stacks and joints, Value = strength
	Sand,       // sand and stones run off him, Value = strength
	Shake,      // Value = degrees
	Roar,       // steam, shake, wind; Value = strength
	Eyes,       // the eyes burst into light
	Sound,      // Sound only
	Burst,      // an explosion on a piece (Part)
	Slide,      // the edge of the cliff breaks: dust and rocks along it
};

USTRUCT(BlueprintType)
struct AEGISGAMEPLAY_API FAegisKolosCue
{
	GENERATED_BODY()

	UPROPERTY(EditAnywhere, BlueprintReadWrite) float Time = 0.f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite) EAegisKolosEvent Type = EAegisKolosEvent::Sound;
	UPROPERTY(EditAnywhere, BlueprintReadWrite) bool bLeft = false;
	UPROPERTY(EditAnywhere, BlueprintReadWrite) float Value = 1.f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite) float Radius = 0.f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite) float Damage = 0.f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite) FName Part;
	UPROPERTY(EditAnywhere, BlueprintReadWrite) TObjectPtr<USoundBase> Sound;
	UPROPERTY(EditAnywhere, BlueprintReadWrite) float Volume = 1.f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite) float Pitch = 1.f;
};

USTRUCT(BlueprintType)
struct AEGISGAMEPLAY_API FAegisKolosMove
{
	GENERATED_BODY()

	UPROPERTY(EditAnywhere, BlueprintReadWrite) FName Name;
	UPROPERTY(EditAnywhere, BlueprintReadWrite) TArray<FAegisKolosKey> Keys;
	UPROPERTY(EditAnywhere, BlueprintReadWrite) TArray<FAegisKolosCue> Cues;
	/** From the pose he is in into this move. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite) float BlendIn = 0.55f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite) bool bLoop = false;
};

USTRUCT(BlueprintType)
struct AEGISGAMEPLAY_API FAegisKolosAttack
{
	GENERATED_BODY()

	UPROPERTY(EditAnywhere, BlueprintReadWrite) FName Move;
	UPROPERTY(EditAnywhere, BlueprintReadWrite) int32 MinPhase = 0;
	UPROPERTY(EditAnywhere, BlueprintReadWrite) float Weight = 1.f;
	/** Distance of the player from the waist, forward. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite) float MinX = 0.f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite) float MaxX = 100000.f;
	/** Uses the arm on the side of the player (the move is written for the right arm). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite) bool bMirror = true;
};

/** One camera key of a scene, in the space of the colossus. bCut: the shot starts here, no move from the key before. */
USTRUCT(BlueprintType)
struct AEGISGAMEPLAY_API FAegisKolosShot
{
	GENERATED_BODY()

	UPROPERTY(EditAnywhere, BlueprintReadWrite) float Time = 0.f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite) FVector Eye = FVector::ZeroVector;
	UPROPERTY(EditAnywhere, BlueprintReadWrite) FVector Look = FVector::ZeroVector;
	/** 0..1: the shot looks at the face, wherever it is. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite) float Face = 0.f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite) float Fov = 50.f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite) float Roll = 0.f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite) bool bCut = false;
	/** Hand held breath. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite) float Sway = 0.25f;
	/** Lamp of the film crew, from the left above the camera (lux on the subject). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite) float Lamp = 0.f;
};

UCLASS(BlueprintType)
class AEGISGAMEPLAY_API UAegisKolosData : public UPrimaryDataAsset
{
	GENERATED_BODY()

public:
	// ---------- Body ----------
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Body") TArray<FAegisKolosPart> Parts;
	/** The actor stands this high above the waist (its chest: where others aim). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Body") float ActorHeight = 1600.f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Body") float EdgeX = 1400.f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Body") float UpperLength = 1700.f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Body") float ForeLength = 1800.f;
	/** Right arm; the left one is mirrored. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Body") FVector ElbowPole = FVector(-0.45f, 1.f, 0.25f);
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Body") float SpikePitch = 64.f;
	/** Leans out to the side, so that the head never hides the core from the ground. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Body") float SpikeRoll = 20.f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Body") float MaxTurn = 34.f;
	/** The waist goes up to this far out when a hand cannot reach its place. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Body") float MaxReachShift = 1100.f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Body") float TurnSpeed = 16.f;
	/** Hz and damping of the heavy body, and of the hands. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Body") FVector2D BodySpring = FVector2D(2.6f, 0.62f);
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Body") FVector2D HandSpring = FVector2D(6.5f, 0.9f);

	// ---------- Moves ----------
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Moves") TArray<FAegisKolosMove> Moves;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Moves") TArray<FAegisKolosAttack> Attacks;
	/** Between two attacks, per phase. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Moves") TArray<float> Pause = { 1.5f, 1.15f, 0.85f };
	/** The moves run this fast, per phase. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Moves") TArray<float> Rate = { 1.f, 1.08f, 1.16f };
	/** Everything stands still for a moment when a fist lands. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Moves", meta = (Units = "s")) float HitHold = 0.12f;
	/** Aimed points stay in this range (forward, side, reach of the shoulder over the ground). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Moves") FVector AimMin = FVector(1850.f, -2700.f, 0.f);
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Moves") FVector AimMax = FVector(4300.f, 2700.f, 0.f);

	// ---------- Shock ring, rocks, sweep, beam ----------
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Attacks") float RingSpeed = 1350.f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Attacks") float RingReach = 3400.f;
	/** The ring only hurts feet lower than this: jump over it. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Attacks") float RingHeight = 30.f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Attacks") TArray<TObjectPtr<UStaticMesh>> RockMeshes;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Attacks") TObjectPtr<UMaterialInterface> RockMaterial;
	/** Size of the rock in his hand (cm); the ones around it are smaller. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Attacks") float RockSize = 460.f;
	/** Rocks around the big one, per phase. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Attacks") TArray<int32> RockScatter = { 0, 2, 3 };
	/** The sweeping arm. High sweep (cue Value 1): heads lower than X are safe, or a slide. Low sweep (Value 0): feet higher than Y are safe. Z = half width. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Attacks") FVector SweepBand = FVector(150.f, 100.f, 300.f);
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Attacks") float BeamSpeed = 560.f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Attacks") float BeamRadius = 190.f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Attacks") float BeamDamage = 9.f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Attacks", meta = (Units = "s")) float BeamTick = 0.2f;

	// ---------- Core ----------
	/** He overheats after this many attacks, per phase. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Core") TArray<int32> AttacksPerHeat = { 3, 3, 4 };
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Core") float CoreMultiplier = 1.5f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Core", meta = (Units = "s")) float CoreAfterHit = 5.f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Core", meta = (Units = "s")) float CoreUntouched = 10.f;

	// ---------- Drops ----------
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Drops") float DropShare = 0.06f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Drops", meta = (Units = "s")) float DropPause = 7.f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Drops") int32 DropMax = 3;

	// ---------- Look ----------
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Look") TObjectPtr<UAegisPuffData> Puffs;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Look") TObjectPtr<UAegisSlamFXSettings> SlamFX;
	/** Open cylinder, 100 cm radius and height. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Look") TObjectPtr<UStaticMesh> RingMesh;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Look") TObjectPtr<UMaterialInterface> RingMaterial;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Look") TObjectPtr<UStaticMesh> BeamMesh;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Look") TObjectPtr<UMaterialInterface> BeamMaterial;
	/** Dark circle under a raised fist (decal). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Look") TObjectPtr<UMaterialInterface> ShadowDecal;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Look") TObjectPtr<UMaterialInterface> BurnDecal;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Look") FLinearColor DustColor = FLinearColor(0.60f, 0.35f, 0.18f);
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Look") FLinearColor SteamColor = FLinearColor(0.80f, 0.77f, 0.74f);
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Look") float EyeLight = 60000.f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Look") float FurnaceLight = 90000.f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Look") float CoreLight = 160000.f;

	// ---------- Sound ----------
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Sound") TObjectPtr<USoundBase> Horn;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Sound") float HornVolume = 1.f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Sound") TObjectPtr<USoundBase> Song;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Sound") float SongVolume = 0.8f;
	/** Loops: the machine (pitch follows Power), the whistle of the open core, the beam. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Sound") TObjectPtr<USoundBase> EngineLoop;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Sound") TObjectPtr<USoundBase> CoreLoop;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Sound") TObjectPtr<USoundBase> BeamLoop;
	/** A fist lands; the rumble comes just before it. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Sound") TArray<TObjectPtr<USoundBase>> ImpactSounds;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Sound") TObjectPtr<USoundBase> RockSound;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Sound") TObjectPtr<USoundBase> GrabSound;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Sound") TObjectPtr<USoundBase> WhooshSound;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Sound") TObjectPtr<USoundBase> SteamSound;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Sound") TObjectPtr<USoundBase> RoarSound;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Sound") TObjectPtr<USoundBase> BurstSound;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Sound") TObjectPtr<USoundBase> ClangSound;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Sound") TObjectPtr<USoundBase> CoreHitSound;

	// ---------- Scenes ----------
	/** The first meeting (the move "Awaken" and the horn run with it). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Scenes") TArray<FAegisKolosShot> AwakenShots;
	/** The name card of the first meeting. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Scenes") float CardTime = 35.5f;
	/** Later tries: the last seconds of the awakening only, from here. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Scenes") float ShortFrom = 33.6f;
	/** The end (the move "Fall"). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Scenes") TArray<FAegisKolosShot> FallShots;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Scenes") float LastWordsAt = 1.2f;
	/** Scene brightness in the shots. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Scenes") float ExposureGain = 1.f;

	const FAegisKolosMove* FindMove(FName Name) const { return Moves.FindByPredicate([Name](const FAegisKolosMove& M) { return M.Name == Name; }); }
	/** Value of the phase, or the last one. */
	template <typename T> static T At(const TArray<T>& A, int32 Phase, T Default) { return A.IsEmpty() ? Default : A[FMath::Clamp(Phase, 0, A.Num() - 1)]; }
};
