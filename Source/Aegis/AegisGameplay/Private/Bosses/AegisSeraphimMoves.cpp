// GDD §21.10 Final boss SERAPHIM · his attacks (see header)

#include "Bosses/AegisSeraphimMoves.h"
#include "AegisGameplayTags.h"
#include "AegisPlayerCharacter.h"
#include "Bosses/AegisSeraphim.h"
#include "Components/InstancedStaticMeshComponent.h"
#include "Components/PointLightComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Enemies/AegisBossComponent.h"
#include "Enemies/AegisEnemyBase.h"
#include "Environment/AegisPuffFX.h"
#include "Environment/AegisShockwaveFX.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GAS/AegisDamageLibrary.h"
#include "Kismet/GameplayStatics.h"
#include "Materials/MaterialInstanceDynamic.h"

namespace
{
	const FLinearColor DustColor(0.75f, 0.72f, 0.66f);
	// Own name: AegisSeraphim.cpp has an Ease() too, and a unity build puts both files into one.
	float MoveEase(float X) { X = FMath::Clamp(X, 0.f, 1.f); return X * X * (3.f - 2.f * X); }

	UStaticMeshComponent* Glow(AActor* A, UStaticMesh* M, UMaterialInterface* Mat)
	{
		UStaticMeshComponent* C = NewObject<UStaticMeshComponent>(A);
		C->SetMobility(EComponentMobility::Movable);
		C->SetStaticMesh(M);
		if (Mat) { C->SetMaterial(0, Mat); }
		C->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		C->SetCanEverAffectNavigation(false);
		C->SetCastShadow(false);
		C->SetUsingAbsoluteLocation(true); C->SetUsingAbsoluteRotation(true); C->SetUsingAbsoluteScale(true);
		C->SetupAttachment(A->GetRootComponent());
		C->RegisterComponent();
		return C;
	}

	void Dress(UPointLightComponent* L, float Reach)
	{
		L->SetIntensityUnits(ELightUnits::Candelas);
		L->SetIntensity(0.f);
		L->SetCastShadows(false);
		L->SetAttenuationRadius(Reach);
	}

	/** Blow on the player from a thing that has left his hand. */
	bool Strike(AAegisSeraphimRig* Rig, AActor* From, float Damage, const FVector& Launch)
	{
		AAegisPlayerCharacter* P = Cast<AAegisPlayerCharacter>(UGameplayStatics::GetPlayerPawn(From, 0));
		if (!P || P->IsDead()) { return false; }
		AActor* Who = Rig && Rig->GetOwner() ? Rig->GetOwner() : From;
		const bool bHit = UAegisDamageLibrary::ApplyDamage(Who, P, Damage, AegisTags::Damage_Type_Energy);
		if (bHit && !Launch.IsNearlyZero() && !P->IsActionLocked()) { P->LaunchCharacter(Launch, true, true); }
		return bHit;
	}
}

// ---------------------------------------------------------------- common

const UAegisSeraphimData* AAegisSeraphMove::D() const { return Cast<UAegisSeraphimData>(BaseData); }
AAegisSeraphimRig* AAegisSeraphMove::Rig() const { return Cast<AAegisSeraphimRig>(AAegisBossRig::Of(Boss())); }

void AAegisSeraphMove::Abort()
{
	if (AAegisSeraphimRig* R = Rig()) { R->SetTrail(false); R->SetCharge(0.f); R->SetAlong(FVector::UpVector, 0.f); }
	if (bBusy) { SetLifeSpan(0.1f); }
	Super::Abort();
}

bool AAegisSeraphMove::Blast(const FVector& At, float Radius, float Damage, float Push, float Lift, float MaxFeet)
{
	const AAegisPlayerCharacter* P = Player();
	if (!P) { return false; }
	const FVector To = P->GetActorLocation() - At;
	const float Dist = To.Size2D();
	if (Dist > Radius || FeetOver(At.Z) > MaxFeet) { return false; }
	const float K = 1.f - 0.45f * Dist / Radius;
	Hurt(Damage * K, To.GetSafeNormal2D() * Push * K + FVector(0, 0, Lift), AegisTags::Damage_Type_Energy);
	return true;
}

bool AAegisSeraphMove::Cut(float Reach, float HalfAngle, float Damage, float Push)
{
	const AAegisPlayerCharacter* P = Player();
	const AAegisEnemyBase* B = Boss();
	if (!P || !B) { return false; }
	const FVector To = P->GetActorLocation() - B->GetActorLocation();
	if (To.Size2D() > Reach || FMath::Abs(To.Z) > 260.f) { return false; }
	if (To.Size2D() > 90.f && FVector::DotProduct(To.GetSafeNormal2D(), B->GetActorForwardVector()) < FMath::Cos(FMath::DegreesToRadians(HalfAngle))) { return false; }
	Hurt(Damage, To.GetSafeNormal2D() * Push + FVector(0, 0, Push * 0.25f), AegisTags::Damage_Type_Energy);
	return true;
}

// ---------------------------------------------------------------- dive

void AAegisSeraphDive::Begin()
{
	AAegisSeraphimRig* R = Rig();
	if (!R || !D()) { Finish(); return; }
	Start = Boss()->GetActorLocation();
	Body(TEXT("Leap"), 0.8f);
	R->TakeOff();
	R->SetWings(EAegisWingPose::Beat);
}

