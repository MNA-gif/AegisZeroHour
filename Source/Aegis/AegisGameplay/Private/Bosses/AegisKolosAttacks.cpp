// GDD §21.9 KOLOS · AAegisKolos: cues of the moves, fists and shock rings, rocks, sweeping arm, eye beam, drops.

#include "Bosses/AegisKolos.h"
#include "AegisCharacterMovementComponent.h"
#include "AegisGameplay.h"
#include "AegisGameplayTags.h"
#include "AegisPlayerCharacter.h"
#include "Arena/AegisDrillPit.h"
#include "Components/CapsuleComponent.h"
#include "Components/DecalComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Data/AegisCombatTuning.h"
#include "Data/AegisTelegraphFXSettings.h"
#include "Enemies/AegisBossComponent.h"
#include "Engine/OverlapResult.h"
#include "EngineUtils.h"
#include "Environment/AegisBreakableProp.h"
#include "Environment/AegisPuffFX.h"
#include "Environment/AegisShockwaveFX.h"
#include "GAS/AegisDamageLibrary.h"
#include "Kismet/GameplayStatics.h"
#include "Loot/AegisLootSubsystem.h"
#include "Loot/AegisPickup.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "NavigationSystem.h"

namespace
{
	const FLinearColor Ember(7.f, 2.2f, 0.4f);
	const FLinearColor Warn(1.f, 0.16f, 0.05f);
	constexpr float RockGravity = 1700.f;

	USoundBase* Any(const TArray<TObjectPtr<USoundBase>>& A) { return A.Num() ? A[FMath::RandHelper(A.Num())].Get() : nullptr; }
}

void AAegisKolos::ShakePlayer(const FVector& At, float Degrees)
{
	SceneShake = FMath::Max(SceneShake, Degrees * 0.28f);
	if (AAegisPlayerCharacter* P = Player())
	{
		const float D = FVector::Dist2D(At, P->GetActorLocation());
		P->AddCameraShake(Degrees * FMath::GetMappedRangeValueClamped(FVector2D(500.f, 5500.f), FVector2D(1.f, 0.3f), D));
	}
}

void AAegisKolos::Steam(float Strength)
{
	AAegisPuffFX* FX = Puffs();
	if (!FX) { return; }
	const int32 N = FMath::CeilToInt(3.f * Strength);
	for (int32 i = 0; i < 4; ++i)
	{
		FX->Jet(PartWorld(TEXT("Chest"), FVector(-560.f, (i - 1.5f) * 330.f, 2150.f)), FVector(0.f, 0.f, 1.f), N, 1500.f * FMath::Sqrt(Strength), 170.f, 900.f, 2.6f, Data->SteamColor, 0.5f, 60.f, 9.f);
	}
	for (const TCHAR* S : { TEXT("PauldronL"), TEXT("PauldronR") })
	{
		const bool bL = S[8] == TEXT('L');
		FX->Jet(PartWorld(S, FVector(300.f, bL ? -420.f : 420.f, 100.f)), ToWorld(FVector(0.4f, bL ? -1.f : 1.f, 0.2f)) - ToWorld(FVector::ZeroVector), N, 1300.f, 110.f, 620.f, 1.8f, Data->SteamColor, 0.45f, 40.f, 10.f);
	}
	PlayAt(Data->SteamSound, PartWorld(TEXT("Chest"), FVector(0.f, 0.f, 1500.f)), FMath::Clamp(Strength, 0.4f, 1.2f), FMath::GetMappedRangeValueClamped(FVector2D(0.5f, 2.f), FVector2D(1.1f, 0.75f), Strength));
}

bool AAegisKolos::HurtPlayer(float Damage, const FVector& Launch, const FGameplayTag& Type)
{
	AAegisPlayerCharacter* P = Player();
	if (!P || P->IsDead() || Damage <= 0.f || bFalling || bAwakening) { return false; }
	++HitsOnPlayer;   // counts what reached them, also when they cannot be hurt
	const float Mult = GetBoss() ? GetBoss()->GetDamageMultiplier() : 1.f;
	const bool bHit = UAegisDamageLibrary::ApplyDamage(this, P, Damage * Mult, Type);
	if (bHit)
	{
		if (!Launch.IsNearlyZero() && !P->IsActionLocked()) { P->LaunchCharacter(Launch, true, true); }
	}
	return bHit;
}

// ---------------------------------------------------------------- cues

