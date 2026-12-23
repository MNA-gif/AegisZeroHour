// GDD §8 Boss summary table · UAegisBossComponent (see header)

#include "Enemies/AegisBossComponent.h"
#include "Enemies/AegisBossIntro.h"
#include "Animation/AegisLocomotionAnim.h"
#include "Bosses/AegisBossMove.h"
#include "Components/SkeletalMeshComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Combat/AegisPlayerFreezeComponent.h"
#include "Data/AegisWeaponData.h"
#include "Enemies/AegisBossDeath.h"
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
#include "HAL/IConsoleManager.h"
#include "Bosses/AegisBossRig.h"
#include "AIController.h"
#include "BrainComponent.h"
#include "Animation/AnimInstance.h"
#include "Animation/AnimMontage.h"
#include "Components/SkeletalMeshComponent.h"

static TArray<TWeakObjectPtr<UAegisBossComponent>> GActiveBosses;

static TAutoConsoleVariable<int32> CVarAegisBossIntro(
	TEXT("aegis.Boss.Intro"), 1, TEXT("Boss intro scene when a boss fight starts (GDD 18.2). 0 = off (tests)."), ECVF_Cheat);

static TAutoConsoleVariable<int32> CVarAegisBossDeath(
	TEXT("aegis.Boss.DeathScene"), 1, TEXT("Boss death scene with the last words (GDD 7.1). 0 = the boss just dies (tests)."), ECVF_Cheat);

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

AAegisBossMove* UAegisBossComponent::GetMove() const { return Move.IsValid() && Move->IsBusy() ? Move.Get() : nullptr; }
AAegisBossRig* UAegisBossComponent::GetRig() const { return Rig.Get(); }

void UAegisBossComponent::EnsureRig()
{
	AAegisEnemyBase* O = Owner();
	if (Rig.IsValid() || !Data || !Data->RigClass || !O || O->IsDead() || !O->GetMesh() || !O->GetMesh()->GetSkeletalMeshAsset() || !O->GetMesh()->GetAnimInstance()) { return; }
	FActorSpawnParameters Params;
	Params.Owner = O;
	Params.ObjectFlags |= RF_Transient;
	Params.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
	Rig = GetWorld()->SpawnActor<AAegisBossRig>(Data->RigClass, FVector::ZeroVector, FRotator::ZeroRotator, Params);
	if (Rig.IsValid()) { Rig->Init(this, Data->RigData); }
}

void UAegisBossComponent::SetOnStage(bool bOn)
{
	bOnStage = bOn;
	if (AAegisEnemyBase* O = Owner()) { O->SetCinematicHold(bOn); }
}

void UAegisBossComponent::StageCue(FName Name, float Seconds)
{
	EnsureRig();
	if (Rig.IsValid()) { Rig->Cue(Name, Seconds); }
	else { CueWaits = Name; }
}

AAegisBossMove* UAegisBossComponent::GetLastMove() const { return Move.Get(); }
void UAegisBossComponent::AbortMove() { if (GetMove()) { Move->Abort(); } }

void UAegisBossComponent::Inherit()
{
	AAegisEnemyBase* T = Twin.Get();
	const UAegisBossComponent* TB = T ? T->FindComponentByClass<UAegisBossComponent>() : nullptr;
	if (bInherited || !TB || !TB->Data) { return; }
	bInherited = true;
	// His own weapon stays in his hand, the other one goes into the free hand.
	const FName Free = Data && Data->HandBone == TEXT("hand_r") ? TEXT("hand_l") : TEXT("hand_r");
	SecondWeapon = Carry(TB->Data, Free);
	if (TB->HandWeapon) { TB->HandWeapon->SetVisibility(false); }
	UE_LOG(LogAegisGameplay, Log, TEXT("Boss %s takes over the weapon of %s"), *GetNameSafe(GetOwner()), *GetNameSafe(T));
}