void AAegisSeraphDive::Step(float Dt)
{
	AAegisSeraphimRig* R = Rig();
	AAegisEnemyBase* B = Boss();
	AAegisPlayerCharacter* P = Player();
	if (!bBusy) { return; }
	if (!R || !B || !P) { Finish(); return; }
	const FVector Loc = B->GetActorLocation(), Pl = P->GetActorLocation();
	const float Up = R->FloorZ() + D()->DiveHeight;
	if (Stage == 0)
	{
		// Up over the hall, a little toward him: he has to look up.
		FVector Dir = (Loc - Pl).GetSafeNormal2D();
		if (Dir.IsNearlyZero()) { Dir = -P->GetActorForwardVector().GetSafeNormal2D(); }
		const FVector To = Pl + Dir * 720.f;
		R->Steer(FVector((To.X - Loc.X) * 1.6f, (To.Y - Loc.Y) * 1.6f, FMath::Clamp((Up - Loc.Z) * 3.2f, -200.f, 1700.f)).GetClampedToMaxSize(1900.f));
		Face(Pl, Dt, 420.f);
		if (Loc.Z > Up - 60.f || Since() > 1.25f)
		{
			Goal = Floor(Pl, 60.f, 1800.f);
			Spot = Mark(Goal, Attack.Radius, Attack.Color);
			Body(TEXT("Dive"), 0.f);
			R->SetWings(EAegisWingPose::Glory);
			R->SetCharge(1.f);
			R->Say(TEXT("DiveFall"), Loc, 1.4f);
			Next();
		}
	}
	else if (Stage == 1)
	{
		// The mark runs after him and stands still for the last third.
		const float K = Since() / Attack.Telegraph;
		if (K < 0.62f)
		{
			const FVector To = Floor(Pl + P->GetVelocity() * FVector(0.16f, 0.16f, 0.f), 60.f, 1800.f);
			Goal = FMath::Lerp(Goal, To, 1.f - FMath::Pow(0.5f, Dt / 0.07f));
			Spot.MoveTo(Goal);
		}
		Spot.Set(K, K > 0.62f);
		Face(Goal, Dt, 500.f);
		R->Steer(FVector(0, 0, 40.f * FMath::Sin(Clock * 5.f)) - (Goal - Loc).GetSafeNormal2D() * 160.f * MoveEase((K - 0.6f) * 2.5f));
		R->SetAlong((Goal - Loc).GetSafeNormal(), MoveEase((K - 0.55f) * 3.f));
		if (K >= 1.f)
		{
			Start = Loc;
			R->SetWings(EAegisWingPose::Dive);
			R->SetTrail(true);
			R->Shed(Loc, 14, 300.f, FVector(0, 0, 200));
			R->Say(TEXT("Swing"), Loc, 1.4f, 0.7f);
			Next();
		}
	}
	else if (Stage == 2)
	{
		const FVector To = Goal + FVector(0, 0, R->Half() * 0.75f) - Loc;
		R->SetAlong(To.GetSafeNormal(), 1.f);
		R->Steer(To.GetSafeNormal() * D()->DiveSpeed);
		if (AAegisPuffFX* FX = Puffs()) { FX->Sparks(R->SwordPoint(1.f), -To.GetSafeNormal(), 5, 900.f, 25.f, D()->LightColor * 8.f, 70.f, 0.35f); }
		// Through the player on the way down.
		if (Hits == 0 && FMath::PointDistToSegment(Pl, Loc, R->SwordPoint(1.f)) < 110.f) { Hurt(Attack.Damage, To.GetSafeNormal2D() * 900.f + FVector(0, 0, 250), AegisTags::Damage_Type_Energy); }
		if (To.Z > -90.f || Since() > 0.9f || (Since() > 0.12f && B->GetVelocity().Size() < 500.f)) { Impact(); Next(); }
	}
	else if (Stage == 3)
	{
		// The blade is in the marble. Now.
		if (Passed(Last, Clock, StageAt + Attack.WeakWindow)) { Body(TEXT("Pull"), 0.f); R->SetWings(EAegisWingPose::Ready); }
		if (Since() > Attack.WeakWindow + 0.45f) { Finish(); }
	}
}

void AAegisSeraphDive::Impact()
{
	AAegisSeraphimRig* R = Rig();
	AAegisEnemyBase* B = Boss();
	Spot.Hide();
	R->SetTrail(false); R->SetCharge(0.f); R->SetAlong(FVector::UpVector, 0.f);
	FVector G = Goal;
	if (!R->Ground(FVector(B->GetActorLocation().X, B->GetActorLocation().Y, Goal.Z), G, 300.f)) { R->Ground(Goal, G, 900.f); }
	B->SetActorLocation(G + FVector(0, 0, R->Half() + 3.f), false, nullptr, ETeleportType::TeleportPhysics);
	R->Land(true);
	B->GetCharacterMovement()->StopMovementImmediately();
	Body(TEXT("Stuck"), 0.f);
	R->SetWings(EAegisWingPose::Hover);
	AAegisShockwaveFX::SpawnShockwave(GetWorld(), D()->SlamFX, G, Attack.Radius * 1.25f, 1.f, B);
	if (AAegisPuffFX* FX = Puffs())
	{
		FX->Burst(G, 22, 120.f, 1050.f, 70.f, 90.f, 330.f, 2.2f, DustColor, 0.42f);
		FX->Sparks(G + FVector(0, 0, 20), FVector::UpVector, 60, 1500.f, 70.f, D()->LightColor * 10.f, 80.f, 1.1f);
		FX->Chunks(G, 16, 90.f, 520.f, 760.f, 0.05f, 0.30f, 4.f);
	}
	R->Flash(G + FVector(0, 0, 160), 1300.f, 0.5f);
	R->Shed(G + FVector(0, 0, 120), 22, 700.f, FVector(0, 0, 260));
	R->Say(TEXT("DiveHit"), G, 1.7f);
	Shake(G, 2.6f, 4200.f);
	if (Hits == 0) { Blast(G, Attack.Radius, Attack.Damage, 1000.f, 420.f, 150.f); }
	if (BossComp()) { BossComp()->OpenWeakWindow(Attack.WeakWindow); }
}

void AAegisSeraphDive::Abort() { Spot.Hide(); Super::Abort(); }

// ---------------------------------------------------------------- charge + wave

void AAegisSeraphCharge::Begin()
{
	AAegisSeraphimRig* R = Rig();
	if (!R || !D()) { Finish(); return; }
	Body(TEXT("Charge"), Attack.Telegraph * 1.05f);
	R->SetWings(EAegisWingPose::Glory);
	R->SetCharge(1.2f);
	R->Say(TEXT("Charge"), Boss()->GetActorLocation(), 1.4f);
}

