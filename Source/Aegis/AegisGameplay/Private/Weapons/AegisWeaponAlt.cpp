// GDD §6.2 Weapon details · alt fire of Kodiak (shock grenade), Vektor (gravity wave, hold / throw, hook), ARC-9 (chain arc, singularity sphere)

#include "Weapons/AegisWeaponBase.h"
#include "Environment/AegisShotFX.h"
#include "Weapons/AegisAltProjectile.h"
#include "Weapons/AegisBeamFx.h"
#include "Weapons/AegisWeaponInventoryComponent.h"
#include "AegisPlayerCharacter.h"
#include "AegisGameplay.h"
#include "Data/AegisWeaponData.h"
#include "Data/AegisModData.h"
#include "Enemies/AegisEnemyBase.h"
#include "Data/AegisEnemyData.h"
#include "GAS/AegisDamageLibrary.h"
#include "Engine/OverlapResult.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/Pawn.h"
#include "GameFramework/Controller.h"
#include "Components/PrimitiveComponent.h"

FVector AAegisWeaponBase::GetAimDirection() const
{
	const APawn* OwnerPawn = Cast<APawn>(GetOwner());
	const AController* C = OwnerPawn ? OwnerPawn->GetController() : nullptr;
	return C ? C->GetControlRotation().Vector() : GetActorForwardVector();
}

bool AAegisWeaponBase::UsesAimAlt() const
{
	return Data && (Data->AltFire == EAegisAltFire::AimZoom || Data->AltFire == EAegisAltFire::AimGrenade);
}

bool AAegisWeaponBase::HasSpecial() const
{
	return Data && Data->AltFire != EAegisAltFire::None && Data->AltFire != EAegisAltFire::AimZoom;
}

void AAegisWeaponBase::AimPressed()
{
	if (Data && bEquipped) { bAiming = true; }
}

void AAegisWeaponBase::AimReleased()
{
	bAiming = false;
}

void AAegisWeaponBase::SpecialPressed()
{
	if (!HasSpecial() || !bEquipped) { return; }
	if (Data->AltFire == EAegisAltFire::AimGrenade) { ThrowShockGrenade(); }
	else { AltFirePressed(); }
}

void AAegisWeaponBase::SpecialReleased()
{
	if (HasSpecial() && !UsesAimAlt()) { AltFireReleased(); }
}

bool AAegisWeaponBase::IsAltReady() const
{
	if (!Data) { return false; }
	if (Data->AltCharges > 0) { return AltChargeCount >= 1.f; }
	return LocalTime >= AltReadyTime;
}

float AAegisWeaponBase::GetAltReadyAlpha() const
{
	if (!Data) { return 0.f; }
	if (Data->AltCharges > 0) { return FMath::Frac(AltChargeCount) + (AltChargeCount >= 1.f ? 1.f : 0.f) > 1.f ? 1.f : FMath::Frac(AltChargeCount); }
	if (Data->AltCooldown <= 0.f) { return 1.f; }
	return FMath::Clamp(1.f - static_cast<float>(AltReadyTime - LocalTime) / Data->AltCooldown, 0.f, 1.f);
}

AActor* AAegisWeaponBase::GetHeldActor() const
{
	if (bHeldIsEnemy) { return HeldEnemy.Get(); }
	return HeldComponent.IsValid() ? HeldComponent->GetOwner() : nullptr;
}

// ---------------------------------------------------------------- Kodiak: shock grenade