void AAegisKolos::FireCue(const FAegisKolosCue& C)
{
	const bool bLeft = C.bLeft != bMirrored;
	const FVector Hand = GetHand(bLeft);
	AAegisPuffFX* FX = Puffs();
	const FVector Floor(Hand.X, Hand.Y, ToWorld(FVector::ZeroVector).Z);
	switch (C.Type)
	{
	case EAegisKolosEvent::Lock:
		if (C.Part == TEXT("Depth")) { bSweepAim = true; break; }   // the arm only looks for the distance
		bLocked = true;
		if (C.Radius > 0.f) { AddMark(ToWorld(AimRig), C.Radius, C.Value, true); }
		break;
	case EAegisKolosEvent::Hit:
	{
		const FVector At = C.Part == TEXT("Hand") ? Floor : ToWorld(FVector(AimRig.X, AimRig.Y, 0.f));
		Impact(At, C.Radius, C.Damage, C.Value, 1.f, false);
		HoldLeft = Data->HitHold;
		SHand[bLeft ? 1 : 0].V = FVector::ZeroVector;
		SKick.V = FMath::Min(SKick.V, 0.f) - 9.f;
		break;
	}
	case EAegisKolosEvent::Plant:
		if (FX)
		{
			FX->Burst(Floor, 16, 420.f, 950.f, 260.f, 260.f, 880.f, 2.6f, Data->DustColor, 0.55f);
			FX->Chunks(Floor, 16, 420.f, 700.f, 700.f, 0.15f, 1.1f, 6.f, (GetActorForwardVector()) * 120.f);
		}
		ShakePlayer(Floor, C.Value);
		SKick.V -= 4.f;
		PlayAt(C.Sound ? C.Sound.Get() : Any(Data->ImpactSounds), Floor, C.Volume, C.Pitch);
		return;
	case EAegisKolosEvent::Grab: GrabRock(bLeft); break;
	case EAegisKolosEvent::Throw: ThrowRock(C, bLeft); break;
	case EAegisKolosEvent::SweepOn:
		bSweeping = true; bSweepLeft = bLeft; bSweepHit = false; bSweepLow = C.Value < 0.5f;
		PlayAt(Data->WhooshSound, Hand, 1.f, 0.7f);
		break;
	case EAegisKolosEvent::SweepOff: bSweeping = false; break;
	case EAegisKolosEvent::BeamOn: SetBeam(true); break;
	case EAegisKolosEvent::BeamOff: SetBeam(false); break;
	case EAegisKolosEvent::Steam: Steam(C.Value); break;
	case EAegisKolosEvent::Sand:
		if (FX)
		{
			for (int32 i = 0; i < FMath::CeilToInt(14.f * C.Value); ++i)
			{
				FAegisPuff Q;
				Q.P = PartWorld(i % 3 == 0 ? TEXT("Head") : TEXT("Chest"), FVector(FMath::FRandRange(100.f, 700.f), FMath::FRandRange(-1.f, 1.f) * (i % 3 == 0 ? 500.f : 1800.f), i % 3 == 0 ? FMath::FRandRange(300.f, 1000.f) : FMath::FRandRange(1200.f, 2100.f)));
				Q.V = FVector(0.f, 0.f, FMath::FRandRange(-320.f, -60.f)); Q.Size0 = 100.f; Q.Size1 = 620.f; Q.Life = FMath::FRandRange(2.f, 3.6f); Q.Drag = 0.25f; Q.Lift = -380.f;
				Q.Opacity = 0.5f; Q.Color = Data->DustColor * FMath::FRandRange(0.85f, 1.1f); Q.Delay = FMath::FRandRange(0.f, 0.8f);
				FX->Puff(Q);
			}
			FX->Chunks(PartWorld(TEXT("Chest"), FVector(700.f, 0.f, 1500.f)), FMath::CeilToInt(10.f * C.Value), 1500.f, 180.f, 60.f, 0.2f, 1.5f, 7.f);
		}
		break;
	case EAegisKolosEvent::Shake: ShakePlayer(Floor, C.Value); break;
	case EAegisKolosEvent::Roar:
		Steam(1.4f * C.Value);
		ShakePlayer(GetFace(), 2.2f * C.Value);
		if (FX)
		{
			// The breath of the horn rolls over the arena.
			const FVector F = GetActorForwardVector();
			for (int32 i = 0; i < 22; ++i)
			{
				FAegisPuff Q; Q.P = GetFace() + F * 200.f; Q.V = FMath::VRandCone((F - FVector(0.f, 0.f, 0.55f)).GetSafeNormal(), 0.45f) * FMath::FRandRange(1300.f, 2900.f);
				Q.Size0 = 160.f; Q.Size1 = 1100.f; Q.Life = FMath::FRandRange(1.6f, 2.8f); Q.Drag = 0.8f; Q.Opacity = 0.22f; Q.Color = Data->DustColor; Q.Delay = 0.03f * i;
				FX->Puff(Q);
			}
		}
		if (!C.Sound) { PlayAt(Data->RoarSound, GetFace(), C.Volume, C.Pitch); }
		break;
	case EAegisKolosEvent::Eyes:
		EyeFlare = C.Value;
		if (FX) { FX->Sparks(GetFace(), GetActorForwardVector(), 26, 1500.f, 60.f, Ember, 80.f, 1.3f); }
		break;
	case EAegisKolosEvent::Burst:
	{
		const FVector At = PartWorld(C.Part);
		if (FX)
		{
			FX->Sparks(At, FVector::UpVector, 40, 2600.f, 90.f, Ember, 120.f, 1.8f);
			for (int32 i = 0; i < 8; ++i)
			{
				FAegisPuff Q; Q.P = At; Q.V = FMath::VRand() * FMath::FRandRange(200.f, 900.f); Q.Size0 = 160.f; Q.Size1 = 820.f; Q.Life = FMath::FRandRange(0.5f, 0.9f); Q.Drag = 2.4f;
				Q.Opacity = 0.9f; Q.Glow = 7.f; Q.Color = FLinearColor(1.f, 0.38f, 0.09f);
				FX->Puff(Q);
			}
			FX->Burst(At, 10, 160.f, 700.f, 700.f, 260.f, 1150.f, 3.4f, FLinearColor(0.10f, 0.085f, 0.08f), 0.7f);
			FX->Chunks(At, 10, 160.f, 900.f, 900.f, 0.2f, 0.9f, 5.f, GetActorForwardVector() * 500.f);
		}
		ShakePlayer(At, C.Value);
		SKick.V += 8.f;
		PlayAt(C.Sound ? C.Sound.Get() : Data->BurstSound.Get(), At, C.Volume, C.Pitch);
		return;
	}
	case EAegisKolosEvent::Slide:
		if (FX)
		{
			for (int32 i = -4; i <= 4; ++i)
			{
				const FVector At = ToWorld(FVector(Data->EdgeX + FMath::FRandRange(0.f, 260.f), i * 430.f, 0.f));
				FX->Burst(At, 5, 260.f, 420.f, 420.f * C.Value, 300.f, 1150.f, 3.6f, Data->DustColor, 0.55f);
				FX->Chunks(At, FMath::CeilToInt(5.f * C.Value), 300.f, 260.f, 420.f, 0.3f, 2.2f, 7.f, -GetActorForwardVector() * 420.f);
			}
		}
		ShakePlayer(Floor, 2.f * C.Value);
		break;
	default: break;
	}
	if (C.Sound) { PlayAt(C.Sound, C.Part.IsNone() ? Hand : PartWorld(C.Part), C.Volume, C.Pitch); }
}