void AAegisSeraphCharge::Step(float Dt)
{
	AAegisSeraphimRig* R = Rig();
	AAegisEnemyBase* B = Boss();
	const AAegisPlayerCharacter* P = Player();
	if (!bBusy) { return; }
	if (!R || !B || !P) { Finish(); return; }
	Face(P->GetActorLocation(), Dt, 260.f);
	if (R->IsAloft()) { R->Steer(FVector(0, 0, FMath::Clamp((R->FloorZ() + R->Half() + D()->HoverHeight * 0.8f - B->GetActorLocation().Z) * 1.4f, -300.f, 300.f) + 30.f * FMath::Sin(Clock * 3.f))); }
	if (Stage == 0)
	{
		const float K = Clock / Attack.Telegraph;
		if (Clock > NextMote && K < 0.86f) { NextMote = Clock + 0.05f; R->Gather(3, 420.f, 0.55f); }
		if (AAegisPuffFX* FX = Puffs()) { if (FMath::FRand() < 0.5f) { FX->Sparks(R->SwordPoint(FMath::FRand()), FMath::VRand(), 1, 220.f, 60.f, D()->LightColor * 9.f, 26.f, 0.4f); } }
		Shake(B->GetActorLocation(), 0.16f * K, 2600.f);
		if (K >= 1.f) { Next(); NextThrow = Clock; }
		return;
	}
	// One cut for each crescent, left and right in turn; the light leaves the blade in the middle of the cut.
	const int32 N = FMath::Max(1, Attack.Count);
	const float Swing = 0.62f;
	if (Thrown < N)
	{
		const float T = Clock - NextThrow;
		if (!bCutStarted && T >= 0.f) { bCutStarted = true; Body(Thrown % 2 ? TEXT("CutL") : TEXT("CutR"), Swing); R->SetCharge(1.2f); }
		R->SetTrail(T > 0.12f && T < 0.42f);
		if (T > 0.24f)
		{
			const FVector From = B->GetActorLocation() + B->GetActorForwardVector() * 150.f + FVector(0, 0, 10);
			const FVector Lead = P->GetActorLocation() + P->GetVelocity() * FVector(0.22f, 0.22f, 0.f);
			FActorSpawnParameters Params;
			Params.ObjectFlags |= RF_Transient;
			if (AAegisSeraphCrescent* C = GetWorld()->SpawnActor<AAegisSeraphCrescent>(AAegisSeraphCrescent::StaticClass(), From, FRotator::ZeroRotator, Params))
			{
				C->Fire(R, D(), From, Lead, R->FloorZ(), Attack.Speed, Attack.Damage * (BossComp() ? BossComp()->GetDamageMultiplier() : 1.f), (Thrown % 2 ? -1.f : 1.f) * (N > 1 ? 13.f : 5.f));
			}
			R->Say(TEXT("Wave"), From, 1.6f, 1.f + 0.05f * Thrown);
			R->Flash(From, 1500.f, 0.3f);
			R->SetCharge(Thrown + 1 < N ? 0.7f : 0.f);
			Shake(From, 0.9f, 3000.f);
			if (!R->IsAloft()) { if (AAegisPuffFX* FX = Puffs()) { FX->Burst(FVector(From.X, From.Y, R->FloorZ()), 10, 60.f, 520.f, 40.f, 60.f, 210.f, 1.2f, DustColor, 0.35f); } }
			++Thrown;
			NextThrow = Clock + Swing - 0.24f + 0.02f;
			bCutStarted = false;
		}
		return;
	}
	if (Clock > NextThrow) { R->SetTrail(false); if (BossComp() && Attack.WeakWindow > 0.f) { BossComp()->OpenWeakWindow(Attack.WeakWindow); } if (!R->IsAloft()) { R->SetWings(EAegisWingPose::Ready); } Finish(); }
}

void AAegisSeraphCharge::Abort() { Super::Abort(); }

AAegisSeraphCrescent::AAegisSeraphCrescent()
{
	PrimaryActorTick.bCanEverTick = true;
	RootComponent = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
	Mesh = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Mesh"));
	Mesh->SetupAttachment(RootComponent);
	Mesh->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Mesh->SetCanEverAffectNavigation(false);
	Mesh->SetCastShadow(false);
	Light = CreateDefaultSubobject<UPointLightComponent>(TEXT("Light"));
	Light->SetupAttachment(RootComponent);
	Dress(Light, 1100.f);
}

void AAegisSeraphCrescent::Fire(AAegisSeraphimRig* InRig, const UAegisSeraphimData* InData, const FVector& From, const FVector& To, float InFloor, float InSpeed, float InDamage, float InRoll)
{
	Rig = InRig; D = InData; FloorZ = InFloor; Speed = InSpeed; Damage = InDamage; Roll = InRoll;
	Dir = (To - From).GetSafeNormal2D();
	StartZ = From.Z;
	DropOver = FMath::Max(250.f, FVector::Dist2D(From, To) * 0.72f);
	Mesh->SetStaticMesh(D->Wave);
	Mat = Mesh->CreateDynamicMaterialInstance(0, D->WaveMaterial);
	Light->SetLightColor(D->LightColor);
	SetLifeSpan(4.f);
	Tick(0.001f);
}