bool AAegisWeaponBase::ThrowShockGrenade()
{
	if (!Data || !bEquipped || Data->AltCharges <= 0 || AltChargeCount < 1.f)
	{
		return false;
	}
	APawn* OwnerPawn = Cast<APawn>(GetOwner());
	if (!OwnerPawn) { return false; }
	AltChargeCount -= 1.f;
	const FVector Aim = GetAimDirection();
	FActorSpawnParameters Params;
	Params.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
	Params.Owner = OwnerPawn;
	AAegisAltProjectile* Grenade = GetWorld()->SpawnActor<AAegisAltProjectile>(AAegisAltProjectile::StaticClass(), GetMuzzleLocation(), Aim.Rotation(), Params);
	if (!Grenade) { return false; }
	Grenade->Init(OwnerPawn, EAegisAltProjectileKind::ShockGrenade, Data, 0.f, 0.f, Aim * Data->AltProjectileSpeed + FVector(0.f, 0.f, 250.f));
	UE_LOG(LogAegisGameplay, Log, TEXT("[Weapon] %s shock grenade thrown, %d left"), *Data->WeaponId.ToString(), GetAltCharges());
	if (AAegisPlayerCharacter* P = Cast<AAegisPlayerCharacter>(OwnerPawn)) { P->AddCameraShake(0.5f); }
	return true;
}

// ---------------------------------------------------------------- ARC-9: singularity

bool AAegisWeaponBase::LaunchSingularity()
{
	if (!Data || !bEquipped || !IsAltReady() || AmmoInMagazine < Data->AltEnergyCost)
	{
		return false;
	}
	APawn* OwnerPawn = Cast<APawn>(GetOwner());
	if (!OwnerPawn) { return false; }
	const FAegisModStats Mods = GetModStats();
	AmmoInMagazine -= Data->AltEnergyCost;
	AltReadyTime = LocalTime + Data->AltCooldown;
	const FVector Aim = GetAimDirection();
	FActorSpawnParameters Params;
	Params.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
	Params.Owner = OwnerPawn;
	AAegisAltProjectile* Sphere = GetWorld()->SpawnActor<AAegisAltProjectile>(AAegisAltProjectile::StaticClass(), GetMuzzleLocation(), Aim.Rotation(), Params);
	if (!Sphere) { return false; }
	const float Duration = Mods.SingularityDurationOverride > 0.f ? Mods.SingularityDurationOverride : Data->SingularityDuration;
	Sphere->Init(OwnerPawn, EAegisAltProjectileKind::Singularity, Data, Data->SingularityPullRadius * Mods.SingularityRadiusMultiplier, Duration, Aim * Data->AltProjectileSpeed);
	UE_LOG(LogAegisGameplay, Log, TEXT("[Weapon] Singularity launched (pull %.0f cm, %.1f s)"), Data->SingularityPullRadius * Mods.SingularityRadiusMultiplier, Duration);
	return true;
}

// ---------------------------------------------------------------- ARC-9: chain arc

