// GDD §4.8 Glory Kill animations · GDD §4.2 movement feel · first-person arms and weapon motion.

#include "Weapons/AegisFPRigComponent.h"
#include "Combat/AegisFootsteps.h"
#include "Weapons/AegisWeaponBase.h"
#include "Weapons/AegisWeaponInventoryComponent.h"
#include "Data/AegisWeaponData.h"
#include "Data/AegisWeaponRules.h"
#include "AegisPlayerCharacter.h"
#include "Enemies/AegisEnemyBase.h"
#include "Enemies/AegisGib.h"
#include "Data/AegisEnemyData.h"
#include "AegisCharacterMovementComponent.h"
#include "AegisGameplay.h"
#include "Animation/AnimSequence.h"
#include "Animation/AnimTypes.h"
#include "Camera/CameraComponent.h"
#include "Components/CapsuleComponent.h"
#include "Components/PoseableMeshComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/SkeletalMesh.h"
#include "Kismet/GameplayStatics.h"
#include "ReferenceSkeleton.h"
#include "BonePose.h"
#include "Animation/AnimationPoseData.h"
#include "Animation/AttributesRuntime.h"
#include "Rendering/SkeletalMeshRenderData.h"
#include "Sound/SoundBase.h"

namespace
{
	/** Rotation that turns the frame (A dir, A hinge) into (B dir, B hinge). */
	FQuat FrameDelta(const FVector& DirA, const FVector& HingeA, const FVector& DirB, const FVector& HingeB)
	{
		auto Frame = [](const FVector& D, const FVector& H)
		{
			const FVector X = D.GetSafeNormal();
			FVector Z = (H - X * FVector::DotProduct(H, X)).GetSafeNormal();
			if (Z.IsNearlyZero())
			{
				Z = FVector::CrossProduct(X, FMath::Abs(X.Z) < 0.9f ? FVector::UpVector : FVector::ForwardVector).GetSafeNormal();
			}
			const FVector Y = FVector::CrossProduct(Z, X);
			return FMatrix(X, Y, Z, FVector::ZeroVector).ToQuat();
		};
		return Frame(DirB, HingeB) * Frame(DirA, HingeA).Inverse();
	}

	template <typename K>
	void FindKeys(const TArray<K>& Keys, float Time, int32& A, int32& B, float& Alpha)
	{
		A = 0;
		B = 0;
		Alpha = 0.f;
		if (Keys.Num() <= 1 || Time <= Keys[0].Time)
		{
			return;
		}
		for (int32 I = 1; I < Keys.Num(); ++I)
		{
			if (Time <= Keys[I].Time)
			{
				A = I - 1;
				B = I;
				const float Span = FMath::Max(1e-4f, Keys[I].Time - Keys[I - 1].Time);
				// Smooth in and out between keys (animator ease), not linear robot moves.
				Alpha = FMath::SmoothStep(0.f, 1.f, (Time - Keys[I - 1].Time) / Span);
				return;
			}
		}
		A = B = Keys.Num() - 1;
	}

	/** Cubic Hermite with the slope of the neighbours; a key that repeats its neighbour is a hold (slope 0). */
	FVector4 FlowAt(const FVector4 P[4], const float T[4], bool bHoldA, bool bHoldB, float U)
	{
		const float H = FMath::Max(1e-4f, T[2] - T[1]);
		const FVector4 MA = bHoldA ? FVector4(0, 0, 0, 0) : (P[2] - P[0]) * (H / FMath::Max(1e-4f, T[2] - T[0]));
		const FVector4 MB = bHoldB ? FVector4(0, 0, 0, 0) : (P[3] - P[1]) * (H / FMath::Max(1e-4f, T[3] - T[1]));
		const float U2 = U * U, U3 = U2 * U;
		return P[1] * (2 * U3 - 3 * U2 + 1) + MA * (U3 - 2 * U2 + U) + P[2] * (3 * U2 - 2 * U3) + MB * (U3 - U2);
	}

	FTransform FlowPose(const TArray<FAegisFPPoseKey>& Keys, float Time, int32 B)
	{
		const int32 A = B - 1;
		const int32 Idx[4] = { FMath::Max(A - 1, 0), A, B, FMath::Min(B + 1, Keys.Num() - 1) };
		FVector4 Loc[4], Rot[4];
		float T[4];
		FQuat Last = FQuat::Identity;
		for (int32 I = 0; I < 4; ++I)
		{
			const FAegisFPPoseKey& K = Keys[Idx[I]];
			FQuat Q = K.Rotation.Quaternion();
			if (I > 0) { Q.EnforceShortestArcWith(Last); }
			Last = Q;
			T[I] = K.Time;
			Loc[I] = FVector4(K.Location, 0.0);
			Rot[I] = FVector4(Q.X, Q.Y, Q.Z, Q.W);
		}
		auto Same = [&](int32 I, int32 J) { return Idx[I] == Idx[J] || ((Loc[I] - Loc[J]).Size3() < 0.05 && (Rot[I] - Rot[J]).Size() < 0.005); };
		const bool bHoldA = Same(0, 1) || Same(1, 2), bHoldB = Same(1, 2) || Same(2, 3);
		const float U = FMath::Clamp((Time - T[1]) / FMath::Max(1e-4f, T[2] - T[1]), 0.f, 1.f);
		const FVector4 L = FlowAt(Loc, T, bHoldA, bHoldB, U), R = FlowAt(Rot, T, bHoldA, bHoldB, U);
		return FTransform(FQuat(R.X, R.Y, R.Z, R.W).GetNormalized(), FVector(L.X, L.Y, L.Z));
	}

	FTransform PoseAt(const TArray<FAegisFPPoseKey>& Keys, float Time, float& OutHide, bool bFlow = false)
	{
		OutHide = 0.f;
		if (Keys.Num() == 0)
		{
			return FTransform::Identity;
		}
		int32 A, B;
		float Alpha;
		FindKeys(Keys, Time, A, B, Alpha);
		OutHide = FMath::Lerp(Keys[A].Hide, Keys[B].Hide, Alpha);
		if (bFlow && B == A + 1) { return FlowPose(Keys, Time, B); }
		return FTransform(FQuat::Slerp(Keys[A].Rotation.Quaternion(), Keys[B].Rotation.Quaternion(), Alpha), FMath::Lerp(Keys[A].Location, Keys[B].Location, Alpha));
	}

	float ScalarAt(const TArray<FAegisFPScalarKey>& Keys, float Time)
	{
		if (Keys.Num() == 0)
		{
			return 0.f;
		}
		int32 A, B;
		float Alpha;
		FindKeys(Keys, Time, A, B, Alpha);
		return FMath::Lerp(Keys[A].Value, Keys[B].Value, Alpha);
	}
}

UAegisFPRigComponent::UAegisFPRigComponent()
{
	PrimaryComponentTick.bCanEverTick = true;
	// After movement and the weapon's own tick: the view model is placed here, then the hands go on it.
	PrimaryComponentTick.TickGroup = TG_PostPhysics;
}

void UAegisFPRigComponent::SetRigData(const UAegisFPRigData* InData)
{
	RigData = InData;
	if (HasBegunPlay())
	{
		InitRig();
	}
}

void UAegisFPRigComponent::BeginPlay()
{
	Super::BeginPlay();
	InitRig();
	if (UAegisCharacterMovementComponent* MoveComp = GetOwner()->FindComponentByClass<UAegisCharacterMovementComponent>())
	{
		MoveComp->OnDashStarted.AddUniqueDynamic(this, &UAegisFPRigComponent::NotifyDash);
	}
}

void UAegisFPRigComponent::SetRigHidden(bool bHide)
{
	if (bRigHidden == bHide) { return; }
	bRigHidden = bHide;
	if (Arms) { Arms->SetHiddenInGame(bHide, true); }
	if (AAegisWeaponBase* W = GetWeapon(); W && W->GetViewMesh()) { W->GetViewMesh()->SetHiddenInGame(bHide, true); }
}

AAegisWeaponBase* UAegisFPRigComponent::GetWeapon() const
{
	const AAegisPlayerCharacter* Player = Cast<AAegisPlayerCharacter>(GetOwner());
	const UAegisWeaponInventoryComponent* Inventory = Player ? Player->GetWeaponInventory() : nullptr;
	return Inventory ? Inventory->GetCurrentWeapon() : nullptr;
}

FVector UAegisFPRigComponent::GetHandLocation(bool bRight) const
{
	if (!Arms || !bReady)
	{
		return FVector::ZeroVector;
	}
	const FArm& Arm = bRight ? Right : Left;
	return Arms->GetBoneLocationByName(Arms->GetBoneName(Arm.Hand), EBoneSpaces::WorldSpace);
}

