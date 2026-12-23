// GDD §4.8 Glory Kill animations · GDD §4.2 movement feel · first-person arms and weapon motion.
// Not in GDD (Nebil 13.12.2026): armored arms hold the weapon with two-bone IK; the weapon bobs, sways, lags,
// dips on landing and is lowered for glory kills; melee, reloads and the 9 glory kills are key moves (UAegisFPRigData).

#pragma once

#include "CoreMinimal.h"
#include "Components/ActorComponent.h"
#include "Data/AegisFPRigData.h"
#include "AegisFPRigComponent.generated.h"

class UPoseableMeshComponent;
class UStaticMeshComponent;
class UCameraComponent;
class AAegisWeaponBase;
class UAegisWeaponData;

DECLARE_DYNAMIC_MULTICAST_DELEGATE_FourParams(FAegisFPMoveEventSignature, EAegisFPEvent, Event, FName, Bone, float, Strength, AActor*, Target);

UCLASS(ClassGroup = (Aegis), meta = (BlueprintSpawnableComponent))
class AEGISGAMEPLAY_API UAegisFPRigComponent : public UActorComponent
{
	GENERATED_BODY()

public:
	UAegisFPRigComponent();

	void SetRigData(const UAegisFPRigData* InData);
	const UAegisFPRigData* GetRigData() const { return RigData; }

	/** Plays a move (melee, glory kill). Target is used by Target-space keys and passed to events. */
	/** ReachExtra (cm): the move's hands and weapon reach this much further forward (the player stands further back than
	 *  the move was keyed for, e.g. behind a crouched, leaning body). */
	UFUNCTION(BlueprintCallable, Category = "Aegis|FP") bool PlayMove(const FAegisFPMove& Move, AActor* Target, float ReachExtra = 0.f);
	/** A move of the weapon in hand (knife swing): it ends when the weapon is changed. */
	UFUNCTION(BlueprintCallable, Category = "Aegis|FP") bool PlayWeaponMove(const FAegisFPMove& Move);
	UFUNCTION(BlueprintPure, Category = "Aegis|FP") bool IsPlayingWeaponMove() const { return bMoveActive && bWeaponMove; }
	/** The draw animation of the weapon in hand runs. */
	UFUNCTION(BlueprintPure, Category = "Aegis|FP") bool IsPlayingEquipMove() const { return EquipClock >= 0.f; }
	UFUNCTION(BlueprintCallable, Category = "Aegis|FP") void StopMove();
	UFUNCTION(BlueprintPure, Category = "Aegis|FP") bool IsPlayingMove() const { return bMoveActive; }
	UFUNCTION(BlueprintPure, Category = "Aegis|FP") FName GetMoveName() const { return bMoveActive ? Move.Name : NAME_None; }
	const FAegisFPMove& GetCurrentMove() const { return Move; }
	UFUNCTION(BlueprintPure, Category = "Aegis|FP") float GetMoveTime() const { return MoveTime; }

	/** This frame's camera offsets (moves, bob, landing): applied by the player as an additive camera offset. */
	FRotator GetCameraRotationOffset() const { return CameraRot; }
	FVector GetCameraLocationOffset() const { return CameraLoc; }

	UFUNCTION() void NotifyDash();

	/** GDD §18.8: the left hand holds a torn-off piece (drawn with the arms) until ThrowPiece or the end of the move. */
	void HoldPiece(class AAegisGib* Gib, FName Bone);
	void ThrowPiece();
	UFUNCTION(BlueprintPure, Category = "Aegis|FP") bool IsHoldingPiece() const { return HeldPiece.IsValid(); }

	UPROPERTY(BlueprintAssignable, Category = "Aegis|FP") FAegisFPMoveEventSignature OnMoveEvent;

