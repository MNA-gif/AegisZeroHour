// GDD §21.8 Malik (see header)

#include "Bosses/AegisMalikMoves.h"
#include "AegisGameplayTags.h"
#include "AegisPlayerCharacter.h"
#include "Components/AudioComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Components/SpotLightComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Enemies/AegisBossComponent.h"
#include "Enemies/AegisEnemyBase.h"
#include "EngineUtils.h"
#include "Environment/AegisBreakableProp.h"
#include "Environment/AegisExplosiveBarrel.h"
#include "Environment/AegisFireFX.h"
#include "Environment/AegisPuffFX.h"
#include "Environment/AegisShockwaveFX.h"
#include "GAS/AegisDamageLibrary.h"
#include "Kismet/GameplayStatics.h"

// ---------------------------------------------------------------- crane

AAegisPortCrane::AAegisPortCrane()
{
	PrimaryActorTick.bCanEverTick = true;
	RootComponent = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
	auto Part = [&](const TCHAR* Name, USceneComponent* Parent, EComponentMobility::Type M)
	{
		UStaticMeshComponent* C = CreateDefaultSubobject<UStaticMeshComponent>(Name);
		C->SetupAttachment(Parent);
		C->SetMobility(M);
		C->SetCanEverAffectNavigation(false);
		return C;
	};
	Rails = Part(TEXT("Rails"), RootComponent, EComponentMobility::Static);
	Bridge = Part(TEXT("Bridge"), RootComponent, EComponentMobility::Movable);
	Trolley = Part(TEXT("Trolley"), Bridge, EComponentMobility::Movable);
	Bridge->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Trolley->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Flood = CreateDefaultSubobject<USpotLightComponent>(TEXT("Flood"));
	Flood->SetupAttachment(Trolley);
	Flood->SetRelativeLocationAndRotation(FVector(0, 0, -60), FRotator(-90.f, 0.f, 0.f));
	Flood->SetIntensityUnits(ELightUnits::Candelas);
	Flood->SetIntensity(0.f);
	Flood->SetInnerConeAngle(9.f); Flood->SetOuterConeAngle(15.f);
	Flood->SetAttenuationRadius(2600.f);
	Flood->SetLightColor(FLinearColor(1.f, 0.86f, 0.6f));
	Flood->SetCastShadows(false);
	Flood->VolumetricScatteringIntensity = 3.f;
}

AAegisPortCrane* AAegisPortCrane::Find(const UWorld* World) { for (TActorIterator<AAegisPortCrane> It(World); It; ++It) { return *It; } return nullptr; }

void AAegisPortCrane::SetTarget(const FVector& World, float Speed)
{
	Want = GetActorTransform().InverseTransformPosition(World);
	Want.X = FMath::Clamp(Want.X, -HalfTravel, HalfTravel);
	Want.Y = FMath::Clamp(Want.Y, -HalfSpan, HalfSpan);
	Rate = Speed;
}

FVector AAegisPortCrane::GetHook() const { return Trolley->GetComponentLocation(); }

void AAegisPortCrane::Tick(float Dt)
{
	Super::Tick(Dt);
	const float X = FMath::FInterpConstantTo(Bridge->GetRelativeLocation().X, Want.X, Dt, Rate);
	const float Y = FMath::FInterpConstantTo(Trolley->GetRelativeLocation().Y, Want.Y, Dt, Rate);
	Bridge->SetRelativeLocation(FVector(X, 0.f, Height));
	Trolley->SetRelativeLocation(FVector(0.f, Y, 0.f));
	Lamp = FMath::FInterpTo(Lamp, WantLamp, Dt, 7.f);
	Flood->SetIntensity(9000.f * Lamp);
	Flood->SetVisibility(Lamp > 0.01f);
}

// ---------------------------------------------------------------- container

AAegisMalikContainer::AAegisMalikContainer() {}

