// GDD §5.3 Chapter variants and elites · UAegisEnemyAbilityComponent

#include "Enemies/AegisEnemyAbilityComponent.h"
#include "Enemies/AegisEnemyBase.h"
#include "Enemies/AegisDetectionComponent.h"
#include "Enemies/AegisMortarShell.h"
#include "Combat/AegisCombatEventsSubsystem.h"
#include "Data/AegisEnemyData.h"
#include "GAS/AegisDamageLibrary.h"
#include "AegisCharacterMovementComponent.h"
#include "AegisPlayerCharacter.h"
#include "AegisGameplay.h"
#include "Components/CapsuleComponent.h"
#include "Components/StaticMeshComponent.h"
#include "EngineUtils.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "Kismet/GameplayStatics.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "NavigationSystem.h"

static bool CVarDebugBeam = false;

UAegisEnemyAbilityComponent::UAegisEnemyAbilityComponent()
{
	PrimaryComponentTick.bCanEverTick = true;
}

AAegisEnemyBase* UAegisEnemyAbilityComponent::Owner() const { return Cast<AAegisEnemyBase>(GetOwner()); }
AActor* UAegisEnemyAbilityComponent::GetPlayer() const { return UGameplayStatics::GetPlayerPawn(this, 0); }

bool UAegisEnemyAbilityComponent::InCombat() const
{
	const AAegisEnemyBase* O = Owner();
	return O && O->GetDetection() && O->GetDetection()->GetAlarmState() == EAegisAlarmState::Combat;
}

bool UAegisEnemyAbilityComponent::IsBuriedNow() const { return Owner() && Owner()->IsBuried(); }

void UAegisEnemyAbilityComponent::BeginPlay()
{
	Super::BeginPlay();
	AAegisEnemyBase* O = Owner();
	if (!O || !O->GetEnemyData()) { return; }
	const FAegisEnemySpecial& S = O->GetEnemyData()->Special;
	ChargesLeft = S.ReviveCharges;
	BaseRunSpeed = O->GetEnemyData()->RunSpeed;
	NextTeleport = S.TeleportInterval;
	NextBurrow = S.BurrowInterval;
	O->OnDied.AddUniqueDynamic(this, &UAegisEnemyAbilityComponent::HandleOwnerDied);
	if (S.bReviveAllies)
	{
		if (UAegisCombatEventsSubsystem* E = GetWorld()->GetSubsystem<UAegisCombatEventsSubsystem>())
		{
			E->OnEnemyKilled.AddUniqueDynamic(this, &UAegisEnemyAbilityComponent::HandleAnyKilled);
		}
	}
	if (S.bBuriedStart) { O->SetBuried(true); }
}

void UAegisEnemyAbilityComponent::EndPlay(const EEndPlayReason::Type Reason)
{
	ClearDome();
	if (bAuraApplied)
	{
		if (const AActor* P = GetPlayer())
		{
			if (UAegisCharacterMovementComponent* M = Cast<UAegisCharacterMovementComponent>(Cast<ACharacter>(const_cast<AActor*>(P))->GetCharacterMovement()))
			{
				M->ClearSpeedMultiplier(GetOwner()->GetFName());
			}
		}
	}
	Super::EndPlay(Reason);
}

// ---------------------------------------------------------------- helpers

bool UAegisEnemyAbilityComponent::PickPointAroundPlayer(float MinR, float MaxR, FVector& Out) const
{
	const AActor* P = GetPlayer();
	UNavigationSystemV1* Nav = FNavigationSystem::GetCurrent<UNavigationSystemV1>(GetWorld());
	if (!P || !Nav) { return false; }
	for (int32 i = 0; i < 12; ++i)
	{
		const float Ang = FMath::FRandRange(0.f, 360.f);
		const float R = FMath::FRandRange(MinR, MaxR);
		const FVector C = P->GetActorLocation() + FVector(R, 0, 0).RotateAngleAxis(Ang, FVector::UpVector);
		FNavLocation L;
		if (Nav->ProjectPointToNavigation(C, L, FVector(150, 150, 300)))
		{
			Out = L.Location + FVector(0, 0, Owner()->GetCapsuleComponent()->GetScaledCapsuleHalfHeight());
			return true;
		}
	}
	return false;
}

