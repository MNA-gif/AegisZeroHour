// GDD §21.10 Final boss SERAPHIM · AAegisSeraphimRig (see header)

#include "Bosses/AegisSeraphim.h"
#include "AIController.h"
#include "AegisPlayerCharacter.h"
#include "Animation/AegisLocomotionAnim.h"
#include "BrainComponent.h"
#include "Components/AudioComponent.h"
#include "Components/CapsuleComponent.h"
#include "Components/InstancedStaticMeshComponent.h"
#include "Components/PointLightComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Enemies/AegisBossComponent.h"
#include "Enemies/AegisEnemyBase.h"
#include "Engine/SkeletalMesh.h"
#include "EngineUtils.h"
#include "Environment/AegisPuffFX.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "Kismet/GameplayStatics.h"
#include "Kismet/KismetMaterialLibrary.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "NavigationSystem.h"
#include "ProceduralMeshComponent.h"

namespace
{
	constexpr int32 MaxLoose = 110;
	constexpr float Figure = 190.f;              // the figure all props were made for; the mesh is 100 units high
	float SeraphBodyEase(float X) { X = FMath::Clamp(X, 0.f, 1.f); return X * X * (3.f - 2.f * X); }
	float Back(float X) { X = FMath::Clamp(X, 0.f, 1.f) - 1.f; return 1.f + X * X * (2.4f * X + 1.4f); }   // a little too far, then back
	float Near(float A, float B, float Dt, float HalfLife) { return FMath::Lerp(B, A, FMath::Pow(0.5f, Dt / FMath::Max(0.001f, HalfLife))); }
	FVector Near(const FVector& A, const FVector& B, float Dt, float HalfLife) { return FMath::Lerp(B, A, FMath::Pow(0.5f, Dt / FMath::Max(0.001f, HalfLife))); }
}

AAegisSeraphimRig::AAegisSeraphimRig()
{
	PrimaryActorTick.bCanEverTick = true;
	PrimaryActorTick.TickGroup = TG_PostPhysics;
	RootComponent = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
	Rng.Initialize(2107);
}

UAegisLocomotionAnim* AAegisSeraphimRig::Anim() const
{
	return BossPawn.IsValid() && BossPawn->GetMesh() ? Cast<UAegisLocomotionAnim>(BossPawn->GetMesh()->GetAnimInstance()) : nullptr;
}

float AAegisSeraphimRig::Half() const { return BossPawn.IsValid() ? BossPawn->GetCapsuleComponent()->GetScaledCapsuleHalfHeight() : 130.f; }

void AAegisSeraphimRig::Say(FName Sound, const FVector& Where, float Volume, float Pitch) const
{
	const TObjectPtr<USoundBase>* S = D ? D->Sounds.Find(Sound) : nullptr;
	if (S && *S) { UGameplayStatics::PlaySoundAtLocation(this, *S, Where, Volume, Pitch * FMath::FRandRange(0.96f, 1.04f)); }
}

// ---------------------------------------------------------------- parts

UStaticMeshComponent* AAegisSeraphimRig::Part(UStaticMesh* Mesh, bool bShadow)
{
	if (!Mesh) { return nullptr; }
	UStaticMeshComponent* C = NewObject<UStaticMeshComponent>(this);
	C->SetMobility(EComponentMobility::Movable);
	C->SetStaticMesh(Mesh);
	C->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	C->SetCanEverAffectNavigation(false);
	C->SetCastShadow(bShadow);
	C->bReceivesDecals = false;
	C->SetUsingAbsoluteLocation(true); C->SetUsingAbsoluteRotation(true); C->SetUsingAbsoluteScale(true);
	C->SetupAttachment(RootComponent);
	C->RegisterComponent();
	return C;
}

UInstancedStaticMeshComponent* AAegisSeraphimRig::Many(UStaticMesh* Mesh, UMaterialInterface* Mat, int32 Floats)
{
	if (!Mesh) { return nullptr; }
	UInstancedStaticMeshComponent* C = NewObject<UInstancedStaticMeshComponent>(this);
	C->SetMobility(EComponentMobility::Movable);
	C->SetStaticMesh(Mesh);
	if (Mat) { C->SetMaterial(0, Mat); }
	C->SetNumCustomDataFloats(Floats);
	C->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	C->SetCanEverAffectNavigation(false);
	C->SetCastShadow(false);
	C->bReceivesDecals = false;
	C->SetUsingAbsoluteLocation(true); C->SetUsingAbsoluteRotation(true); C->SetUsingAbsoluteScale(true);
	C->SetupAttachment(RootComponent);
	C->RegisterComponent();
	C->SetWorldTransform(FTransform::Identity);
	return C;
}

void AAegisSeraphimRig::Setup(UDataAsset* InData)
{
	D = Cast<UAegisSeraphimData>(InData);
	AAegisEnemyBase* B = BossPawn.Get();
	const USkeletalMesh* Mesh = B && B->GetMesh() ? B->GetMesh()->GetSkeletalMeshAsset() : nullptr;
	if (!D || !Mesh) { return; }
	bSetUp = true;
	AddTickPrerequisiteComponent(B->GetMesh());
	// Body axes of the reference pose, from the shoulders.
	const FReferenceSkeleton& RS = Mesh->GetRefSkeleton();
	auto RefCS = [&RS](FName N) { FTransform T = FTransform::Identity; for (int32 i = RS.FindBoneIndex(N); i != INDEX_NONE; i = RS.GetParentIndex(i)) { T = T * RS.GetRefBonePose()[i]; } return T; };
	const FVector R = (RefCS(TEXT("upperarm_r")).GetLocation() - RefCS(TEXT("upperarm_l")).GetLocation()).GetSafeNormal2D();
	RefAxes = FRotationMatrix::MakeFromYZ(R, FVector::UpVector).ToQuat();
	for (const TCHAR* N : { TEXT("pelvis"), TEXT("spine_05"), TEXT("head") })
	{
		FTransform T = RefCS(N);
		FTransform F(T.GetRotation(), RefAxes.UnrotateVector(T.GetLocation()) * (Figure / 100.f));
		RefBody.Add(N, F);
	}

	Feathers = Many(D->Feather, D->FeatherMaterial, 4);
	Petals = Many(D->Petal, D->PetalMaterial, 2);
	Halo = Part(D->Halo);
	Hilt = Part(D->Hilt);
	Blade = Part(D->Blade, false);
	Aura = Part(D->Blade, false);
	if (Blade && D->BladeMaterial) { BladeMat = Blade->CreateDynamicMaterialInstance(0, D->BladeMaterial); }
	if (Aura && D->AuraMaterial) { AuraMat = Aura->CreateDynamicMaterialInstance(0, D->AuraMaterial); }
	for (const float Yaw : { 0.f, 42.f, 90.f, 138.f, 180.f, -138.f, -90.f, -42.f })
	{
		FPlate P;
		P.Yaw = Yaw; P.A = Part(D->SkirtUpper); P.B = Part(D->SkirtLower);
		PlateParts.Add(P.A); PlateParts.Add(P.B);
		P.P1 = P.P2 = P.L1 = P.L2 = FVector::ZeroVector;
		Plates.Add(P);
	}
	// White armour stays white: his own soft light on the side away from the lamps (M_HardSurface HeldFill).
	B->GetMesh()->SetCustomPrimitiveDataFloat(1, D->ArmourLight);
	for (UStaticMeshComponent* C : { Halo.Get(), Hilt.Get() }) { if (C) { C->SetCustomPrimitiveDataFloat(1, D->ArmourLight); } }
	for (const FPlate& P : Plates) { for (UStaticMeshComponent* C : { P.A.Get(), P.B.Get() }) { if (C) { C->SetCustomPrimitiveDataFloat(1, D->ArmourLight); } } }
	Trail = NewObject<UProceduralMeshComponent>(this);
	Trail->SetUsingAbsoluteLocation(true); Trail->SetUsingAbsoluteRotation(true); Trail->SetUsingAbsoluteScale(true);
	Trail->SetupAttachment(RootComponent);
	Trail->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Trail->SetCanEverAffectNavigation(false);
	Trail->SetCastShadow(false);
	Trail->RegisterComponent();
	Trail->SetWorldTransform(FTransform::Identity);
	if (D->TrailMaterial) { TrailMat = UMaterialInstanceDynamic::Create(D->TrailMaterial, this); }
	auto Lamp = [this](float Reach)
	{
		UPointLightComponent* L = NewObject<UPointLightComponent>(this);
		L->SetMobility(EComponentMobility::Movable);
		L->SetUsingAbsoluteLocation(true);
		L->SetupAttachment(RootComponent);
		L->SetIntensityUnits(ELightUnits::Candelas);
		L->SetIntensity(0.f);
		L->SetLightColor(D->LightColor);
		L->SetAttenuationRadius(Reach);
		L->SetCastShadows(false);
		L->SetSourceRadius(30.f);
		L->RegisterComponent();
		return L;
	};
	WingLight = Lamp(1300.f); BladeLight = Lamp(900.f); FlashLight = Lamp(2400.f);
	if (const TObjectPtr<USoundBase>* S = D->Sounds.Find(TEXT("Hum"))) { if (*S && Hilt) { Hum = UGameplayStatics::SpawnSoundAttached(*S, Hilt, NAME_None, FVector::ZeroVector, EAttachLocation::KeepRelativeOffset, false, 0.01f); } }
	for (TActorIterator<AActor> It(GetWorld()); It; ++It)
	{
		if (It->ActorHasTag(D->ThroneTag)) { Throne.Add(*It); ThroneAt.Add(It->GetActorLocation()); }
	}
	Home = B->GetActorLocation();
	GroundZ = Home.Z - Half();
	FVector G;
	if (Ground(Home, G)) { GroundZ = G.Z; }
	Stance = Rng.FRandRange(D->GroundTime.X, D->GroundTime.Y);
	// Without a scene he is ready from the start (test map, second try).
	bInHand = true; BladeWant = 1.f; HaloShow = 1.f;
	Pose = EAegisWingPose::Rest; SpreadWant = 1.f; SpreadRate = 0.8f;
	if (const FAegisWingShape* S = D->Shapes.Find(Pose)) { Shape = *S; }
	HaloP = At(TEXT("head"), D->HaloAt);
}

