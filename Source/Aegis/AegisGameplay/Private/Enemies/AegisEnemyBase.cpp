// GDD §14.3 AAegisEnemyBase, GDD §5 Enemies, GDD §4.8 Glory Kill stagger, GDD §5.1 ranged attack + Support bond + Glass Cannon laser,
// GDD §5.2 off-screen attack rule, GDD §5.3 Ch1 Elite chain pull

#include "Enemies/AegisEnemyBase.h"
#include "Data/AegisEnemyData.h"
#include "Data/AegisCombatTuning.h"
#include "Data/AegisVitalsTuning.h"
#include "GAS/AegisAttributeSet_Vitals.h"
#include "GAS/AegisDamageLibrary.h"
#include "AegisGameplay.h"
#include "AegisGameplayTags.h"
#include "Combat/AegisCombatEventsSubsystem.h"
#include "AbilitySystemComponent.h"
#include "AbilitySystemGlobals.h"
#include "Components/CapsuleComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Engine/SkeletalMesh.h"
#include "Animation/AnimInstance.h"
#include "Animation/AnimMontage.h"
#include "Engine/StaticMesh.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Materials/MaterialInterface.h"
#include "UObject/ConstructorHelpers.h"
#include "Enemies/AegisGib.h"
#include "Enemies/AegisDetectionComponent.h"
#include "NiagaraComponent.h"
#include "NiagaraFunctionLibrary.h"
#include "NiagaraDataInterfaceArrayFunctionLibrary.h"
#include "HAL/IConsoleManager.h"
#include "GameFramework/Character.h"
#include "EngineUtils.h"
#include "Kismet/GameplayStatics.h"
#include "Components/AudioComponent.h"
#include "GameFramework/PlayerController.h"
#include "Engine/World.h"

// GDD §4.8 / §13: violence level. 1 = full (limbs come off), 0 = reduced. GDD §14.6: every system has a console command.
static TAutoConsoleVariable<int32> CVarAegisGore(TEXT("aegis.Gore"), 1,
	TEXT("Violence level: 1 = full (limbs come off on the killing shot), 0 = reduced (no dismemberment)."));

AAegisEnemyBase::AAegisEnemyBase()
{
	PrimaryActorTick.bCanEverTick = true;

	UCapsuleComponent* Capsule = GetCapsuleComponent();
	Capsule->InitCapsuleSize(40.f, 90.f);
	// Weapon traces (Visibility) hit the meshes, so the head can be told apart from the body.
	Capsule->SetCollisionResponseToChannel(ECC_Visibility, ECR_Ignore);
	Capsule->SetCollisionResponseToChannel(ECC_Camera, ECR_Ignore);

	static ConstructorHelpers::FObjectFinder<UStaticMesh> CylinderMesh(TEXT("/Engine/BasicShapes/Cylinder.Cylinder"));
	static ConstructorHelpers::FObjectFinder<UStaticMesh> SphereMesh(TEXT("/Engine/BasicShapes/Sphere.Sphere"));

	auto SetupHitMesh = [](UStaticMeshComponent* HitMesh)
	{
		HitMesh->SetCollisionEnabled(ECollisionEnabled::QueryOnly);
		HitMesh->SetCollisionResponseToAllChannels(ECR_Ignore);
		HitMesh->SetCollisionResponseToChannel(ECC_Visibility, ECR_Block);
		HitMesh->SetGenerateOverlapEvents(false);
		HitMesh->SetCanEverAffectNavigation(false);
	};

	// Capsule -90..90: body -90..60, head centre 80.
	Body = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Body"));
	Body->SetupAttachment(Capsule);
	Body->SetStaticMesh(CylinderMesh.Object);
	Body->SetRelativeLocation(FVector(0.f, 0.f, -15.f));
	Body->SetRelativeScale3D(FVector(0.7f, 0.7f, 1.5f));
	SetupHitMesh(Body);

	Head = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Head"));
	Head->SetupAttachment(Capsule);
	Head->SetStaticMesh(SphereMesh.Object);
	Head->SetRelativeLocation(FVector(0.f, 0.f, 80.f));
	Head->SetRelativeScale3D(FVector(0.4f));
	Head->ComponentTags.Add(TEXT("Head"));
	SetupHitMesh(Head);

	AbilitySystem = CreateDefaultSubobject<UAbilitySystemComponent>(TEXT("AbilitySystem"));
	Detection = CreateDefaultSubobject<UAegisDetectionComponent>(TEXT("Detection"));
	VitalsSet = CreateDefaultSubobject<UAegisAttributeSet_Vitals>(TEXT("VitalsSet"));

	// The controller's focus (the target) turns the body.
	bUseControllerRotationYaw = true;
	GetCharacterMovement()->bOrientRotationToMovement = false;
	// Path following drives acceleration, so the AnimBP sees IsAccelerating while running (else it stays in Idle).
	GetCharacterMovement()->GetNavMovementProperties()->bUseAccelerationForPaths = true;
	// Enemies walk around each other (a Support walking up behind a waiting Rusher got stuck on it).
	GetCharacterMovement()->bUseRVOAvoidance = true;
	AutoPossessAI = EAutoPossessAI::PlacedInWorldOrSpawned;
}

void AAegisEnemyBase::BeginPlay()
{
	Super::BeginPlay();

	AbilitySystem->InitAbilityActorInfo(this, this);
	InitVitals();

	if (EnemyData)
	{
		// GDD §4.9: walk outside Combat, run in Combat (the alarm state also changes it).
		GetCharacterMovement()->MaxWalkSpeed = (Detection && Detection->GetAlarmState() == EAegisAlarmState::Combat) ? EnemyData->RunSpeed : EnemyData->WalkSpeed;
	}
	else
	{
		UE_LOG(LogAegisGameplay, Warning, TEXT("%s: EnemyData is not set."), *GetName());
	}
	if (!CombatTuning)
	{
		UE_LOG(LogAegisGameplay, Warning, TEXT("%s: CombatTuning is not set, no glory stagger."), *GetName());
	}

	UMaterialInterface* Graybox = EnemyData ? EnemyData->GrayboxMaterial.Get() : nullptr;
	BodyMaterial = Body->CreateDynamicMaterialInstance(0, Graybox);
	HeadMaterial = Head->CreateDynamicMaterialInstance(0, Graybox);
	InitCharacterMesh();
	UpdateLook();
}

void AAegisEnemyBase::EndPlay(const EEndPlayReason::Type EndPlayReason)
{
	ClearBonds();
	if (AAegisEnemyBase* Source = BondSource.Get())
	{
		Source->BondTargets.Remove(this);
	}
	BondSource.Reset();
	Super::EndPlay(EndPlayReason);
}

