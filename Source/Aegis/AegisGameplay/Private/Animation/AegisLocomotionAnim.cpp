// GDD §21.7 Emre's body · UAegisLocomotionAnim

#include "Animation/AegisLocomotionAnim.h"
#include "Animation/AnimSequence.h"
#include "AnimationRuntime.h"
#include "Components/CapsuleComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Data/AegisWeaponData.h"
#include "Engine/SkeletalMesh.h"
#include "Engine/World.h"
#include "GameFramework/Character.h"
#include "GameFramework/CharacterMovementComponent.h"

namespace
{
	const FName GSlots[3] = { TEXT("UpperBody"), TEXT("FullBody"), TEXT("DefaultSlot") };
	const TCHAR* GBones[] = { TEXT("root"), TEXT("pelvis"), TEXT("spine_01"), TEXT("spine_02"), TEXT("spine_03"), TEXT("spine_04"), TEXT("spine_05"), TEXT("neck_01"), TEXT("neck_02"),
		TEXT("head"), TEXT("clavicle_l"), TEXT("upperarm_l"), TEXT("lowerarm_l"), TEXT("hand_l"), TEXT("clavicle_r"), TEXT("upperarm_r"), TEXT("lowerarm_r"), TEXT("hand_r"),
		TEXT("thigh_l"), TEXT("calf_l"), TEXT("foot_l"), TEXT("thigh_r"), TEXT("calf_r"), TEXT("foot_r") };

	float Smooth(float X) { X = FMath::Clamp(X, 0.f, 1.f); return X * X * (3.f - 2.f * X); }
	float Damp(float A, float B, float Dt, float HalfLife) { return FMath::Lerp(B, A, FMath::Pow(0.5f, Dt / FMath::Max(1e-3f, HalfLife))); }
	/** Turn that tips "up" toward Dir by Degrees. */
	FQuat Tip(const FVector& Dir, float Degrees)
	{
		const float A = FMath::DegreesToRadians(FMath::Clamp(Degrees, -85.f, 85.f));
		return FQuat::FindBetweenNormals(FVector::UpVector, (FVector::UpVector * FMath::Cos(A) + Dir * FMath::Sin(A)).GetSafeNormal());
	}
	FQuat YawQ(float Degrees) { return FQuat(FVector::UpVector, FMath::DegreesToRadians(Degrees)); }

	/** A key as plain numbers, for a smooth curve through all keys. */
	constexpr int32 KeyN = 39;
	using FKeyValues = TStaticArray<float, KeyN>;
	FKeyValues Flat(const FAegisBodyKey& K, const FVector& HandAt, const FVector& Shoulder, const FVector& RightAt, const FVector& RightShoulder)
	{
		FKeyValues V;
		const FVector Fingers = K.Fingers.IsNearlyZero() ? (HandAt - Shoulder).GetSafeNormal() : K.Fingers;
		const FVector RF = K.RightFingers.IsNearlyZero() ? (RightAt - RightShoulder).GetSafeNormal() : K.RightFingers;
		const float A[KeyN] = { (float)HandAt.X, (float)HandAt.Y, (float)HandAt.Z, (float)Fingers.X, (float)Fingers.Y, (float)Fingers.Z, (float)K.Palm.X, (float)K.Palm.Y, (float)K.Palm.Z,
			K.Curl, (float)K.Gun.X, (float)K.Gun.Y, (float)K.Gun.Z, (float)K.GunTurn.Pitch, (float)K.GunTurn.Yaw, (float)K.GunTurn.Roll, K.Kneel, K.Drop, (float)K.Torso.X, (float)K.Torso.Y, (float)K.Torso.Z,
			(float)K.Head.X, (float)K.Head.Y, (float)RightAt.X, (float)RightAt.Y, (float)RightAt.Z, (float)RF.X, (float)RF.Y, (float)RF.Z, (float)K.RightPalm.X, (float)K.RightPalm.Y, (float)K.RightPalm.Z, K.RightCurl,
			(float)K.LeftFoot.X, (float)K.LeftFoot.Y, (float)K.LeftFoot.Z, (float)K.RightFoot.X, (float)K.RightFoot.Y, (float)K.RightFoot.Z };
		for (int32 i = 0; i < KeyN; ++i) { V[i] = A[i]; }
		return V;
	}
}

// ---------------------------------------------------------------- Proxy

void FAegisLocomotionProxy::Initialize(UAnimInstance* InAnimInstance)
{
	FAnimInstanceProxy::Initialize(InAnimInstance);
	for (const FName& S : GSlots) { RegisterSlotNodeWithAnimInstance(S); }
	bBones = false;
}

void FAegisLocomotionProxy::PreUpdate(UAnimInstance* InAnimInstance, float DeltaSeconds)
{
	FAnimInstanceProxy::PreUpdate(InAnimInstance, DeltaSeconds);
	if (const UAegisLocomotionAnim* A = Cast<UAegisLocomotionAnim>(InAnimInstance)) { In = A->In; }
}

void FAegisLocomotionProxy::Update(float Dt)
{
	for (int32 i = 0; i < 3; ++i)
	{
		GetSlotWeight(GSlots[i], SlotW[i], SlotSrc[i], SlotTotal[i]);
		UpdateSlotNodeWeight(GSlots[i], SlotW[i], 1.f);
	}
	if (!In.Set) { return; }
	const float V = In.Velocity.Size2D();
	const float Walk = In.Set->Walk.Forward.Speed, Jog = In.Set->Jog.Forward.Speed, Run = In.Set->Sprint.Forward.Speed;
	const float ToJog = Smooth((V - Walk * 1.15f) / FMath::Max(1.f, Jog * 0.8f - Walk * 1.15f));
	const float ToRun = In.Crouch > 0.5f ? 0.f : Smooth((V - Jog * 1.2f) / FMath::Max(1.f, Run * 0.85f - Jog * 1.2f));
	const float Want[3] = { (1.f - ToJog), ToJog * (1.f - ToRun), ToJog * ToRun };
	for (int32 i = 0; i < 3; ++i) { GaitW[i] = Damp(GaitW[i], Want[i], Dt, 0.07f); }
	MoveWeight = Damp(MoveWeight, Smooth((V - 12.f) / FMath::Max(1.f, Walk * 0.55f)), Dt, V > 12.f ? 0.045f : 0.075f);
	AirWeight = Damp(AirWeight, In.bAir ? 1.f : 0.f, Dt, In.bAir ? 0.06f : 0.045f);
	if (V > 12.f)
	{
		// Forward / right / backward / left: the two neighbours of the real direction.
		const float A = FMath::Fmod(FMath::RadiansToDegrees(FMath::Atan2(In.Velocity.Y, In.Velocity.X)) + 360.f, 360.f) / 90.f;
		const int32 A0 = FMath::FloorToInt32(A) % 4;
		const float F = Smooth(FMath::Frac(A));
		const bool bStarting = MoveWeight < 0.15f;
		for (int32 i = 0; i < 4; ++i)
		{
			const float W = i == A0 ? 1.f - F : (i == (A0 + 1) % 4 ? F : 0.f);
			DirW[i] = bStarting ? W : Damp(DirW[i], W, Dt, 0.07f);
		}
	}
	// One cycle = one double step; its length decides how fast the cycle has to run at the real speed.
	float Stride = 0.f, Sum = 0.f;
	for (int32 g = 0; g < 3; ++g)
	{
		const FAegisLocoGait& G = g == 0 ? In.Set->Walk : g == 1 ? In.Set->Jog : In.Set->Sprint;
		for (int32 d = 0; d < 4; ++d)
		{
			const FAegisLocoClip& C = G.Get(d);
			const float W = GaitW[g] * DirW[d];
			if (C.Anim && W > 1e-3f) { Stride += W * C.Speed * C.Anim->GetPlayLength() / C.Strides; Sum += W; }
		}
	}
	if (Sum > 0.f && Stride > 1.f) { Phase = FMath::Frac(Phase + Dt * FMath::Max(V, 25.f) / (Stride / Sum)); }
	if (MoveWeight < 0.02f) { Phase = 0.45f; }   // the first step always starts with the same foot
	IdleTime += Dt;
}

