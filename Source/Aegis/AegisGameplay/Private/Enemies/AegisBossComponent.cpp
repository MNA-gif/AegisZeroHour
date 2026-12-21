// GDD §8 Boss summary table · UAegisBossComponent (see header)

#include "Enemies/AegisBossComponent.h"
#include "Enemies/AegisEnemyBase.h"
#include "Enemies/AegisDetectionComponent.h"
#include "Enemies/AegisMortarShell.h"
#include "Companion/AegisCompanion.h"
#include "Data/AegisEnemyData.h"
#include "GAS/AegisDamageLibrary.h"
#include "AegisPlayerCharacter.h"
#include "Data/AegisSaveSubsystem.h"
#include "AegisGameplay.h"
#include "Components/CapsuleComponent.h"
#include "EngineUtils.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "Kismet/GameplayStatics.h"
#include "NavigationSystem.h"
#include "Animation/AnimInstance.h"
#include "Animation/AnimMontage.h"
#include "Components/SkeletalMeshComponent.h"

static TArray<TWeakObjectPtr<UAegisBossComponent>> GActiveBosses;

// Plays a boss attack montage on the model; Duration > 0 stretches it to that time (the telegraph).
static void PlayBossMontage(AAegisEnemyBase* O, UAnimMontage* Montage, float Duration)
{
	USkeletalMeshComponent* Mesh = O ? O->GetMesh() : nullptr;
	UAnimInstance* Anim = Mesh ? Mesh->GetAnimInstance() : nullptr;
	if (!Montage || !Anim)
	{
		return;
	}
	const float Rate = Duration > KINDA_SMALL_NUMBER ? FMath::Clamp(Montage->GetPlayLength() / Duration, 0.5f, 2.5f) : 1.f;
	Anim->Montage_Play(Montage, Rate);
}

UAegisBossComponent::UAegisBossComponent()
{
	PrimaryComponentTick.bCanEverTick = true;
	PrimaryComponentTick.TickGroup = TG_PrePhysics;
}

AAegisEnemyBase* UAegisBossComponent::Owner() const { return Cast<AAegisEnemyBase>(GetOwner()); }
AActor* UAegisBossComponent::GetPlayer() const { return UGameplayStatics::GetPlayerPawn(this, 0); }

void UAegisBossComponent::BeginPlay()
{
	Super::BeginPlay();
	AAegisEnemyBase* O = Owner();
	if (!Data && O && O->GetEnemyData()) { Data = O->GetEnemyData()->Boss; }
	if (O && O->GetEnemyData()) { BaseRunSpeed = O->GetEnemyData()->RunSpeed; }
	GActiveBosses.AddUnique(this);
}

void UAegisBossComponent::EndPlay(const EEndPlayReason::Type Reason)
{
	GActiveBosses.Remove(this);
	Super::EndPlay(Reason);
}

void UAegisBossComponent::GetActiveBosses(const UWorld* World, TArray<UAegisBossComponent*>& Out)
{
	GActiveBosses.RemoveAll([](const TWeakObjectPtr<UAegisBossComponent>& B) { return !B.IsValid(); });
	for (const TWeakObjectPtr<UAegisBossComponent>& B : GActiveBosses)
	{
		if (B->GetWorld() == World) { Out.Add(B.Get()); }
	}
}

int32 UAegisBossComponent::GetPhaseCount() const { return Data ? Data->Phases.Num() : 0; }

float UAegisBossComponent::GetHealthFraction() const
{
	const AAegisEnemyBase* O = Owner();
	return (O && O->GetMaxHealth() > 0.f) ? FMath::Clamp(O->GetHealth() / O->GetMaxHealth(), 0.f, 1.f) : 0.f;
}

float UAegisBossComponent::GetPhaseThreshold(int32 Index) const
{
	return (Data && Data->Phases.IsValidIndex(Index)) ? Data->Phases[Index].StartFraction : 0.f;
}

float UAegisBossComponent::GetDamageGate() const
{
	if (IsInTransition()) { return 0.f; }
	if (IsWeakWindowOpen() && Data) { return Data->WeakMultiplier; }
	return 1.f;
}

