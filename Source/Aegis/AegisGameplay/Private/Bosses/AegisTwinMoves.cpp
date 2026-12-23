// GDD §21.8 Kastor and Polluks (see header)

#include "Bosses/AegisTwinMoves.h"
#include "AegisGameplayTags.h"
#include "AegisPlayerCharacter.h"
#include "Animation/AegisLocomotionAnim.h"
#include "Components/AudioComponent.h"
#include "Components/InstancedStaticMeshComponent.h"
#include "Components/PointLightComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Enemies/AegisBossComponent.h"
#include "Enemies/AegisEnemyBase.h"
#include "Environment/AegisPuffFX.h"
#include "Environment/AegisShockwaveFX.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "Kismet/GameplayStatics.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "NavigationSystem.h"

// ---------------------------------------------------------------- lightning

void UAegisArcComponent::Setup(UStaticMesh* Cylinder, UMaterialInterface* Material, const FLinearColor& Color, float Glow)
{
	if (Bolts || !Cylinder) { return; }
	Bolts = NewObject<UInstancedStaticMeshComponent>(GetOwner());
	Bolts->SetMobility(EComponentMobility::Movable);
	Bolts->SetStaticMesh(Cylinder);
	if (Material)
	{
		UMaterialInstanceDynamic* M = UMaterialInstanceDynamic::Create(Material, this);
		M->SetVectorParameterValue(TEXT("Color"), Color);
		M->SetScalarParameterValue(TEXT("Glow"), Glow);
		Bolts->SetMaterial(0, M);
	}
	Bolts->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Bolts->SetCastShadow(false);
	Bolts->SetCanEverAffectNavigation(false);
	Bolts->SetUsingAbsoluteLocation(true); Bolts->SetUsingAbsoluteRotation(true); Bolts->SetUsingAbsoluteScale(true);
	Bolts->SetupAttachment(this);
	Bolts->RegisterComponent();
	Bolts->SetWorldTransform(FTransform::Identity);
}

void UAegisArcComponent::Clear() { if (Bolts) { Bolts->ClearInstances(); } }

void UAegisArcComponent::Draw(const TArray<FVector>& Path, float Width, float Jitter, float Dt, int32 Strands)
{
	if (!Bolts || Path.Num() < 2) { return; }
	Next -= Dt;
	if (Next > 0.f) { return; }
	Next = FMath::FRandRange(0.035f, 0.065f);
	TArray<FTransform> T;
	auto Bolt = [&](const FVector& A, const FVector& B, float W)
	{
		const FVector D = B - A;
		if (D.SizeSquared() < 1.f) { return; }
		T.Add(FTransform(FRotationMatrix::MakeFromZ(D).ToQuat(), (A + B) * 0.5f, FVector(W, W, D.Size() * 1.04f) / 100.f));
	};
	for (int32 s = 0; s < Strands; ++s)
	{
		const float W = Width * (s == 0 ? 1.f : 0.45f), J = Jitter * (s == 0 ? 0.6f : 1.35f);
		FVector Was = Path[0];
		for (int32 i = 0; i + 1 < Path.Num(); ++i)
		{
			const FVector D = Path[i + 1] - Path[i];
			const int32 N = FMath::Clamp(FMath::RoundToInt(D.Size() / 62.f), 1, 40);
			for (int32 k = 1; k <= N; ++k)
			{
				FVector P = Path[i] + D * (float(k) / N);
				const bool bEnd = i + 2 == Path.Num() && k == N;
				if (!bEnd) { P += FMath::VRand() * J * FMath::FRandRange(0.25f, 1.f); }
				Bolt(Was, P, W * FMath::FRandRange(0.7f, 1.25f));
				if (s == 0 && FMath::FRand() < 0.12f)
				{
					// A branch that ends in the air or at the floor.
					FVector Q = P;
					const FVector Go = (FMath::VRand() + D.GetSafeNormal() * 0.5f).GetSafeNormal();
					for (int32 b = 0; b < 3; ++b) { const FVector R = Q + (Go + FMath::VRand() * 0.6f) * 34.f; Bolt(Q, R, W * 0.35f); Q = R; }
				}
				Was = P;
			}
		}
	}
	Bolts->ClearInstances();
	Bolts->AddInstances(T, false, true);
}