void AAegisEnemyBase::InitCharacterMesh()
{
	USkeletalMeshComponent* SkelMesh = GetMesh();
	if (!EnemyData || !EnemyData->CharacterMesh || !SkelMesh)
	{
		return;
	}
	bUsesCharacterMesh = true;
	SkelMesh->SetSkeletalMeshAsset(EnemyData->CharacterMesh);
	SkelMesh->SetRelativeLocationAndRotation(EnemyData->MeshOffset, FRotator(0.f, EnemyData->MeshYaw, 0.f));
	// Weapon traces (Visibility) also hit the model's physics bodies, so arms and legs outside the Body volume can be hit
	// and the hit bone is known (dismemberment). Nothing else collides with the model.
	SkelMesh->SetCollisionEnabled(ECollisionEnabled::QueryOnly);
	SkelMesh->SetCollisionObjectType(ECC_Pawn);
	SkelMesh->SetCollisionResponseToAllChannels(ECR_Ignore);
	SkelMesh->SetCollisionResponseToChannel(ECC_Visibility, ECR_Block);
	SkelMesh->VisibilityBasedAnimTickOption = EVisibilityBasedAnimTickOption::AlwaysTickPoseAndRefreshBones;
	if (EnemyData->AnimClass)
	{
		SkelMesh->SetAnimationMode(EAnimationMode::AnimationBlueprint);
		SkelMesh->SetAnimInstanceClass(EnemyData->AnimClass);
	}

	// Gray box parts stay as hit volumes; the head follows the head bone so headshots match the model.
	Body->SetHiddenInGame(true);
	Head->SetHiddenInGame(true);
	if (SkelMesh->DoesSocketExist(EnemyData->HeadBone))
	{
		Head->AttachToComponent(SkelMesh, FAttachmentTransformRules(EAttachmentRule::SnapToTarget, EAttachmentRule::SnapToTarget, EAttachmentRule::KeepWorld, false), EnemyData->HeadBone);
	}
	if (EnemyData->StateOverlayMaterial)
	{
		OverlayMaterial = UMaterialInstanceDynamic::Create(EnemyData->StateOverlayMaterial, this);
	}
}

void AAegisEnemyBase::UpdateActionMontage()
{
	if (!bUsesCharacterMesh || !EnemyData)
	{
		return;
	}
	uint8 Want = 0;
	if (bDead)
	{
		Want = 4;
	}
	else if (IsStaggered() || bGloryStaggered || bBeingExecuted)
	{
		Want = 3;
	}
	else if (AttackPhase == EAegisAttackPhase::Telegraph || ChainPhase == EAegisChainPhase::Windup)
	{
		Want = 1;
	}
	else if (AttackPhase == EAegisAttackPhase::Recovery || ChainPhase != EAegisChainPhase::None)
	{
		Want = 2;
	}
	if (Want == ShownAnimAction)
	{
		return;
	}
	ShownAnimAction = Want;

	UAnimInstance* Anim = GetMesh() ? GetMesh()->GetAnimInstance() : nullptr;
	if (!Anim)
	{
		return;
	}
	UAnimMontage* Montage = nullptr;
	float Rate = 1.f;
	switch (Want)
	{
	case 1:
		Montage = EnemyData->TelegraphMontage;
		if (const float Time = IsChaining() ? EnemyData->ChainWindupTime : EnemyData->AttackTelegraphTime; Montage && Time > KINDA_SMALL_NUMBER)
		{
			Rate = Montage->GetPlayLength() / Time;
		}
		break;
	case 2: Montage = EnemyData->StrikeMontage; break;
	case 3: Montage = EnemyData->StaggerMontage; break;
	case 4: Montage = EnemyData->DeathMontage; break;
	default: break;
	}
	if (Montage)
	{
		Anim->Montage_Play(Montage, Rate);
	}
	else
	{
		Anim->Montage_Stop(0.2f);
	}
}

void AAegisEnemyBase::FitBodyToMesh()
{
	// The body hit volume runs from the feet to just under the head volume, so a crouched pose
	// cannot hide the head inside the body (headshots must hit "Head" first).
	if (!bUsesCharacterMesh || bDead || !EnemyData || !GetMesh() || !GetMesh()->DoesSocketExist(EnemyData->HeadBone))
	{
		return;
	}
	const float HalfHeight = GetCapsuleComponent()->GetScaledCapsuleHalfHeight();
	const FVector HeadLocal = GetActorTransform().InverseTransformPosition(GetMesh()->GetSocketLocation(EnemyData->HeadBone));
	const float HeadRadius = 50.f * Head->GetComponentScale().Z;   // engine sphere: 100 cm across
	const float Top = FMath::Max(HeadLocal.Z - HeadRadius, -HalfHeight + 20.f);
	const float Height = Top + HalfHeight;                          // engine cylinder: 100 cm high
	FVector Scale = Body->GetRelativeScale3D();
	Scale.Z = Height / 100.f;
	Body->SetRelativeLocationAndRotation(FVector(0.f, 0.f, -HalfHeight + Height * 0.5f), FRotator::ZeroRotator);
	Body->SetRelativeScale3D(Scale);
}

const UAegisVitalsTuning* AAegisEnemyBase::GetVitalsTuning() const
{
	return EnemyData ? EnemyData->Vitals.Get() : nullptr;
}

void AAegisEnemyBase::InitVitals()
{
	const UAegisVitalsTuning* Vitals = GetVitalsTuning();
	if (!Vitals)
	{
		UE_LOG(LogAegisGameplay, Warning, TEXT("%s: no vitals tuning in EnemyData."), *GetName());
		return;
	}
	AbilitySystem->SetNumericAttributeBase(UAegisAttributeSet_Vitals::GetMaxHealthAttribute(), Vitals->MaxHealth);
	AbilitySystem->SetNumericAttributeBase(UAegisAttributeSet_Vitals::GetMaxArmorAttribute(), Vitals->MaxArmor);
	AbilitySystem->SetNumericAttributeBase(UAegisAttributeSet_Vitals::GetHealthAttribute(), Vitals->MaxHealth);
	AbilitySystem->SetNumericAttributeBase(UAegisAttributeSet_Vitals::GetArmorAttribute(), Vitals->MaxArmor);
}

float AAegisEnemyBase::GetHealth() const
{
	return AbilitySystem->GetNumericAttribute(UAegisAttributeSet_Vitals::GetHealthAttribute());
}

float AAegisEnemyBase::GetMaxHealth() const
{
	return AbilitySystem->GetNumericAttribute(UAegisAttributeSet_Vitals::GetMaxHealthAttribute());
}

float AAegisEnemyBase::GetArmor() const
{
	return AbilitySystem->GetNumericAttribute(UAegisAttributeSet_Vitals::GetArmorAttribute());
}

void AAegisEnemyBase::HandleDamageResult(const FAegisDamageResult& Result)
{
	if (bDead)
	{
		return;
	}

	OnDamaged.Broadcast(Result);

	if (Result.bKilled)
	{
		Die(Result.Instigator, EAegisKillType::Normal, Result.bHeadshot);
		return;
	}

	// GDD §4.8: below 20 % health (35 % while the player is in Overdrive) -> glory stagger.
	if (!bGloryStaggered && CombatTuning && EnemyData && EnemyData->bCanBeGloryKilled)
	{
		const UAbilitySystemComponent* InstigatorASC = UAbilitySystemGlobals::GetAbilitySystemComponentFromActor(Result.Instigator);
		const bool bOverdrive = InstigatorASC && InstigatorASC->HasMatchingGameplayTag(AegisTags::State_Overdrive_Active);
		const float Threshold = bOverdrive ? CombatTuning->GloryKillHealthThresholdOverdrive : CombatTuning->GloryKillHealthThreshold;
		if (GetHealth() <= Threshold * GetMaxHealth())
		{
			BeginGloryStagger();
		}
	}
}

