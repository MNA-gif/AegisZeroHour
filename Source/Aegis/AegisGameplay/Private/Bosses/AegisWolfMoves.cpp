// GDD §21.8 Vural (see header)

#include "Bosses/AegisWolfMoves.h"
#include "AegisGameplayTags.h"
#include "AegisPlayerCharacter.h"
#include "Components/CapsuleComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Enemies/AegisBossComponent.h"
#include "Enemies/AegisEnemyBase.h"
#include "Environment/AegisPuffFX.h"
#include "Environment/AegisShockwaveFX.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "Kismet/GameplayStatics.h"
#include "NavigationSystem.h"

// ---------------------------------------------------------------- image

AAegisWolfImage::AAegisWolfImage()
{
	// The body is only a shell for bullets; what is seen are the copies.
	Mesh->SetMobility(EComponentMobility::Movable);
	Mesh->SetHiddenInGame(true);
	Mesh->SetCastShadow(false);
	Mesh->SetCanEverAffectNavigation(false);
	Mesh->SetCollisionProfileName(TEXT("NoCollision"));
}

void AAegisWolfImage::Copy(AAegisEnemyBase* Boss, const UAegisWolfMoveData* InData)
{
	Look = InData;
	Mesh->SetStaticMesh(LoadObject<UStaticMesh>(nullptr, TEXT("/Engine/BasicShapes/Cylinder.Cylinder")));
	Mesh->SetWorldScale3D(FVector(0.62f, 0.62f, 1.8f));
	Mesh->SetCollisionEnabled(ECollisionEnabled::QueryOnly);
	Mesh->SetCollisionResponseToAllChannels(ECR_Ignore);
	Mesh->SetCollisionResponseToChannel(ECC_Visibility, ECR_Block);
	TInlineComponentArray<USkeletalMeshComponent*> All(Boss);
	const FTransform Root = Boss->GetActorTransform();
	for (USkeletalMeshComponent* S : All)
	{
		if (!S->GetSkeletalMeshAsset() || S->bHiddenInGame) { continue; }
		USkeletalMeshComponent* C = NewObject<USkeletalMeshComponent>(this);
		C->SetSkeletalMeshAsset(S->GetSkeletalMeshAsset());
		for (int32 i = 0; i < S->GetNumMaterials(); ++i) { C->SetMaterial(i, S->GetMaterial(i)); }
		C->SetUsingAbsoluteScale(true);
		C->SetupAttachment(RootComponent);
		C->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		C->SetCastShadow(false);                 // the tell: only the real one has a shadow
		C->RegisterComponent();
		const FTransform Rel = S->GetComponentTransform().GetRelativeTransform(Root);
		C->SetWorldTransform(Rel * FTransform(GetActorRotation(), GetActorLocation()));
		C->SetLeaderPoseComponent(S, true);
		if (Look && Look->ImageMaterial) { C->SetOverlayMaterial(Look->ImageMaterial); }
		Bodies.Add(C);
		// The knife too: without it the image gives itself away.
		TArray<USceneComponent*> Held;
		S->GetChildrenComponents(false, Held);
		for (USceneComponent* H : Held)
		{
			const UStaticMeshComponent* K = Cast<UStaticMeshComponent>(H);
			if (!K || !K->GetStaticMesh() || K->bHiddenInGame || K->GetAttachSocketName().IsNone()) { continue; }
			UStaticMeshComponent* N = NewObject<UStaticMeshComponent>(this);
			N->SetStaticMesh(K->GetStaticMesh());
			N->SetCollisionEnabled(ECollisionEnabled::NoCollision);
			N->SetCastShadow(false);
			N->SetupAttachment(C, K->GetAttachSocketName());
			N->SetRelativeTransform(K->GetRelativeTransform());
			N->RegisterComponent();
		}
	}
}

bool AAegisWolfImage::ApplyBreakDamage(float Damage, FVector From, float Force)
{
	if (bGone || Damage <= 0.f) { return false; }
	Dissolve();
	return true;
}