float UAegisBossComponent::GetNameCardAlpha() const
{
	if (!bEngaged || !Data) { return 0.f; }
	const double T = Time - EngageTime;
	const double Len = Data->NameCardSeconds;
	if (T < 0.0 || T > Len) { return 0.f; }
	return (float)FMath::Min3(T / 0.3, (Len - T) / 0.5, 1.0);
}

float UAegisBossComponent::GetReviveCountdown() const
{
	if (!Data || !Data->bTwin || TwinDeadSince < 0.0) { return 0.f; }
	return (float)FMath::Max(0.0, Data->TwinReviveWindow - (Time - TwinDeadSince));
}

const FAegisBossPhase* UAegisBossComponent::CurrentPhase() const
{
	return (Data && Data->Phases.IsValidIndex(Phase)) ? &Data->Phases[Phase] : nullptr;
}

float UAegisBossComponent::GetSpeedMultiplier() const
{
	const FAegisBossPhase* P = CurrentPhase();
	return (P ? P->SpeedMultiplier : 1.f) * (bEnraged && Data ? Data->TwinEnrageSpeed : 1.f);
}

float UAegisBossComponent::GetDamageMultiplier() const
{
	const FAegisBossPhase* P = CurrentPhase();
	return (P ? P->DamageMultiplier : 1.f) * (bEnraged ? 1.25f : 1.f);
}

int32 UAegisBossComponent::GetAttackCount(EAegisBossAttackType Type) const
{
	const int32* N = Done.Find((uint8)Type);
	return N ? *N : 0;
}

void UAegisBossComponent::LinkTwin(AAegisEnemyBase* Other) { Twin = Other; }

// ---------------------------------------------------------------- phases

void UAegisBossComponent::EnterPhase(int32 NewPhase)
{
	Phase = NewPhase;
	const FAegisBossPhase* P = CurrentPhase();
	if (!P) { return; }
	TransitionEnd = Time + (NewPhase > 0 ? P->TransitionSeconds : 0.f);
	NextAttack = FMath::Max(NextAttack, TransitionEnd + P->AttackInterval);
	bAttacking = false;
	bChargeActive = false;
	if (AAegisEnemyBase* O = Owner())
	{
		if (NewPhase > 0) { O->CancelAttack(); O->CancelChain(); }
	}
	if (P->AddsOnStart > 0) { SpawnAdds(P->AddClass, P->AddsOnStart); }
	if (NewPhase > 0)
	{
		if (UAegisSaveSubsystem* Save = UAegisSaveSubsystem::Get(this))
		{
			Save->ActivateBossPhaseCheckpoint(GetOwner()->GetFName(), NewPhase, Cast<AAegisPlayerCharacter>(GetPlayer()));
		}
		if (P->bKillsEmre)
		{
			for (TActorIterator<AAegisCompanion> It(GetWorld()); It; ++It) { It->ScriptedDeath(); break; }
		}
	}
	UE_LOG(LogAegisGameplay, Log, TEXT("Boss %s enters phase %d"), *GetNameSafe(GetOwner()), NewPhase + 1);
	OnPhaseChanged.Broadcast(NewPhase);
}

void UAegisBossComponent::UpdatePhase()
{
	if (!Data || Data->Phases.IsEmpty()) { return; }
	const float F = GetHealthFraction();
	int32 Want = 0;
	for (int32 i = 0; i < Data->Phases.Num(); ++i)
	{
		if (F <= Data->Phases[i].StartFraction + KINDA_SMALL_NUMBER) { Want = i; }
	}
	if (Phase < 0) { EnterPhase(0); return; }
	if (Want > Phase) { EnterPhase(Phase + 1); }   // never skip a phase: a huge hit still plays each beat
}

// ---------------------------------------------------------------- attacks