// ---------------------------------------------------------------- fists and rings

void AAegisKolos::Impact(const FVector& At, float Radius, float Damage, float RingDamage, float Strength, bool bRock)
{
	AAegisPuffFX* FX = Puffs();
	if (FX)
	{
		FX->Burst(At, FMath::RoundToInt(26 * Strength), Radius * 0.55f, Radius * 2.6f, Radius * 0.5f, Radius * 0.5f, Radius * 1.5f, 3.0f, Data->DustColor, 0.62f);
		FX->Burst(At, FMath::RoundToInt(9 * Strength), Radius * 0.3f, Radius * 0.5f, Radius * 2.4f, Radius * 0.45f, Radius * 1.4f, 2.6f, Data->DustColor * 0.9f, 0.6f);
		FX->Chunks(At, FMath::RoundToInt(30 * Strength), Radius * 0.7f, Radius * 1.5f, 1250.f, 0.12f, bRock ? 1.5f : 1.25f, 6.f);
		FX->Sparks(At + FVector(0.f, 0.f, 60.f), FVector::UpVector, bRock ? 6 : 18, 1500.f, 80.f, Ember, 70.f, 0.8f);
	}
	if (Data->SlamFX) { AAegisShockwaveFX::SpawnShockwave(GetWorld(), Data->SlamFX, At, Radius * 1.25f, FMath::Clamp(Strength, 0.5f, 1.f), this); }
	PlayAt(bRock ? Data->RockSound.Get() : Any(Data->ImpactSounds), At, 1.f, bRock ? FMath::Lerp(1.35f, 1.f, Strength) : 0.95f);
	ShakePlayer(At, (bRock ? 3.f : 5.5f) * Strength);

	if (const AAegisPlayerCharacter* P = Player())
	{
		const FVector D = P->GetActorLocation() - At;
		if (D.Size2D() <= Radius && FMath::Abs(D.Z) < 420.f)
		{
			const float Fall = FMath::GetMappedRangeValueClamped(FVector2D(Radius * 0.45f, Radius), FVector2D(1.f, 0.55f), D.Size2D());
			HurtPlayer(Damage * Fall, D.GetSafeNormal2D() * 900.f + FVector(0.f, 0.f, 420.f), AegisTags::Damage_Type_Kinetic);
		}
	}
	// What stands or lies around jumps: scaffolds come down, loose things fly, crates break.
	for (TActorIterator<AAegisPitScaffold> It(GetWorld()); It; ++It) { if (!It->IsDown() && FVector::Dist2D(It->GetActorLocation(), At) < Radius + 320.f) { It->Collapse(); } }
	AAegisBreakableProp::DamageInRadius(this, At, Radius, 400.f);
	TArray<FOverlapResult> Near;
	if (GetWorld()->OverlapMultiByObjectType(Near, At, FQuat::Identity, FCollisionObjectQueryParams(ECC_PhysicsBody), FCollisionShape::MakeSphere(Radius * 2.2f)))
	{
		for (const FOverlapResult& O : Near)
		{
			UPrimitiveComponent* C = O.GetComponent();
			if (C && C->IsSimulatingPhysics()) { C->AddRadialImpulse(At - FVector(0.f, 0.f, 200.f), Radius * 2.4f, 620.f, RIF_Linear, true); }
		}
	}
	if (RingDamage > 0.f) { AddRing(At, Radius * 0.5f, RingDamage); }
}