void AAegisMalikContainer::Begin()
{
	const UAegisMalikMoveData* Q = D();
	Body(TEXT("Signal"), 1.35f);
	if (!Q || Q->Containers.Num() == 0) { bBusy = false; return; }
	for (int32 i = 0; i < FMath::Max(1, Attack.Count); ++i) { Spawn(0.3f + 1.15f * i); }
	if (Q->CraneSound) { Motor = UGameplayStatics::SpawnSoundAtLocation(this, Q->CraneSound, Player()->GetActorLocation() + FVector(0, 0, Q->HangHeight), FRotator::ZeroRotator, 0.9f); }
}

void AAegisMalikContainer::Spawn(float Start)
{
	const UAegisMalikMoveData* Q = D();
	FDrop N;
	N.Start = Start;
	N.Yaw = FMath::RandRange(0, 1) * 90.f + FMath::FRandRange(-9.f, 9.f);
	N.Z = Q->HangHeight + 520.f;
	auto Make = [&](UStaticMesh* M)
	{
		UStaticMeshComponent* C = NewObject<UStaticMeshComponent>(this);
		C->SetMobility(EComponentMobility::Movable);
		C->SetStaticMesh(M);
		C->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		C->SetCanEverAffectNavigation(false);
		C->SetUsingAbsoluteLocation(true); C->SetUsingAbsoluteRotation(true);
		C->SetupAttachment(RootComponent);
		C->RegisterComponent();
		C->SetVisibility(false);
		return C;
	};
	UStaticMesh* Mesh = Q->Containers[FMath::RandRange(0, Q->Containers.Num() - 1)];
	N.Box = Make(Mesh);
	if (Q->Paints.Num()) { N.Box->SetMaterial(0, Q->Paints[FMath::RandRange(0, Q->Paints.Num() - 1)]); }
	N.Frame = Make(Q->Spreader);
	if (Mesh) { Half = Mesh->GetBounds().BoxExtent; if (Half.Y > Half.X) { Half = FVector(Half.X, Half.Y, Half.Z); } }
	Drops.Add(N);
	Marks.AddDefaulted();
	UAegisChainComponent* C = NewObject<UAegisChainComponent>(this);
	C->SetupAttachment(RootComponent);
	C->RegisterComponent();
	C->Setup(Q->Cable, Q->CableMaterial, 100.f);
	Cables.Add(C);
}

void AAegisMalikContainer::PushOut(ACharacter* C, const FDrop& Drop) const
{
	const FQuat Q(FVector::UpVector, FMath::DegreesToRadians(Drop.Yaw));
	FVector L = Q.UnrotateVector(C->GetActorLocation() - Drop.Ground);
	const float R = C->GetSimpleCollisionRadius() + 12.f;
	if (FMath::Abs(L.X) > Half.X + R || FMath::Abs(L.Y) > Half.Y + R || L.Z > Half.Z * 2.f + C->GetSimpleCollisionHalfHeight()) { return; }
	if (Half.X + R - FMath::Abs(L.X) < Half.Y + R - FMath::Abs(L.Y)) { L.X = (L.X < 0.f ? -1.f : 1.f) * (Half.X + R); }
	else { L.Y = (L.Y < 0.f ? -1.f : 1.f) * (Half.Y + R); }
	C->SetActorLocation(Drop.Ground + Q.RotateVector(L) + FVector(0, 0, 4), false, nullptr, ETeleportType::TeleportPhysics);
}