void UAegisEnemyAbilityComponent::TriggerTeleportNow() { NextTeleport = 0.0; Time = FMath::Max(Time, 0.001); UpdateTeleport(); }
void UAegisEnemyAbilityComponent::TriggerBurrowNow() { NextBurrow = 0.0; UpdateBurrow(); }

// ---------------------------------------------------------------- tick

void UAegisEnemyAbilityComponent::TickComponent(float Dt, ELevelTick TickType, FActorComponentTickFunction* ThisTickFunction)
{
	Super::TickComponent(Dt, TickType, ThisTickFunction);
	Time += Dt;
	AAegisEnemyBase* O = Owner();
	if (!O || !O->GetEnemyData()) { return; }
	UpdateRevive();   // jobs of a medic that just died are cancelled here too
	if (O->IsDead()) { ClearDome(); return; }
	const FAegisEnemySpecial& S = O->GetEnemyData()->Special;
	UpdateHover();
	if (S.bShieldDome) { UpdateDome(); }
	if (S.bHealAllies) { UpdateHeal(Dt); }
	if (S.AuraRadius > 0.f) { UpdateAura(); }
	if (S.ChargeSpeedMultiplier > 1.f) { UpdateCharge(); }
	if (S.bBuriedStart && !bAmbushDone) { UpdateAmbush(); }
	if (S.bBurrows) { UpdateBurrow(); }
	if (S.bTeleports) { UpdateTeleport(); }
	UpdateBeam(Dt);
}

// ---------------------------------------------------------------- hover

void UAegisEnemyAbilityComponent::UpdateHover()
{
	AAegisEnemyBase* O = Owner();
	const float H = O->GetEnemyData()->Special.HoverHeight;
	if (H <= 0.f) { return; }
	USkeletalMeshComponent* M = O->GetMesh();
	if (!bHoverInit) { HoverBaseZ = M->GetRelativeLocation().Z; bHoverInit = true; }
	const float Bob = FMath::Sin(static_cast<float>(Time) * 2.2f) * 8.f;
	FVector L = M->GetRelativeLocation();
	L.Z = HoverBaseZ + H + Bob;
	M->SetRelativeLocation(L);
}

// ---------------------------------------------------------------- revive (Thermal Shield Medic)

void UAegisEnemyAbilityComponent::HandleAnyKilled(AAegisEnemyBase* Enemy, AActor* /*Killer*/, EAegisKillType /*KillType*/, bool /*bHeadshot*/)
{
	AAegisEnemyBase* O = Owner();
	if (!O || O->IsDead() || !Enemy || Enemy == O || ChargesLeft <= 0) { return; }
	const FAegisEnemySpecial& S = O->GetEnemyData()->Special;
	if (!S.bReviveAllies || Enemy->WasRevived()) { return; }
	if (FVector::Dist(Enemy->GetActorLocation(), O->GetActorLocation()) > S.ReviveRadius) { return; }
	--ChargesLeft;
	Enemy->SetRevivePending(true, S.ReviveCastTime + 3.f);
	Jobs.Add({ Enemy, Time + S.ReviveCastTime });
	OnAbilityEvent.Broadcast(TEXT("ReviveStart"));
}

void UAegisEnemyAbilityComponent::UpdateRevive()
{
	AAegisEnemyBase* O = Owner();
	const FAegisEnemySpecial& S = O->GetEnemyData()->Special;
	for (int32 i = Jobs.Num() - 1; i >= 0; --i)
	{
		AAegisEnemyBase* Ally = Jobs[i].Ally.Get();
		if (!Ally) { Jobs.RemoveAt(i); continue; }
		if (O->IsDead() || O->IsStaggered())
		{
			// the cast is interrupted: the corpse stays dead
			Ally->SetRevivePending(false, 1.f);
			Jobs.RemoveAt(i);
			continue;
		}
		if (Time >= Jobs[i].Ready)
		{
			if (Ally->Revive(S.ReviveHealthFraction)) { ++RevivesDone; OnAbilityEvent.Broadcast(TEXT("Revived")); }
			Ally->SetRevivePending(false, 1.f);
			Jobs.RemoveAt(i);
		}
	}
}