void AAegisSeraphCrescent::Tick(float Dt)
{
	Super::Tick(Dt);
	if (!D) { return; }
	Age += Dt;
	const float Step = Dying < 0.f ? Speed * Dt : Speed * 0.35f * Dt;
	const FVector Old = GetActorLocation();
	Run += Step;
	const float Z = FMath::Lerp(StartZ, FloorZ + 74.f, MoveEase(Run / DropOver)), Grow = MoveEase(Age / 0.22f);
	const FVector New(Old.X + Dir.X * Step, Old.Y + Dir.Y * Step, Z);
	const FVector Along = (New - Old).GetSafeNormal(UE_SMALL_NUMBER, Dir);
	SetActorLocationAndRotation(New, FRotationMatrix::MakeFromXZ(Along, FVector::UpVector).ToQuat() * FQuat(FRotator(0.f, 0.f, Roll)));
	const float Wide = FMath::Lerp(1.4f, 3.5f, Grow);
	Mesh->SetRelativeScale3D(FVector(Wide * 0.95f, Wide, 1.7f * FMath::Lerp(0.5f, 1.f, Grow)));
	if (Dying < 0.f)
	{
		FHitResult H;
		FCollisionQueryParams Q(SCENE_QUERY_STAT(SeraphWave), false, this);
		const bool bWall = GetWorld()->LineTraceSingleByObjectType(H, Old, New + Dir * 60.f, FCollisionObjectQueryParams(ECC_WorldStatic), Q) && H.ImpactNormal.Z < 0.5f;
		if (bWall || Run > 4200.f)
		{
			Dying = 0.f;
			if (AAegisPuffFX* FX = AAegisPuffFX::Get(GetWorld(), D->Puffs)) { if (bWall) { FX->Sparks(H.ImpactPoint, H.ImpactNormal, 40, 1100.f, 60.f, D->LightColor * 9.f, 70.f, 0.8f); FX->Burst(H.ImpactPoint - FVector(0, 0, 60), 8, 60.f, 260.f, 60.f, 70.f, 220.f, 1.4f, DustColor, 0.4f); } }
			if (bWall && Rig.IsValid()) { Rig->Say(TEXT("OrbHit"), H.ImpactPoint, 1.5f, 0.6f); }
		}
		// The sweep of the edge: jump over it, or be out of its width.
		const AAegisPlayerCharacter* P = Cast<AAegisPlayerCharacter>(UGameplayStatics::GetPlayerPawn(this, 0));
		if (P && !bHit)
		{
			const FVector L = GetActorTransform().InverseTransformPositionNoScale(P->GetActorLocation());
			const float Half = P->GetSimpleCollisionHalfHeight(), HalfW = 100.f * Wide;
			const float Edge = HalfW * 0.95f * (FMath::Sqrt(FMath::Max(0.f, 1.f - FMath::Square(L.Y / HalfW))) - 0.4f);
			if (FMath::Abs(L.Y) < HalfW * 0.96f && L.X < Edge + 30.f && L.X > Edge - 130.f - Step && FMath::Abs(L.Z) < Half + 16.f)
			{
				bHit = true;
				Strike(Rig.Get(), this, Damage, Dir * 760.f + FVector(0, 0, 330));
				if (Rig.IsValid()) { Rig->Flash(P->GetActorLocation(), 900.f, 0.25f); }
			}
		}
		if (Age > NextSpark)
		{
			NextSpark = Age + 0.03f;
			if (AAegisPuffFX* FX = AAegisPuffFX::Get(GetWorld(), D->Puffs))
			{
				const float Y = FMath::FRandRange(-0.9f, 0.9f);
				const FVector At = GetActorTransform().TransformPositionNoScale(FVector(100.f * Wide * (FMath::Sqrt(1.f - Y * Y) - 0.45f), Y * 100.f * Wide, 0));
				FX->Sparks(At, (-Dir + FVector(0, 0, 0.8f)).GetSafeNormal(), 2, 420.f, 40.f, D->LightColor * 8.f, 50.f, 0.45f);
				if (Run > DropOver && FMath::FRand() < 0.4f) { FAegisPuff C; C.P = FVector(At.X, At.Y, FloorZ + 20.f); C.V = Dir * 220.f + FVector(0, 0, 60); C.Size0 = 40.f; C.Size1 = 150.f; C.Life = 0.9f; C.Opacity = 0.22f; C.Color = DustColor; FX->Puff(C); }
			}
		}
	}
	else { Dying += Dt; if (Dying > 0.4f) { Destroy(); return; } }
	const float A = Grow * (Dying < 0.f ? 1.f : 1.f - MoveEase(Dying / 0.4f));
	if (Mat) { Mat->SetScalarParameterValue(TEXT("Power"), A); }
	Light->SetIntensity(130.f * A);
}

// ---------------------------------------------------------------- orbs

FVector AAegisSeraphPalm::Palm() const
{
	const USkeletalMeshComponent* M = Boss()->GetMesh();
	const FTransform H = M->GetSocketTransform(TEXT("hand_l"));
	// Fingers -Y, palm -Z on this skeleton's hand (left: +Z side is the back).
	return H.GetLocation() + (M->GetSocketLocation(TEXT("middle_01_l")) - H.GetLocation()) * 0.75f + (Player() ? (Player()->GetActorLocation() - H.GetLocation()).GetSafeNormal() * 17.f : FVector::ZeroVector);
}

void AAegisSeraphPalm::Begin()
{
	AAegisSeraphimRig* R = Rig();
	if (!R || !D()) { Finish(); return; }
	Body(TEXT("Palm"), 0.f);
	Core = Glow(this, D()->Orb, D()->OrbMaterial);
	Aura = Glow(this, D()->Orb, D()->OrbAuraMaterial);
	Light = NewObject<UPointLightComponent>(this);
	Light->SetUsingAbsoluteLocation(true);
	Light->SetupAttachment(RootComponent);
	Dress(Light, 700.f);
	Light->SetLightColor(D()->LightColor);
	Light->RegisterComponent();
	NextShot = Attack.Telegraph;
	R->Say(TEXT("Charge"), Boss()->GetActorLocation(), 0.8f, 1.9f);
}