void AAegisSeraphimRig::EndPlay(const EEndPlayReason::Type Reason)
{
	if (D && D->WindCollection) { UKismetMaterialLibrary::SetScalarParameterValue(this, D->WindCollection, TEXT("Wind"), 0.f); }
	Super::EndPlay(Reason);
}

FTransform AAegisSeraphimRig::Frame(FName Bone) const
{
	const USkeletalMeshComponent* C = BossPawn->GetMesh();
	const FTransform* Ref = RefBody.Find(Bone);
	const FTransform Now = C->GetSocketTransform(Bone, RTS_Component);
	const FQuat Turned = Ref ? Now.GetRotation() * Ref->GetRotation().Inverse() : FQuat::Identity;
	return FTransform((C->GetComponentQuat() * Turned * RefAxes).GetNormalized(), C->GetSocketLocation(Bone));
}

FVector AAegisSeraphimRig::At(FName Bone, const FVector& Fig) const
{
	const FTransform F = Frame(Bone);
	const FTransform* Ref = RefBody.Find(Bone);
	return F.GetLocation() + F.GetRotation().RotateVector((Fig - (Ref ? Ref->GetLocation() : FVector::ZeroVector)) * (BossPawn->GetMesh()->GetComponentScale().X * 100.f / Figure));
}

bool AAegisSeraphimRig::Ground(const FVector& Place, FVector& Out, float Reach) const
{
	const UNavigationSystemV1* Nav = FNavigationSystem::GetCurrent<UNavigationSystemV1>(GetWorld());
	FNavLocation N;
	const FVector From(Place.X, Place.Y, GroundZ);
	if (!Nav || !Nav->ProjectPointToNavigation(From, N, FVector(Reach, Reach, 400.f))) { return false; }
	FHitResult H;
	FCollisionQueryParams Q(SCENE_QUERY_STAT(SeraphFloor), false, this);
	Out = N.Location;
	if (GetWorld()->LineTraceSingleByObjectType(H, N.Location + FVector(0, 0, 80), N.Location - FVector(0, 0, 200), FCollisionObjectQueryParams(ECC_WorldStatic), Q)) { Out = H.ImpactPoint; }
	return true;
}

// ---------------------------------------------------------------- cues

void AAegisSeraphimRig::SetWings(EAegisWingPose InPose, float Seconds)
{
	Pose = InPose;
	const float To = InPose == EAegisWingPose::None ? 0.f : 1.f;
	if (To != SpreadWant) { SpreadWant = To; SpreadRate = 1.f / FMath::Max(0.15f, Seconds > 0.f ? Seconds : 0.8f); }
}

void AAegisSeraphimRig::Cue(FName Name, float Seconds)
{
	AAegisEnemyBase* B = BossPawn.Get();
	if (!bSetUp || !B) { return; }
	UAegisLocomotionAnim* A = Anim();
	const float T = FMath::Max(0.1f, Seconds);
	if (Name == TEXT("Seat"))
	{
		bScene = bSeat = true; bInHand = false; BladeNow = BladeWant = 0.57f; Pose = EAegisWingPose::None; Spread = SpreadWant = 0.f;
		B->GetCharacterMovement()->DisableMovement();
		Home = B->GetActorLocation();
	}
	else if (Name == TEXT("Grab")) { if (A) { A->PlayMove(TEXT("Grab"), T); } bSeat = false; GatherLeft = -0.36f * T; }
	else if (Name == TEXT("Ignite")) { BladeWant = 1.f; ChargeWant = 0.f; Say(TEXT("Ignite"), SwordPoint(0.f), 1.3f); Flash(SwordPoint(0.4f), 900.f, 0.8f); if (Puffs()) { Puffs()->Sparks(SwordPoint(0.1f), FVector::UpVector, 30, 420.f, 50.f, D->LightColor * 9.f, 30.f, 0.9f); } }
	else if (Name == TEXT("Rise")) { if (A) { A->PlayMove(TEXT("Rise"), T); } RiseAge = 0.f; RiseFor = T; RiseFrom = B->GetActorLocation(); }
	else if (Name == TEXT("Wings")) { SpreadWant = 1.f; SpreadRate = 1.f / T; Pose = EAegisWingPose::Glory; Say(TEXT("WingOpen"), B->GetActorLocation(), 1.5f); if (A) { A->PlayMove(TEXT("Glory"), T * 1.25f); } }
	else if (Name == TEXT("Ascend")) { TakeOff(); Pose = EAegisWingPose::Beat; AscendTo = GroundZ + D->HoverHeight; WindWant = 1.f; Say(TEXT("Ascend"), B->GetActorLocation(), 1.4f); }
	else if (Name == TEXT("Throne"))
	{
		if (ThroneAge < 0.f && !bThroneGone && Throne.Num()) { ThroneAge = 0.f; ThroneFor = T; Say(TEXT("Throne"), ThroneAt[0], 1.3f); }
	}
	else if (Name == TEXT("Fight"))
	{
		// Whatever the scene got to: this is how the fight begins.
		bScene = bSeat = false; bInHand = true; BladeWant = 1.f; HaloShow = 1.f; SpreadWant = 1.f; SpreadRate = 2.f; RiseAge = -1.f; AscendTo = 0.f;
		if (A) { A->StopMove(); }
		if (!bThroneGone && ThroneAge < 0.f) { ThroneAge = 0.f; ThroneFor = 0.6f; }
		if (bAir) { Pose = EAegisWingPose::Hover; Stance = 4.f; }
		else { Pose = EAegisWingPose::Ready; B->GetCharacterMovement()->SetMovementMode(MOVE_Falling); }
	}
}