void AAegisMalikContainer::Land(FDrop& Drop)
{
	const UAegisMalikMoveData* Q = D();
	Drop.State = 2; Drop.LandedAt = Clock; Drop.Z = 0.f;
	++Landed;
	const FVector At = Drop.Ground;
	auto Under = [&](const ACharacter* C)
	{
		const FVector L = FQuat(FVector::UpVector, FMath::DegreesToRadians(Drop.Yaw)).UnrotateVector(C->GetActorLocation() - At);
		return FMath::Abs(L.X) < Half.X + 40.f && FMath::Abs(L.Y) < Half.Y + 40.f && L.Z < Half.Z * 2.f + 160.f;
	};
	if (AAegisPlayerCharacter* P = Player())
	{
		const FVector Out = (P->GetActorLocation() - At).GetSafeNormal2D();
		if (Under(P)) { Hurt(Attack.Damage, FVector::ZeroVector, AegisTags::Damage_Type_Kinetic); PushOut(P, Drop); }
		else if (FVector::Dist2D(P->GetActorLocation(), At) < Attack.Radius && FeetOver(At.Z) < 70.f) { Hurt(Attack.Damage * 0.3f, Out * 620.f + FVector(0, 0, 300.f), AegisTags::Damage_Type_Kinetic); }
	}
	for (TActorIterator<AAegisEnemyBase> It(GetWorld()); It; ++It)
	{
		if (It->IsDead() || !Under(*It)) { continue; }
		const bool bBoss = *It == Boss();
		UAegisDamageLibrary::ApplyDamage(Player(), *It, bBoss ? Q->SelfDamage : 5000.f, AegisTags::Damage_Type_Kinetic);
		if (bBoss && BossComp()) { bSelf = true; BossComp()->OpenWeakWindow(Q->SelfWeak); BossComp()->Stall(1.6f); }
		PushOut(*It, Drop);
	}
	UStaticMeshComponent* B = Drop.Box.Get();
	if (B)
	{
		B->SetWorldLocation(At);
		B->SetCollisionProfileName(TEXT("BlockAll"));
		B->SetCanEverAffectNavigation(true);
	}
	Marks[&Drop - Drops.GetData()].Hide();
	AAegisBreakableProp::DamageInRadius(this, At, Attack.Radius, 300.f);
	Sound(Q->CrashSound, At, 1.f);
	Shake(At, 7.f, 4200.f);
	if (Q->SlamFX) { AAegisShockwaveFX::SpawnShockwave(GetWorld(), Q->SlamFX, At, Attack.Radius * 1.4f, 1.f, this); }
	if (AAegisPuffFX* FX = Puffs())
	{
		FX->Burst(At, 30, Half.X, 900.f, 160.f, 130.f, 520.f, 2.0f, FLinearColor(0.30f, 0.31f, 0.33f), 0.34f);
		FX->Chunks(At, 26, Half.X, 700.f, 720.f, 0.06f, 0.32f, 5.f);
		FX->Sparks(At + FVector(0, 0, 25), FVector::UpVector, 46, 1100.f, 88.f, FLinearColor(9.f, 4.f, 1.f), 55.f, 0.8f);
	}
}

void AAegisMalikContainer::Abort()
{
	Super::Abort();
	// What still hangs up there goes back up; what stands on the floor stays for its time.
	for (int32 i = 0; i < Drops.Num(); ++i) { if (Drops[i].State == 0) { Drops[i].State = 3; Marks[i].Hide(); } }
}