void UAegisFPRigComponent::InitRig()
{
	bReady = false;
	Camera = GetOwner()->FindComponentByClass<UCameraComponent>();
	if (!RigData || !RigData->ArmsMesh || !Camera)
	{
		return;
	}
	if (!Arms)
	{
		Arms = NewObject<UPoseableMeshComponent>(GetOwner(), TEXT("FPArms"));
		Arms->SetupAttachment(Camera);
		Arms->RegisterComponent();
		Arms->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		Arms->SetCastShadow(false);
		Arms->SetReceivesDecals(false);   // blood splats near the camera must not paint the arms
		Arms->SetCanEverAffectNavigation(false);
		Arms->bOnlyOwnerSee = false;
		Arms->SetFirstPersonPrimitiveType(EFirstPersonPrimitiveType::FirstPerson);
		Arms->bComponentUseFixedSkelBounds = true;
	}
	Arms->SetSkinnedAssetAndUpdate(RigData->ArmsMesh);
	Arms->SetRelativeRotation(RigData->MeshRotation);
	Arms->SetRelativeScale3D(FVector(RigData->MeshScale));
	if (const FSkeletalMeshRenderData* RenderData = RigData->ArmsMesh->GetResourceForRendering())
	{
		const TArray<FSkeletalMaterial>& Mats = RigData->ArmsMesh->GetMaterials();
		for (int32 Lod = 0; Lod < RenderData->LODRenderData.Num(); ++Lod)
		{
			const TArray<FSkelMeshRenderSection>& Sections = RenderData->LODRenderData[Lod].RenderSections;
			for (int32 S = 0; S < Sections.Num(); ++S)
			{
				const int32 MatIndex = Sections[S].MaterialIndex;
				const bool bHide = Mats.IsValidIndex(MatIndex) && RigData->HiddenMaterialSlots.Contains(Mats[MatIndex].MaterialSlotName);
				Arms->ShowMaterialSection(MatIndex, S, !bHide, Lod);
			}
		}
	}

	const FReferenceSkeleton& Ref = RigData->ArmsMesh->GetRefSkeleton();
	const int32 Num = Ref.GetNum();
	RefLocal = Ref.GetRefBonePose();
	Parents.SetNum(Num);
	for (int32 B = 0; B < Num; ++B)
	{
		Parents[B] = Ref.GetParentIndex(B);
	}
	auto Collect = [&Ref](const TArray<FName>& Names, TArray<int32>& Out)
	{
		Out.Reset();
		for (const FName& Name : Names)
		{
			const int32 B = Ref.FindBoneIndex(Name);
			if (B != INDEX_NONE)
			{
				Out.Add(B);
			}
		}
	};
	Collect(RigData->HiddenBones, HiddenBones);
	Collect(RigData->CollapseBones, CollapseBones);
	Collect(RigData->KeepBones, KeepBones);

	// Grip pose of the fingers (and the elbow bend sign) from the grip animation.
	TArray<FTransform> GripLocal = RefLocal;
	if (UAnimSequence* Anim = RigData->GripPoseAnim)
	{
		// Full pose evaluation: bones without a track keep the reference pose (a single-bone read returns identity
		// for them, which straightened every finger).
		FMemMark Mark(FMemStack::Get());
		TArray<FBoneIndexType> Required;
		Required.SetNum(Num);
		for (int32 B = 0; B < Num; ++B)
		{
			Required[B] = static_cast<FBoneIndexType>(B);
		}
		FBoneContainer Bones(Required, UE::Anim::FCurveFilterSettings(), *RigData->ArmsMesh);
		FCompactPose Pose;
		Pose.SetBoneContainer(&Bones);
		FBlendedCurve Curve;
		Curve.InitFrom(Bones);
		UE::Anim::FStackAttributeContainer Attributes;
		FAnimationPoseData PoseData(Pose, Curve, Attributes);
		Pose.ResetToRefPose();
		// Raw data in the editor: the compressed data of an asset is not always ready when PIE starts (identity pose).
		Anim->GetBonePose(PoseData, FAnimExtractContext(static_cast<double>(RigData->GripPoseTime)), WITH_EDITOR != 0);
		for (int32 B = 0; B < Num; ++B)
		{
			const FCompactPoseBoneIndex CI = Bones.MakeCompactPoseIndex(FMeshPoseBoneIndex(B));
			if (CI != INDEX_NONE)
			{
				GripLocal[B] = Pose[CI];
			}
		}
	}

	InitArm(Right, RigData->RightUpperArm, RigData->RightLowerArm, RigData->RightHand, TEXT("_r"), GripLocal);
	InitArm(Left, RigData->LeftUpperArm, RigData->LeftLowerArm, RigData->LeftHand, TEXT("_l"), GripLocal);
	if (RigData->bLeftFingersFromRight)
	{
		// Paragon left/right bones are point-mirrored, so a mirrored finger motion has the same local delta rotation.
		for (FFinger& F : Left.Fingers)
		{
			FString Name = Ref.GetBoneName(F.Bone).ToString();
			Name.LeftChopInline(2);
			if (Name.StartsWith(TEXT("index")))
			{
				Name = TEXT("middle") + Name.RightChop(5);
			}
			const int32 RightBone = Ref.FindBoneIndex(FName(*(Name + TEXT("_r"))));
			for (const FFinger& RF : Right.Fingers)
			{
				if (RF.Bone == RightBone)
				{
					F.Axis = RF.Axis;
					F.Angle = RF.Angle;
				}
			}
		}
	}
	for (FFinger& F : Right.Fingers)
	{
		F.FistAxis = F.Axis;
		F.FistAngle = F.Angle;
		const FString Name = Ref.GetBoneName(F.Bone).ToString();
		if (!Name.StartsWith(TEXT("index"))) { continue; }
		const int32 Middle = Ref.FindBoneIndex(FName(*(TEXT("middle") + Name.RightChop(5))));
		for (const FFinger& M : Right.Fingers)
		{
			if (M.Bone == Middle) { F.FistAxis = M.Axis; F.FistAngle = M.Angle; }
		}
	}
	// The left hand of the rifle grip lies open under the barrel. Its bones are the right ones turned inside out, so the same turns close it.
	for (FFinger& F : Left.Fingers)
	{
		F.FistAxis = F.Axis;
		F.FistAngle = F.Angle;
		const int32 Other = Ref.FindBoneIndex(FName(*(Ref.GetBoneName(F.Bone).ToString().LeftChop(2) + TEXT("_r"))));
		for (const FFinger& M : Right.Fingers)
		{
			if (M.Bone == Other) { F.FistAxis = M.FistAxis; F.FistAngle = M.FistAngle; }
		}
	}
	bReady = Right.Hand != INDEX_NONE && Left.Hand != INDEX_NONE;
	HandProps.Reset();
	HandPropLocal.Reset();
	if (bReady)
	{
		TSet<int32> FingerBones;
		for (const FFinger& F : Right.Fingers) { FingerBones.Add(F.Bone); }
		for (const FFinger& F : Left.Fingers) { FingerBones.Add(F.Bone); }
		for (int32 B = 0; B < Num; ++B)
		{
			if (FingerBones.Contains(B))
			{
				continue;
			}
			for (int32 P = Parents[B]; P != INDEX_NONE; P = Parents[P])
			{
				if (P == Right.Hand || P == Left.Hand)
				{
					HandProps.Add(B);
					HandPropLocal.Add(GripLocal[B]);
					break;
				}
			}
		}
	}
	{
		auto Avg = [](const FArm& A)
		{
			float Sum = 0.f;
			for (const FFinger& F : A.Fingers)
			{
				Sum += FMath::Abs(FMath::RadiansToDegrees(F.Angle));
			}
			return A.Fingers.Num() > 0 ? Sum / A.Fingers.Num() : 0.f;
		};
		UE_LOG(LogAegisGameplay, Log, TEXT("FP rig fingers: R %d (%.0f deg) L %d (%.0f deg), bend sign R %.0f L %.0f"), Right.Fingers.Num(), Avg(Right), Left.Fingers.Num(), Avg(Left), Right.Sign, Left.Sign);
	}

	if (RigData->BladeMesh)
	{
		if (!Blade)
		{
			Blade = NewObject<UStaticMeshComponent>(GetOwner(), TEXT("FPWristBlade"));
			Blade->RegisterComponent();
			Blade->SetCollisionEnabled(ECollisionEnabled::NoCollision);
			Blade->SetCastShadow(false);
			Blade->SetReceivesDecals(false);
			Blade->SetFirstPersonPrimitiveType(EFirstPersonPrimitiveType::FirstPerson);
		}
		Blade->SetStaticMesh(RigData->BladeMesh);
		if (RigData->BladeMaterial)
		{
			Blade->SetMaterial(0, RigData->BladeMaterial);
		}
		Blade->AttachToComponent(Arms, FAttachmentTransformRules::SnapToTargetNotIncludingScale, RigData->BladeBone);
		Blade->SetVisibility(false);
	}
	if (RigData->BladeHousingMesh)
	{
		if (!BladeHousing)
		{
			BladeHousing = NewObject<UStaticMeshComponent>(GetOwner(), TEXT("FPWristBladeHousing"));
			BladeHousing->RegisterComponent();
			BladeHousing->SetCollisionEnabled(ECollisionEnabled::NoCollision);
			BladeHousing->SetCastShadow(false);
			BladeHousing->SetReceivesDecals(false);
			BladeHousing->SetFirstPersonPrimitiveType(EFirstPersonPrimitiveType::FirstPerson);
		}
		BladeHousing->SetStaticMesh(RigData->BladeHousingMesh);
		BladeHousing->AttachToComponent(Arms, FAttachmentTransformRules::SnapToTargetNotIncludingScale, RigData->BladeBone);
		BladeHousing->SetRelativeTransform(RigData->BladeTransform);
	}
	MakeArmPieces();
	UE_LOG(LogAegisGameplay, Log, TEXT("FP rig %s: %d bones, arms %s (L %.1f/%.1f)"), bReady ? TEXT("ready") : TEXT("FAILED"), Num, *RigData->ArmsMesh->GetName(), Right.L1, Right.L2);
}

void UAegisFPRigComponent::InitArm(FArm& Arm, FName Upper, FName Lower, FName Hand, const TCHAR* Side, const TArray<FTransform>& GripLocal)
{
	const FReferenceSkeleton& Ref = RigData->ArmsMesh->GetRefSkeleton();
	Arm = FArm();
	Arm.Upper = Ref.FindBoneIndex(Upper);
	Arm.Lower = Ref.FindBoneIndex(Lower);
	Arm.Hand = Ref.FindBoneIndex(Hand);
	if (Arm.Upper == INDEX_NONE || Arm.Lower == INDEX_NONE || Arm.Hand == INDEX_NONE)
	{
		Arm.Hand = INDEX_NONE;
		return;
	}
	Arm.L1 = RefLocal[Arm.Lower].GetLocation().Size();
	Arm.L2 = RefLocal[Arm.Hand].GetLocation().Size();
	// Elbow bend sign: in the grip pose the forearm turns about its local Z (Paragon skeletons) one way.
	const FQuat Delta = RefLocal[Arm.Lower].GetRotation().Inverse() * GripLocal[Arm.Lower].GetRotation();
	FVector Axis;
	float Angle;
	Delta.ToAxisAndAngle(Axis, Angle);
	Arm.Sign = (Axis.Z * Angle) >= 0.f ? 1.f : -1.f;

	// Grip-pose elbow seen from the hand.
	auto GripCS = [&](int32 Bone)
	{
		FTransform T = GripLocal[Bone];
		for (int32 P = Parents[Bone]; P != INDEX_NONE; P = Parents[P])
		{
			T = T * GripLocal[P];
		}
		return T;
	};
	const FTransform UpperG = GripCS(Arm.Upper), LowerG = GripCS(Arm.Lower), HandG = GripCS(Arm.Hand);
	// Bend sign from the grip pose's geometry: the hinge (upper x lower direction) against the forearm's local Z.
	{
		const FVector GU = (LowerG.GetLocation() - UpperG.GetLocation()).GetSafeNormal();
		const FVector GL = (HandG.GetLocation() - LowerG.GetLocation()).GetSafeNormal();
		const FVector GHinge = FVector::CrossProduct(GU, GL);
		if (GHinge.SizeSquared() > 1e-4f)
		{
			Arm.Sign = FVector::DotProduct(GHinge, LowerG.GetRotation().RotateVector(FVector::UpVector)) >= 0.f ? 1.f : -1.f;
		}
	}
	const FVector Line = (HandG.GetLocation() - UpperG.GetLocation()).GetSafeNormal();
	FVector ElbowOut = LowerG.GetLocation() - UpperG.GetLocation();
	ElbowOut -= Line * FVector::DotProduct(ElbowOut, Line);
	Arm.PoleInHand = HandG.GetRotation().UnrotateVector(ElbowOut.GetSafeNormal());

	const FString SideStr(Side);
	for (int32 B = 0; B < Ref.GetNum(); ++B)
	{
		const FString Name = Ref.GetBoneName(B).ToString();
		if (!Name.EndsWith(SideStr))
		{
			continue;
		}
		if (Name.StartsWith(TEXT("lowerarm_twist")) && Parents[B] == Arm.Lower)
		{
			Arm.TwistBones.Add(B);
		}
		const bool bFinger = Name.StartsWith(TEXT("index")) || Name.StartsWith(TEXT("middle")) || Name.StartsWith(TEXT("ring")) || Name.StartsWith(TEXT("pinky")) || Name.StartsWith(TEXT("thumb"));
		if (bFinger)
		{
			FFinger F;
			F.Bone = B;
			F.Ref = RefLocal[B].GetRotation();
			F.Thumb = Name.StartsWith(TEXT("thumb_0")) ? FCString::Atoi(*Name.Mid(7, 1)) - 1 : -1;
			(F.Ref.Inverse() * GripLocal[B].GetRotation()).ToAxisAndAngle(F.Axis, F.Angle);
			if (F.Angle > PI)
			{
				F.Angle -= 2.f * PI;
			}
			Arm.Fingers.Add(F);
		}
	}
}