// ---------------------------------------------------------------- Stagger

bool AAegisEnemyBase::IsStaggered() const
{
	return !bDead && (bGloryStaggered || bBeingExecuted || LocalTime < StaggerEndTime);
}

float AAegisEnemyBase::GetStaggerTimeLeft() const
{
	return IsStaggered() ? FMath::Max(0.f, static_cast<float>(StaggerEndTime - LocalTime)) : 0.f;
}

void AAegisEnemyBase::ApplyStagger(float Duration)
{
	if (bDead || bGloryStaggered || bBeingExecuted || Duration <= 0.f || !EnemyData || !EnemyData->bCanBeStaggered)
	{
		return;
	}
	StaggerEndTime = FMath::Max(StaggerEndTime, LocalTime + Duration);
	CancelAttack();
	GetCharacterMovement()->StopMovementImmediately();
	SetStaggerTag(true);
	OnStaggered.Broadcast(Duration, false);
}

void AAegisEnemyBase::BeginGloryStagger()
{
	bGloryStaggered = true;
	StaggerEndTime = LocalTime + CombatTuning->GloryStaggerWindow;
	CancelAttack();
	GetCharacterMovement()->StopMovementImmediately();
	SetStaggerTag(true);
	UE_LOG(LogAegisGameplay, Log, TEXT("%s glory stagger (%.0f / %.0f health, %.1f s)"), *GetName(), GetHealth(), GetMaxHealth(), CombatTuning->GloryStaggerWindow);
	OnStaggered.Broadcast(CombatTuning->GloryStaggerWindow, true);
}

void AAegisEnemyBase::EndStagger()
{
	if (bGloryStaggered && CombatTuning)
	{
		// GDD §4.8: no glory kill in time -> back on its feet with 25 % health.
		const float Recovered = FMath::Max(GetHealth(), CombatTuning->GloryStaggerRecoverHealth * GetMaxHealth());
		AbilitySystem->SetNumericAttributeBase(UAegisAttributeSet_Vitals::GetHealthAttribute(), Recovered);
		UE_LOG(LogAegisGameplay, Log, TEXT("%s recovered to %.0f health"), *GetName(), Recovered);
	}
	bGloryStaggered = false;
	StaggerEndTime = -1.0;
	SetStaggerTag(false);
	OnStaggerEnded.Broadcast();
}

void AAegisEnemyBase::SetStaggerTag(bool bOn)
{
	AbilitySystem->SetLooseGameplayTagCount(AegisTags::Enemy_State_Staggered, bOn ? 1 : 0);
}

// ---------------------------------------------------------------- Glory Kill

bool AAegisEnemyBase::IsGloryKillable() const
{
	return !bDead && bGloryStaggered && !bBeingExecuted && EnemyData && EnemyData->bCanBeGloryKilled;
}

void AAegisEnemyBase::BeginGloryKill(AActor* Executor)
{
	bBeingExecuted = true;
	CancelAttack();
	GetCharacterMovement()->StopMovementImmediately();
}

void AAegisEnemyBase::FinishGloryKill(AActor* Executor)
{
	Die(Executor, EAegisKillType::GloryKill);
}

bool AAegisEnemyBase::CanBeTakenDown() const
{
	return !bDead && !bBeingExecuted && !bGloryStaggered && !IsStaggered()
		&& (!Detection || Detection->GetAlarmState() != EAegisAlarmState::Combat);
}

void AAegisEnemyBase::FinishStealthTakedown(AActor* Executor)
{
	Die(Executor, EAegisKillType::StealthTakedown);
}

void AAegisEnemyBase::AbortGloryKill()
{
	bBeingExecuted = false;
}

// ---------------------------------------------------------------- Attack

bool AAegisEnemyBase::StartAttack(AActor* Target)
{
	if (bDead || !EnemyData || !Target || IsStaggered() || IsAttacking() || IsChaining())
	{
		return false;
	}
	AttackTarget = Target;
	AttackPhase = EAegisAttackPhase::Telegraph;
	AttackPhaseEndTime = LocalTime + EnemyData->AttackTelegraphTime;
	if (EnemyData->bRangedAttack)
	{
		AimPoint = Target->GetActorLocation() + FVector(0.f, 0.f, EnemyData->AimHeightOffset);
		bAimLocked = false;
		if (EnemyData->TelegraphSound)
		{
			if (TelegraphAudio)
			{
				TelegraphAudio->Stop();
			}
			TelegraphAudio = UGameplayStatics::SpawnSoundAttached(EnemyData->TelegraphSound, GetRootComponent());
		}
		// GDD §5.2: the warning comes before the first off-screen shot, so give it while aiming.
		if (IsOnScreenFor(Target))
		{
			bOffScreenWarned = false;
		}
		else if (!bOffScreenWarned)
		{
			WarnOffScreen();
		}
	}
	OnAttackTelegraph.Broadcast();
	return true;
}

void AAegisEnemyBase::CancelAttack()
{
	AttackPhase = EAegisAttackPhase::None;
	AttackTarget.Reset();
	bAimLocked = false;
	if (TelegraphAudio)
	{
		TelegraphAudio->Stop();
	}
	CancelChain();   // a stagger or death also stops the chain
}

// ---------------------------------------------------------------- Chain pull (GDD §5.3 Ch1 Elite)

bool AAegisEnemyBase::CanStartChain() const
{
	return EnemyData && EnemyData->bChainPull && !bDead && !IsStaggered() && !bGloryStaggered && !bBeingExecuted
		&& !IsAttacking() && !IsChaining() && LocalTime >= ChainReadyTime;
}

float AAegisEnemyBase::GetChainCooldownLeft() const
{
	return FMath::Max(0.f, static_cast<float>(ChainReadyTime - LocalTime));
}

bool AAegisEnemyBase::IsChainLineVisible() const
{
	return ChainLine && ChainLine->IsVisible();
}

bool AAegisEnemyBase::StartChain(AActor* Target)
{
	if (!Target || !CanStartChain())
	{
		return false;
	}
	ChainTarget = Target;
	ChainPhase = EAegisChainPhase::Windup;
	ChainPhaseEndTime = LocalTime + EnemyData->ChainWindupTime;
	ChainAimPoint = Target->GetActorLocation();
	bChainAimLocked = false;
	if (EnemyData->ChainWindupSound)
	{
		if (ChainAudio)
		{
			ChainAudio->Stop();
		}
		ChainAudio = UGameplayStatics::SpawnSoundAttached(EnemyData->ChainWindupSound, GetRootComponent());
	}
	OnChainWindup.Broadcast();
	return true;
}

