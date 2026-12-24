// GDD §21.7 Emre's body · UAegisLocomotionAnim: the animation of a walking, running, fighting character in one native graph.
//  - Steps: idle / walk / jog / sprint in four directions, blended by the real velocity, all cycles in step (left foot down at 0), play rate from
//    the distance really covered: the feet stay where they stand. On the spot the feet stay while the body turns, then step after it.
//  - Body: lean into speed changes, crouch and kneel (hips down, legs solved), slope and stairs under each foot.
//  - Weapon: held from the chest (ready, running, aimed at a point), both hands solved onto it, kick per shot.
//  - Moves: keyed poses for the left hand, torso, knees and head (reload, throw, EMP, helping hand), UAegisLocomotionSet::Moves.
// Animation montages still play on top (slots UpperBody, FullBody, DefaultSlot) and take the hands off the weapon.

#pragma once

#include "CoreMinimal.h"
#include "Animation/AnimInstance.h"
#include "Animation/AnimInstanceProxy.h"
#include "Animation/AegisLocomotionSet.h"
#include "AegisLocomotionAnim.generated.h"

class UAegisWeaponData;

/** What the owner wants; written on the game thread, copied to the proxy once a frame. */
struct FAegisLocoInput
{
	TObjectPtr<const UAegisLocomotionSet> Set;
	FVector Velocity = FVector::ZeroVector;      // body axes, cm/s
	FVector Lean = FVector::ZeroVector;          // body axes, cm/s2 (smoothed)
	FTransform MeshRel;                          // component -> body (floor origin)
	bool bAir = false;
	float Flight = 0.f;                          // 0 .. 1 held up by wings: the legs hang, one bent
	FQuat Tilt = FQuat::Identity;                // whole body about the hips, body axes
	float Crouch = 0.f, Kneel = 0.f, AimAlpha = 0.f, RunAlpha = 0.f, Kick = 0.f;
	float AimYaw = 0.f, AimPitch = 0.f, LookYaw = 0.f, LookPitch = 0.f, LookAlpha = 0.f;
	float FeetYaw = 0.f, TurnStep = 0.f;         // where the feet still stand (deg from the body), stepping 0..1
	float GroundL = 0.f, GroundR = 0.f;          // floor under each foot from the floor under the body
	FAegisBodyMove Move;
	float MoveTime = 0.f, MoveAlpha = 0.f;
	FAegisBodyMove Prev;                         // the move before this one runs out under it
	float PrevTime = 0.f, PrevAlpha = 0.f;
	FVector HandTarget = FVector::ZeroVector;    // body axes, floor origin
	bool bWeapon = false;
	FTransform GripR, GripL;                     // hand bones on the weapon (weapon model space, cm)
};

USTRUCT()
struct FAegisLocomotionProxy : public FAnimInstanceProxy
{
	GENERATED_BODY()
	FAegisLocomotionProxy() {}
	explicit FAegisLocomotionProxy(UAnimInstance* In) : FAnimInstanceProxy(In) {}

	virtual void Initialize(UAnimInstance* InAnimInstance) override;
	virtual void PreUpdate(UAnimInstance* InAnimInstance, float DeltaSeconds) override;
	virtual void Update(float DeltaSeconds) override;
	virtual void CacheBones() override;
	virtual bool Evaluate(FPoseContext& Output) override;

private:
	enum EBone { Root, Pelvis, Spine1, Spine2, Spine3, Spine4, Spine5, Neck1, Neck2, Head, ClavL, UpperL, LowerL, HandL, ClavR, UpperR, LowerR, HandR, ThighL, CalfL, FootL, ThighR, CalfR, FootR, BoneCount };
	FAegisLocoInput In;
	TArray<FTransform> Local;                    // working pose, compact indices
	TArray<int32> Parent;
	int32 Idx[BoneCount];
	TArray<int32> FingersL, FingersR;
	/** Feet of the reference pose (component space) and the toe joints: a standing foot lies flat like there. */
	FTransform RefFoot[2];
	FVector RefToe[2] = { FVector::ZeroVector, FVector::ZeroVector };
	int32 Ball[2] = { INDEX_NONE, INDEX_NONE };
	TArray<int32> TwistL, TwistR;
	bool bBones = false;
	float Phase = 0.f, IdleTime = 0.f, MoveWeight = 0.f, AirWeight = 0.f;
	float GaitW[3] = { 0.f, 0.f, 0.f };
	float DirW[4] = { 1.f, 0.f, 0.f, 0.f };
	float SlotW[3] = { 0.f, 0.f, 0.f }, SlotSrc[3] = { 1.f, 1.f, 1.f }, SlotTotal[3] = { 0.f, 0.f, 0.f };
	float ClipOwnsBody = 0.f;   // curve "FullBody" of the montages that play

