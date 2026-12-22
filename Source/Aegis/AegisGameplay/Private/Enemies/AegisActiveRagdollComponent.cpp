// GDD §19.3 Ragdoll, revision 2 (see AegisActiveRagdollComponent.h)

#include "Enemies/AegisActiveRagdollComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Engine/World.h"
#include "PhysicsEngine/BodyInstance.h"
#include "PhysicsEngine/BodySetup.h"
#include "AegisGameplay.h"

// Share of a grown body's weight per part, kg (the capsule volumes made a hand as heavy as a shin).
static float HumanMass(const FName Bone)
{
	static const TMap<FName, float> Kg = {
		{ TEXT("pelvis"), 13.f }, { TEXT("spine_01"), 10.f }, { TEXT("spine_03"), 13.f }, { TEXT("spine_05"), 11.f }, { TEXT("head"), 6.f },
		{ TEXT("upperarm_l"), 3.2f }, { TEXT("upperarm_r"), 3.2f }, { TEXT("lowerarm_l"), 2.4f }, { TEXT("lowerarm_r"), 2.4f }, { TEXT("hand_l"), 1.2f }, { TEXT("hand_r"), 1.2f },
		{ TEXT("thigh_l"), 9.5f }, { TEXT("thigh_r"), 9.5f }, { TEXT("calf_l"), 4.6f }, { TEXT("calf_r"), 4.6f }, { TEXT("foot_l"), 2.f }, { TEXT("foot_r"), 2.f } };
	const float* Found = Kg.Find(Bone);
	return Found ? *Found : 0.f;
}

UAegisActiveRagdollComponent::UAegisActiveRagdollComponent()
{
	PrimaryComponentTick.bCanEverTick = true;
	PrimaryComponentTick.bStartWithTickEnabled = false;
	PrimaryComponentTick.TickGroup = TG_PostPhysics;
}

void UAegisActiveRagdollComponent::Begin(USkeletalMeshComponent* InMesh, const FAegisActiveRagdollTuning& InTuning, const FVector& WoundPoint, bool bHasWound, float PushSpeed, bool bInstant)
{
	Mesh = InMesh;
	Tuning = InTuning;
	if (!Mesh || Mesh->Bodies.Num() == 0)
	{
		return;
	}
	Age = 0.f;
	SlowFor = 0.f;
	GuardHits = 0;
	GuardSkip = 2;   // the death push arrives with the first physics steps
	PushLimit = PushSpeed + 90.f;
	LastMuscle = LastCalm = -1.f;
	bSettled = false;
	bRunning = true;
	MuscleScale = bInstant ? 0.35f : 1.f;
	MuscleSeconds = FMath::Max(0.05f, Tuning.MuscleTime / (bInstant ? Tuning.InstantDeathFactor : 1.f));
	bBalance = !bInstant && PushSpeed <= Tuning.BalanceMaxSpeed && Tuning.BalanceShare > 0.f;
	TotalMass = 0.f;
	for (FBodyInstance* Body : Mesh->Bodies)
	{
		if (Body && Body->IsValidBodyInstance())
		{
			const float Kg = Body->GetBodySetup() ? HumanMass(Body->GetBodySetup()->BoneName) : 0.f;
			if (Kg > 0.f)
			{
				Body->SetMassOverride(Kg, true);
				Body->UpdateMassProperties();
			}
			TotalMass += Body->GetBodyMass();
			Body->SetMaxDepenetrationVelocity(120.f);
		}
	}
	FHitResult Floor;
	const FVector Hip = Mesh->GetBoneLocation(TEXT("pelvis"));
	StandHeight = 95.f;
	FCollisionQueryParams Params(SCENE_QUERY_STAT(AegisRagdollFloor), false, GetOwner());
	if (GetWorld()->LineTraceSingleByObjectType(Floor, Hip, Hip - FVector(0.f, 0.f, 200.f), FCollisionObjectQueryParams(FCollisionObjectQueryParams::AllStaticObjects), Params))
	{
		StandHeight = FMath::Max(40.f, Floor.Distance);
	}
	else
	{
		bBalance = false;   // dying in the air: nothing to stand on
	}

	// The nearer hand reaches for a wound on the trunk.
	ReachHand = NAME_None;
	WoundBone = NAME_None;
	if (bHasWound && !bInstant && Tuning.WoundReach > 0.f)
	{
		float Best = TNumericLimits<float>::Max();
		for (const FName Bone : { FName(TEXT("pelvis")), FName(TEXT("spine_01")), FName(TEXT("spine_03")) })
		{
			const float D = Mesh->GetBoneIndex(Bone) != INDEX_NONE ? FVector::DistSquared(Mesh->GetBoneLocation(Bone), WoundPoint) : Best;
			if (D < Best) { Best = D; WoundBone = Bone; }
		}
		if (Best < FMath::Square(45.f) && WoundBone != NAME_None)
		{
			WoundLocal = Mesh->GetSocketTransform(WoundBone).InverseTransformPosition(WoundPoint);
			const FVector L = Mesh->GetBoneLocation(TEXT("hand_l")), R = Mesh->GetBoneLocation(TEXT("hand_r"));
			ReachHand = FVector::DistSquared(L, WoundPoint) < FVector::DistSquared(R, WoundPoint) ? TEXT("hand_l") : TEXT("hand_r");
			if (Mesh->IsBoneHiddenByName(TEXT("upperarm_l")) && ReachHand == TEXT("hand_l")) { ReachHand = TEXT("hand_r"); }
			if (Mesh->IsBoneHiddenByName(TEXT("upperarm_r")) && ReachHand == TEXT("hand_r")) { ReachHand = NAME_None; }
		}
	}

	Mesh->bPauseAnims = false;
	Mesh->bUpdateJointsFromAnimation = true;
	Mesh->SetAllMotorsAngularPositionDrive(true, true);
	Mesh->SetAllMotorsAngularVelocityDrive(true, true);
	ApplyMuscles(1.f);
	SetDamping(Tuning.LinearDamping, Tuning.AngularDamping);
	MeasureBodies(LastVelocity, LastFastest);
	LastSpread = 400.f;
	SetComponentTickEnabled(true);
}