void AAegisEnemyBase::CancelChain()
{
	if (ChainPhase == EAegisChainPhase::None)
	{
		return;
	}
	const bool bThrown = ChainPhase != EAegisChainPhase::Windup;
	EndChain();
	if (!bThrown)
	{
		ChainReadyTime = LocalTime;   // stopped before the throw: no cooldown
	}
}

void AAegisEnemyBase::EndChain()
{
	ChainPhase = EAegisChainPhase::None;
	ChainTarget.Reset();
	bChainAimLocked = false;
	ChainReadyTime = LocalTime + (EnemyData ? EnemyData->ChainCooldown : 0.f);
	if (ChainAudio)
	{
		ChainAudio->Stop();
	}
}

FVector AAegisEnemyBase::GetChainStart() const
{
	const USkeletalMeshComponent* SkelMesh = GetMesh();
	return (EnemyData && bUsesCharacterMesh && EnemyData->ChainSocket != NAME_None && SkelMesh->DoesSocketExist(EnemyData->ChainSocket))
		? SkelMesh->GetSocketLocation(EnemyData->ChainSocket)
		: Head->GetComponentLocation();
}

void AAegisEnemyBase::UpdateChain(float DeltaSeconds)
{
	if (ChainPhase == EAegisChainPhase::None)
	{
		return;
	}
	AActor* Target = ChainTarget.Get();
	if (!Target || bDead || IsStaggered() || bGloryStaggered || bBeingExecuted)
	{
		CancelChain();
		return;
	}
	const UAegisEnemyData* D = EnemyData;

	if (ChainPhase == EAegisChainPhase::Windup)
	{
		if (LocalTime >= ChainPhaseEndTime - D->ChainAimLockTime)
		{
			bChainAimLocked = true;   // a side step or dash after this makes the chain miss
		}
		if (!bChainAimLocked)
		{
			ChainAimPoint = Target->GetActorLocation();
		}
		SetActorRotation(FRotator(0.f, (ChainAimPoint - GetActorLocation()).Rotation().Yaw, 0.f));
		if (LocalTime < ChainPhaseEndTime)
		{
			return;
		}
		ChainPhase = EAegisChainPhase::Throw;
		ChainHead = GetChainStart();
		ChainDir = (ChainAimPoint - ChainHead).GetSafeNormal();
		ChainTravelled = 0.f;
		++ChainThrows;
		if (ChainAudio)
		{
			ChainAudio->Stop();
		}
		OnChainThrown.Broadcast();
		return;
	}

	ACharacter* TargetCharacter = Cast<ACharacter>(Target);
	if (ChainPhase == EAegisChainPhase::Throw)
	{
		const float Step = FMath::Min(D->ChainSpeed * DeltaSeconds, D->ChainMaxRange - ChainTravelled);
		const FVector From = ChainHead;
		const FVector To = From + ChainDir * Step;
		ChainTravelled += Step;

		// Did the head pass the target's capsule this frame?
		bool bReached = false;
		if (TargetCharacter && TargetCharacter->GetCapsuleComponent())
		{
			const UCapsuleComponent* Capsule = TargetCharacter->GetCapsuleComponent();
			const float HalfLine = FMath::Max(0.f, Capsule->GetScaledCapsuleHalfHeight() - Capsule->GetScaledCapsuleRadius());
			const FVector Centre = Capsule->GetComponentLocation();
			FVector OnChain, OnCapsule;
			FMath::SegmentDistToSegmentSafe(From, To, Centre - FVector(0.f, 0.f, HalfLine), Centre + FVector(0.f, 0.f, HalfLine), OnChain, OnCapsule);
			bReached = FVector::Dist(OnChain, OnCapsule) <= Capsule->GetScaledCapsuleRadius() + D->ChainHitRadius;
		}
		// A wall stops it. Other enemies do not.
		FCollisionQueryParams Params(SCENE_QUERY_STAT(AegisChain), false, this);
		Params.AddIgnoredActor(Target);
		for (TActorIterator<AAegisEnemyBase> It(GetWorld()); It; ++It)
		{
			Params.AddIgnoredActor(*It);
		}
		FHitResult Wall;
		const bool bBlocked = GetWorld()->LineTraceSingleByChannel(Wall, From, To, ECC_Visibility, Params);
		ChainHead = bBlocked ? Wall.ImpactPoint : To;

		if (bReached && !bBlocked)
		{
			// GDD §4.2: the dash i-frame (State.Invulnerable) lets the chain pass.
			const UAbilitySystemComponent* TargetASC = UAbilitySystemGlobals::GetAbilitySystemComponentFromActor(Target);
			if (!(TargetASC && TargetASC->HasMatchingGameplayTag(AegisTags::State_Invulnerable)))
			{
				++ChainHooks;
				ChainPhase = EAegisChainPhase::Pull;
				ChainPhaseEndTime = LocalTime + D->ChainPullMaxTime;
				if (D->ChainDamage > 0.f)
				{
					UAegisDamageLibrary::ApplyDamage(this, Target, D->ChainDamage, D->ChainDamageType);
				}
				if (D->ChainHitSound)
				{
					UGameplayStatics::PlaySoundAtLocation(this, D->ChainHitSound, Target->GetActorLocation());
				}
				OnChainResult.Broadcast(true);
				return;
			}
		}
		if (bBlocked || ChainTravelled >= D->ChainMaxRange - KINDA_SMALL_NUMBER)
		{
			EndChain();
			OnChainResult.Broadcast(false);
		}
		return;
	}

	// Pull: drag the target towards this enemy on the ground plane.
	FVector ToEnemy = GetActorLocation() - Target->GetActorLocation();
	ToEnemy.Z = 0.f;
	ChainHead = Target->GetActorLocation();
	if (ToEnemy.Size() <= D->ChainPullStopDistance || LocalTime >= ChainPhaseEndTime || !TargetCharacter)
	{
		if (TargetCharacter)
		{
			TargetCharacter->GetCharacterMovement()->StopMovementImmediately();
		}
		EndChain();
		return;
	}
	TargetCharacter->LaunchCharacter(ToEnemy.GetSafeNormal() * D->ChainPullSpeed, true, true);
}