void AAegisKolos::AddRing(const FVector& At, float Start, float Damage)
{
	FRing R;
	R.Centre = At; R.R = Start; R.Reach = Data->RingReach; R.Damage = Damage;
	if (Data->RingMesh)
	{
		UStaticMeshComponent* C = NewObject<UStaticMeshComponent>(this);
		C->SetMobility(EComponentMobility::Movable);
		C->SetStaticMesh(Data->RingMesh);
		if (Data->RingMaterial) { C->SetMaterial(0, Data->RingMaterial); }
		C->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		C->SetCastShadow(false);
		C->SetCanEverAffectNavigation(false);
		C->SetUsingAbsoluteLocation(true); C->SetUsingAbsoluteRotation(true); C->SetUsingAbsoluteScale(true);
		C->SetupAttachment(Rig);
		C->RegisterComponent();
		C->SetWorldLocation(At);
		R.Comp = C;
	}
	Rings.Add(R);
}

void AAegisKolos::UpdateRings(float Dt)
{
	const AAegisPlayerCharacter* P = Player();
	AAegisPuffFX* FX = Puffs();
	for (int32 i = Rings.Num() - 1; i >= 0; --i)
	{
		FRing& R = Rings[i];
		const float Before = R.R;
		R.R += Data->RingSpeed * Dt;
		const float Life = FMath::Clamp((R.Reach - R.R) / (R.Reach * 0.25f), 0.f, 1.f);
		if (UStaticMeshComponent* C = R.Comp.Get())
		{
			C->SetWorldLocationAndRotation(R.Centre, FRotator::ZeroRotator);
			C->SetWorldScale3D(FVector(R.R / 100.f, R.R / 100.f, 1.35f * (0.5f + 0.5f * Life)));
			C->SetCustomPrimitiveDataFloat(0, Life);
			C->SetCustomPrimitiveDataFloat(1, R.R);
		}
		if (P && !R.bHit && Life > 0.1f)
		{
			const float D = FVector::Dist2D(P->GetActorLocation(), R.Centre);
			const float Feet = P->GetActorLocation().Z - P->GetSimpleCollisionHalfHeight() - R.Centre.Z;
			if (D > Before - 60.f && D < R.R + 60.f)
			{
				if (Feet > -250.f && Feet < Data->RingHeight) { R.bHit = true; HurtPlayer(R.Damage, (P->GetActorLocation() - R.Centre).GetSafeNormal2D() * 420.f + FVector(0.f, 0.f, 330.f), AegisTags::Damage_Type_Kinetic); }
			}
		}
		R.PuffAt -= Dt;
		if (FX && R.PuffAt <= 0.f)
		{
			R.PuffAt = 0.055f;
			const float A0 = FMath::FRandRange(0.f, UE_TWO_PI);
			for (int32 k = 0; k < 7; ++k)
			{
				const float A = A0 + UE_TWO_PI * k / 7.f;
				const FVector D(FMath::Cos(A), FMath::Sin(A), 0.f);
				const FVector At = R.Centre + D * R.R;
				if (ToRig(At).X < Data->EdgeX) { continue; }   // no floor out there
				FAegisPuff Q; Q.P = At + FVector(0.f, 0.f, 40.f); Q.V = D * Data->RingSpeed * 0.35f + FVector(0.f, 0.f, 150.f); Q.Size0 = 110.f; Q.Size1 = 380.f; Q.Life = 1.1f; Q.Drag = 2.2f; Q.Opacity = 0.5f * Life; Q.Color = Data->DustColor;
				FX->Puff(Q);
				if (k % 3 == 0) { FX->Chunks(At, 1, 40.f, 120.f, 520.f, 0.1f, 0.35f, 2.2f); }
			}
		}
		if (R.R >= R.Reach) { if (UStaticMeshComponent* C = R.Comp.Get()) { C->DestroyComponent(); } Rings.RemoveAt(i); }
	}
}

// ---------------------------------------------------------------- rocks

void AAegisKolos::GrabRock(bool bLeft)
{
	const FVector Hand = GetHand(bLeft);
	const FVector Floor(Hand.X, Hand.Y, ToWorld(FVector::ZeroVector).Z);
	if (AAegisPuffFX* FX = Puffs())
	{
		FX->Burst(Floor, 20, 300.f, 620.f, 520.f, 220.f, 820.f, 2.6f, Data->DustColor, 0.6f);
		FX->Chunks(Floor, 26, 340.f, 620.f, 950.f, 0.15f, 1.3f, 5.f);
	}
	ShakePlayer(Floor, 3.2f);
	PlayAt(Data->GrabSound, Floor);
	SKick.V -= 4.f;
	if (Data->RockMeshes.IsEmpty()) { return; }
	FRock R;
	R.bHeld = true; R.bLeft = bLeft; R.Size = Data->RockSize;
	R.Q = FMath::VRand().ToOrientationQuat(); R.Axis = FMath::VRand();
	R.P = Hand;
	Rocks.Add(R);
}