void AAegisSeraphPalm::Step(float Dt)
{
	AAegisSeraphimRig* R = Rig();
	AAegisEnemyBase* B = Boss();
	const AAegisPlayerCharacter* P = Player();
	if (!bBusy) { return; }
	if (!R || !B || !P || !Core) { Finish(); return; }
	Face(P->GetActorLocation(), Dt, 380.f);
	const FVector At = Palm();
	Kick = FMath::FInterpTo(Kick, 0.f, Dt, 14.f);
	const float K = Shots < Attack.Count ? MoveEase(Clock / Attack.Telegraph) : FMath::Max(0.f, 1.f - Since() * 5.f), Pulse = 1.f + 0.12f * FMath::Sin(Clock * 50.f);
	Core->SetWorldTransform(FTransform(FQuat::Identity, At, FVector(FMath::Max(0.001f, (0.10f + 0.05f * Kick) * K))));
	Aura->SetWorldTransform(FTransform(FQuat::Identity, At, FVector(FMath::Max(0.001f, (0.34f + 0.5f * Kick) * K * Pulse))));
	Light->SetWorldLocation(At);
	Light->SetIntensity((12.f + 45.f * Kick) * K);
	if (Shots < Attack.Count)
	{
		if (Clock < NextShot) { return; }
		// Lead him a little, with an even spread: standing still or running straight is punished, a dash is not.
		const float Fly = FVector::Dist(At, P->GetActorLocation()) / FMath::Max(1.f, Attack.Speed);
		const FVector Aim = P->GetActorLocation() + FVector(0, 0, 12) + P->GetVelocity() * Fly * (Shots % 3 == 1 ? 0.2f : 0.75f);
		FVector Dir = (Aim - At).GetSafeNormal();
		Dir = (Dir + FVector::CrossProduct(Dir, FVector::UpVector) * FMath::Sin(Shots * 2.4f) * 0.022f + FVector(0, 0, 0.012f * FMath::Cos(Shots * 1.7f))).GetSafeNormal();
		FActorSpawnParameters Params;
		Params.ObjectFlags |= RF_Transient;
		if (AAegisSeraphOrb* O = GetWorld()->SpawnActor<AAegisSeraphOrb>(AAegisSeraphOrb::StaticClass(), At, FRotator::ZeroRotator, Params)) { O->Fire(R, D(), Dir * Attack.Speed, Attack.Damage * (BossComp() ? BossComp()->GetDamageMultiplier() : 1.f)); }
		if (AAegisPuffFX* FX = Puffs()) { FX->Sparks(At, Dir, 7, 700.f, 28.f, D()->LightColor * 8.f, 34.f, 0.25f); }
		R->Say(TEXT("Orb"), At, 1.1f, FMath::FRandRange(0.94f, 1.08f));
		Kick = 1.f;
		++Shots;
		NextShot = Clock + 0.17f;
		if (Shots >= Attack.Count) { Next(); }
		return;
	}
	if (Since() > 0.35f)
	{
		if (UAegisBossComponent* C = BossComp()) { if (Attack.WeakWindow > 0.f) { C->OpenWeakWindow(Attack.WeakWindow); } }
		Body(TEXT("PalmOff"), 0.f);
		Core->SetVisibility(false); Aura->SetVisibility(false); Light->SetIntensity(0.f);
		Finish(0.2f);
	}
}

void AAegisSeraphPalm::Abort() { if (Core) { Core->SetVisibility(false); Aura->SetVisibility(false); Light->SetIntensity(0.f); } Super::Abort(); }

AAegisSeraphOrb::AAegisSeraphOrb()
{
	PrimaryActorTick.bCanEverTick = true;
	RootComponent = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
	auto Ball = [this](const TCHAR* N)
	{
		UStaticMeshComponent* C = CreateDefaultSubobject<UStaticMeshComponent>(N);
		C->SetupAttachment(RootComponent);
		C->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		C->SetCanEverAffectNavigation(false);
		C->SetCastShadow(false);
		return C;
	};
	Core = Ball(TEXT("Core")); Aura = Ball(TEXT("Aura"));
	Light = CreateDefaultSubobject<UPointLightComponent>(TEXT("Light"));
	Light->SetupAttachment(RootComponent);
	Dress(Light, 420.f);
}

void AAegisSeraphOrb::Fire(AAegisSeraphimRig* InRig, const UAegisSeraphimData* InData, const FVector& Velocity, float InDamage)
{
	Rig = InRig; D = InData; V = Velocity; Damage = InDamage;
	Core->SetStaticMesh(D->Orb); Core->SetMaterial(0, D->OrbMaterial);
	Aura->SetStaticMesh(D->Orb); Aura->SetMaterial(0, D->OrbAuraMaterial);
	SetActorRotation(V.Rotation());
	// Drawn out along the flight: a bolt with a head, not a ball.
	Core->SetRelativeScale3D(FVector(0.62f, 0.13f, 0.13f)); Core->SetRelativeLocation(FVector(-16.f, 0, 0));
	Aura->SetRelativeScale3D(FVector(1.7f, 0.62f, 0.62f)); Aura->SetRelativeLocation(FVector(-46.f, 0, 0));
	Light->SetLightColor(D->LightColor); Light->SetIntensity(42.f);
	SetLifeSpan(3.f);
}

void AAegisSeraphOrb::Tick(float Dt)
{
	Super::Tick(Dt);
	if (!D) { return; }
	Age += Dt;
	const AAegisPlayerCharacter* P = Cast<AAegisPlayerCharacter>(UGameplayStatics::GetPlayerPawn(this, 0));
	const FVector From = GetActorLocation();
	if (P && Age < 0.35f)
	{
		const FVector To = (P->GetActorLocation() - From).GetSafeNormal();
		if (FVector::DotProduct(To, V.GetSafeNormal()) > 0.5f) { V = FMath::VInterpNormalRotationTo(V.GetSafeNormal(), To, Dt, 26.f) * V.Size(); SetActorRotation(V.Rotation()); }
	}
	const FVector To = From + V * Dt;
	if (P && !P->IsDead())
	{
		const FVector C = P->GetActorLocation(); const float H = P->GetSimpleCollisionHalfHeight() - 30.f;
		FVector A1, B1;
		FMath::SegmentDistToSegmentSafe(From, To, C - FVector(0, 0, H), C + FVector(0, 0, H), A1, B1);
		if (FVector::Dist(A1, B1) < 48.f) { SetActorLocation(A1); Strike(Rig.Get(), this, Damage, FVector::ZeroVector); Burst(-V.GetSafeNormal()); return; }
	}
	FHitResult Hit;
	FCollisionQueryParams Q(SCENE_QUERY_STAT(SeraphOrb), false, this);
	if (GetWorld()->LineTraceSingleByObjectType(Hit, From, To, FCollisionObjectQueryParams(ECC_WorldStatic), Q)) { SetActorLocation(Hit.ImpactPoint + Hit.ImpactNormal * 4.f); Burst(Hit.ImpactNormal); return; }
	SetActorLocation(To);
}