void UAegisBossComponent::SpawnShell(const FVector& Where, float Delay, float Radius, float Damage, const FLinearColor& Color, bool bLeavesFire) const
{
	AAegisEnemyBase* O = Owner();
	if (!O) { return; }
	FHitResult Ground;
	FVector At = Where;
	if (GetWorld()->LineTraceSingleByChannel(Ground, Where + FVector(0, 0, 300), Where - FVector(0, 0, 900), ECC_Visibility)) { At = Ground.ImpactPoint; }
	if (AAegisMortarShell* Shell = GetWorld()->SpawnActor<AAegisMortarShell>(AAegisMortarShell::StaticClass(), At, FRotator::ZeroRotator))
	{
		Shell->Init(O, At, Delay, Radius, Damage * GetDamageMultiplier(), O->GetEnemyData()->RangedDamageType, Color, bLeavesFire);
	}
}

int32 UAegisBossComponent::CountAddsAlive() const
{
	int32 N = 0;
	for (const TWeakObjectPtr<AAegisEnemyBase>& A : Adds) { if (A.IsValid() && !A->IsDead()) { ++N; } }
	return N;
}

void UAegisBossComponent::SpawnAdds(TSubclassOf<AAegisEnemyBase> Class, int32 Count)
{
	AAegisEnemyBase* O = Owner();
	if (!O || !Class || !Data) { return; }
	UNavigationSystemV1* Nav = FNavigationSystem::GetCurrent<UNavigationSystemV1>(GetWorld());
	for (int32 i = 0; i < Count && CountAddsAlive() < Data->MaxAdds; ++i)
	{
		FVector At = O->GetActorLocation() + FVector(FMath::FRandRange(350.f, 700.f), 0, 0).RotateAngleAxis(FMath::FRandRange(0.f, 360.f), FVector::UpVector);
		FNavLocation L;
		if (Nav && Nav->ProjectPointToNavigation(At, L, FVector(200, 200, 400))) { At = L.Location + FVector(0, 0, 100); }
		FActorSpawnParameters Params;
		Params.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AdjustIfPossibleButAlwaysSpawn;
		if (AAegisEnemyBase* E = GetWorld()->SpawnActor<AAegisEnemyBase>(Class, At, FRotator::ZeroRotator, Params))
		{
			Adds.Add(E);
			if (AActor* P = GetPlayer()) { E->Alert(P); }
		}
	}
}

void UAegisBossComponent::BeginAttack(const FAegisBossAttack& A)
{
	AAegisEnemyBase* O = Owner();
	if (!O) { return; }
	Current = A;
	bAttacking = true;
	AttackStrikeAt = Time + A.Telegraph;
	AttackEnd = AttackStrikeAt + 0.5;
	NextReady.Add((uint8)A.Type, Time + A.Cooldown);
	if (A.Type == EAegisBossAttackType::Hook)
	{
		// The enemy's own chain does the wind-up, pull and elbow (DA_Enemy chain values).
		if (!O->CanStartChain() || !GetPlayer() || !O->StartChain(GetPlayer())) { bAttacking = false; NextReady.Remove((uint8)A.Type); return; }
		bWatchHook = true;
		AttackStrikeAt = 0.0; AttackEnd = Time + 0.1;
	}
	else
	{
		PlayBossMontage(O, A.WindupMontage, A.Telegraph);
	}
	if (A.Type == EAegisBossAttackType::MortarRain || A.Type == EAegisBossAttackType::FuelThrow)
	{
		// The red circles appear at once and the telegraph is their flight time.
		AttackStrikeAt = Time;
		ExecuteAttack();
		AttackEnd = Time + 0.6;
	}
	++Done.FindOrAdd((uint8)A.Type);
	++AttacksDone;
}