void FAegisLocomotionProxy::CacheBones()
{
	FAnimInstanceProxy::CacheBones();
	const FBoneContainer& Req = GetRequiredBones();
	bBones = Req.IsValid();
	if (!bBones) { return; }
	auto Find = [&Req](const FName& N) -> int32
	{
		const int32 M = Req.GetPoseBoneIndexForBoneName(N);
		return M == INDEX_NONE ? INDEX_NONE : Req.MakeCompactPoseIndex(FMeshPoseBoneIndex(M)).GetInt();
	};
	for (int32 i = 0; i < BoneCount; ++i) { Idx[i] = Find(GBones[i]); if (Idx[i] == INDEX_NONE && i != Root) { bBones = false; } }
	Ball[0] = Find(TEXT("ball_l")); Ball[1] = Find(TEXT("ball_r"));
	for (int32 s = 0; s < 2 && bBones; ++s)
	{
		auto RefCS = [&Req](int32 b) { FTransform T = FTransform::Identity; for (FCompactPoseBoneIndex i(b); i != INDEX_NONE; i = Req.GetParentBoneIndex(i)) { T = T * Req.GetRefPoseTransform(i); } return T; };
		RefFoot[s] = RefCS(Idx[s ? FootR : FootL]);
		RefToe[s] = Ball[s] != INDEX_NONE ? RefCS(Ball[s]).GetLocation() - RefFoot[s].GetLocation() : FVector::ZeroVector;
	}
	FingersL.Reset(); FingersR.Reset(); TwistL.Reset(); TwistR.Reset();
	for (const TCHAR* F : { TEXT("index"), TEXT("middle"), TEXT("ring"), TEXT("pinky"), TEXT("thumb") })
	{
		for (int32 k = 1; k <= 3; ++k) { const int32 b = Find(*FString::Printf(TEXT("%s_0%d_l"), F, k)); if (b != INDEX_NONE) { FingersL.Add(b); } const int32 r = Find(*FString::Printf(TEXT("%s_0%d_r"), F, k)); if (r != INDEX_NONE) { FingersR.Add(r); } }
	}
	for (const TCHAR* S : { TEXT("lowerarm_twist_02"), TEXT("lowerarm_twist_01") })
	{
		TwistL.Add(Find(*FString::Printf(TEXT("%s_l"), S)));
		TwistR.Add(Find(*FString::Printf(TEXT("%s_r"), S)));
	}
	const int32 N = Req.GetCompactPoseNumBones();
	Parent.SetNum(N);
	for (int32 i = 0; i < N; ++i) { Parent[i] = Req.GetParentBoneIndex(FCompactPoseBoneIndex(i)).GetInt(); }
}

FTransform FAegisLocomotionProxy::CS(int32 Bone) const
{
	FTransform T = Local[Bone];
	for (int32 p = Parent[Bone]; p >= 0; p = Parent[p]) { T = T * Local[p]; }
	return T;
}

void FAegisLocomotionProxy::SetCSRot(int32 Bone, const FQuat& Rot)
{
	const FQuat P = Parent[Bone] >= 0 ? CS(Parent[Bone]).GetRotation() : FQuat::Identity;
	Local[Bone].SetRotation((P.Inverse() * Rot).GetNormalized());
}

void FAegisLocomotionProxy::Solve(int32 Upper, int32 Lower, int32 End, const FVector& Where, const FVector& Pole)
{
	const FVector A = CS(Upper).GetLocation(), B = CS(Lower).GetLocation(), C = CS(End).GetLocation();
	const float L1 = (B - A).Size(), L2 = (C - B).Size();
	FVector Dir = Where - A;
	float D = Dir.Size();
	if (D < 1e-3f || L1 < 1e-3f || L2 < 1e-3f) { return; }
	Dir /= D;
	// Soft end: the joint never snaps straight.
	const float Full = L1 + L2, SoftFrom = Full * 0.94f;
	if (D > SoftFrom) { const float R = Full * 0.998f - SoftFrom; D = SoftFrom + R * (1.f - FMath::Exp(-(D - SoftFrom) / R)); }
	D = FMath::Max(D, FMath::Abs(L1 - L2) * 1.02f + 0.1f);
	const float X = (L1 * L1 - L2 * L2 + D * D) / (2.f * D), Y = FMath::Sqrt(FMath::Max(0.f, L1 * L1 - X * X));
	FVector Out = Pole - Dir * FVector::DotProduct(Pole, Dir);
	if (!Out.Normalize()) { Out = FVector::CrossProduct(Dir, FVector::UpVector).GetSafeNormal(); }
	const FVector Mid = A + Dir * X + Out * Y, Tip2 = A + Dir * D;
	Turn(Upper, FQuat::FindBetweenVectors(B - A, Mid - A));
	const FVector B2 = CS(Lower).GetLocation(), C2 = CS(End).GetLocation();
	Turn(Lower, FQuat::FindBetweenVectors(C2 - B2, Tip2 - B2));
}

void FAegisLocomotionProxy::Steps(FPoseContext& Output)
{
	struct FPick { const UAnimSequence* Anim; double Time; float W; };
	TArray<FPick, TInlineAllocator<14>> Picks;
	const UAegisLocomotionSet* S = In.Set;
	if (S->Idle) { Picks.Add({ S->Idle, FMath::Fmod(IdleTime, S->Idle->GetPlayLength()), FMath::Max(0.001f, 1.f - MoveWeight) * (1.f - AirWeight) }); }
	if (S->Air && AirWeight > 0.01f) { Picks.Add({ S->Air, FMath::Fmod(IdleTime, S->Air->GetPlayLength()), AirWeight }); }
	for (int32 g = 0; g < 3; ++g)
	{
		const FAegisLocoGait& G = g == 0 ? S->Walk : g == 1 ? S->Jog : S->Sprint;
		for (int32 d = 0; d < 4; ++d)
		{
			const FAegisLocoClip& C = G.Get(d);
			const float W = GaitW[g] * DirW[d] * MoveWeight * (1.f - AirWeight);
			if (C.Anim && W > 0.004f) { Picks.Add({ C.Anim, FMath::Frac(Phase / C.Strides + C.Land) * C.Anim->GetPlayLength(), W }); }
		}
	}
	float Total = 0.f;
	Output.ResetToRefPose();
	for (const FPick& P : Picks)
	{
		FPoseContext One(Output);
		One.ResetToRefPose();
		FAnimationPoseData Data(One);
		P.Anim->GetAnimationPose(Data, FAnimExtractContext(P.Time, false, {}, true));
		Total += P.W;
		const float A = P.W / Total;
		if (A >= 0.9999f) { Output.Pose.CopyBonesFrom(One.Pose); continue; }
		for (const FCompactPoseBoneIndex i : Output.Pose.ForEachBoneIndex()) { Output.Pose[i].BlendWith(One.Pose[i], A); }
	}
	Output.Pose.NormalizeRotations();
}