UStaticMeshComponent* UAegisBossComponent::Carry(const UAegisBossData* From, FName Bone)
{
	AAegisEnemyBase* O = Owner();
	if (!From || !From->HandWeapon || !O || !O->GetMesh()) { return nullptr; }
	UStaticMeshComponent* C = NewObject<UStaticMeshComponent>(O);
	C->SetMobility(EComponentMobility::Movable);
	C->SetStaticMesh(From->HandWeapon);
	C->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	C->SetCanEverAffectNavigation(false);
	C->SetupAttachment(O->GetMesh(), Bone);
	C->RegisterComponent();
	// The offset is written for the bone it was made for; the other hand has its thumb on the other side of x.
	FTransform X = From->HandOffset;
	if (Bone != From->HandBone)
	{
		auto Flip = [](FVector V) { V.X = -V.X; return V; };
		X.SetLocation(Flip(X.GetLocation()));
		X.SetRotation(FRotationMatrix::MakeFromXZ(Flip(X.GetRotation().GetAxisX()), Flip(X.GetRotation().GetAxisZ())).ToQuat());
	}
	const float S = FMath::Max(0.01f, (float)O->GetMesh()->GetComponentScale().X);
	X.SetLocation(X.GetLocation() / S);
	X.SetScale3D(X.GetScale3D() / S);
	C->SetRelativeTransform(X);
	return C;
}

/** The head follows the player; a boss without this animation is not touched. */
void UAegisBossComponent::UpdateBody()
{
	AAegisEnemyBase* O = Owner();
	const APawn* P = Cast<APawn>(GetPlayer());
	UAegisLocomotionAnim* A = O && O->GetMesh() ? Cast<UAegisLocomotionAnim>(O->GetMesh()->GetAnimInstance()) : nullptr;
	if (!A) { return; }
	const bool bFight = bEngaged && !O->IsDead() && !bDying && P != nullptr;
	A->SetLook(bFight, P ? P->GetPawnViewLocation() : FVector::ZeroVector);
	if (P) { A->SetHandTarget(P->GetActorLocation() + FVector(0, 0, 30)); }
	// His own chain (GDD 21.8): arm back, throw, haul the catch in.
	const EAegisChainPhase Chain = O->GetChainPhase();
	if (Chain != ShownChain)
	{
		if (Chain == EAegisChainPhase::Windup) { A->PlayMove(TEXT("Hook"), 0.f); }
		else if (Chain == EAegisChainPhase::Pull) { A->PlayMove(TEXT("Pull"), 0.f); }
		else if (Chain == EAegisChainPhase::None) { A->StopMove(TEXT("Hook")); }
		ShownChain = Chain;
	}
	if (!Data->Gun) { return; }
	if (!GunMesh && Data->Gun->GetWorldMesh() && !O->IsDead())
	{
		GunMesh = NewObject<UStaticMeshComponent>(O);
		GunMesh->SetMobility(EComponentMobility::Movable);
		GunMesh->SetStaticMesh(Data->Gun->GetWorldMesh());
		GunMesh->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		GunMesh->SetCanEverAffectNavigation(false);
		GunMesh->SetupAttachment(O->GetMesh(), TEXT("hand_r"));
		GunMesh->RegisterComponent();
		GunMesh->SetRelativeTransform(A->SetWeapon(Data->Gun));
	}
	const bool bAim = bFight && !GetMove() && !IsStalled() && !O->IsStaggered() && !O->IsChaining() && (bAttacking || FVector::Dist(P->GetActorLocation(), O->GetActorLocation()) < 1700.f);
	A->SetAim(bAim, P ? P->GetActorLocation() + FVector(0, 0, 25) : FVector::ZeroVector);
}