	// ---- test / debug getters
	UFUNCTION(BlueprintPure, Category = "Aegis|FP") UPoseableMeshComponent* GetArmsMesh() const { return Arms; }
	/** Distance (cm) between where the hand bone is and where the IK wanted it (0 = reached). */
	UFUNCTION(BlueprintPure, Category = "Aegis|FP") float GetHandError(bool bRight) const { return bRight ? HandErrorR : HandErrorL; }
	/** World location of a hand bone. */
	UFUNCTION(BlueprintPure, Category = "Aegis|FP") FVector GetHandLocation(bool bRight) const;
	UFUNCTION(BlueprintPure, Category = "Aegis|FP") FVector GetWeaponOffsetLocation() const { return WeaponLoc; }
	UFUNCTION(BlueprintPure, Category = "Aegis|FP") FRotator GetWeaponOffsetRotation() const { return WeaponRot; }
	UFUNCTION(BlueprintPure, Category = "Aegis|FP") int32 GetEventsFired() const { return EventsFired; }
	UFUNCTION(BlueprintPure, Category = "Aegis|FP") float GetBladeOut() const { return BladeOut; }
	UFUNCTION(BlueprintPure, Category = "Aegis|FP") float GetBobWeight() const { return BobWeight; }
	UFUNCTION(BlueprintPure, Category = "Aegis|FP") bool IsRigReady() const { return bReady; }
	/** GDD §21.4: looks the weapon in the hands over, everything behind it out of focus. Shooting, aiming, a hit, a dash cut it short. */
	UFUNCTION(BlueprintCallable, Category = "Aegis|FP") bool PlayInspect();
	UFUNCTION(BlueprintPure, Category = "Aegis|FP") bool IsInspecting() const { return bInspect && EquipClock >= 0.f; }
	void CutInspect() { bInspectCut = true; }
	/** 0..1 weapon lowered out of view by the owner (downed, Emre's supply throw; GDD §18.1). */
	void SetExternalHide(float Alpha) { ExternalHide = FMath::Clamp(Alpha, 0.f, 1.f); }
	/** Arms + weapon view model off (downed: the low, tilted camera would sit inside them). */
	void SetRigHidden(bool bHide);

protected:
	virtual void BeginPlay() override;
	virtual void TickComponent(float DeltaTime, ELevelTick TickType, FActorComponentTickFunction* ThisTickFunction) override;

private:
	struct FFinger
	{
		int32 Thumb = -1;   // 0..2: bone of the thumb
		int32 Bone = INDEX_NONE;
		FQuat Ref = FQuat::Identity;
		FVector Axis = FVector::UpVector;
		float Angle = 0.f;
		// A closed fist round a handle: the index finger does what the middle finger does (in the rifle grip it lies on the trigger).
		FVector FistAxis = FVector::ForwardVector;
		float FistAngle = 0.f;
	};
	struct FArm
	{
		int32 Upper = INDEX_NONE, Lower = INDEX_NONE, Hand = INDEX_NONE;
		FVector UpperDir = FVector::ForwardVector;   // lower-arm offset in upper-arm space
		FVector LowerDir = FVector::ForwardVector;   // hand offset in lower-arm space
		FVector HingeUpper = FVector::UpVector;      // elbow axis in upper-arm space
		FVector HingeLower = FVector::UpVector;      // elbow axis in lower-arm space
		float Sign = 1.f;
		float L1 = 1.f, L2 = 1.f;
		/** Elbow direction of the grip pose, in the hand bone's frame: keeps forearm roll and hand angle matched. */
		FVector PoleInHand = FVector::ZeroVector;
		TArray<FFinger> Fingers;
		TArray<int32> TwistBones;
	};

	void InitRig();
	void InitArm(FArm& Arm, FName Upper, FName Lower, FName Hand, const TCHAR* Side, const TArray<FTransform>& GripLocal);
	void UpdateMotion(float DeltaTime);
	void UpdateMove(float DeltaTime);
	void UpdateArms();
	void UpdateHeldPiece(float DeltaTime);
	/** Pitch that keeps the target bone where the move wants it (Move.LookPitch below / above it). */
	void TrackTarget(float DeltaTime);
	bool bTrackLook = false;
	/** GDD §19.9: walks after a body on the floor; the player's own boot. */
	void UpdateFollow(float DeltaTime);
	void UpdateLeg();
	FVector FollowFrom = FVector::ZeroVector;
	FVector FollowTo = FVector::ZeroVector;
	float FollowYaw = 0.f;
	bool bFollowing = false;
	UPROPERTY(Transient) TObjectPtr<UStaticMeshComponent> Thigh;
	UPROPERTY(Transient) TObjectPtr<UStaticMeshComponent> Shin;
	float ElbowFromGrip = 0.85f;
	void SolveArm(const FArm& Arm, const FTransform& TargetMesh, const FVector& PoleMesh, TArray<FTransform>& Local, const TArray<FTransform>& CS, float& OutError) const;
	void ApplyCurl(const FArm& Arm, float Curl, TArray<FTransform>& Local, bool bFist = false) const;

	/** Hand transform in camera space at the move's time (or the grip). */
	FTransform EvalHand(const TArray<FAegisFPHandKey>& Keys, float Time, bool bRight, float& OutCurl) const;
	FTransform KeyToCamera(const FAegisFPHandKey& Key, bool bRight) const;
	FTransform GripInCamera(bool bRight, bool bMagazine) const;

	AAegisWeaponBase* GetWeapon() const;