AAegisPuffFX* AAegisSeraphimRig::Puffs() const { return D ? AAegisPuffFX::Get(GetWorld(), D->Puffs) : nullptr; }

void AAegisSeraphimRig::EndFight()
{
	if (bOver) { return; }
	bOver = true;
	Land(true);
	BladeWant = 0.f; ChargeWant = 0.f; SpreadWant = 0.f; SpreadRate = 0.7f; WindWant = 0.f; bTrail = false;
	if (BossPawn.IsValid()) { Shed(BossPawn->GetActorLocation() + FVector(0, 0, 60), 46, 420.f, FVector(0, 0, 160)); }
}

void AAegisSeraphimRig::Pin(int32 Where)
{
	PinTo = Where;
	if (Where > 0) { TakeOff(); }
	else if (Where < 0) { Land(); }
}

// ---------------------------------------------------------------- flight

void AAegisSeraphimRig::HoldBrain(bool bHold)
{
	AAIController* AI = BossPawn.IsValid() ? Cast<AAIController>(BossPawn->GetController()) : nullptr;
	UBrainComponent* Brain = AI ? AI->GetBrainComponent() : nullptr;
	if (!Brain) { return; }
	if (bHold)
	{
		if (!Brain->IsPaused()) { AI->StopMovement(); Brain->PauseLogic(TEXT("Flight")); }
		bBrain = true;
	}
	else if (bBrain)
	{
		bBrain = false;
		if (!BossPawn->IsCinematicHold()) { Brain->ResumeLogic(TEXT("Flight")); }
	}
}

void AAegisSeraphimRig::TakeOff()
{
	AAegisEnemyBase* B = BossPawn.Get();
	if (!bSetUp || !B || B->IsDead() || bOver) { return; }
	bLanding = false;
	if (bAir) { return; }
	bAir = true;
	GroundZ = FMath::Min(GroundZ + 200.f, float(B->GetActorLocation().Z) - Half());
	B->CancelAttack();
	UCharacterMovementComponent* M = B->GetCharacterMovement();
	M->MaxFlySpeed = 9000.f; M->BrakingDecelerationFlying = 0.f;
	M->SetMovementMode(MOVE_Flying);
	M->Velocity = FVector(0, 0, 380.f);
	Stance = Rng.FRandRange(D->AirTime.X, D->AirTime.Y);
	OrbitSide = Rng.FRand() < 0.5f ? -1.f : 1.f;
	if (Pose != EAegisWingPose::Glory) { Pose = EAegisWingPose::Beat; }
	Beat = 0.f;
	Say(TEXT("WingBeat"), B->GetActorLocation(), 1.3f, 0.85f);
	Shed(B->GetActorLocation() + FVector(0, 0, 40), 8, 260.f);
	if (AAegisPuffFX* FX = Puffs()) { FX->Burst(FVector(B->GetActorLocation().X, B->GetActorLocation().Y, GroundZ), 16, 90.f, 620.f, 30.f, 70.f, 240.f, 1.5f, FLinearColor(0.75f, 0.72f, 0.66f), 0.30f); }
}

void AAegisSeraphimRig::Land(bool bNow)
{
	AAegisEnemyBase* B = BossPawn.Get();
	if (!bAir || !B) { return; }
	if (!bNow) { bLanding = true; return; }
	bAir = bLanding = false;
	AlongWant = 0.f;
	UCharacterMovementComponent* M = B->GetCharacterMovement();
	M->Velocity = FVector(M->Velocity.X * 0.2f, M->Velocity.Y * 0.2f, FMath::Min(0.f, float(M->Velocity.Z)));
	M->SetMovementMode(MOVE_Falling);
	HoldBrain(false);
	Stance = Rng.FRandRange(D->GroundTime.X, D->GroundTime.Y);
	if (Pose != EAegisWingPose::None) { Pose = EAegisWingPose::Ready; }
}