	FTransform CS(int32 Bone) const;
	void SetCSRot(int32 Bone, const FQuat& Rot);
	void Turn(int32 Bone, const FQuat& Delta) { if (Bone != INDEX_NONE) { SetCSRot(Bone, Delta * CS(Bone).GetRotation()); } }
	/** Two-bone solve: the end joint goes to Where (component space), the middle one bends toward Pole. */
	void Solve(int32 Upper, int32 Lower, int32 End, const FVector& Where, const FVector& Pole);
	void Steps(FPoseContext& Output);
	void Body(const FBoneContainer& Bones);
	void Hand(bool bRight, const FTransform& Where, const FVector& Pole);
};

UCLASS()
class AEGISGAMEPLAY_API UAegisLocomotionAnim : public UAnimInstance
{
	GENERATED_BODY()

public:
	virtual void NativeUpdateAnimation(float DeltaSeconds) override;

	UFUNCTION(BlueprintCallable, Category = "Aegis|Anim") void SetLocomotionSet(UAegisLocomotionSet* InSet) { In.Set = InSet; }
	UFUNCTION(BlueprintPure, Category = "Aegis|Anim") const UAegisLocomotionSet* GetLocomotionSet() const { return In.Set; }
	/** The hands hold this weapon (grips of the first-person data; world model). Returns where the model sits on the right hand bone. */
	FTransform SetWeapon(const UAegisWeaponData* Data);
	UFUNCTION(BlueprintCallable, Category = "Aegis|Anim") void SetCrouched(bool b) { bCrouch = b; }
	/** On the right knee (cover, reload). */
	UFUNCTION(BlueprintCallable, Category = "Aegis|Anim") void SetKneeling(bool b) { bKneel = b; }
	UFUNCTION(BlueprintPure, Category = "Aegis|Anim") float GetKneel() const { return In.Kneel; }
	UFUNCTION(BlueprintPure, Category = "Aegis|Anim") float GetAimAlpha() const { return In.AimAlpha; }
	/** Shoulders the weapon and follows a point. */
	UFUNCTION(BlueprintCallable, Category = "Aegis|Anim") void SetAim(bool bAim, FVector Point);
	/** The head follows a point (somebody he talks to). */
	UFUNCTION(BlueprintCallable, Category = "Aegis|Anim") void SetLook(bool bLook, FVector Point) { bWantLook = bLook; LookPoint = Point; }
	UFUNCTION(BlueprintCallable, Category = "Aegis|Anim") void AddKick(float Strength = 1.f) { In.Kick = FMath::Min(1.6f, In.Kick + Strength); }
	/** Starts a move of the set; Time > 0 stretches or shortens it to that length. */
	UFUNCTION(BlueprintCallable, Category = "Aegis|Anim") bool PlayMove(FName Name, float Time = 0.f);
	UFUNCTION(BlueprintCallable, Category = "Aegis|Anim") void StopMove(FName Name = NAME_None);
	UFUNCTION(BlueprintPure, Category = "Aegis|Anim") FName GetMove() const { return bMovePlaying ? MoveName : NAME_None; }
	UFUNCTION(BlueprintPure, Category = "Aegis|Anim") float GetMoveTime() const { return In.MoveTime; }
	/** Flying (GDD 21.10): the legs hang free; Tilt turns the whole body about its hips (body axes). */
	void SetFlight(float Alpha, const FQuat& Tilt) { FlightWant = Alpha; In.Tilt = Tilt; }
	/** The world point of EAegisBodySpace::Target. */
	UFUNCTION(BlueprintCallable, Category = "Aegis|Anim") void SetHandTarget(FVector Point) { HandPoint = Point; }

protected:
	virtual FAnimInstanceProxy* CreateAnimInstanceProxy() override { return new FAegisLocomotionProxy(this); }
	virtual void DestroyAnimInstanceProxy(FAnimInstanceProxy* InProxy) override { delete InProxy; }

private:
	friend struct FAegisLocomotionProxy;
	FAegisLocoInput In;
	bool bCrouch = false, bKneel = false, bWantAim = false, bWantLook = false, bMovePlaying = false, bTurning = false, bFirst = true;
	FVector AimPoint = FVector::ZeroVector, LookPoint = FVector::ZeroVector, HandPoint = FVector::ZeroVector, LastVelocity = FVector::ZeroVector;
	FName MoveName;
	float FlightWant = 0.f;
	float MoveRate = 1.f, LastYaw = 0.f, TurnClock = 0.f, TurnFrom = 0.f;
	void UpdateGround(float Dt);
};
