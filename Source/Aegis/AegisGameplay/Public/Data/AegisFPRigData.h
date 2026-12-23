// GDD §4.8 Glory Kill animation library · GDD §4.2 movement feel · first-person arms + weapon motion data.
// Not in GDD (Nebil 13.12.2026): visible armored arms, weapon bob / sway / inertia, stock melee, procedural reloads.
// Every move (melee, reload, 9 glory kills) is key data here; UAegisFPRigComponent plays it with two-bone IK arms.

#pragma once

#include "CoreMinimal.h"
#include "Engine/DataAsset.h"
#include "AegisFPRigData.generated.h"

class USkeletalMesh;
class UAnimSequence;
class USoundBase;
class UStaticMesh;
class UMaterialInterface;

/** Where a hand key is placed. */
UENUM(BlueprintType)
enum class EAegisFPSpace : uint8
{
	/** On the weapon (the weapon data's grip; Bone "Magazine" = the left hand's magazine grip). Location is a
	 *  camera-space offset from the grip, Rotation a local turn of the hand. */
	Grip,
	/** Camera space: X forward, Y right, Z up (cm, degrees). */
	Camera,
	/** At a bone of the move's target (an enemy): Location is an offset in camera axes; Rotation is camera space. */
	Target,
	/** On the weapon model: Bone = a hand spot of the weapon data (Bolt, Magazine ...; None = the grip). Location is an offset along the axes of
	 *  the model (X left, Y barrel, Z up), Rotation a turn about them, so the hand works on the weapon however it is held. */
	Weapon,
};

/** Events a move fires at its key times. */
UENUM(BlueprintType)
enum class EAegisFPEvent : uint8
{
	/** A blow lands: hit-stop, shake, enemy flinch, blood at the bone (melee: the hit test). */
	Strike,
	/** The glory kill target dies here. */
	Kill,
	/** The bone comes off in a burst of blood and fluid (head pop, arm rip). */
	Gore,
	/** A shot from the weapon (point-blank glory kill). */
	Fire,
	/** Only plays Sound. */
	Sound,
	/** GDD §18.8: like Gore, but the piece stays in the left hand (a torn-off head or arm). */
	Grab,
	/** The held piece is thrown away. */
	Throw,
	/** GDD §19.9: the target is thrown to the floor (Bone "Face" = on its face, else on its back; Strength = seconds until it lies). */
	Fall,
	/** GDD §19.9: the head is crushed (no piece left of it). */
	Burst,
};