void AAegisSeraphimRig::UpdateFlight(float Dt)
{
	AAegisEnemyBase* B = BossPawn.Get();
	UCharacterMovementComponent* M = B->GetCharacterMovement();
	const APawn* P = UGameplayStatics::GetPlayerPawn(this, 0);
	const FVector Loc = B->GetActorLocation();
	const bool bMove = Comp.IsValid() && Comp->GetMove() != nullptr;
	const bool bFight = Comp.IsValid() && Comp->IsEngaged() && !Comp->IsInIntro() && !B->IsDead() && !Comp->IsDying() && !bScene;

	// Out of the seat: the feet stay where they are, the body comes over them.
	if (RiseAge >= 0.f)
	{
		RiseAge += Dt;
		const float K = SeraphBodyEase((RiseAge / RiseFor - 0.18f) / 0.62f);
		B->SetActorLocation(RiseFrom + B->GetActorForwardVector() * D->RiseStep * K - FVector(0, 0, D->RiseDrop * K));
		if (RiseAge > RiseFor) { RiseAge = -1.f; }
	}
	if (bFight && !bMove) { WindWant = bAir ? 0.4f : 0.f; }
	if (bFight && !bMove && !bLanding)
	{
		Stance -= Dt;
		if (PinTo == 0 && Stance <= 0.f && !Comp->IsInTransition() && !Comp->IsWeakWindowOpen())
		{
			if (bAir) { Land(); }
			else { TakeOff(); }
		}
		if (!bAir && M->IsMovingOnGround()) { Pose = EAegisWingPose::Ready; GroundZ = Loc.Z - Half(); }
	}
	float Fly = 0.f;
	if (bAir)
	{
		Fly = 1.f;
		HoldBrain(true);
		FVector Want = FVector::ZeroVector;
		float Smooth = 0.13f;
		if (bSteered) { Want = Wanted; Smooth = 0.03f; }
		else if (bScene) { Want = FVector(0, 0, FMath::Clamp((AscendTo + Half() - Loc.Z) * 1.1f, -60.f, 210.f)); Smooth = 0.35f; }
		else if (bLanding)
		{
			FVector G;
			if (!Ground(Loc, G, 900.f)) { G = FVector(Home.X, Home.Y, GroundZ); }
			const FVector To = G + FVector(0, 0, Half()) - Loc;
			Want = FVector(To.X * 2.2f, To.Y * 2.2f, FMath::Clamp(To.Z * 2.6f, -950.f, -150.f)).GetClampedToMaxSize(1100.f);
			Pose = EAegisWingPose::Beat;
			if (To.Z > -14.f || M->MovementMode != MOVE_Flying)
			{
				GroundZ = G.Z;
				if (FMath::Abs(To.Z) > 120.f) { B->SetActorLocation(G + FVector(0, 0, Half() + 4.f), false, nullptr, ETeleportType::TeleportPhysics); }
				Land(true);
				if (UAegisLocomotionAnim* A = Anim()) { if (!bMove) { A->PlayMove(TEXT("Touch"), 0.f); } }
				if (AAegisPuffFX* FX = Puffs()) { FX->Burst(G, 14, 70.f, 480.f, 25.f, 60.f, 200.f, 1.3f, FLinearColor(0.75f, 0.72f, 0.66f), 0.30f); }
				bSteered = false;
				return;
			}
		}
		else if (P)
		{
			// Around the player, never still, never the same circle.
			const FVector Pl = P->GetActorLocation();
			FVector Dir = (Loc - Pl).GetSafeNormal2D();
			if (Dir.IsNearlyZero()) { Dir = -P->GetActorForwardVector().GetSafeNormal2D(); }
			const float Far = D->HoverDistance * (1.f + 0.22f * FMath::Sin(Clock * 0.53f));
			FVector G, To = Pl + Dir.RotateAngleAxis(OrbitSide * 24.f, FVector::UpVector) * Far;
			if (!Ground(To, G, 260.f)) { OrbitSide = -OrbitSide; if (!Ground(To, G, 1500.f)) { G = Pl; } }
			To = FVector(G.X, G.Y, GroundZ + Half() + D->HoverHeight + 55.f * FMath::Sin(Clock * 0.9f));
			Want = ((To - Loc) * 1.5f).GetClampedToMaxSize(D->FlySpeed);
			Smooth = 0.3f;
			if (Pose != EAegisWingPose::Glory && !bMove) { Pose = EAegisWingPose::Hover; }
			const FRotator To2(0.f, (Pl - Loc).Rotation().Yaw, 0.f);
			B->SetActorRotation(FMath::RInterpTo(B->GetActorRotation(), To2, Dt, 5.f));
		}
		if (M->MovementMode != MOVE_Flying && !B->IsDead()) { M->SetMovementMode(MOVE_Flying); }
		M->Velocity = Near(M->Velocity, Want, Dt, Smooth);
	}
	bSteered = false;

	// The body leans into the flight; in a dive it lies along it.
	AlongNow = FMath::FInterpConstantTo(AlongNow, AlongWant, Dt, 5.5f);
	const FQuat Yaw = FRotator(0.f, B->GetActorRotation().Yaw, 0.f).Quaternion();
	const FVector V = Yaw.UnrotateVector(M->Velocity);
	FVector Up = (FVector(FMath::Clamp(V.X * 0.00055f, -0.32f, 0.6f), FMath::Clamp(V.Y * 0.0005f, -0.4f, 0.4f), 1.f) * Fly + FVector::UpVector * (1.f - Fly)).GetSafeNormal();
	if (AlongNow > 0.f) { Up = FQuat::Slerp(FQuat::Identity, FQuat::FindBetweenNormals(Up, Yaw.UnrotateVector(Along)), SeraphBodyEase(AlongNow)).RotateVector(Up); }
	TiltNow = Near(TiltNow, Up, Dt, 0.06f).GetSafeNormal(UE_SMALL_NUMBER, FVector::UpVector);
	if (UAegisLocomotionAnim* A = Anim())
	{
		A->SetFlight(Fly, FQuat::FindBetweenNormals(FVector::UpVector, TiltNow));
		// How he carries the sword between two moves.
		const FName Now = A->GetMove(), Carry = bAir ? TEXT("Float") : TEXT("Guard");
		if (bInHand && !bScene && !bOver && !B->IsDead() && Now != Carry && (Now.IsNone() || Now == TEXT("Float") || Now == TEXT("Guard"))) { A->PlayMove(Carry); }
	}
}

// ---------------------------------------------------------------- wings

void AAegisSeraphimRig::Shed(const FVector& From, int32 Count, float Speed, const FVector& Push)
{
	for (int32 i = 0; i < Count; ++i)
	{
		if (Loose.Num() >= MaxLoose) { Loose.RemoveAtSwap(0, 1, EAllowShrinking::No); }
		FLoose L;
		L.P = From + Rng.VRand() * 45.f; L.V = Rng.VRand() * Speed * Rng.FRandRange(0.35f, 1.f) + Push; L.From = L.P;
		L.Q = FQuat(Rng.VRand(), Rng.FRandRange(0.f, UE_TWO_PI)); L.Axis = Rng.VRand(); L.Spin = Rng.FRandRange(1.f, 4.5f);
		L.Length = Rng.FRandRange(26.f, 64.f); L.Life = Rng.FRandRange(1.3f, 2.8f); L.Seed = Rng.FRand();
		Loose.Add(L);
	}
}

void AAegisSeraphimRig::Gather(int32 Count, float Radius, float Time)
{
	for (int32 i = 0; i < Count; ++i)
	{
		if (Loose.Num() >= MaxLoose) { Loose.RemoveAtSwap(0, 1, EAllowShrinking::No); }
		FLoose L;
		FVector Dir = Rng.VRand(); Dir.Z = FMath::Abs(Dir.Z) * 0.6f - 0.15f;
		L.From = L.P = SwordPoint(0.4f) + Dir.GetSafeNormal() * Radius * Rng.FRandRange(0.6f, 1.15f);
		L.Axis = Dir.GetSafeNormal() ^ FVector::UpVector; L.Length = Rng.FRandRange(34.f, 80.f); L.Life = Time * Rng.FRandRange(0.7f, 1.2f); L.Seed = Rng.FRand(); L.bIn = true;
		L.V = FVector::ZeroVector; L.Q = FQuat::Identity;
		Loose.Add(L);
	}
}