void AAegisMalikContainer::Step(float Dt)
{
	const UAegisMalikMoveData* Q = D();
	AAegisPlayerCharacter* P = Player();
	if (!Q || !P) { return; }
	AAegisPortCrane* Crane = AAegisPortCrane::Find(GetWorld());
	if (bBusy && Boss()) { Face(P->GetActorLocation(), Dt, 260.f); }
	if (Clock > 1.3f) { bBusy = false; }           // the crane works alone, he comes on foot
	bool bAny = false, bLit = false;
	for (int32 i = 0; i < Drops.Num(); ++i)
	{
		FDrop& X = Drops[i];
		UStaticMeshComponent* B = X.Box.Get();
		UStaticMeshComponent* F = X.Frame.Get();
		if (X.State == 4 || !B) { continue; }
		bAny = true;
		const float T = Clock - X.Start;
		if (T < 0.f) { continue; }
		if (X.Ground.IsZero())
		{
			X.Ground = Floor(P->GetActorLocation());
			Marks[i] = Mark(X.Ground, Attack.Radius, Attack.Color);
			B->SetVisibility(true); if (F) { F->SetVisibility(true); }
		}
		const float Follow = FMath::Max(0.2f, Attack.Telegraph - Q->LockSeconds);
		if (X.State == 0)
		{
			bLit = true;
			if (T < Follow)
			{
				FVector To = P->GetActorLocation() + P->GetVelocity() * 0.28f;
				if (Crane)
				{
					FVector L = Crane->GetActorTransform().InverseTransformPosition(To);
					L.X = FMath::Clamp(L.X, -Crane->HalfTravel, Crane->HalfTravel); L.Y = FMath::Clamp(L.Y, -Crane->HalfSpan, Crane->HalfSpan);
					To = Crane->GetActorTransform().TransformPosition(L);
				}
				const FVector Was = X.Ground;
				FVector G = FMath::VInterpConstantTo(FVector(Was.X, Was.Y, 0), FVector(To.X, To.Y, 0), Dt, Q->FollowSpeed);
				X.Ground = Floor(FVector(G.X, G.Y, Was.Z));
				Marks[i].MoveTo(X.Ground);
				if (Crane) { Crane->SetTarget(X.Ground, 2400.f); }
			}
			else if (Last - X.Start < Follow) { Sound(Q->ReleaseSound, X.Ground + FVector(0, 0, 500), 1.f); }
			Marks[i].Set(T / Attack.Telegraph, T > Follow);
			X.Z = FMath::FInterpTo(X.Z, Q->HangHeight, Dt, 3.5f);
			if (T >= Attack.Telegraph) { X.State = 1; X.V = 700.f; }
		}
		else if (X.State == 1)
		{
			X.V += 4200.f * Dt;
			X.Z -= X.V * Dt;
			if (X.Z <= 0.f) { Land(X); }
		}
		else if (X.State == 2)
		{
			if (Clock - X.LandedAt > Q->StaySeconds) { X.State = 3; X.V = 0.f; Sound(Q->ReleaseSound, X.Ground, 0.7f, 0.85f); B->SetCollisionEnabled(ECollisionEnabled::NoCollision); B->SetCanEverAffectNavigation(false); }
		}
		else if (X.State == 3)
		{
			X.V = FMath::Min(900.f, X.V + 420.f * Dt);
			X.Z += X.V * Dt;
			if (X.Z > Q->HangHeight + 700.f) { X.State = 4; B->SetVisibility(false); if (F) { F->SetVisibility(false); } Cables[i]->Clear(); continue; }
		}
		// Hanging it sways; falling it is loose; the frame goes up again without it and comes back for it.
		const bool bLoose = X.State == 1 || X.State == 2;
		const float Sway = X.State == 0 ? 3.2f * FMath::Sin(Clock * 2.6f) : 0.f;
		B->SetWorldLocationAndRotation(X.Ground + FVector(0, 0, X.Z), FRotator(Sway * 0.4f, X.Yaw, Sway));
		float FrameZ = X.Z;
		if (bLoose)
		{
			const float Since = X.State == 1 ? 0.f : Clock - X.LandedAt;
			FrameZ = FMath::Max(Q->HangHeight, 0.f);
			if (X.State == 2) { FrameZ = FMath::Lerp(Q->HangHeight, 0.f, FMath::SmoothStep(Q->StaySeconds - 1.6f, Q->StaySeconds, Since)); }
		}
		const FVector FrameAt = X.Ground + FVector(0, 0, FrameZ + Half.Z * 2.f);
		if (F) { F->SetWorldLocationAndRotation(FrameAt, FRotator(bLoose ? 0.f : Sway * 0.4f, X.Yaw, bLoose ? 0.f : Sway)); }
		Cables[i]->Draw(FrameAt + FVector(0, 0, 40), FVector(X.Ground.X, X.Ground.Y, X.Ground.Z + (Crane ? Crane->Height - 60.f : Q->HangHeight + 2400.f)));
	}
	if (Crane) { Crane->SetLight(bLit ? 1.f : 0.f); }
	if (Motor && !bLit && Clock > 1.5f) { Motor->FadeOut(0.6f, 0.f); Motor = nullptr; }
	if (!bAny) { Destroy(); }
}

// ---------------------------------------------------------------- barrel