USTRUCT(BlueprintType)
struct FAegisFPHandKey
{
	GENERATED_BODY()

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Key", meta = (ClampMin = "0", Units = "s")) float Time = 0.f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Key") EAegisFPSpace Space = EAegisFPSpace::Grip;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Key") FVector Location = FVector::ZeroVector;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Key") FRotator Rotation = FRotator::ZeroRotator;
	/** Target space: bone of the target (None = the move's TargetBone). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Key") FName Bone = NAME_None;
	/** Finger curl: 0 open hand, 1 weapon grip, 1.7 fist. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Key", meta = (ClampMin = "0", ClampMax = "2.5")) float Curl = 1.f;
};

/** Additive offset of the weapon or the camera (camera space). */
USTRUCT(BlueprintType)
struct FAegisFPPoseKey
{
	GENERATED_BODY()

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Key", meta = (ClampMin = "0", Units = "s")) float Time = 0.f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Key") FVector Location = FVector::ZeroVector;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Key") FRotator Rotation = FRotator::ZeroRotator;
	/** Weapon only: 1 = lowered out of view (adds the rig's HiddenWeaponOffset). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Key", meta = (ClampMin = "0", ClampMax = "1")) float Hide = 0.f;
};

USTRUCT(BlueprintType)
struct FAegisFPScalarKey
{
	GENERATED_BODY()

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Key", meta = (ClampMin = "0", Units = "s")) float Time = 0.f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Key") float Value = 0.f;
};

USTRUCT(BlueprintType)
struct FAegisFPEventKey
{
	GENERATED_BODY()

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Key", meta = (ClampMin = "0", Units = "s")) float Time = 0.f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Key") EAegisFPEvent Event = EAegisFPEvent::Strike;
	/** Bone of the target the event is about (None = the move's TargetBone). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Key") FName Bone = NAME_None;
	/** Blow strength (blood amount, shake and hit-stop scale). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Key", meta = (ClampMin = "0")) float Strength = 1.f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Key") TObjectPtr<USoundBase> Sound;
};

/** One first-person move: keys on the weapon, both hands, the camera and the wrist blade, and timed events. */
USTRUCT(BlueprintType)
struct FAegisFPMove
{
	GENERATED_BODY()

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Move") FName Name;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Move", meta = (ClampMin = "0.05", Units = "s")) float Duration = 0.8f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Move") FName TargetBone = TEXT("head");
	/** Glory kills: flat distance from the target bone to the player's eye at the end of the lunge (cm); 0 = the
	 *  DA_CombatTuning rule (both capsule radii + GloryKillStandOff). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Move", meta = (ClampMin = "0", Units = "cm")) float StandOff = 0.f;
	/** Glory kills: view pitch at the end of the lunge (deg, - = down). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Move") float LookPitch = -8.f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Move") TArray<FAegisFPPoseKey> Weapon;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Move") TArray<FAegisFPPoseKey> Camera;
	/** GDD §18.8: the target's body, moved with the hands. Location: X away from the player, Y right, Z up (cm); Rotation turns
	 *  it about its feet: Pitch + = leans toward the player, Yaw = twisted, Roll + = to the right. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Move") TArray<FAegisFPPoseKey> Body;
	/** Where the held piece hangs: camera-space offset of its centre from the left hand. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Move") FVector HoldOffset = FVector(2.f, 3.f, -13.f);
	/** Empty = the hand stays on its grip. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Move") TArray<FAegisFPHandKey> RightHand;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Move") TArray<FAegisFPHandKey> LeftHand;
	/** 0 = wrist blade in, 1 = out. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Move") TArray<FAegisFPScalarKey> Blade;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Move") TArray<FAegisFPEventKey> Events;
	/** Not in GDD (Emrecan 22.12.2026): moving parts of the weapon. Slide: 0 = forward, 1 = pulled back. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Move|Parts") TArray<FAegisFPScalarKey> Slide;
	/** Heat of the weapon in this move (0..1): opens flaps and jaws, spins rings, lights the lines. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Move|Parts") TArray<FAegisFPScalarKey> Heat;
	/** The magazine falls out at X, the left hand brings a fresh one from Y, it is seated at Z (0 = it stays in). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Move|Parts") FVector MagazineTimes = FVector::ZeroVector;
	/** Weapon, camera and body run through their keys in one flowing curve instead of easing to a stop at each one (swings of a heavy blade). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Move") bool bFlow = false;
	/** Plasma blade: slant of the cut on the screen (deg): 0 = level, 90 = straight down, + = the right end is higher. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Move|Blade") float CutAngle = 0.f;
	/** The weapon eases from where the move before it left it over this time (knife combos), instead of from the rest pose. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Move", meta = (ClampMin = "0", Units = "s")) float BlendIn = 0.f;

	// ---- GDD §19.9: executions on the floor
	/** 0 front, 1 back, 2 air; -1 = from the place in the list (index / 3). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Move|Floor") int32 Direction = -1;
	/** Free floor the body needs behind it (cm); the move is not chosen without it. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Move|Floor", meta = (ClampMin = "0", Units = "cm")) float FloorRoom = 0.f;
	/** 0 = the player stays, 1 = it stands FollowDistance in front of FollowBone and looks at it (walks after the falling body). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Move|Floor") TArray<FAegisFPScalarKey> Follow;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Move|Floor", meta = (Units = "cm")) float FollowDistance = 45.f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Move|Floor") FName FollowBone = TEXT("head");
	/** The player's right boot, shown between the first and the last key. Location = the sole, X forward / Y right / Z up in the
	 *  player's flat view direction: Space Target = from the bone, any other = from the player's feet. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Move|Floor") TArray<FAegisFPHandKey> Foot;
};

/** GDD §21.3: one rigid piece of the armoured arm, modelled in the space of its bone (right side; the left arm mirrors it). */
USTRUCT(BlueprintType)
struct FAegisArmPart
{
	GENERATED_BODY()