void AAegisSeraphimRig::UpdateWings(float Dt)
{
	if (!Feathers) { return; }
	Spread = FMath::FInterpConstantTo(Spread, SpreadWant, Dt, SpreadRate);
	FAegisWingShape To = Shape;
	if (const FAegisWingShape* S = D->Shapes.Find(Pose)) { To = *S; }
	const float HL = Pose == EAegisWingPose::Dive ? 0.07f : 0.16f;
	Shape.Open = Near(Shape.Open, To.Open, Dt, HL); Shape.Sweep = Near(Shape.Sweep, To.Sweep, Dt, HL); Shape.Lift = Near(Shape.Lift, To.Lift, Dt, HL);
	Shape.Flap = Near(Shape.Flap, To.Flap, Dt, HL); Shape.Rate = Near(Shape.Rate, To.Rate, Dt, 0.2f); Shape.Glow = Near(Shape.Glow, To.Glow, Dt, 0.15f);
	LastBeat = Beat;
	Beat += Dt * Shape.Rate;
	if (FMath::FloorToInt32(Beat - 0.25f) != FMath::FloorToInt32(LastBeat - 0.25f) && Shape.Flap > 14.f && Spread > 0.6f)
	{
		Say(TEXT("WingBeat"), BossPawn->GetActorLocation(), FMath::Clamp(Shape.Flap / 34.f, 0.35f, 1.1f));
		Shed(BossPawn->GetActorLocation() + FVector(0, 0, 60), 2, 160.f, FVector(0, 0, -120));
	}
	// They follow the chest's lean, but only a part of its turn: a sword cut does not swing them round.
	const FQuat ChestQ = Frame(TEXT("spine_05")).GetRotation(), Face0 = BossPawn->GetActorQuat() * FQuat::FindBetweenNormals(FVector::UpVector, TiltNow);
	const FQuat Chest = FQuat::Slerp(Face0, ChestQ, 0.35f);
	const FVector Fwd = Chest.GetAxisX(), Right = Chest.GetAxisY(), Up = Chest.GetAxisZ();
	const float Ph = Beat * UE_TWO_PI, Wave = FMath::Sin(Ph + 0.4f * FMath::Sin(Ph));
	const float Open = FMath::Clamp(Shape.Open, 0.f, 1.15f), O01 = FMath::Min(Open, 1.f);
	const float ArmGrow = Back(Spread * 2.2f), ArmScale = FMath::Lerp(0.55f, 1.f, O01) * ArmGrow;
	TArray<FTransform> Xf;
	TArray<float> Cd;
	const int32 Total = 2 * (D->Primaries + D->Secondaries + D->Coverts) + MaxLoose;
	Xf.Reserve(Total); Cd.Reserve(Total * 4);
	auto Put = [&](const FTransform& T, float Glow, float Alpha, float Seed, float Kind) { Xf.Add(T); Cd.Append({ Glow, Alpha, Seed, Kind }); };
	for (const float s : { -1.f, 1.f })
	{
		const FVector Root = At(TEXT("spine_05"), FVector(D->WingRoot.X, D->WingRoot.Y * s, D->WingRoot.Z));
		const float Sw = FMath::DegreesToRadians(FMath::Lerp(74.f, Shape.Sweep, O01));
		const FVector Out0 = Right * (s * FMath::Cos(Sw)) - Fwd * FMath::Sin(Sw);
		// Each arm part follows the one before it a little later: the beat runs through the wing.
		auto Plane = [&](float Late, FVector& O, FVector& U)
		{
			const float P2 = Ph - Late, W = FMath::Sin(P2 + 0.4f * FMath::Sin(P2));
			const float A = FMath::DegreesToRadians(Shape.Lift + Shape.Flap * W);
			O = Out0 * FMath::Cos(A) + Up * FMath::Sin(A); U = Up * FMath::Cos(A) - Out0 * FMath::Sin(A);
		};
		FVector O[4], U[4], J[4];
		for (int32 i = 0; i < 4; ++i) { Plane(0.38f * i, O[i], U[i]); }
		const float A1 = FMath::DegreesToRadians(FMath::Lerp(80.f, 56.f, Open)), A2 = FMath::DegreesToRadians(FMath::Lerp(97.f, 16.f, Open)), A3 = FMath::DegreesToRadians(FMath::Lerp(86.f, -4.f, Open));
		J[0] = Root;
		J[1] = J[0] + (O[0] * FMath::Cos(A1) + U[0] * FMath::Sin(A1)) * D->WingArm.X * ArmScale;
		J[2] = J[1] + (O[1] * FMath::Cos(A2) + U[1] * FMath::Sin(A2)) * D->WingArm.Y * ArmScale;
		J[3] = J[2] + (O[2] * FMath::Cos(A3) + U[2] * FMath::Sin(A3)) * D->WingArm.Z * ArmScale;
		auto Arm = [&](float t) { t = FMath::Clamp(t, 0.f, 2.999f); const int32 i = FMath::FloorToInt32(t); return FMath::Lerp(J[i], J[i + 1], t - i); };
		// t place on the arm 0..3, Deg open / closed, length, row: 0 long ones .. 2 the small ones in front
		auto Feather = [&](float t, float DegOpen, float DegShut, float Length, float Wide, int32 Row, float Seed)
		{
			const float g = FMath::Clamp((Spread - 0.10f - 0.55f * (t / 3.f) + 0.08f * Row - 0.03f * Seed) / 0.32f, 0.f, 1.f);
			const int32 i = FMath::Clamp(FMath::RoundToInt32(t), 0, 3);
			const float Late = Ph - 0.38f * t - 0.7f, Whip = -FMath::Cos(Late) * Shape.Flap * 0.010f * FMath::Min(1.f, Shape.Rate) * (0.4f + 0.3f * t);
			const float Rad = FMath::DegreesToRadians(FMath::Lerp(DegShut, DegOpen, Open) + 1.6f * FMath::Sin(Clock * 1.3f + Seed * 17.f));
			FVector N = FVector::CrossProduct(O[i], U[i]);
			if (FVector::DotProduct(N, Fwd) < 0.f) { N = -N; }
			const FVector Dir = (O[i] * FMath::Cos(Rad) + U[i] * FMath::Sin(Rad) + U[i] * Whip * 0.35f + N * (0.05f * Row - 0.10f * O01 * (Row == 0 ? 1.f : 0.5f))).GetSafeNormal();
			const FVector Lead = U[i] * FMath::Cos(Rad) - O[i] * FMath::Sin(Rad);
			const FQuat Q = FRotationMatrix::MakeFromXZ(Dir, N).ToQuat();
			const float Side = FVector::DotProduct(Q.GetAxisY(), Lead) >= 0.f ? 1.f : -1.f;
			const float L = Length * FMath::Lerp(0.72f, 1.f, O01) * Back(g);
			const FVector P = Arm(t) + N * (3.5f * Row - 0.9f * FMath::Frac(t * 3.33f)) - Dir * 6.f;
			Put(FTransform(Q, P, g > 0.f ? FVector(L / 100.f, Side * Wide * FMath::Sqrt(FMath::Max(0.05f, g)), 1.f) : FVector::ZeroVector), Shape.Glow * (1.f + 5.f * g * (1.f - g) * 4.f * (SpreadWant > 0.f ? 1.f : 0.3f)), WingFade * FMath::Min(1.f, g * 2.f), Seed, Row);
		};
		const int32 N0 = D->Primaries, N1 = D->Secondaries, N2 = D->Coverts;
		for (int32 i = 0; i < N1; ++i) { const float k = float(i) / (N1 - 1); Feather(2.08f - 1.75f * k, FMath::Lerp(-63.f, -104.f, k), FMath::Lerp(-86.f, -98.f, k), D->FeatherLength.Y * FMath::Lerp(1.05f, 0.66f, k * k), 1.75f, 0, FMath::Frac(0.37f + i * 0.618f)); }
		for (int32 i = 0; i < N0; ++i) { const float k = float(i) / (N0 - 1); Feather(2.1f + 0.9f * k, FMath::Lerp(-56.f, 32.f, FMath::Pow(k, 0.92f)), FMath::Lerp(-86.f, -80.f, k), D->FeatherLength.X * (0.78f + 0.22f * FMath::Sin(0.5f + 2.1f * k)), 1.62f, 0, FMath::Frac(0.11f + i * 0.618f)); }
		for (int32 i = 0; i < N2; ++i) { const float k = float(i) / (N2 - 1); Feather(0.18f + 2.8f * k, FMath::Lerp(-98.f, 14.f, k * k), FMath::Lerp(-94.f, -84.f, k), D->FeatherLength.Z * (0.85f + 0.45f * FMath::Sin(k * PI)), 1.5f, 1, FMath::Frac(0.71f + i * 0.618f)); }
	}
	// The loose ones.
	const FVector Sink = SwordPoint(0.45f);
	for (int32 i = Loose.Num() - 1; i >= 0; --i)
	{
		FLoose& L = Loose[i];
		L.Age += Dt;
		if (L.Age >= L.Life) { Loose.RemoveAtSwap(i, 1, EAllowShrinking::No); continue; }
		const float K = L.Age / L.Life;
		if (L.bIn)
		{
			// A bent way into the blade, faster and faster.
			const float E = K * K * (1.6f * K - 0.6f < 0.f ? K : 1.f) * FMath::Min(1.f, K * 1.4f);
			const FVector Old = L.P;
			L.P = FMath::Lerp(L.From, Sink, FMath::Min(1.f, E)) + L.Axis * FMath::Sin(K * PI) * 70.f;
			const FVector Dir = (L.P - Old).GetSafeNormal(UE_SMALL_NUMBER, FVector::UpVector);
			L.Q = FRotationMatrix::MakeFromX(Dir).ToQuat();
			Put(FTransform(L.Q, L.P, FVector(L.Length / 100.f * (0.4f + 1.5f * K), 0.42f * (1.f - 0.6f * K), 1.f)), 2.2f + 3.f * K, FMath::Min(1.f, K * 5.f), L.Seed, 2.f);
			continue;
		}
		L.V = Near(L.V, FVector(0, 0, -46.f) + FVector(FMath::Sin(L.Age * 2.7f + L.Seed * 9.f), FMath::Cos(L.Age * 2.1f + L.Seed * 5.f), 0) * 60.f, Dt, 0.28f);
		L.P += L.V * Dt;
		L.Q = FQuat(L.Axis, L.Spin * Dt * (1.f - 0.6f * K)) * L.Q;
		Put(FTransform(L.Q, L.P, FVector(L.Length / 100.f, L.Length / 70.f, 1.f)), 1.3f * (1.f - K), SeraphBodyEase((1.f - K) * 2.2f), L.Seed, 2.f);
	}
	while (Xf.Num() < Total) { Xf.Add(FTransform(FQuat::Identity, BossPawn->GetActorLocation(), FVector::ZeroVector)); Cd.Append({ 0.f, 0.f, 0.f, 0.f }); }
	if (Feathers->GetInstanceCount() != Total) { Feathers->ClearInstances(); Feathers->AddInstances(Xf, false, true); }
	else { Feathers->BatchUpdateInstancesTransforms(0, Xf, true, false, true); }
	for (int32 i = 0; i < Total; ++i) { Feathers->SetCustomData(i, MakeArrayView(&Cd[i * 4], 4), i == Total - 1); }
}