// ---------------------------------------------------------------- dome

void UAegisEnemyAbilityComponent::ClearDome()
{
	for (const TWeakObjectPtr<AAegisEnemyBase>& W : DomeAllies)
	{
		if (AAegisEnemyBase* A = W.Get()) { A->ClearExternalDamageMultiplier(this); }
	}
	DomeAllies.Reset();
	if (DomeMesh) { DomeMesh->SetVisibility(false); }
}

void UAegisEnemyAbilityComponent::UpdateDome()
{
	AAegisEnemyBase* O = Owner();
	const FAegisEnemySpecial& S = O->GetEnemyData()->Special;
	if (!DomeMesh)
	{
		DomeMesh = NewObject<UStaticMeshComponent>(O, TEXT("DomeMesh"));
		DomeMesh->SetStaticMesh(LoadObject<UStaticMesh>(nullptr, TEXT("/Engine/BasicShapes/Sphere.Sphere")));
		DomeMesh->SetupAttachment(O->GetRootComponent());
		DomeMesh->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		DomeMesh->SetCastShadow(false);
		DomeMesh->RegisterComponent();
		DomeMesh->SetRelativeScale3D(FVector(S.DomeRadius / 50.f));
		if (S.DomeMaterial) { DomeMesh->SetMaterial(0, S.DomeMaterial); }
		if (UMaterialInstanceDynamic* M = DomeMesh->CreateDynamicMaterialInstance(0)) { M->SetVectorParameterValue(TEXT("Color"), S.DomeColor); }
	}
	DomeMesh->SetVisibility(true);
	// GDD 7.3: nothing gets through from outside; whoever steps in shoots at full strength.
	const APawn* Shooter = UGameplayStatics::GetPlayerPawn(this, 0);
	const bool bInside = Shooter && FVector::Dist(Shooter->GetActorLocation(), O->GetActorLocation()) <= S.DomeRadius;
	TArray<TWeakObjectPtr<AAegisEnemyBase>> Now;
	for (TActorIterator<AAegisEnemyBase> It(GetWorld()); It; ++It)
	{
		AAegisEnemyBase* A = *It;
		if (A->IsDead()) { continue; }
		if (FVector::Dist(A->GetActorLocation(), O->GetActorLocation()) <= S.DomeRadius)
		{
			A->SetExternalDamageMultiplier(this, bInside ? 1.f : S.DomeDamageMultiplier);
			Now.Add(A);
		}
	}
	for (const TWeakObjectPtr<AAegisEnemyBase>& W : DomeAllies)
	{
		if (AAegisEnemyBase* A = W.Get(); A && !Now.Contains(A)) { A->ClearExternalDamageMultiplier(this); }
	}
	DomeAllies = Now;
}

// ---------------------------------------------------------------- heal (Nano-Repair Drone)

void UAegisEnemyAbilityComponent::UpdateHeal(float Dt)
{
	AAegisEnemyBase* O = Owner();
	const FAegisEnemySpecial& S = O->GetEnemyData()->Special;
	for (TActorIterator<AAegisEnemyBase> It(GetWorld()); It; ++It)
	{
		AAegisEnemyBase* A = *It;
		if (A == O || A->IsDead() || A->GetHealth() >= A->GetMaxHealth()) { continue; }
		if (FVector::Dist(A->GetActorLocation(), O->GetActorLocation()) <= S.HealRadius)
		{
			HealedTotal += A->HealHealth(S.HealPerSecond * Dt);
		}
	}
}

// ---------------------------------------------------------------- aura (Cryo Juggernaut)