void UAegisFPRigComponent::NotifyDash()
{
	if (RigData)
	{
		CutInspect();
		SpringVel += FVector(-RigData->DashKick, 0.f, 0.f);
	}
}

bool UAegisFPRigComponent::PlayMove(const FAegisFPMove& InMove, AActor* Target, float ReachExtra)
{
	if (!bReady)
	{
		return false;
	}
	BlendLoc = MoveWeaponLoc;
	BlendRot = MoveWeaponRot;
	Move = InMove;
	bWeaponMove = false;
	bTrackLook = Target != nullptr;
	bMoveActive = true;
	MoveTime = 0.f;
	NextEvent = 0;
	MoveTarget = Target;
	MoveReach = ReachExtra;
	bFollowing = false;
	FollowYaw = GetOwner()->GetActorRotation().Yaw;
	if (Target)
	{
		FollowYaw = (Target->GetActorLocation() - GetOwner()->GetActorLocation()).GetSafeNormal2D().Rotation().Yaw;
	}
	Move.Events.Sort([](const FAegisFPEventKey& A, const FAegisFPEventKey& B) { return A.Time < B.Time; });
	return true;
}

bool UAegisFPRigComponent::PlayWeaponMove(const FAegisFPMove& InMove)
{
	if (InMove.Weapon.Num() == 0 || !PlayMove(InMove, nullptr)) { return false; }
	bWeaponMove = true;
	return true;
}

bool UAegisFPRigComponent::PlayInspect()
{
	const AAegisWeaponBase* Weapon = GetWeapon();
	const UAegisWeaponData* WData = Weapon ? Weapon->GetWeaponData() : nullptr;
	if (!bReady || !WData || WData->InspectMove.Weapon.Num() == 0 || bMoveActive || Weapon->IsReloading() || Weapon->IsAiming() || IsInspecting()) { return false; }
	bInspect = true;
	bInspectCut = false;
	EquipClock = 0.f;
	EquipWeight = 1.f;
	NextEquipEvent = 0;
	EquipShots = Weapon->GetShotsFired();
	return true;
}

// Focus blur while a weapon is looked over: sharp at the weapon, the world behind it soft.
void UAegisFPRigComponent::UpdateFocus(float DeltaTime)
{
	const bool bWant = IsInspecting() && EquipWeight >= 1.f && GetWeapon() && EquipClock < GetWeapon()->GetWeaponData()->InspectMove.Duration - 0.45f;
	if (!bWant && FocusAlpha <= 0.f) { return; }
	FocusAlpha = FMath::FInterpConstantTo(FocusAlpha, bWant ? 1.f : 0.f, DeltaTime, bWant ? 2.6f : 4.f);
	FPostProcessSettings& PP = Camera->PostProcessSettings;
	const bool bOn = FocusAlpha > 0.f;
	PP.bOverride_DepthOfFieldFocalDistance = bOn;
	PP.bOverride_DepthOfFieldFstop = bOn;
	PP.bOverride_VignetteIntensity = bOn;
	if (!bOn) { return; }
	const float A = FMath::SmoothStep(0.f, 1.f, FocusAlpha);
	PP.DepthOfFieldFocalDistance = RigData->InspectFocus;
	PP.DepthOfFieldFstop = RigData->InspectFstop * FMath::Pow(24.f, 1.f - A);
	PP.VignetteIntensity = FMath::Lerp(0.4f, 0.85f, A);
}

void UAegisFPRigComponent::StopMove()
{
	ThrowPiece();
	bMoveActive = false;
	MoveTarget.Reset();
}

void UAegisFPRigComponent::TickComponent(float DeltaTime, ELevelTick TickType, FActorComponentTickFunction* ThisTickFunction)
{
	Super::TickComponent(DeltaTime, TickType, ThisTickFunction);
	if (!bReady || !Arms || !Camera)
	{
		return;
	}
	// The owner runs in real time during Chrono (CustomTimeDilation), DeltaTime is already its own time.
	UpdateMove(DeltaTime);
	UpdateMotion(DeltaTime);
	UpdateViewFov(DeltaTime);
	UpdateFocus(DeltaTime);
	UpdateArms();
	if (AAegisWeaponBase* Weapon = GetWeapon())
	{
		FTransform Cam = Camera->GetComponentTransform();
		Cam.SetScale3D(FVector::OneVector);
		Weapon->UpdateParts(DeltaTime, PartSlide, MagazineState, MagazineFall, HandCamL * Cam, PartHeat);
	}
	UpdateLeg();
	UpdateHeldPiece(DeltaTime);
}

void UAegisFPRigComponent::HoldPiece(AAegisGib* Gib, FName Bone)
{
	ThrowPiece();
	if (!Gib || !Gib->GetPiece() || !Camera) { return; }
	HeldPiece = Gib;
	HeldTime = 0.f;
	NextDrip = 0.f;
	UStaticMeshComponent* Piece = Gib->GetPiece();
	Piece->SetSimulatePhysics(false);
	Piece->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	// Same draw space as the arms: it stays in the hand and never sinks into a wall.
	Piece->SetFirstPersonPrimitiveType(EFirstPersonPrimitiveType::FirstPerson);
	HeldRotInCamera = Camera->GetComponentQuat().Inverse() * Piece->GetComponentQuat();
	HeldRotShown = HeldRotInCamera;
	const AAegisEnemyBase* Enemy = Cast<AAegisEnemyBase>(MoveTarget.Get());
	const USkeletalMeshComponent* Mesh = Enemy ? Enemy->GetMesh() : nullptr;
	const USkeletalMesh* Asset = Mesh ? Mesh->GetSkeletalMeshAsset() : nullptr;
	const int32 Index = Asset ? Asset->GetRefSkeleton().FindBoneIndex(Bone) : INDEX_NONE;
	if (Bone == TEXT("head") && Index != INDEX_NONE && Enemy->GetEnemyData())
	{
		// The rotation it would have on an upright body that looks straight at the camera.
		FQuat Ref = FQuat::Identity;
		for (int32 i = Index; i != INDEX_NONE; i = Asset->GetRefSkeleton().GetParentIndex(i)) { Ref = Asset->GetRefSkeleton().GetRefBonePose()[i].GetRotation() * Ref; }
		// Some models (Tripo) stand 90 degrees turned in their reference pose compared to the animations.
		const FQuat Posed = Mesh->GetComponentQuat().Inverse() * Mesh->GetBoneQuaternion(Bone);
		const float Turn = FMath::GridSnap((Posed * Ref.Inverse()).Rotator().Yaw, 90.0);
		const FQuat PieceInBone = Mesh->GetBoneQuaternion(Bone).Inverse() * Piece->GetComponentQuat();
		HeldRotShown = FRotator(6.f, 168.f, -7.f).Quaternion() * FRotator(0.f, Enemy->GetEnemyData()->MeshYaw + Turn, 0.f).Quaternion() * Ref * PieceInBone;
	}
	Gib->SetLifeSpan(20.f);
}

void UAegisFPRigComponent::ThrowPiece()
{
	AAegisGib* Gib = HeldPiece.Get();
	HeldPiece.Reset();
	if (!Gib || !Gib->GetPiece() || !Camera) { return; }
	UStaticMeshComponent* Piece = Gib->GetPiece();
	Piece->SetFirstPersonPrimitiveType(EFirstPersonPrimitiveType::None);
	Piece->SetCollisionEnabled(ECollisionEnabled::QueryAndPhysics);
	Piece->SetSimulatePhysics(true);
	const FQuat C = Camera->GetComponentQuat();
	Piece->SetPhysicsLinearVelocity(C.RotateVector(FVector(260.f, -330.f, 90.f)));
	Piece->SetPhysicsAngularVelocityInDegrees(C.RotateVector(FVector(-420.f, 160.f, 240.f)));
}

void UAegisFPRigComponent::TrackTarget(float DeltaTime)
{
	// A staggered body is bent over and the hands pull it around: look at it, not at the horizon behind it.
	const AAegisEnemyBase* Enemy = Cast<AAegisEnemyBase>(MoveTarget.Get());
	AAegisPlayerCharacter* P = Cast<AAegisPlayerCharacter>(GetOwner());
	if (!bTrackLook || !Enemy || !P || !P->IsInGloryKill() || !Camera || !Enemy->GetMesh()) { return; }
	const FName LookBone = bFollowing ? Move.FollowBone : Move.TargetBone;
	if (Enemy->GetMesh()->GetBoneIndex(LookBone) == INDEX_NONE) { return; }
	if (Enemy->IsDead() || HeldPiece.IsValid()) { bTrackLook = false; return; }
	const FVector To = Enemy->GetMesh()->GetBoneLocation(LookBone) - Camera->GetComponentLocation();
	const float Flat = FMath::Max(35.f, static_cast<float>(To.Size2D()));
	const float Angle = FMath::RadiansToDegrees(FMath::Atan2(static_cast<float>(To.Z), Flat));
	P->SetExecutionLookPitch(FMath::Clamp(Angle + FMath::Clamp(Move.LookPitch, -14.f, 0.f), bFollowing ? -76.f : -58.f, 18.f), DeltaTime);
	if (bFollowing && To.Size2D() > 20.f) { P->SetExecutionLookYaw(static_cast<float>(To.Rotation().Yaw), DeltaTime); }
}