void AAegisWeaponBase::ApplyArcShot(const FVector& Start, const FVector& Dir, const FAegisModStats& Mods)
{
	APawn* OwnerPawn = Cast<APawn>(GetOwner());
	if (!OwnerPawn || !Data) { return; }
	FCollisionQueryParams Params(SCENE_QUERY_STAT(AegisArcTrace), false);
	Params.AddIgnoredActor(this);
	Params.AddIgnoredActor(OwnerPawn);
	const FVector End = Start + Dir * Data->MaxRange;
	FHitResult Hit;
	// A sweep with a small radius forgives a slightly off aim (the arc is a lightning, not a needle).
	const bool bHit = GetWorld()->SweepSingleByChannel(Hit, Start, End, FQuat::Identity, ECC_Visibility, FCollisionShape::MakeSphere(12.f), Params);
	const FVector Muzzle = GetMuzzleLocation();
	auto Beam = [this, &Muzzle](const FVector& A, const FVector& B)
	{
		if (AAegisBeamFx* Fx = GetWorld()->SpawnActor<AAegisBeamFx>(AAegisBeamFx::StaticClass(), A, FRotator::ZeroRotator))
		{
			Fx->Init(A, B, Data->ArcColor, 4.f, 0.09f);
		}
	};
	AAegisEnemyBase* First = bHit ? Cast<AAegisEnemyBase>(Hit.GetActor()) : nullptr;
	if (!First || First->IsDead())
	{
		Beam(Muzzle, bHit ? FVector(Hit.ImpactPoint) : End);
		return;
	}
	const int32 MaxTargets = 1 + Data->ChainTargets + Mods.ChainExtraTargets;
	TArray<AAegisEnemyBase*> Visited;
	AAegisEnemyBase* Current = First;
	FVector Prev = Muzzle;
	float Damage = Data->Damage * Mods.DamageMultiplier;
	const float HeadMult = (Hit.BoneName.ToString().Contains(TEXT("head")) || (Hit.GetComponent() && Hit.GetComponent()->ComponentHasTag(TEXT("Head")))) ? Data->HeadshotMultiplier : 1.f;
	for (int32 Jump = 0; Jump < MaxTargets && Current; ++Jump)
	{
		Visited.Add(Current);
		const FVector Point = Jump == 0 ? FVector(Hit.ImpactPoint) : Current->GetActorLocation() + FVector(0.f, 0.f, 30.f);
		Beam(Prev, Point);
		float Dealt = Damage * (Jump == 0 ? HeadMult : 1.f);
		if (Jump == 0) { Current->NoteBulletHit(Hit, Dir); Dealt = Current->ProcessPelletHit(Hit, Dir, Dealt); }
		UAegisDamageLibrary::ApplyDamage(OwnerPawn, Current, Dealt, Data->DamageType, nullptr, Jump == 0 && HeadMult > 1.f);
		if (Current->IsDead() && Mods.CapacitorBlastDamage > 0.f)
		{
			// Capacitor Discharge: the body bursts in a small electric explosion.
			const FVector Centre = Current->GetActorLocation();
			for (TActorIterator<AAegisEnemyBase> It(GetWorld()); It; ++It)
			{
				AAegisEnemyBase* Other = *It;
				if (Other != Current && !Other->IsDead() && FVector::Dist(Other->GetActorLocation(), Centre) <= Mods.CapacitorBlastRadius)
				{
					UAegisDamageLibrary::ApplyDamage(OwnerPawn, Other, Mods.CapacitorBlastDamage, Data->DamageType, nullptr, false);
				}
			}
			for (int32 i = 0; i < 6; ++i)
			{
				Beam(Centre, Centre + FMath::VRand() * Mods.CapacitorBlastRadius * 0.7f);
			}
		}
		Prev = Point;
		Damage *= (1.f - Data->ChainFalloffPerJump);
		// Next target: the nearest living, unvisited enemy in range that the arc can see.
		AAegisEnemyBase* Next = nullptr;
		float BestDist = Data->ChainRange;
		for (TActorIterator<AAegisEnemyBase> It(GetWorld()); It; ++It)
		{
			AAegisEnemyBase* Candidate = *It;
			if (Candidate->IsDead() || Visited.Contains(Candidate)) { continue; }
			const float D = FVector::Dist(Candidate->GetActorLocation(), Current->GetActorLocation());
			if (D >= BestDist) { continue; }
			FHitResult LOS;
			FCollisionQueryParams LosParams(SCENE_QUERY_STAT(AegisArcLos), false);
			LosParams.AddIgnoredActor(Current);
			LosParams.AddIgnoredActor(Candidate);
			LosParams.AddIgnoredActor(OwnerPawn);
			LosParams.AddIgnoredActor(this);
			if (GetWorld()->LineTraceSingleByChannel(LOS, Current->GetActorLocation() + FVector(0.f, 0.f, 30.f), Candidate->GetActorLocation() + FVector(0.f, 0.f, 30.f), ECC_Visibility, LosParams))
			{
				continue;
			}
			BestDist = D;
			Next = Candidate;
		}
		Current = Next;
	}
}

// ---------------------------------------------------------------- Vektor: gravity wave, hold and throw