void AAegisWolfImage::Dissolve()
{
	if (bGone) { return; }
	bGone = true;
	if (Look)
	{
		if (AAegisPuffFX* FX = AAegisPuffFX::Get(GetWorld(), Look->Puffs))
		{
			for (int32 i = 0; i < 9; ++i)
			{
				FAegisPuff Q; Q.P = GetActorLocation() + FVector(FMath::FRandRange(-24.f, 24.f), FMath::FRandRange(-24.f, 24.f), -80.f + 20.f * i); Q.V = FMath::VRand() * 110.f + FVector(0, 0, 60); Q.Size0 = 75.f; Q.Size1 = 230.f; Q.Life = 1.1f; Q.Drag = 2.f; Q.Opacity = 0.85f; Q.Color = Look->SmokeColor;
				FX->Puff(Q);
			}
		}
		if (Look->ImageSound) { UGameplayStatics::PlaySoundAtLocation(this, Look->ImageSound, GetActorLocation(), 0.9f, FMath::FRandRange(0.92f, 1.1f)); }
	}
	Destroy();
}

// ---------------------------------------------------------------- common

void AAegisWolfMove::Smoke(const FVector& At, int32 Count, float Size) const
{
	const UAegisWolfMoveData* Q = D();
	if (AAegisPuffFX* FX = Puffs())
	{
		for (int32 i = 0; i < Count; ++i)
		{
			const FVector R = FMath::VRand() * FVector(1, 1, 0.55f);
			FAegisPuff M; M.P = At + R * Size * 0.4f + FVector(0, 0, FMath::FRandRange(-60.f, 80.f)); M.V = R * Size * 1.9f + FVector(0, 0, 40); M.Size0 = Size * 0.6f; M.Size1 = Size * 2.f; M.Life = FMath::FRandRange(1.1f, 2.1f); M.Drag = 3.f; M.Opacity = 0.85f; M.Color = Q->SmokeColor;
			FX->Puff(M);
		}
	}
}

void AAegisWolfMove::Vanish()
{
	AAegisEnemyBase* B = Boss();
	if (!B || bAway) { return; }
	bAway = true;
	Smoke(B->GetActorLocation(), 16, 130.f);
	if (D()) { Sound(D()->VanishSound, B->GetActorLocation()); }
	B->SetActorHiddenInGame(true);
	B->SetActorEnableCollision(false);
	B->GetCharacterMovement()->StopMovementImmediately();
	B->GetCharacterMovement()->DisableMovement();
}

void AAegisWolfMove::Appear(const FVector& Ground, bool bSmoke)
{
	AAegisEnemyBase* B = Boss();
	if (!B || !bAway) { return; }
	bAway = false;
	const FVector At = Ground + FVector(0, 0, B->GetSimpleCollisionHalfHeight() + 3.f);
	const FVector Look = Player() ? Player()->GetActorLocation() - At : B->GetActorForwardVector();
	B->SetActorLocationAndRotation(At, FRotator(0, Look.Rotation().Yaw, 0), false, nullptr, ETeleportType::TeleportPhysics);
	B->SetActorEnableCollision(true);
	B->SetActorHiddenInGame(false);
	B->GetCharacterMovement()->SetMovementMode(MOVE_Walking);
	if (bSmoke) { Smoke(At, 10, 105.f); }
}

bool AAegisWolfMove::OnFloor(const FVector& Near, FVector& Out, float Reach) const
{
	const UNavigationSystemV1* Nav = FNavigationSystem::GetCurrent<UNavigationSystemV1>(GetWorld());
	FNavLocation N;
	if (!Nav || !Nav->ProjectPointToNavigation(Near, N, FVector(Reach, Reach, 260.f))) { return false; }
	Out = Floor(N.Location, 60.f, 200.f);
	return true;
}

/** Nothing between the player and this place. */
bool AAegisWolfMove::IsFree(const FVector& Ground) const
{
	FHitResult H;
	FCollisionQueryParams Q(SCENE_QUERY_STAT(WolfFree), false, this);
	Q.AddIgnoredActor(Boss()); Q.AddIgnoredActor(Player());
	return !GetWorld()->LineTraceSingleByChannel(H, Player()->GetActorLocation(), Ground + FVector(0, 0, 90), ECC_Visibility, Q);
}