void UAegisFPRigComponent::UpdateFollow(float DeltaTime)
{
	const float W = Move.Follow.Num() > 0 ? FMath::Clamp(ScalarAt(Move.Follow, MoveTime), 0.f, 1.f) : 0.f;
	AAegisPlayerCharacter* P = Cast<AAegisPlayerCharacter>(GetOwner());
	const AAegisEnemyBase* Enemy = Cast<AAegisEnemyBase>(MoveTarget.Get());
	if (W <= 0.f || !P || !P->IsExecutionLungeOver()) { return; }
	const FVector Now = P->GetActorLocation();
	const bool bLive = Enemy && !Enemy->IsDead() && Enemy->GetMesh() && Enemy->GetMesh()->GetBoneIndex(Move.FollowBone) != INDEX_NONE;
	if (!bFollowing && !bLive) { return; }
	if (bLive)
	{
		// Once it is a corpse the player keeps its place instead of running after the ragdoll.
		const FVector Bone = Enemy->GetMesh()->GetBoneLocation(Move.FollowBone);
		const FVector Want = FVector(Bone.X, Bone.Y, Now.Z) - FRotator(0.f, FollowYaw, 0.f).Vector() * Move.FollowDistance;
		if (!bFollowing) { bFollowing = true; FollowFrom = Now; FollowTo = Want; }
		FollowTo = FMath::VInterpTo(FollowTo, Want, DeltaTime, 14.f);
		FollowTo.Z = Now.Z;
	}
	FVector To = FMath::Lerp(FollowFrom, FollowTo, W);
	To.Z = Now.Z;
	FHitResult Hit;
	P->SetActorLocation(To, true, &Hit, ETeleportType::TeleportPhysics);
	if (Hit.bBlockingHit && !Hit.bStartPenetrating)
	{
		// Along a wall or over a small edge instead of stopping dead.
		const FVector Rest = FVector::VectorPlaneProject(To - P->GetActorLocation(), Hit.ImpactNormal);
		P->SetActorLocation(P->GetActorLocation() + FVector(Rest.X, Rest.Y, 0.f), true, nullptr, ETeleportType::TeleportPhysics);
	}
}

void UAegisFPRigComponent::UpdateLeg()
{
	const bool bShow = bMoveActive && RigData && RigData->ThighMesh && RigData->ShinMesh && Move.Foot.Num() > 1
		&& MoveTime >= Move.Foot[0].Time && MoveTime <= Move.Foot.Last().Time;
	if (bShow && !Thigh)
	{
		auto Make = [this](const TCHAR* Name, UStaticMesh* Mesh)
		{
			UStaticMeshComponent* C = NewObject<UStaticMeshComponent>(GetOwner(), Name);
			C->SetUsingAbsoluteLocation(true);
			C->SetUsingAbsoluteRotation(true);
			C->SetUsingAbsoluteScale(true);
			C->SetupAttachment(GetOwner()->GetRootComponent());
			C->RegisterComponent();
			C->SetStaticMesh(Mesh);
			C->SetCollisionEnabled(ECollisionEnabled::NoCollision);
			C->SetReceivesDecals(false);
			C->SetCanEverAffectNavigation(false);
			return C;
		};
		Thigh = Make(TEXT("FPThigh"), RigData->ThighMesh);
		Shin = Make(TEXT("FPShin"), RigData->ShinMesh);
	}
	if (!Thigh || !Shin) { return; }
	Thigh->SetVisibility(bShow);
	Shin->SetVisibility(bShow);
	const ACharacter* Me = Cast<ACharacter>(GetOwner());
	if (!bShow || !Me) { return; }

	// A frame on the floor under the eye, turned like the body (the view may look straight down).
	const FQuat Flat = FRotator(0.f, Camera->GetComponentRotation().Yaw, 0.f).Quaternion();
	FVector Floor = Camera->GetComponentLocation();
	Floor.Z = Me->GetActorLocation().Z - Me->GetCapsuleComponent()->GetScaledCapsuleHalfHeight();
	const FTransform Ground(Flat, Floor);
	const ACharacter* Char = Cast<ACharacter>(MoveTarget.Get());
	const USkeletalMeshComponent* Body = Char ? Char->GetMesh() : nullptr;
	auto Sole = [&](const FAegisFPHandKey& K) -> FVector
	{
		const FName Bone = K.Bone.IsNone() ? Move.TargetBone : K.Bone;
		if (K.Space == EAegisFPSpace::Target && Body && Body->GetBoneIndex(Bone) != INDEX_NONE)
		{
			return Body->GetBoneLocation(Bone) + Flat.RotateVector(K.Location);
		}
		return Ground.TransformPosition(K.Location);
	};
	int32 A = 0;
	while (A + 2 < Move.Foot.Num() && Move.Foot[A + 1].Time <= MoveTime) { ++A; }
	const FAegisFPHandKey& K0 = Move.Foot[A];
	const FAegisFPHandKey& K1 = Move.Foot[A + 1];
	const float U = FMath::Clamp((MoveTime - K0.Time) / FMath::Max(1e-4f, K1.Time - K0.Time), 0.f, 1.f);
	// Down onto something: faster and faster until it hits (a smooth stop would look like a careful step).
	const float S = K1.Curl > 1.5f ? U * U * U : FMath::SmoothStep(0.f, 1.f, U);
	const FVector At = FMath::Lerp(Sole(K0), Sole(K1), S);

	const float L1 = RigData->ThighLength, L2 = RigData->ShinLength;
	const FVector Ankle = At + Flat.RotateVector(RigData->AnkleFromSole);
	FVector Hip = Ground.TransformPosition(RigData->Hip);
	FVector Dir = Ankle - Hip;
	float Dist = static_cast<float>(Dir.Size());
	Dir = Dist > 1.f ? Dir / Dist : FVector::DownVector;
	const float Reach = (L1 + L2) * 0.985f;
	if (Dist > Reach) { Hip = Ankle - Dir * Reach; Dist = Reach; }   // the hip goes with a long kick
	Dist = FMath::Max(Dist, FMath::Abs(L1 - L2) + 4.f);
	const float Along = (L1 * L1 - L2 * L2 + Dist * Dist) / (2.f * Dist);
	const float Out = FMath::Sqrt(FMath::Max(0.f, L1 * L1 - Along * Along));
	const FVector Front = Flat.RotateVector(FVector(1.f, 0.12f, 0.25f));
	const FVector Pole = (Front - Dir * FVector::DotProduct(Front, Dir)).GetSafeNormal();
	const FVector Knee = Hip + Dir * Along + Pole * Out;
	const FVector ThighDir = (Knee - Hip).GetSafeNormal(), ShinDir = (Ankle - Knee).GetSafeNormal();
	Thigh->SetWorldLocationAndRotation(Hip, FRotationMatrix::MakeFromXZ(ThighDir, Pole).ToQuat());
	Shin->SetWorldLocationAndRotation(Knee, FRotationMatrix::MakeFromXZ(ShinDir, Flat.RotateVector(FVector(1.f, 0.f, 0.35f))).ToQuat());
}

void UAegisFPRigComponent::UpdateHeldPiece(float DeltaTime)
{
	AAegisGib* Gib = HeldPiece.Get();
	if (!Gib || !Camera) { return; }
	HeldTime += DeltaTime;
	UStaticMeshComponent* Piece = Gib->GetPiece();
	const FTransform Cam(Camera->GetComponentQuat(), Camera->GetComponentLocation());
	// It swings a little under the fist.
	const float Swing = 14.f * FMath::Exp(-2.2f * HeldTime) * FMath::Sin(HeldTime * 13.f);
	const FQuat Rot = Cam.GetRotation() * FRotator(Swing * 0.6f, 0.f, Swing).Quaternion()
		* FQuat::Slerp(HeldRotInCamera, HeldRotShown, FMath::SmoothStep(0.f, 0.14f, HeldTime));
	const FVector Centre = Cam.TransformPosition(HandCamL.GetLocation() + Move.HoldOffset);
	const FVector LocalCentre = Piece->GetStaticMesh() ? Piece->GetStaticMesh()->GetBounds().Origin * Piece->GetComponentScale() : FVector::ZeroVector;
	Piece->SetWorldLocationAndRotation(Centre - Rot.RotateVector(LocalCentre), Rot, false, nullptr, ETeleportType::TeleportPhysics);
	NextDrip -= DeltaTime;
	if (NextDrip <= 0.f)
	{
		NextDrip = 0.07f;
		if (const AAegisEnemyBase* E = Cast<AAegisEnemyBase>(MoveTarget.Get())) { E->SpawnWoundFX(Centre - FVector(0.f, 0.f, 12.f), FVector::DownVector, 0.35f); }
	}
}

