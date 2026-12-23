// GDD §21.7 Walking and running of a character (Emre) · UAegisLocomotionSet: the clips, how fast the ground runs under each of them, how the
// weapon is held, and the body moves (reload, throw, EMP, helping hand). Filled by Tools/Content/setup_locomotion.py.
// All numbers: Not in GDD (Karahan 23.12.2026).

#pragma once

#include "CoreMinimal.h"
#include "Engine/DataAsset.h"
#include "AegisLocomotionSet.generated.h"

class UAnimSequence;

/** One cycle. Speed: what the ground does under the standing foot at play rate 1. Land: part of the clip where the left foot comes down. */
USTRUCT(BlueprintType)
struct FAegisLocoClip
{
	GENERATED_BODY()
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Clip") TObjectPtr<UAnimSequence> Anim;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Clip", meta = (ClampMin = "1", Units = "cm/s")) float Speed = 300.f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Clip", meta = (ClampMin = "0", ClampMax = "1")) float Land = 0.f;
	/** Double steps in the clip. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Clip", meta = (ClampMin = "1")) int32 Strides = 1;
};

/** One gait: forward, right, backward, left. */
USTRUCT(BlueprintType)
struct FAegisLocoGait
{
	GENERATED_BODY()
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Gait") FAegisLocoClip Forward;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Gait") FAegisLocoClip Right;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Gait") FAegisLocoClip Backward;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Gait") FAegisLocoClip Left;
	const FAegisLocoClip& Get(int32 i) const { return i == 0 ? Forward : i == 1 ? Right : i == 2 ? Backward : Left; }
};

UENUM(BlueprintType)
enum class EAegisBodySpace : uint8
{
	Weapon,   // on the weapon's fore grip, Hand is an offset in weapon axes (barrel, right, up)
	Chest,    // from the chest, body axes: X ahead, Y right, Z up (goes down with him when he kneels)
	Floor,    // from the point on the floor under the body, body axes
	Target    // a point in the world set by the owner (the hand of the player), Hand is an offset in body axes
};

/** A pose of a body move. Lengths in cm, body axes: X ahead, Y right, Z up. */
USTRUCT(BlueprintType)
struct FAegisBodyKey
{
	GENERATED_BODY()
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Key", meta = (Units = "s")) float Time = 0.f;
	/** The left hand (the right one keeps the weapon). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Key") EAegisBodySpace Space = EAegisBodySpace::Weapon;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Key") FVector Hand = FVector::ZeroVector;
	/** Where the fingers point and where the palm looks (body axes; not used on the weapon). Fingers 0 = from the shoulder to the hand. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Key") FVector Fingers = FVector(1.f, 0.f, 0.f);
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Key") FVector Palm = FVector(0.f, 1.f, 0.f);
	/** 0 open hand, 1 as in the clip, 1.6 fist. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Key") float Curl = 1.f;
	/** The right hand, for bodies without a carried weapon (bosses, GDD 21.8). Weapon = stays as in the clip. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Key") EAegisBodySpace RightSpace = EAegisBodySpace::Weapon;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Key") FVector RightHand = FVector::ZeroVector;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Key") FVector RightFingers = FVector(1.f, 0.f, 0.f);
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Key") FVector RightPalm = FVector(0.f, -1.f, 0.f);
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Key") float RightCurl = 1.f;
	/** The feet, moved from where the clip has them (a lunge, a wide stance). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Key") FVector LeftFoot = FVector::ZeroVector;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Key") FVector RightFoot = FVector::ZeroVector;
	/** The weapon: offset and turn on top of how it is carried. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Key") FVector Gun = FVector::ZeroVector;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Key") FRotator GunTurn = FRotator::ZeroRotator;
	/** 1 = on the right knee. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Key") float Kneel = 0.f;
	/** Knees bend, the hips come down this far. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Key") float Drop = 0.f;
	/** Torso: X bends forward, Y turns right, Z leans right (degrees). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Key") FVector Torso = FVector::ZeroVector;
	/** Head: X down, Y right (degrees). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Key") FVector2D Head = FVector2D::ZeroVector;
};

USTRUCT(BlueprintType)
struct FAegisBodyMove
{
	GENERATED_BODY()
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Move") TArray<FAegisBodyKey> Keys;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Move", meta = (Units = "s")) float BlendIn = 0.15f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Move", meta = (Units = "s")) float BlendOut = 0.25f;
	/** Plays this part again and again until StopMove (end 0 = plays once). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Move", meta = (Units = "s")) float LoopStart = 0.f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Move", meta = (Units = "s")) float LoopEnd = 0.f;
	float Length() const { return Keys.Num() ? Keys.Last().Time : 0.f; }
};

/** How the weapon is carried: from the chest, body axes. */
USTRUCT(BlueprintType)
struct FAegisCarry
{
	GENERATED_BODY()
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Carry") FVector Location = FVector(18.f, 12.f, 0.f);
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Carry") FRotator Rotation = FRotator::ZeroRotator;
};

UCLASS(BlueprintType)
class AEGISGAMEPLAY_API UAegisLocomotionSet : public UPrimaryDataAsset
{
	GENERATED_BODY()

public:
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Clips") TObjectPtr<UAnimSequence> Idle;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Clips") TObjectPtr<UAnimSequence> Air;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Clips") FAegisLocoGait Walk;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Clips") FAegisLocoGait Jog;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Clips") FAegisLocoGait Sprint;

	/** Feet turn after the body when it has turned this far on the spot. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Body", meta = (Units = "deg")) float TurnAngle = 55.f;
	/** The clips hold a rifle and turn the shoulders with it: 1 takes that turn out again while a move plays (bodies with a sword, GDD 21.10). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Body") float Square = 0.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Body", meta = (Units = "s")) float TurnTime = 0.45f;
	/** Leans into a change of speed and into a curve (degrees at 1000 cm/s2). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Body") float LeanPerAccel = 5.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Body", meta = (Units = "deg")) float LeanMax = 9.f;
	/** Hips lower by this when crouched. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Body", meta = (Units = "cm")) float CrouchDrop = 34.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Body", meta = (Units = "deg")) float CrouchBend = 16.f;
	/** Kneeling: right knee on the floor; feet from the hip in body axes. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Body") FVector KneelLeftFoot = FVector(38.f, -14.f, 0.f);
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Body") FVector KneelRightFoot = FVector(-46.f, 12.f, 2.f);
	/** Boot on flat ground, from the reference pose of the body: toes up by FootPitch, toe cap down by ToeBend, ankle down by AnkleDrop (the Tripo bodies are bound with curled toes). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Feet", meta = (Units = "deg")) float FootPitch = 5.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Feet", meta = (Units = "deg")) float ToeBend = 46.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Feet", meta = (Units = "cm")) float AnkleDrop = 3.f;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Weapon") FAegisCarry Ready;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Weapon") FAegisCarry Run;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Weapon") FAegisCarry Aim;
	/** A shot pushes the weapon back (cm) and up (degrees). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Weapon") FVector2D Kick = FVector2D(3.5f, 2.2f);

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Moves") TMap<FName, FAegisBodyMove> Moves;
};