bool AAegisWeaponBase::FireGravityWave()
{
	APawn* OwnerPawn = Cast<APawn>(GetOwner());
	if (!Data || !OwnerPawn || !IsAltReady())
	{
		return false;
	}
	AltReadyTime = LocalTime + Data->AltCooldown;
	const FAegisModStats Mods = GetModStats();
	const FVector Origin = OwnerPawn->GetPawnViewLocation();
	const FVector Aim = GetAimDirection();
	const float CosLimit = FMath::Cos(FMath::DegreesToRadians(Data->WaveHalfAngle));
	int32 Caught = 0;
	for (TActorIterator<AAegisEnemyBase> It(GetWorld()); It; ++It)
	{
		AAegisEnemyBase* Enemy = *It;
		if (Enemy->IsDead()) { continue; }
		const FVector To = Enemy->GetActorLocation() - Origin;
		const float Dist = To.Size();
		if (Dist > Data->WaveRange || FVector::DotProduct(To.GetSafeNormal(), Aim) < CosLimit) { continue; }
		++Caught;
		Enemy->StripArmor();    // shields off at once
		Enemy->BreakBonds();    // Support bonds snap
		const UAegisEnemyData* ED = Enemy->GetEnemyData();
		if (ED && ED->HitKnockback > 0.f)   // light enemies fly
		{
			FVector Dir = To.GetSafeNormal();
			Dir.Z = FMath::Max(Dir.Z, 0.3f);
			if (UCharacterMovementComponent* Move = Enemy->GetCharacterMovement())
			{
				Move->AddImpulse(Dir.GetSafeNormal() * Data->AltKnockback * 1.3f, true);
			}
		}
		if (Mods.GravityWaveStun > 0.f)
		{
			Enemy->ApplyStagger(Mods.GravityWaveStun);   // Resonance Core
		}
	}
	TArray<FOverlapResult> Overlaps;
	GetWorld()->OverlapMultiByObjectType(Overlaps, Origin, FQuat::Identity, FCollisionObjectQueryParams(FCollisionObjectQueryParams::InitType::AllDynamicObjects), FCollisionShape::MakeSphere(Data->WaveRange));
	for (const FOverlapResult& O : Overlaps)
	{
		UPrimitiveComponent* C = O.GetComponent();
		if (!C || !C->IsSimulatingPhysics()) { continue; }
		const FVector To = C->GetComponentLocation() - Origin;
		if (FVector::DotProduct(To.GetSafeNormal(), Aim) >= CosLimit)
		{
			C->AddImpulse(To.GetSafeNormal() * 900.f, NAME_None, true);
		}
	}
	const FVector Muzzle = GetMuzzleLocation();
	AegisShotFX::Wave(GetWorld(), Muzzle, Aim, Data->WaveRange, Data->WaveHalfAngle, FLinearColor(0.5f, 0.22f, 1.f));
	AegisShotFX::Burst(GetWorld(), TEXT("GravityWave"), Muzzle + Aim * 25.f, Aim, 60.f);
	if (AAegisPlayerCharacter* P = Cast<AAegisPlayerCharacter>(OwnerPawn)) { P->AddCameraShake(1.2f); P->AddFovPunch(2.f); }
	UE_LOG(LogAegisGameplay, Log, TEXT("[Weapon] Gravity wave caught %d enemies"), Caught);
	return true;
}