void AAegisWolfMove::Abort()
{
	Super::Abort();
	if (bAway && Boss())
	{
		FVector G;
		if (!OnFloor(Boss()->GetActorLocation(), G, 900.f)) { G = Floor(Boss()->GetActorLocation()); }
		Appear(G);
	}
}

void AAegisWolfMove::EndPlay(const EEndPlayReason::Type Reason)
{
	if (bAway && Reason == EEndPlayReason::Destroyed && Boss()) { Appear(Floor(Boss()->GetActorLocation())); }
	Super::EndPlay(Reason);
}

// ---------------------------------------------------------------- smoke and images

void AAegisWolfSmoke::Begin()
{
	Body(TEXT("Vanish"), 0.8f);
	if (D()) { Sound(D()->GrowlSound, Boss()->GetActorLocation()); }
}

int32 AAegisWolfSmoke::GetImagesLeft() const
{
	int32 N = 0;
	for (const AAegisWolfImage* I : Images) { if (IsValid(I) && !I->IsGone()) { ++N; } }
	return N;
}

void AAegisWolfSmoke::ClearImages()
{
	for (AAegisWolfImage* I : Images) { if (IsValid(I)) { I->Dissolve(); } }
	Images.Reset();
}

void AAegisWolfSmoke::Abort() { Super::Abort(); ClearImages(); SetLifeSpan(0.2f); }