void AAegisKolos::LaunchRock(FRock& R, const FVector& To, float Seconds)
{
	R.bHeld = false;
	R.Left = FMath::Max(0.3f, Seconds);
	R.V = (To - R.P) / R.Left;
	R.V.Z = (To.Z - R.P.Z) / R.Left + 0.5f * RockGravity * R.Left;
}

void AAegisKolos::ThrowRock(const FAegisKolosCue& C, bool bLeft)
{
	const AAegisPlayerCharacter* P = Player();
	FRock* Held = Rocks.FindByPredicate([bLeft](const FRock& R) { return R.bHeld && R.bLeft == bLeft; });
	if (!Held || !P) { return; }
	PlayAt(Data->WhooshSound, Held->P, 1.f, 0.8f);
	const float Floor = ToWorld(FVector::ZeroVector).Z;
	const float T = FMath::Max(0.6f, C.Value);
	auto Ground = [this, Floor](FVector At)
	{
		FVector L = ToRig(At);
		L.X = FMath::Max(L.X, Data->EdgeX + 250.f); L.Z = 0.f;
		return ToWorld(L);
	};
	const FVector Aim = Ground(P->GetActorLocation() + P->GetVelocity() * FVector(1.f, 1.f, 0.f) * T * 0.55f);
	Held->Radius = C.Radius; Held->Damage = C.Damage;
	LaunchRock(*Held, Aim, T);
	AddMark(Aim, C.Radius, T, true);
	const FVector Start = Held->P;
	const int32 N = UAegisKolosData::At(Data->RockScatter, Phase(), 0);
	const float Off = FMath::FRandRange(0.f, 360.f);
	for (int32 i = 0; i < N; ++i)
	{
		FRock R;
		R.Size = Data->RockSize * FMath::FRandRange(0.45f, 0.62f);
		R.Q = FMath::VRand().ToOrientationQuat(); R.Axis = FMath::VRand();
		R.P = Start + FMath::VRand() * 150.f;
		R.Radius = C.Radius * 0.62f; R.Damage = C.Damage * 0.6f;
		const FVector To = Ground(Aim + FVector(FMath::FRandRange(520.f, 980.f), 0.f, 0.f).RotateAngleAxis(Off + 360.f * i / N, FVector::UpVector));
		const float Late = T + 0.18f * (i + 1);
		LaunchRock(R, To, Late);
		AddMark(To, R.Radius, Late, false);
		Rocks.Add(R);
	}
}

void AAegisKolos::UpdateRocks(float Dt)
{
	for (int32 i = Rocks.Num() - 1; i >= 0; --i)
	{
		FRock& R = Rocks[i];
		if (!R.Comp.IsValid() && Data->RockMeshes.Num())
		{
			UStaticMeshComponent* C = NewObject<UStaticMeshComponent>(this);
			C->SetMobility(EComponentMobility::Movable);
			C->SetStaticMesh(Data->RockMeshes[FMath::RandHelper(Data->RockMeshes.Num())]);
			if (Data->RockMaterial) { for (int32 m = 0; m < C->GetNumMaterials(); ++m) { C->SetMaterial(m, Data->RockMaterial); } }
			C->SetCollisionEnabled(ECollisionEnabled::NoCollision);
			C->SetCanEverAffectNavigation(false);
			C->SetUsingAbsoluteLocation(true); C->SetUsingAbsoluteRotation(true); C->SetUsingAbsoluteScale(true);
			C->SetupAttachment(Rig);
			C->RegisterComponent();
			const float Extent = C->GetStaticMesh() ? FMath::Max(1.f, C->GetStaticMesh()->GetBounds().SphereRadius) : 50.f;
			C->SetWorldScale3D(FVector(R.Size * 0.5f / Extent));
			R.Comp = C;
		}
		if (R.bHeld) { R.P = PartWorld(R.bLeft ? TEXT("HandL") : TEXT("HandR"), FVector(20.f, R.bLeft ? 210.f : -210.f, -560.f)); }
		else
		{
			R.Left -= Dt;
			R.V.Z -= RockGravity * Dt;
			R.P += R.V * Dt;
			R.Q = FQuat(R.Axis, 3.2f * Dt) * R.Q;
			if (AAegisPuffFX* FX = Puffs(); FX && FMath::FRand() < Dt * 22.f)
			{
				FAegisPuff Q; Q.P = R.P; Q.V = R.V * 0.12f; Q.Size0 = R.Size * 0.4f; Q.Size1 = R.Size * 1.1f; Q.Life = 1.1f; Q.Opacity = 0.34f; Q.Color = Data->DustColor;
				FX->Puff(Q);
			}
		}
		if (UStaticMeshComponent* C = R.Comp.Get())
		{
			const float Extent = C->GetStaticMesh() ? FMath::Max(1.f, C->GetStaticMesh()->GetBounds().SphereRadius) : 50.f;
			const FVector S(R.Size * 0.5f / Extent);
			C->SetWorldTransform(FTransform(R.Q, R.P - R.Q.RotateVector(C->GetStaticMesh() ? C->GetStaticMesh()->GetBounds().Origin * S : FVector::ZeroVector), S), false, nullptr, ETeleportType::None);
		}
		if (!R.bHeld && R.Left <= 0.f)
		{
			const FVector At(R.P.X, R.P.Y, ToWorld(FVector::ZeroVector).Z);
			const float Radius = R.Radius, Damage = R.Damage, Strength = FMath::Clamp(R.Size / Data->RockSize, 0.4f, 1.f);
			if (UStaticMeshComponent* C = R.Comp.Get()) { C->DestroyComponent(); }
			Rocks.RemoveAt(i);
			Impact(At, Radius, Damage, 0.f, Strength * 0.8f, true);
		}
	}
}