void UAegisBossComponent::ExecuteAttack()
{
	AAegisEnemyBase* O = Owner();
	AActor* P = GetPlayer();
	if (!O || !P) { return; }
	if (Current.Type != EAegisBossAttackType::Hook)
	{
		PlayBossMontage(O, Current.StrikeMontage, 0.f);
	}
	switch (Current.Type)
	{
	case EAegisBossAttackType::ShotgunBurst:
		ShotsLeft = FMath::Max(1, Current.Count);
		NextShot = Time;
		break;
	case EAegisBossAttackType::Charge:
		ChargeDir = (P->GetActorLocation() - O->GetActorLocation()).GetSafeNormal2D();
		ChargeEnd = Time + FMath::Max(0.3f, Current.Range / FMath::Max(1.f, Current.Speed));
		bChargeActive = true;
		bChargeHit = false;
		O->CancelAttack();
		break;
	case EAegisBossAttackType::MortarRain:
	{
		const float Flight = FMath::Max(0.4f, Current.Telegraph);
		for (int32 i = 0; i < Current.Count; ++i)
		{
			const FVector Off = i == 0 ? FVector::ZeroVector : FVector(FMath::FRandRange(0.f, Current.Range), 0, 0).RotateAngleAxis(FMath::FRandRange(0.f, 360.f), FVector::UpVector);
			SpawnShell(P->GetActorLocation() + P->GetVelocity() * Flight * 0.5f + Off, Flight + 0.12f * i, Current.Radius, Current.Damage, Current.Color);
		}
		break;
	}
	case EAegisBossAttackType::FuelThrow:
		SpawnShell(P->GetActorLocation(), FMath::Max(0.6f, Current.Telegraph), Current.Radius, Current.Damage, FLinearColor(1.f, 0.45f, 0.05f, 1.f), true);   // fuel keeps burning
		break;
	case EAegisBossAttackType::GroundSlam:
		SpawnShell(O->GetActorLocation(), Current.Telegraph, Current.Radius, Current.Damage, Current.Color);
		break;
	case EAegisBossAttackType::SummonAdds:
		SpawnAdds(Current.AddClass, Current.Count);
		break;
	case EAegisBossAttackType::Teleport:
	{
		UNavigationSystemV1* Nav = FNavigationSystem::GetCurrent<UNavigationSystemV1>(GetWorld());
		for (int32 i = 0; i < 12 && Nav; ++i)
		{
			const FVector C = P->GetActorLocation() + FVector(FMath::FRandRange(Current.Radius * 0.5f, Current.Radius), 0, 0).RotateAngleAxis(FMath::FRandRange(0.f, 360.f), FVector::UpVector);
			FNavLocation L;
			if (Nav->ProjectPointToNavigation(C, L, FVector(150, 150, 300)))
			{
				O->TeleportTo(L.Location + FVector(0, 0, O->GetCapsuleComponent()->GetScaledCapsuleHalfHeight()), (P->GetActorLocation() - L.Location).Rotation());
				break;
			}
		}
		break;
	}
	default: break;
	}
	if (Current.WeakWindow > 0.f && Current.Type != EAegisBossAttackType::Hook && Current.Type != EAegisBossAttackType::Charge)
	{
		WeakEnd = Time + Current.WeakWindow;
	}
}