void AAegisSeraphOrb::Burst(const FVector& Normal)
{
	if (AAegisPuffFX* FX = AAegisPuffFX::Get(GetWorld(), D->Puffs))
	{
		FX->Sparks(GetActorLocation(), Normal, 16, 620.f, 65.f, D->LightColor * 9.f, 40.f, 0.45f);
		FAegisPuff C; C.P = GetActorLocation(); C.V = Normal * 70.f; C.Size0 = 26.f; C.Size1 = 95.f; C.Life = 0.45f; C.Opacity = 0.3f; C.Color = FLinearColor(0.72f, 0.82f, 0.95f); FX->Puff(C);
	}
	if (Rig.IsValid()) { Rig->Flash(GetActorLocation() + Normal * 20.f, 160.f, 0.16f); Rig->Say(TEXT("OrbHit"), GetActorLocation(), 0.75f); }
	Destroy();
}

// ---------------------------------------------------------------- combo

void AAegisSeraphCombo::Begin()
{
	AAegisSeraphimRig* R = Rig();
	if (!R || !D()) { Finish(); return; }
	if (R->IsAloft()) { R->SetWings(EAegisWingPose::Dive); return; }
	Stage = 1;
	Body(TEXT("Combo"), 0.f);
	R->SetWings(EAegisWingPose::Ready);
}

void AAegisSeraphCombo::Step(float Dt)
{
	AAegisSeraphimRig* R = Rig();
	AAegisEnemyBase* B = Boss();
	const AAegisPlayerCharacter* P = Player();
	if (!bBusy) { return; }
	if (!R || !B || !P) { Finish(); return; }
	const FVector To = P->GetActorLocation() - B->GetActorLocation();
	if (Stage == 0)
	{
		// Down in front of him in one swoop.
		const FVector Spot = P->GetActorLocation() - To.GetSafeNormal2D() * 330.f;
		const FVector Way = FVector(Spot.X, Spot.Y, R->FloorZ() + R->Half() + 8.f) - B->GetActorLocation();
		R->Steer((Way * 5.f).GetClampedToMaxSize(2100.f));
		Face(P->GetActorLocation(), Dt, 700.f);
		if (Way.Size() < 60.f || Clock > 1.1f) { R->Land(true); Body(TEXT("Combo"), 0.f); R->SetWings(EAegisWingPose::Ready); Next(); }
		return;
	}
	// The body move is keyed to these times.
	static constexpr float Hit[3] = { 0.62f, 1.16f, 1.98f };
	const float T = Since(), Was = T - Dt;
	bool bNearBlow = false, bCutting = false;
	for (const float H : Hit) { bNearBlow |= T > H - 0.13f && T < H + 0.12f; bCutting |= T > H - 0.10f && T < H + 0.16f; }
	R->SetTrail(bCutting);
	if (!bNearBlow && T < Hit[2]) { Face(P->GetActorLocation(), Dt, 330.f); }
	// A step into every blow, as far as he needs.
	float Go = 0.f;
	for (const float H : Hit) { if (T > H - 0.24f && T < H + 0.02f) { Go = FMath::Clamp((To.Size2D() - 210.f) / 0.24f, 0.f, H == Hit[2] ? 1500.f : 1150.f); } }
	Drive(B->GetActorForwardVector() * Go);
	for (int32 i = 0; i < 3; ++i)
	{
		if (Passed(Was, T, Hit[i] - 0.13f)) { R->Say(i == 2 ? TEXT("Heavy") : TEXT("Swing"), B->GetActorLocation(), 1.3f, 1.f - 0.06f * i); }
		if (!Passed(Was, T, Hit[i])) { continue; }
		if (i < 2) { Cut(D()->ComboReach, 72.f, Attack.Damage, 420.f); Shake(B->GetActorLocation(), 0.35f, 1500.f); continue; }
		// From above, into the floor: a ring of light runs out.
		const FVector G = Floor(R->SwordPoint(0.75f), 200.f, 500.f);
		if (!Cut(D()->ComboReach + 40.f, 32.f, Attack.Damage * 1.5f, 800.f)) { Blast(G, Attack.Radius, Attack.Damage * 0.8f, 700.f, 300.f, 90.f); }
		AAegisShockwaveFX::SpawnShockwave(GetWorld(), D()->SlamFX, G, Attack.Radius, 0.55f, B);
		if (AAegisPuffFX* FX = Puffs()) { FX->Sparks(G + FVector(0, 0, 10), FVector::UpVector, 34, 1000.f, 65.f, D()->LightColor * 9.f, 60.f, 0.8f); FX->Burst(G, 10, 60.f, 620.f, 40.f, 60.f, 200.f, 1.3f, DustColor, 0.35f); FX->Chunks(G, 7, 40.f, 300.f, 460.f, 0.04f, 0.16f, 3.f); }
		R->Flash(G + FVector(0, 0, 80), 1300.f, 0.35f);
		R->Say(TEXT("DiveHit"), G, 1.0f, 1.25f);
		Shake(G, 1.5f, 2600.f);
		if (BossComp()) { BossComp()->OpenWeakWindow(Attack.WeakWindow); }
	}
	if (T > Hit[2] + FMath::Max(0.55f, Attack.WeakWindow)) { Finish(); }
}

void AAegisSeraphCombo::Abort() { Super::Abort(); }

// ---------------------------------------------------------------- blink

void AAegisSeraphBlink::Begin()
{
	if (!Rig() || !D()) { Finish(); return; }
	Left = FMath::Max(1, Attack.Count);
	Body(TEXT("Fold"), 0.42f);
	Rig()->Gather(14, 240.f, 0.34f);
	Rig()->Say(TEXT("Blink"), Boss()->GetActorLocation(), 1.2f);
}