void AAegisMalikBarrel::Begin()
{
	const UAegisMalikMoveData* Q = D();
	Chain = NewObject<UAegisChainComponent>(this);
	Chain->SetupAttachment(RootComponent);
	Chain->RegisterComponent();
	if (Q) { Chain->Setup(Q->ChainLink, Q->ChainMaterial, Q->LinkLength); }
	FActorSpawnParameters SP;
	SP.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
	SP.ObjectFlags |= RF_Transient;
	const FVector Hand = Boss()->GetMesh()->GetSocketLocation(TEXT("hand_l"));
	Barrel = GetWorld()->SpawnActor<AAegisExplosiveBarrel>(Floor(Boss()->GetActorLocation() - Boss()->GetActorForwardVector() * 90.f), FRotator::ZeroRotator, SP);
	if (Barrel)
	{
		UStaticMeshComponent* M = Barrel->GetMesh();
		M->SetMobility(EComponentMobility::Movable);
		M->SetSimulatePhysics(false);
		// Bullets find it; nobody bumps into it.
		M->SetCollisionEnabled(ECollisionEnabled::QueryOnly);
		M->SetCollisionResponseToAllChannels(ECR_Ignore);
		M->SetCollisionResponseToChannel(ECC_Visibility, ECR_Block);
		M->SetCanEverAffectNavigation(false);
	}
	Sound(Q ? Q->ChainSound.Get() : nullptr, Hand);
	Body(TEXT("Swing"), Attack.Telegraph + 0.75f);
}

void AAegisMalikBarrel::Abort()
{
	Super::Abort();
	if (State == 0 && Barrel && !Barrel->HasExploded()) { Barrel->Destroy(); Barrel = nullptr; }
	if (State == 0) { Chain->Clear(); Target.Hide(); SetLifeSpan(0.2f); State = 9; }
}

void AAegisMalikBarrel::Burn(const FVector& At)
{
	const UAegisMalikMoveData* Q = D();
	State = 2; bBurning = true; BurnAt = Clock; NextBurn = Clock + 0.5f;
	FireAt = Floor(At);
	Target.Hide();
	if (Q->Fire)
	{
		const FTransform Xf(FRotator::ZeroRotator, FireAt);
		if (AAegisFireFX* F = GetWorld()->SpawnActorDeferred<AAegisFireFX>(AAegisFireFX::StaticClass(), Xf, nullptr, nullptr, ESpawnActorCollisionHandlingMethod::AlwaysSpawn))
		{
			F->Data = Q->Fire; F->Radius = Attack.Radius * 0.85f; F->Seed = FMath::Rand();
			F->FinishSpawning(Xf);
			F->BurnOut(Q->FireSeconds);
		}
	}
	if (AAegisPuffFX* FX = Puffs()) { FX->Sparks(FireAt + FVector(0, 0, 40), FVector::UpVector, 40, 1300.f, 70.f, FLinearColor(10.f, 4.f, 0.8f), 60.f, 1.f); }
}