void FAegisLocomotionProxy::Hand(bool bRight, const FTransform& Where, const FVector& Pole)
{
	const int32 U = Idx[bRight ? UpperR : UpperL], L = Idx[bRight ? LowerR : LowerL], H = Idx[bRight ? HandR : HandL], Cl = Idx[bRight ? ClavR : ClavL];
	// The shoulder goes along with a far reach.
	const FVector A = CS(U).GetLocation(), To = Where.GetLocation() - A, C0 = CS(Cl).GetLocation();
	const float Len = (CS(L).GetLocation() - A).Size() + (CS(H).GetLocation() - CS(L).GetLocation()).Size();
	const float Far = Smooth((To.Size() / FMath::Max(1.f, Len) - 0.7f) / 0.45f);
	if (Far > 0.f)
	{
		const FQuat Full = FQuat::FindBetweenVectors(A - C0, Where.GetLocation() - C0);
		const float Angle = FMath::RadiansToDegrees(Full.GetAngle());
		Turn(Cl, FQuat::Slerp(FQuat::Identity, Full, Far * FMath::Min(1.f, 20.f / FMath::Max(1.f, Angle))));
	}
	Solve(U, L, H, Where.GetLocation(), Pole);
	SetCSRot(H, Where.GetRotation());
	// The forearm takes its share of the wrist's roll.
	const FBoneContainer& Req = GetRequiredBones();
	const FQuat Ref = Req.GetRefPoseTransform(FCompactPoseBoneIndex(H)).GetRotation();
	FQuat Swing, Twist;
	(Local[H].GetRotation() * Ref.Inverse()).ToSwingTwist(Local[H].GetLocation().GetSafeNormal(), Swing, Twist);
	const TArray<int32>& Tw = bRight ? TwistR : TwistL;
	for (int32 i = 0; i < Tw.Num(); ++i)
	{
		if (Tw[i] == INDEX_NONE) { continue; }
		const FQuat R = Req.GetRefPoseTransform(FCompactPoseBoneIndex(Tw[i])).GetRotation();
		Local[Tw[i]].SetRotation((FQuat::Slerp(FQuat::Identity, Twist, i == 0 ? 0.33f : 0.7f) * R).GetNormalized());
	}
}