// ---------------------------------------------------------------- sweep and beam

void AAegisKolos::UpdateSweep(float Dt)
{
	if (!bSweeping) { return; }
	const FVector Wrist = PartWorld(bSweepLeft ? TEXT("HandL") : TEXT("HandR"));
	const FVector Tip = PartWorld(bSweepLeft ? TEXT("HandL") : TEXT("HandR"), FVector(0.f, 0.f, -1050.f));
	const FVector Elbow = PartWorld(bSweepLeft ? TEXT("ForeL") : TEXT("ForeR"), FVector(0.f, 0.f, -900.f));
	const float Floor = ToWorld(FVector::ZeroVector).Z;
	if (AAegisPuffFX* FX = Puffs(); FX && FMath::FRand() < Dt * 40.f)
	{
		const FVector At = FMath::Lerp(Wrist, Tip, FMath::FRand());
		FAegisPuff Q; Q.P = FVector(At.X, At.Y, Floor + 60.f); Q.V = SHand[bSweepLeft ? 1 : 0].V.Size() > 1.f ? GetActorTransform().TransformVector(SHand[bSweepLeft ? 1 : 0].V) * 0.3f + FVector(0.f, 0.f, 220.f) : FVector(0.f, 0.f, 200.f);
		Q.Size0 = 200.f; Q.Size1 = 760.f; Q.Life = 1.7f; Q.Opacity = 0.5f; Q.Color = Data->DustColor;
		FX->Puff(Q);
		if (FMath::FRand() < 0.4f) { FX->Chunks(FVector(At.X, At.Y, Floor), 2, 120.f, 420.f, 620.f, 0.12f, 0.6f, 3.f); }
	}
	ShakePlayer(Wrist, 0.9f);
	const AAegisPlayerCharacter* P = Player();
	if (!P || bSweepHit) { return; }
	const FVector At = P->GetActorLocation();
	const float Half = P->GetSimpleCollisionHalfHeight(), Low = At.Z - Half - Floor, High = At.Z + Half - Floor;
	const FVector2D Q2(At);
	const float D = FMath::Min(FMath::PointDistToSegment(FVector(Q2, 0.f), FVector(FVector2D(Wrist), 0.f), FVector(FVector2D(Tip), 0.f)),
		FMath::PointDistToSegment(FVector(Q2, 0.f), FVector(FVector2D(Elbow), 0.f), FVector(FVector2D(Wrist), 0.f)));
	if (D > Data->SweepBand.Z) { return; }
	const UAegisCharacterMovementComponent* M = P->GetAegisMovement();
	if (bSweepLow ? Low > Data->SweepBand.Y : (High < Data->SweepBand.X || (M && M->IsSliding()))) { return; }
	bSweepHit = true;
	const FVector Way = GetActorTransform().TransformVector(SHand[bSweepLeft ? 1 : 0].V).GetSafeNormal2D();
	HurtPlayer(Move && Move->Cues.IsValidIndex(NextCue - 1) ? FMath::Max(1.f, Move->Cues[NextCue - 1].Damage) : 30.f, Way * 1500.f + FVector(0.f, 0.f, 520.f), AegisTags::Damage_Type_Kinetic);
}

void AAegisKolos::SetBeam(bool bOn)
{
	bBeam = bOn;
	if (BeamCore) { BeamCore->SetVisibility(bOn); }
	if (bOn)
	{
		// It starts in front of the player and runs after them.
		const AAegisPlayerCharacter* P = Player();
		FVector At = P ? ToRig(P->GetActorLocation()) : AimRig;
		At.X = FMath::Max(Data->EdgeX + 200.f, At.X - 900.f); At.Y += (FMath::RandBool() ? 1.f : -1.f) * 900.f; At.Z = 0.f;
		BeamAt = ToWorld(At);
		BeamClock = 0.35f;
		BurnClock = 0.f;
	}
}