bool UAegisBossComponent::GetGunMuzzle(FVector& Out) const
{
	if (!GunMesh || !Data || !Data->Gun) { return false; }
	Out = GunMesh->GetComponentTransform().TransformPosition(Data->Gun->MuzzleOffset);
	return true;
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
	if (bDying || bOnStage || IsInTransition()) { return 0.f; }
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
	if (NewPhase > 0) { AbortMove(); }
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
	if (A.MoveClass)
	{
		O->CancelAttack();
		AbortMove();
		FActorSpawnParameters Params;
		Params.Owner = O;
		Params.ObjectFlags |= RF_Transient;
		Params.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
		Move = GetWorld()->SpawnActor<AAegisBossMove>(A.MoveClass, O->GetActorLocation(), FRotator::ZeroRotator, Params);
		if (Move.IsValid()) { Move->Init(this, A); }
		AttackStrikeAt = 0.0; AttackEnd = Time + 0.1;
		++Done.FindOrAdd((uint8)A.Type);
		++AttacksDone;
		return;
	}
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
		if (!A.WindupMontage && !A.BodyMove.IsNone())
		{
			if (UAegisLocomotionAnim* An = Cast<UAegisLocomotionAnim>(O->GetMesh()->GetAnimInstance())) { An->PlayMove(A.BodyMove, A.Telegraph * 1.6f); }   // keyed so that the blow falls at 1.0 of 1.6
		}
	}
	if (A.Type == EAegisBossAttackType::MortarRain || A.Type == EAegisBossAttackType::FuelThrow)
	{
		// The red circles appear at once and the telegraph is their flight time.
		ExecuteAttack();
		AttackStrikeAt = 0.0;   // done: the tick must not strike a second time (it doubled every circle and its damage)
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
	if (UAegisPlayerFreezeComponent::HoldsFire(GetWorld()) && !bChargeActive)   // GDD 21.8: nobody attacks a frozen player
	{
		ShotsLeft = 0;
		if (!GetMove()) { bAttacking = false; NextAttack = FMath::Max(NextAttack, Time + 0.6); return; }
	}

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
		if (UAegisLocomotionAnim* An = Cast<UAegisLocomotionAnim>(O->GetMesh()->GetAnimInstance())) { An->AddKick(1.3f); }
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
		if (GetMove()) { return; }          // the signature attack says when it is over
		if (Time >= AttackStrikeAt && AttackStrikeAt > 0.0)
		{
			AttackStrikeAt = 0.0;
			ExecuteAttack();
		}
		if (Time >= AttackEnd && ShotsLeft <= 0) { bAttacking = false; NextAttack = Time + Ph->AttackInterval; }
		return;
	}

	if (!bEngaged || Time < NextAttack || IsStalled() || O->IsStaggered() || O->IsAttacking() || O->IsChaining()) { return; }
	TArray<const FAegisBossAttack*> Ready;
	const double Dist = FVector::Dist2D(O->GetActorLocation(), P->GetActorLocation());
	TArray<const FAegisBossAttack*, TInlineAllocator<12>> All;
	for (const FAegisBossAttack& A : Ph->Attacks) { All.Add(&A); }
	if (bInherited && Twin.IsValid())
	{
		// GDD 21.8: the survivor fights with both weapons. What needs two of them is gone.
		const UAegisBossComponent* TB = Twin->FindComponentByClass<UAegisBossComponent>();
		if (TB && TB->Data && TB->Data->Phases.Num()) { for (const FAegisBossAttack& A : TB->Data->Phases[FMath::Clamp(Phase, 0, TB->Data->Phases.Num() - 1)].Attacks) { All.Add(&A); } }
	}
	for (const FAegisBossAttack* Each : All)
	{
		const FAegisBossAttack& A = *Each;
		if (A.Type == EAegisBossAttackType::TwinChain && (!Twin.IsValid() || Twin->IsDead())) { continue; }
		if (A.MoveClass && A.Range > 0.f && Dist > A.Range) { continue; }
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
	auto Try = [&](const FAegisBossPhase* Ph)
	{
		for (int32 i = 0; Ph && i < Ph->Attacks.Num(); ++i)
		{
			if (Ph->Attacks[i].Type == Type) { NextReady.Remove((uint8)Type); bAttacking = false; ShotsLeft = 0; AbortMove(); if (Owner()) { Owner()->CancelAttack(); Owner()->ClearChainCooldown(); } BeginAttack(Ph->Attacks[i]); return true; }
		}
		return false;
	};
	if (Try(CurrentPhase())) { return true; }
	const UAegisBossComponent* TB = bInherited && Twin.IsValid() ? Twin->FindComponentByClass<UAegisBossComponent>() : nullptr;
	return TB && TB->Data && TB->Data->Phases.Num() && Try(&TB->Data->Phases[FMath::Clamp(Phase, 0, TB->Data->Phases.Num() - 1)]);
}