void UAegisFPRigComponent::UpdateMove(float DeltaTime)
{
	MoveWeaponLoc = FVector::ZeroVector;
	MoveWeaponRot = FRotator::ZeroRotator;
	MoveHide = 0.f;
	FTransform CamMove = FTransform::Identity;

	// Reload: the weapon's own timer drives the reload move (no events, hands only).
	AAegisWeaponBase* Weapon = GetWeapon();
	const UAegisWeaponData* WData = Weapon ? Weapon->GetWeaponData() : nullptr;
	bReloadPlaying = !bMoveActive && Weapon && Weapon->IsReloading();
	const FAegisFPMove* Playing = nullptr;
	float T = 0.f;
	float Weight = 1.f;
	PartSlide = 0.f;
	PartHeat = 0.f;
	MagazineState = 0;
	if (!bReloadPlaying) { NextReloadEvent = 0; }
	const FAegisFPMove* Soft = WData ? (bInspect ? &WData->InspectMove : &WData->EquipMove) : nullptr;
	if (EquipClock >= 0.f)
	{
		// The draw move: shooting, aiming, reloading or another move cuts it short (it fades instead of snapping).
		if (!WData || bMoveActive || bReloadPlaying) { EquipClock = -1.f; }
		else
		{
			EquipClock += DeltaTime;
			if (Weapon->GetShotsFired() != EquipShots || Weapon->IsAiming() || (bInspect && bInspectCut)) { EquipWeight = FMath::Max(0.f, EquipWeight - DeltaTime / (bInspect ? 0.16f : 0.08f)); }
			const TArray<FAegisFPEventKey>& Keys = Soft->Events;
			while (NextEquipEvent < Keys.Num() && Keys[NextEquipEvent].Time <= EquipClock)
			{
				if (USoundBase* Sound = Keys[NextEquipEvent++].Sound; Sound && EquipWeight >= 1.f) { UGameplayStatics::PlaySound2D(this, Sound); }
			}
			if (EquipClock >= Soft->Duration || EquipWeight <= 0.f) { EquipClock = -1.f; }
		}
	}
	if (bMoveActive)
	{
		MoveTime += DeltaTime;
		Playing = &Move;
		T = MoveTime;
		while (NextEvent < Move.Events.Num() && Move.Events[NextEvent].Time <= MoveTime)
		{
			const FAegisFPEventKey& E = Move.Events[NextEvent++];
			++EventsFired;
			if (E.Sound)
			{
				UGameplayStatics::PlaySound2D(this, E.Sound);
			}
			OnMoveEvent.Broadcast(E.Event, E.Bone.IsNone() ? Move.TargetBone : E.Bone, E.Strength, MoveTarget.Get());
		}
	}
	else if (bReloadPlaying && RigData)
	{
		Playing = (WData && WData->ReloadMove.Weapon.Num() > 0) ? &WData->ReloadMove : (WData && WData->bPistolGrip) ? &RigData->PistolReloadMove : &RigData->ReloadMove;
		T = Weapon->GetReloadProgress() * Playing->Duration;
		while (NextReloadEvent < Playing->Events.Num() && Playing->Events[NextReloadEvent].Time <= T)
		{
			if (USoundBase* Sound = Playing->Events[NextReloadEvent++].Sound) { UGameplayStatics::PlaySound2D(this, Sound); ++EventsFired; }
		}
		const FVector& Mag = Playing->MagazineTimes;
		if (Mag.Z > 0.f)
		{
			MagazineState = T < Mag.X || T >= Mag.Z ? 0 : (T >= Mag.Y ? 2 : 1);
			MagazineFall = (T - Mag.X) / Playing->Duration * WData->ReloadTime;
			if (MagazineState == 1 && MagazineFall > 0.4f) { MagazineState = 3; }
		}
	}
	else if (EquipClock >= 0.f)
	{
		Playing = Soft;
		T = EquipClock;
		Weight = EquipWeight;
	}

	if (Playing)
	{
		float Hide = 0.f;
		const FTransform W = PoseAt(Playing->Weapon, T, Hide, Playing->bFlow);
		MoveWeaponLoc = W.GetLocation();
		MoveWeaponRot = W.Rotator();
		MoveHide = Hide;
		float Unused;
		CamMove = PoseAt(Playing->Camera, T, Unused, Playing->bFlow);
		PartSlide = ScalarAt(Playing->Slide, T) * Weight;
		PartHeat = ScalarAt(Playing->Heat, T) * Weight;
		if (Weight < 1.f)
		{
			MoveWeaponLoc *= Weight;
			MoveWeaponRot = FQuat::Slerp(FQuat::Identity, MoveWeaponRot.Quaternion(), Weight).Rotator();
			CamMove = FTransform(FQuat::Slerp(FQuat::Identity, CamMove.GetRotation(), Weight), CamMove.GetLocation() * Weight);
		}
		if (bMoveActive && Playing->BlendIn > 0.f && MoveTime < Playing->BlendIn)
		{
			const float B = FMath::SmoothStep(0.f, 1.f, MoveTime / Playing->BlendIn);
			MoveWeaponLoc = FMath::Lerp(BlendLoc, MoveWeaponLoc, B);
			MoveWeaponRot = FQuat::Slerp(BlendRot.Quaternion(), MoveWeaponRot.Quaternion(), B).Rotator();
		}
		if (bMoveActive && Move.Body.Num() > 0)
		{
			// Before the hands: their target keys follow the body that is being pulled around.
			if (AAegisEnemyBase* Enemy = Cast<AAegisEnemyBase>(MoveTarget.Get()))
			{
				const FTransform B = PoseAt(Move.Body, T, Unused, Move.bFlow);
				Enemy->SetExecutionBody(GetOwner()->GetActorLocation(), B.GetLocation(), B.Rotator());
			}
		}
		if (bMoveActive) { UpdateFollow(DeltaTime); TrackTarget(DeltaTime); }
		BladeOut = ScalarAt(Playing->Blade, T);
	}
	else
	{
		BladeOut = FMath::FInterpTo(BladeOut, 0.f, DeltaTime, 12.f);
	}
	if (bMoveActive && MoveTime >= Move.Duration)
	{
		StopMove();
	}

	// Hands (camera space) - from the move keys, else the weapon grips (set after the weapon is placed, in UpdateArms).
	CurlR = CurlL = 1.f;
	if (WData && WData->bOneHanded) { CurlL = WData->LeftHandCurl; CurlR = WData->RightHandCurl; }
	if (WData && WData->bTwoHandedHilt) { CurlL = CurlR = WData->RightHandCurl; }
	HandMove = Playing;
	HandTime = T;
	HandWeight = Weight;
	HandPush = 0.f;
	// A body that needs more room than the move was keyed for: the hands and weapon reach further forward (eased in/out).
	if (bMoveActive && Playing == &Move && MoveReach != 0.f)
	{
		HandPush = MoveReach * FMath::Clamp(T / 0.12f, 0.f, 1.f) * FMath::Clamp((Move.Duration - T) / 0.18f, 0.f, 1.f);
		MoveWeaponLoc.X += HandPush;
	}

	CameraLoc = CamMove.GetLocation();
	CameraRot = CamMove.Rotator();

	if (Blade && RigData)
	{
		const bool bShow = BladeOut > 0.02f;
		if (Blade->IsVisible() != bShow)
		{
			Blade->SetVisibility(bShow);
			if (bShow && RigData->BladeOutSound)
			{
				UGameplayStatics::PlaySound2D(this, RigData->BladeOutSound);
			}
		}
		FTransform BT = RigData->BladeTransform;
		if (RigData->BladeTravel > 0.f)
		{
			// Slides out of the housing along its own X.
			BT.SetLocation(BT.GetLocation() + BT.GetRotation().RotateVector(FVector(-(1.f - BladeOut) * RigData->BladeTravel, 0.f, 0.f)));
		}
		else
		{
			BT.SetScale3D(BT.GetScale3D() * FVector(FMath::Max(0.01f, BladeOut), 1.f, 1.f));
		}
		Blade->SetRelativeTransform(BT);
	}
}

void UAegisFPRigComponent::EvalHands()
{
	const FAegisFPMove* M = HandMove;
	bHandFromMoveR = M && M->RightHand.Num() > 0;
	bHandFromMoveL = M && M->LeftHand.Num() > 0;
	if (bHandFromMoveR) { HandCamR = EvalHand(M->RightHand, HandTime, true, CurlR); }
	if (bHandFromMoveL) { HandCamL = EvalHand(M->LeftHand, HandTime, false, CurlL); }
	if (HandWeight < 1.f)
	{
		auto Ease = [this](FTransform& Hand, bool bRight)
		{
			const FTransform Grip = GripInCamera(bRight, false);
			Hand = FTransform(FQuat::Slerp(Grip.GetRotation(), Hand.GetRotation(), HandWeight), FMath::Lerp(Grip.GetLocation(), Hand.GetLocation(), HandWeight));
		};
		if (bHandFromMoveR) { Ease(HandCamR, true); }
		if (bHandFromMoveL) { Ease(HandCamL, false); }
	}
	if (bHandFromMoveR) { HandCamR.AddToTranslation(FVector(HandPush, 0.f, 0.f)); }
	if (bHandFromMoveL) { HandCamL.AddToTranslation(FVector(HandPush, 0.f, 0.f)); }
	HandMove = nullptr;
}