void FAegisLocomotionProxy::Body(const FBoneContainer& Req)
{
	const UAegisLocomotionSet* S = In.Set;
	const float Sc = FMath::Max(0.01f, (float)In.MeshRel.GetScale3D().Z);
	const FQuat ToCS = In.MeshRel.GetRotation().Inverse();
	auto Dir = [&](const FVector& B) { return ToCS.RotateVector(B); };                   // body axes -> component, direction
	auto At = [&](const FVector& B) { return In.MeshRel.InverseTransformPosition(B); };    // body point (floor origin) -> component
	auto Conj = [&](const FQuat& B) { return ToCS * B * ToCS.Inverse(); };                 // a turn in body axes -> component
	const FVector Ahead = Dir(FVector::ForwardVector), RightV = Dir(FVector::RightVector);
	const float Free = 1.f - FMath::Clamp(SlotW[0] + SlotW[1] + SlotW[2], 0.f, 1.f);   // a montage takes over
	// A clip with the curve "FullBody" (falls, dying) owns the legs too: standing feet would press a lying body into the floor.
	const float FullFree = (1.f - FMath::Clamp(SlotW[1] + SlotW[2], 0.f, 1.f)) * (1.f - ClipOwnsBody);

	// ---- the move
	FAegisBodyKey K;
	const float Big = Sc / 1.72f;              // the keys are written for a man of 1.8 m
	FVector KeyHand = FVector::ZeroVector, KeyRight = FVector::ZeroVector;     // component space
	float KeyHandW = 0.f, KeyRightW = 0.f;     // 0 on the weapon .. 1 free
	const float M = In.MoveAlpha;
	auto EvalOne = [&](const FAegisBodyMove& Mv, float MoveT, FKeyValues& V, float& HandWL, float& HandWR)
	{
		const TArray<FAegisBodyKey>& Ks = Mv.Keys;
		const FVector ChestB = In.MeshRel.TransformPosition(CS(Idx[Spine5]).GetLocation());
		int32 A = 0;
		while (A + 2 < Ks.Num() && Ks[A + 1].Time <= MoveT) { ++A; }
		const int32 B = FMath::Min(A + 1, Ks.Num() - 1), P = FMath::Max(A - 1, 0), N = FMath::Min(B + 1, Ks.Num() - 1);
		auto Place = [&](EAegisBodySpace Space, const FVector& H, const FVector& Rest) -> FVector
		{
			if (Space == EAegisBodySpace::Target) { return In.HandTarget + H * Big; }
			if (Space == EAegisBodySpace::Floor) { return H * Big; }
			if (Space == EAegisBodySpace::Chest) { return ChestB + H * Big; }
			return Rest;
		};
		// Near the weapon: only the way there, the grip takes over. Without a weapon: where the clip has the hand.
		const FVector ClipL = In.MeshRel.TransformPosition(CS(Idx[HandL]).GetLocation()), ClipR = In.MeshRel.TransformPosition(CS(Idx[HandR]).GetLocation());
		auto HandOf = [&](const FAegisBodyKey& Q) { return Place(Q.Space, Q.Hand, In.bWeapon ? ChestB + FVector(38.f, 0.f, -8.f) + Q.Hand : ClipL); };
		auto RightOf = [&](const FAegisBodyKey& Q) { return Place(Q.RightSpace, Q.RightHand, ClipR); };
		const FVector Shoulder = ChestB + FVector(0.f, -18.f, 8.f) * Big, ShoulderR = ChestB + FVector(0.f, 18.f, 8.f) * Big;
		const FKeyValues VP = Flat(Ks[P], HandOf(Ks[P]), Shoulder, RightOf(Ks[P]), ShoulderR), VA = Flat(Ks[A], HandOf(Ks[A]), Shoulder, RightOf(Ks[A]), ShoulderR), VB = Flat(Ks[B], HandOf(Ks[B]), Shoulder, RightOf(Ks[B]), ShoulderR), VN = Flat(Ks[N], HandOf(Ks[N]), Shoulder, RightOf(Ks[N]), ShoulderR);
		const float T0 = Ks[A].Time, T1 = Ks[B].Time, H = FMath::Max(1e-3f, T1 - T0), U = FMath::Clamp((MoveT - T0) / H, 0.f, 1.f);
		for (int32 i = 0; i < KeyN; ++i)
		{
			// Monotone tangents: no overshoot, a held pose stays held.
			auto Slope = [&](float Y0, float Y1, float Y2, float Ta, float Tb, float Tc) -> float
			{
				const float D0 = (Y1 - Y0) / FMath::Max(1e-3f, Tb - Ta), D1 = (Y2 - Y1) / FMath::Max(1e-3f, Tc - Tb);
				return D0 * D1 <= 0.f ? 0.f : 2.f * D0 * D1 / (D0 + D1);
			};
			const float MA = P == A ? 0.f : Slope(VP[i], VA[i], VB[i], Ks[P].Time, T0, T1), MB = N == B ? 0.f : Slope(VA[i], VB[i], VN[i], T0, T1, Ks[N].Time);
			V[i] = FMath::CubicInterp(VA[i], MA * H, VB[i], MB * H, U);
		}
		HandWL = FMath::Lerp(Ks[A].Space == EAegisBodySpace::Weapon ? 0.f : 1.f, Ks[B].Space == EAegisBodySpace::Weapon ? 0.f : 1.f, Smooth(U));
		HandWR = FMath::Lerp(Ks[A].RightSpace == EAegisBodySpace::Weapon ? 0.f : 1.f, Ks[B].RightSpace == EAegisBodySpace::Weapon ? 0.f : 1.f, Smooth(U));
	};
	auto EvalMove = [&]()
	{
		if (M <= 0.f || In.Move.Keys.Num() == 0) { return; }
		FKeyValues V;
		float HandWL = 0.f, HandWR = 0.f;
		EvalOne(In.Move, In.MoveTime, V, HandWL, HandWR);
		if (In.PrevAlpha > 0.f && In.Prev.Keys.Num() > 1)
		{
			FKeyValues V0;
			float L0 = 0.f, R0 = 0.f;
			const float Pw = Smooth(In.PrevAlpha);
			EvalOne(In.Prev, In.PrevTime, V0, L0, R0);
			for (int32 i = 0; i < KeyN; ++i) { V[i] = FMath::Lerp(V[i], V0[i], Pw); }
			HandWL = FMath::Lerp(HandWL, L0, Pw); HandWR = FMath::Lerp(HandWR, R0, Pw);
		}
		KeyHand = At(FVector(V[0], V[1], V[2]));
		K.Fingers = FVector(V[3], V[4], V[5]); K.Palm = FVector(V[6], V[7], V[8]);
		K.Curl = V[9];
		K.Gun = FVector(V[10], V[11], V[12]) * M; K.GunTurn = FRotator(V[13] * M, V[14] * M, V[15] * M);
		K.Kneel = V[16] * M; K.Drop = V[17] * M; K.Torso = FVector(V[18], V[19], V[20]) * M; K.Head = FVector2D(V[21], V[22]) * M;
		KeyHandW = HandWL * M;
		KeyRight = At(FVector(V[23], V[24], V[25]));
		K.RightFingers = FVector(V[26], V[27], V[28]); K.RightPalm = FVector(V[29], V[30], V[31]); K.RightCurl = V[32];
		K.LeftFoot = FVector(V[33], V[34], V[35]) * (M * Big); K.RightFoot = FVector(V[36], V[37], V[38]) * (M * Big);
		KeyRightW = HandWR * M;
	};
	EvalMove();

	// ---- legs: where the feet have to be
	const FTransform FL0 = CS(Idx[FootL]), FR0 = CS(Idx[FootR]);
	const FVector KneeL = CS(Idx[CalfL]).GetLocation(), KneeR = CS(Idx[CalfR]).GetLocation(), HipL = CS(Idx[ThighL]).GetLocation(), HipR = CS(Idx[ThighR]).GetLocation();
	const FVector PelvisAt = CS(Idx[Pelvis]).GetLocation();
	FVector PL = FL0.GetLocation(), PR = FR0.GetLocation();
	FQuat QL = FL0.GetRotation(), QR = FR0.GetRotation();
	FVector PoleL = (KneeL - (HipL + PL) * 0.5f).GetSafeNormal() + Ahead * 0.6f, PoleR = (KneeR - (HipR + PR) * 0.5f).GetSafeNormal() + Ahead * 0.6f;
	const float Still = (1.f - MoveWeight) * (1.f - AirWeight) * FullFree;
	// A standing foot lies flat on the floor, the toes too: turned like in the clip, everything else from the reference pose.
	auto Flat = [&](int32 s, FVector& P, FQuat& Q)
	{
		if (Ball[s] == INDEX_NONE) { return; }
		const FVector Toe = CS(Ball[s]).GetLocation() - P;
		const float Turned = FMath::RadiansToDegrees(FMath::Atan2(Toe.Y, Toe.X) - FMath::Atan2(RefToe[s].Y, RefToe[s].X));
		const FVector ToeDir = Toe.GetSafeNormal2D();
		const FQuat Level = Tip(ToeDir, -S->FootPitch) * FRotator(0.f, Turned, 0.f).Quaternion() * RefFoot[s].GetRotation();
		const FQuat ToeQ = Level.Inverse() * Tip(ToeDir, S->ToeBend) * Level * GetRequiredBones().GetRefPoseTransform(FCompactPoseBoneIndex(Ball[s])).GetRotation();
		const FQuat ClipToe = Q.Inverse() * Tip(ToeDir, S->ToeBend * 0.7f) * Q * Local[Ball[s]].GetRotation();   // the clips carry the same curl
		Q = FQuat::Slerp(Q, Level, Still);
		const float AnkleZ = RefFoot[s].GetLocation().Z - S->AnkleDrop / Sc;
		P.Z = FMath::Lerp(P.Z, AnkleZ, Still);
		// The sole never goes through the floor: a rolling foot stands on its ball.
		const FVector ToBall = Local[Ball[s]].GetLocation();
		const float Low = AnkleZ + Level.RotateVector(ToBall).Z - (P.Z + Q.RotateVector(ToBall).Z);
		P.Z += FMath::Max(0.f, FMath::Max(Low, AnkleZ - 1.f / Sc - P.Z)) * (1.f - AirWeight);
		Local[Ball[s]].SetRotation(FQuat::Slerp(ClipToe, ToeQ, Still).GetNormalized());
	};
	Flat(0, PL, QL); Flat(1, PR, QR);
	const float StepL = Smooth(In.TurnStep * 2.f), StepR = Smooth(In.TurnStep * 2.f - 1.f);
	const FVector Under(PelvisAt.X, PelvisAt.Y, 0.f);
	{
		const FQuat TL = YawQ(In.FeetYaw * (1.f - StepL) * Still), TR = YawQ(In.FeetYaw * (1.f - StepR) * Still);
		PL = Under + TL.RotateVector(PL - Under) + FVector(0, 0, 9.f / Sc * FMath::Sin(PI * FMath::Clamp(In.TurnStep * 2.f, 0.f, 1.f)) * Still);
		PR = Under + TR.RotateVector(PR - Under) + FVector(0, 0, 9.f / Sc * FMath::Sin(PI * FMath::Clamp(In.TurnStep * 2.f - 1.f, 0.f, 1.f)) * Still);
		QL = TL * QL; QR = TR * QR; PoleL = TL.RotateVector(PoleL); PoleR = TR.RotateVector(PoleR);
	}
	const float Kneel = Smooth(FMath::Max(K.Kneel, In.Kneel * (1.f - MoveWeight))) * (1.f - AirWeight) * FullFree;
	const float Thigh = (KneeR - HipR).Size();
	if (Kneel > 0.f)
	{
		const float AnkleZ = RefFoot[0].GetLocation().Z - S->AnkleDrop / Sc;
		const FVector KL = Under + Dir(S->KneelLeftFoot) / Sc + FVector(0, 0, AnkleZ), KR = Under + Dir(S->KneelRightFoot) / Sc + FVector(0, 0, AnkleZ);
		const float Arc = FMath::Sin(PI * Kneel) * 5.f / Sc;
		PL = FMath::Lerp(PL, KL + FVector(0, 0, Arc), Kneel);
		PR = FMath::Lerp(PR, KR + FVector(0, 0, Arc), Kneel);
		const FQuat Tuck = FQuat::FindBetweenNormals(Ahead, (Ahead * 0.35f - FVector::UpVector).GetSafeNormal());
		QR = FQuat::Slerp(QR, Tuck * QR, Kneel);
		PoleL = FMath::Lerp(PoleL, Ahead + FVector::UpVector * 0.6f - RightV * 0.12f, Kneel);
		PoleR = FMath::Lerp(PoleR, Ahead + FVector::UpVector * 0.1f + RightV * 0.1f, Kneel);
	}
	PL += Dir(K.LeftFoot) * (FullFree / Sc); PR += Dir(K.RightFoot) * (FullFree / Sc);
	const float Flying = Smooth(In.Flight) * FullFree;
	if (Flying > 0.f)
	{
		// They hang under the hips and trail a little, the right one bent; toes down.
		const float Leg = (KneeR - HipR).Size() + (FR0.GetLocation() - KneeR).Size(), W1 = FMath::Sin(IdleTime * 1.7f), W2 = FMath::Sin(IdleTime * 1.3f + 1.f);
		const FVector Down(0, 0, K.Drop * Big / Sc);
		PL = FMath::Lerp(PL, HipL - Down + Dir(FVector(-0.10f + 0.03f * W1, -0.05f, -0.955f)) * Leg + Dir(K.LeftFoot) / Sc, Flying);
		PR = FMath::Lerp(PR, HipR - Down + Dir(FVector(-0.30f + 0.03f * W2, 0.03f, -0.74f)) * Leg + Dir(K.RightFoot) / Sc, Flying);
		QL = FQuat::Slerp(QL, Tip(Ahead, 48.f) * RefFoot[0].GetRotation(), Flying); QR = FQuat::Slerp(QR, Tip(Ahead, 66.f) * RefFoot[1].GetRotation(), Flying);
		PoleL = FMath::Lerp(PoleL, Ahead - RightV * 0.1f, Flying); PoleR = FMath::Lerp(PoleR, Ahead + RightV * 0.18f, Flying);
	}
	const float GroundW = (1.f - AirWeight) * (1.f - Flying);
	PL.Z += In.GroundL * GroundW / Sc; PR.Z += In.GroundR * GroundW / Sc;

	// ---- hips
	float Drop = (S->CrouchDrop * In.Crouch * (1.f - Kneel) + K.Drop * Big) / Sc;
	Drop = FMath::Lerp(Drop, HipR.Z - (Thigh + 5.f / Sc), Kneel);
	Drop -= FMath::Min(0.f, FMath::Min(In.GroundL, In.GroundR)) * GroundW / Sc;
	Drop *= FullFree;
	const FVector LeanDir = Dir(In.Lean.GetSafeNormal2D());
	const float LeanDeg = FMath::Min(S->LeanMax, In.Lean.Size2D() * 0.001f * S->LeanPerAccel) * FullFree;
	const FQuat LeanQ = Tip(LeanDir, LeanDeg);
	const float PelvisYaw = In.FeetYaw * (1.f - Smooth(In.TurnStep)) * 0.55f * Still;
	{
		const FTransform P = CS(Idx[Pelvis]);
		const int32 Pp = Parent[Idx[Pelvis]];
		const FTransform PT = Pp >= 0 ? CS(Pp) : FTransform::Identity;
		const FVector NewAt = P.GetLocation() - FVector(0, 0, Drop) - Ahead * (S->CrouchBend * In.Crouch * 0.35f / Sc) + LeanDir * (LeanDeg * 0.35f / Sc);
		Local[Idx[Pelvis]].SetLocation(PT.InverseTransformPosition(NewAt));
		SetCSRot(Idx[Pelvis], LeanQ * YawQ(PelvisYaw) * P.GetRotation());
	}
	Solve(Idx[ThighL], Idx[CalfL], Idx[FootL], PL, PoleL); SetCSRot(Idx[FootL], QL);
	Solve(Idx[ThighR], Idx[CalfR], Idx[FootR], PR, PoleR); SetCSRot(Idx[FootR], QR);

	// ---- torso: aim, bend, what the move wants
	const float Aim = In.AimAlpha * Free;
	float Undo = 0.f;
	if (S->Square > 0.f && M > 0.f)
	{
		const FVector Across0 = (CS(Idx[UpperR]).GetLocation() - CS(Idx[UpperL]).GetLocation()).GetSafeNormal2D();
		Undo = -S->Square * M * FMath::Clamp(FMath::RadiansToDegrees(FMath::Atan2(FVector::DotProduct(Across0, -Ahead), FVector::DotProduct(Across0, RightV))), -80.f, 80.f);
	}
	const FQuat Bend = Conj(YawQ(In.AimYaw * Aim + K.Torso.Y + Undo)) * YawQ(-PelvisYaw)
		* Tip(Ahead, S->CrouchBend * In.Crouch * (1.f - Kneel) + K.Torso.X - In.AimPitch * Aim * 0.55f + Aim * 5.f) * Tip(RightV, K.Torso.Z);
	for (int32 b : { Spine1, Spine2, Spine3, Spine4, Spine5 }) { Turn(Idx[b], FQuat::Slerp(FQuat::Identity, Bend, 0.2f)); }

	// ---- head
	{
		const float LookW = In.LookAlpha * (1.f - Aim);
		const float Bow = S->CrouchBend * In.Crouch * (1.f - Kneel) + K.Torso.X;
		const FQuat Q = Conj(YawQ((In.LookYaw - K.Torso.Y) * LookW + K.Head.Y)) * Tip(Ahead, K.Head.X - In.LookPitch * LookW - Bow * 0.6f - In.AimPitch * Aim * 0.45f - Aim * 5.f);
		Turn(Idx[Neck1], FQuat::Slerp(FQuat::Identity, Q, 0.25f)); Turn(Idx[Neck2], FQuat::Slerp(FQuat::Identity, Q, 0.25f)); Turn(Idx[Head], FQuat::Slerp(FQuat::Identity, Q, 0.5f));
	}
	if (Free <= 0.f || (!In.bWeapon && KeyHandW <= 0.f && KeyRightW <= 0.f)) { return; }

	// ---- weapon and hands
	EvalMove();   // again: the chest has moved, the hand goes with it
	const TArray<FTransform> Before = Free < 1.f ? Local : TArray<FTransform>();
	const FVector PoleArmR = Dir(FVector(-0.35f, 0.75f, -1.f)), PoleArmL = Dir(FVector(0.05f, -0.55f, -1.f)), PoleFreeL = Dir(FVector(-0.35f, -0.75f, -1.f));
	FTransform LeftT = CS(Idx[HandL]), RightT = CS(Idx[HandR]);
	if (In.bWeapon)
	{
		const FVector Chest = CS(Idx[Spine5]).GetLocation();
		// How far the clip itself has turned the shoulders from straight ahead: the carried weapon goes along with half of it.
		const FVector Across = (CS(Idx[UpperR]).GetLocation() - CS(Idx[UpperL]).GetLocation()).GetSafeNormal2D();
		const float Sway = FMath::Clamp(FMath::RadiansToDegrees(FMath::Atan2(FVector::DotProduct(Across, -Ahead), FVector::DotProduct(Across, RightV))), -50.f, 50.f);
		const FVector CarryAt = FMath::Lerp(FMath::Lerp(S->Ready.Location, S->Run.Location, In.RunAlpha), S->Aim.Location, Aim);
		const FQuat CarryQ = FQuat::Slerp(FQuat::Slerp(S->Ready.Rotation.Quaternion(), S->Run.Rotation.Quaternion(), In.RunAlpha), S->Aim.Rotation.Quaternion(), Aim);
		const FQuat Point = YawQ(FMath::Lerp(-Sway * 0.5f, In.AimYaw, Aim) + K.Torso.Y) * FQuat(FRotator(In.AimPitch * Aim - K.Torso.X * 0.6f * (1.f - Aim), 0.f, 0.f));   // body axes
		const FQuat GunB = Point * CarryQ * K.GunTurn.Quaternion() * FQuat(FRotator(S->Kick.Y * In.Kick, 0.f, 0.f));
		const FVector GunAt = Chest + Dir(Point.RotateVector(CarryAt + K.Gun) - GunB.RotateVector(FVector(S->Kick.X * In.Kick, 0, 0))) / Sc;
		const FTransform Gun(ToCS * GunB * YawQ(-90.f), GunAt, FVector(1.f / Sc));     // model: barrel along +Y
		auto OnGun = [&](const FTransform& G) { return FTransform(Gun.GetRotation() * G.GetRotation(), Gun.TransformPosition(G.GetLocation())); };
		RightT = OnGun(In.GripR); LeftT = OnGun(In.GripL);
	}
	// One hand: where it was, pulled to the key by its weight; then the wrist and the fingers.
	auto Free1 = [&](bool bRight, FTransform T, float W, const FVector& KeyAt, const FVector& Fingers, const FVector& Palm, float CurlTo)
	{
		bool bFist = false;
		if (W > 0.f)
		{
			// Fingers and palm -> bone axes of this skeleton, from the reference pose (left hand: thumb = back x fingers).
			FVector Fi = Dir(Fingers).GetSafeNormal(), Pa = Dir(Palm);
			Pa = (Pa - Fi * FVector::DotProduct(Pa, Fi)).GetSafeNormal();
			const FReferenceSkeleton& RS = Req.GetReferenceSkeleton();
			const int32 Mid = RS.FindBoneIndex(bRight ? TEXT("middle_01_r") : TEXT("middle_01_l")), Ind = RS.FindBoneIndex(bRight ? TEXT("index_01_r") : TEXT("index_01_l")), Pin = RS.FindBoneIndex(bRight ? TEXT("pinky_01_r") : TEXT("pinky_01_l"));
			FQuat Rot = T.GetRotation();
			if (Mid != INDEX_NONE && Ind != INDEX_NONE && Pin != INDEX_NONE)
			{
				const FName HandN(bRight ? TEXT("hand_r") : TEXT("hand_l"));
				auto InHand = [&](int32 b) { FTransform X = RS.GetRefBonePose()[b]; for (int32 p = RS.GetParentIndex(b); p != INDEX_NONE && RS.GetBoneName(p) != HandN; p = RS.GetParentIndex(p)) { X = X * RS.GetRefBonePose()[p]; } return X.GetLocation(); };
				FVector F = InHand(Mid).GetSafeNormal(), Th = InHand(Ind) - InHand(Pin);
				// Some generated bodies were made with a closed fist: its knuckles say nothing. The bone itself: fingers -Y, thumb -X (left +X).
				bFist = -F.Y < 0.85f || Th.X * (bRight ? -1.f : 1.f) < 0.3f * Th.Size();
				if (bFist) { F = FVector(0, -1, 0); Th = FVector(bRight ? -1.f : 1.f, 0, 0); }
				const FVector Back = (bRight ? FVector::CrossProduct(Th, F) : FVector::CrossProduct(F, Th)).GetSafeNormal();
				Rot = FRotationMatrix::MakeFromXY(Fi, -Pa).ToQuat() * FRotationMatrix::MakeFromXY(F, Back).ToQuat().Inverse();
			}
			T.SetLocation(FMath::Lerp(T.GetLocation(), KeyAt, W));
			T.SetRotation(FQuat::Slerp(T.GetRotation(), Rot, W).GetNormalized());
		}
		Hand(bRight, T, bRight ? PoleArmR : FMath::Lerp(PoleFreeL, PoleArmL, In.bWeapon ? 1.f : 0.f));
		if (W <= 0.f) { return; }
		{
			// A wrist bends about 50 degrees, not more: what is left over goes back toward the forearm.
			const int32 H = Idx[bRight ? HandR : HandL], L = Idx[bRight ? LowerR : LowerL];
			const FVector Fi = Dir(Fingers).GetSafeNormal(), Fore = (CS(H).GetLocation() - CS(L).GetLocation()).GetSafeNormal();
			const float Off = FMath::Acos(FMath::Clamp((float)FVector::DotProduct(Fi, Fore), -1.f, 1.f)), Most = FMath::DegreesToRadians(50.f);
			const FVector Axis = FVector::CrossProduct(Fi, Fore).GetSafeNormal();
			if (Off > Most && !Axis.IsNearlyZero()) { SetCSRot(H, FQuat(Axis, (Off - Most) * W) * CS(H).GetRotation()); }
		}
		const float Curl = FMath::Lerp(1.f, CurlTo, W);
		if (FMath::IsNearlyEqual(Curl, 1.f, 0.01f) && !bFist) { return; }
		for (int32 b : bRight ? FingersR : FingersL)
		{
			const FQuat R = Req.GetRefPoseTransform(FCompactPoseBoneIndex(b)).GetRotation();
			FQuat D = (Local[b].GetRotation() * R.Inverse()).GetNormalized();
			D.EnforceShortestArcWith(FQuat::Identity);
			FVector Ax; float An; D.ToAxisAndAngle(Ax, An);
			Local[b].SetRotation((FQuat(Ax, bFist ? FMath::Min(An, 0.25f) : FMath::Clamp(An * Curl, 0.f, 1.5f)) * R).GetNormalized());
		}
	};
	if (In.bWeapon || KeyRightW > 0.f) { Free1(true, RightT, In.bWeapon ? 0.f : KeyRightW, KeyRight, K.RightFingers, K.RightPalm, K.RightCurl); }
	if (In.bWeapon || KeyHandW > 0.f) { Free1(false, LeftT, KeyHandW, KeyHand, K.Fingers, K.Palm, K.Curl); }
	if (Free < 1.f)
	{
		for (int32 b = 0; b < Local.Num(); ++b) { Local[b].SetRotation(FQuat::Slerp(Before[b].GetRotation(), Local[b].GetRotation(), Free).GetNormalized()); }
	}
}