void UAegisEnemyAbilityComponent::UpdateAura()
{
	AAegisEnemyBase* O = Owner();
	const FAegisEnemySpecial& S = O->GetEnemyData()->Special;
	ACharacter* P = Cast<ACharacter>(GetPlayer());
	UAegisCharacterMovementComponent* M = P ? Cast<UAegisCharacterMovementComponent>(P->GetCharacterMovement()) : nullptr;
	if (!M) { return; }
	const bool bIn = FVector::Dist(P->GetActorLocation(), O->GetActorLocation()) <= S.AuraRadius;
	if (bIn) { M->SetSpeedMultiplier(O->GetFName(), S.AuraSpeedMultiplier); } else { M->ClearSpeedMultiplier(O->GetFName()); }
	bAuraApplied = bIn;
}

// ---------------------------------------------------------------- shield rush

void UAegisEnemyAbilityComponent::UpdateCharge()
{
	AAegisEnemyBase* O = Owner();
	const FAegisEnemySpecial& S = O->GetEnemyData()->Special;
	const AActor* P = GetPlayer();
	if (!P || !InCombat()) { return; }
	const float D = FVector::Dist2D(P->GetActorLocation(), O->GetActorLocation());
	const bool bCharge = D >= S.ChargeMinRange && D <= S.ChargeMaxRange;
	O->GetCharacterMovement()->MaxWalkSpeed = BaseRunSpeed * (bCharge ? S.ChargeSpeedMultiplier : 1.f);
}

// ---------------------------------------------------------------- teleport (Faulty Seraphim)

void UAegisEnemyAbilityComponent::UpdateTeleport()
{
	AAegisEnemyBase* O = Owner();
	const FAegisEnemySpecial& S = O->GetEnemyData()->Special;
	if (Time < NextTeleport || !InCombat() || O->IsStaggered() || O->IsBuried()) { return; }
	FVector To;
	if (!PickPointAroundPlayer(S.TeleportMinRange, S.TeleportMaxRange, To)) { NextTeleport = Time + 1.0; return; }
	O->CancelAttack();
	O->TeleportTo(To, (GetPlayer()->GetActorLocation() - To).Rotation());
	++Teleports;
	NextTeleport = Time + S.TeleportInterval;
	OnAbilityEvent.Broadcast(TEXT("Teleport"));
}

// ---------------------------------------------------------------- burrow / ambush

void UAegisEnemyAbilityComponent::Emerge()
{
	AAegisEnemyBase* O = Owner();
	if (!O) { return; }
	const FAegisEnemySpecial& S = O->GetEnemyData()->Special;
	O->SetBuried(false);
	bBurrowing = false;
	AActor* P = GetPlayer();
	if (P)
	{
		O->Alert(P);
		const float D = FVector::Dist2D(P->GetActorLocation(), O->GetActorLocation());
		if (S.EmergeSlamDamage > 0.f && D <= S.EmergeSlamRadius)
		{
			UAegisDamageLibrary::ApplyDamage(O, P, S.EmergeSlamDamage, O->GetEnemyData()->MeleeDamageType);
		}
		if (S.EmergeLungeSpeed > 0.f && !S.bBurrows)
		{
			O->LaunchCharacter((P->GetActorLocation() - O->GetActorLocation()).GetSafeNormal2D() * S.EmergeLungeSpeed + FVector(0, 0, 250), true, true);
		}
	}
	OnAbilityEvent.Broadcast(TEXT("Emerge"));
}

void UAegisEnemyAbilityComponent::UpdateAmbush()
{
	AAegisEnemyBase* O = Owner();
	const FAegisEnemySpecial& S = O->GetEnemyData()->Special;
	const AActor* P = GetPlayer();
	if (!P || !O->IsBuried()) { bAmbushDone = true; return; }
	const bool bHurt = O->GetHealth() < O->GetMaxHealth();
	if (FVector::Dist2D(P->GetActorLocation(), O->GetActorLocation()) <= S.EmergeRadius || bHurt || O->GetAlertTarget())
	{
		bAmbushDone = true;
		Emerge();
	}
}