void UAegisBossComponent::UpdateAttacks()
{
	AAegisEnemyBase* O = Owner();
	AActor* P = GetPlayer();
	const FAegisBossPhase* Ph = CurrentPhase();
	if (!O || !P || !Ph || O->IsDead() || O->IsBuried() || IsInTransition()) { return; }

	// Hook: when the chain is over the back tank is open.
	// (also after the boss's own chain AI throws: the hook is the opening either way)
	const bool bChainingNow = O->IsChaining();
	if (bWatchHook && !bChainingNow && !bPrevChaining) { bWatchHook = false; }
	if (bPrevChaining && !bChainingNow)
	{
		bWatchHook = false;
		for (const FAegisBossAttack& A : Ph->Attacks)
		{
			if (A.Type == EAegisBossAttackType::Hook && A.WeakWindow > 0.f) { WeakEnd = Time + A.WeakWindow; ++Done.FindOrAdd((uint8)EAegisBossAttackType::Hook); break; }
		}
	}
	bPrevChaining = bChainingNow;

	// Shot volley in progress.
	if (ShotsLeft > 0 && Time >= NextShot)
	{
		--ShotsLeft;
		NextShot = Time + 0.16;
		const FVector From = O->GetMuzzleLocationPublic();
		const float D = FVector::Dist(From, P->GetActorLocation());
		FCollisionQueryParams Q(SCENE_QUERY_STAT(BossShot), false, O);
		FHitResult Hit;
		const bool bBlocked = GetWorld()->LineTraceSingleByChannel(Hit, From, P->GetActorLocation(), ECC_Visibility, Q) && Hit.GetActor() != P;
		if (D <= Current.Range && !bBlocked)
		{
			const float Fall = 1.f - 0.65f * FMath::Clamp(D / FMath::Max(1.f, Current.Range), 0.f, 1.f);   // deadly up close
			UAegisDamageLibrary::ApplyDamage(O, P, Current.Damage * Fall * GetDamageMultiplier(), O->GetEnemyData()->RangedDamageType);
		}
	}

	// Charge in progress.
	if (bChargeActive)
	{
		O->GetCharacterMovement()->Velocity = ChargeDir * Current.Speed;
		O->SetActorRotation(ChargeDir.Rotation());
		if (!bChargeHit && FVector::Dist2D(O->GetActorLocation(), P->GetActorLocation()) < O->GetCapsuleComponent()->GetScaledCapsuleRadius() + 110.f)
		{
			bChargeHit = true;
			UAegisDamageLibrary::ApplyDamage(O, P, Current.Damage * GetDamageMultiplier(), O->GetEnemyData()->MeleeDamageType);
		}
		const bool bStopped = Time > ChargeEnd - 0.05 ? false : (O->GetVelocity().Size2D() < Current.Speed * 0.25f && Time > AttackStrikeAt + 0.15);   // ran into a wall
		if (Time >= ChargeEnd || bStopped)
		{
			bChargeActive = false;
			O->GetCharacterMovement()->StopMovementImmediately();
			// Dazed and open afterwards (GDD: the cockpit glass is the weak point).
			WeakEnd = Time + FMath::Max(Current.WeakWindow, 0.1f);
			AttackEnd = WeakEnd;
			bAttacking = true;
		}
		return;
	}

	if (bAttacking)
	{
		if (Time >= AttackStrikeAt && AttackStrikeAt > 0.0)
		{
			AttackStrikeAt = 0.0;
			ExecuteAttack();
		}
		if (Time >= AttackEnd && ShotsLeft <= 0) { bAttacking = false; NextAttack = Time + Ph->AttackInterval; }
		return;
	}

	if (!bEngaged || Time < NextAttack || O->IsStaggered() || O->IsAttacking() || O->IsChaining()) { return; }
	TArray<const FAegisBossAttack*> Ready;
	const double Dist = FVector::Dist2D(O->GetActorLocation(), P->GetActorLocation());
	for (const FAegisBossAttack& A : Ph->Attacks)
	{
		if (const double* R = NextReady.Find((uint8)A.Type)) { if (Time < *R) { continue; } }
		if (A.Type == EAegisBossAttackType::SummonAdds && CountAddsAlive() >= Data->MaxAdds) { continue; }
		if (A.Type == EAegisBossAttackType::ShotgunBurst && Dist > A.Range) { continue; }
		if (A.Type == EAegisBossAttackType::Charge && (Dist < 500.0 || Dist > A.Range + 600.0)) { continue; }
		if (A.Type == EAegisBossAttackType::Hook && !O->CanStartChain()) { continue; }
		Ready.Add(&A);
	}
	if (Ready.IsEmpty()) { NextAttack = Time + 0.4; return; }
	BeginAttack(*Ready[FMath::RandRange(0, Ready.Num() - 1)]);
}

bool UAegisBossComponent::ForceAttack(EAegisBossAttackType Type)
{
	const FAegisBossPhase* Ph = CurrentPhase();
	if (!Ph) { return false; }
	for (const FAegisBossAttack& A : Ph->Attacks)
	{
		if (A.Type == Type) { NextReady.Remove((uint8)Type); bAttacking = false; ShotsLeft = 0; BeginAttack(A); return true; }
	}
	return false;
}

// ---------------------------------------------------------------- speed, twin, end