bool FAegisLocomotionProxy::Evaluate(FPoseContext& Output)
{
	if (!In.Set || !bBones) { Output.ResetToRefPose(); return true; }
	Steps(Output);
	for (int32 i = 0; i < 3; ++i)
	{
		if (SlotW[i] <= ZERO_ANIMWEIGHT_THRESH) { continue; }
		FPoseContext Src(Output);
		Src.Pose.CopyBonesFrom(Output.Pose);
		Src.Curve.CopyFrom(Output.Curve);
		const FAnimationPoseData From(Src);
		FAnimationPoseData To(Output);
		SlotEvaluatePose(GSlots[i], From, SlotSrc[i], To, SlotW[i], SlotTotal[i]);
	}
	static const FName FullBodyCurve(TEXT("FullBody"));
	ClipOwnsBody = FMath::Clamp(Output.Curve.Get(FullBodyCurve), 0.f, 1.f);
	const FBoneContainer& Req = Output.Pose.GetBoneContainer();
	Local.SetNumUninitialized(Output.Pose.GetNumBones());
	for (const FCompactPoseBoneIndex i : Output.Pose.ForEachBoneIndex()) { Local[i.GetInt()] = Output.Pose[i]; }
	if (Parent.Num() == Local.Num())
	{
		Body(Req);
		if (In.Flight > 0.01f && !In.Tilt.IsIdentity(1e-3f))
		{
			const FQuat ToCS = In.MeshRel.GetRotation().Inverse(), T = FQuat::Slerp(FQuat::Identity, In.Tilt, Smooth(In.Flight));
			SetCSRot(Idx[Pelvis], ToCS * T * ToCS.Inverse() * CS(Idx[Pelvis]).GetRotation());
		}
		for (const FCompactPoseBoneIndex i : Output.Pose.ForEachBoneIndex()) { Output.Pose[i] = Local[i.GetInt()]; }
		Output.Pose.NormalizeRotations();
	}
	return true;
}