void AAegisMalikBarrel::Step(float Dt)
{
	const UAegisMalikMoveData* Q = D();
	AAegisPlayerCharacter* P = Player();
	if (!Q || !P || State == 9) { bBusy = false; return; }
	if (State == 0)
	{
		if (!Boss() || !Barrel) { Abort(); return; }
		const FVector Hand = Boss()->GetMesh()->GetSocketLocation(TEXT("hand_l"));
		const float U = FMath::Clamp(Clock / Attack.Telegraph, 0.f, 1.f);
		Face(P->GetActorLocation(), Dt, 220.f);
		// Picked up from behind him, then around over his head, faster and faster.
		Angle += Dt * FMath::Lerp(150.f, 780.f, U * U);
		const float R = FMath::Lerp(90.f, 235.f, FMath::SmoothStep(0.1f, 0.6f, U));
		const float H = FMath::Lerp(-150.f, 45.f, FMath::SmoothStep(0.05f, 0.5f, U));
		const FVector Out = FRotator(0, Boss()->GetActorRotation().Yaw + 180.f + Angle, 0).Vector();
		const FVector At = Boss()->GetActorLocation() + FVector(0, 0, 95.f + H) + Out * R;
		if (Barrel->HasExploded())
		{
			// Shot down over his own head.
			bShotDown = true; bBusy = false; State = 2; BurnAt = Clock; Chain->Clear(); Target.Hide();
			UAegisDamageLibrary::ApplyDamage(P, Boss(), Q->SelfDamage, AegisTags::Damage_Type_Fire);
			if (BossComp()) { BossComp()->OpenWeakWindow(FMath::Max(3.f, Attack.WeakWindow)); BossComp()->Stall(2.2f); }
			Body(TEXT("Hurt"));
			return;
		}
		const FQuat Lie = FRotationMatrix::MakeFromZX(-(At - Hand).GetSafeNormal(), FVector::CrossProduct(Out, FVector::UpVector)).ToQuat();
		Barrel->SetActorLocationAndRotation(At, FQuat::Slerp(FQuat::Identity, Lie, FMath::SmoothStep(0.1f, 0.5f, U)));
		Chain->Draw(Hand, Barrel->GetMesh()->Bounds.Origin - (At - Hand).GetSafeNormal() * 40.f, FMath::Lerp(45.f, 6.f, U), FMath::Lerp(18.f, 4.f, U));
		if (Clock > NextWhoosh && U > 0.25f) { NextWhoosh = Clock + FMath::Lerp(0.55f, 0.24f, U); Sound(Q->SwingSound, At, 0.55f + 0.35f * U, 0.85f + 0.35f * U); }
		if (Clock >= Attack.Telegraph)
		{
			State = 1; From = At; Flight = 0.f;
			To = Floor(P->GetActorLocation() + P->GetVelocity() * 0.3f);
			FlyFor = FMath::Clamp(FVector::Dist2D(From, To) / FMath::Max(200.f, Attack.Speed), 0.45f, 1.1f);
			Target = Mark(To, Attack.Radius, Attack.Color);
			Chain->Clear();
			Sound(Q->SwingSound, At, 1.f, 0.75f);
			Shake(At, 1.2f);
		}
		return;
	}
	if (State == 1)
	{
		Flight += Dt;
		const float U = FMath::Clamp(Flight / FlyFor, 0.f, 1.f);
		if (Flight > 0.45f) { bBusy = false; }
		Target.Set(U, U > 0.5f);
		const bool bGone = !Barrel || Barrel->HasExploded();
		if (!bGone)
		{
			const FVector At = FMath::Lerp(From, To, U) + FVector(0, 0, 4.f * U * (1.f - U) * 230.f);
			Barrel->SetActorLocationAndRotation(At, FQuat(FVector::CrossProduct(FVector::UpVector, (To - From).GetSafeNormal2D()), Flight * 11.f));
			if (AAegisPuffFX* FX = Puffs()) { FX->Sparks(At, FVector::UpVector, 1, 120.f, 80.f, FLinearColor(8.f, 3.f, 0.6f), 24.f, 0.5f); }
		}
		if (U < 1.f && !bGone) { return; }
		bBusy = false;
		const FVector At = bGone && Barrel ? Barrel->GetMesh()->Bounds.Origin : To;
		if (!bGone) { Barrel->ApplyBreakDamage(1000.f, At + FVector(0, 0, 20)); Barrel->Ignite(0.f); }
		if (FVector::Dist2D(P->GetActorLocation(), To) < Attack.Radius) { Hurt(Attack.Damage, (P->GetActorLocation() - To).GetSafeNormal2D() * 420.f + FVector(0, 0, 320), AegisTags::Damage_Type_Fire); }
		if (U >= 1.f) { Burn(To); } else { Target.Hide(); State = 2; BurnAt = Clock; }
		return;
	}
	if (bBurning && Clock - BurnAt < Q->FireSeconds - 0.4f && Clock > NextBurn)
	{
		NextBurn = Clock + 0.4f;
		if (FVector::Dist2D(P->GetActorLocation(), FireAt) < Attack.Radius * 0.9f && FMath::Abs(FeetOver(FireAt.Z)) < 60.f) { Hurt(Q->FireDamage, FVector::ZeroVector, AegisTags::Damage_Type_Fire); }
	}
	if (Clock - BurnAt > Q->FireSeconds + 1.f) { bBurning = false; Destroy(); }
}