// ---------------------------------------------------------------- speed, twin, end

void UAegisBossComponent::UpdateRun()
{
	AAegisEnemyBase* O = Owner();
	if (!O || O->IsDead() || !bEngaged || bChargeActive) { return; }
	UCharacterMovementComponent* M = O->GetCharacterMovement();
	const bool bDazed = IsWeakWindowOpen() && Current.Type == EAegisBossAttackType::Charge && bAttacking;
	M->MaxWalkSpeed = bDazed || IsStalled() || IsInTransition() || (GetMove() && Move->HoldsBoss()) || O->IsChaining() || (bAttacking && !Current.BodyMove.IsNone()) ? 0.f : BaseRunSpeed * GetSpeedMultiplier();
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
			if (Data->TakeOver.MoveClass && !bInherited) { bAttacking = false; ShotsLeft = 0; BeginAttack(Data->TakeOver); }
			if (Data->TwinReviveWindow > 0.f) { T->SetRevivePending(true, Data->TwinReviveWindow + 2.f); }
		}
		if (Data->TwinReviveWindow > 0.f && !T->WasRevived() && Time - TwinDeadSince >= Data->TwinReviveWindow)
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

bool UAegisBossComponent::BeginDying(AActor* Killer)
{
	AAegisEnemyBase* O = Owner();
	if (bDying) { return true; }
	if (!O || O->IsDead() || !Data || Data->bTwin || Data->DeathLines.Num() == 0 || CVarAegisBossDeath.GetValueOnGameThread() == 0 || !O->CanFallInExecution(false)) { return false; }
	bDying = true;
	DyingSince = Time;
	DyingKiller = Killer;
	bAttacking = false;
	bChargeActive = false;
	AbortMove();
	O->SetCinematicHold(true);
	return true;
}

void UAegisBossComponent::UpdateDying()
{
	AAegisEnemyBase* O = Owner();
	if (DeathScene.IsValid()) { return; }
	const double Waited = Time - DyingSince;
	// On his feet first: a charge can end in the air or in the sea.
	if (!O->GetCharacterMovement()->IsMovingOnGround() && Waited > 1.5 && Waited < 1.5 + 0.1) { ReturnToSafeGround(); }
	if (O->GetCharacterMovement()->IsMovingOnGround() && AAegisBossIntro::CanBegin(this)) { DeathScene = AAegisBossDeath::Begin(this); }
	if (!DeathScene.IsValid() && Waited > Data->DeathStartTimeout)
	{
		O->FinishDying(DyingKiller.Get(), FVector::ZeroVector);
	}
}

void UAegisBossComponent::FinishIntro()
{
	bInIntro = false;
	NextAttack = Time + 1.0;   // no waiting around: he comes at the player
}

bool UAegisBossComponent::ReturnToSafeGround()
{
	AAegisEnemyBase* O = Owner();
	if (!O || O->IsDead()) { return false; }
	FVector To = LastSafe;
	FNavLocation L;
	UNavigationSystemV1* Nav = FNavigationSystem::GetCurrent<UNavigationSystemV1>(GetWorld());
	if (!bHasSafe)
	{
		if (!Nav || !Nav->ProjectPointToNavigation(O->GetActorLocation(), L, FVector(1500, 1500, 1500))) { return false; }
		To = L.Location + FVector(0, 0, O->GetCapsuleComponent()->GetScaledCapsuleHalfHeight());
	}
	bChargeActive = false;
	O->CancelAttack();
	O->GetCharacterMovement()->StopMovementImmediately();
	O->SetActorLocation(To + FVector(0, 0, 5.f), false, nullptr, ETeleportType::TeleportPhysics);
	OffNavSince = -1.0;
	UE_LOG(LogAegisGameplay, Log, TEXT("Boss %s put back on safe ground %s"), *O->GetName(), *To.ToCompactString());
	return true;
}