// ---------------------------------------------------------------- Instance (game thread)

FTransform UAegisLocomotionAnim::SetWeapon(const UAegisWeaponData* Data)
{
	const USkeletalMeshComponent* C = GetSkelMeshComponent();
	const USkeletalMesh* Mesh = C ? C->GetSkeletalMeshAsset() : nullptr;
	In.bWeapon = Data && Mesh;
	if (!In.bWeapon) { return FTransform::Identity; }
	const FReferenceSkeleton& RS = Mesh->GetRefSkeleton();
	const float Sc = FMath::Max(0.01f, (float)C->GetRelativeScale3D().X);
	auto Grip = [&](const TCHAR* Side, const FTransform& FP, bool bRight) -> FTransform
	{
		const FName HandN(*FString::Printf(TEXT("hand_%s"), Side));
		auto InHand = [&](const TCHAR* B) -> FVector
		{
			const int32 i = RS.FindBoneIndex(*FString::Printf(TEXT("%s_%s"), B, Side));
			if (i == INDEX_NONE) { return FVector::ZeroVector; }
			FTransform T = RS.GetRefBonePose()[i];
			for (int32 p = RS.GetParentIndex(i); p != INDEX_NONE && RS.GetBoneName(p) != HandN; p = RS.GetParentIndex(p)) { T = T * RS.GetRefBonePose()[p]; }
			return T.GetLocation();
		};
		const FVector F = InHand(TEXT("middle_01")).GetSafeNormal(), Th = InHand(TEXT("index_01")) - InHand(TEXT("pinky_01"));
		const FVector Back = (bRight ? FVector::CrossProduct(Th, F) : FVector::CrossProduct(F, Th)).GetSafeNormal();
		// First-person bones: fingers -X, back of the hand -Y on the right, the other way round on the left.
		const FVector FF = FP.GetRotation().RotateVector(FVector(bRight ? -1.f : 1.f, 0, 0)), FB = FP.GetRotation().RotateVector(FVector(0, bRight ? -1.f : 1.f, 0));
		const FQuat R = FRotationMatrix::MakeFromXY(FF, FB).ToQuat() * FRotationMatrix::MakeFromXY(F, Back).ToQuat().Inverse();
		return FTransform(R, FP.GetLocation());
	};
	In.GripR = Grip(TEXT("r"), Data->RightHandGrip, true);
	In.GripL = Grip(TEXT("l"), Data->LeftHandGrip, false);
	// The model on the hand bone: scale 1 in the world, the hand is Sc times bigger than its bone space.
	const FQuat Inv = In.GripR.GetRotation().Inverse();
	return FTransform(Inv, Inv.RotateVector(-In.GripR.GetLocation()) / Sc, FVector(1.f / Sc));
}