void UAegisActiveRagdollComponent::Stop()
{
	if (Mesh)
	{
		Mesh->bPauseAnims = false;
		Mesh->bUpdateJointsFromAnimation = false;
		Mesh->SetAllMotorsAngularPositionDrive(false, false);
		Mesh->SetAllMotorsAngularVelocityDrive(false, false);
	}
	bRunning = false;
	bSettled = false;
	SetComponentTickEnabled(false);
}

void UAegisActiveRagdollComponent::Disturb()
{
	if (!Mesh || (!bRunning && !bSettled))
	{
		return;
	}
	Age = FMath::Min(Age, MuscleSeconds);   // limp from here on, but a full new settling time
	SlowFor = 0.f;
	LastCalm = -1.f;
	GuardSkip = 2;
	PushLimit = 900.f;
	bSettled = false;
	bRunning = true;
	bBalance = false;
	SetDamping(Tuning.LinearDamping, Tuning.AngularDamping);
	Mesh->WakeAllRigidBodies();
	SetComponentTickEnabled(true);
}

bool UAegisActiveRagdollComponent::MeasureBodies(FVector& OutVelocity, float& OutFastest) const
{
	OutVelocity = FVector::ZeroVector;
	OutFastest = 0.f;
	float Mass = 0.f;
	for (const FBodyInstance* Body : Mesh->Bodies)
	{
		if (Body && Body->IsValidBodyInstance() && Body->IsInstanceSimulatingPhysics())
		{
			const float M = Body->GetBodyMass();
			const FVector V = Body->GetUnrealWorldVelocity();
			OutVelocity += V * M;
			OutFastest = FMath::Max(OutFastest, static_cast<float>(V.Size()));
			Mass += M;
		}
	}
	if (Mass <= 0.f)
	{
		return false;
	}
	OutVelocity /= Mass;
	return true;
}