void AAegisWolfSmoke::Step(float Dt)
{
	const UAegisWolfMoveData* Q = D();
	AAegisPlayerCharacter* P = Player();
	AAegisEnemyBase* B = Boss();
	if (!Q || !P || !B || !bBusy) { bBusy = false; return; }
	// Smoke hangs around the player the whole time.
	if (State > 0 && Clock > NextFog)
	{
		NextFog = Clock + 0.03f;
		if (AAegisPuffFX* FX = Puffs())
		{
			const float A = FMath::FRandRange(0.f, UE_TWO_PI), R = FMath::FRandRange(0.4f, 1.5f) * Q->RingRadius;
			const FVector Try = P->GetActorLocation() + FVector(FMath::Cos(A) * R, FMath::Sin(A) * R, 40.f);
			FHitResult Under;
			if (GetWorld()->LineTraceSingleByChannel(Under, Try, Try - FVector(0, 0, 420.f), ECC_WorldStatic))   // no fog over an edge
			{
				FAegisPuff M; M.P = Under.ImpactPoint + FVector(0, 0, FMath::FRandRange(20.f, 120.f)); M.V = FVector(-FMath::Sin(A), FMath::Cos(A), 0.05f) * 130.f; M.Size0 = 170.f; M.Size1 = 520.f; M.Life = 2.6f; M.Drag = 0.6f; M.Opacity = 0.42f; M.Color = Q->SmokeColor;
				FX->Puff(M);
			}
		}
	}
	if (State == 0)
	{
		Face(P->GetActorLocation(), Dt);
		if (Clock > 0.55f) { Vanish(); State = 1; }
		return;
	}
	if (State == 1)
	{
		if (Clock < Attack.Telegraph) { return; }
		// He and his images stand around the player, all in the same pose.
		const int32 N = FMath::Max(2, Attack.Count);
		const float A0 = FMath::FRandRange(0.f, 360.f);
		TArray<FVector> Spots;
		for (int32 i = 0; i < N; ++i)
		{
			FVector G;
			const FVector Dir = FRotator(0, A0 + 360.f * i / N, 0).Vector();
			for (float R : { 1.f, 0.75f, 0.55f }) { if (OnFloor(P->GetActorLocation() + Dir * Q->RingRadius * R, G, 120.f) && IsFree(G)) { Spots.Add(G); break; } }
		}
		if (Spots.Num() == 0) { Abort(); return; }
		const int32 Real = FMath::RandRange(0, Spots.Num() - 1);
		Appear(Spots[Real]);
		Body(TEXT("Stalk"), Q->HuntSeconds + 0.4f);
		FActorSpawnParameters SP;
		SP.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
		SP.ObjectFlags |= RF_Transient;
		for (int32 i = 0; i < Spots.Num(); ++i)
		{
			if (i == Real) { continue; }
			const FVector At = Spots[i] + FVector(0, 0, B->GetSimpleCollisionHalfHeight() + 3.f);
			if (AAegisWolfImage* I = GetWorld()->SpawnActor<AAegisWolfImage>(At, FRotator(0, (P->GetActorLocation() - At).Rotation().Yaw, 0), SP)) { I->Copy(B, Q); Images.Add(I); Smoke(At, 8, 105.f); }
		}
		Sound(Q->AppearSound, P->GetActorLocation(), 0.9f);
		HealthThen = B->GetHealth();
		StrikeAt = Clock + Q->HuntSeconds;
		State = 2;
		return;
	}
	if (State == 2)
	{
		// The ring closes.
		const FVector In = (P->GetActorLocation() - B->GetActorLocation()).GetSafeNormal2D();
		const bool bFar = FVector::Dist2D(P->GetActorLocation(), B->GetActorLocation()) > 330.f;
		if (bFar) { B->GetCharacterMovement()->Velocity = In * Q->StalkSpeed; B->AddActorWorldOffset(In * Q->StalkSpeed * Dt, true); }
		Face(P->GetActorLocation(), Dt, 360.f);
		for (AAegisWolfImage* I : Images)
		{
			if (!IsValid(I)) { continue; }
			const FVector Go = (P->GetActorLocation() - I->GetActorLocation()) * FVector(1, 1, 0);
			if (Go.Size() > 330.f) { I->AddActorWorldOffset(Go.GetSafeNormal() * Q->StalkSpeed * Dt); }
			I->SetActorRotation(FRotator(0, Go.Rotation().Yaw, 0));
		}
		if (HealthThen - B->GetHealth() > Q->FoundDamage)
		{
			// Found: the images fall apart and he is open.
			bFound = true; bBusy = false;
			ClearImages();
			Body(TEXT("Hurt"));
			if (BossComp()) { BossComp()->OpenWeakWindow(Attack.WeakWindow); BossComp()->Stall(1.5f); }
			SetLifeSpan(1.f);
			return;
		}
		if (Clock > StrikeAt) { State = 3; Body(TEXT("Stab"), 0.75f); Sound(Q->KnifeSound, B->GetActorLocation()); }
		return;
	}
	// Not found: he comes out of the ring with the knife.
	const FVector In = (P->GetActorLocation() - B->GetActorLocation()).GetSafeNormal2D();
	const float Gap = FVector::Dist2D(P->GetActorLocation(), B->GetActorLocation());
	Face(P->GetActorLocation(), Dt, 300.f);
	if (Gap > 130.f && Clock < StrikeAt + 0.5f) { B->AddActorWorldOffset(In * FMath::Min(1700.f * Dt, Gap - 130.f), true); }
	if (Passed(Last, Clock, StrikeAt + 0.45f))
	{
		ClearImages();
		if (Gap < Q->StabReach && FMath::Abs(P->GetActorLocation().Z - B->GetActorLocation().Z) < 130.f) { Hurt(Attack.Damage, In * 380.f + FVector(0, 0, 180), AegisTags::Damage_Type_Kinetic); }
	}
	if (Clock > StrikeAt + 0.95f) { bBusy = false; SetLifeSpan(0.5f); }
}

// ---------------------------------------------------------------- dive

void AAegisWolfDive::Begin()
{
	Start = Boss()->GetActorLocation();
	Body(TEXT("Leap"), 0.6f);
	if (D()) { Sound(D()->GrowlSound, Start, 0.8f, 1.1f); }
}

void AAegisWolfDive::Abort() { Super::Abort(); Target.Hide(); SetLifeSpan(0.2f); }