	/** Bone name without the side, e.g. index_01, hand, lowerarm_twist_01. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Part") FName Bone;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Part") TObjectPtr<class UStaticMesh> Mesh;
};

UCLASS(BlueprintType)
class AEGISGAMEPLAY_API UAegisFPRigData : public UPrimaryDataAsset
{
	GENERATED_BODY()

public:
	// ---------- Leg (GDD §19.9: kicks and stomps) ----------

	/** Thigh and shin with the boot: joint at the origin, +X along the bone, +Z to the front (setup_fp_leg.py). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Leg") TObjectPtr<class UStaticMesh> ThighMesh;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Leg") TObjectPtr<class UStaticMesh> ShinMesh;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Leg", meta = (ClampMin = "1", Units = "cm")) float ThighLength = 45.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Leg", meta = (ClampMin = "1", Units = "cm")) float ShinLength = 45.f;
	/** Ankle seen from the sole (X forward, Z up). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Leg") FVector AnkleFromSole = FVector(-6.f, 0.f, 11.f);
	/** Hip seen from the point under the eye on the floor (X forward, Y right, Z up). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Leg") FVector Hip = FVector(-16.f, 11.f, 92.f);

	// ---------- Arms ----------

	/** Armored body whose arms are shown (head, legs and props are hidden by HiddenBones). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Arms") TObjectPtr<USkeletalMesh> ArmsMesh;
	/** GDD §21.3: own armour pieces drawn instead of the skinned mesh (which then only gives the bones). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Arms") TArray<FAegisArmPart> ArmParts;
	/** Free arms: the forearm always runs from the hand to this point below the screen (camera space, right / left arm), so no arm is ever
	 *  too short, stretched or seen up to the shoulder. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Arms") bool bFreeArms = false;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Arms") FVector RightArmRoot = FVector(22.f, 17.f, -46.f);
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Arms") FVector LeftArmRoot = FVector(45.f, -26.f, -50.f);
	/** How far the elbow bends out of that line, and how far a wrist may bend (degrees). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Arms", meta = (ClampMin = "0", ClampMax = "2")) float ElbowBend = 0.15f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Arms", meta = (ClampMin = "5", ClampMax = "90", Units = "deg")) float WristLimit = 58.f;
	/** The thumb lies across the fingers when a hand closes: turn of its three bones (X, Y, Z of each bone, degrees) from finger curl 1 (grip) to 1.3. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Arms") TArray<FVector> ThumbFold;
	/** GDD §21.4: focus blur while a weapon is looked over (distance as drawn, i.e. times the depth scale of the view model). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Inspect", meta = (ClampMin = "1", Units = "cm")) float InspectFocus = 26.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Inspect", meta = (ClampMin = "0.1", ClampMax = "32")) float InspectFstop = 2.0f;
	/** Finger pose of a weapon grip (fingers are taken from it; curl 1). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Arms") TObjectPtr<UAnimSequence> GripPoseAnim;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Arms", meta = (Units = "s")) float GripPoseTime = 0.f;
	/** Mesh rotation in camera space (Paragon bodies face +Y). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Arms") FRotator MeshRotation = FRotator(0.f, -90.f, 0.f);
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Arms", meta = (ClampMin = "0.1")) float MeshScale = 1.f;
	/** Camera-space point between the two upper-arm joints. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Arms") FVector ShoulderCenter = FVector(4.f, 0.f, -28.f);
	/** Body turned about the shoulder centre (degrees, + = left shoulder forward): a rifle stance is bladed, the
	 *  support arm reaches far forward while the grip arm stays folded close. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Arms") float BodyYaw = 30.f;
	/** Bones scaled to zero (with everything below them). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Arms") TArray<FName> HiddenBones;
	/** Torso bones shrunk to almost nothing (the chest would fill the view); KeepBones under them keep their place. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Arms") TArray<FName> CollapseBones;
	/** Material slots not drawn (the source character's guns, legs, face): hiding by slot leaves no torn skin, unlike
	 *  scaling a bone that part of the glove is also weighted to. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Arms") TArray<FName> HiddenMaterialSlots;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Arms") TArray<FName> KeepBones;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Arms") FName RightUpperArm = TEXT("upperarm_r");
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Arms") FName RightLowerArm = TEXT("lowerarm_r");
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Arms") FName RightHand = TEXT("hand_r");
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Arms") FName LeftUpperArm = TEXT("upperarm_l");
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Arms") FName LeftLowerArm = TEXT("lowerarm_l");
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Arms") FName LeftHand = TEXT("hand_l");
	/** Elbow direction hints (camera space): out to the side and down. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Arms") FVector RightElbowPole = FVector(-0.3f, 1.f, -1.f);
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Arms") FVector LeftElbowPole = FVector(-0.3f, -1.f, -1.f);
	/** How much the elbow follows the grip pose's elbow (taken relative to the hand) instead of the fixed poles above:
	 *  1 = the forearm rolls exactly as in the grip animation, so the glove cuff never twists apart. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Arms", meta = (ClampMin = "0", ClampMax = "1")) float ElbowFromGripPose = 0.85f;
	/** Not in GDD (Karahan 21.12.2026): soft IK. Past this share of the arm's reach the hand eases toward full reach
	 *  instead of snapping the arm straight (a nearly straight two-bone arm makes the elbow jump with every bob). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Arms", meta = (ClampMin = "0.5", ClampMax = "1")) float SoftReachStart = 0.88f;
	/** Not in GDD (Emrecan 22.12.2026): with a one-handed weapon the shoulders follow a thrust the arm is too short for, up to this far
	 *  (otherwise the knife leaves the fist). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Arms", meta = (ClampMin = "0", Units = "cm")) float ShoulderFollow = 14.f;
	/** Share of the hand's roll given to the forearm twist bones (smooth wrists). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Arms", meta = (ClampMin = "0", ClampMax = "1")) float ForearmTwistShare = 0.5f;
	/** The support hand closes its fingers like the grip hand (mirrored), with the index finger wrapped like the middle
	 *  one: for arms whose grip pose leaves the support hand open. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Arms") bool bLeftFingersFromRight = true;

	// ---------- Wrist blade (GDD §4.8 "bilek bıçağı") ----------

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Blade") TObjectPtr<UStaticMesh> BladeMesh;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Blade") TObjectPtr<UMaterialInterface> BladeMaterial;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Blade") FName BladeBone = TEXT("hand_r");
	/** Housing on the wrist (always shown), placed by BladeTransform like the blade. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Blade") TObjectPtr<UStaticMesh> BladeHousingMesh;
	/** Blade and housing placement on the bone (blade fully out). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Blade") FTransform BladeTransform;
	/** How far the blade slides back along its X into the arm when in (cm); 0 = it grows (X scale) instead. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Blade", meta = (ClampMin = "0", Units = "cm")) float BladeTravel = 0.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Blade") TObjectPtr<USoundBase> BladeOutSound;

	// ---------- Walk bob (camera space; scaled by speed / run speed) ----------

	// The bob runs on the clock of the footsteps (UAegisPlayerFootstepComponent), so the arms dip when a foot lands.
	/** Side (Y) and up (Z) sway of the weapon, cm. X = push forward/back. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Bob") FVector BobLocation = FVector(0.4f, 1.1f, 0.9f);
	/** Pitch, yaw, roll swing of the weapon, degrees. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Bob") FRotator BobRotation = FRotator(0.8f, 1.0f, 1.6f);
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Bob", meta = (ClampMin = "0")) float BobBlendSpeed = 10.f;
	/** Camera bob (very small; 0 = none). Z cm, roll deg. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Bob") float CameraBobZ = 0.35f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Bob") float CameraBobRoll = 0.15f;

	// ---------- Look sway / move inertia ----------

	/** Weapon lag behind the look, seconds of look speed (deg/s * this = deg). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Sway", meta = (ClampMin = "0")) float SwayLag = 0.014f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Sway", meta = (ClampMin = "0", Units = "deg")) float SwayMax = 7.f;
	/** Side shift per degree of yaw lag, cm. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Sway") float SwayShift = 0.3f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Sway", meta = (ClampMin = "0")) float SwaySpeed = 14.f;
	/** Weapon push against the acceleration (cm per cm/s^2). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Sway", meta = (ClampMin = "0")) float InertiaScale = 0.0005f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Sway", meta = (ClampMin = "0", Units = "cm")) float InertiaMax = 4.f;
	/** Not in GDD (Karahan 21.12.2026): smoothing of the velocity / look speed the inertia and sway are made from (1/s);
	 *  raw per-frame values carry mouse and frame-time noise that shakes the arms. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Sway", meta = (ClampMin = "1")) float MotionFilterSpeed = 18.f;
	/** Share of bob / sway / inertia left while looking through the sights. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Sway", meta = (ClampMin = "0", ClampMax = "1")) float AimSteady = 0.1f;
	/** Roll at full strafe speed, degrees (weapon); CameraStrafeRoll for the camera. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Sway") float StrafeRoll = 5.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Sway") float CameraStrafeRoll = 0.9f;

	// ---------- Air / landing ----------

	/** Weapon drop per cm/s of upward speed (rises when falling), cm; clamped to AirMax. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Air") float AirLift = 0.004f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Air") float AirPitch = 0.006f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Air", meta = (ClampMin = "0")) float AirMax = 5.f;
	/** Jet glide (Not in GDD, Emrecan 22.12.2026): the weapon rises and leans, and floats slowly (cm, degrees, Hz). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Air") FVector GlideOffset = FVector(-1.5f, 0.f, 1.8f);
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Air") FRotator GlideRotation = FRotator(3.f, 0.f, -6.f);
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Air", meta = (ClampMin = "0")) float GlideFloat = 0.9f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Air", meta = (ClampMin = "0")) float GlideFloatRate = 0.55f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Air", meta = (ClampMin = "0")) float GlideCameraRoll = 0.7f;
	/** Landing: spring push per cm/s of impact speed (weapon cm and camera cm). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Air") float LandWeaponKick = 0.012f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Air") float LandCameraKick = 0.008f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Air", meta = (ClampMin = "0")) float LandKickMax = 14.f;
	/** Spring of the landing / dash kicks. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Air", meta = (ClampMin = "1")) float SpringStiffness = 260.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Air", meta = (ClampMin = "0")) float SpringDamping = 20.f;
	/** Dash: weapon pushed back (cm/s given to the spring). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Air") float DashKick = 120.f;
	/** Jump: weapon dips (cm/s given to the spring, down). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Air") float JumpKick = 60.f;

	// ---------- Poses ----------

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Poses") FVector SlideOffset = FVector(-3.f, -4.f, -2.f);
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Poses") FRotator SlideRotation = FRotator(0.f, 0.f, -14.f);
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Poses") FVector CrouchOffset = FVector(0.f, -1.f, -1.5f);
	/** Weapon pose when lowered (glory kills, Hide = 1). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Poses") FVector HiddenWeaponOffset = FVector(-15.f, 10.f, -45.f);
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Poses") FRotator HiddenWeaponRotation = FRotator(-55.f, 0.f, 20.f);
	/** Weapon raise after a switch. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Poses", meta = (ClampMin = "0.01", Units = "s")) float EquipTime = 0.22f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Poses") FVector EquipOffset = FVector(-6.f, 2.f, -26.f);
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Poses") FRotator EquipRotation = FRotator(-40.f, 8.f, 25.f);
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Poses") TObjectPtr<USoundBase> EquipSound;

	// ---------- Moves ----------

	/** Played over the weapon's reload time (key times are 0..Duration, scaled). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Moves") FAegisFPMove ReloadMove;
	/** Pistol-size weapons (one-hand grip) use this reload. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Moves") FAegisFPMove PistolReloadMove;
	/** Stock bash (Strike event = the hit test). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Moves") FAegisFPMove MeleeMove;
	/** GDD §4.8: 3 directions x 3 variations: index = direction * 3 + variation.
	 *  Direction 0 front, 1 back, 2 air; variation 0 wrist blade, 1 hydraulic fist, 2 weapon stock. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Moves") TArray<FAegisFPMove> GloryKills;
	/** GDD §21.7: the player's left hand takes the hand Emre holds out (keyed for UAegisCompanionTuning::ReviveTime). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Moves") FAegisFPMove HelpUpMove;
	/** GDD §4.9 / §18.7: silent takedowns from behind; one that was not just played is picked. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Moves") TArray<FAegisFPMove> Takedowns;
};
