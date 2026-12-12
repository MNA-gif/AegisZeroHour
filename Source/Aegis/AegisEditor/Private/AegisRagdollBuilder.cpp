// GDD §4.11 Gore & death feel · Editor ragdoll builder (see header).

#include "AegisRagdollBuilder.h"
#include "PhysicsAssetUtils.h"
#include "PhysicsEngine/PhysicsAsset.h"
#include "PhysicsEngine/SkeletalBodySetup.h"
#include "PhysicsEngine/PhysicsConstraintTemplate.h"
#include "Engine/SkeletalMesh.h"
#include "MeshUtilities.h"
#include "MeshUtilitiesCommon.h"
#include "Modules/ModuleManager.h"
#include "AssetRegistry/AssetRegistryModule.h"
#include "Misc/PackageName.h"
#include "UObject/Package.h"

UPhysicsAsset* UAegisRagdollBuilder::BuildRagdoll(USkeletalMesh* Mesh, const FString& AssetPath, const TArray<FAegisRagdollJoint>& Joints,
	const TArray<FString>& ExcludeKeywords, float LinearDamping, float AngularDamping, FString& Report)
{
	Report.Reset();
	if (!Mesh || Joints.Num() == 0 || !FPackageName::IsValidLongPackageName(AssetPath))
	{
		Report = TEXT("BuildRagdoll: no mesh, no joints or a bad asset path.");
		return nullptr;
	}
	const FReferenceSkeleton& Ref = Mesh->GetRefSkeleton();
	const int32 NumBones = Ref.GetNum();

	// ---- asset (rebuilt in place if it exists)
	const FString AssetName = FPackageName::GetLongPackageAssetName(AssetPath);
	UPackage* Package = CreatePackage(*AssetPath);
	Package->FullyLoad();
	UPhysicsAsset* PA = FindObject<UPhysicsAsset>(Package, *AssetName);
	const bool bNew = PA == nullptr;
	if (bNew)
	{
		PA = NewObject<UPhysicsAsset>(Package, *AssetName, RF_Public | RF_Standalone | RF_Transactional);
	}
	PA->Modify();
	while (PA->ConstraintSetup.Num() > 0)
	{
		FPhysicsAssetUtils::DestroyConstraint(PA, PA->ConstraintSetup.Num() - 1);
	}
	while (PA->SkeletalBodySetups.Num() > 0)
	{
		FPhysicsAssetUtils::DestroyBody(PA, PA->SkeletalBodySetups.Num() - 1);
	}
	PA->SetPreviewMesh(Mesh);

	// ---- which bones get a body
	TMap<int32, int32> KeptJoint;   // bone index -> joint entry
	for (int32 J = 0; J < Joints.Num(); ++J)
	{
		const int32 Bone = Ref.FindBoneIndex(Joints[J].Bone);
		if (Bone == INDEX_NONE)
		{
			Report += FString::Printf(TEXT("missing bone %s; "), *Joints[J].Bone.ToString());
			continue;
		}
		KeptJoint.Add(Bone, J);
	}
	auto KeptAncestor = [&](int32 Bone)
	{
		int32 P = Ref.GetParentIndex(Bone);
		while (P != INDEX_NONE && !KeptJoint.Contains(P))
		{
			P = Ref.GetParentIndex(P);
		}
		return P;
	};

	// ---- reference pose in component space, excluded bones (weapons / props and everything under them)
	TArray<FTransform> CompRef;
	CompRef.SetNum(NumBones);
	TArray<bool> Excluded;
	Excluded.SetNumZeroed(NumBones);
	for (int32 B = 0; B < NumBones; ++B)
	{
		const int32 Parent = Ref.GetParentIndex(B);
		CompRef[B] = Parent == INDEX_NONE ? Ref.GetRefBonePose()[B] : Ref.GetRefBonePose()[B] * CompRef[Parent];
		const FString Name = Ref.GetBoneName(B).ToString();
		bool bEx = Parent != INDEX_NONE && Excluded[Parent];
		for (const FString& Key : ExcludeKeywords)
		{
			bEx |= !Key.IsEmpty() && Name.Contains(Key, ESearchCase::IgnoreCase);
		}
		Excluded[B] = bEx && !KeptJoint.Contains(B);
	}

	// ---- vertices: each body gets its own and those of every non-body bone below it
	IMeshUtilities& MeshUtils = FModuleManager::Get().LoadModuleChecked<IMeshUtilities>("MeshUtilities");
	TArray<FBoneVertInfo> Infos;
	MeshUtils.CalcBoneVertInfos(Mesh, Infos, /*bOnlyDominant*/ true);
	TArray<FBoneVertInfo> Merged;
	Merged.SetNum(NumBones);
	for (int32 B = 0; B < NumBones && B < Infos.Num(); ++B)
	{
		if (Excluded[B])
		{
			continue;
		}
		const int32 Target = KeptJoint.Contains(B) ? B : KeptAncestor(B);
		if (Target == INDEX_NONE)
		{
			continue;
		}
		const FTransform ToTarget = CompRef[B].GetRelativeTransform(CompRef[Target]);
		for (int32 V = 0; V < Infos[B].Positions.Num(); ++V)
		{
			Merged[Target].Positions.Add(FVector3f(ToTarget.TransformPosition(FVector(Infos[B].Positions[V]))));
			Merged[Target].Normals.Add(FVector3f(ToTarget.TransformVectorNoScale(FVector(Infos[B].Normals.IsValidIndex(V) ? Infos[B].Normals[V] : FVector3f::UpVector))));
		}
	}

	// ---- bodies (parents first: bone order)
	FPhysAssetCreateParams Params;
	Params.GeomType = EFG_Sphyl;
	Params.VertWeight = EVW_DominantWeight;
	Params.bAutoOrientToBone = true;
	Params.bCreateConstraints = false;
	Params.bDisableCollisionsByDefault = false;
	Params.MinBoneSize = 0.f;
	TMap<int32, int32> BodyOfBone;
	for (int32 B = 0; B < NumBones; ++B)
	{
		const int32* JointIndex = KeptJoint.Find(B);
		if (!JointIndex)
		{
			continue;
		}
		const FAegisRagdollJoint& J = Joints[*JointIndex];
		const FName BoneName = Ref.GetBoneName(B);
		const int32 BodyIndex = FPhysicsAssetUtils::CreateNewBody(PA, BoneName, Params);
		USkeletalBodySetup* Setup = PA->SkeletalBodySetups[BodyIndex];
		TArray<int32> KeptBones;
		KeptJoint.GetKeys(KeptBones);
		const bool bFitted = Merged[B].Positions.Num() >= 4 && FPhysicsAssetUtils::CreateCollisionFromBone(Setup, Mesh, B, Params, Merged[B], nullptr, KeptBones);
		if (!bFitted || Setup->AggGeom.SphylElems.Num() == 0)
		{
			// No vertices: a thin capsule along the bone to its first child.
			Setup->AggGeom.EmptyElements();
			FKSphylElem Capsule;
			FVector ChildLocal = FVector(10.f, 0.f, 0.f);
			for (int32 C = B + 1; C < NumBones; ++C)
			{
				if (Ref.GetParentIndex(C) == B) { ChildLocal = Ref.GetRefBonePose()[C].GetLocation(); break; }
			}
			Capsule.Center = ChildLocal * 0.5f;
			Capsule.Rotation = FRotationMatrix::MakeFromZ(ChildLocal.GetSafeNormal()).Rotator();
			Capsule.Radius = 5.f;
			Capsule.Length = FMath::Max(1.f, static_cast<float>(ChildLocal.Size()) - 10.f);
			Setup->AggGeom.SphylElems.Add(Capsule);
			Report += FString::Printf(TEXT("%s: fallback capsule; "), *BoneName.ToString());
		}
		for (FKSphylElem& Capsule : Setup->AggGeom.SphylElems)
		{
			Capsule.Radius *= J.RadiusScale;
		}
		Setup->CollisionTraceFlag = CTF_UseSimpleAsComplex;
		Setup->PhysicsType = PhysType_Default;
		Setup->DefaultInstance.SetMassScale(J.MassScale);
		Setup->DefaultInstance.LinearDamping = LinearDamping;
		Setup->DefaultInstance.AngularDamping = AngularDamping;
		BodyOfBone.Add(B, BodyIndex);
		const FKSphylElem& S = Setup->AggGeom.SphylElems[0];
		Report += FString::Printf(TEXT("body %s r=%.1f l=%.1f; "), *BoneName.ToString(), S.Radius, S.Length);
	}

	// ---- joints: each body to the nearest body above it, locked translation, human angle limits
	auto Motion = [](float Angle) { return Angle <= 0.01f ? ACM_Locked : ACM_Limited; };
	for (const TPair<int32, int32>& Pair : BodyOfBone)
	{
		const int32 B = Pair.Key;
		const int32 Parent = KeptAncestor(B);
		if (Parent == INDEX_NONE || !BodyOfBone.Contains(Parent))
		{
			continue;   // the root body (pelvis)
		}
		const FAegisRagdollJoint& J = Joints[KeptJoint[B]];
		const FName Child = Ref.GetBoneName(B);
		const int32 ConstraintIndex = FPhysicsAssetUtils::CreateNewConstraint(PA, Child);
		UPhysicsConstraintTemplate* Template = PA->ConstraintSetup[ConstraintIndex];
		FConstraintInstance& C = Template->DefaultInstance;
		C.ConstraintBone1 = Child;
		C.ConstraintBone2 = Ref.GetBoneName(Parent);
		C.SnapTransformsToDefault(EConstraintTransformComponentFlags::All, PA);
		C.SetLinearLimits(LCM_Locked, LCM_Locked, LCM_Locked, 0.f);
		C.SetAngularSwing1Limit(Motion(J.Swing1), J.Swing1);
		C.SetAngularSwing2Limit(Motion(J.Swing2), J.Swing2);
		C.SetAngularTwistLimit(Motion(J.Twist), J.Twist);
		if (!J.Neutral.IsNearlyZero(0.01f))
		{
			FTransform Frame2 = C.GetRefFrame(EConstraintFrame::Frame2);
			Frame2.SetRotation(Frame2.GetRotation() * J.Neutral.Quaternion());
			C.SetRefFrame(EConstraintFrame::Frame2, Frame2);
		}
		// Joints stay together under big impulses (no stretched limbs).
		C.SetProjectionParams(true, 1.f, 0.5f, 1.f, 10.f);
		C.SetDisableCollision(true);
		Template->SetDefaultProfile(C);
		Report += FString::Printf(TEXT("joint %s->%s %.0f/%.0f/%.0f; "), *Child.ToString(), *C.ConstraintBone2.ToString(), J.Swing1, J.Swing2, J.Twist);
	}

	// ---- collision: bodies collide (no limb through the chest) except near neighbours (2 steps in the body tree)
	TArray<int32> Bones;
	BodyOfBone.GetKeys(Bones);
	auto Steps = [&](int32 A, int32 B)
	{
		TArray<int32> ChainA, ChainB;
		for (int32 X = A; X != INDEX_NONE; X = KeptAncestor(X)) { ChainA.Add(X); }
		for (int32 X = B; X != INDEX_NONE; X = KeptAncestor(X)) { ChainB.Add(X); }
		for (int32 I = 0; I < ChainA.Num(); ++I)
		{
			const int32 J = ChainB.IndexOfByKey(ChainA[I]);
			if (J != INDEX_NONE) { return I + J; }
		}
		return 99;
	};
	for (int32 I = 0; I < Bones.Num(); ++I)
	{
		for (int32 K = I + 1; K < Bones.Num(); ++K)
		{
			if (Steps(Bones[I], Bones[K]) <= 2)
			{
				PA->DisableCollision(BodyOfBone[Bones[I]], BodyOfBone[Bones[K]]);
			}
			else
			{
				PA->EnableCollision(BodyOfBone[Bones[I]], BodyOfBone[Bones[K]]);
			}
		}
	}

	PA->UpdateBodySetupIndexMap();
	PA->UpdateBoundsBodiesArray();
	PA->RefreshPhysicsAssetChange();
	PA->MarkPackageDirty();
	if (bNew)
	{
		FAssetRegistryModule::AssetCreated(PA);
	}
	Report = FString::Printf(TEXT("%s: %d bodies, %d joints. "), *AssetPath, PA->SkeletalBodySetups.Num(), PA->ConstraintSetup.Num()) + Report;
	return PA;
}