void AAegisEnemyBase::UpdateChainLine()
{
	if (!EnemyData || !EnemyData->bChainPull)
	{
		return;
	}
	if (!ChainLine)
	{
		ChainLine = NewObject<UStaticMeshComponent>(this, TEXT("ChainLine"));
		ChainLine->SetStaticMesh(Body->GetStaticMesh());
		ChainLine->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		ChainLine->SetCastShadow(false);
		ChainLine->SetCanEverAffectNavigation(false);
		ChainLine->RegisterComponent();
		if (EnemyData->ChainMaterial)
		{
			ChainLineMaterial = ChainLine->CreateDynamicMaterialInstance(0, EnemyData->ChainMaterial);
			ChainLineMaterial->SetVectorParameterValue(TEXT("Color"), EnemyData->ChainColor);
			ChainLineMaterial->SetScalarParameterValue(TEXT("Glow"), EnemyData->ChainGlow);
		}
	}
	const bool bShow = !bDead && (ChainPhase == EAegisChainPhase::Throw || ChainPhase == EAegisChainPhase::Pull);
	ChainLine->SetVisibility(bShow);
	if (!bShow)
	{
		return;
	}
	// Engine cylinder: 100 cm high and wide, pivot in the middle.
	const FVector Start = GetChainStart();
	const FVector Delta = ChainHead - Start;
	const float Width = EnemyData->ChainWidth / 100.f;
	ChainLine->SetWorldLocationAndRotation(Start + Delta * 0.5f, FRotationMatrix::MakeFromZ(Delta.GetSafeNormal()).Rotator());
	ChainLine->SetWorldScale3D(FVector(Width, Width, FMath::Max(Delta.Size(), 1.f) / 100.f));
}

bool AAegisEnemyBase::IsTelegraphSoundPlaying() const
{
	return TelegraphAudio && TelegraphAudio->IsPlaying();
}

bool AAegisEnemyBase::IsAimLaserOn() const
{
	return AimLaser && AimLaser->IsVisible();
}

// ---------------------------------------------------------------- Off-screen rule (GDD §5.2)

bool AAegisEnemyBase::IsOnScreenFor(const AActor* Viewer) const
{
	const APawn* Pawn = Cast<APawn>(Viewer);
	const APlayerController* PC = Pawn ? Cast<APlayerController>(Pawn->GetController()) : nullptr;
	int32 Width = 0, Height = 0;
	if (PC)
	{
		PC->GetViewportSize(Width, Height);
	}
	if (!PC || Width <= 0 || Height <= 0)
	{
		return true;   // no player screen (AI target, headless run): the rule does not apply
	}
	FVector2D Screen;
	if (!PC->ProjectWorldLocationToScreen(GetActorLocation(), Screen, false))
	{
		return false;   // behind the camera
	}
	const float Margin = CombatTuning ? CombatTuning->OffScreenEdgeMargin : 0.f;
	return Screen.X >= Width * Margin && Screen.X <= Width * (1.f - Margin)
		&& Screen.Y >= Height * Margin && Screen.Y <= Height * (1.f - Margin);
}

void AAegisEnemyBase::WarnOffScreen()
{
	bOffScreenWarned = true;
	++OffScreenWarnings;
	if (CombatTuning && CombatTuning->OffScreenWarningSound)
	{
		UGameplayStatics::PlaySoundAtLocation(this, CombatTuning->OffScreenWarningSound, GetActorLocation());
	}
	OnOffScreenWarning.Broadcast();
}

void AAegisEnemyBase::UpdateAttack()
{
	if (AttackPhase == EAegisAttackPhase::None || LocalTime < AttackPhaseEndTime)
	{
		return;
	}

	if (AttackPhase == EAegisAttackPhase::Telegraph)
	{
		AActor* Target = AttackTarget.Get();
		if (EnemyData->bRangedAttack)
		{
			// GDD §5.2: off screen = x0.5 damage, and never a shot without a warning first.
			const bool bOffScreen = Target && !IsOnScreenFor(Target);
			if (bOffScreen && !bOffScreenWarned)
			{
				WarnOffScreen();
				AttackPhaseEndTime = LocalTime + (CombatTuning ? CombatTuning->OffScreenWarningLeadTime : 0.f);
				return;
			}
			if (!bOffScreen)
			{
				bOffScreenWarned = false;
			}
			OffScreenShots += bOffScreen ? 1 : 0;
			FireRangedShot(Target, (bOffScreen && CombatTuning) ? CombatTuning->OffScreenDamageMultiplier : 1.f);
		}
		else
		{
			const bool bInRange = Target && FVector::Dist(Target->GetActorLocation(), GetActorLocation()) <= EnemyData->AttackHitRange;
			if (bInRange)
			{
				UAegisDamageLibrary::ApplyDamage(this, Target, EnemyData->MeleeDamage, EnemyData->MeleeDamageType);
			}
			OnAttackStrike.Broadcast(bInRange);
		}

		// GDD §5.1 Support bond: +25 % fire rate = shorter pause after the attack (the telegraph stays readable).
		AttackPhase = EAegisAttackPhase::Recovery;
		AttackPhaseEndTime = LocalTime + EnemyData->AttackRecoveryTime / GetAttackRateMultiplier();
		return;
	}

	CancelAttack();
}

FVector AAegisEnemyBase::GetMuzzleLocation() const
{
	const UAegisEnemyData* D = EnemyData;
	const USkeletalMeshComponent* SkelMesh = GetMesh();
	return (D && bUsesCharacterMesh && D->MuzzleSocket != NAME_None && SkelMesh->DoesSocketExist(D->MuzzleSocket))
		? SkelMesh->GetSocketLocation(D->MuzzleSocket)
		: Head->GetComponentLocation();
}

bool AAegisEnemyBase::TraceShot(const FVector& Muzzle, const FVector& Dir, AActor* Target, FVector& OutEnd) const
{
	OutEnd = Muzzle + Dir * EnemyData->RangedMaxRange;

	// Hitscan: the shot line has to cross the target's collision capsule ...
	bool bHit = false;
	if (UPrimitiveComponent* TargetBody = Target ? Cast<UPrimitiveComponent>(Target->GetRootComponent()) : nullptr)
	{
		FHitResult TargetHit;
		if (TargetBody->LineTraceComponent(TargetHit, Muzzle, OutEnd, FCollisionQueryParams(SCENE_QUERY_STAT(AegisEnemyShot), false, this)))
		{
			OutEnd = TargetHit.ImpactPoint;
			bHit = true;
		}
	}
	// ... with no wall in between. Other enemies do not block their allies' shots.
	FCollisionQueryParams WorldParams(SCENE_QUERY_STAT(AegisEnemyShotWorld), false, this);
	WorldParams.AddIgnoredActor(Target);
	for (TActorIterator<AAegisEnemyBase> It(GetWorld()); It; ++It)
	{
		WorldParams.AddIgnoredActor(*It);
	}
	FHitResult Block;
	if (GetWorld()->LineTraceSingleByChannel(Block, Muzzle, OutEnd, ECC_Visibility, WorldParams))
	{
		OutEnd = Block.ImpactPoint;
		bHit = false;
	}
	return bHit;
}

void AAegisEnemyBase::UpdateAim()
{
	const AActor* Target = AttackTarget.Get();
	if (!EnemyData || !EnemyData->bRangedAttack || AttackPhase != EAegisAttackPhase::Telegraph || !Target || bAimLocked)
	{
		return;
	}
	if (LocalTime >= AttackPhaseEndTime - EnemyData->AimLockTime)
	{
		bAimLocked = true;   // the line stays where it is: a dash out of it dodges the shot
		return;
	}
	AimPoint = Target->GetActorLocation() + FVector(0.f, 0.f, EnemyData->AimHeightOffset);
}