// ---------------------------------------------------------------- the bond

void AAegisTwinChain::Begin()
{
	const UAegisTwinMoveData* Q = D();
	Other = BossComp() ? BossComp()->GetTwin() : nullptr;
	if (!Q || !Other.IsValid() || Other->IsDead()) { bBusy = false; Destroy(); return; }
	Arc = NewObject<UAegisArcComponent>(this);
	Arc->SetupAttachment(RootComponent);
	Arc->RegisterComponent();
	Arc->Setup(Q->ArcMesh, Q->ArcMaterial, Q->ArcColor);
	for (int32 i = 0; i < 3; ++i)
	{
		UPointLightComponent* L = NewObject<UPointLightComponent>(this);
		L->SetupAttachment(RootComponent);
		L->SetMobility(EComponentMobility::Movable);
		L->SetIntensityUnits(ELightUnits::Candelas);
		L->SetIntensity(0.f);
		L->SetLightColor(Q->ArcColor);
		L->SetAttenuationRadius(620.f);
		L->SetCastShadows(false);
		L->RegisterComponent();
		Lights.Add(L);
	}
	const FVector P = Player()->GetActorLocation(), A = Boss()->GetActorLocation() - P;
	Orbit = A.Rotation().Yaw;
	Turn = FMath::RandBool() ? 1.f : -1.f;
	Body(TEXT("Tether"), Attack.Telegraph + Q->SweepSeconds + 0.6f);
	if (UAegisLocomotionAnim* An = Cast<UAegisLocomotionAnim>(Other->GetMesh()->GetAnimInstance())) { An->PlayMove(TEXT("Tether"), Attack.Telegraph + Q->SweepSeconds + 0.6f); }
	Other->CancelAttack();
	Sound(Q->ChargeSound, Boss()->GetActorLocation());
	Sound(Q->ChargeSound, Other->GetActorLocation(), 0.8f, 0.9f);
	if (Q->ArcLoop) { Hum = UGameplayStatics::SpawnSoundAtLocation(this, Q->ArcLoop, P, FRotator::ZeroRotator, 0.35f); }
}

void AAegisTwinChain::Circle(AAegisEnemyBase* E, float Side, float Dt)
{
	const UAegisTwinMoveData* Q = D();
	const AAegisPlayerCharacter* P = Player();
	// On a circle around the player, opposite each other; nearer walls the way is cut by the navmesh.
	const FVector Slot = P->GetActorLocation() + FRotator(0, Orbit + Side, 0).Vector() * Q->OrbitRadius;
	FNavLocation N;
	const UNavigationSystemV1* Nav = FNavigationSystem::GetCurrent<UNavigationSystemV1>(GetWorld());
	const FVector Go = Nav && Nav->ProjectPointToNavigation(Slot, N, FVector(500, 500, 300)) ? N.Location : E->GetActorLocation();
	const FVector D2 = (Go - E->GetActorLocation()) * FVector(1, 1, 0);
	const float Speed = FMath::Min(Attack.Speed, (float)D2.Size() * 4.f);
	const FVector V = D2.GetSafeNormal() * Speed;
	E->GetCharacterMovement()->Velocity = FMath::VInterpTo(E->GetCharacterMovement()->Velocity, FVector(V.X, V.Y, 0), Dt, 6.f);
	E->AddActorWorldOffset(E->GetCharacterMovement()->Velocity * FVector(1, 1, 0) * Dt, true);
	const AAegisEnemyBase* Mate = E == Boss() ? Other.Get() : Boss();
	const FRotator Look(0, (Mate->GetActorLocation() - E->GetActorLocation()).Rotation().Yaw, 0);
	E->SetActorRotation(FMath::RInterpTo(E->GetActorRotation(), Look, Dt, 6.f));
}