// ---------------------------------------------------------------- halo, skirt

void AAegisSeraphimRig::UpdateHalo(float Dt)
{
	if (!Halo) { return; }
	const FTransform H = Frame(TEXT("head"));
	const FVector Want = At(TEXT("head"), D->HaloAt);
	if (FVector::DistSquared(Want, HaloP) > 250000.f) { HaloP = Want; HaloV = FVector::ZeroVector; }
	// It hangs behind the head on a soft spring.
	const int32 N = 3;
	for (int32 i = 0; i < N; ++i)
	{
		const float h = Dt / N;
		HaloV += ((Want - HaloP) * 420.f - HaloV * 30.f) * h;
		HaloP += HaloV * h;
	}
	HaloRoll += Dt * D->HaloSpin * (1.f + 3.f * Charge);
	const float S = BossPawn->GetMesh()->GetComponentScale().X * 100.f / Figure * FMath::Max(0.01f, HaloShow);
	const FQuat Lag = FQuat::FindBetweenNormals(FVector::UpVector, (FVector::UpVector - HaloV * 0.0004f).GetSafeNormal());
	Halo->SetWorldTransform(FTransform(Lag * H.GetRotation() * FQuat(FVector::ForwardVector, FMath::DegreesToRadians(HaloRoll)), HaloP, FVector(S)));
}

void AAegisSeraphimRig::UpdateSkirt(float Dt)
{
	const USkeletalMeshComponent* C = BossPawn->GetMesh();
	const float S = C->GetComponentScale().X * 100.f / Figure;
	const FTransform F = Frame(TEXT("pelvis"));
	const FVector Up = F.GetRotation().GetAxisZ();
	const float LA = D->SkirtUpperLength * S, LB = D->SkirtLowerLength * S;
	struct FLimb { FVector A, B; float R; };
	TArray<FLimb, TInlineAllocator<4>> Limbs;
	for (const TCHAR* Side : { TEXT("l"), TEXT("r") })
	{
		const FVector Hip = C->GetSocketLocation(*FString::Printf(TEXT("thigh_%s"), Side)), Knee = C->GetSocketLocation(*FString::Printf(TEXT("calf_%s"), Side)), Foot = C->GetSocketLocation(*FString::Printf(TEXT("foot_%s"), Side));
		Limbs.Add({ Hip, Knee, 13.f * S }); Limbs.Add({ Knee, Foot, 11.f * S });
	}
	const float Dt2 = FMath::Min(Dt, 0.034f) * 0.5f, Floor0 = BossPawn->GetActorLocation().Z - Half();
	for (FPlate& P : Plates)
	{
		if (!P.A || !P.B) { continue; }
		const float A = FMath::DegreesToRadians(P.Yaw), Cs = FMath::Cos(A), Sn = FMath::Sin(A);
		const FVector H = At(TEXT("pelvis"), FVector(Cs * D->SkirtHip.X - 1.f, Sn * D->SkirtHip.Y, D->SkirtHip.Z));
		const FVector Out = F.GetRotation().RotateVector(FVector(Cs / D->SkirtHip.X, Sn / D->SkirtHip.Y, 0.f).GetSafeNormal()), Side = FVector::CrossProduct(Up, Out);
		if (P.P1.IsZero() || FVector::DistSquared(P.P1, H) > 90000.f) { P.P1 = P.L1 = H - Up * LA; P.P2 = P.L2 = P.P1 - Up * LB; }
		for (int32 Sub = 0; Sub < 2; ++Sub)
		{
			const FVector Pull = (FVector(0, 0, -1150.f) + Out * 60.f + (FVector(FMath::Sin(Clock * 3.1f + A), FMath::Cos(Clock * 2.3f + A * 2.f), 0.4f) + Out) * Wind * 420.f) * (Dt2 * Dt2);
			const FVector N1 = P.P1 + (P.P1 - P.L1) * 0.972f + Pull, N2 = P.P2 + (P.P2 - P.L2) * 0.972f + Pull;
			P.L1 = P.P1; P.L2 = P.P2; P.P1 = N1; P.P2 = N2;
			for (int32 k = 0; k < 4; ++k)
			{
				FVector E = P.P1 - H;
				E -= Side * FVector::DotProduct(E, Side) * 0.9f;
				E += Out * FMath::Max(0.f, 0.10f * LA - FVector::DotProduct(E, Out));
				P.P1 = H + E.GetSafeNormal(UE_SMALL_NUMBER, -Up) * LA;
				FVector G = P.P2 - P.P1;
				G -= Side * FVector::DotProduct(G, Side) * 0.85f;
				G += Out * FMath::Max(0.f, -0.12f * LB - FVector::DotProduct(G, Out));
				P.P2 = P.P1 + G.GetSafeNormal(UE_SMALL_NUMBER, -Up) * LB;
				for (const FLimb& L : Limbs)
				{
					auto Push = [&](FVector& X, float Part)
					{
						const FVector Q = FMath::ClosestPointOnSegment(X, L.A, L.B), Off = X - Q;
						const float Dist = Off.Size();
						if (Dist < L.R) { X += Out * FMath::Min((L.R - Dist) * Part, 10.f); }
					};
					FVector Mid = (P.P1 + P.P2) * 0.5f; const FVector Old = Mid;
					Push(Mid, 1.f); P.P1 += (Mid - Old) * 0.6f; P.P2 += (Mid - Old) * 1.2f;
					Push(P.P1, 1.f); Push(P.P2, 1.f);
				}
				// Behind him is the seat.
				const float Low = bSeat && FMath::Abs(P.Yaw) > 60.f ? Floor0 + 60.f : Floor0 + 2.f;
				P.P1.Z = FMath::Max(P.P1.Z, Low); P.P2.Z = FMath::Max(P.P2.Z, Low);
			}
		}
		const FVector ZA = (H - P.P1).GetSafeNormal(UE_SMALL_NUMBER, Up), ZB = (P.P1 - P.P2).GetSafeNormal(UE_SMALL_NUMBER, Up);
		P.A->SetWorldTransform(FTransform(FRotationMatrix::MakeFromZX(ZA, Out).ToQuat(), H, FVector(S)));
		P.B->SetWorldTransform(FTransform(FRotationMatrix::MakeFromZX(ZB, Out).ToQuat(), P.P1 - Out * 0.8f * S, FVector(S)));
	}
}