void AAegisWolfDive::Step(float Dt)
{
	const UAegisWolfMoveData* Q = D();
	AAegisPlayerCharacter* P = Player();
	AAegisEnemyBase* B = Boss();
	if (!Q || !P || !B || !bBusy) { bBusy = false; return; }
	const float UpAt = 0.36f, HideAt = 0.62f, LockAt = Attack.Telegraph - Q->LockSeconds;
	if (State == 0)
	{
		Face(P->GetActorLocation(), Dt);
		if (Clock > UpAt) { State = 1; B->GetCharacterMovement()->SetMovementMode(MOVE_Flying); Smoke(Floor(Start), 9, 100.f); Sound(Q->VanishSound, Start); }
		return;
	}
	if (State == 1)
	{
		// Straight up, faster than the eye, gone.
		B->SetActorLocation(Start + FVector(0, 0, Q->DiveHeight * FMath::Square((Clock - UpAt) / (HideAt - UpAt))));
		if (Clock > HideAt)
		{
			State = 2;
			bAway = true;
			B->SetActorHiddenInGame(true); B->SetActorEnableCollision(false); B->GetCharacterMovement()->DisableMovement();
			Spot = Floor(P->GetActorLocation());
			Target = Mark(Spot, Attack.Radius, Attack.Color);
		}
		return;
	}
	if (State == 2)
	{
		if (Clock < LockAt)
		{
			FVector G;
			const FVector To = P->GetActorLocation() + P->GetVelocity() * 0.2f;
			const FVector N = FMath::VInterpConstantTo(FVector(Spot.X, Spot.Y, 0), FVector(To.X, To.Y, 0), Dt, Attack.Speed);
			if (OnFloor(FVector(N.X, N.Y, P->GetActorLocation().Z - 80.f), G, 160.f)) { Spot = G; }
			Target.MoveTo(Spot);
		}
		else if (Last < LockAt) { Sound(Q->KnifeSound, Spot + FVector(0, 0, 300)); }
		Target.Set((Clock - HideAt) / FMath::Max(0.1f, Attack.Telegraph - HideAt), Clock > LockAt);
		if (Clock >= Attack.Telegraph - 0.16f)
		{
			State = 3; DownAt = Clock;
			B->SetActorHiddenInGame(false);
			Body(TEXT("Dive"), 0.16f + 1.5f);
		}
		return;
	}
	const float H = B->GetSimpleCollisionHalfHeight() + 3.f;
	if (State == 3)
	{
		const float U = FMath::Clamp((Clock - DownAt) / 0.16f, 0.f, 1.f);
		const FVector Back = (Spot - P->GetActorLocation()).GetSafeNormal2D() * 220.f;
		B->SetActorLocationAndRotation(Spot + FVector(0, 0, H) + (FVector(0, 0, Q->DiveHeight) + Back) * (1.f - U), FRotator(0, (P->GetActorLocation() - Spot).Rotation().Yaw, 0), false, nullptr, ETeleportType::TeleportPhysics);
		if (U < 1.f) { return; }
		State = 4;
		Appear(Spot, false);
		Target.Hide();
		Sound(Q->LandSound, Spot);
		Shake(Spot, 5.f);
		if (Q->SlamFX) { AAegisShockwaveFX::SpawnShockwave(GetWorld(), Q->SlamFX, Spot, Attack.Radius * 1.5f, 0.8f, B); }
		if (AAegisPuffFX* FX = Puffs())
		{
			FX->Burst(Spot, 14, 60.f, 760.f, 80.f, 70.f, 260.f, 1.2f, FLinearColor(0.36f, 0.35f, 0.33f), 0.26f);
			FX->Chunks(Spot, 16, 90.f, 420.f, 560.f, 0.05f, 0.2f, 3.5f);
			FX->Sparks(Spot + FVector(0, 0, 20), FVector::UpVector, 24, 900.f, 80.f, FLinearColor(8.f, 4.5f, 1.6f), 42.f, 0.6f);
		}
		const float R = FVector::Dist2D(P->GetActorLocation(), Spot);
		const bool bHit = R < Attack.Radius && FMath::Abs(FeetOver(Spot.Z)) < 150.f;
		if (bHit) { Hurt(Attack.Damage * FMath::GetMappedRangeValueClamped(FVector2D(90.f, Attack.Radius), FVector2D(1.f, 0.55f), R), (P->GetActorLocation() - Spot).GetSafeNormal2D() * 640.f + FVector(0, 0, 330), AegisTags::Damage_Type_Kinetic); }
		// The knife sticks in the floor: a miss leaves him open.
		else if (BossComp()) { BossComp()->OpenWeakWindow(Attack.WeakWindow); BossComp()->Stall(Attack.WeakWindow); }
		return;
	}
	if (Clock > DownAt + 1.3f) { bBusy = false; Destroy(); }
}