void UAegisFPRigComponent::UpdateMotion(float DeltaTime)
{
	const AAegisPlayerCharacter* Player = Cast<AAegisPlayerCharacter>(GetOwner());
	const UAegisCharacterMovementComponent* MoveComp = Player ? Player->FindComponentByClass<UAegisCharacterMovementComponent>() : nullptr;
	if (!Player || !MoveComp || !RigData || DeltaTime <= 0.f)
	{
		return;
	}
	const UAegisFPRigData& D = *RigData;
	const FRotator Control = Player->GetControlRotation();
	const FVector Vel = Player->GetVelocity();
	const FRotator Yaw(0.f, Control.Yaw, 0.f);
	const FVector LocalVel = Yaw.UnrotateVector(Vel);   // X forward, Y right
	const bool bGround = MoveComp->IsMovingOnGround();
	const bool bSliding = MoveComp->IsSliding();
	const float Speed2D = FVector(Vel.X, Vel.Y, 0.f).Size();
	const float RunSpeed = FMath::Max(100.f, MoveComp->MaxWalkSpeed);

	// --- equip raise on weapon change
	AAegisWeaponBase* Weapon = GetWeapon();
	if (Weapon != LastWeapon.Get())
	{
		if (LastWeapon.IsValid() || Weapon)
		{
			EquipAlpha = 0.f;
			SwitchAlpha = 0.f;
			if (IsPlayingWeaponMove()) { StopMove(); }
			const UAegisWeaponData* New = Weapon ? Weapon->GetWeaponData() : nullptr;
			EquipClock = New && New->EquipMove.Weapon.Num() > 0 && !bMoveActive ? 0.f : -1.f;
			bInspect = false;
			EquipWeight = 1.f;
			NextEquipEvent = 0;
			EquipShots = Weapon ? Weapon->GetShotsFired() : 0;
			if (D.EquipSound && LastWeapon.IsValid())
			{
				UGameplayStatics::PlaySound2D(this, D.EquipSound);
			}
		}
		LastWeapon = Weapon;
	}
	if (Weapon && EquipAlpha > 0.3f && !bMoveActive && Weapon->TakeInspectRequest()) { PlayInspect(); }
	EquipAlpha = FMath::Min(1.f, EquipAlpha + DeltaTime / D.EquipTime);
	const UAegisWeaponInventoryComponent* Inventory = Player->GetWeaponInventory();
	SwitchAlpha = Inventory && Inventory->IsSwitching() ? FMath::Min(1.f, SwitchAlpha + DeltaTime / D.EquipTime) : 0.f;
	const float Equip = FMath::Max(1.f - FMath::SmoothStep(0.f, 1.f, EquipAlpha), FMath::SmoothStep(0.f, 1.f, SwitchAlpha));

	// --- walk bob (two steps per cycle; figure-8: side at half frequency)
	const float BobTarget = (bGround && !bSliding) ? FMath::Clamp(Speed2D / RunSpeed, 0.f, 1.2f) : 0.f;
	BobWeight = FMath::FInterpTo(BobWeight, BobTarget, DeltaTime, D.BobBlendSpeed);
	// The step sounds and the bob share one clock: the weapon is lowest (phase = 90 degrees, 270 degrees) when a foot lands.
	if (const UAegisPlayerFootstepComponent* Steps = Player->FindComponentByClass<UAegisPlayerFootstepComponent>())
	{
		const float Wanted = static_cast<float>(FMath::Fmod(Steps->GetStepClock(), 4.0)) * PI + PI * 0.5f;
		BobPhase += FMath::FindDeltaAngleRadians(BobPhase, Wanted) * FMath::Min(1.f, DeltaTime * 25.f);   // eased: starting and landing move the clock
		BobPhase = FMath::Fmod(BobPhase + 4.f * PI, 4.f * PI);
	}
	const float S1 = FMath::Sin(BobPhase);
	const float S2 = FMath::Sin(2.f * BobPhase);
	const float Dip = 0.5f - 0.5f * FMath::Cos(2.f * BobPhase);   // one smooth dip per step (|sin| has a hard corner)
	const FVector BobLoc(D.BobLocation.X * S2 * BobWeight, D.BobLocation.Y * S1 * BobWeight, -D.BobLocation.Z * Dip * BobWeight);
	const FRotator BobRot(D.BobRotation.Pitch * S2 * BobWeight, D.BobRotation.Yaw * S1 * BobWeight, D.BobRotation.Roll * S1 * BobWeight);

	// --- look sway: the weapon lags behind the look and springs back
	if (!bHaveLastControl)
	{
		LastControl = Control;
		bHaveLastControl = true;
	}
	const FRotator LookDelta = (Control - LastControl).GetNormalized();
	LastControl = Control;
	// Look speed low-passed first: mouse deltas per frame are noisy and would shake the weapon (Karahan 21.12.2026).
	const float Filter = FMath::Min(1.f, DeltaTime * D.MotionFilterSpeed);
	FilteredLookSpeed = FilteredLookSpeed + (FRotator(LookDelta.Pitch / DeltaTime, LookDelta.Yaw / DeltaTime, 0.f) - FilteredLookSpeed) * Filter;
	const FRotator SwayTarget(
		FMath::Clamp(-FilteredLookSpeed.Pitch * D.SwayLag, -D.SwayMax, D.SwayMax),
		FMath::Clamp(-FilteredLookSpeed.Yaw * D.SwayLag, -D.SwayMax, D.SwayMax),
		FMath::Clamp(-FilteredLookSpeed.Yaw * D.SwayLag * 0.6f, -D.SwayMax, D.SwayMax));
	Sway = FMath::RInterpTo(Sway, SwayTarget, DeltaTime, D.SwaySpeed);

	// --- inertia: the weapon lags against the acceleration
	// Acceleration from the low-passed WORLD velocity, then turned into view space: turning while running no longer
	// reads as a sideways acceleration, and frame-time noise does not shake the arms (Karahan 21.12.2026).
	const FVector PrevFiltered = FilteredVelocity;
	FilteredVelocity = FilteredVelocity + (Vel - FilteredVelocity) * Filter;
	const FVector Accel = Yaw.UnrotateVector((FilteredVelocity - PrevFiltered) / DeltaTime);
	LastLocalVelocity = LocalVel;
	const FVector InertiaTarget = (-Accel * D.InertiaScale).GetClampedToMaxSize(D.InertiaMax);
	Inertia = FMath::VInterpTo(Inertia, FVector(InertiaTarget.X, InertiaTarget.Y, 0.f), DeltaTime, 10.f);
	StrafeRollNow = FMath::FInterpTo(StrafeRollNow, FMath::Clamp(LocalVel.Y / RunSpeed, -1.f, 1.f), DeltaTime, 8.f);

	// --- air: the weapon floats up when falling, dips when rising
	const float AirTarget = bGround ? 0.f : FMath::Clamp(-Vel.Z * D.AirLift, -D.AirMax, D.AirMax);
	AirOffset.Z = FMath::FInterpTo(AirOffset.Z, AirTarget, DeltaTime, 8.f);
	AirPitchNow = FMath::FInterpTo(AirPitchNow, bGround ? 0.f : FMath::Clamp(Vel.Z * D.AirPitch, -D.AirMax, D.AirMax), DeltaTime, 8.f);
	const bool bFalling = MoveComp->IsFalling();
	if (bFalling)
	{
		LastFallSpeed = FMath::Max(0.f, -Vel.Z);
		if (!bWasFalling && Vel.Z > 50.f)
		{
			SpringVel += FVector(0.f, 0.f, -D.JumpKick);   // jump: the weapon dips
		}
	}
	else if (bWasFalling)
	{
		// landing: the weapon and the camera are pushed down by the impact and spring back
		SpringVel += FVector(0.f, 0.f, -FMath::Min(LastFallSpeed * D.LandWeaponKick, D.LandKickMax) * 18.f);
		CamSpringVel -= FMath::Min(LastFallSpeed * D.LandCameraKick, D.LandKickMax) * 18.f;
	}
	bWasFalling = bFalling;

	// spring (critically damped-ish), in short steps: one long frame made it explode and left the weapon off the screen (23.12.2026)
	const float SpringTime = FMath::Min(DeltaTime, 0.5f);
	const int32 SpringSteps = FMath::Max(1, FMath::CeilToInt32(SpringTime * 90.f));
	const float Step = SpringTime / SpringSteps;
	for (int32 i = 0; i < SpringSteps; ++i)
	{
		SpringVel += (-SpringPos * D.SpringStiffness - SpringVel * D.SpringDamping) * Step;
		SpringPos = (SpringPos + SpringVel * Step).GetClampedToMaxSize(D.LandKickMax);
		CamSpringVel += (-CamSpringPos * D.SpringStiffness - CamSpringVel * D.SpringDamping) * Step;
		CamSpringPos = FMath::Clamp(CamSpringPos + CamSpringVel * Step, -D.LandKickMax, D.LandKickMax);
	}

	SlideAlpha = FMath::FInterpTo(SlideAlpha, bSliding ? 1.f : 0.f, DeltaTime, 10.f);
	CrouchAlpha = FMath::FInterpTo(CrouchAlpha, (MoveComp->IsCrouching() && !bSliding) ? 1.f : 0.f, DeltaTime, 10.f);
	GlideAlpha = FMath::FInterpTo(GlideAlpha, MoveComp->IsGliding() ? 1.f : 0.f, DeltaTime, 7.f);
	GlideClock = FMath::Fmod(GlideClock + DeltaTime * D.GlideFloatRate * 2.f * PI, 4.f * PI);
	const FVector GlideLoc = (D.GlideOffset + FVector(0.f, FMath::Sin(GlideClock * 0.5f), FMath::Sin(GlideClock)) * D.GlideFloat) * GlideAlpha;
	const float Steady = Weapon ? FMath::Lerp(1.f, D.AimSteady, Weapon->GetAimAlpha()) : 1.f;   // aiming keeps the sights still

	WeaponLoc = (BobLoc + Inertia + AirOffset + GlideLoc + SpringPos + D.SlideOffset * SlideAlpha + D.CrouchOffset * CrouchAlpha) * Steady
		+ FVector(0.f, Sway.Yaw * D.SwayShift, Sway.Pitch * D.SwayShift) * Steady
		+ D.EquipOffset * Equip + MoveWeaponLoc + D.HiddenWeaponOffset * FMath::Max(MoveHide, ExternalHide);
	WeaponRot = FRotator(
		(BobRot.Pitch + Sway.Pitch + AirPitchNow + D.GlideRotation.Pitch * GlideAlpha) * Steady + D.SlideRotation.Pitch * SlideAlpha + D.EquipRotation.Pitch * Equip + MoveWeaponRot.Pitch + D.HiddenWeaponRotation.Pitch * FMath::Max(MoveHide, ExternalHide),
		(BobRot.Yaw + Sway.Yaw + D.GlideRotation.Yaw * GlideAlpha) * Steady + D.SlideRotation.Yaw * SlideAlpha + D.EquipRotation.Yaw * Equip + MoveWeaponRot.Yaw + D.HiddenWeaponRotation.Yaw * FMath::Max(MoveHide, ExternalHide),
		(BobRot.Roll + Sway.Roll + StrafeRollNow * D.StrafeRoll + D.GlideRotation.Roll * GlideAlpha) * Steady + D.SlideRotation.Roll * SlideAlpha + D.EquipRotation.Roll * Equip + MoveWeaponRot.Roll + D.HiddenWeaponRotation.Roll * FMath::Max(MoveHide, ExternalHide));
	if (Weapon)
	{
		Weapon->SetProceduralOffset(WeaponLoc, WeaponRot);
		Weapon->ApplyViewTransform();
	}

	// camera: tiny bob, strafe roll, landing dip, + the move's camera keys
	CameraLoc += FVector(0.f, 0.f, -D.CameraBobZ * Dip * BobWeight + CamSpringPos);
	CameraRot += FRotator(0.f, 0.f, D.CameraBobRoll * S1 * BobWeight + StrafeRollNow * D.CameraStrafeRoll + FMath::Sin(GlideClock * 0.5f) * D.GlideCameraRoll * GlideAlpha);
}

FTransform UAegisFPRigComponent::GripInCamera(bool bRight, bool bMagazine) const
{
	const AAegisWeaponBase* Weapon = GetWeapon();
	const UAegisWeaponData* WData = Weapon ? Weapon->GetWeaponData() : nullptr;
	const UStaticMeshComponent* View = Weapon ? Weapon->GetViewMesh() : nullptr;
	if (!WData || !View || !Camera)
	{
		// No weapon: hands relaxed low in front.
		return FTransform(FRotator(0.f, bRight ? -20.f : 20.f, bRight ? 90.f : -90.f), FVector(28.f, bRight ? 14.f : -14.f, -32.f));
	}
	if (!bRight && WData->bOneHanded)
	{
		// The free hand keeps its guard and moves a little with the body, not with the swing.
		return FTransform(WData->LeftHandRest.GetRotation(), WData->LeftHandRest.GetLocation() + (WeaponLoc - MoveWeaponLoc) * 0.7f);
	}
	FTransform Grip = bRight ? WData->RightHandGrip : (bMagazine ? WData->LeftHandMagazine : WData->LeftHandGrip);
	if (!bRight && !bMagazine) { Grip.AddToTranslation(Weapon->GetHandFollow()); }
	// Hand bone transform in the weapon model's space -> world -> camera space (scale ignored).
	FTransform World = Grip * View->GetComponentTransform();
	World.SetScale3D(FVector::OneVector);
	FTransform Cam = Camera->GetComponentTransform();
	Cam.SetScale3D(FVector::OneVector);
	return World.GetRelativeTransform(Cam);
}