void AAegisSeraphBlink::Vanish()
{
	AAegisEnemyBase* B = Boss();
	AAegisSeraphimRig* R = Rig();
	if (bAway) { return; }
	bAway = true;
	const FVector C = B->GetActorLocation();
	R->Shed(C + FVector(0, 0, 40), 30, 620.f);
	R->Flash(C, 1400.f, 0.35f);
	if (AAegisPuffFX* FX = Puffs()) { FX->Sparks(C, FVector::UpVector, 46, 800.f, 180.f, D()->LightColor * 9.f, 55.f, 0.6f); for (int32 i = 0; i < 6; ++i) { FAegisPuff Q; Q.P = C + FMath::VRand() * 60.f; Q.V = FMath::VRand() * 160.f; Q.Size0 = 90.f; Q.Size1 = 260.f; Q.Life = 0.7f; Q.Opacity = 0.3f; Q.Color = FLinearColor(0.72f, 0.82f, 0.95f); FX->Puff(Q); } }
	B->SetActorHiddenInGame(true);
	B->SetActorEnableCollision(false);
	B->GetCharacterMovement()->StopMovementImmediately();
	B->GetCharacterMovement()->DisableMovement();
}

void AAegisSeraphBlink::Appear()
{
	AAegisEnemyBase* B = Boss();
	AAegisSeraphimRig* R = Rig();
	const AAegisPlayerCharacter* P = Player();
	if (!bAway || !B) { return; }
	bAway = false;
	FVector G = B->GetActorLocation() - FVector(0, 0, R ? R->Half() : 130.f);
	if (P && R)
	{
		// Behind his back; if there is a wall, at his side.
		const FVector Behind = -P->GetActorForwardVector().GetSafeNormal2D();
		for (const float Turn : { 0.f, 35.f, -35.f, 75.f, -75.f, 120.f, -120.f, 180.f })
		{
			FVector X;
			const FVector Dir = Behind.RotateAngleAxis(Turn, FVector::UpVector), Want = P->GetActorLocation() + Dir * 290.f;
			if (!R->Ground(Want, X, 60.f)) { continue; }
			FHitResult H;
			FCollisionQueryParams Q(SCENE_QUERY_STAT(SeraphBehind), false, this);
			if (GetWorld()->LineTraceSingleByObjectType(H, P->GetActorLocation(), X + FVector(0, 0, 110), FCollisionObjectQueryParams(ECC_WorldStatic), Q)) { continue; }
			G = X;
			break;
		}
	}
	if (R) { R->Land(true); }
	const float Half = R ? R->Half() : 130.f;
	B->SetActorLocationAndRotation(G + FVector(0, 0, Half + 3.f), FRotator(0.f, P ? (P->GetActorLocation() - G).Rotation().Yaw : 0.f, 0.f), false, nullptr, ETeleportType::TeleportPhysics);
	B->SetActorEnableCollision(true);
	B->SetActorHiddenInGame(false);
	B->GetCharacterMovement()->SetMovementMode(MOVE_Walking);
	if (R)
	{
		R->Shed(G + FVector(0, 0, 150), 18, 420.f);
		R->Flash(G + FVector(0, 0, 150), 1100.f, 0.3f);
		R->Say(TEXT("Blink"), G, 1.5f, 1.25f);
		R->SetWings(EAegisWingPose::Glory);
	}
}

void AAegisSeraphBlink::Step(float Dt)
{
	AAegisSeraphimRig* R = Rig();
	AAegisEnemyBase* B = Boss();
	if (!bBusy) { return; }
	if (!R || !B || !Player()) { Finish(); return; }
	if (Stage == 0) { if (R->IsAloft()) { R->Steer(FVector::ZeroVector); } if (Since() > 0.34f) { Vanish(); Next(); } }
	else if (Stage == 1) { if (Since() > 0.30f) { Appear(); Body(TEXT("Behind"), Attack.Telegraph * 1.6f); R->SetCharge(0.7f); Next(); } }
	else
	{
		const float T = Since(), Was = T - Dt;
		if (T < Attack.Telegraph - 0.12f) { Face(Player()->GetActorLocation(), Dt, 200.f); }
		R->SetTrail(T > Attack.Telegraph - 0.12f && T < Attack.Telegraph + 0.16f);
		if (Passed(Was, T, Attack.Telegraph - 0.12f)) { R->Say(TEXT("Heavy"), B->GetActorLocation(), 1.4f, 1.1f); }
		if (Passed(Was, T, Attack.Telegraph)) { Cut(D()->ComboReach, 66.f, Attack.Damage, 700.f); R->SetCharge(0.f); Shake(B->GetActorLocation(), 0.8f, 1800.f); }
		if (T > Attack.Telegraph + 0.42f)
		{
			if (--Left > 0) { Stage = 0; StageAt = Clock - 0.12f; Body(TEXT("Fold"), 0.42f); R->Gather(10, 220.f, 0.25f); }
			else { R->SetTrail(false); R->SetWings(EAegisWingPose::Ready); if (BossComp()) { BossComp()->OpenWeakWindow(Attack.WeakWindow); } Finish(); }
		}
	}
}

void AAegisSeraphBlink::Abort() { Appear(); Super::Abort(); }

// ---------------------------------------------------------------- rain of swords

void AAegisSeraphRain::Begin()
{
	AAegisSeraphimRig* R = Rig();
	if (!R || !D()) { Finish(); return; }
	Body(TEXT("Rain"), 0.f);
	R->TakeOff();
	R->SetWings(EAegisWingPose::Glory);
	R->SetCharge(0.9f);
	R->SetWind(1.f);
	R->Say(TEXT("Rain"), Boss()->GetActorLocation(), 1.7f);
	Blades = NewObject<UInstancedStaticMeshComponent>(this);
	Blades->SetMobility(EComponentMobility::Movable);
	Blades->SetStaticMesh(D()->LightSword);
	Blades->SetMaterial(0, D()->LightSwordMaterial);
	Blades->SetNumCustomDataFloats(2);
	Blades->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Blades->SetCanEverAffectNavigation(false);
	Blades->SetCastShadow(false);
	Blades->SetUsingAbsoluteLocation(true); Blades->SetUsingAbsoluteRotation(true); Blades->SetUsingAbsoluteScale(true);
	Blades->SetupAttachment(RootComponent);
	Blades->RegisterComponent();
	Blades->SetWorldTransform(FTransform::Identity);
	NextSword = Attack.Telegraph;
}