// ---------------------------------------------------------------- sword

FVector AAegisSeraphimRig::SwordPoint(float Alpha) const
{
	if (!Hilt) { return BossPawn.IsValid() ? BossPawn->GetActorLocation() : GetActorLocation(); }
	return Hilt->GetComponentTransform().TransformPosition(FVector(D->BladeStart + D->BladeLength * (1.f + 0.35f * Charge) * FMath::Max(0.05f, BladeNow) * Alpha, 0, 0));
}

FVector AAegisSeraphimRig::SwordDir() const { return Hilt ? Hilt->GetForwardVector() : GetActorForwardVector(); }

void AAegisSeraphimRig::UpdateSword(float Dt)
{
	if (!Hilt) { return; }
	const USkeletalMeshComponent* C = BossPawn->GetMesh();
	if (GatherLeft < 0.f) { GatherLeft += Dt; if (GatherLeft >= 0.f) { GatherLeft = 0.f; bInHand = true; } }   // his fingers have closed
	FTransform H;
	if (bInHand)
	{
		const FTransform Hand = C->GetSocketTransform(TEXT("hand_r"));
		H = FTransform(Hand.GetRotation() * D->Grip.GetRotation(), Hand.GetLocation() + Hand.GetRotation().RotateVector(D->Grip.GetLocation()), D->Grip.GetScale3D());
	}
	else
	{
		const FQuat Yaw = BossPawn->GetActorQuat();
		H = FTransform(FRotationMatrix::MakeFromXZ(-Yaw.GetAxisZ(), Yaw.GetAxisY()).ToQuat(), BossPawn->GetActorLocation() - FVector(0, 0, Half()) + Yaw.RotateVector(D->SwordStand), D->Grip.GetScale3D());
	}
	Hilt->SetWorldTransform(H);
	BladeNow = FMath::FInterpTo(BladeNow, BladeWant, Dt, 5.5f);
	Charge = FMath::FInterpTo(Charge, ChargeWant, Dt, ChargeWant > Charge ? 3.5f : 9.f);
	const float Shiver = 1.f + 0.02f * FMath::Sin(Clock * 41.f) + 0.05f * Charge * FMath::Sin(Clock * 67.f);
	const float Len = D->BladeLength * (1.f + 0.35f * Charge) * BladeNow, W = D->BladeWidth * (1.f + 0.55f * Charge) * FMath::Clamp(BladeNow * 3.f, 0.f, 1.f);
	const FVector From = H.TransformPosition(FVector(D->BladeStart, 0, 0));
	const bool bOn = BladeNow > 0.03f;
	Blade->SetWorldTransform(FTransform(H.GetRotation(), From, FVector(FMath::Max(Len, 0.1f) / 100.f, W, W)));
	Aura->SetWorldTransform(FTransform(H.GetRotation(), From - H.GetRotation().GetAxisX() * 5.f, FVector((FMath::Max(Len, 0.1f) + 16.f) / 100.f, W * 5.2f * Shiver, W * 2.3f * Shiver)));
	Blade->SetVisibility(bOn); Aura->SetVisibility(bOn);
	if (BladeMat) { BladeMat->SetScalarParameterValue(TEXT("Power"), 1.f + 1.3f * Charge); }
	if (AuraMat) { AuraMat->SetScalarParameterValue(TEXT("Power"), (0.75f + 1.6f * Charge) * FMath::Min(1.f, BladeNow * 1.5f)); }
	if (Hum) { Hum->SetVolumeMultiplier(FMath::Max(0.001f, 0.7f * BladeNow + 0.5f * Charge)); Hum->SetPitchMultiplier(0.9f + 0.45f * Charge); }
}

void AAegisSeraphimRig::UpdateTrail(float Dt)
{
	if (!Trail) { return; }
	for (int32 i = Samples.Num() - 1; i >= 0; --i) { Samples[i].Age += Dt; if (Samples[i].Age > D->TrailTime) { Samples.RemoveAt(i, 1, EAllowShrinking::No); } }
	if (bTrail && BladeNow > 0.3f) { FSample S; S.A = SwordPoint(0.05f); S.B = SwordPoint(1.02f); Samples.Add(S); }
	if (Samples.Num() < 3) { Trail->ClearAllMeshSections(); return; }
	// Smooth between the frames: four strips for each step, on a curve through the points.
	TArray<FVector> V, Nm; TArray<int32> T; TArray<FVector2D> Uv; TArray<FLinearColor> Co; TArray<FProcMeshTangent> Tg;
	const int32 N = Samples.Num(), Fine = 4;
	auto Row = [&](const FVector& A, const FVector& B, float Age)
	{
		const float U = Age / D->TrailTime;
		const FVector Nn = FVector::UpVector;
		for (int32 j = 0; j <= 3; ++j) { V.Add(FMath::Lerp(A, B, j / 3.f)); Uv.Add(FVector2D(U, j / 3.f)); Nm.Add(Nn); Co.Add(FLinearColor::White); }
	};
	for (int32 i = 0; i + 1 < N; ++i)
	{
		const FSample& P0 = Samples[FMath::Max(0, i - 1)], & P1 = Samples[i], & P2 = Samples[i + 1], & P3 = Samples[FMath::Min(N - 1, i + 2)];
		for (int32 f = 0; f < Fine; ++f)
		{
			const float K = float(f) / Fine;
			Row(FMath::CubicInterp(P1.A, (P2.A - P0.A) * 0.5, P2.A, (P3.A - P1.A) * 0.5, K), FMath::CubicInterp(P1.B, (P2.B - P0.B) * 0.5, P2.B, (P3.B - P1.B) * 0.5, K), FMath::Lerp(P1.Age, P2.Age, K));
		}
	}
	Row(Samples.Last().A, Samples.Last().B, Samples.Last().Age);
	const int32 Rows = V.Num() / 4;
	for (int32 r = 0; r + 1 < Rows; ++r) { for (int32 j = 0; j < 3; ++j) { const int32 a = r * 4 + j; T.Append({ a, a + 1, a + 4, a + 1, a + 5, a + 4 }); } }
	Trail->CreateMeshSection_LinearColor(0, V, T, Nm, Uv, Co, Tg, false);
	if (TrailMat) { Trail->SetMaterial(0, TrailMat); TrailMat->SetScalarParameterValue(TEXT("Power"), 1.f + 0.8f * Charge); }
}

// ---------------------------------------------------------------- the hall