void UAegisActiveRagdollComponent::GuardEnergy(float Dt)
{
	FVector V;
	float Fastest;
	if (!MeasureBodies(V, Fastest))
	{
		return;
	}
	if (GuardSkip > 0)
	{
		--GuardSkip;
		// A body that starts inside the floor (executed lying down) is shot out of it by the solver, up to 7 m high: it may
		// not leave faster than the death pushed it.
		const FVector Fair = V.GetClampedToMaxSize(PushLimit);
		if (!Fair.Equals(V, 5.f))
		{
			for (FBodyInstance* Body : Mesh->Bodies)
			{
				if (Body && Body->IsValidBodyInstance() && Body->IsInstanceSimulatingPhysics())
				{
					Body->SetLinearVelocity(Fair + (Body->GetUnrealWorldVelocity() - V).GetClampedToMaxSize(300.f), false);
				}
			}
			++GuardHits;
			V = Fair;
		}
		LastVelocity = V;
		LastSpread = FMath::Max(400.f, Fastest);
		LastFastest = Fastest;
		return;
	}
	// The whole body: contacts stop it, only gravity speeds it up. Upward it may keep what it had, sideways too.
	FVector Want = V;
	Want.Z = FMath::Min(V.Z, FMath::Max(LastVelocity.Z, 0.) + 12.);
	const float Flat = V.Size2D(), FlatMax = LastVelocity.Size2D() + 25.f + 250.f * Dt;
	if (Flat > FlatMax)
	{
		Want.X *= FlatMax / Flat;
		Want.Y *= FlatMax / Flat;
	}
	const FVector Cut = Want - V;
	// Limbs against the body: whipping is fine, exploding is not.
	const float SpreadMax = FMath::Clamp(LastSpread * 1.05f + 30.f + 900.f * Dt, 160.f, 900.f);
	float Spread = 0.f;
	bool bCut = !Cut.IsNearlyZero(4.f);
	for (FBodyInstance* Body : Mesh->Bodies)
	{
		if (!Body || !Body->IsValidBodyInstance() || !Body->IsInstanceSimulatingPhysics())
		{
			continue;
		}
		FVector Rel = Body->GetUnrealWorldVelocity() - V;
		const float R = Rel.Size();
		if (R > SpreadMax)
		{
			Rel *= SpreadMax / R;
			bCut = true;
		}
		Spread = FMath::Max(Spread, FMath::Min(R, SpreadMax));
		if (bCut)
		{
			Body->SetLinearVelocity(Want + Rel, false);
		}
		const FVector W = Body->GetUnrealWorldAngularVelocityInRadians();
		const float WMax = Age < 0.5f ? 16.f : 11.f;
		if (W.SizeSquared() > FMath::Square(WMax))
		{
			Body->SetAngularVelocityInRadians(W.GetClampedToMaxSize(WMax), false);
		}
	}
	GuardHits += bCut ? 1 : 0;
	LastVelocity = Want;
	LastSpread = Spread;
	LastFastest = FMath::Min(Fastest, static_cast<float>(Want.Size()) + SpreadMax);
}

bool UAegisActiveRagdollComponent::IsCarried() const
{
	// Something solid close under the trunk or under the head / feet: a body hanging over a rail is fine, one in the air is not.
	FCollisionObjectQueryParams Obj;
	Obj.AddObjectTypesToQuery(ECC_WorldStatic);
	Obj.AddObjectTypesToQuery(ECC_WorldDynamic);
	FCollisionQueryParams Params(SCENE_QUERY_STAT(AegisRagdollFloor), false, GetOwner());
	int32 Carried = 0;
	for (const FName Bone : { FName(TEXT("pelvis")), FName(TEXT("spine_03")), FName(TEXT("head")), FName(TEXT("foot_l")), FName(TEXT("foot_r")) })
	{
		if (Mesh->GetBoneIndex(Bone) == INDEX_NONE) { continue; }
		const FVector P = Mesh->GetBoneLocation(Bone);
		FHitResult Hit;
		if (GetWorld()->SweepSingleByObjectType(Hit, P + FVector(0.f, 0.f, 10.f), P - FVector(0.f, 0.f, 45.f), FQuat::Identity, Obj, FCollisionShape::MakeSphere(8.f), Params))
		{
			++Carried;
		}
	}
	return Carried >= 1;
}

void UAegisActiveRagdollComponent::ApplyMuscles(float Alpha)
{
	if (FMath::Abs(Alpha - LastMuscle) < 0.02f && !(Alpha <= 0.f && LastMuscle > 0.f))
	{
		return;
	}
	LastMuscle = Alpha;
	Mesh->SetAllMotorsAngularDriveParams(Tuning.MuscleSpring * MuscleScale * Alpha,
		FMath::Lerp(Tuning.LimpDamping, Tuning.MuscleDamping, Alpha * MuscleScale), 0.f);
	if (Alpha <= 0.f)
	{
		// Only joint friction from here on; the animation has no say any more.
		Mesh->bUpdateJointsFromAnimation = false;
		Mesh->bPauseAnims = true;
	}
}

void UAegisActiveRagdollComponent::SetDamping(float Linear, float Angular)
{
	for (FBodyInstance* Body : Mesh->Bodies)
	{
		if (Body && Body->IsValidBodyInstance())
		{
			Body->LinearDamping = Linear;
			Body->AngularDamping = Angular;
			Body->UpdateDampingProperties();
		}
	}
}