void AAegisSeraphRain::Draw()
{
	TArray<FTransform> Xf;
	TArray<float> Cd;
	for (const FSword& S : Swords)
	{
		const float Age = Clock - S.Born, Hang = S.Fall - S.Born;
		FVector P = S.At; float Show = 1.f, Hot = 0.f, Grow = 1.f;
		const FVector Up = (FVector::UpVector + S.Lean).GetSafeNormal();
		if (S.Hit >= 0.f) { Show = 1.f - MoveEase((Clock - S.Hit - 1.1f) / 0.6f); Hot = FMath::Max(0.f, 1.f - (Clock - S.Hit) * 3.f); P -= Up * 55.f; }
		else
		{
			const float T = Clock - S.Fall;
			Grow = MoveEase(Age / 0.35f); Show = MoveEase(Age / 0.2f); Hot = 0.4f * (1.f - Age / FMath::Max(0.1f, Hang)) + (T > -0.12f ? 1.f : 0.f);
			P += Up * (T < 0.f ? 900.f + 60.f * MoveEase((T + 0.2f) / 0.2f) : FMath::Max(0.f, 960.f - 5200.f * T * (0.6f + 2.f * T)));
		}
		Xf.Emplace(FRotationMatrix::MakeFromXZ(Up, FVector::ForwardVector.RotateAngleAxis(S.Born * 977.f, FVector::UpVector)).ToQuat(), P, FVector(2.7f * Grow, 3.0f, 2.6f));
		Cd.Append({ Show, 1.f + 2.5f * Hot });
	}
	if (Blades->GetInstanceCount() != Xf.Num()) { Blades->ClearInstances(); if (Xf.Num()) { Blades->AddInstances(Xf, false, true); } }
	else if (Xf.Num()) { Blades->BatchUpdateInstancesTransforms(0, Xf, true, false, true); }
	for (int32 i = 0; i < Xf.Num(); ++i) { Blades->SetCustomData(i, MakeArrayView(&Cd[i * 2], 2), i == Xf.Num() - 1); }
}

void AAegisSeraphRain::Step(float Dt)
{
	AAegisSeraphimRig* R = Rig();
	AAegisEnemyBase* B = Boss();
	const AAegisPlayerCharacter* P = Player();
	if (!Blades || !R || !P) { if (bBusy) { Finish(); } return; }
	const float Hang = 1.15f;
	if (bBusy && B)
	{
		R->Steer(FVector(0, 0, FMath::Clamp((R->FloorZ() + R->Half() + D()->HoverHeight * 1.35f - B->GetActorLocation().Z) * 1.5f, -300.f, 700.f)));
		Face(P->GetActorLocation(), Dt, 160.f);
		if (Clock > NextSword && Made < Attack.Count)
		{
			// Every third one right where he is going; the others close the ways around him.
			NextSword = Clock + 0.17f;
			FVector To = P->GetActorLocation() + P->GetVelocity() * FVector(1, 1, 0) * Hang * 0.55f;
			if (Made % 3) { To += FVector(FMath::FRandRange(170.f, Attack.Range * 0.16f), 0, 0).RotateAngleAxis(Made * 137.5f, FVector::UpVector); }
			FVector G;
			if (R->Ground(To, G, 220.f))
			{
				FSword S; S.At = G; S.Lean = FVector(FMath::FRandRange(-0.12f, 0.12f), FMath::FRandRange(-0.12f, 0.12f), 0); S.Born = Clock; S.Fall = Clock + Hang;
				S.Spot = Mark(G, Attack.Radius, Attack.Color);
				Swords.Add(S);
				R->Say(TEXT("RainFall"), G + FVector(0, 0, 700), 0.6f, FMath::FRandRange(0.9f, 1.15f));
			}
			++Made;
		}
	}
	for (int32 i = Swords.Num() - 1; i >= 0; --i)
	{
		FSword& S = Swords[i];
		if (S.Hit >= 0.f) { if (Clock > S.Hit + 1.75f) { Swords.RemoveAt(i); } continue; }
		S.Spot.Set((Clock - S.Born) / Hang, Clock > S.Fall - 0.3f);
		const float T = Clock - S.Fall;
		if (T > 0.f && 960.f - 5200.f * T * (0.6f + 2.f * T) <= 0.f)
		{
			S.Hit = Clock; ++Fallen;
			S.Spot.Hide();
			Blast(S.At, Attack.Radius, Attack.Damage, 380.f, 220.f, 220.f);
			if (AAegisPuffFX* FX = Puffs()) { FX->Sparks(S.At + FVector(0, 0, 12), FVector::UpVector, 18, 900.f, 55.f, D()->LightColor * 9.f, 55.f, 0.6f); FX->Burst(S.At, 6, 40.f, 420.f, 40.f, 50.f, 160.f, 1.2f, DustColor, 0.34f); FX->Chunks(S.At, 4, 30.f, 240.f, 380.f, 0.03f, 0.12f, 2.5f); }
			R->Flash(S.At + FVector(0, 0, 90), 320.f, 0.22f);
			R->Say(TEXT("RainHit"), S.At, 1.1f, FMath::FRandRange(0.9f, 1.12f));
			Shake(S.At, 0.7f, 1900.f);
		}
	}
	Draw();
	if (bBusy && Made >= Attack.Count && Clock > NextSword + Hang * 0.6f)
	{
		bBusy = false;
		R->SetCharge(0.f);
		R->SetWind(0.4f);
		Body(TEXT("PalmOff"), 0.f);
		if (BossComp() && Attack.WeakWindow > 0.f) { BossComp()->OpenWeakWindow(Attack.WeakWindow); }
	}
	if (!bBusy && Swords.IsEmpty()) { Destroy(); }
}

void AAegisSeraphRain::Abort()
{
	bBusy = false;
	for (FSword& S : Swords) { if (S.Hit < 0.f) { S.Spot.Hide(); S.Hit = Clock - 1.1f; } }
	if (AAegisSeraphimRig* R = Rig()) { R->SetCharge(0.f); R->SetWind(0.f); }
}