// ---------------------------------------------------------------- behind the back

void AAegisWolfBackstab::Begin()
{
	Left = FMath::Max(1, Attack.Count);
	Body(TEXT("Vanish"), 0.5f);
}

void AAegisWolfBackstab::Step(float Dt)
{
	const UAegisWolfMoveData* Q = D();
	AAegisPlayerCharacter* P = Player();
	AAegisEnemyBase* B = Boss();
	if (!Q || !P || !B || !bBusy) { bBusy = false; return; }
	Since += Dt;
	if (State == 0)
	{
		Face(P->GetActorLocation(), Dt);
		if (Since > 0.3f) { Vanish(); State = 1; Since = 0.f; }
		return;
	}
	if (State == 1)
	{
		if (Since < 0.42f) { return; }
		// Behind the view, or to the side when a wall is there.
		FVector G; bool bOk = false;
		const float Yaw = P->GetControlRotation().Yaw;
		for (float A : { 180.f, 150.f, -150.f, 120.f, -120.f, 90.f, -90.f, 0.f })
		{
			if (OnFloor(P->GetActorLocation() - FVector(0, 0, 80) + FRotator(0, Yaw + A, 0).Vector() * 205.f, G, 60.f) && IsFree(G)) { bOk = true; break; }
		}
		if (!bOk) { Abort(); SetLifeSpan(0.2f); return; }
		Appear(G);
		Sound(Q->AppearSound, G + FVector(0, 0, 120));
		Sound(Q->KnifeSound, G + FVector(0, 0, 120), 0.9f, 1.15f);
		Body(TEXT("Stab"), Attack.Telegraph + 0.4f);
		State = 2; Since = 0.f;
		return;
	}
	if (State == 2)
	{
		if (Since < Attack.Telegraph * 0.8f) { Face(P->GetActorLocation(), Dt, 260.f); }
		if (AAegisPuffFX* FX = Puffs(); FX && Since < Attack.Telegraph && FMath::FRand() < Dt * 40.f) { FX->Sparks(B->GetMesh()->GetSocketLocation(TEXT("hand_r")), FVector::UpVector, 1, 160.f, 80.f, Attack.Color * 8.f, 14.f, 0.35f); }
		if (Since < Attack.Telegraph) { return; }
		const FVector To = P->GetActorLocation() - B->GetActorLocation();
		if (To.Size2D() < Q->StabReach && FMath::Abs(To.Z) < 120.f && FVector::DotProduct(To.GetSafeNormal2D(), B->GetActorForwardVector()) > 0.4f)
		{
			bAnyHit = true;
			Hurt(Attack.Damage, To.GetSafeNormal2D() * 420.f + FVector(0, 0, 190), AegisTags::Damage_Type_Kinetic);
			Sound(Q->LandSound, P->GetActorLocation(), 0.5f, 1.4f);
		}
		State = 3; Since = 0.f; --Left;
		return;
	}
	if (Since > 0.45f)
	{
		if (Left > 0) { State = 1; Since = 0.f; Vanish(); return; }
		bBusy = false;
		if (!bAnyHit && BossComp()) { BossComp()->OpenWeakWindow(Attack.WeakWindow); }
		SetLifeSpan(0.3f);
	}
}