void AAegisSeraphimRig::UpdateWind(float Dt)
{
	Wind = Near(Wind, WindWant, Dt, WindWant > Wind ? 0.5f : 1.8f);
	const FVector Eye = BossPawn->GetActorLocation();
	if (D->WindCollection)
	{
		UKismetMaterialLibrary::SetScalarParameterValue(this, D->WindCollection, TEXT("Wind"), Wind);
		UKismetMaterialLibrary::SetVectorParameterValue(this, D->WindCollection, TEXT("WindFrom"), FLinearColor(Eye.X, Eye.Y, Eye.Z, 0.f));
	}
	if (!Petals) { return; }
	if (Leaves.Num() == 0 && Wind > 0.05f)
	{
		for (int32 i = 0; i < D->PetalCount; ++i)
		{
			FPetal P;
			const FVector Dir = FVector(1, 0, 0).RotateAngleAxis(Rng.FRandRange(0.f, 360.f), FVector::UpVector);
			P.P = FVector(Home.X, Home.Y, GroundZ + Rng.FRandRange(2.f, 60.f)) + Dir * D->PetalReach * FMath::Sqrt(Rng.FRand());
			P.V = FVector::ZeroVector; P.Q = FQuat(Rng.VRand(), Rng.FRandRange(0.f, UE_TWO_PI)); P.Axis = Rng.VRand(); P.Spin = Rng.FRandRange(1.5f, 6.f); P.Size = Rng.FRandRange(0.55f, 1.3f); P.Phase = Rng.FRand();
			Leaves.Add(P);
		}
	}
	if (Leaves.Num() == 0) { return; }
	TArray<FTransform> Xf;
	Xf.Reserve(Leaves.Num());
	const float Reach2 = FMath::Square(D->PetalReach * 1.15f);
	for (FPetal& P : Leaves)
	{
		const FVector Off = P.P - FVector(Home.X, Home.Y, P.P.Z);
		const FVector Round = FVector::CrossProduct(FVector::UpVector, Off).GetSafeNormal();
		const float High = P.P.Z - GroundZ, Want = FMath::Lerp(120.f, 760.f, P.Phase);
		if (Wind > 0.08f || High > 1.5f)
		{
			// Round the hall, up where the wind is, down when it stops.
			FVector Air = Round * (240.f + 420.f * FMath::Frac(P.Phase * 7.3f)) * Wind - Off * 0.10f * Wind + FVector(0, 0, (Want - High) * 0.8f * Wind - 62.f * (1.f - Wind));
			Air += FVector(FMath::Sin(Clock * 1.9f + P.Phase * 40.f), FMath::Cos(Clock * 1.5f + P.Phase * 60.f), 0.6f * FMath::Sin(Clock * 2.7f + P.Phase * 20.f)) * (40.f + 130.f * Wind);
			P.V = Near(P.V, Air, Dt, 0.35f);
			P.P += P.V * Dt;
			P.Q = FQuat(P.Axis, P.Spin * Dt * FMath::Clamp(P.V.Size() / 160.f, 0.1f, 2.f)) * P.Q;
			if (P.P.Z < GroundZ + 1.f) { P.P.Z = GroundZ + 1.f; P.V *= 0.3f; }
			if (Off.SizeSquared2D() > Reach2) { P.V -= Off.GetSafeNormal() * 200.f * Dt; }
		}
		Xf.Emplace(P.Q, P.P, FVector(P.Size));
	}
	if (Petals->GetInstanceCount() != Xf.Num())
	{
		Petals->ClearInstances(); Petals->AddInstances(Xf, false, true);
		for (int32 i = 0; i < Xf.Num(); ++i) { const float F2[2] = { Leaves[i].Phase, 1.f }; Petals->SetCustomData(i, MakeArrayView(F2, 2), i == Xf.Num() - 1); }
	}
	else { Petals->BatchUpdateInstancesTransforms(0, Xf, true, true, true); }
}

void AAegisSeraphimRig::UpdateThrone(float Dt)
{
	if (Throne.IsEmpty() || bThroneGone) { return; }
	if (ThroneAge < 0.f)
	{
		if (!bScene && Comp.IsValid() && Comp->IsEngaged()) { ThroneAge = 0.f; ThroneFor = 0.6f; }
		return;
	}
	if (!Disc && D->Disc)
	{
		Disc = Part(D->Disc, false);
		if (Disc && D->DiscMaterial) { DiscMat = Disc->CreateDynamicMaterialInstance(0, D->DiscMaterial); }
		if (Disc) { Disc->SetWorldTransform(FTransform(FQuat::Identity, FVector(ThroneAt[0].X, ThroneAt[0].Y, ThroneAt[0].Z + 1.2f), FVector(4.24f, 4.24f, 1.f))); }
	}
	ThroneAge += Dt;
	const float K = ThroneAge / ThroneFor, Sink = SeraphBodyEase((K - 0.12f) / 0.8f);
	for (int32 i = 0; i < Throne.Num(); ++i)
	{
		if (!Throne[i]) { continue; }
		if (USceneComponent* R = Throne[i]->GetRootComponent()) { R->SetMobility(EComponentMobility::Movable); }
		Throne[i]->SetActorEnableCollision(false);
		Throne[i]->SetActorLocation(ThroneAt[i] - FVector(0, 0, D->ThroneHeight * Sink));
		if (K >= 1.f) { Throne[i]->SetActorHiddenInGame(true); }
	}
	if (DiscMat) { DiscMat->SetScalarParameterValue(TEXT("Power"), SeraphBodyEase(K * 6.f) * (1.f - SeraphBodyEase((ThroneAge - ThroneFor) / 1.6f))); }
	if (ThroneAge > ThroneFor + 1.7f) { bThroneGone = true; if (Disc) { Disc->SetVisibility(false); } }
}

void AAegisSeraphimRig::Flash(const FVector& Where, float Power, float Seconds)
{
	FlashLight->SetWorldLocation(Where);
	FlashPower = Power; FlashLeft = FlashFor = FMath::Max(0.05f, Seconds);
}

void AAegisSeraphimRig::UpdateLights(float Dt)
{
	FlashLeft = FMath::Max(0.f, FlashLeft - Dt);
	FlashLight->SetIntensity(FlashPower * FMath::Square(FlashLeft / FlashFor));
	const FTransform F = Frame(TEXT("spine_05"));
	WingLight->SetWorldLocation(F.GetLocation() - F.GetRotation().GetAxisX() * 110.f + FVector(0, 0, 60));
	WingLight->SetIntensity(D->WingLight * Spread * Shape.Glow * (0.93f + 0.07f * FMath::Sin(Clock * 7.f)));
	BladeLight->SetWorldLocation(SwordPoint(0.45f));
	BladeLight->SetIntensity(D->BladeLight * BladeNow * (1.f + 2.2f * Charge));
}

// ---------------------------------------------------------------- tick

void AAegisSeraphimRig::Tick(float Dt)
{
	Super::Tick(Dt);
	AAegisEnemyBase* B = BossPawn.Get();
	if (!B) { Destroy(); return; }
	if (!bSetUp || Dt <= 0.f) { return; }
	Clock += Dt;
	const bool bShow = !B->IsHidden();
	if (bShow != bShown) { bShown = bShow; SetActorHiddenInGame(!bShow); if (bShow) { for (FPlate& P : Plates) { P.P1 = FVector::ZeroVector; } HaloP = At(TEXT("head"), D->HaloAt); } }
	if (Comp.IsValid() && (Comp->IsDying() || B->IsDead())) { EndFight(); }
	if (bSeat)
	{
		if (UAegisLocomotionAnim* A = Anim()) { if (A->GetMove() != TEXT("Sit")) { A->PlayMove(TEXT("Sit"), 0.f); } }
	}
	if (!B->IsDead()) { UpdateFlight(Dt); }
	UpdateSword(Dt);
	UpdateWings(Dt);
	UpdateHalo(Dt);
	UpdateSkirt(Dt);
	UpdateTrail(Dt);
	UpdateWind(Dt);
	UpdateThrone(Dt);
	UpdateLights(Dt);
}