bool AAegisWeaponBase::TryGrab()
{
	APawn* OwnerPawn = Cast<APawn>(GetOwner());
	if (!Data || !OwnerPawn || bHolding)
	{
		return false;
	}
	const FAegisModStats Mods = GetModStats();
	const FVector Origin = OwnerPawn->GetPawnViewLocation();
	const FVector Aim = GetAimDirection();
	const float CosLimit = FMath::Cos(FMath::DegreesToRadians(Data->WaveHalfAngle));

	// A physics object (up to 150 kg) in the cone, nearest to the crosshair first.
	UPrimitiveComponent* Best = nullptr;
	float BestScore = -1.f;
	TArray<FOverlapResult> Overlaps;
	GetWorld()->OverlapMultiByObjectType(Overlaps, Origin, FQuat::Identity, FCollisionObjectQueryParams(FCollisionObjectQueryParams::InitType::AllDynamicObjects), FCollisionShape::MakeSphere(Data->WaveRange));
	for (const FOverlapResult& O : Overlaps)
	{
		UPrimitiveComponent* C = O.GetComponent();
		if (!C || !C->IsSimulatingPhysics() || C->GetMass() > Data->HoldMaxMass || Cast<APawn>(C->GetOwner())) { continue; }
		const float Dot = FVector::DotProduct((C->GetComponentLocation() - Origin).GetSafeNormal(), Aim);
		if (Dot >= CosLimit && Dot > BestScore) { BestScore = Dot; Best = C; }
	}
	if (Best)
	{
		HeldComponent = Best;
		HeldMass = Best->GetMass();
		bHolding = true;
		bHeldIsEnemy = false;
		Best->SetEnableGravity(false);
		UE_LOG(LogAegisGameplay, Log, TEXT("[Weapon] Holding %s (%.0f kg)"), *GetNameSafe(Best->GetOwner()), HeldMass);
		return true;
	}
	// Gravity Hook: pull one enemy to the player.
	if (Mods.bGravityHook)
	{
		AAegisEnemyBase* BestEnemy = nullptr;
		float BestDot = CosLimit;
		for (TActorIterator<AAegisEnemyBase> It(GetWorld()); It; ++It)
		{
			AAegisEnemyBase* Enemy = *It;
			if (Enemy->IsDead()) { continue; }
			const FVector To = Enemy->GetActorLocation() - Origin;
			const float Dot = FVector::DotProduct(To.GetSafeNormal(), Aim);
			if (To.Size() <= Data->WaveRange && Dot > BestDot) { BestDot = Dot; BestEnemy = Enemy; }
		}
		if (BestEnemy)
		{
			HeldEnemy = BestEnemy;
			bHolding = true;
			bHeldIsEnemy = true;
			UE_LOG(LogAegisGameplay, Log, TEXT("[Weapon] Gravity hook on %s"), *BestEnemy->GetName());
			return true;
		}
	}
	return false;
}

void AAegisWeaponBase::ReleaseGrab(bool bThrow)
{
	if (!bHolding) { return; }
	bHolding = false;
	if (bHeldIsEnemy)
	{
		HeldEnemy.Reset();
		bHeldIsEnemy = false;
		return;
	}
	if (UPrimitiveComponent* C = HeldComponent.Get())
	{
		C->SetEnableGravity(true);
		if (bThrow && Data)
		{
			C->AddImpulse(GetAimDirection() * 2600.f, NAME_None, /*bVelChange*/ true);
			AegisShotFX::Burst(GetWorld(), TEXT("GravityThrow"), C->Bounds.Origin, GetAimDirection(), FMath::Clamp(C->Bounds.SphereRadius, 30.f, 110.f));
			ThrownComponent = C;
			ThrownEnd = LocalTime + 2.5;
			ThrownHit.Reset();
			ThrownDamage = FMath::Lerp(Data->ThrowDamageMin, Data->ThrowDamageMax, FMath::Clamp(HeldMass / FMath::Max(1.f, Data->HoldMaxMass), 0.f, 1.f));
		}
	}
	HeldComponent.Reset();
}