void AAegisTwinChain::Step(float Dt)
{
	const UAegisTwinMoveData* Q = D();
	AAegisPlayerCharacter* P = Player();
	if (bDone || !Q || !P || !Boss() || !Other.IsValid() || Boss()->IsDead() || Other->IsDead()) { End(); return; }
	AAegisEnemyBase* A = Boss();
	AAegisEnemyBase* B = Other.Get();
	if (UAegisBossComponent* OB = B->FindComponentByClass<UAegisBossComponent>()) { OB->Stall(0.25f); }
	const float LiveAt = Attack.Telegraph, EndAt = LiveAt + Q->SweepSeconds;
	Orbit += Turn * Dt * (Clock > LiveAt ? 34.f : 8.f);
	Circle(A, 0.f, Dt);
	Circle(B, 180.f, Dt);
	if (!bLive && Clock >= LiveAt)
	{
		bLive = true;
		Sound(Q->ZapSound, P->GetActorLocation(), 0.8f);
		if (Hum) { Hum->SetVolumeMultiplier(1.f); }
	}
	// From the hands down to the floor and across.
	const float FA = Floor(A->GetActorLocation()).Z, FB = Floor(B->GetActorLocation()).Z;
	const FVector HA = A->GetMesh()->GetSocketLocation(TEXT("hand_l")), HB = B->GetMesh()->GetSocketLocation(TEXT("hand_l"));
	const FVector Way = (B->GetActorLocation() - A->GetActorLocation()).GetSafeNormal2D();
	FVector GA = A->GetActorLocation() + Way * 95.f, GB = B->GetActorLocation() - Way * 95.f;
	GA.Z = FA + Q->ArcHeight; GB.Z = FB + Q->ArcHeight;
	Width = FMath::FInterpTo(Width, bLive ? 5.5f : 1.3f, Dt, 12.f);
	Arc->Draw({ HA, GA, FMath::Lerp(GA, GB, 0.5f), GB, HB }, Width, bLive ? 20.f : 9.f, Dt, bLive ? 3 : 1);
	const FVector Near = FMath::ClosestPointOnSegment(FVector(P->GetActorLocation().X, P->GetActorLocation().Y, GA.Z), GA, GB);
	if (Hum) { Hum->SetWorldLocation(Near); }
	for (int32 i = 0; i < Lights.Num(); ++i)
	{
		Lights[i]->SetWorldLocation(i == 0 ? Near + FVector(0, 0, 40) : (i == 1 ? HA : HB));
		Lights[i]->SetIntensity((bLive ? 22.f : 5.f) * FMath::FRandRange(0.6f, 1.3f) * (i == 0 ? 1.f : 0.6f));
	}
	if (AAegisPuffFX* FX = Puffs(); FX && bLive && FMath::FRand() < Dt * 40.f)
	{
		const FVector S = FMath::Lerp(GA, GB, FMath::FRand());
		FX->Sparks(S, FVector::UpVector, 2, 420.f, 70.f, Q->ArcColor * 9.f, 22.f, 0.5f);
	}
	if (bLive && Clock > NextZap && FVector::Dist2D(P->GetActorLocation(), Near) < 48.f && FVector::Dist2D(Near, GA) > 1.f && FeetOver(GA.Z - Q->ArcHeight) < Q->Clear)
	{
		NextZap = Clock + 0.9f;
		Hurt(Attack.Damage, FVector(0, 0, 260), AegisTags::Damage_Type_Shock);
		Sound(Q->ZapSound, P->GetActorLocation());
		if (AAegisPuffFX* FX = Puffs()) { FX->Sparks(P->GetActorLocation() - FVector(0, 0, 60), FVector::UpVector, 24, 700.f, 80.f, Q->ArcColor * 10.f, 30.f, 0.6f); }
	}
	if (Clock > EndAt) { End(); }
}

void AAegisTwinChain::End()
{
	if (bDone) { return; }
	bDone = true; bLive = false; bBusy = false;
	if (Arc) { Arc->Clear(); }
	for (UPointLightComponent* L : Lights) { L->SetVisibility(false); }
	if (Hum) { Hum->FadeOut(0.25f, 0.f); }
	for (AAegisEnemyBase* E : { Boss(), Other.Get() })
	{
		UAegisLocomotionAnim* An = E && E->GetMesh() ? Cast<UAegisLocomotionAnim>(E->GetMesh()->GetAnimInstance()) : nullptr;
		if (An) { An->StopMove(TEXT("Tether")); }
	}
	SetLifeSpan(0.5f);
}