void UAegisEnemyAbilityComponent::UpdateBurrow()
{
	AAegisEnemyBase* O = Owner();
	const FAegisEnemySpecial& S = O->GetEnemyData()->Special;
	const AActor* P = GetPlayer();
	if (!P) { return; }
	if (bBurrowing)
	{
		if (Time >= BurrowEmergeAt)
		{
			O->TeleportTo(BurrowDest, (P->GetActorLocation() - BurrowDest).Rotation());
			Emerge();
			NextBurrow = Time + S.BurrowInterval;
		}
		return;
	}
	if (Time < NextBurrow || !InCombat() || O->IsStaggered()) { return; }
	if (FVector::Dist2D(P->GetActorLocation(), O->GetActorLocation()) < S.BurrowMinPlayerDistance) { NextBurrow = Time + 1.0; return; }
	if (!PickPointAroundPlayer(150.f, 320.f, BurrowDest)) { NextBurrow = Time + 1.0; return; }
	O->CancelAttack();
	O->SetBuried(true);
	bBurrowing = true;
	BurrowEmergeAt = Time + S.BurrowTravelTime;
	++Burrows;
	OnAbilityEvent.Broadcast(TEXT("Burrow"));
}

// ---------------------------------------------------------------- death blast (Adrenaline Mutant)

void UAegisEnemyAbilityComponent::HandleOwnerDied(AAegisEnemyBase* Enemy, AActor* /*Killer*/, EAegisKillType /*KillType*/)
{
	if (!Enemy || !Enemy->GetEnemyData()) { return; }
	const FAegisEnemySpecial& S = Enemy->GetEnemyData()->Special;
	ClearDome();
	if (S.DeathBlastDelay <= 0.f) { return; }
	if (Enemy->WasRevived() && false) { return; }
	FHitResult Hit;
	FVector Ground = Enemy->GetActorLocation();
	if (GetWorld()->LineTraceSingleByChannel(Hit, Ground, Ground - FVector(0, 0, 400), ECC_Visibility)) { Ground = Hit.ImpactPoint; }
	if (AAegisMortarShell* Shell = GetWorld()->SpawnActor<AAegisMortarShell>(AAegisMortarShell::StaticClass(), Ground, FRotator::ZeroRotator))
	{
		Shell->Init(Enemy, Ground, S.DeathBlastDelay, S.DeathBlastRadius, S.DeathBlastDamage, Enemy->GetEnemyData()->MeleeDamageType, S.DeathBlastColor);
	}
	OnAbilityEvent.Broadcast(TEXT("DeathBlast"));
}

// ---------------------------------------------------------------- beam (Solar Spear Gunner)

void UAegisEnemyAbilityComponent::StartBeam(AActor* Target)
{
	AAegisEnemyBase* O = Owner();
	if (!O || !Target) { return; }
	const FAegisEnemySpecial& S = O->GetEnemyData()->Special;
	BeamTarget = Target;
	BeamDir = (O->GetAimPoint() - O->GetMuzzleLocationPublic()).GetSafeNormal();
	BeamEnd = Time + S.BeamDuration;
	BeamTick = 0.f;
	if (!BeamMesh)
	{
		BeamMesh = NewObject<UStaticMeshComponent>(O, TEXT("BeamMesh"));
		BeamMesh->SetStaticMesh(LoadObject<UStaticMesh>(nullptr, TEXT("/Engine/BasicShapes/Cylinder.Cylinder")));
		BeamMesh->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		BeamMesh->SetCastShadow(false);
		BeamMesh->RegisterComponent();
		if (const UAegisEnemyData* D = O->GetEnemyData(); D->AimLaserMaterial) { BeamMesh->SetMaterial(0, D->AimLaserMaterial); }
		BeamMat = BeamMesh->CreateDynamicMaterialInstance(0);
		if (BeamMat) { BeamMat->SetVectorParameterValue(TEXT("Color"), FLinearColor(1.f, 0.8f, 0.2f)); BeamMat->SetScalarParameterValue(TEXT("Glow"), 12.f); }
	}
	BeamMesh->SetVisibility(true);
	OnAbilityEvent.Broadcast(TEXT("BeamStart"));
}