void UAegisLocomotionAnim::SetAim(bool bAim, FVector Point)
{
	bWantAim = bAim;
	if (bAim) { AimPoint = Point; }
}

bool UAegisLocomotionAnim::PlayMove(FName Name, float Time)
{
	const FAegisBodyMove* M = In.Set ? In.Set->Moves.Find(Name) : nullptr;
	if (!M || M->Keys.Num() < 2) { return false; }
	if (In.MoveAlpha > 0.02f && In.Move.Keys.Num() > 1) { In.Prev = In.Move; In.PrevTime = In.MoveTime; In.PrevAlpha = 1.f; }
	else { In.PrevAlpha = 0.f; }
	In.Move = *M;
	In.MoveTime = 0.f;
	MoveName = Name;
	MoveRate = Time > 0.f ? M->Length() / Time : 1.f;
	bMovePlaying = true;
	return true;
}

void UAegisLocomotionAnim::StopMove(FName Name)
{
	if (Name.IsNone() || Name == MoveName) { bMovePlaying = false; }
}

void UAegisLocomotionAnim::NativeUpdateAnimation(float Dt)
{
	Super::NativeUpdateAnimation(Dt);
	const USkeletalMeshComponent* Mesh = GetSkelMeshComponent();
	const AActor* Owner = GetOwningActor();
	if (!Mesh || !Owner || !In.Set || Dt <= 0.f) { return; }
	const ACharacter* Me = Cast<ACharacter>(Owner);
	const FTransform Body(Owner->GetActorRotation().Yaw == 0.f ? FQuat::Identity : FRotator(0.f, Owner->GetActorRotation().Yaw, 0.f).Quaternion(), Owner->GetActorLocation() + FVector(0, 0, Mesh->GetRelativeLocation().Z));
	In.MeshRel = FTransform(Mesh->GetRelativeRotation(), FVector(Mesh->GetRelativeLocation().X, Mesh->GetRelativeLocation().Y, 0.f), Mesh->GetRelativeScale3D());
	const FVector V = Owner->GetVelocity();
	In.Velocity = Body.InverseTransformVectorNoScale(V);
	const FVector Acc = Body.InverseTransformVectorNoScale((V - LastVelocity) / Dt);
	LastVelocity = V;
	if (bFirst) { bFirst = false; LastYaw = Owner->GetActorRotation().Yaw; return; }
	In.Lean = FMath::Lerp(FVector(Acc.X, Acc.Y, 0.f).GetClampedToMaxSize(4000.f), In.Lean, FMath::Pow(0.5f, Dt / 0.10f));
	In.bAir = Me && Me->GetCharacterMovement() && Me->GetCharacterMovement()->IsFalling();
	In.Flight = Damp(In.Flight, FlightWant, Dt, 0.11f);
	In.bAir |= FlightWant > 0.5f;
	In.Crouch = Damp(In.Crouch, bCrouch ? 1.f : 0.f, Dt, 0.07f);
	In.Kneel = Damp(In.Kneel, bKneel ? 1.f : 0.f, Dt, 0.085f);
	In.Kick = Damp(In.Kick, 0.f, Dt, 0.035f);
	const float Speed = In.Velocity.Size2D();
	In.RunAlpha = Damp(In.RunAlpha, Smooth((Speed - 330.f) / 200.f), Dt, 0.09f);

	// Aim and look angles from the chest, body axes.
	auto Angles = [&](const FVector& Point, float& Yaw, float& Pitch, float Half, float YawMax, float PitchMax)
	{
		const FVector L = Body.InverseTransformVectorNoScale(Point - (Body.GetLocation() + FVector(0, 0, bCrouch ? 100.f : 135.f)));
		const float Y = FMath::RadiansToDegrees(FMath::Atan2(L.Y, L.X)), P = FMath::RadiansToDegrees(FMath::Atan2(L.Z, L.Size2D()));
		Yaw = Damp(Yaw, FMath::Clamp(Y, -YawMax, YawMax), Dt, Half);
		Pitch = Damp(Pitch, FMath::Clamp(P, -PitchMax, PitchMax), Dt, Half);
	};
	if (bWantAim) { Angles(AimPoint, In.AimYaw, In.AimPitch, 0.045f, 75.f, 60.f); }
	In.AimAlpha = Damp(In.AimAlpha, bWantAim ? 1.f : 0.f, Dt, bWantAim ? 0.06f : 0.10f);
	if (bWantLook) { Angles(LookPoint, In.LookYaw, In.LookPitch, 0.09f, 70.f, 35.f); }
	In.LookAlpha = Damp(In.LookAlpha, bWantLook ? 1.f : 0.f, Dt, 0.12f);

	// Turning on the spot: the feet stay, then step after the body.
	const float Yaw = Owner->GetActorRotation().Yaw, DYaw = FMath::FindDeltaAngleDegrees(LastYaw, Yaw);
	LastYaw = Yaw;
	if (Speed > 40.f || In.bAir || FMath::Abs(DYaw) > 60.f)
	{
		In.FeetYaw = Damp(In.FeetYaw, 0.f, Dt, 0.05f);
		In.TurnStep = 0.f; bTurning = false;
	}
	else
	{
		In.FeetYaw = FMath::Clamp(In.FeetYaw - DYaw, -95.f, 95.f);
		if (!bTurning && FMath::Abs(In.FeetYaw) > In.Set->TurnAngle) { bTurning = true; TurnClock = 0.f; }
		if (bTurning)
		{
			TurnClock += Dt;
			In.TurnStep = FMath::Clamp(TurnClock / In.Set->TurnTime, 0.f, 1.f);
			if (In.TurnStep >= 1.f) { bTurning = false; In.TurnStep = 0.f; In.FeetYaw = 0.f; }
		}
	}

	// The move's clock.
	if (bMovePlaying)
	{
		In.MoveTime += Dt * MoveRate;
		if (In.Move.LoopEnd > In.Move.LoopStart && In.MoveTime >= In.Move.LoopEnd) { In.MoveTime = In.Move.LoopStart + FMath::Fmod(In.MoveTime - In.Move.LoopStart, In.Move.LoopEnd - In.Move.LoopStart); }
		else if (In.MoveTime >= In.Move.Length()) { bMovePlaying = false; }
	}
	In.MoveAlpha = FMath::FInterpConstantTo(In.MoveAlpha, bMovePlaying ? 1.f : 0.f, Dt, 1.f / FMath::Max(0.02f, bMovePlaying ? In.Move.BlendIn : In.Move.BlendOut));
	In.PrevAlpha = FMath::FInterpConstantTo(In.PrevAlpha, 0.f, Dt, 1.f / FMath::Max(0.02f, In.Move.BlendIn));
	In.HandTarget = Body.InverseTransformPositionNoScale(HandPoint);
	UpdateGround(Dt);
}