void AAegisEnemyBase::UpdateAimLaser()
{
	if (!EnemyData || !EnemyData->bAimLaser)
	{
		return;
	}
	if (!AimLaser)
	{
		AimLaser = NewObject<UStaticMeshComponent>(this, TEXT("AimLaser"));
		AimLaser->SetStaticMesh(Body->GetStaticMesh());
		AimLaser->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		AimLaser->SetCastShadow(false);
		AimLaser->SetCanEverAffectNavigation(false);
		AimLaser->RegisterComponent();
		if (EnemyData->AimLaserMaterial)
		{
			AimLaserMaterial = AimLaser->CreateDynamicMaterialInstance(0, EnemyData->AimLaserMaterial);
			AimLaserMaterial->SetVectorParameterValue(TEXT("Color"), EnemyData->AimLaserColor);
		}
	}
	AActor* Target = AttackTarget.Get();
	const bool bShow = !bDead && AttackPhase == EAegisAttackPhase::Telegraph && Target;
	AimLaser->SetVisibility(bShow);
	if (!bShow)
	{
		return;
	}
	// Engine cylinder: 100 cm high and wide, pivot in the middle.
	const FVector Muzzle = GetMuzzleLocation();
	FVector End;
	TraceShot(Muzzle, (AimPoint - Muzzle).GetSafeNormal(), Target, End);
	const FVector Delta = End - Muzzle;
	const float Width = EnemyData->AimLaserWidth / 100.f;
	AimLaser->SetWorldLocationAndRotation(Muzzle + Delta * 0.5f, FRotationMatrix::MakeFromZ(Delta.GetSafeNormal()).Rotator());
	AimLaser->SetWorldScale3D(FVector(Width, Width, Delta.Size() / 100.f));
	if (AimLaserMaterial)
	{
		// Brighter towards the shot; blinks once the aim is locked.
		const float Telegraph = FMath::Max(EnemyData->AttackTelegraphTime, 0.01f);
		const float Progress = FMath::Clamp(1.f - static_cast<float>(AttackPhaseEndTime - LocalTime) / Telegraph, 0.f, 1.f);
		const float Blink = bAimLocked ? (FMath::Sin(static_cast<float>(LocalTime) * 60.f) > 0.f ? 1.5f : 0.5f) : 1.f;
		AimLaserMaterial->SetScalarParameterValue(TEXT("Glow"), EnemyData->AimLaserGlow * (1.f + Progress) * Blink);
	}
}

void AAegisEnemyBase::FireRangedShot(AActor* Target, float DamageMultiplier)
{
	if (TelegraphAudio)
	{
		TelegraphAudio->Stop();
	}
	if (!Target)
	{
		OnAttackStrike.Broadcast(false);
		return;
	}
	++RangedShots;

	const UAegisEnemyData* D = EnemyData;
	const FVector Muzzle = GetMuzzleLocation();
	const FVector AimDir = (AimPoint - Muzzle).GetSafeNormal();
	const FVector ShotDir = FMath::VRandCone(AimDir, FMath::DegreesToRadians(D->RangedSpreadDegrees));
	FVector End;
	const bool bHit = TraceShot(Muzzle, ShotDir, Target, End);

	if (bHit)
	{
		++RangedHits;
		UAegisDamageLibrary::ApplyDamage(this, Target, D->RangedDamage * DamageMultiplier, D->RangedDamageType);
	}
	if (D->ShotSound)
	{
		UGameplayStatics::PlaySoundAtLocation(this, D->ShotSound, Muzzle);
	}

	if (D->TracerFX)
	{
		if (UNiagaraComponent* Tracer = UNiagaraFunctionLibrary::SpawnSystemAtLocation(this, D->TracerFX, Muzzle, ShotDir.Rotation(),
			FVector::OneVector, true, false, ENCPoolMethod::AutoRelease))
		{
			Tracer->SetVariablePosition(TEXT("User.MuzzlePosition"), Muzzle);
			UNiagaraDataInterfaceArrayFunctionLibrary::SetNiagaraArrayVector(Tracer, TEXT("User.ImpactPositions"), { End });
			Tracer->SetVariableBool(TEXT("User.Trigger"), true);
			Tracer->Activate(true);
		}
	}
	OnAttackStrike.Broadcast(bHit);
}

// ---------------------------------------------------------------- Support bond (GDD §5.1)

TArray<AAegisEnemyBase*> AAegisEnemyBase::GetBondTargets() const
{
	TArray<AAegisEnemyBase*> Out;
	for (const TWeakObjectPtr<AAegisEnemyBase>& Weak : BondTargets)
	{
		if (AAegisEnemyBase* Enemy = Weak.Get())
		{
			Out.Add(Enemy);
		}
	}
	return Out;
}

float AAegisEnemyBase::GetDamageTakenMultiplier() const
{
	const AAegisEnemyBase* Source = BondSource.Get();
	return (Source && !Source->bDead && Source->EnemyData) ? FMath::Clamp(1.f - Source->EnemyData->BondDamageResistance, 0.f, 1.f) : 1.f;
}

float AAegisEnemyBase::GetAttackRateMultiplier() const
{
	const AAegisEnemyBase* Source = BondSource.Get();
	return (Source && !Source->bDead && Source->EnemyData) ? 1.f + FMath::Max(0.f, Source->EnemyData->BondFireRateBonus) : 1.f;
}

void AAegisEnemyBase::ClearBonds()
{
	for (const TWeakObjectPtr<AAegisEnemyBase>& Weak : BondTargets)
	{
		if (AAegisEnemyBase* Enemy = Weak.Get(); Enemy && Enemy->BondSource.Get() == this)
		{
			Enemy->BondSource.Reset();
		}
	}
	BondTargets.Reset();
}

void AAegisEnemyBase::UpdateBonds()
{
	if (!EnemyData || EnemyData->BondMaxTargets <= 0)
	{
		return;
	}
	// Not in GDD: a staggered Support cannot hold its bonds (a slide kick breaks them for the stagger time).
	if (bDead || IsStaggered())
	{
		ClearBonds();
		return;
	}
	const float RadiusSq = FMath::Square(EnemyData->BondRadius);
	const FVector MyLocation = GetActorLocation();

	// Keep the bonds that are still valid (dead or too far allies drop out).
	BondTargets.RemoveAll([this, RadiusSq, MyLocation](const TWeakObjectPtr<AAegisEnemyBase>& Weak)
	{
		AAegisEnemyBase* Enemy = Weak.Get();
		const bool bKeep = Enemy && !Enemy->bDead && Enemy->BondSource.Get() == this
			&& FVector::DistSquared(Enemy->GetActorLocation(), MyLocation) <= RadiusSq;
		if (!bKeep && Enemy && Enemy->BondSource.Get() == this)
		{
			Enemy->BondSource.Reset();
		}
		return !bKeep;
	});
	if (BondTargets.Num() >= EnemyData->BondMaxTargets)
	{
		return;
	}

	// Fill free slots with the nearest unbonded allies. Not in GDD: Supports do not bond each other, an ally has one bond.
	TArray<AAegisEnemyBase*> Candidates;
	for (TActorIterator<AAegisEnemyBase> It(GetWorld()); It; ++It)
	{
		AAegisEnemyBase* Enemy = *It;
		if (Enemy != this && !Enemy->bDead && !Enemy->BondSource.IsValid() && Enemy->EnemyData && Enemy->EnemyData->BondMaxTargets <= 0
			&& FVector::DistSquared(Enemy->GetActorLocation(), MyLocation) <= RadiusSq)
		{
			Candidates.Add(Enemy);
		}
	}
	Candidates.Sort([MyLocation](const AAegisEnemyBase& A, const AAegisEnemyBase& B)
	{
		return FVector::DistSquared(A.GetActorLocation(), MyLocation) < FVector::DistSquared(B.GetActorLocation(), MyLocation);
	});
	for (AAegisEnemyBase* Enemy : Candidates)
	{
		if (BondTargets.Num() >= EnemyData->BondMaxTargets)
		{
			break;
		}
		Enemy->BondSource = this;
		BondTargets.Add(Enemy);
	}
}