void UAegisBossComponent::UpdateSafety()
{
	AAegisEnemyBase* O = Owner();
	if (!O || O->IsDead() || Time < NextSafety) { return; }
	NextSafety = Time + 0.2;
	UNavigationSystemV1* Nav = FNavigationSystem::GetCurrent<UNavigationSystemV1>(GetWorld());
	if (!Nav) { return; }
	const FVector At = O->GetActorLocation();
	const float Half = O->GetCapsuleComponent()->GetScaledCapsuleHalfHeight();
	FNavLocation L;
	if (O->GetCharacterMovement()->IsMovingOnGround() && Nav->ProjectPointToNavigation(At - FVector(0, 0, Half), L, FVector(40, 40, 60)))
	{
		LastSafe = At;
		bHasSafe = true;
		OffNavSince = -1.0;
		return;
	}
	// Lower than any place it can walk back from, for a while: it fell off the arena.
	if (!bHasSafe || At.Z > LastSafe.Z - 150.f) { OffNavSince = -1.0; return; }
	if (OffNavSince < 0.0) { OffNavSince = Time; }
	if (Time - OffNavSince > 1.5) { ReturnToSafeGround(); }
}

void UAegisBossComponent::TickComponent(float DeltaTime, ELevelTick TickType, FActorComponentTickFunction* ThisTickFunction)
{
	Super::TickComponent(DeltaTime, TickType, ThisTickFunction);
	Time += DeltaTime;
	AAegisEnemyBase* O = Owner();
	if (!O || !Data) { return; }
	UpdateBody();
	if (!HandWeapon && Data->HandWeapon && !O->IsDead() && O->GetMesh() && O->GetMesh()->GetSkeletalMeshAsset()) { HandWeapon = Carry(Data, Data->HandBone); }
	EnsureRig();
	if (O->IsDead()) { AbortMove(); }
	if (!CueWaits.IsNone() && Rig.IsValid()) { Rig->Cue(CueWaits, 0.f); CueWaits = NAME_None; }
	if (bOnStage)
	{
		// His controller may start thinking after the stage was set.
		const AAIController* AI = Cast<AAIController>(O->GetController());
		if (UBrainComponent* Brain = AI ? AI->GetBrainComponent() : nullptr) { if (Brain->IsRunning() && !Brain->IsPaused()) { Brain->PauseLogic(TEXT("Cinematic")); } }
		return;
	}
	if (bDying && !O->IsDead()) { UpdateDying(); return; }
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
			// GDD §18.2: the first look at the boss before the fight (once the player is free to be taken into it).
			if (!bIntroDone && Data->IntroSeconds > 0.f && CVarAegisBossIntro.GetValueOnGameThread() != 0)
			{
				if (AAegisBossIntro::GetActive(this)) { return; }          // a twin's scene is running
				if (!AAegisBossIntro::CanBegin(this)) { UpdateSafety(); return; }
				bIntroDone = true;
				bInIntro = AAegisBossIntro::Begin(this) != nullptr;
			}
			bEngaged = true;
			EngageTime = Time;
			UpdatePhase();
			if (Phase >= 0) { TransitionEnd = Time + 0.0; }
			NextAttack = Time + (CurrentPhase() ? CurrentPhase()->AttackInterval : 2.5f);
			OnEngaged.Broadcast();
		}
	}
	if (bEngaged && !bInIntro && !O->IsDead()) { UpdatePhase(); UpdateAttacks(); UpdateRun(); }
	UpdateSafety();
	UpdateTwin();
	UpdateEnd();
}