void UAegisLocomotionAnim::UpdateGround(float Dt)
{
	const USkeletalMeshComponent* Mesh = GetSkelMeshComponent();
	const AActor* Owner = GetOwningActor();
	float L = 0.f, R = 0.f;
	if (!In.bAir && Mesh->WasRecentlyRendered(0.3f) && Mesh->DoesSocketExist(TEXT("foot_l")))
	{
		const float Floor = Owner->GetActorLocation().Z + Mesh->GetRelativeLocation().Z;
		FCollisionQueryParams Q(SCENE_QUERY_STAT(EmreFeet), false, Owner);
		auto Under = [&](const TCHAR* Bone) -> float
		{
			const FVector P = Mesh->GetSocketLocation(Bone);
			FHitResult H;
			if (GetWorld()->LineTraceSingleByChannel(H, FVector(P.X, P.Y, Floor + 45.f), FVector(P.X, P.Y, Floor - 45.f), ECC_Visibility, Q) && !Cast<APawn>(H.GetActor()) && H.ImpactNormal.Z > 0.6f)
			{
				return FMath::Clamp(H.ImpactPoint.Z - Floor, -28.f, 30.f);
			}
			return 0.f;
		};
		L = Under(TEXT("foot_l")); R = Under(TEXT("foot_r"));
	}
	In.GroundL = Damp(In.GroundL, L, Dt, 0.05f);
	In.GroundR = Damp(In.GroundR, R, Dt, 0.05f);
}