void AAegisWeaponBase::UpdateAlt(float DeltaSeconds)
{
	if (!Data) { return; }
	APawn* OwnerPawn = Cast<APawn>(GetOwner());
	// Charges come back (Kodiak: one per 8 s).
	if (Data->AltCharges > 0 && AltChargeCount < Data->AltCharges)
	{
		AltChargeCount = FMath::Min<float>(Data->AltCharges, AltChargeCount + DeltaSeconds / FMath::Max(0.1f, Data->AltRechargeTime));
	}
	if (!bEquipped && bHolding)
	{
		ReleaseGrab(false);
	}
	if (Data->AltFire != EAegisAltFire::GravityWave || !OwnerPawn)
	{
		return;
	}
	// Hold long enough -> grab.
	if (bAltHeld && !bHolding && LocalTime - AltPressTime >= Data->HoldDelay)
	{
		if (!TryGrab())
		{
			// Nothing to hold: a long press is a plain wave.
			bAltHeld = false;
			FireGravityWave();
		}
	}
	const FVector Origin = OwnerPawn->GetPawnViewLocation();
	const FVector Aim = GetAimDirection();
	if (bHolding && LocalTime >= NextTetherTime)
	{
		// The beam that holds the thing: lightning from the muzzle, a restless glow round what hangs on it.
		const FLinearColor Violet(0.5f, 0.22f, 1.f);
		FVector At = Origin + Aim * 260.f;
		float Size = 60.f;
		if (const AAegisEnemyBase* Enemy = bHeldIsEnemy ? HeldEnemy.Get() : nullptr) { At = Enemy->GetActorLocation(); Size = 90.f; }
		else if (const UPrimitiveComponent* C = HeldComponent.Get()) { At = C->Bounds.Origin; Size = FMath::Clamp(C->Bounds.SphereRadius, 25.f, 110.f); }
		const FVector Muzzle = GetMuzzleLocation();
		AegisShotFX::Bolt(GetWorld(), Muzzle, At, Violet, 2.2f, 0.07f);
		AegisShotFX::Bolt(GetWorld(), Muzzle, At + FMath::VRand() * Size * 0.6f, Violet, 1.4f, 0.05f);
		AegisShotFX::Burst(GetWorld(), bTethered ? FName(TEXT("GravityHold")) : FName(TEXT("GravityGrab")), At, FVector::UpVector, Size);
		bTethered = true;
		NextTetherTime = LocalTime + 0.07 * FMath::Max(1.f, OwnerPawn->CustomTimeDilation);   // the bolts live in world time
	}
	if (!bHolding) { bTethered = false; }
	if (bHolding)
	{
		if (bHeldIsEnemy)
		{
			AAegisEnemyBase* Enemy = HeldEnemy.Get();
			if (!Enemy || Enemy->IsDead()) { ReleaseGrab(false); }
			else
			{
				const FVector To = Origin + Aim * 180.f - Enemy->GetActorLocation();
				if (UCharacterMovementComponent* Move = Enemy->GetCharacterMovement())
				{
					Move->Velocity = To.GetSafeNormal() * FMath::Min(2200.f, To.Size() * 8.f);
					Move->SetMovementMode(MOVE_Falling);
				}
				// Pulled in and staggered: straight into the glory kill (Gravity Hook, GDD §6.2).
				if (To.Size() < 120.f && Enemy->IsGloryKillable())
				{
					ReleaseGrab(false);
					if (AAegisPlayerCharacter* P = Cast<AAegisPlayerCharacter>(OwnerPawn)) { P->TryGloryKill(); }
				}
			}
		}
		else if (UPrimitiveComponent* C = HeldComponent.Get())
		{
			const FVector Target = Origin + Aim * 260.f;
			C->SetPhysicsLinearVelocity((Target - C->GetComponentLocation()) * 10.f);
			C->SetPhysicsAngularVelocityInDegrees(FVector::ZeroVector);
		}
		else { bHolding = false; }
	}
	// A thrown object hurts what it hits.
	if (UPrimitiveComponent* T = ThrownComponent.Get())
	{
		if (LocalTime >= ThrownEnd) { ThrownComponent.Reset(); }
		else if (T->GetPhysicsLinearVelocity().Size() > 350.f)
		{
			const float Radius = T->Bounds.SphereRadius + 40.f;
			for (TActorIterator<AAegisEnemyBase> It(GetWorld()); It; ++It)
			{
				AAegisEnemyBase* Enemy = *It;
				if (Enemy->IsDead() || ThrownHit.Contains(Enemy)) { continue; }
				if (FVector::Dist(Enemy->GetActorLocation(), T->GetComponentLocation()) <= Radius + Enemy->GetSimpleCollisionRadius())
				{
					ThrownHit.Add(Enemy);
					UAegisDamageLibrary::ApplyDamage(OwnerPawn, Enemy, ThrownDamage, Data->DamageType, nullptr, false);
					Enemy->ApplyStagger(0.8f);
					UE_LOG(LogAegisGameplay, Log, TEXT("[Weapon] Thrown object hit %s for %.0f"), *Enemy->GetName(), ThrownDamage);
				}
			}
		}
	}
}