void AAegisEnemyBase::UpdateBondBeams()
{
	if (!EnemyData || EnemyData->BondMaxTargets <= 0)
	{
		return;
	}
	// One stretched cylinder per bond (engine cylinder: 100 cm high and wide, pivot in the middle).
	while (BondBeams.Num() < BondTargets.Num())
	{
		UStaticMeshComponent* Beam = NewObject<UStaticMeshComponent>(this);
		Beam->SetStaticMesh(Body->GetStaticMesh());
		Beam->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		Beam->SetCastShadow(false);
		Beam->SetCanEverAffectNavigation(false);
		Beam->RegisterComponent();
		UMaterialInstanceDynamic* Material = EnemyData->BondBeamMaterial ? Beam->CreateDynamicMaterialInstance(0, EnemyData->BondBeamMaterial) : nullptr;
		if (Material)
		{
			Material->SetVectorParameterValue(TEXT("Color"), EnemyData->BondColor);
		}
		BondBeams.Add(Beam);
		BondBeamMaterials.Add(Material);
	}

	const FVector ChestOffset(0.f, 0.f, 30.f);
	const float Pulse = 0.8f + 0.2f * FMath::Sin(static_cast<float>(LocalTime) * 6.f);
	for (int32 i = 0; i < BondBeams.Num(); ++i)
	{
		UStaticMeshComponent* Beam = BondBeams[i];
		const AAegisEnemyBase* Target = BondTargets.IsValidIndex(i) ? BondTargets[i].Get() : nullptr;
		if (!Beam)
		{
			continue;
		}
		if (!Target)
		{
			Beam->SetVisibility(false);
			continue;
		}
		const FVector From = GetActorLocation() + ChestOffset;
		const FVector To = Target->GetActorLocation() + ChestOffset;
		const FVector Delta = To - From;
		const float Width = EnemyData->BondBeamWidth / 100.f;
		Beam->SetWorldLocationAndRotation(From + Delta * 0.5f, FRotationMatrix::MakeFromZ(Delta.GetSafeNormal()).Rotator());
		Beam->SetWorldScale3D(FVector(Width, Width, Delta.Size() / 100.f));
		Beam->SetVisibility(true);
		if (UMaterialInstanceDynamic* Material = BondBeamMaterials[i])
		{
			Material->SetScalarParameterValue(TEXT("Glow"), EnemyData->BondBeamGlow * Pulse);
		}
	}
}

// ---------------------------------------------------------------- Death

void AAegisEnemyBase::Alert(AActor* InTarget)
{
	if (bDead || !InTarget)
	{
		return;
	}
	AlertTarget = InTarget;
	OnAlerted.Broadcast(InTarget);
}

void AAegisEnemyBase::NoteBulletHit(const FHitResult& Hit, const FVector& ShotDirection)
{
	if (bDead)
	{
		return;
	}
	if (ShotHitsFrame != GFrameCounter)
	{
		ShotHits.Reset();
		ShotHitsFrame = GFrameCounter;
	}
	ShotHits.Emplace(Hit, ShotDirection);
}

FName AAegisEnemyBase::GetLimbForHit(const FHitResult& Hit) const
{
	if (!EnemyData || !bUsesCharacterMesh)
	{
		return NAME_None;
	}
	auto IsPiece = [this](FName Bone)
	{
		return EnemyData->GibPieces.ContainsByPredicate([Bone](const FAegisGibPiece& P) { return P.Bone == Bone && P.Mesh; });
	};
	// The head only comes off on a headshot (same rule as the damage: Head volume or a "head" bone).
	const bool bHeadshot = Hit.GetComponent() == Head || Hit.BoneName.ToString().Contains(TEXT("head"));
	if (bHeadshot)
	{
		return IsPiece(EnemyData->HeadBone) ? EnemyData->HeadBone : NAME_None;
	}
	// Only hits on the model's own physics bodies can take a limb. The Body volume is the torso: an arm held in
	// front of the chest must not come off from a chest shot.
	const USkeletalMeshComponent* SkelMesh = GetMesh();
	if (Hit.GetComponent() != SkelMesh || Hit.BoneName == NAME_None)
	{
		return NAME_None;
	}
	// Walk up from the hit bone until a limb root: a hand hit finds upperarm_*, a foot hit finds thigh_*.
	// The skeleton root's physics body is a big shape around the hips, not a body part: use the nearest bone there.
	const FName Start = SkelMesh->GetParentBone(Hit.BoneName) != NAME_None ? Hit.BoneName : SkelMesh->FindClosestBone(Hit.ImpactPoint);
	for (FName Bone = Start; Bone != NAME_None; Bone = SkelMesh->GetParentBone(Bone))
	{
		if (Bone != EnemyData->HeadBone && IsPiece(Bone))
		{
			return Bone;
		}
	}
	return NAME_None;
}