void AAegisTwinChain::Abort() { Super::Abort(); End(); }

// ---------------------------------------------------------------- the survivor

void AAegisTwinTake::Begin()
{
	const UAegisTwinMoveData* Q = D();
	const AAegisEnemyBase* T = BossComp() ? BossComp()->GetTwin() : nullptr;
	const UAegisBossComponent* TB = T ? T->FindComponentByClass<UAegisBossComponent>() : nullptr;
	if (!Q || !TB) { bBusy = false; Destroy(); return; }
	Arc = NewObject<UAegisArcComponent>(this);
	Arc->SetupAttachment(RootComponent);
	Arc->RegisterComponent();
	Arc->Setup(Q->ArcMesh, Q->ArcMaterial, Q->ArcColor);
	Weapon = NewObject<UStaticMeshComponent>(this);
	Weapon->SetMobility(EComponentMobility::Movable);
	Weapon->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Weapon->SetUsingAbsoluteLocation(true); Weapon->SetUsingAbsoluteRotation(true); Weapon->SetUsingAbsoluteScale(true);
	Weapon->SetupAttachment(RootComponent);
	Weapon->RegisterComponent();
	if (UStaticMeshComponent* W = TB->GetHandWeapon())
	{
		Weapon->SetStaticMesh(W->GetStaticMesh());
		From = W->GetComponentLocation(); FromQ = W->GetComponentQuat();
		Weapon->SetWorldTransform(W->GetComponentTransform());
		W->SetVisibility(false);
	}
	else { From = T->GetActorLocation(); }
	Body(TEXT("Take"), 1.9f);
	Sound(Q->ChargeSound, Boss()->GetActorLocation(), 1.f, 0.85f);
}

void AAegisTwinTake::Step(float Dt)
{
	const UAegisTwinMoveData* Q = D();
	if (!Boss() || !BossComp()) { Abort(); return; }
	const FVector Hand = Boss()->GetMesh()->GetSocketLocation(TEXT("hand_l"));
	Face(From, Dt, 420.f);
	if (!bTaken)
	{
		const float U = FMath::SmoothStep(0.45f, 1.05f, Clock);
		const FVector At = FMath::Lerp(From, Hand, U * U) + FVector(0, 0, 190.f * FMath::Sin(U * UE_PI));
		Weapon->SetWorldLocationAndRotation(At, FromQ * FQuat(FVector(0.3f, 0.8f, 0.5f).GetSafeNormal(), U * 9.f));
		Arc->Draw({ Hand, At }, 3.4f, 15.f, Dt, 2);
		if (AAegisPuffFX* FX = Puffs(); FX && FMath::FRand() < Dt * 30.f) { FX->Sparks(At, FVector::UpVector, 3, 380.f, 80.f, Q->ArcColor * 9.f, 22.f, 0.5f); }
		if (U >= 1.f)
		{
			bTaken = true;
			Weapon->SetVisibility(false);
			BossComp()->Inherit();
			Arc->Clear();
			const FVector F = Floor(Boss()->GetActorLocation());
			if (Q->SlamFX) { AAegisShockwaveFX::SpawnShockwave(GetWorld(), Q->SlamFX, F, 700.f, 0.8f, Boss()); }
			if (AAegisPuffFX* FX = Puffs()) { FX->Sparks(Hand, FVector::UpVector, 60, 1200.f, 90.f, Q->ArcColor * 10.f, 46.f, 0.8f); }
			Sound(Q->TakeSound, Hand);
			Shake(F, 4.f);
		}
	}
	if (Clock > 1.9f) { bBusy = false; Destroy(); }
}

void AAegisTwinTake::Abort()
{
	if (!bTaken && BossComp()) { BossComp()->Inherit(); }
	bTaken = true;
	Super::Abort();
	SetLifeSpan(0.1f);
}