void UAegisEnemyAbilityComponent::UpdateBeam(float Dt)
{
	AAegisEnemyBase* O = Owner();
	if (!BeamMesh) { return; }
	if (BeamEnd <= Time || O->IsDead() || O->IsStaggered())
	{
		BeamMesh->SetVisibility(false);
		BeamEnd = -1.0;
		return;
	}
	const FAegisEnemySpecial& S = O->GetEnemyData()->Special;
	AActor* T = BeamTarget.Get();
	const FVector Muzzle = O->GetMuzzleLocationPublic();
	if (T)
	{
		const FVector Want = (T->GetActorLocation() - Muzzle).GetSafeNormal();
		const float Max = FMath::DegreesToRadians(S.BeamTurnSpeed) * Dt;
		const float Ang = FMath::Acos(FMath::Clamp(FVector::DotProduct(BeamDir, Want), -1.f, 1.f));
		BeamDir = Ang <= Max ? Want : FQuat::Slerp(BeamDir.ToOrientationQuat(), Want.ToOrientationQuat(), Max / FMath::Max(Ang, KINDA_SMALL_NUMBER)).Vector();
	}
	const float Range = O->GetEnemyData()->RangedMaxRange;
	FHitResult Hit;
	FCollisionQueryParams Q(SCENE_QUERY_STAT(EnemyBeam), false, O);
	if (T) { Q.AddIgnoredActor(T); }
	FVector End = Muzzle + BeamDir * Range;
	if (GetWorld()->LineTraceSingleByChannel(Hit, Muzzle, End, ECC_Visibility, Q)) { End = Hit.ImpactPoint; }
	bool bPlayerHit = false;
	if (const ACharacter* TC = Cast<ACharacter>(T))
	{
		// the beam hits when it passes within the capsule radius of the target's body axis (and no wall came first)
		const float HalfH = TC->GetCapsuleComponent()->GetScaledCapsuleHalfHeight();
		const FVector A = TC->GetActorLocation() - FVector(0, 0, HalfH);
		const FVector B = TC->GetActorLocation() + FVector(0, 0, HalfH);
		FVector P1, P2;
		FMath::SegmentDistToSegmentSafe(Muzzle, End, A, B, P1, P2);
		bPlayerHit = FVector::Dist(P1, P2) <= TC->GetCapsuleComponent()->GetScaledCapsuleRadius() + 15.f;
	}
	if (CVarDebugBeam) { UE_LOG(LogAegisGameplay, Log, TEXT("Beam: blocker %s hit %d dir %s muzzle %s end %s target %s"), *GetNameSafe(Hit.GetActor()), bPlayerHit ? 1 : 0, *BeamDir.ToString(), *Muzzle.ToString(), *End.ToString(), T ? *T->GetActorLocation().ToString() : TEXT("none")); }
	BeamTick += Dt;
	if (bPlayerHit && BeamTick >= 0.1f)
	{
		const float Amt = S.BeamDamagePerSecond * BeamTick;
		if (UAegisDamageLibrary::ApplyDamage(O, T, Amt, O->GetEnemyData()->RangedDamageType)) { BeamDamageDealt += Amt; }
		BeamTick = 0.f;
	}
	else if (!bPlayerHit && BeamTick >= 0.1f) { BeamTick = 0.f; }
	const FVector Mid = (Muzzle + End) * 0.5f;
	BeamMesh->SetWorldLocation(Mid);
	BeamMesh->SetWorldRotation(FRotationMatrix::MakeFromZ(End - Muzzle).Rotator());
	BeamMesh->SetWorldScale3D(FVector(0.12f, 0.12f, FVector::Dist(Muzzle, End) / 100.f));
}