void AAegisEnemyBase::DetachHitLimbs()
{
	if (CVarAegisGore.GetValueOnGameThread() <= 0 || !EnemyData || !bUsesCharacterMesh || ShotHitsFrame != GFrameCounter)
	{
		return;
	}
	USkeletalMeshComponent* SkelMesh = GetMesh();
	for (const TPair<FHitResult, FVector>& ShotHit : ShotHits)
	{
		const FName Bone = GetLimbForHit(ShotHit.Key);
		if (Bone == NAME_None || DetachedLimbs.Contains(Bone))
		{
			continue;
		}
		const FAegisGibPiece* Piece = EnemyData->GibPieces.FindByPredicate([Bone](const FAegisGibPiece& P) { return P.Bone == Bone; });
		const FTransform BoneTransform = SkelMesh->GetSocketTransform(Bone, RTS_World);
		SkelMesh->HideBoneByName(Bone, PBO_None);
		DetachedLimbs.Add(Bone);

		const FVector Dir = ShotHit.Value.GetSafeNormal();
		FActorSpawnParameters Params;
		Params.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
		if (AAegisGib* Gib = GetWorld()->SpawnActor<AAegisGib>(AAegisGib::StaticClass(), BoneTransform.GetLocation(), BoneTransform.Rotator(), Params))
		{
			const FVector Velocity = Dir * EnemyData->GibSpeed + FVector::UpVector * EnemyData->GibUpSpeed + GetVelocity();
			Gib->Launch(Piece->Mesh, BoneTransform.GetScale3D(), Velocity, FMath::VRand() * EnemyData->GibSpin, EnemyData->GibLifeTime);
		}

		// Wound burst: at the cut (the limb's bone origin), spraying back along the shot.
		if (EnemyData->GibFX)
		{
			const FVector Wound = BoneTransform.GetLocation();
			if (UNiagaraComponent* FX = UNiagaraFunctionLibrary::SpawnSystemAtLocation(this, EnemyData->GibFX, Wound, (-Dir).Rotation(),
				FVector(1.f), /*bAutoDestroy*/ true, /*bAutoActivate*/ false))
			{
				UNiagaraDataInterfaceArrayFunctionLibrary::SetNiagaraArrayPosition(FX, TEXT("User.ImpactPositions"), { Wound });
				UNiagaraDataInterfaceArrayFunctionLibrary::SetNiagaraArrayVector(FX, TEXT("User.ImpactNormals"), { -Dir });
				FX->SetVariableInt(TEXT("User.NumberOfHits"), 1);
				FX->SetVariablePosition(TEXT("User.MuzzlePosition"), Wound - Dir * 100.f);
				FX->Activate(true);
			}
		}
		UE_LOG(LogAegisGameplay, Log, TEXT("%s lost %s"), *GetName(), *Bone.ToString());
	}
	ShotHits.Reset();
}

void AAegisEnemyBase::Die(AActor* Killer, EAegisKillType KillType, bool bHeadshot)
{
	if (bDead)
	{
		return;
	}
	bDead = true;
	bKilledByHeadshot = bHeadshot;
	bGloryStaggered = false;
	bBeingExecuted = false;
	StaggerEndTime = -1.0;
	CancelAttack();
	SetStaggerTag(false);
	AbilitySystem->SetNumericAttributeBase(UAegisAttributeSet_Vitals::GetHealthAttribute(), 0.f);

	GetCapsuleComponent()->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Body->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Head->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	GetMesh()->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	GetCharacterMovement()->StopMovementImmediately();
	GetCharacterMovement()->DisableMovement();

	if (!bUsesCharacterMesh)
	{
		// Gray box "death": tip over. (A character model plays its death animation from the AnimBP.)
		Body->SetRelativeRotation(FRotator(0.f, 0.f, 80.f));
		Head->SetVisibility(false);
	}

	// GDD §5.1: the bond ends with the Support (and a dead ally leaves its Support's bond).
	ClearBonds();
	if (AAegisEnemyBase* Source = BondSource.Get())
	{
		Source->BondTargets.Remove(this);
	}
	BondSource.Reset();

	UE_LOG(LogAegisGameplay, Log, TEXT("%s killed by %s (%s)"), *GetName(), *GetNameSafe(Killer), *UEnum::GetValueAsString(KillType));
	OnDied.Broadcast(this, Killer, KillType);
	if (UAegisCombatEventsSubsystem* Events = GetWorld()->GetSubsystem<UAegisCombatEventsSubsystem>())
	{
		Events->NotifyEnemyKilled(this, Killer, KillType, bHeadshot);
	}

	DetachFromControllerPendingDestroy();
	float CorpseTime = EnemyData ? FMath::Max(0.1f, EnemyData->CorpseLifeSpan) : 2.f;
	if (Detection && Detection->GetAlarmState() != EAegisAlarmState::Combat)
	{
		// GDD §4.9: a body killed in stealth stays so other enemies can find it (-> Search).
		CorpseTime = FMath::Max(CorpseTime, Detection->GetTuning()->StealthCorpseLifeSpan);
	}
	SetLifeSpan(CorpseTime);
	UpdateLook();
	UpdateActionMontage();

	// Dismemberment only on a shot kill (not on glory kills or takedowns); behaviour does not change.
	if (KillType == EAegisKillType::Normal)
	{
		DetachHitLimbs();
	}
}

// ---------------------------------------------------------------- Tick / look

void AAegisEnemyBase::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	LocalTime += DeltaSeconds;

	if (!bDead)
	{
		const bool bStaggerOver = (bGloryStaggered || StaggerEndTime >= 0.0) && !bBeingExecuted && LocalTime >= StaggerEndTime;
		if (bStaggerOver)
		{
			EndStagger();
		}
		UpdateAim();
		UpdateAttack();
		UpdateChain(DeltaSeconds);
	}
	UpdateAimLaser();
	UpdateChainLine();
	UpdateBonds();
	UpdateBondBeams();
	UpdateLook();
	UpdateActionMontage();
	FitBodyToMesh();
}

void AAegisEnemyBase::UpdateLook()
{
	if (!EnemyData || !BodyMaterial)
	{
		return;
	}

	FLinearColor Color = EnemyData->BodyColor;
	float Glow = 0.f;
	if (bDead)
	{
		Color = EnemyData->BodyColor * 0.3f;
	}
	else if (bGloryStaggered || bBeingExecuted)
	{
		// Flickering orange glow (GDD §4.8).
		const float Pulse = 0.65f + 0.35f * FMath::Sin(static_cast<float>(LocalTime) * 18.f);
		Color = EnemyData->GloryStaggerColor;
		Glow = EnemyData->GloryStaggerGlow * Pulse;
	}
	else if (IsStaggered())
	{
		Color = EnemyData->StaggerColor;
	}
	else if (AttackPhase == EAegisAttackPhase::Telegraph || ChainPhase == EAegisChainPhase::Windup)
	{
		Color = EnemyData->TelegraphColor;
		Glow = EnemyData->TelegraphGlow;
	}
	else if (const AAegisEnemyBase* Source = BondSource.Get(); Source && Source->EnemyData)
	{
		// GDD §5.1: bonded enemies glow lightly in the bond colour.
		Color = Source->EnemyData->BondColor;
		Glow = Source->EnemyData->BondedGlow;
	}

	if (!Color.Equals(CurrentColor, 0.01f) || !FMath::IsNearlyEqual(Glow, CurrentGlow, 0.01f))
	{
		CurrentColor = Color;
		CurrentGlow = Glow;
		for (UMaterialInstanceDynamic* Material : { BodyMaterial.Get(), HeadMaterial.Get(), OverlayMaterial.Get() })
		{
			if (Material)
			{
				Material->SetVectorParameterValue(TEXT("Color"), Color);
				Material->SetScalarParameterValue(TEXT("Glow"), Glow);
			}
		}
		// On a character model the state shows as a glowing overlay; none in the normal state.
		if (bUsesCharacterMesh && GetMesh())
		{
			const bool bShowOverlay = OverlayMaterial && !bDead && (Glow > 0.f || IsStaggered());
			GetMesh()->SetOverlayMaterial(bShowOverlay ? OverlayMaterial.Get() : nullptr);
		}
	}
}