void AAegisKolos::UpdateBeam(float Dt)
{
	if (!bBeam) { return; }
	const AAegisPlayerCharacter* P = Player();
	const float Floor = ToWorld(FVector::ZeroVector).Z;
	if (P)
	{
		FVector To = P->GetActorLocation(); To.Z = Floor;
		BeamAt = FMath::VInterpConstantTo(BeamAt, To, Dt, Data->BeamSpeed);
	}
	const FVector Eye = GetFace();
	// Cover works: the scaffold or a rock stops the light.
	FHitResult Hit;
	FCollisionQueryParams Q(SCENE_QUERY_STAT(KolosBeam), false, this);
	if (P) { Q.AddIgnoredActor(P); }
	const FVector Dir = (BeamAt - Eye).GetSafeNormal();
	const bool bHit = GetWorld()->LineTraceSingleByChannel(Hit, Eye + Dir * 700.f, BeamAt + Dir * 200.f, ECC_Visibility, Q);
	const FVector End = bHit ? FVector(Hit.ImpactPoint) : BeamAt;
	const float Len = FVector::Dist(Eye, End);
	const float W = 0.85f + 0.15f * FMath::Sin(Clock * 47.f);
	BeamCore->SetWorldTransform(FTransform(FRotationMatrix::MakeFromZ(Dir).ToQuat(), (Eye + End) * 0.5f, FVector(1.15f * W, 1.15f * W, Len / 100.f)));
	SceneShake = FMath::Max(SceneShake, 0.25f);
	BurnClock -= Dt;
	if (BurnClock <= 0.f)
	{
		BurnClock = 0.06f;
		if (AAegisPuffFX* FX = Puffs())
		{
			FX->Sparks(End + FVector(0.f, 0.f, 20.f), FVector::UpVector, 5, 1500.f, 65.f, Ember, 80.f, 0.9f);
			FX->Jet(End, FVector::UpVector, 1, 520.f, 160.f, 560.f, 1.5f, FLinearColor(0.16f, 0.12f, 0.10f), 0.55f, 160.f, 30.f);
			FAegisPuff G; G.P = End + FVector(0.f, 0.f, 60.f); G.V = FVector(0.f, 0.f, 160.f); G.Size0 = 260.f; G.Size1 = 420.f; G.Life = 0.35f; G.Opacity = 0.8f; G.Glow = 8.f; G.Color = FLinearColor(1.f, 0.25f, 0.05f);
			FX->Puff(G);
		}
		if (Data->BurnDecal)
		{
			if (UDecalComponent* D = UGameplayStatics::SpawnDecalAtLocation(this, Data->BurnDecal, FVector(60.f, Data->BeamRadius * 0.8f, Data->BeamRadius * 0.8f), End, FRotator(-90.f, FMath::FRandRange(0.f, 360.f), 0.f), 7.f)) { D->SetFadeOut(3.f, 4.f, false); }
		}
	}
	BeamClock -= Dt;
	if (P && BeamClock <= 0.f)
	{
		const FVector At = P->GetActorLocation();
		if (FVector::Dist2D(At, End) < Data->BeamRadius || FMath::PointDistToSegment(At, Eye, End) < 90.f)
		{
			BeamClock = Data->BeamTick;
			HurtPlayer(Data->BeamDamage, FVector::ZeroVector, AegisTags::Damage_Type_Fire);
			ShakePlayer(End, 1.1f);
		}
	}
}

// ---------------------------------------------------------------- warnings, drops

void AAegisKolos::AddMark(const FVector& At, float Radius, float Seconds, bool bShadow)
{
	const UAegisTelegraphFXSettings* T = GetCombatTuning() ? GetCombatTuning()->TelegraphFX.Get() : nullptr;
	auto Make = [this, &At](UMaterialInterface* M, float R, float Depth) -> UDecalComponent*
	{
		if (!M) { return nullptr; }
		UDecalComponent* D = NewObject<UDecalComponent>(this);
		D->SetUsingAbsoluteLocation(true); D->SetUsingAbsoluteRotation(true); D->SetUsingAbsoluteScale(true);
		D->SetupAttachment(Rig);
		D->DecalSize = FVector(Depth, R, R);
		D->SetDecalMaterial(M);
		D->RegisterComponent();
		D->SetWorldLocationAndRotation(At, FRotator(-90.f, 0.f, 0.f));
		return D;
	};
	FMark M;
	M.Time = FMath::Max(0.1f, Seconds);
	if (UDecalComponent* D = Make(T ? T->DecalMaterial.Get() : nullptr, Radius, 160.f))
	{
		M.Decal = D;
		M.Mid = D->CreateDynamicMaterialInstance();
		Keep.Add(M.Mid);
		if (M.Mid) { M.Mid->SetVectorParameterValue(TEXT("Color"), Warn); M.Mid->SetScalarParameterValue(TEXT("Glow"), T->Glow); M.Mid->SetScalarParameterValue(TEXT("Progress"), 0.f); M.Mid->SetScalarParameterValue(TEXT("Blink"), 0.f); }
	}
	if (bShadow) { M.Shadow = Make(Data->ShadowDecal, Radius * 1.7f, 160.f); }
	Marks.Add(M);
}