FTransform UAegisFPRigComponent::KeyToCamera(const FAegisFPHandKey& Key, bool bRight) const
{
	switch (Key.Space)
	{
	case EAegisFPSpace::Grip:
	{
		const FTransform G = GripInCamera(bRight, Key.Bone == TEXT("Magazine"));
		return FTransform(G.GetRotation() * Key.Rotation.Quaternion(), G.GetLocation() + Key.Location);
	}
	case EAegisFPSpace::Weapon:
	{
		const AAegisWeaponBase* Weapon = GetWeapon();
		const UAegisWeaponData* WData = Weapon ? Weapon->GetWeaponData() : nullptr;
		if (!WData || !Weapon->GetViewMesh()) { return GripInCamera(bRight, false); }
		const FTransform* Spot = WData->HandSpots.Find(Key.Bone);
		FTransform H = Spot ? *Spot : Key.Bone == TEXT("Magazine") ? WData->LeftHandMagazine : bRight ? WData->RightHandGrip : WData->LeftHandGrip;
		H = FTransform(Key.Rotation.Quaternion() * H.GetRotation(), H.GetLocation() + Key.Location) * Weapon->GetViewMesh()->GetComponentTransform();
		H.SetScale3D(FVector::OneVector);
		FTransform Cam = Camera->GetComponentTransform();
		Cam.SetScale3D(FVector::OneVector);
		return H.GetRelativeTransform(Cam);
	}
	case EAegisFPSpace::Target:
	{
		AActor* Target = MoveTarget.Get();
		const ACharacter* Char = Cast<ACharacter>(Target);
		const USkeletalMeshComponent* Mesh = Char ? Char->GetMesh() : nullptr;
		const FName Bone = Key.Bone.IsNone() ? Move.TargetBone : Key.Bone;
		if (Mesh && Camera && Mesh->GetBoneIndex(Bone) != INDEX_NONE)
		{
			FTransform Cam = Camera->GetComponentTransform();
			Cam.SetScale3D(FVector::OneVector);
			const FVector BoneCam = Cam.InverseTransformPosition(Mesh->GetBoneLocation(Bone));
			return FTransform(Key.Rotation, BoneCam + Key.Location);
		}
		return FTransform(Key.Rotation, Key.Location + FVector(60.f, 0.f, 0.f));
	}
	default:
		return FTransform(Key.Rotation, Key.Location);
	}
}

FTransform UAegisFPRigComponent::EvalHand(const TArray<FAegisFPHandKey>& Keys, float Time, bool bRight, float& OutCurl) const
{
	int32 A, B;
	float Alpha;
	FindKeys(Keys, Time, A, B, Alpha);
	const FTransform TA = KeyToCamera(Keys[A], bRight);
	const FTransform TB = KeyToCamera(Keys[B], bRight);
	OutCurl = FMath::Lerp(Keys[A].Curl, Keys[B].Curl, Alpha);
	return FTransform(FQuat::Slerp(TA.GetRotation(), TB.GetRotation(), Alpha), FMath::Lerp(TA.GetLocation(), TB.GetLocation(), Alpha));
}

void UAegisFPRigComponent::ApplyCurl(const FArm& Arm, float Curl, TArray<FTransform>& Local, bool bFist) const
{
	for (const FFinger& F : Arm.Fingers)
	{
		Local[F.Bone].SetRotation(F.Ref * (bFist ? FQuat(F.FistAxis, F.FistAngle * Curl) : FQuat(F.Axis, F.Angle * (F.Thumb >= 0 ? FMath::Min(Curl, 1.f) : Curl))));
		if (F.Thumb >= 0 && RigData->ThumbFold.IsValidIndex(F.Thumb) && Curl > 1.f)
		{
			const FVector T = RigData->ThumbFold[F.Thumb] * FMath::SmoothStep(0.f, 1.f, (Curl - 1.f) / 0.3f);
			const FQuat Fold = FQuat(FVector::XAxisVector, FMath::DegreesToRadians(T.X)) * FQuat(FVector::YAxisVector, FMath::DegreesToRadians(T.Y)) * FQuat(FVector::ZAxisVector, FMath::DegreesToRadians(T.Z));
			Local[F.Bone].SetRotation(Local[F.Bone].GetRotation() * Fold);
		}
	}
}

void UAegisFPRigComponent::SolveArm(const FArm& Arm, const FTransform& TargetMesh, const FVector& PoleMesh, TArray<FTransform>& Local, const TArray<FTransform>& CS, float& OutError) const
{
	// Component-space joints of the reference pose (everything above the upper arm is not moved by the rig).
	const FTransform& UpperCS = CS[Arm.Upper];
	const FTransform LowerRefCS = RefLocal[Arm.Lower] * UpperCS;
	const FTransform HandRefCS = RefLocal[Arm.Hand] * LowerRefCS;
	const FVector U = UpperCS.GetLocation();
	const FVector T = TargetMesh.GetLocation();

	// Two-bone IK: elbow on the pole side.
	FVector ToT = T - U;
	const float Reach = Arm.L1 + Arm.L2;
	float Dist = ToT.Size();
	const FVector Dir = Dist > 1e-3f ? ToT / Dist : FVector::ForwardVector;
	// Soft IK (Karahan 21.12.2026): ease into full reach instead of a hard clamp (the elbow is unstable near straight).
	const float SoftStart = Reach * (RigData ? RigData->SoftReachStart : 0.88f);
	if (Dist > SoftStart)
	{
		const float Span = Reach * 0.995f - SoftStart;
		Dist = SoftStart + Span * (1.f - FMath::Exp(-(Dist - SoftStart) / FMath::Max(1e-3f, Span)));
	}
	Dist = FMath::Clamp(Dist, FMath::Abs(Arm.L1 - Arm.L2) + 0.1f, Reach * 0.9995f);
	const float A = (Arm.L1 * Arm.L1 - Arm.L2 * Arm.L2 + Dist * Dist) / (2.f * Dist);
	const float H = FMath::Sqrt(FMath::Max(0.f, Arm.L1 * Arm.L1 - A * A));
	FVector Pole = PoleMesh.GetSafeNormal();
	if (RigData && !Arm.PoleInHand.IsNearlyZero())
	{
		Pole = FMath::Lerp(Pole, TargetMesh.GetRotation().RotateVector(Arm.PoleInHand), ElbowFromGrip);
	}
	FVector PoleDir = (Pole - Dir * FVector::DotProduct(Pole, Dir)).GetSafeNormal();
	if (PoleDir.IsNearlyZero())
	{
		PoleDir = FVector::CrossProduct(Dir, FVector::RightVector).GetSafeNormal();
	}
	const FVector Elbow = U + Dir * A + PoleDir * H;
	const FVector Wrist = U + Dir * Dist;

	const FVector DU = (Elbow - U).GetSafeNormal();
	const FVector DL = (Wrist - Elbow).GetSafeNormal();
	FVector Hinge = FVector::CrossProduct(DU, DL).GetSafeNormal() * Arm.Sign;
	if (Hinge.IsNearlyZero())
	{
		Hinge = PoleDir ^ DU;
	}
	const FVector RefDU = (LowerRefCS.GetLocation() - U).GetSafeNormal();
	const FVector RefDL = (HandRefCS.GetLocation() - LowerRefCS.GetLocation()).GetSafeNormal();
	const FVector RefHinge = LowerRefCS.GetRotation().RotateVector(FVector::UpVector);

	const FQuat UpperRot = FrameDelta(RefDU, RefHinge, DU, Hinge) * UpperCS.GetRotation();
	const FQuat LowerRot = FrameDelta(RefDL, RefHinge, DL, Hinge) * LowerRefCS.GetRotation();
	const FQuat HandRot = TargetMesh.GetRotation();

	const int32 UpperParent = Parents[Arm.Upper];
	const FQuat ParentRot = UpperParent != INDEX_NONE ? CS[UpperParent].GetRotation() : FQuat::Identity;
	Local[Arm.Upper].SetRotation(ParentRot.Inverse() * UpperRot);
	Local[Arm.Lower].SetRotation(UpperRot.Inverse() * LowerRot);
	const FQuat HandLocal = LowerRot.Inverse() * HandRot;
	Local[Arm.Hand].SetRotation(HandLocal);

	// Forearm twist bones share the wrist roll (no candy-wrapped wrists).
	if (RigData && Arm.TwistBones.Num() > 0)
	{
		const FVector BoneAxis = RefLocal[Arm.Hand].GetLocation().GetSafeNormal();
		FQuat Swing, Twist;
		HandLocal.ToSwingTwist(BoneAxis, Swing, Twist);
		for (int32 B : Arm.TwistBones)
		{
			Local[B].SetRotation(FQuat::Slerp(FQuat::Identity, Twist, RigData->ForearmTwistShare) * RefLocal[B].GetRotation());
		}
	}
	OutError = FVector::Dist(Wrist, T);
}

// GDD §21.3: the weapon keeps its own field of view; hands on an enemy use the world's, so they meet his body.
void UAegisFPRigComponent::UpdateViewFov(float DeltaTime)
{
	const AAegisWeaponBase* Weapon = GetWeapon();
	const UAegisWeaponRules* Rules = Weapon ? Weapon->GetRules() : nullptr;
	if (!Rules) { return; }
	const bool bOnTarget = bMoveActive && !bWeaponMove && MoveTarget.IsValid();
	FovBlend = FMath::FInterpConstantTo(FovBlend, bOnTarget ? 0.f : 1.f, DeltaTime, bOnTarget ? 9.f : 5.f);
	const float Own = FMath::Lerp(Rules->ViewModelFov, Rules->ViewModelAimFov, FMath::SmoothStep(0.f, 1.f, Weapon->GetAimAlpha()));
	Camera->SetEnableFirstPersonFieldOfView(true);
	Camera->SetFirstPersonFieldOfView(FMath::Lerp(Camera->FieldOfView, Own, FMath::SmoothStep(0.f, 1.f, FovBlend)));
}