void UAegisBossComponent::UpdateRun()
{
	AAegisEnemyBase* O = Owner();
	if (!O || O->IsDead() || !bEngaged || bChargeActive) { return; }
	UCharacterMovementComponent* M = O->GetCharacterMovement();
	const bool bDazed = IsWeakWindowOpen() && Current.Type == EAegisBossAttackType::Charge && bAttacking;
	M->MaxWalkSpeed = bDazed || IsInTransition() ? 0.f : BaseRunSpeed * GetSpeedMultiplier();
}

void UAegisBossComponent::UpdateTwin()
{
	AAegisEnemyBase* O = Owner();
	AAegisEnemyBase* T = Twin.Get();
	if (!Data || !Data->bTwin || !O || !T) { return; }
	UAegisBossComponent* TB = T->FindComponentByClass<UAegisBossComponent>();
	if (O->IsDead() && !T->IsDead())
	{
		// Mine fell first: the survivor has the window; its component runs the clock (below).
		return;
	}
	if (T->IsDead() && !O->IsDead())
	{
		if (TwinDeadSince < 0.0)
		{
			TwinDeadSince = Time;
			bEnraged = true;                         // the survivor is furious: speed +40 %
			T->SetRevivePending(true, Data->TwinReviveWindow + 2.f);
		}
		if (!T->WasRevived() && Time - TwinDeadSince >= Data->TwinReviveWindow)
		{
			T->Revive(Data->TwinReviveHealth);
			TwinDeadSince = -1.0;
			bEnraged = false;
			if (TB) { TB->bEnraged = false; }
		}
	}
	else if (T->IsDead() && O->IsDead())
	{
		T->SetRevivePending(false, 0.f);
		T->SetLifeSpan(8.f);
	}
	else if (TwinDeadSince >= 0.0 && !T->IsDead())
	{
		TwinDeadSince = -1.0;
	}
}

void UAegisBossComponent::UpdateEnd()
{
	AAegisEnemyBase* O = Owner();
	if (bEndHandled || !O || !O->IsDead() || !Data) { return; }
	if (Data->bTwin)
	{
		AAegisEnemyBase* T = Twin.Get();
		if (T && !T->IsDead()) { return; }          // the bond: this one may rise again
		if (T && T->IsRevivePending() && !T->WasRevived()) { return; }
	}
	bEndHandled = true;
	bDefeated = true;
	if (Data->bEndsOverdrive)
	{
		if (AAegisPlayerCharacter* Pl = Cast<AAegisPlayerCharacter>(GetPlayer())) { Pl->EndOverdrive(); }
	}
	OnDefeated.Broadcast();
	UE_LOG(LogAegisGameplay, Log, TEXT("Boss %s defeated"), *GetNameSafe(GetOwner()));
}

void UAegisBossComponent::TickComponent(float DeltaTime, ELevelTick TickType, FActorComponentTickFunction* ThisTickFunction)
{
	Super::TickComponent(DeltaTime, TickType, ThisTickFunction);
	Time += DeltaTime;
	AAegisEnemyBase* O = Owner();
	if (!O || !Data) { return; }
	if (!bEngaged && !O->IsDead() && Data->EngageRadius > 0.f)
	{
		if (const AActor* P = GetPlayer())
		{
			if (FVector::Dist(P->GetActorLocation(), O->GetActorLocation()) <= Data->EngageRadius) { O->Alert(const_cast<AActor*>(P)); }
		}
	}
	if (!bEngaged && !O->IsDead())
	{
		const bool bCombat = O->GetDetection() && O->GetDetection()->GetAlarmState() == EAegisAlarmState::Combat;
		if (bCombat || O->GetAlertTarget())
		{
			bEngaged = true;
			EngageTime = Time;
			UpdatePhase();
			if (Phase >= 0) { TransitionEnd = Time + 0.0; }
			NextAttack = Time + (CurrentPhase() ? CurrentPhase()->AttackInterval : 2.5f);
			OnEngaged.Broadcast();
		}
	}
	if (bEngaged && !O->IsDead()) { UpdatePhase(); UpdateAttacks(); UpdateRun(); }
	UpdateTwin();
	UpdateEnd();
}