void AAegisKolos::UpdateMarks(float Dt)
{
	for (int32 i = Marks.Num() - 1; i >= 0; --i)
	{
		FMark& M = Marks[i];
		if (HoldLeft <= 0.f || Dt > 0.f) { M.Age += Dt; }
		const float A = FMath::Clamp(M.Age / M.Time, 0.f, 1.f);
		if (M.Mid) { M.Mid->SetScalarParameterValue(TEXT("Progress"), A); M.Mid->SetScalarParameterValue(TEXT("Blink"), M.Time - M.Age < 0.3f && FMath::Sin(M.Age * 60.f) > 0.f ? 1.f : 0.f); }
		if (UDecalComponent* S = M.Shadow.Get())
		{
			// The shadow of the fist closes in and darkens.
			const float R = M.Decal.IsValid() ? M.Decal->DecalSize.Y * FMath::Lerp(1.9f, 1.05f, A * A) : 600.f;
			S->DecalSize = FVector(160.f, R, R);
			S->MarkRenderStateDirty();
		}
		if (M.Age >= M.Time + 0.05f)
		{
			if (UDecalComponent* D = M.Decal.Get()) { D->DestroyComponent(); }
			if (UDecalComponent* D = M.Shadow.Get()) { D->DestroyComponent(); }
			Keep.Remove(M.Mid);
			Marks.RemoveAt(i);
		}
	}
}

void AAegisKolos::UpdateDrops(float Dt)
{
	DropClock += Dt;
	if (DropBank < Data->DropShare || DropClock < Data->DropPause || bFalling) { return; }
	Drops.RemoveAll([](const TWeakObjectPtr<AAegisPickup>& P) { return !P.IsValid() || P->IsActorBeingDestroyed(); });
	const AAegisPlayerCharacter* P = Player();
	UAegisLootSubsystem* Loot = GetWorld()->GetSubsystem<UAegisLootSubsystem>();
	if (!P || !Loot || Drops.Num() >= Data->DropMax) { DropBank = FMath::Min(DropBank, Data->DropShare); return; }
	DropBank = FMath::Fmod(DropBank, Data->DropShare);
	DropClock = 0.f;
	const FAegisLootContext C = Loot->MakeContext(this, EAegisKillType::Normal);
	const EAegisLootType Type = C.HealthPct < C.AmmoPct ? EAegisLootType::BioGelLarge : EAegisLootType::AmmoUniversal;
	// It breaks off him and lands between him and the player, off to a side: worth a run, not at the feet.
	const FVector From2 = (GetActorLocation() - P->GetActorLocation()).GetSafeNormal2D();
	FVector At = P->GetActorLocation() + From2.RotateAngleAxis(FMath::FRandRange(35.f, 80.f) * (FMath::RandBool() ? 1.f : -1.f), FVector::UpVector) * FMath::FRandRange(550.f, 900.f);
	FVector L = ToRig(At); L.X = FMath::Max(L.X, Data->EdgeX + 420.f); At = ToWorld(L);
	FNavLocation N;
	if (UNavigationSystemV1* Nav = FNavigationSystem::GetCurrent<UNavigationSystemV1>(GetWorld()); Nav && Nav->ProjectPointToNavigation(At, N, FVector(700.f, 700.f, 900.f))) { At = N.Location; }
	TArray<EAegisLootType> One; One.Add(Type);
	for (AAegisPickup* K : Loot->SpawnDrops(One, At)) { Drops.Add(K); }
	++DropsGiven;
	if (AAegisPuffFX* FX = Puffs())
	{
		FX->Burst(At, 8, 40.f, 260.f, 160.f, 60.f, 240.f, 1.2f, Data->DustColor, 0.45f);
		FX->Sparks(At + FVector(0.f, 0.f, 30.f), FVector::UpVector, 14, 700.f, 60.f, Ember, 40.f, 0.8f);
	}
}

void AAegisKolos::ClearAttacks()
{
	bSweeping = false;
	if (bBeam) { SetBeam(false); }
	for (FRing& R : Rings) { if (UStaticMeshComponent* C = R.Comp.Get()) { C->DestroyComponent(); } }
	for (FRock& R : Rocks) { if (UStaticMeshComponent* C = R.Comp.Get()) { C->DestroyComponent(); } }
	for (FMark& M : Marks) { if (UDecalComponent* D = M.Decal.Get()) { D->DestroyComponent(); } if (UDecalComponent* D = M.Shadow.Get()) { D->DestroyComponent(); } }
	Rings.Reset(); Rocks.Reset(); Marks.Reset(); Keep.Reset();
}