void UAegisFPRigComponent::MakeArmPieces()
{
	const FReferenceSkeleton& Ref = RigData->ArmsMesh->GetRefSkeleton();
	for (const FArmPiece& P : Pieces) { if (P.Mesh.IsValid()) { P.Mesh->DestroyComponent(); } }
	Pieces.Reset();
	for (const FAegisArmPart& Part : RigData->ArmParts)
	{
		for (int32 S = 0; S < 2; ++S)
		{
			const int32 Bone = Ref.FindBoneIndex(FName(*(Part.Bone.ToString() + (S ? TEXT("_l") : TEXT("_r")))));
			if (Bone == INDEX_NONE || !Part.Mesh) { continue; }
			UStaticMeshComponent* C = NewObject<UStaticMeshComponent>(GetOwner());
			C->SetStaticMesh(Part.Mesh);
			C->SetCustomPrimitiveDataFloat(1, 1.f);
			C->SetupAttachment(Arms);
			C->SetCollisionEnabled(ECollisionEnabled::NoCollision);
			C->SetCastShadow(false);
			C->SetReceivesDecals(false);
			C->SetCanEverAffectNavigation(false);
			C->SetFirstPersonPrimitiveType(EFirstPersonPrimitiveType::FirstPerson);
			C->RegisterComponent();
			FArmPiece& P = Pieces.AddDefaulted_GetRef();
			P.Mesh = C;
			P.Bone = Bone;
			P.bLeft = S == 1;
		}
	}
}

// The hand is where it has to be; the forearm runs from it towards a point below the screen, the upper arm goes on from the elbow.
void UAegisFPRigComponent::SolveFreeArm(const FArm& Arm, const FTransform& HandCam, const FTransform& MeshToCam, float Side, TArray<FTransform>& Local, TArray<FTransform>& Actual) const
{
	const UAegisFPRigData& D = *RigData;
	const FVector T = HandCam.GetLocation();
	const FVector Root = Side > 0.f ? D.RightArmRoot : D.LeftArmRoot;
	FVector Dir = ((Root - T).GetSafeNormal() + FVector(0.f, Side * 0.35f, -0.35f) * D.ElbowBend).GetSafeNormal();
	const FVector Straight = HandCam.GetRotation().GetAxisX() * Side;
	const float Bend = FMath::Acos(FMath::Clamp(FVector::DotProduct(Dir, Straight), -1.0, 1.0));
	const float Limit = FMath::DegreesToRadians(D.WristLimit);
	if (Bend > Limit)
	{
		const FVector Axis = FVector::CrossProduct(Straight, Dir).GetSafeNormal(1e-6, FVector::UpVector);
		Dir = FQuat(Axis, Limit).RotateVector(Straight);
	}
	const FVector Elbow = T + Dir * Arm.L2 * D.MeshScale;
	// The shoulder is always further down, back and out than the elbow: its open end never turns into the view (glory kills, GDD 21.6).
	const FVector Body = Root + FVector(-45.f, Side * 22.f, -60.f);
	FVector Up = (Body - Elbow).GetSafeNormal(1e-4, Dir);
	if (FVector::DotProduct(Up, Dir) < -0.6) { Up = Dir; }
	const FVector Shoulder = Elbow + Up * Arm.L1 * D.MeshScale;
	auto Frame = [](const FVector& X, const FVector& Z) { return FRotationMatrix::MakeFromXZ(X, Z).ToQuat(); };
	const FVector Flat = HandCam.GetRotation().GetAxisY();                          // the forearm lies like the hand
	const FQuat Wrist = Frame(Dir * Side, Flat);
	const FVector Tip = FVector(0.f, Side * 0.5f, -0.85f) * Side;                   // the elbow points down and out
	const FQuat Lower = FQuat::Slerp(Wrist, Frame(Dir * Side, FVector::CrossProduct(Dir * Side, Tip)), 0.45f);
	const FQuat Upper = Frame(Up * Side, FVector::CrossProduct(Up * Side, Tip));
	auto ToMesh = [&](const FVector& P, const FQuat& Q) { return FTransform(MeshToCam.GetRotation().Inverse() * Q, MeshToCam.InverseTransformPosition(P)); };
	const FTransform U = ToMesh(Shoulder, Upper), L = ToMesh(Elbow, Lower), H = ToMesh(T, HandCam.GetRotation());
	Local[Arm.Upper] = Parents[Arm.Upper] == INDEX_NONE ? U : U.GetRelativeTransform(Actual[Parents[Arm.Upper]]);
	Local[Arm.Lower] = L.GetRelativeTransform(U);
	Local[Arm.Hand] = H.GetRelativeTransform(L);
	for (int32 B : Arm.TwistBones)
	{
		const float Share = FMath::Clamp(RefLocal[B].GetLocation().Size() / Arm.L2, 0.f, 1.f);
		const FTransform Tw = ToMesh(FMath::Lerp(Elbow, T, Share), FQuat::Slerp(Lower, Wrist, Share));
		Local[B] = Tw.GetRelativeTransform(L);
	}
}

void UAegisFPRigComponent::UpdateArms()
{
	const UAegisFPRigData& D = *RigData;
	EvalHands();
	if (!bHandFromMoveR) { HandCamR = GripInCamera(true, false); }
	if (!bHandFromMoveL) { HandCamL = GripInCamera(false, false); }

	TArray<FTransform> Local = RefLocal;
	for (int32 I = 0; I < HandProps.Num(); ++I)
	{
		Local[HandProps[I]] = HandPropLocal[I];
	}
	for (int32 B : HiddenBones)
	{
		Local[B].SetScale3D(FVector::ZeroVector);
	}
	// Component space of the reference pose (only bones above the arms are needed, the rest is rebuilt by the mesh).
	const int32 Num = Local.Num();
	TArray<FTransform> CS;
	CS.SetNum(Num);
	for (int32 B = 0; B < Num; ++B)
	{
		CS[B] = Parents[B] == INDEX_NONE ? RefLocal[B] : RefLocal[B] * CS[Parents[B]];
	}

	// Place the body so the shoulders sit at ShoulderCenter (camera space).
	const FVector MidCS = (CS[Right.Upper].GetLocation() + CS[Left.Upper].GetLocation()) * 0.5f;
	const FQuat MeshRot = FRotator(0.f, D.BodyYaw, 0.f).Quaternion() * D.MeshRotation.Quaternion();
	const AAegisWeaponBase* HeldWeapon = GetWeapon();
	const UAegisWeaponData* HeldData = HeldWeapon ? HeldWeapon->GetWeaponData() : nullptr;
	const bool bTwoHand = HeldData && HeldData->bTwoHandedHilt;
	const bool bOneHand = HeldData && (HeldData->bOneHanded || bTwoHand);
	FVector RelLoc = D.ShoulderCenter - MeshRot.RotateVector(MidCS * D.MeshScale);
	if (bOneHand)
	{
		const FVector ToHand = HandCamR.GetLocation() - (RelLoc + MeshRot.RotateVector(CS[Right.Upper].GetLocation() * D.MeshScale));
		const float Missing = ToHand.Size() - (Right.L1 + Right.L2) * D.MeshScale * D.SoftReachStart;
		RelLoc += ToHand.GetSafeNormal() * FMath::Clamp(Missing, 0.f, D.ShoulderFollow);
		if (bTwoHand)
		{
			// The other shoulder may need more: the body goes as far as both hands let it.
			const FVector ToLeft = HandCamL.GetLocation() - (RelLoc + MeshRot.RotateVector(CS[Left.Upper].GetLocation() * D.MeshScale));
			RelLoc += ToLeft.GetSafeNormal() * FMath::Clamp(static_cast<float>(ToLeft.Size() - (Left.L1 + Left.L2) * D.MeshScale * D.SoftReachStart), 0.f, D.ShoulderFollow);
		}
	}
	Arms->SetRelativeLocationAndRotation(RelLoc, MeshRot);
	const FTransform MeshToCam(MeshRot, RelLoc, FVector(D.MeshScale));

	auto ToMesh = [&](const FTransform& CamT)
	{
		FTransform M;
		M.SetLocation(MeshToCam.InverseTransformPosition(CamT.GetLocation()));
		M.SetRotation(MeshRot.Inverse() * CamT.GetRotation());
		return M;
	};
	ElbowFromGrip = bOneHand ? HeldData->ElbowFromGrip : D.ElbowFromGripPose;
	const float Drop = HeldData ? HeldData->ElbowDrop : 0.f;
	auto PoleOf = [Drop](const FVector& Pole) { return FMath::Lerp(Pole.GetSafeNormal(), FVector(-0.15, FMath::Sign(Pole.Y) * 0.2, -1.0).GetSafeNormal(), Drop); };
	SolveArm(Right, ToMesh(HandCamR), MeshRot.Inverse().RotateVector(PoleOf(D.RightElbowPole)), Local, CS, HandErrorR);
	SolveArm(Left, ToMesh(HandCamL), MeshRot.Inverse().RotateVector(PoleOf(D.LeftElbowPole)), Local, CS, HandErrorL);
	ApplyCurl(Right, CurlR, Local, bOneHand);
	ApplyCurl(Left, CurlL, Local, bTwoHand);

	// Torso shrunk out of view; the kept bones (clavicles) are put back exactly where the reference pose has them.
	if (CollapseBones.Num() > 0)
	{
		for (int32 B : CollapseBones)
		{
			Local[B].SetScale3D(FVector(0.01f));
		}
		TArray<FTransform> Actual;
		Actual.SetNum(Num);
		for (int32 B = 0; B < Num; ++B)
		{
			if (KeepBones.Contains(B) && Parents[B] != INDEX_NONE)
			{
				Local[B] = CS[B].GetRelativeTransform(Actual[Parents[B]]);
				Local[B].SetRotation(Local[B].GetRotation().GetNormalized());
			}
			Actual[B] = Parents[B] == INDEX_NONE ? Local[B] : Local[B] * Actual[Parents[B]];
		}
	}
	if (D.bFreeArms || Pieces.Num() > 0)
	{
		TArray<FTransform> Actual;
		Actual.SetNum(Num);
		for (int32 B = 0; B < Num; ++B) { Actual[B] = Parents[B] == INDEX_NONE ? Local[B] : Local[B] * Actual[Parents[B]]; }
		if (D.bFreeArms)
		{
			SolveFreeArm(Right, HandCamR, MeshToCam, 1.f, Local, Actual);
			SolveFreeArm(Left, HandCamL, MeshToCam, -1.f, Local, Actual);
			HandErrorR = HandErrorL = 0.f;
			for (int32 B = 0; B < Num; ++B) { Actual[B] = Parents[B] == INDEX_NONE ? Local[B] : Local[B] * Actual[Parents[B]]; }
		}
		for (const FArmPiece& P : Pieces)
		{
			// The left bones are the right ones turned inside out: scale -1 puts the right-hand piece on them.
			if (P.Mesh.IsValid()) { P.Mesh->SetRelativeTransform(FTransform(Actual[P.Bone].GetRotation(), Actual[P.Bone].GetLocation(), FVector(P.bLeft ? -1.f : 1.f))); }
		}
	}
	Arms->BoneSpaceTransforms = Local;
	Arms->MarkRefreshTransformDirty();
	Arms->RefreshBoneTransforms();
}