void UAegisActiveRagdollComponent::TickComponent(float DeltaTime, ELevelTick TickType, FActorComponentTickFunction* ThisTickFunction)
{
	Super::TickComponent(DeltaTime, TickType, ThisTickFunction);
	// World time: the owner's own clock may stand still (aegis.AI.Freeze) while its body falls.
	const float Dt = GetWorld() ? GetWorld()->GetDeltaSeconds() : 0.f;
	if (!bRunning || !Mesh || Dt <= 0.f)
	{
		return;
	}
	Age += Dt;
	GuardEnergy(Dt);

	// Muscles fade (ease out): the joints hold, give in, go limp.
	const float M = FMath::Clamp(1.f - Age / MuscleSeconds, 0.f, 1.f);
	if (LastMuscle != 0.f)
	{
		ApplyMuscles(M * M);
	}

	if (bBalance)
	{
		const float B = 1.f - Age / Tuning.BalanceTime;
		if (B <= 0.f)
		{
			bBalance = false;
		}
		else
		{
			// The legs push while the hips are still over them: strongest upright, nothing left once it has sunk.
			const FVector Hip = Mesh->GetBoneLocation(TEXT("pelvis"));
			FHitResult Floor;
			FCollisionQueryParams Params(SCENE_QUERY_STAT(AegisRagdollFloor), false, GetOwner());
			if (GetWorld()->LineTraceSingleByObjectType(Floor, Hip, Hip - FVector(0.f, 0.f, StandHeight * 1.3f), FCollisionObjectQueryParams(FCollisionObjectQueryParams::AllStaticObjects), Params))
			{
				const float Up = FMath::Clamp(Floor.Distance / StandHeight, 0.f, 1.f);
				const float Force = TotalMass * FMath::Abs(GetWorld()->GetGravityZ()) * Tuning.BalanceShare * FMath::Sqrt(B) * FMath::SmoothStep(0.25f, 0.8f, Up);
				Mesh->AddForce(FVector(0.f, 0.f, Force * 0.55f), TEXT("pelvis"));
				Mesh->AddForce(FVector(0.f, 0.f, Force * 0.45f), Mesh->GetBoneIndex(TEXT("spine_03")) != INDEX_NONE ? TEXT("spine_03") : TEXT("pelvis"));
			}
		}
	}

	if (ReachHand != NAME_None && Age < 1.1f)
	{
		const FVector To = Mesh->GetSocketTransform(WoundBone).TransformPosition(WoundLocal) - Mesh->GetBoneLocation(ReachHand);
		const float D = To.Size();
		if (D > 9.f)
		{
			Mesh->AddForce(To / D * Tuning.WoundReach * FMath::Min(1.f, D / 25.f) * (1.f - Age / 1.1f), ReachHand, /*bAccelChange*/ true);
		}
	}

	// Coming to rest.
	if (Age > Tuning.CalmTime)
	{
		const float Calm = FMath::Min(8.f, (Age - Tuning.CalmTime) * Tuning.CalmDampingPerSecond);
		// Falling bodies (off a roof) keep falling freely.
		if (LastVelocity.Z > -250.f && FMath::Abs(Calm - LastCalm) > 0.4f)
		{
			LastCalm = Calm;
			SetDamping(Tuning.LinearDamping + Calm, Tuning.AngularDamping + Calm * 1.5f);
		}
	}
	SlowFor = LastFastest < Tuning.RestSpeed * (Age > 4.f ? 3.f : 1.f) ? SlowFor + Dt : 0.f;
	if (Age > 0.8f && SlowFor >= Tuning.RestTime)
	{
		SlowFor = 0.f;
		if (IsCarried())
		{
			ApplyMuscles(0.f);
			Mesh->PutAllRigidBodiesToSleep();
			bSettled = true;
			bRunning = false;
			SetComponentTickEnabled(false);
			UE_LOG(LogAegisGameplay, Log, TEXT("%s ragdoll at rest after %.2f s (guard %d)"), *GetNameSafe(GetOwner()), Age, GuardHits);
		}
		else
		{
			// Slow but on nothing (time was slowed, or the engine put it to sleep in the air): let go again.
			SetDamping(Tuning.LinearDamping, Tuning.AngularDamping);
			LastCalm = -1.f;
			Mesh->WakeAllRigidBodies();
		}
	}
}