	UPROPERTY(Transient) TObjectPtr<const UAegisFPRigData> RigData;
	UPROPERTY(Transient) TObjectPtr<UPoseableMeshComponent> Arms;
	UPROPERTY(Transient) TObjectPtr<UStaticMeshComponent> Blade;
	UPROPERTY(Transient) TObjectPtr<UStaticMeshComponent> BladeHousing;
	UPROPERTY(Transient) TObjectPtr<UCameraComponent> Camera;
	TWeakObjectPtr<AActor> MoveTarget;
	float MoveReach = 0.f;
	TWeakObjectPtr<class AAegisGib> HeldPiece;
	FQuat HeldRotInCamera = FQuat::Identity;
	/** A head turns its face to the player in the fist. */
	FQuat HeldRotShown = FQuat::Identity;
	float HeldTime = 0.f;
	float NextDrip = 0.f;
	TWeakObjectPtr<AAegisWeaponBase> LastWeapon;

	bool bReady = false;
	float ExternalHide = 0.f;
	bool bRigHidden = false;
	TArray<FTransform> RefLocal;
	TArray<int32> Parents;
	TArray<int32> HiddenBones;
	/** Bones under the hands that are not fingers (held props, glove plates skinned to them): kept at the grip pose. */
	TArray<int32> HandProps;
	TArray<FTransform> HandPropLocal;
	TArray<int32> CollapseBones;
	TArray<int32> KeepBones;
	FArm Right, Left;
	/** GDD §21.3: own armour pieces, one component a bone and side. */
	struct FArmPiece { TWeakObjectPtr<UStaticMeshComponent> Mesh; int32 Bone = INDEX_NONE; bool bLeft = false; };
	TArray<FArmPiece> Pieces;
	void MakeArmPieces();
	void SolveFreeArm(const FArm& Arm, const FTransform& HandCam, const FTransform& MeshToCam, float Side, TArray<FTransform>& Local, TArray<FTransform>& Actual) const;
	void UpdateViewFov(float DeltaTime);
	float FovBlend = 1.f;           // 1 = the weapon's own field of view, 0 = the world's (hands on an enemy)

	// motion state
	FRotator LastControl = FRotator::ZeroRotator;
	bool bHaveLastControl = false;
	FRotator Sway = FRotator::ZeroRotator;
	FVector LastLocalVelocity = FVector::ZeroVector;
	FVector FilteredVelocity = FVector::ZeroVector;   // world space, low-passed
	FRotator FilteredLookSpeed = FRotator::ZeroRotator;
	FVector Inertia = FVector::ZeroVector;
	float BobPhase = 0.f;
	float BobWeight = 0.f;
	FVector AirOffset = FVector::ZeroVector;
	float AirPitchNow = 0.f;
	float StrafeRollNow = 0.f;
	float SlideAlpha = 0.f;
	float GlideAlpha = 0.f;
	float GlideClock = 0.f;
	float CrouchAlpha = 0.f;
	float EquipAlpha = 1.f;
	float SwitchAlpha = 0.f;        // 0..1 the old weapon goes down
	// Weapon with an own draw move (pistol: racks the slide, knife: a spin).
	float EquipClock = -1.f;
	bool bInspect = false;          // the draw clock runs the inspect move instead
	bool bInspectCut = false;
	float FocusAlpha = 0.f;
	void UpdateFocus(float DeltaTime);
	float EquipWeight = 1.f;
	int32 EquipShots = 0;
	int32 NextEquipEvent = 0;
	int32 NextReloadEvent = 0;
	FVector SpringPos = FVector::ZeroVector;
	FVector SpringVel = FVector::ZeroVector;
	float CamSpringPos = 0.f;
	float CamSpringVel = 0.f;
	bool bWasFalling = false;
	float LastFallSpeed = 0.f;

	// move state
	FAegisFPMove Move;
	bool bMoveActive = false;
	bool bWeaponMove = false;
	FVector BlendLoc = FVector::ZeroVector;
	FRotator BlendRot = FRotator::ZeroRotator;
	float PartSlide = 0.f;
	int32 MagazineState = 0;
	float MagazineFall = 0.f;
	float MoveTime = 0.f;
	int32 NextEvent = 0;
	int32 EventsFired = 0;
	float BladeOut = 0.f;
	bool bReloadPlaying = false;
	float ReloadTime = 0.f;

	// outputs
	FVector WeaponLoc = FVector::ZeroVector;
	FRotator WeaponRot = FRotator::ZeroRotator;
	FVector MoveWeaponLoc = FVector::ZeroVector;
	FRotator MoveWeaponRot = FRotator::ZeroRotator;
	float MoveHide = 0.f;
	FRotator CameraRot = FRotator::ZeroRotator;
	FVector CameraLoc = FVector::ZeroVector;
	FTransform HandCamR, HandCamL;
	float CurlR = 1.f, CurlL = 1.f;
	bool bHandFromMoveR = false, bHandFromMoveL = false;
	/** Where the hands of the running move are, read after the weapon has its place of this frame. */
	const FAegisFPMove* HandMove = nullptr;
	float HandTime = 0.f, HandWeight = 1.f, HandPush = 0.f;
	float PartHeat = 0.f;
	void EvalHands();
	float HandErrorR = 0.f, HandErrorL = 0.f;
};
