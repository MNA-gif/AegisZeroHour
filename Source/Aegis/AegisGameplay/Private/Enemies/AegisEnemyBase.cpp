// GDD §14.3 AAegisEnemyBase, GDD §5 Enemies, GDD §4.8 Glory Kill stagger, GDD §5.1 ranged attack + Support bond + Glass Cannon laser,
// GDD §5.2 off-screen attack rule, GDD §5.3 Ch1 Elite chain pull

#include "Enemies/AegisEnemyBase.h"
#include "Environment/AegisShotFX.h"
#include "Animation/AegisLocomotionAnim.h"
#include "Bosses/AegisBossMove.h"
#include "Combat/AegisPlayerFreezeComponent.h"
#include "Environment/AegisSandstorm.h"
#include "Data/AegisExplosiveData.h"
#include "Environment/AegisBreakableProp.h"
#include "AnimationRuntime.h"
#include "Enemies/AegisEnemyAbilityComponent.h"
#include "Enemies/AegisBossComponent.h"
#include "Combat/AegisSubtitleSubsystem.h"
#include "Enemies/AegisMortarShell.h"
#include "Data/AegisAccessibilitySettings.h"
#include "Data/AegisDifficultySubsystem.h"
#include "Data/AegisEnemyData.h"
#include "Data/AegisSaveSubsystem.h"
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
#include "Enemies/AegisActiveRagdollComponent.h"
#include "Enemies/AegisAttackGlintComponent.h"
#include "Combat/AegisGoreSubsystem.h"
#include "Combat/AegisBulletHoleSubsystem.h"
#include "Data/AegisGoreSettings.h"
#include "Kismet/GameplayStatics.h"
#include "PhysicalMaterials/PhysicalMaterial.h"
#include "Data/AegisFootstepSettings.h"
#include "TimerManager.h"
#include "Enemies/AegisDetectionComponent.h"
#include "NiagaraComponent.h"
#include "NiagaraFunctionLibrary.h"
#include "NiagaraDataInterfaceArrayFunctionLibrary.h"
#include "HAL/IConsoleManager.h"
#include "GameFramework/Character.h"
#include "EngineUtils.h"
#include "Kismet/GameplayStatics.h"
#include "AIController.h"
#include "BrainComponent.h"
#include "Components/AudioComponent.h"
#include "GameFramework/PlayerController.h"
#include "Engine/World.h"
#include "AegisPlayerCharacter.h"
#include "Data/AegisFeelTuning.h"
#include "PhysicsEngine/PhysicsAsset.h"
#include "Loot/AegisLootSubsystem.h"
#include "Loot/AegisPickup.h"

// Not in GDD (Karahan 13.12.2026): L_Test_Movement has extra "Playground" enemies to play against; the PIE test suites
// (Tools/Tests/run_suites.py) turn this on so only the three test Rushers exist while they run.
static TAutoConsoleVariable<int32> CVarNoPlaygroundEnemies(
	TEXT("aegis.Test.NoPlayground"), 0,
	TEXT("1 = enemies tagged 'Playground' remove themselves at BeginPlay (used by the PIE test suites)."));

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
	// Floor blood must not be projected onto whoever walks over it (blood on a body is the BloodShell).
	GetMesh()->bReceivesDecals = false;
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
	ActiveRagdoll = CreateDefaultSubobject<UAegisActiveRagdollComponent>(TEXT("ActiveRagdoll"));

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

	if (CVarNoPlaygroundEnemies.GetValueOnGameThread() != 0 && ActorHasTag(TEXT("Playground")))
	{
		if (AController* C = GetController()) { C->UnPossess(); C->Destroy(); }
		Destroy();
		return;
	}

	AbilitySystem->InitAbilityActorInfo(this, this);
	InitVitals();
	if (Detection) { Detection->OnAlarmStateChanged.AddDynamic(this, &AAegisEnemyBase::HandleVoiceAlarm); }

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
	InitArmorPlates();
	UpdateLook();
	SavedCapsuleColl = GetCapsuleComponent()->GetCollisionEnabled();
	SavedBodyColl = Body->GetCollisionEnabled();
	SavedHeadColl = Head->GetCollisionEnabled();
	SavedCapsuleVis = GetCapsuleComponent()->GetCollisionResponseToChannel(ECC_Visibility);
	SavedCapsulePawn = GetCapsuleComponent()->GetCollisionResponseToChannel(ECC_Pawn);
	if (EnemyData && EnemyData->Special.HasAny())
	{
		Abilities = NewObject<UAegisEnemyAbilityComponent>(this, TEXT("Abilities"));
		Abilities->RegisterComponent();
	}
	if (EnemyData && EnemyData->Boss)
	{
		BossComp = NewObject<UAegisBossComponent>(this, TEXT("Boss"));
		BossComp->SetData(EnemyData->Boss);
		BossComp->RegisterComponent();
	}
}

void AAegisEnemyBase::EndPlay(const EEndPlayReason::Type EndPlayReason)
{
	ClearBonds();
	if (AAegisEnemyBase* Source = BondSource.Get())
	{
		Source->BondTargets.Remove(this);
	}
	BondSource.Reset();
	if (HeadActor) { HeadActor->Destroy(); HeadActor = nullptr; }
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
	if (EnemyData->RagdollPhysicsAsset)
	{
		SkelMesh->SetPhysicsAsset(EnemyData->RagdollPhysicsAsset, /*bForceReInit*/ true);
	}
	SkelMesh->SetRelativeLocationAndRotation(EnemyData->MeshOffset, FRotator(0.f, EnemyData->MeshYaw, 0.f));
	SkelMesh->SetRelativeScale3D(FVector(EnemyData->MeshScale));
	// Weapon traces (Visibility) also hit the model's physics bodies, so arms and legs outside the Body volume can be hit
	// and the hit bone is known (dismemberment). Nothing else collides with the model.
	SkelMesh->SetCollisionEnabled(ECollisionEnabled::QueryOnly);
	SkelMesh->SetCollisionObjectType(ECC_Pawn);
	SkelMesh->SetCollisionResponseToAllChannels(ECR_Ignore);
	SkelMesh->SetCollisionResponseToChannel(ECC_Visibility, ECR_Block);
	SkelMesh->VisibilityBasedAnimTickOption = EVisibilityBasedAnimTickOption::AlwaysTickPoseAndRefreshBones;
	if (EnemyData->Locomotion)
	{
		// GDD 21.8: steps by the real speed, body moves of the signature attacks; montages still play on top.
		SkelMesh->SetAnimationMode(EAnimationMode::AnimationBlueprint);
		SkelMesh->SetAnimInstanceClass(UAegisLocomotionAnim::StaticClass());
		SkelMesh->SetBoundsScale(1.6f);   // hook, hammer and raised arms leave the physics bounds: their shadow stayed on the floor
		if (UAegisLocomotionAnim* A = Cast<UAegisLocomotionAnim>(SkelMesh->GetAnimInstance())) { A->SetLocomotionSet(EnemyData->Locomotion); }
	}
	else if (EnemyData->AnimClass)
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
	SpawnHeadActor();
}

void AAegisEnemyBase::SpawnHeadActor()
{
	if (HeadActor || !EnemyData->HeadActorClass || !GetMesh()->DoesSocketExist(EnemyData->HeadBone)) { return; }
	FActorSpawnParameters Params;
	Params.Owner = this;
	Params.ObjectFlags |= RF_Transient;
	Params.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
	HeadActor = GetWorld()->SpawnActor<AActor>(EnemyData->HeadActorClass, GetActorTransform(), Params);
	if (!HeadActor) { return; }
	HeadActor->SetActorEnableCollision(false);   // the Head volume takes the hits
	HeadActor->AttachToComponent(GetMesh(), FAttachmentTransformRules::KeepRelativeTransform, EnemyData->HeadBone);
	HeadActor->SetActorRelativeTransform(EnemyData->HeadActorTransform);
	TInlineComponentArray<UPrimitiveComponent*> Parts(HeadActor);
	for (UPrimitiveComponent* P : Parts) { P->SetReceivesDecals(false); P->SetCanEverAffectNavigation(false); }
}

void AAegisEnemyBase::PlayFaceAnim(UAnimSequenceBase* Anim)
{
	USkeletalMeshComponent* Face = HeadActor ? HeadActor->FindComponentByClass<USkeletalMeshComponent>() : nullptr;
	if (!Face) { return; }
	if (Anim) { Face->PlayAnimation(Anim, false); }
	else { Face->Stop(); Face->SetAnimation(nullptr); }
}

void AAegisEnemyBase::UpdateActionMontage()
{
	if (!bUsesCharacterMesh || !EnemyData)
	{
		return;
	}
	if (!bDead && LocalTime < ReactEndTime)
	{
		return;   // a glory kill flinch is playing; the stagger loop comes back after it (ShownAnimAction was reset)
	}
	uint8 Want = 0;
	if (bDead)
	{
		Want = 4;
	}
	else if (bBeingExecuted)
	{
		// GDD §18.8: the player's grip pulls it upright out of its stagger bow; the move's Body keys bend it from there.
		Want = 0;
	}
	else if (IsStaggered() || bGloryStaggered)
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
	if (Want <= 2 && BossComp && BossComp->IsAttackAnimating())
	{
		return;   // the boss attack montage owns the upper body (stagger and death still cut in)
	}
	// A body with the locomotion anim has its own blow (GDD 21.8); its chain moves come from the boss component.
	if (UAegisLocomotionAnim* Body2 = Cast<UAegisLocomotionAnim>(Anim); Body2 && (Want == 1 || Want == 2))
	{
		if (IsChaining() || Want == 2 || Body2->PlayMove(TEXT("Melee"), GetAttackTelegraphTime() * 1.6f)) { return; }
	}
	UAnimMontage* Montage = nullptr;
	float Rate = 1.f;
	switch (Want)
	{
	case 1:
		Montage = EnemyData->TelegraphMontage;
		if (const float Time = IsChaining() ? EnemyData->ChainWindupTime : GetAttackTelegraphTime(); Montage && Time > KINDA_SMALL_NUMBER)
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
	Scale.X = Scale.Y = EnemyData->BodyRadius / 50.f;          // engine cylinder: 100 cm across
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

float AAegisEnemyBase::GetAttackTelegraphTime() const
{
	// GDD §4.15: the difficulty scales every telegraph (Operator = reference).
	return EnemyData ? EnemyData->AttackTelegraphTime * UAegisDifficultySubsystem::GetCurrentData(this)->GetTelegraphScale() : 0.f;
}

float AAegisEnemyBase::GetHealth() const
{
	return AbilitySystem->GetNumericAttribute(UAegisAttributeSet_Vitals::GetHealthAttribute());
}

float AAegisEnemyBase::GetMaxHealth() const
{
	return AbilitySystem->GetNumericAttribute(UAegisAttributeSet_Vitals::GetMaxHealthAttribute());
}

float AAegisEnemyBase::GetMaxArmor() const
{
	return AbilitySystem ? AbilitySystem->GetNumericAttribute(UAegisAttributeSet_Vitals::GetMaxArmorAttribute()) : 0.f;
}

float AAegisEnemyBase::GetArmor() const
{
	return AbilitySystem->GetNumericAttribute(UAegisAttributeSet_Vitals::GetArmorAttribute());
}

bool AAegisEnemyBase::TryPreventDeath(const FAegisDamageResult& Result)
{
	return !bDead && BossComp && BossComp->BeginDying(Result.Instigator);
}

void AAegisEnemyBase::HandleDamageResult(const FAegisDamageResult& Result)
{
	if (bDead)
	{
		return;
	}

	OnDamaged.Broadcast(Result);
	LastHitDamage = Result.IncomingDamage;
	if (EnemyData && Result.IncomingDamage > 0.f && FMath::FRand() < EnemyData->PainVoiceChance)
	{
		PlayVoice(EnemyData->PainSound);
	}
	if (AAegisPlayerCharacter* Player = Cast<AAegisPlayerCharacter>(Result.Instigator))
	{
		EAegisHitKind Kind = PendingHitKind;
		if (Kind == EAegisHitKind::Normal && Result.bHeadshot)
		{
			Kind = EAegisHitKind::Head;
		}
		Player->NotifyHitConfirmed(Result, this, Kind);
	}
	PendingHitKind = EAegisHitKind::Normal;
	DropArmorShards(Result.ArmorDamage, GetActorLocation());
	if (Result.ArmorDamage > 0.f && EnemyData)
	{
		// Feel: chips of the armor fly off where the shot landed; armored soldiers lose whole plates as the armor drops.
		const bool bRecent = LocalTime - LastShotTime < 0.25;
		const FVector Where = bRecent ? LastShotPoint : GetActorLocation() + FVector(0, 0, 40.f);
		const FVector Dir = bRecent ? LastShotDir : (Result.Instigator ? (GetActorLocation() - Result.Instigator->GetActorLocation()).GetSafeNormal() : GetActorForwardVector());
		SpawnArmorChips(Where, Dir, EnemyData->ArmorChipsPerHit);
		if (EnemyData->bPlatesFollowArmor) { SyncPlatesToArmor(); }
	}
	if (!Result.bKilled && !(BossComp && BossComp->IsDying()))
	{
		ApplyHitReaction(Result);
	}

	if (Result.bKilled)
	{
		Die(Result.Instigator, EAegisKillType::Normal, Result.bHeadshot);
		return;
	}

	// GDD §4.8: below 20 % health (35 % while the player is in Overdrive) -> glory stagger.
	if (!bGloryStaggered && CombatTuning && EnemyData && EnemyData->bCanBeGloryKilled && !(BossComp && BossComp->IsDying()))
	{
		const UAbilitySystemComponent* InstigatorASC = UAbilitySystemGlobals::GetAbilitySystemComponentFromActor(Result.Instigator);
		const bool bOverdrive = InstigatorASC && InstigatorASC->HasMatchingGameplayTag(AegisTags::State_Overdrive_Active);
		const float DifficultyThreshold = UAegisDifficultySubsystem::GetCurrentData(this)->GloryKillThresholdOverride;
		const float Threshold = bOverdrive ? CombatTuning->GloryKillHealthThresholdOverdrive : (DifficultyThreshold > 0.f ? DifficultyThreshold : CombatTuning->GloryKillHealthThreshold);
		if (GetHealth() <= Threshold * GetMaxHealth())
		{
			BeginGloryStagger();
		}
	}
}

// ---------------------------------------------------------------- Weapon effects

void AAegisEnemyBase::ApplyBurn(float DPS, float Duration, AActor* InInstigator)
{
	if (bDead) { return; }
	BurnDPS = DPS;
	BurnEnd = LocalTime + Duration;
	BurnInstigator = InInstigator;
}

void AAegisEnemyBase::StripArmor()
{
	if (bDead) { return; }
	AbilitySystem->SetNumericAttributeBase(UAegisAttributeSet_Vitals::GetArmorAttribute(), 0.f);
	for (int32 i = 0; i < Plates.Num(); ++i)
	{
		BreakPlate(i, GetActorForwardVector());
	}
}

void AAegisEnemyBase::BreakBonds()
{
	ClearBonds();
	if (AAegisEnemyBase* Source = BondSource.Get())
	{
		Source->BondTargets.Remove(this);
	}
	BondSource.Reset();
}

// ---------------------------------------------------------------- Armor plates + weak points

namespace
{
	/** Bone-space transform that lays a plate model (thin along Z) on the outer face of the plate's box. */
	FTransform FitPlateModel(const UStaticMesh& Model, const FAegisArmorPlateDef& Def)
	{
		const FQuat BoxRot = Def.Rotation.Quaternion();
		const int32 Thin = Def.Size.X <= Def.Size.Y && Def.Size.X <= Def.Size.Z ? 0 : (Def.Size.Y <= Def.Size.Z ? 1 : 2);
		const int32 A = (Thin + 1) % 3, B = (Thin + 2) % 3;
		const int32 Long = Def.Size[A] >= Def.Size[B] ? A : B;
		const int32 Short = Long == A ? B : A;
		FVector Out = FVector::ZeroVector, Side = FVector::ZeroVector;
		Out[Thin] = BoxRot.UnrotateVector(Def.Offset)[Thin] >= 0.f ? 1.f : -1.f;   // away from the bone
		Side[Long] = 1.f;
		const FQuat ModelRot = BoxRot * FRotationMatrix::MakeFromZX(Out, Side).ToQuat();
		const FBoxSphereBounds Bounds = Model.GetBounds();
		const FVector Size = (Bounds.BoxExtent * 2.f).ComponentMax(FVector(1.f));
		FVector Scale(Def.Size[Long] / Size.X, Def.Size[Short] / Size.Y, 1.f);
		Scale.Z = (Scale.X + Scale.Y) * 0.5f;   // keep the model's own thickness
		const FVector Centre = Def.Offset + BoxRot.RotateVector(Out) * (Def.Size[Thin] - Size.Z * Scale.Z) * 0.5f;
		return FTransform(ModelRot, Centre - ModelRot.RotateVector(Bounds.Origin * Scale), Scale);
	}
}

void AAegisEnemyBase::InitArmorPlates()
{
	if (!EnemyData || EnemyData->ArmorPlates.IsEmpty())
	{
		return;
	}
	UStaticMesh* Cube = LoadObject<UStaticMesh>(nullptr, TEXT("/Engine/BasicShapes/Cube.Cube"));
	UStaticMesh* Sphere = LoadObject<UStaticMesh>(nullptr, TEXT("/Engine/BasicShapes/Sphere.Sphere"));
	UMaterialInterface* Graybox = EnemyData->GrayboxMaterial.Get();
	if (!Graybox) { Graybox = LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/Aegis/Materials/M_Graybox.M_Graybox")); }
	USceneComponent* Root = bUsesCharacterMesh ? static_cast<USceneComponent*>(GetMesh()) : GetRootComponent();

	auto MakePart = [&](UStaticMesh* PartMesh, const FName& Bone, const FTransform& Local, const TCHAR* Tag) -> UStaticMeshComponent*
	{
		UStaticMeshComponent* C = NewObject<UStaticMeshComponent>(this);
		C->bReceivesDecals = false;
		C->SetStaticMesh(PartMesh);
		C->SetMobility(EComponentMobility::Movable);
		C->SetCollisionEnabled(ECollisionEnabled::NoCollision);   // found by the shot's ray (ProcessPelletHit), not by collision
		C->SetCastShadow(false);
		C->ComponentTags.Add(Tag);
		C->RegisterComponent();
		const bool bSocket = bUsesCharacterMesh && Bone != NAME_None && GetMesh()->DoesSocketExist(Bone);
		C->AttachToComponent(Root, FAttachmentTransformRules::KeepRelativeTransform, bSocket ? Bone : NAME_None);
		C->SetRelativeTransform(Local);
		if (Graybox)
		{
			C->SetMaterial(0, UMaterialInstanceDynamic::Create(Graybox, this));
		}
		return C;
	};

	for (int32 i = 0; i < EnemyData->ArmorPlates.Num(); ++i)
	{
		const FAegisArmorPlateDef& Def = EnemyData->ArmorPlates[i];
		FPlateState State;
		State.Def = i;
		State.Health = Def.Health;
		UStaticMesh* PlateMesh = Def.Mesh ? Def.Mesh.Get() : Cube;
		const FVector MeshSize = PlateMesh ? PlateMesh->GetBounds().BoxExtent * 2.f : FVector(100.f);
		const FVector Scale = Def.Size / MeshSize.ComponentMax(FVector(1.f));
		State.Plate = MakePart(PlateMesh, Def.Bone, FTransform(Def.Rotation, Def.Offset, Def.Size / FVector(FMath::Max(MeshSize.X, 1.f), FMath::Max(MeshSize.Y, 1.f), FMath::Max(MeshSize.Z, 1.f))), TEXT("ArmorPlate"));
		if (UStaticMesh* Model = !Def.Mesh && EnemyData->ShedPlateMeshes.Num() > 0 ? EnemyData->ShedPlateMeshes[i % EnemyData->ShedPlateMeshes.Num()].Get() : nullptr)
		{
			// Same spot and size as the hit box, with the real armor model (thin along Z, painted outer side +Z) laid on its outer face.
			State.Look = MakePart(Model, Def.Bone, FitPlateModel(*Model, Def), TEXT("ArmorPlateLook"));
			if (UMaterialInterface* Base = Model->GetMaterial(0))
			{
				UMaterialInstanceDynamic* M = UMaterialInstanceDynamic::Create(Base, this);
				M->SetVectorParameterValue(TEXT("BaseColor"), EnemyData->PlateColor);
				State.Look->SetMaterial(0, M);
			}
			State.Look->SetCastShadow(true);
			State.Plate->SetVisibility(false);
		}
		State.Weak = MakePart(Sphere, Def.Bone, FTransform(FRotator::ZeroRotator, Def.Offset, FVector(EnemyData->WeakPointRadius * 2.f / 100.f / FMath::Max(bUsesCharacterMesh ? GetMesh()->GetRelativeScale3D().X : 1.f, 0.01f))), TEXT("WeakPoint"));   // as big as the hit test, whatever the mesh scale
		// A soft ember instead of a bare ball.
		if (UMaterialInterface* Ember = LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/Aegis/Materials/M_WeakPoint.M_WeakPoint"))) { State.Weak->SetMaterial(0, UMaterialInstanceDynamic::Create(Ember, this)); }
		State.Weak->SetVisibility(false);
		(void)Scale;
		for (UStaticMeshComponent* Part : { State.Plate.Get() })
		{
			if (UMaterialInstanceDynamic* M = Cast<UMaterialInstanceDynamic>(Part->GetMaterial(0)))
			{
				M->SetVectorParameterValue(TEXT("Color"), EnemyData->PlateColor);
			}
		}
		Plates.Add(State);
	}
}

int32 AAegisEnemyBase::GetPlatesLeft() const
{
	int32 N = 0;
	for (const FPlateState& P : Plates) { N += P.bBroken ? 0 : 1; }
	return N;
}

int32 AAegisEnemyBase::GetWeakPointsOpen() const
{
	int32 N = 0;
	for (const FPlateState& P : Plates) { N += (P.bBroken && P.Weak && P.Weak->IsVisible()) ? 1 : 0; }
	return N;
}

FVector AAegisEnemyBase::GetWeakPointLocation(int32 Index) const
{
	return Plates.IsValidIndex(Index) && Plates[Index].Weak ? Plates[Index].Weak->GetComponentLocation() : FVector::ZeroVector;
}

FVector AAegisEnemyBase::GetPlateLocation(int32 Index) const
{
	return Plates.IsValidIndex(Index) && Plates[Index].Plate ? Plates[Index].Plate->GetComponentLocation() : FVector::ZeroVector;
}

namespace
{
	/** Ray (Start + t * Dir) against the box [-Extent, Extent] (slab method); returns the entry t or -1. */
	float RayBox(const FVector& Start, const FVector& Dir, const FVector& Extent)
	{
		float TMin = 0.f, TMax = TNumericLimits<float>::Max();
		for (int32 Axis = 0; Axis < 3; ++Axis)
		{
			if (FMath::IsNearlyZero(Dir[Axis]))
			{
				if (FMath::Abs(Start[Axis]) > Extent[Axis]) { return -1.f; }
				continue;
			}
			float T1 = (-Extent[Axis] - Start[Axis]) / Dir[Axis];
			float T2 = (Extent[Axis] - Start[Axis]) / Dir[Axis];
			if (T1 > T2) { Swap(T1, T2); }
			TMin = FMath::Max(TMin, T1);
			TMax = FMath::Min(TMax, T2);
			if (TMin > TMax) { return -1.f; }
		}
		return TMin;
	}

	float RaySphere(const FVector& Start, const FVector& Dir, const FVector& Centre, float Radius)
	{
		const FVector M = Start - Centre;
		const float B = FVector::DotProduct(M, Dir);
		const float C = M.SizeSquared() - Radius * Radius;
		const float Disc = B * B - C;
		if (Disc < 0.f) { return -1.f; }
		const float T = -B - FMath::Sqrt(Disc);
		return T >= 0.f ? T : (C <= 0.f ? 0.f : -1.f);
	}
}

float AAegisEnemyBase::ProcessPelletHit(const FHitResult& Hit, const FVector& ShotDirection, float Damage)
{
	// Flesh / machine hit: a small spray out of the wound (an armor plate catches the shot instead).
	auto Bleed = [this, &Hit, &ShotDirection, Damage](float Scale, float Cyber)
	{
		if (const UAegisGoreSettings* GS = EnemyData ? EnemyData->Gore.Get() : nullptr)
		{
			const float S = FMath::Max(GS->MinHitBurstStrength * Scale, GS->HitBurstStrength * FMath::Clamp(Damage / GS->HitDamageRef, 0.5f, 2.f) * Scale)
				* (bDead ? GS->CorpseBurstScale : 1.f);
			SpawnWoundFX(Hit.ImpactPoint, ShotDirection, S, Cyber);
			if (IsGoreAllowed())
			{
				if (UAegisGoreSubsystem* Gore = UAegisGoreSubsystem::Get(this, EnemyData->Gore))
				{
					Gore->SpawnExitSplatter(Hit.ImpactPoint, ShotDirection, S * EnemyData->BloodScale, Cyber >= 0.f ? Cyber : EnemyData->MachineShare,
						const_cast<AAegisEnemyBase*>(this));
					Gore->PlayFleshHit(Hit.ImpactPoint, S);
				}
				const_cast<AAegisEnemyBase*>(this)->AddBodyBlood(GS->BodyBloodPerHit * FMath::Clamp(Damage / GS->HitDamageRef, 0.5f, 2.f) * Scale);
				const_cast<AAegisEnemyBase*>(this)->AddBodyWound(Hit, FMath::Clamp(Damage / GS->HitDamageRef, 0.7f, 1.6f) * FMath::Max(Scale, 0.6f));
			}
		}
	};
	if (!bDead)
	{
		LastShotPoint = Hit.ImpactPoint;
		LastShotDir = ShotDirection.GetSafeNormal();
		LastShotTime = LocalTime;
		StartHitReact(Hit, ShotDirection, Damage);
	}
	if (bDead || Plates.IsEmpty() || !EnemyData || EnemyData->bPlatesFollowArmor)
	{
		Bleed(1.f, -1.f);
		return Damage;
	}
	// Plates and weak points are found by the shot's ray, not by collision: they sit on / in the hit volumes of the body.
	// The first one the ray enters in front of the surface it hit takes the shot.
	const FVector Dir = ShotDirection.GetSafeNormal();
	const FVector Start = Hit.TraceStart;
	const float MaxT = Hit.Distance + 60.f;   // plates sit inside the body hit volume: allow for its depth
	int32 BestIndex = INDEX_NONE;
	float BestT = TNumericLimits<float>::Max();
	bool bBestWeak = false;
	for (int32 i = 0; i < Plates.Num(); ++i)
	{
		const FPlateState& P = Plates[i];
		float T = -1.f;
		bool bWeak = false;
		if (!P.bBroken && P.Plate)
		{
			const FTransform& Tr = P.Plate->GetComponentTransform();
			const FVector Extent = P.Plate->GetStaticMesh() ? P.Plate->GetStaticMesh()->GetBounds().BoxExtent : FVector(50.f);
			T = RayBox(Tr.InverseTransformPosition(Start), Tr.InverseTransformVector(Dir), Extent);
		}
		else if (P.bBroken && P.Weak && P.Weak->IsVisible())
		{
			T = RaySphere(Start, Dir, P.Weak->GetComponentLocation(), EnemyData->WeakPointRadius);
			bWeak = true;
		}
		if (T >= 0.f && T <= MaxT && T < BestT)
		{
			BestT = T;
			BestIndex = i;
			bBestWeak = bWeak;
		}
	}
	if (BestIndex == INDEX_NONE)
	{
		Bleed(1.f, -1.f);
		return Damage;
	}
	FPlateState& P = Plates[BestIndex];
	if (bBestWeak)
	{
		PendingHitKind = EAegisHitKind::WeakPoint;
		if (EnemyData->Gore)
		{
			Bleed(EnemyData->Gore->WeakPointBurstScale, 0.9f);
		}
		// One hit kills: enough damage to pass armor and health. Never a boss: his weak point takes double damage
		// (20.12.2026: Frost, 4000 hp, died to one Wraith bullet right after his chest plate broke).
		return (EnemyData->bWeakPointKills && !BossComp) ? (GetHealth() + GetArmor() * 4.f + 1000.f) : Damage * 2.f;
	}
	// The plate takes the hit; a little of it still reaches the body.
	if (PendingHitKind < EAegisHitKind::Armor) { PendingHitKind = EAegisHitKind::Armor; }
	P.Health -= Damage;
	DropArmorShards(Damage, Start + Dir * BestT);
	SpawnArmorChips(Start + Dir * BestT, Dir, EnemyData->ArmorChipsPerHit);
	if (P.Health <= 0.f)
	{
		BreakPlate(BestIndex, ShotDirection);
	}
	return Damage * EnemyData->PlateDamagePassThrough;
}

void AAegisEnemyBase::BreakPlate(int32 Index, FVector ShotDirection)
{
	if (!Plates.IsValidIndex(Index) || Plates[Index].bBroken || !EnemyData)
	{
		return;
	}
	FPlateState& P = Plates[Index];
	P.bBroken = true;
	const FTransform T = P.Plate->GetComponentTransform();
	const FAegisArmorPlateDef& Def = EnemyData->ArmorPlates[P.Def];
	P.Plate->SetVisibility(false);
	P.Plate->SetCollisionEnabled(ECollisionEnabled::NoCollision);

	// The plate falls off as a physics piece, thrown out along the shot; its spot glows yellow (weak point).
	FActorSpawnParameters Params;
	Params.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
	if (AAegisGib* Gib = GetWorld()->SpawnActor<AAegisGib>(AAegisGib::StaticClass(), T.GetLocation(), T.Rotator(), Params))
	{
		FVector Out = (T.GetLocation() - GetActorLocation()).GetSafeNormal2D();
		const FVector Velocity = (ShotDirection.GetSafeNormal() * 0.5f + Out) * 380.f + FVector::UpVector * 280.f + GetVelocity();
		if (P.Look)
		{
			// The very plate that was worn flies off: same model, place, size and colour.
			const FTransform LookT = P.Look->GetComponentTransform();
			Gib->SetActorLocationAndRotation(LookT.GetLocation(), LookT.GetRotation());
			Gib->Launch(P.Look->GetStaticMesh(), LookT.GetScale3D(), Velocity, FMath::VRand() * 500.f, EnemyData->ShedPlateLifeTime);
			if (UStaticMeshComponent* Piece = Cast<UStaticMeshComponent>(Gib->GetRootComponent()))
			{
				Piece->SetMaterial(0, P.Look->GetMaterial(0));
			}
			P.Look->SetVisibility(false);
		}
		else
		{
			Gib->Launch(P.Plate->GetStaticMesh(), T.GetScale3D(), Velocity, FMath::VRand() * 500.f, EnemyData->ShedPlateLifeTime);
			Gib->SetTint(EnemyData->PlateColor);
		}
		Gib->Tags.Add(TEXT("ArmorPiece"));
	}
	P.Weak->SetVisibility(!EnemyData->bPlatesFollowArmor);
	if (UMaterialInstanceDynamic* M = Cast<UMaterialInstanceDynamic>(P.Weak->GetMaterial(0)))
	{
		M->SetVectorParameterValue(TEXT("Color"), EnemyData->WeakPointColor);
		M->SetScalarParameterValue(TEXT("Glow"), EnemyData->WeakPointGlow);
	}
	(void)Def;
	// A shed plate always gives one armor shard (blue pickup).
	if (ShardsDropped < EnemyData->MaxArmorShards)
	{
		if (UAegisLootSubsystem* Loot = GetWorld()->GetSubsystem<UAegisLootSubsystem>())
		{
			Loot->SpawnDrops({ EAegisLootType::ArmorShard }, T.GetLocation());
			++ShardsDropped;
		}
	}
	if (AAegisPlayerCharacter* Player = Cast<AAegisPlayerCharacter>(UGameplayStatics::GetPlayerPawn(this, 0)))
	{
		if (USoundBase* Snd = Player->GetFeelTuning()->PlateBreakSound.Get()) { UGameplayStatics::PlaySoundAtLocation(this, Snd, T.GetLocation()); }
	}
	UE_LOG(LogAegisGameplay, Log, TEXT("%s plate %s broke, weak point open (%d plates left)"), *GetName(), *Def.Id.ToString(), GetPlatesLeft());
	OnPlateBroken.Broadcast(Index, T.GetLocation());
}

void AAegisEnemyBase::SyncPlatesToArmor()
{
	const float MaxArmor = AbilitySystem ? AbilitySystem->GetNumericAttribute(UAegisAttributeSet_Vitals::GetMaxArmorAttribute()) : 0.f;
	if (Plates.IsEmpty() || MaxArmor <= 0.f) { return; }
	const float Lost = 1.f - FMath::Clamp(GetArmor() / MaxArmor, 0.f, 1.f);
	const int32 Want = GetArmor() <= KINDA_SMALL_NUMBER ? Plates.Num() : FMath::FloorToInt(Lost * Plates.Num() + 0.001f);
	int32 Broken = Plates.Num() - GetPlatesLeft();
	const FVector From = LocalTime - LastShotTime < 0.25 ? LastShotPoint : GetActorLocation();
	while (Broken < Want)
	{
		int32 Best = INDEX_NONE;
		float BestD = TNumericLimits<float>::Max();
		for (int32 i = 0; i < Plates.Num(); ++i)
		{
			if (Plates[i].bBroken || !Plates[i].Plate) { continue; }
			const float D = FVector::DistSquared(Plates[i].Plate->GetComponentLocation(), From);
			if (D < BestD) { BestD = D; Best = i; }
		}
		if (Best == INDEX_NONE) { break; }
		BreakPlate(Best, LastShotDir);
		++Broken;
	}
}

void AAegisEnemyBase::SpawnArmorChips(const FVector& Where, const FVector& Dir, int32 Count)
{
	if (Count <= 0 || LocalTime < NextChipTime || !GetWorld()) { return; }
	NextChipTime = LocalTime + 0.05;                               // a shotgun blast is one burst, not 8
	UStaticMesh* Cube = LoadObject<UStaticMesh>(nullptr, TEXT("/Engine/BasicShapes/Cube.Cube"));
	if (!Cube) { return; }
	FActorSpawnParameters Params;
	Params.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
	const FVector Back = -Dir.GetSafeNormal();
	for (int32 i = 0; i < Count; ++i)
	{
		if (AAegisGib* Gib = GetWorld()->SpawnActor<AAegisGib>(AAegisGib::StaticClass(), Where + Back * 6.f, FRotator(FMath::FRandRange(0.f, 360.f), FMath::FRandRange(0.f, 360.f), 0.f), Params))
		{
			const FVector V = (Back + FMath::VRand() * 0.8f + FVector(0, 0, 0.6f)).GetSafeNormal() * FMath::FRandRange(250.f, 520.f);
			if (EnemyData->ArmorChipMeshes.Num() > 0 && EnemyData->ArmorChipMeshes[i % EnemyData->ArmorChipMeshes.Num()])
			{
				UStaticMesh* Chip = EnemyData->ArmorChipMeshes[FMath::RandHelper(EnemyData->ArmorChipMeshes.Num())].Get();
				if (!Chip) { Chip = EnemyData->ArmorChipMeshes[i % EnemyData->ArmorChipMeshes.Num()].Get(); }
				const float Longest = FMath::Max(Chip->GetBounds().BoxExtent.GetMax() * 2.f, 1.f);
				Gib->Launch(Chip, FVector(EnemyData->ArmorChipSize * FMath::FRandRange(0.6f, 1.4f) / Longest), V, FMath::VRand() * 900.f, EnemyData->ArmorChipLifeTime);
			}
			else
			{
				const float S = EnemyData->ArmorChipSize * FMath::FRandRange(0.6f, 1.4f) / 100.f;
				Gib->Launch(Cube, FVector(S, S * 1.6f, S * 0.35f), V, FMath::VRand() * 900.f, EnemyData->ArmorChipLifeTime);
				Gib->SetTint(EnemyData->PlateColor);
			}
			Gib->Tags.Add(TEXT("ArmorPiece"));
			++ArmorChipsSpawned;
		}
	}
}

void AAegisEnemyBase::UpdateWeakPoints()
{
	if (Plates.IsEmpty() || !EnemyData)
	{
		return;
	}
	// Weak points pulse (GDD feel: the glowing yellow spot reads at a glance).
	const float Pulse = 0.7f + 0.3f * FMath::Sin(static_cast<float>(LocalTime) * 9.f);
	for (FPlateState& P : Plates)
	{
		if (P.bBroken && P.Weak && P.Weak->IsVisible())
		{
			if (bDead)
			{
				P.Weak->SetVisibility(false);
				continue;
			}
			if (UMaterialInstanceDynamic* M = Cast<UMaterialInstanceDynamic>(P.Weak->GetMaterial(0)))
			{
				M->SetScalarParameterValue(TEXT("Glow"), EnemyData->WeakPointGlow * Pulse);
			}
		}
	}
}

void AAegisEnemyBase::DropArmorShards(float Damage, const FVector& Location)
{
	if (!EnemyData || EnemyData->DamagePerArmorShard <= 0.f || Damage <= 0.f || ShardsDropped >= EnemyData->MaxArmorShards)
	{
		return;
	}
	// Shards fall off while the armor / plate is shot (GDD §4.4 shards): one per DamagePerArmorShard of damage.
	ShardDamageBank += Damage;
	while (ShardDamageBank >= EnemyData->DamagePerArmorShard && ShardsDropped < EnemyData->MaxArmorShards)
	{
		ShardDamageBank -= EnemyData->DamagePerArmorShard;
		if (UAegisLootSubsystem* Loot = GetWorld()->GetSubsystem<UAegisLootSubsystem>())
		{
			Loot->SpawnDrops({ EAegisLootType::ArmorShard }, Location);
			++ShardsDropped;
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

void AAegisEnemyBase::HoldForExecution(float Seconds)
{
	if (bDead || bBeingExecuted) { return; }
	if (!bGloryStaggered) { BeginGloryStagger(); }
	StaggerEndTime = FMath::Max(StaggerEndTime, LocalTime + Seconds);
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

void AAegisEnemyBase::ApplyEmpStun(float Duration, FVector PushVelocity, UNiagaraSystem* SparkFX)
{
	if (bDead || bBeingExecuted || Duration <= 0.f) { return; }
	EmpSpark = SparkFX;
	EmpEnd = FMath::Max(EmpEnd, LocalTime + Duration);
	NextEmpSpark = LocalTime;
	CancelAttack();
	if (IsChaining()) { CancelChain(); }
	if (BossComp) { return; }   // a boss only loses its swing
	// A stagger for every class (EMP fries the suit), not a glory stagger: no execution window.
	if (!bGloryStaggered)
	{
		StaggerEndTime = FMath::Max(StaggerEndTime, LocalTime + Duration);
		SetStaggerTag(true);
		OnStaggered.Broadcast(Duration, false);
	}
	if (!PushVelocity.IsNearlyZero()) { LaunchCharacter(PushVelocity, true, true); }
}

void AAegisEnemyBase::UpdateEmp()
{
	if (LocalTime >= EmpEnd || bDead || !EmpSpark || LocalTime < NextEmpSpark || !GetMesh()) { return; }
	NextEmpSpark = LocalTime + FMath::FRandRange(0.08f, 0.25f);
	static const FName Bones[] = { TEXT("head"), TEXT("spine_03"), TEXT("hand_l"), TEXT("hand_r"), TEXT("pelvis"), TEXT("calf_l"), TEXT("calf_r") };
	const FName Bone = Bones[FMath::RandRange(0, UE_ARRAY_COUNT(Bones) - 1)];
	const FVector At = GetMesh()->DoesSocketExist(Bone) ? GetMesh()->GetSocketLocation(Bone) : GetActorLocation();
	if (AegisShotFX::Burst(GetWorld(), TEXT("EmpSpark"), At, FMath::VRand(), 34.f) > 0) { return; }
	UNiagaraFunctionLibrary::SpawnSystemAtLocation(this, EmpSpark, At, FRotator(FMath::FRandRange(-90.f, 90.f), FMath::FRandRange(0.f, 360.f), 0.f),
		FVector(0.5f), true, true, ENCPoolMethod::AutoRelease);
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
	bHasExecFacing = false;
	BlowsTaken = 0;
	// The executioner stands closer than the capsules allow (hands on the body): no pushing apart meanwhile.
	GetCapsuleComponent()->SetCollisionResponseToChannel(ECC_Pawn, ECR_Ignore);
	CancelAttack();
	GetCharacterMovement()->StopMovementImmediately();
}

void AAegisEnemyBase::SetExecutionFacing(const FVector& Dir)
{
	if (Dir.IsNearlyZero())
	{
		return;
	}
	bHasExecFacing = true;
	ExecFacingYaw = Dir.Rotation().Yaw;
	// The AI must not turn the body back to its focus meanwhile.
	if (AAIController* AI = Cast<AAIController>(GetController()))
	{
		for (int32 P = 0; P <= EAIFocusPriority::LastFocusPriority; ++P)
		{
			AI->ClearFocus(P);
		}
	}
}

void AAegisEnemyBase::ReactToBlow(FName Bone, const FVector& Dir, float Strength)
{
	if (bDead || !EnemyData)
	{
		return;
	}
	++BlowsTaken;
	USkeletalMeshComponent* SkelMesh = GetMesh();
	FVector At = GetActorLocation() + FVector(0.f, 0.f, 40.f);
	if (bUsesCharacterMesh && SkelMesh && SkelMesh->GetBoneIndex(Bone) != INDEX_NONE)
	{
		At = SkelMesh->GetBoneLocation(Bone);
	}
	SpawnWoundFX(At, Dir, Strength);
	// A blow travelling along the body's facing comes from behind.
	const bool bFromBehind = FVector::DotProduct(GetActorForwardVector().GetSafeNormal2D(), Dir.GetSafeNormal2D()) > 0.2f;
	UAnimMontage* Montage = bFromBehind ? EnemyData->GloryHitBackMontage : EnemyData->GloryHitFrontMontage;
	UAnimInstance* Anim = SkelMesh ? SkelMesh->GetAnimInstance() : nullptr;
	// Held by the player: the move's Body keys do the jolts, a full-body flinch would throw it out of the hands.
	if (Montage && Anim && bUsesCharacterMesh && !bHeldInExecution)
	{
		const float Rate = FMath::Clamp(0.9f + 0.25f * Strength, 0.8f, 1.6f);
		Anim->Montage_Play(Montage, Rate);
		ReactEndTime = LocalTime + Montage->GetPlayLength() / Rate * 0.85f;
		ShownAnimAction = 255;   // the stagger loop is set again when the flinch ends
	}
}

bool AAegisEnemyBase::IsGoreAllowed() const
{
	return CVarAegisGore.GetValueOnGameThread() > 0 && !UAegisAccessibilityLibrary::Get()->bViolenceFilter && bUsesCharacterMesh;
}

void AAegisEnemyBase::SpawnWoundFX(const FVector& Location, const FVector& Dir, float Strength, float CyberShareOverride) const
{
	if (!EnemyData || !GetWorld())
	{
		return;
	}
	const FVector N = Dir.IsNearlyZero() ? FVector::UpVector : Dir.GetSafeNormal();
	if (UAegisGoreSubsystem* Gore = UAegisGoreSubsystem::Get(this, EnemyData->Gore))
	{
		if (IsGoreAllowed())
		{
			Gore->SpawnBurst(Location, N, Strength * EnemyData->BloodScale, CyberShareOverride >= 0.f ? CyberShareOverride : EnemyData->MachineShare);
		}
		else
		{
			Gore->SpawnSparks(Location, N, Strength);
		}
		return;
	}
	if (!EnemyData->GibFX)
	{
		return;
	}
	if (UNiagaraComponent* FX = UNiagaraFunctionLibrary::SpawnSystemAtLocation(GetWorld(), EnemyData->GibFX, Location, N.Rotation(),
		FVector(FMath::Clamp(Strength, 0.4f, 2.f)), /*bAutoDestroy*/ true, /*bAutoActivate*/ false))
	{
		UNiagaraDataInterfaceArrayFunctionLibrary::SetNiagaraArrayPosition(FX, TEXT("User.ImpactPositions"), { Location });
		UNiagaraDataInterfaceArrayFunctionLibrary::SetNiagaraArrayVector(FX, TEXT("User.ImpactNormals"), { N });
		FX->SetVariableInt(TEXT("User.NumberOfHits"), 1);
		FX->SetVariablePosition(TEXT("User.MuzzlePosition"), Location - N * 100.f);
		FX->Activate(true);
	}
}

bool AAegisEnemyBase::SeverLimb(FName Bone, FVector Dir, float SpeedScale)
{
	if (CVarAegisGore.GetValueOnGameThread() <= 0 || UAegisAccessibilityLibrary::Get()->bViolenceFilter || !EnemyData || !bUsesCharacterMesh)
	{
		return false;
	}
	USkeletalMeshComponent* SkelMesh = GetMesh();
	if (!SkelMesh)
	{
		return false;
	}
	// The bone itself or the nearest limb root above it (lowerarm_l -> upperarm_l).
	const FAegisGibPiece* Piece = nullptr;
	for (FName B = Bone; B != NAME_None && !Piece; B = SkelMesh->GetParentBone(B))
	{
		Piece = EnemyData->GibPieces.FindByPredicate([B](const FAegisGibPiece& P) { return P.Bone == B && P.Mesh; });
	}
	if (!Piece || DetachedLimbs.Contains(Piece->Bone))
	{
		return false;
	}
	const FName Limb = Piece->Bone;
	const FTransform BoneTransform = SkelMesh->GetSocketTransform(Limb, RTS_World);
	SkelMesh->HideBoneByName(Limb, PBO_Term);
	if (BloodShell) { BloodShell->HideBoneByName(Limb, PBO_Term); }
	if (HeadActor && Limb == EnemyData->HeadBone) { HeadActor->SetActorHiddenInGame(true); }
	DetachedLimbs.Add(Limb);
	Dir = Dir.IsNearlyZero() ? FVector::UpVector : Dir.GetSafeNormal();
	FActorSpawnParameters Params;
	Params.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
	AAegisGib* Gib = GetWorld()->SpawnActor<AAegisGib>(AAegisGib::StaticClass(), BoneTransform.GetLocation(), BoneTransform.Rotator(), Params);
	if (Gib)
	{
		const FVector Velocity = (Dir * EnemyData->GibSpeed + FVector::UpVector * EnemyData->GibUpSpeed) * SpeedScale + GetVelocity();
		Gib->Launch(Piece->Mesh, BoneTransform.GetScale3D(), Velocity, FMath::VRand() * EnemyData->GibSpin, EnemyData->GibLifeTime);
	}
	LastGib = Gib;
	DressCut(Limb, BoneTransform, Dir, Gib);
	UE_LOG(LogAegisGameplay, Log, TEXT("%s lost %s"), *GetName(), *Limb.ToString());
	return true;
}

void AAegisEnemyBase::DressCut(FName Limb, const FTransform& BoneTransform, const FVector& Dir, AAegisGib* Gib)
{
	USkeletalMeshComponent* SkelMesh = GetMesh();
	const UAegisGoreSettings* GS = EnemyData ? EnemyData->Gore.Get() : nullptr;
	UAegisGoreSubsystem* Gore = UAegisGoreSubsystem::Get(this, GS);
	const FVector Cut = BoneTransform.GetLocation();
	const bool bHead = Limb.ToString().Contains(TEXT("head"));
	const FName Parent = SkelMesh->GetParentBone(Limb);
	// Outward: along the lost limb (shoulder -> elbow, hip -> knee); for the head, up the neck.
	FVector Out = FVector::ZeroVector;
	if (bHead)
	{
		Out = Parent != NAME_None ? Cut - SkelMesh->GetBoneLocation(Parent) : FVector::ZeroVector;
	}
	else
	{
		float Best = 0.f;
		for (int32 i = 0; i < SkelMesh->GetNumBones(); ++i)
		{
			const FName B = SkelMesh->GetBoneName(i);
			if (SkelMesh->GetParentBone(B) == Limb)
			{
				const FVector D = SkelMesh->GetBoneLocation(B) - Cut;
				if (D.SizeSquared() > Best)
				{
					Best = D.SizeSquared();
					Out = D;
				}
			}
		}
	}
	Out = Out.IsNearlyZero() ? FVector::UpVector : Out.GetSafeNormal();
	const float Cyber = EnemyData->MachineShare;
	SpawnWoundFX(Cut, (Out + Dir * 0.6f).GetSafeNormal(), bHead ? 2.2f : 1.6f);
	if (!Gore || !IsGoreAllowed())
	{
		return;
	}
	const float Radius = bHead ? GS->NeckCapRadius : (Limb.ToString().Contains(TEXT("thigh")) ? GS->LegCapRadius : GS->ArmCapRadius);
	UStaticMesh* CapMesh = bHead && GS->NeckCap ? GS->NeckCap.Get() : GS->StumpCap.Get();
	auto MakeCap = [this, CapMesh, Radius](USceneComponent* Parent, FName Socket, const FVector& At, const FVector& Normal) -> UStaticMeshComponent*
	{
		if (!CapMesh || !Parent)
		{
			return nullptr;
		}
		UStaticMeshComponent* Cap = NewObject<UStaticMeshComponent>(Parent->GetOwner());
		Cap->SetStaticMesh(CapMesh);
		Cap->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		Cap->SetGenerateOverlapEvents(false);
		Cap->SetCastShadow(false);
		Cap->SetWorldLocationAndRotation(At, FRotationMatrix::MakeFromZ(Normal).ToQuat());
		Cap->SetWorldScale3D(FVector(Radius / FMath::Max(1.f, CapMesh->GetBounds().BoxExtent.X)));
		Cap->AttachToComponent(Parent, FAttachmentTransformRules::KeepWorldTransform, Socket);
		Cap->RegisterComponent();
		Parent->GetOwner()->AddInstanceComponent(Cap);
		return Cap;
	};
	// Body side: on the parent bone (the lost bone's bodies are gone), a little inside the cut.
	if (UStaticMeshComponent* Stump = MakeCap(SkelMesh, Parent, Cut - Out * 1.5f, Out))
	{
		++GoreCaps;
		Gore->StartStream(Stump, NAME_None, FVector::UpVector, false, GS->StumpStreamTime, bHead ? 1.5f : 1.f, Cyber);
	}
	// Piece side.
	if (Gib && Gib->GetPiece())
	{
		if (UStaticMeshComponent* End = MakeCap(Gib->GetPiece(), NAME_None, Cut + Out * 0.5f, -Out))
		{
			Gore->StartStream(End, NAME_None, FVector::UpVector, false, GS->PieceStreamTime, 0.6f, Cyber);
		}
	}
	// Chunks of meat / machine.
	ThrowChunks(Cut, (Out + Dir).GetSafeNormal(), GS->ChunksPerCut + (bHead ? GS->ChunksPerHead : 0), GS->ChunkSpeed, 55.f);
	// A glory kill plays its own rip / pop sounds.
	if (!bBeingExecuted)
	{
		if (USoundBase* Sound = bHead ? GS->HeadOffSound.Get() : GS->LimbOffSound.Get())
		{
			UGameplayStatics::PlaySoundAtLocation(this, Sound, Cut);
		}
	}
}

void AAegisEnemyBase::ThrowChunks(const FVector& From, const FVector& Dir, int32 Chunks, float Speed, float ConeDegrees)
{
	const UAegisGoreSettings* GS = EnemyData ? EnemyData->Gore.Get() : nullptr;
	if (!GS || !IsGoreAllowed()) { return; }
	const float Cyber = EnemyData->MachineShare;
	FActorSpawnParameters Params;
	Params.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
	for (int32 i = 0; i < Chunks; ++i)
	{
		const bool bCyber = FMath::FRand() < Cyber;
		const TArray<TObjectPtr<UStaticMesh>>& Set = bCyber && GS->CyberChunks.Num() > 0 ? GS->CyberChunks : GS->FleshChunks;
		if (Set.Num() == 0)
		{
			break;
		}
		const FVector At = From + FMath::VRand() * 3.f;
		if (AAegisGib* Chunk = GetWorld()->SpawnActor<AAegisGib>(AAegisGib::StaticClass(), At, FMath::VRand().Rotation(), Params))
		{
			const FVector V = FMath::VRandCone(Dir, FMath::DegreesToRadians(ConeDegrees)) * Speed * FMath::FRandRange(0.5f, 1.2f)
				+ FVector(0.f, 0.f, 160.f) + GetVelocity();
			Chunk->Tags.Add(TEXT("GoreChunk"));
			Chunk->Launch(Set[FMath::RandRange(0, Set.Num() - 1)], FVector(FMath::FRandRange(0.55f, 1.05f)), V, FMath::VRand() * 720.f, GS->ChunkLife);
		}
	}
}

void AAegisEnemyBase::FinishGloryKill(AActor* Executor)
{
	Die(Executor, EAegisKillType::GloryKill);
}

bool AAegisEnemyBase::CanBeTakenDown() const
{
	return !bDead && !BossComp && !bBeingExecuted && !bGloryStaggered && !IsStaggered()
		&& (!Detection || Detection->GetAlarmState() != EAegisAlarmState::Combat);
}

void AAegisEnemyBase::FinishStealthTakedown(AActor* Executor)
{
	Die(Executor, EAegisKillType::StealthTakedown);
}

FVector AAegisEnemyBase::GetExecutionBonePoint(FName Bone) const
{
	const USkeletalMeshComponent* SkelMesh = GetMesh();
	const USkeletalMesh* Asset = SkelMesh ? SkelMesh->GetSkeletalMeshAsset() : nullptr;
	const int32 Index = Asset ? Asset->GetRefSkeleton().FindBoneIndex(Bone) : INDEX_NONE;
	if (Index == INDEX_NONE || !EnemyData) { return GetActorLocation(); }
	FTransform T = FTransform::Identity;
	for (int32 i = Index; i != INDEX_NONE; i = Asset->GetRefSkeleton().GetParentIndex(i)) { T *= Asset->GetRefSkeleton().GetRefBonePose()[i]; }
	const FTransform MeshToActor(FRotator(0.f, EnemyData->MeshYaw, 0.f), EnemyData->MeshOffset, SkelMesh->GetRelativeScale3D());
	// Fighters stand a little bent forward and lower than the reference pose.
	return GetActorTransform().TransformPosition(MeshToActor.TransformPosition(T.GetLocation()) + FVector(12.f, 0.f, -6.f));
}

void AAegisEnemyBase::SetExecutionBody(const FVector& ExecutorLocation, const FVector& Offset, const FRotator& Turn)
{
	USkeletalMeshComponent* SkelMesh = GetMesh();
	if (bDead || !SkelMesh || !EnemyData || !bUsesCharacterMesh) { return; }
	if (!bHeldInExecution) { ExecFrameYaw = (GetActorLocation() - ExecutorLocation).GetSafeNormal2D().Rotation().Yaw; }
	bHeldInExecution = true;
	const FQuat Frame = FRotator(0.f, ExecFrameYaw, 0.f).Quaternion();
	const FQuat Q = Frame * Turn.Quaternion() * Frame.Inverse();
	const FTransform Base = FTransform(FRotator(0.f, EnemyData->MeshYaw, 0.f), EnemyData->MeshOffset) * FTransform(GetActorQuat(), GetActorLocation());
	const FVector Feet = GetActorLocation() - FVector(0.f, 0.f, GetCapsuleComponent()->GetScaledCapsuleHalfHeight());
	SkelMesh->SetWorldLocationAndRotation(Feet + Q.RotateVector(Base.GetLocation() - Feet) + Frame.RotateVector(Offset), Q * Base.GetRotation());
}

bool AAegisEnemyBase::CanFallInExecution(bool bOnFace) const
{
	return bUsesCharacterMesh && EnemyData && GetMesh() && GetMesh()->GetAnimInstance() && (bOnFace ? EnemyData->GloryFallFaceMontage : EnemyData->GloryFallBackMontage);
}

bool AAegisEnemyBase::FallInExecution(bool bOnFace, float TimeToFloor)
{
	if (bDead || !CanFallInExecution(bOnFace)) { return false; }
	UAnimMontage* Montage = bOnFace ? EnemyData->GloryFallFaceMontage : EnemyData->GloryFallBackMontage;
	// The section "Floor" marks the moment the body lies; the rate brings it there in time.
	const int32 Section = Montage->GetSectionIndex(TEXT("Floor"));
	const float Lies = Section != INDEX_NONE ? Montage->GetAnimCompositeSection(Section).GetTime() : Montage->GetPlayLength();
	// "Go" = where the animation really starts to tip over (some stand and sway for half a second first).
	const int32 GoSection = Montage->GetSectionIndex(TEXT("Go"));
	const float Go = GoSection != INDEX_NONE ? Montage->GetAnimCompositeSection(GoSection).GetTime() : 0.f;
	GetMesh()->GetAnimInstance()->Montage_Play(Montage, FMath::Clamp((Lies - Go) / FMath::Max(0.05f, TimeToFloor), 0.3f, 6.f), EMontagePlayReturnType::MontageLength, Go);
	ReactEndTime = LocalTime + 30.0;   // it stays down until it is dead
	bDownInExecution = true;
	return true;
}

void AAegisEnemyBase::FallDying(float TimeToFloor, float BodyBloodAmount, float WoundBlood)
{
	if (!FallInExecution(false, TimeToFloor)) { return; }
	ReactEndTime = LocalTime + 3600.0;   // the scene decides when it ends
	if (VoiceAudio) { VoiceAudio->Stop(); }
	StopHitReact();
	// The player comes to stand right over him: nothing of him may push the player away.
	for (UPrimitiveComponent* C : TInlineComponentArray<UPrimitiveComponent*>(this)) { C->SetCollisionResponseToChannel(ECC_Pawn, ECR_Ignore); }
	if (const UAegisGoreSettings* GS = EnemyData->Gore.Get())
	{
		AddBodyBlood(BodyBloodAmount);
		SpawnWoundFX(GetMesh()->GetBoneLocation(TEXT("spine_03")), GetActorForwardVector(), WoundBlood);
		if (GS->PoolDelay > 0.f && IsGoreAllowed()) { BleedOut(EnemyData->BloodScale * 0.65f, 0); }
	}
}

void AAegisEnemyBase::RestOnFloor(float DeltaSeconds)
{
	USkeletalMeshComponent* SkelMesh = GetMesh();
	if (bDead || !SkelMesh || !EnemyData || !bUsesCharacterMesh) { return; }
	// The falls were made for slimmer bodies: half the thickness of a body part above its bone, on a character of 1.80 m.
	static const TPair<FName, float> Parts[] = {
		{ TEXT("pelvis"), 13.f }, { TEXT("spine_02"), 13.f }, { TEXT("spine_04"), 13.f }, { TEXT("head"), 9.f }, { TEXT("thigh_l"), 9.f }, { TEXT("thigh_r"), 9.f },
		{ TEXT("calf_l"), 7.f }, { TEXT("calf_r"), 7.f }, { TEXT("upperarm_l"), 5.f }, { TEXT("upperarm_r"), 5.f }, { TEXT("lowerarm_l"), 4.f }, { TEXT("lowerarm_r"), 4.f } };
	const FVector Rel = SkelMesh->GetRelativeLocation();
	const float Now = Rel.Z - EnemyData->MeshOffset.Z;
	const float FloorZ = GetActorLocation().Z - GetCapsuleComponent()->GetScaledCapsuleHalfHeight();
	const float Size = SkelMesh->GetRelativeScale3D().Z / 1.8f;
	float Want = 0.f;
	for (const TPair<FName, float>& P : Parts)
	{
		if (SkelMesh->GetBoneIndex(P.Key) == INDEX_NONE) { continue; }
		Want = FMath::Max(Want, FloorZ + P.Value * Size - (SkelMesh->GetBoneLocation(P.Key).Z - Now));
	}
	// Up at once, back down slowly: no jitter while he breathes.
	const float Next = Want > Now ? Want : FMath::FInterpConstantTo(Now, Want, DeltaSeconds, 45.f);
	if (!FMath::IsNearlyEqual(Next, Now, 0.05f)) { SkelMesh->SetRelativeLocation(FVector(Rel.X, Rel.Y, EnemyData->MeshOffset.Z + Next)); }
}

void AAegisEnemyBase::PlayDyingLoop(UAnimMontage* Montage)
{
	UAnimInstance* Anim = GetMesh() ? GetMesh()->GetAnimInstance() : nullptr;
	if (!bDead && Montage && Anim) { Anim->Montage_Play(Montage); }
}

void AAegisEnemyBase::FinishDying(AActor* Killer, const FVector& Dir)
{
	if (bDead) { return; }
	if (!Dir.IsNearlyZero())
	{
		SetRagdollDirection(Dir);
		BurstHead(Dir);
	}
	Die(Killer, EAegisKillType::Normal, !Dir.IsNearlyZero());
}

void AAegisEnemyBase::AbortGloryKill()
{
	if (ReactEndTime > LocalTime && GetMesh() && GetMesh()->GetAnimInstance()) { GetMesh()->GetAnimInstance()->Montage_Stop(0.2f); }
	bHeldInExecution = false;
	bBeingExecuted = false;
	bDownInExecution = false;
	if (bUsesCharacterMesh && EnemyData && GetMesh()) { GetMesh()->SetRelativeLocationAndRotation(EnemyData->MeshOffset, FRotator(0.f, EnemyData->MeshYaw, 0.f)); }
	bHasExecFacing = false;
	ReactEndTime = -1.0;
	ShownAnimAction = 255;
	GetCapsuleComponent()->SetCollisionResponseToChannel(ECC_Pawn, ECR_Block);
}

// ---------------------------------------------------------------- Attack

bool AAegisEnemyBase::StartAttack(AActor* Target)
{
	if (bBuried || UAegisPlayerFreezeComponent::HoldsFire(GetWorld())) { return false; }
	if (bDead || !EnemyData || !Target || IsStaggered() || IsAttacking() || IsChaining())
	{
		return false;
	}
	// Review 14.12 #5: a boss attack and the generic melee / ranged attack never run at the same time.
	if (BossComp && BossComp->IsAttackAnimating())
	{
		return false;
	}
	// GDD 7.3: in the sandstorm nobody shoots at what is farther away than he can see.
	if (EnemyData->bRangedAttack && FVector::Dist(GetActorLocation(), Target->GetActorLocation()) > AAegisSandstorm::GetSightLimit(GetWorld(), GetActorLocation()) * 1.1f)
	{
		return false;
	}
	AttackTarget = Target;
	AttackPhase = EAegisAttackPhase::Telegraph;
	AttackPhaseEndTime = LocalTime + GetAttackTelegraphTime();
	if (!EnemyData->bRangedAttack) { PlayVoice(EnemyData->AttackSound); }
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
			UAegisSubtitleSubsystem::CaptionSound(this, CombatTuning, TEXT("AttackTelegraph"));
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
	return EnemyData && EnemyData->bChainPull && !UAegisPlayerFreezeComponent::HoldsFire(GetWorld()) && !bDead && !IsStaggered() && !bGloryStaggered && !bBeingExecuted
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
		UAegisSubtitleSubsystem::CaptionSound(this, CombatTuning, TEXT("ChainWindup"));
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
	if (EnemyData->ChainLinkMesh)
	{
		// Real links instead of the glowing line (GDD 21.8: Malik's hook).
		ChainLine->SetVisibility(false);
		if (!ChainLinks)
		{
			ChainLinks = NewObject<UAegisChainComponent>(this, TEXT("ChainLinks"));
			ChainLinks->SetupAttachment(RootComponent);
			ChainLinks->RegisterComponent();
			ChainLinks->Setup(EnemyData->ChainLinkMesh, nullptr, EnemyData->ChainLinkLength, EnemyData->ChainLinkScale);
			ChainLinks->SetTip(EnemyData->ChainHookMesh);
		}
		const float Far = FVector::Dist(GetChainStart(), ChainHead);
		if (bShow) { ChainLinks->Draw(GetChainStart(), ChainHead, ChainPhase == EAegisChainPhase::Pull ? 0.f : Far * 0.05f, ChainPhase == EAegisChainPhase::Pull ? 0.f : FMath::Min(26.f, Far * 0.03f)); }
		else if (!bDead && ChainPhase == EAegisChainPhase::Windup)
		{
			// The hook hangs from his fist and swings faster and faster.
			const float Left = FMath::Max(0.f, static_cast<float>(ChainPhaseEndTime - LocalTime)), Q = 1.f - FMath::Clamp(Left / FMath::Max(0.1f, EnemyData->ChainWindupTime), 0.f, 1.f);
			const FVector Hand = GetChainStart();
			const float A = Q * Q * 15.f;
			ChainHead = Hand + GetActorForwardVector() * (FMath::Sin(A) * 62.f * Q) + GetActorRightVector() * (FMath::Cos(A) * 24.f * Q) - FVector(0, 0, FMath::Min(92.f, FMath::Max(30.f, Hand.Z - GetActorLocation().Z + GetSimpleCollisionHalfHeight() - 34.f)) * (1.f - 0.35f * Q));
			ChainLinks->Draw(Hand, ChainHead, 0.f, 0.f);
		}
		else if (ChainLinks->GetLinkCount() > 0) { ChainLinks->Clear(); }
		return;
	}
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
	UAegisSubtitleSubsystem::CaptionSound(this, CombatTuning, TEXT("OffScreenShot"));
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
	FVector Gun;
	if (BossComp && BossComp->GetGunMuzzle(Gun)) { return Gun; }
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
		const float Telegraph = FMath::Max(GetAttackTelegraphTime(), 0.01f);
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
	if (D->Special.RangedMode == EAegisRangedMode::Mortar)
	{
		// GDD §5.3: a marked ground strike where the target is about to be.
		const FAegisEnemySpecial& S = D->Special;
		FVector Where = Target->GetActorLocation() + Target->GetVelocity() * S.MortarFlightTime * S.MortarLead;
		FHitResult Ground;
		if (GetWorld()->LineTraceSingleByChannel(Ground, Where + FVector(0, 0, 200), Where - FVector(0, 0, 800), ECC_Visibility)) { Where = Ground.ImpactPoint; }
		if (AAegisMortarShell* Shell = GetWorld()->SpawnActor<AAegisMortarShell>(AAegisMortarShell::StaticClass(), Where, FRotator::ZeroRotator))
		{
			Shell->Init(this, Where, S.MortarFlightTime, S.MortarRadius, D->RangedDamage * DamageMultiplier, D->RangedDamageType, S.MortarColor);
		}
		if (D->ShotSound) { UGameplayStatics::PlaySoundAtLocation(this, D->ShotSound, Muzzle); }
		OnAttackStrike.Broadcast(false);
		return;
	}
	if (D->Special.RangedMode == EAegisRangedMode::Beam && Abilities)
	{
		Abilities->StartBeam(Target);
		if (D->ShotSound) { UGameplayStatics::PlaySoundAtLocation(this, D->ShotSound, Muzzle); }
		OnAttackStrike.Broadcast(false);
		return;
	}
	// GDD §21.12: flash, streak and impact in the colour of the damage (Enemy_Kinetic, Enemy_Energy, ...).
	FString DamageLeaf = D->RangedDamageType.ToString();
	DamageLeaf.Split(TEXT("."), nullptr, &DamageLeaf, ESearchCase::CaseSensitive, ESearchDir::FromEnd);
	const FName FxId(*(TEXT("Enemy_") + DamageLeaf));
	const FVector AimDir = (AimPoint - Muzzle).GetSafeNormal();
	const FVector ShotDir = FMath::VRandCone(AimDir, FMath::DegreesToRadians(D->RangedSpreadDegrees));
	FVector End;
	const bool bHit = TraceShot(Muzzle, ShotDir, Target, End);
	if (!bHit)
	{
		// A shot that missed the player can still set off a barrel.
		FHitResult Prop;
		FCollisionQueryParams PropQ(SCENE_QUERY_STAT(AegisEnemyShotProp), false, this);
		PropQ.bReturnPhysicalMaterial = true;
		if (GetWorld()->LineTraceSingleByChannel(Prop, End - ShotDir * 30.f, End + ShotDir * 10.f, ECC_Visibility, PropQ))
		{
			if (UAegisBulletHoleSubsystem* Holes = UAegisBulletHoleSubsystem::Get(this)) { Holes->AddHole(Prop, ShotDir); }
			if (!Cast<APawn>(Prop.GetActor())) { AegisShotFX::Impact(GetWorld(), Prop, ShotDir, FxId); }
			AAegisBreakableProp::HitByTrace(Prop, EnemyData->RangedDamage, ShotDir, true);
		}
	}

	if (bHit)
	{
		++RangedHits;
		UAegisDamageLibrary::ApplyDamage(this, Target, D->RangedDamage * DamageMultiplier, D->RangedDamageType);
	}
	if (D->ShotSound)
	{
		UGameplayStatics::PlaySoundAtLocation(this, D->ShotSound, Muzzle);
	}

	if (AegisShotFX::Muzzle(GetWorld(), FxId, Muzzle, ShotDir) > 0)
	{
		AegisShotFX::Tracer(GetWorld(), FxId, Muzzle, End);
	}
	else if (D->TracerFX)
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

float AAegisEnemyBase::GetDamageTakenMultiplierFrom(const AActor* Source) const
{
	if (bBuried) { return 0.f; }
	float M = GetDamageTakenMultiplier();
	if (BossComp) { M *= BossComp->GetDamageGate(); }
	for (const TPair<TWeakObjectPtr<const UObject>, float>& P : ExternalMultipliers)
	{
		if (P.Key.IsValid()) { M = FMath::Min(M, P.Value); }   // a dome and a bond do not stack: the stronger one counts
	}
	if (EnemyData && EnemyData->Special.FrontShieldHalfAngle > 0.f && Source && !bPowerBlow)   // a close shotgun blast breaks through
	{
		const FVector To = (Source->GetActorLocation() - GetActorLocation()).GetSafeNormal2D();
		const float Cos = FVector::DotProduct(GetActorForwardVector().GetSafeNormal2D(), To);
		if (Cos >= FMath::Cos(FMath::DegreesToRadians(EnemyData->Special.FrontShieldHalfAngle)))
		{
			M *= EnemyData->Special.FrontShieldDamageMultiplier;
		}
	}
	return M;
}

void AAegisEnemyBase::SetExternalDamageMultiplier(const UObject* Key, float Mult) { ExternalMultipliers.Add(Key, Mult); }
void AAegisEnemyBase::ClearExternalDamageMultiplier(const UObject* Key) { ExternalMultipliers.Remove(Key); }
void AAegisEnemyBase::ClearExternalDamageMultipliers() { ExternalMultipliers.Reset(); }

float AAegisEnemyBase::HealHealth(float Amount)
{
	if (bDead || Amount <= 0.f) { return 0.f; }
	const float Old = GetHealth();
	const float New = FMath::Min(GetMaxHealth(), Old + Amount);
	AbilitySystem->SetNumericAttributeBase(UAegisAttributeSet_Vitals::GetHealthAttribute(), New);
	return New - Old;
}

void AAegisEnemyBase::SetBuried(bool bInBuried)
{
	if (bBuried == bInBuried || bDead) { return; }
	bBuried = bInBuried;
	UCapsuleComponent* Cap = GetCapsuleComponent();
	if (bBuried)
	{
		CancelAttack();
		CancelChain();
		GetMesh()->SetVisibility(false, true);
		Body->SetVisibility(false);
		Head->SetVisibility(false);
		Cap->SetCollisionResponseToChannel(ECC_Visibility, ECR_Ignore);
		Cap->SetCollisionResponseToChannel(ECC_Pawn, ECR_Ignore);
		Body->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		Head->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		GetMesh()->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		GetCharacterMovement()->StopMovementImmediately();
		GetCharacterMovement()->DisableMovement();
	}
	else
	{
		GetMesh()->SetVisibility(true, true);
		if (!bUsesCharacterMesh) { Body->SetVisibility(true); Head->SetVisibility(true); }
		Cap->SetCollisionResponseToChannel(ECC_Visibility, SavedCapsuleVis);
		Cap->SetCollisionResponseToChannel(ECC_Pawn, SavedCapsulePawn);
		Body->SetCollisionEnabled(SavedBodyColl);
		Head->SetCollisionEnabled(SavedHeadColl);
		if (bUsesCharacterMesh) { GetMesh()->SetCollisionEnabled(ECollisionEnabled::QueryOnly); }
		GetCharacterMovement()->SetMovementMode(MOVE_Walking);
	}
}

void AAegisEnemyBase::SetRevivePending(bool bPending, float KeepSeconds)
{
	bRevivePending = bPending;
	RevivePendingLife = KeepSeconds;
	if (bDead) { SetLifeSpan(FMath::Max(0.1f, KeepSeconds)); }
}

bool AAegisEnemyBase::Revive(float HealthFraction)
{
	if (!bDead || bRevived || !EnemyData) { return false; }
	bDead = false;
	bRevived = true;
	bRevivePending = false;
	SetLifeSpan(0.f);
	UCapsuleComponent* Cap = GetCapsuleComponent();
	Cap->SetCollisionEnabled(SavedCapsuleColl);
	Body->SetCollisionEnabled(SavedBodyColl);
	Head->SetCollisionEnabled(SavedHeadColl);
	USkeletalMeshComponent* SkelMesh = GetMesh();
	if (bUsesCharacterMesh && SkelMesh)
	{
		if (ActiveRagdoll) { ActiveRagdoll->Stop(); }
		SkelMesh->SetAllBodiesSimulatePhysics(false);
		SkelMesh->SetSimulatePhysics(false);
		SkelMesh->AttachToComponent(Cap, FAttachmentTransformRules::SnapToTargetNotIncludingScale);
		SkelMesh->SetRelativeLocationAndRotation(EnemyData->MeshOffset, FRotator(0.f, EnemyData->MeshYaw, 0.f));
		SkelMesh->SetRelativeScale3D(FVector(EnemyData->MeshScale));
		SkelMesh->SetCollisionEnabled(ECollisionEnabled::QueryOnly);
		SkelMesh->SetCollisionObjectType(ECC_Pawn);
		SkelMesh->SetCollisionResponseToAllChannels(ECR_Ignore);
		SkelMesh->SetCollisionResponseToChannel(ECC_Visibility, ECR_Block);
		for (const FName Bone : DetachedLimbs)
		{
			SkelMesh->UnHideBoneByName(Bone);
			if (BloodShell) { BloodShell->UnHideBoneByName(Bone); }
		}
		DetachedLimbs.Reset();
		if (HeadActor) { HeadActor->SetActorHiddenInGame(false); }
	}
	else
	{
		Body->SetRelativeRotation(FRotator::ZeroRotator);
		Head->SetVisibility(true);
	}
	bRagdolled = false;
	GetCharacterMovement()->SetMovementMode(MOVE_Walking);
	AbilitySystem->SetNumericAttributeBase(UAegisAttributeSet_Vitals::GetHealthAttribute(), FMath::Max(1.f, GetMaxHealth() * HealthFraction));
	ShownAnimAction = 0;
	SpawnDefaultController();
	UpdateLook();
	UpdateActionMontage();
	if (AActor* P = UGameplayStatics::GetPlayerPawn(this, 0)) { Alert(P); }
	OnRevived.Broadcast();
	UE_LOG(LogAegisGameplay, Log, TEXT("%s revived with %.0f health"), *GetName(), GetHealth());
	return true;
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
		// GDD §6 Ch1: VALKYRIE warns about the energy bond ("Energy bond detected. Neutralise the source.").
		if (AAegisPlayerCharacter* Pl = Cast<AAegisPlayerCharacter>(UGameplayStatics::GetPlayerPawn(this, 0)))
		{
			if (CombatTuning && FVector::Dist(Pl->GetActorLocation(), MyLocation) <= CombatTuning->ValkyrieBondRange) { Pl->SayValkyrie(TEXT("BondDetected")); }
		}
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
		ShotLimbs.Reset();
		ShotHitsFrame = GFrameCounter;
	}
	ShotHits.Emplace(Hit, ShotDirection);
	ShotLimbs.Add(GetLimbForHit(Hit));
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
	if (SkelMesh && Hit.GetComponent() == Body && EnemyData->LimbsThroughBodyVolume.Num() > 0
		&& Hit.ImpactPoint.Z < SkelMesh->GetSocketLocation(TEXT("pelvis")).Z)
	{
		// Not in GDD (Karahan 13.12.2026): the Body volume reaches down over the legs; a shot into it that goes on into a
		// leg (thigh / calf / foot) takes that leg (legs are never held in front of the chest).
		FHitResult MeshHit;
		FCollisionQueryParams Params(SCENE_QUERY_STAT(AegisLimbRay), true);
		const FVector Dir = (Hit.TraceEnd - Hit.TraceStart).GetSafeNormal();
		if (!Dir.IsNearlyZero() && const_cast<USkeletalMeshComponent*>(SkelMesh)->LineTraceComponent(MeshHit, Hit.ImpactPoint - Dir * 5.f, Hit.ImpactPoint + Dir * 120.f, Params)
			&& MeshHit.BoneName != NAME_None)
		{
			for (FName Bone = MeshHit.BoneName; Bone != NAME_None; Bone = SkelMesh->GetParentBone(Bone))
			{
				if (EnemyData->LimbsThroughBodyVolume.Contains(Bone) && IsPiece(Bone))
				{
					return Bone;
				}
			}
		}
		return NAME_None;
	}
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

bool AAegisEnemyBase::ApplyBlast(AActor* Source, const FVector& Centre, float Damage, const UAegisExplosiveData* Blast)
{
	if (bDead || !Blast) { return false; }
	FVector Out = (GetActorLocation() - Centre).GetSafeNormal();
	if (Out.IsNearlyZero()) { Out = -GetActorForwardVector(); }
	SetRagdollDirection(Out + FVector(0.f, 0.f, 0.55f));
	PendingBlast = Blast;
	BlastCentre = Centre;
	UAegisDamageLibrary::ApplyDamage(Source, this, Damage, AegisTags::Damage_Type_Fire);
	PendingBlast = nullptr;
	if (bDead) { return true; }
	bHasRagdollDir = false;
	if (!GetBoss() && !IsCinematicHold())
	{
		ApplyStagger(Blast->StaggerSeconds);
		LaunchCharacter((Out.GetSafeNormal2D() + FVector(0.f, 0.f, 0.5f)) * Blast->EnemyPush, true, true);
	}
	return false;
}

void AAegisEnemyBase::DetachBlastLimbs()
{
	// GDD §18.5: a blast tears 2-4 limbs off, the nearest ones first, and throws blood over everything around the body.
	if (!PendingBlast || !EnemyData || !IsGoreAllowed() || !GetMesh()) { return; }
	TArray<TPair<float, FName>> Near;
	for (const FAegisGibPiece& P : EnemyData->GibPieces)
	{
		if (P.Mesh && !DetachedLimbs.Contains(P.Bone)) { Near.Add({ FVector::Dist(GetMesh()->GetBoneLocation(P.Bone), BlastCentre) + FMath::FRandRange(-45.f, 45.f), P.Bone }); }
	}
	Near.Sort([](const TPair<float, FName>& A, const TPair<float, FName>& B) { return A.Key < B.Key; });
	const int32 Want = FMath::RandRange(PendingBlast->LimbsMin, FMath::Max(PendingBlast->LimbsMin, PendingBlast->LimbsMax));
	const FVector Out = (GetActorLocation() - BlastCentre).GetSafeNormal2D();
	int32 Cut = 0;
	for (int32 i = 0; i < Near.Num() && Cut < Want; ++i)
	{
		const FVector Dir = (Out + FMath::VRand() * 0.55f + FVector(0.f, 0.f, 0.45f)).GetSafeNormal();
		if (SeverLimb(Near[i].Value, Dir, PendingBlast->LimbSpeed * FMath::FRandRange(0.75f, 1.25f))) { ++Cut; }
	}
	const FVector Chest = GetActorLocation() + FVector(0.f, 0.f, 25.f);
	SpawnWoundFX(Chest, (Out + FVector(0.f, 0.f, 0.5f)).GetSafeNormal(), PendingBlast->BloodStrength);
	SpawnWoundFX(Chest, FVector::UpVector, PendingBlast->BloodStrength * 0.7f);
	if (UAegisGoreSubsystem* Gore = UAegisGoreSubsystem::Get(this, EnemyData->Gore))
	{
		for (int32 i = 0; i < PendingBlast->WallSplatters; ++i)
		{
			const FVector Dir = (Out * (i % 2 ? 1.f : 0.3f) + FMath::VRand() * 0.9f + FVector(0.f, 0.f, i % 2 ? 0.1f : -0.6f)).GetSafeNormal();
			Gore->SpawnExitSplatter(Chest, Dir, PendingBlast->BloodStrength, EnemyData->MachineShare, this);
		}
	}
}

void AAegisEnemyBase::BurstHead(FVector Dir)
{
	USkeletalMeshComponent* SkelMesh = GetMesh();
	const UAegisGoreSettings* GS = EnemyData ? EnemyData->Gore.Get() : nullptr;
	if (!SkelMesh || !GS || !IsGoreAllowed() || DetachedLimbs.Contains(EnemyData->HeadBone)) { return; }
	const FName Limb = EnemyData->HeadBone;
	const FTransform T = SkelMesh->GetSocketTransform(Limb, RTS_World);
	SkelMesh->HideBoneByName(Limb, PBO_Term);
	if (BloodShell) { BloodShell->HideBoneByName(Limb, PBO_Term); }
	if (HeadActor) { HeadActor->SetActorHiddenInGame(true); }
	DetachedLimbs.Add(Limb);
	LastGib = nullptr;
	DressCut(Limb, T, Dir, nullptr);
	// The skull is gone in every direction, most of it along the shot; the wall behind gets the rest.
	const FVector C = T.GetLocation() + FVector(0.f, 0.f, 9.f);
	SpawnWoundFX(C, Dir, GS->HeadBurstBlood);
	SpawnWoundFX(C, FVector::UpVector + Dir * 0.3f, GS->HeadBurstBlood * 0.7f);
	SpawnWoundFX(C, FVector(-Dir.X, -Dir.Y, 0.4f), GS->HeadBurstBlood * 0.45f);
	ThrowChunks(C, Dir, GS->HeadBurstChunks, GS->HeadBurstSpeed, 85.f);
	if (UAegisGoreSubsystem* Gore = UAegisGoreSubsystem::Get(this, GS))
	{
		for (int32 i = 0; i < GS->HeadBurstSplatters; ++i)
		{
			Gore->SpawnExitSplatter(C, (Dir + FMath::VRand() * 0.35f).GetSafeNormal(), GS->HeadBurstBlood, EnemyData->MachineShare, this);
		}
	}
	UE_LOG(LogAegisGameplay, Log, TEXT("%s head burst"), *GetName());
}

void AAegisEnemyBase::DetachHitLimbs()
{
	if (CVarAegisGore.GetValueOnGameThread() <= 0 || UAegisAccessibilityLibrary::Get()->bViolenceFilter || !EnemyData || !bUsesCharacterMesh || ShotHitsFrame != GFrameCounter)
	{
		return;
	}
	for (int32 i = 0; i < ShotHits.Num() && i < ShotLimbs.Num(); ++i)
	{
		const FName Bone = ShotLimbs[i];
		if (Bone != NAME_None && !DetachedLimbs.Contains(Bone))
		{
			if (bKillBlowBurst && Bone == EnemyData->HeadBone) { BurstHead(ShotHits[i].Value.GetSafeNormal()); }
			else { SeverLimb(Bone, ShotHits[i].Value.GetSafeNormal(), 1.f); }
		}
	}
	ShotHits.Reset();
	ShotLimbs.Reset();
}

void AAegisEnemyBase::PlayVoice(USoundBase* Sound, bool bForce)
{
	if (!Sound || !EnemyData) { return; }
	if (!bForce && (bDead || LocalTime < NextVoiceTime)) { return; }
	NextVoiceTime = LocalTime + EnemyData->VoiceCooldown;
	if (VoiceAudio) { VoiceAudio->Stop(); }
	VoiceAudio = UGameplayStatics::SpawnSoundAttached(Sound, GetRootComponent(), NAME_None, FVector(0.f, 0.f, 60.f), EAttachLocation::KeepRelativeOffset,
		/*bStopWhenAttachedToDestroyed*/ false, 1.f, 1.f, 0.f, EnemyData->VoiceAttenuation);
	if (VoiceAudio && EnemyData->VoiceSoundClass) { VoiceAudio->SoundClassOverride = EnemyData->VoiceSoundClass; }
}

void AAegisEnemyBase::UpdateFootsteps(float DeltaSeconds)
{
	const UAegisEnemyData* D = EnemyData;
	const UCharacterMovementComponent* Move = GetCharacterMovement();
	if (!D || !D->bFootsteps || !Move || bDead || bBuried) { return; }
	const UAegisFootstepSettings* S = UAegisFootstepSettings::Get();

	FAegisStepParams P;
	P.Pitch = D->StepPitch;
	P.Weight = D->StepWeight;
	P.Attenuation = D->FootstepAttenuation;
	P.Concurrency = D->FootstepConcurrency;
	const FVector Feet = GetActorLocation() - FVector(0.f, 0.f, GetSimpleCollisionHalfHeight());

	// The feet are always followed, so the first step after standing still is caught too.
	const int32 Plants = bUsesCharacterMesh ? FootPlants.Update(GetMesh(), DeltaSeconds) : -1;
	if (!Move->IsMovingOnGround())
	{
		StepAirTime += DeltaSeconds;
		return;
	}
	bool bStep = false;
	if (StepAirTime > 0.25f)
	{
		// Down from a jump, a ledge or a launch.
		P.bLanding = true;
		P.Volume = D->StepVolumeRun;
		bStep = true;
	}
	StepAirTime = 0.f;

	const float Speed = GetVelocity().Size2D();
	if (!bStep)
	{
		if (Speed < D->StepMinSpeed)
		{
			StepDistance = D->StepStrideWalk * 0.5f;
			return;
		}
		const float RunAlpha = D->RunSpeed > D->WalkSpeed ? FMath::Clamp((Speed - D->WalkSpeed) / (D->RunSpeed - D->WalkSpeed), 0.f, 1.f) : 1.f;
		const float Stride = FMath::Lerp(D->StepStrideWalk, D->StepStrideRun, RunAlpha);
		P.Volume = FMath::Lerp(D->StepVolumeWalk, D->StepVolumeRun, RunAlpha);
		StepDistance += Speed * DeltaSeconds;
		// The pose decides; without foot bones (or when a montage holds the feet still) the distance does.
		bStep = Plants > 0 || StepDistance > Stride * (Plants < 0 ? 1.f : 2.2f);
		if (!bStep || LocalTime - LastStepTime < S->MinStepInterval) { return; }
	}
	StepDistance = 0.f;
	LastStepTime = LocalTime;
	LastStepSurface = AegisFootsteps::PlayStep(this, Feet, P);
	++StepCount;

	if (P.Weight > 0.f && S->HeavyShake > 0.f)
	{
		if (AAegisPlayerCharacter* Player = Cast<AAegisPlayerCharacter>(UGameplayStatics::GetPlayerCharacter(this, 0)))
		{
			const float Near = 1.f - FMath::Clamp(FVector::Dist(Player->GetActorLocation(), GetActorLocation()) / S->HeavyShakeRadius, 0.f, 1.f);
			if (Near > 0.f && Player->GetCharacterMovement()->IsMovingOnGround()) { Player->AddCameraShake(S->HeavyShake * P.Weight * Near * (P.bLanding ? 2.f : 1.f)); }
		}
	}
}

void AAegisEnemyBase::HandleVoiceAlarm(EAegisAlarmState OldState, EAegisAlarmState NewState)
{
	if (EnemyData && NewState == EAegisAlarmState::Combat && OldState != EAegisAlarmState::Combat)
	{
		PlayVoice(EnemyData->AlertSound);
	}
}

void AAegisEnemyBase::Die(AActor* Killer, EAegisKillType KillType, bool bHeadshot)
{
	if (bDead)
	{
		return;
	}
	bDead = true;
	bKilledByHeadshot = bHeadshot;
	if (UAegisSaveSubsystem* Save = UAegisSaveSubsystem::Get(this)) { Save->NoteEnemyDead(this); }   // GDD §21.1: the body is gone from the level long before the next checkpoint
	if (EnemyData && !bHeadshot) { PlayVoice(EnemyData->DeathSound, true); }
	else if (VoiceAudio) { VoiceAudio->Stop(); }
	bKilledByWeakPoint = PendingHitKind == EAegisHitKind::WeakPoint;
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
	SetLifeSpan(bRevivePending ? FMath::Max(CorpseTime, RevivePendingLife) : CorpseTime);
	UpdateLook();
	UpdateActionMontage();

	StopHitReact();
	if (const UAegisGoreSettings* DeathGS = EnemyData ? EnemyData->Gore.Get() : nullptr)
	{
		AddBodyBlood(KillType == EAegisKillType::GloryKill ? DeathGS->BodyBloodOnGloryKill : DeathGS->BodyBloodOnDeath);
	}
	// Dismemberment only on a shot kill (not on glory kills or takedowns); behaviour does not change.
	if (KillType == EAegisKillType::Normal)
	{
		DetachBlastLimbs();
		DetachHitLimbs();
		StartRagdoll();
	}
	else if (KillType == EAegisKillType::GloryKill)
	{
		// GDD §4.8: the blow throws the body away from the player in a burst (blood + hydraulic fluid + sparks).
		FVector Away = Killer ? (GetActorLocation() - Killer->GetActorLocation()).GetSafeNormal() : -GetActorForwardVector();
		RagdollDirOverride = Away;
		bHasRagdollDir = true;
		SpawnWoundFX(GetActorLocation() + FVector(0.f, 0.f, 30.f), -Away, 1.2f);
		StartRagdoll();
	}

	else if (KillType == EAegisKillType::StealthTakedown)
	{
		// GDD §18.7: it goes limp in the player's arms and sinks to the floor.
		bLimpRagdoll = true;
		StartRagdoll();
	}

	// Not in GDD (Karahan 13.12.2026): the body bleeds out into a pool once it has settled.
	const UAegisGoreSettings* GS = EnemyData ? EnemyData->Gore.Get() : nullptr;
	if (GS && GS->PoolDelay > 0.f && IsGoreAllowed())
	{
		const float Scale = EnemyData->BloodScale * ((DetachedLimbs.Num() > 0 || KillType == EAegisKillType::GloryKill) ? 1.f : 0.65f);
		BleedOut(Scale, 0);
	}
}

void AAegisEnemyBase::BleedOut(float Scale, int32 Try)
{
	// The pool belongs where the body comes to rest: a corpse that is still in the air or sliding is asked again.
	const float Wait = Try == 0 ? EnemyData->Gore->PoolDelay : 0.25f;
	GetWorldTimerManager().SetTimer(PoolTimer, FTimerDelegate::CreateWeakLambda(this, [this, Scale, Try]()
	{
		UAegisGoreSubsystem* Gore = EnemyData ? UAegisGoreSubsystem::Get(this, EnemyData->Gore) : nullptr;
		if (!Gore) { return; }
		USkeletalMeshComponent* M = GetMesh();
		const FName Pelvis(TEXT("pelvis"));
		const bool bBone = M && M->GetBoneIndex(Pelvis) != INDEX_NONE;
		const bool bMoving = bRagdolled && !IsRagdollSettled() && bBone && M->GetPhysicsLinearVelocity(Pelvis).Size() > 90.f;
		if ((bMoving && Try < 12) || !Gore->SpawnPool(bBone ? M->GetBoneLocation(Pelvis) : GetActorLocation(), Scale))
		{
			if (Try < 20) { BleedOut(Scale, Try + 1); }
		}
	}), FMath::Max(0.05f, Wait), false);
}

void AAegisEnemyBase::StartRagdoll()
{
	USkeletalMeshComponent* SkelMesh = GetMesh();
	if (!EnemyData || !EnemyData->bRagdollOnDeath || !bUsesCharacterMesh || !SkelMesh || !SkelMesh->GetPhysicsAsset())
	{
		return;
	}
	// Direction of the killing shot (the last shot that hit this enemy in this frame), else straight back.
	FVector Dir = bHasRagdollDir ? RagdollDirOverride : -GetActorForwardVector();
	FName HitBone = NAME_None;
	if (!bHasRagdollDir && ShotHitsFrame == GFrameCounter && ShotHits.Num() > 0)
	{
		Dir = ShotHits.Last().Value.GetSafeNormal();
		HitBone = ShotHits.Last().Key.BoneName;
	}
	SkelMesh->SetCollisionEnabled(ECollisionEnabled::QueryAndPhysics);
	SkelMesh->SetCollisionObjectType(ECC_PhysicsBody);
	SkelMesh->SetCollisionResponseToAllChannels(ECR_Ignore);
	SkelMesh->SetCollisionResponseToChannel(ECC_WorldStatic, ECR_Block);
	SkelMesh->SetCollisionResponseToChannel(ECC_WorldDynamic, ECR_Block);
	// Not in GDD (Karahan 22.12.2026): a corpse does not collide with its own limbs. The capsules overlap in most lying
	// poses and pushed each other apart for ever: the body crept over the floor at 2 m/s ("breakdance"). Now it is at
	// rest about 1.2 s after death.
	SkelMesh->SetCollisionResponseToChannel(ECC_PhysicsBody, ECR_Ignore);
	const FVector RunVelocity = GetVelocity().GetClampedToMaxSize(EnemyData->RagdollMaxSpeed) * EnemyData->RagdollKeepVelocity;
	if (EnemyData->RagdollPhysMaterial)
	{
		SkelMesh->SetPhysMaterialOverride(EnemyData->RagdollPhysMaterial);
	}
	StopHitReact();
	if (bDownInExecution)
	{
		// Killed on the floor (GDD 19.9): it stays there. The animation lies a little inside the floor, so lift it out first.
		if (KillBlowSpeed <= 0.f) { bLimpRagdoll = true; }
		float Low = TNumericLimits<float>::Max();
		for (const FBodyInstance* Bone : SkelMesh->Bodies)
		{
			if (Bone && Bone->IsValidBodyInstance()) { Low = FMath::Min(Low, static_cast<float>(Bone->GetBodyBounds().Min.Z)); }
		}
		const FVector Hip = SkelMesh->Bounds.Origin;
		FHitResult Floor;
		FCollisionQueryParams Params(SCENE_QUERY_STAT(AegisRagdollFloor), false, this);
		if (GetWorld()->LineTraceSingleByObjectType(Floor, Hip + FVector(0.f, 0.f, 60.f), Hip - FVector(0.f, 0.f, 200.f), FCollisionObjectQueryParams(FCollisionObjectQueryParams::AllStaticObjects), Params) && Low < Floor.ImpactPoint.Z + 1.f)
		{
			SkelMesh->AddWorldOffset(FVector(0.f, 0.f, FMath::Min(45.f, Floor.ImpactPoint.Z + 1.f - Low)), false, nullptr, ETeleportType::TeleportPhysics);
		}
	}
	SkelMesh->bBlendPhysics = true;
	SkelMesh->SetAllBodiesSimulatePhysics(true);
	SkelMesh->SetSimulatePhysics(true);
	SkelMesh->SetAllBodiesPhysicsBlendWeight(1.f);
	SkelMesh->WakeAllRigidBodies();
	const float Scale = 1.f + FMath::Min(EnemyData->RagdollOverkillMax, GetMaxHealth() > 0.f ? LastHitDamage / GetMaxHealth() : 0.f);
	const FVector Impulse = bLimpRagdoll ? Dir * 40.f : Dir * EnemyData->RagdollImpulse * Scale + FVector::UpVector * EnemyData->RagdollUpImpulse;
	// Momentum + push together never above the cap (a sprinting enemy hit by a blast still drops near where it died).
	FVector WholeBody = (RunVelocity + Impulse * EnemyData->RagdollWholeBodyShare).GetClampedToMaxSize(EnemyData->RagdollMaxSpeed);
	if (KillBlowSpeed > 0.f && !bLimpRagdoll)
	{
		// GDD §19.1: a shotgun blast stops a running enemy and throws it back.
		WholeBody = KillBlowDir * KillBlowSpeed + FVector(0.f, 0.f, KillBlowUp);
	}
	// The whole body moves together (momentum + most of the push); the hit bone gets the rest, so the body twists
	// around the wound instead of one limb flying off alone.
	SkelMesh->AddImpulseToAllBodiesBelow(WholeBody, SkelMesh->GetBoneName(0), /*bVelChange*/ true, /*bIncludeSelf*/ true);
	if (HitBone != NAME_None && SkelMesh->GetBodyInstance(HitBone))
	{
		SkelMesh->AddImpulse(Impulse * (1.f - EnemyData->RagdollWholeBodyShare), HitBone, /*bVelChange*/ true);
	}
	bRagdolled = true;
	if (ActiveRagdoll)
	{
		const bool bInstant = bKilledByHeadshot || bLimpRagdoll || DetachedLimbs.Contains(EnemyData->HeadBone);
		const bool bWound = HitBone != NAME_None;
		ActiveRagdoll->Begin(SkelMesh, EnemyData->ActiveRagdoll, bWound ? FVector(ShotHits.Last().Key.ImpactPoint) : FVector::ZeroVector, bWound, WholeBody.Size(), bInstant);
	}
	UE_LOG(LogAegisGameplay, Log, TEXT("%s ragdoll (impulse %.0f cm/s)"), *GetName(), Impulse.Size());
}

bool AAegisEnemyBase::IsRagdollSettled() const
{
	return ActiveRagdoll && ActiveRagdoll->IsSettled();
}

void AAegisEnemyBase::OnCorpsePushed()
{
	if (bRagdolled && ActiveRagdoll)
	{
		ActiveRagdoll->Disturb();
	}
}

void AAegisEnemyBase::UpdateAttackGlint()
{
	// GDD §19.2: a small yellow flare at the weapon or the striking hand shortly before the attack lands; nothing else.
	float Left = -1.f;
	bool bRanged = false;
	if (!bDead && !IsStaggered() && !bGloryStaggered && !bBeingExecuted)
	{
		if (AttackPhase == EAegisAttackPhase::Telegraph)
		{
			Left = static_cast<float>(AttackPhaseEndTime - LocalTime);
			bRanged = EnemyData && EnemyData->bRangedAttack;
		}
		else if (ChainPhase == EAegisChainPhase::Windup)
		{
			Left = static_cast<float>(ChainPhaseEndTime - LocalTime);
		}
		else if (BossComp)
		{
			Left = BossComp->GetWindupLeft();
		}
	}
	if (Left <= 0.f || !CombatTuning || !CombatTuning->AttackGlintMaterial || !bUsesCharacterMesh)
	{
		if (Left <= 0.f) { bGlintShown = false; }
		if (AttackGlint && (bDead || IsStaggered() || bBeingExecuted) && AttackGlint->IsFlashing()) { AttackGlint->Cancel(); }
		return;
	}
	if (bGlintShown || Left > CombatTuning->AttackGlintLead)
	{
		return;
	}
	bGlintShown = true;
	USkeletalMeshComponent* SkelMesh = GetMesh();
	FName Socket = EnemyData->MuzzleSocket;
	if (!bRanged || Socket == NAME_None || !SkelMesh->DoesSocketExist(Socket))
	{
		// The striking hand is the raised one.
		Socket = SkelMesh->GetBoneLocation(TEXT("hand_l")).Z > SkelMesh->GetBoneLocation(TEXT("hand_r")).Z + 8.f ? TEXT("hand_l") : TEXT("hand_r");
	}
	if (!AttackGlint)
	{
		AttackGlint = NewObject<UAegisAttackGlintComponent>(this, TEXT("AttackGlint"));
		AttackGlint->SetupAttachment(SkelMesh);
		AttackGlint->RegisterComponent();
	}
	AttackGlint->Flash(SkelMesh, Socket, CombatTuning->AttackGlintMaterial, CombatTuning->AttackGlintColor,
		CombatTuning->AttackGlintSize * (BossComp ? 1.5f : 1.f), CombatTuning->AttackGlintTime);
}

void AAegisEnemyBase::StartHitReact(const FHitResult& Hit, const FVector& Dir, float Damage)
{
	USkeletalMeshComponent* SkelMesh = GetMesh();
	if (!EnemyData || EnemyData->HitReactBlend <= 0.f || !bUsesCharacterMesh || !SkelMesh || !SkelMesh->GetPhysicsAsset()
		|| bDead || bBeingExecuted || bRagdolled || SkelMesh->GetBoneIndex(EnemyData->HitReactBone) == INDEX_NONE)
	{
		return;
	}
	// The bones below the spine simulate, blended over the animation: the hit bone is pushed and the body sways back.
	if (HitReactStart < 0.0)
	{
		SkelMesh->SetCollisionEnabled(ECollisionEnabled::QueryAndPhysics);
		SkelMesh->SetAllBodiesBelowSimulatePhysics(EnemyData->HitReactBone, true, /*bIncludeSelf*/ false);
	}
	HitReactStart = LocalTime;
	SkelMesh->SetAllBodiesBelowPhysicsBlendWeight(EnemyData->HitReactBone, EnemyData->HitReactBlend, false, /*bIncludeSelf*/ false);
	FName Bone = Hit.GetComponent() == SkelMesh ? Hit.BoneName : NAME_None;
	if (Bone == NAME_None || !SkelMesh->GetBodyInstance(Bone) || !SkelMesh->BoneIsChildOf(Bone, EnemyData->HitReactBone))
	{
		Bone = SkelMesh->FindClosestBone(Hit.ImpactPoint, nullptr, 0.f, /*bRequirePhysicsAsset*/ true);
	}
	if (FBodyInstance* BI = Bone != NAME_None ? SkelMesh->GetBodyInstance(Bone) : nullptr; BI && BI->IsInstanceSimulatingPhysics())
	{
		const float Scale = FMath::Clamp(Damage / 20.f, 0.5f, 2.5f);
		SkelMesh->AddImpulse(Dir.GetSafeNormal() * EnemyData->HitReactImpulse * Scale, Bone, /*bVelChange*/ true);
	}
}

void AAegisEnemyBase::UpdateHitReact()
{
	if (HitReactStart < 0.0 || !EnemyData)
	{
		return;
	}
	const float T = static_cast<float>(LocalTime - HitReactStart) / EnemyData->HitReactTime;
	if (T >= 1.f || bDead || bBeingExecuted)
	{
		StopHitReact();
		return;
	}
	if (USkeletalMeshComponent* SkelMesh = GetMesh())
	{
		SkelMesh->SetAllBodiesBelowPhysicsBlendWeight(EnemyData->HitReactBone, EnemyData->HitReactBlend * FMath::Square(1.f - T), false, false);
	}
}

void AAegisEnemyBase::StopHitReact()
{
	if (HitReactStart < 0.0)
	{
		return;
	}
	HitReactStart = -1.0;
	USkeletalMeshComponent* SkelMesh = GetMesh();
	if (SkelMesh && EnemyData && !bRagdolled)
	{
		SkelMesh->SetAllBodiesBelowSimulatePhysics(EnemyData->HitReactBone, false, false);
		SkelMesh->SetAllBodiesBelowPhysicsBlendWeight(EnemyData->HitReactBone, 0.f, false, false);
		if (!bDead)
		{
			SkelMesh->SetCollisionEnabled(ECollisionEnabled::QueryOnly);
		}
	}
}

void AAegisEnemyBase::AddBodyBlood(float Amount)
{
	const UAegisGoreSettings* GS = EnemyData ? EnemyData->Gore.Get() : nullptr;
	if (!GS || !GS->BodyBloodOverlay || !bUsesCharacterMesh || Amount <= 0.f || !IsGoreAllowed())
	{
		return;
	}
	if (!BloodOverlay)
	{
		BloodOverlay = UMaterialInstanceDynamic::Create(GS->BodyBloodOverlay, this);
		BloodOverlay->SetScalarParameterValue(TEXT("BloodSeed"), FMath::FRand() * 100.f);
		BloodOverlay->SetScalarParameterValue(TEXT("BloodAmount"), 0.f);
	}
	if (!BloodShell && GetMesh() && GetMesh()->GetSkeletalMeshAsset())
	{
		USkeletalMeshComponent* SkelMesh = GetMesh();
		BloodShell = NewObject<USkeletalMeshComponent>(this, TEXT("BloodShell"));
		BloodShell->SetupAttachment(SkelMesh);
		BloodShell->SetSkeletalMeshAsset(SkelMesh->GetSkeletalMeshAsset());
		BloodShell->SetLeaderPoseComponent(SkelMesh);
		BloodShell->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		BloodShell->SetCastShadow(false);
		BloodShell->SetReceivesDecals(false);
		BloodShell->SetCanEverAffectNavigation(false);
		for (int32 i = 0; i < BloodShell->GetNumMaterials(); ++i)
		{
			BloodShell->SetMaterial(i, BloodOverlay);
		}
		BloodShell->RegisterComponent();
		for (const FName Bone : DetachedLimbs) { BloodShell->HideBoneByName(Bone, PBO_Term); }
	}
	BodyBlood = FMath::Min(FMath::Min(GS->BodyBloodMax, EnemyData->BodyBloodLimit), BodyBlood + Amount);
	RefreshOverlay();
}

void AAegisEnemyBase::AddBodyWound(const FHitResult& Hit, float Scale)
{
	// The layer's material works in the model's reference pose (PreSkinnedPosition): carry the hit point from the posed
	// bone into the same bone's reference pose.
	const UAegisGoreSettings* GS = EnemyData ? EnemyData->Gore.Get() : nullptr;
	USkeletalMeshComponent* SkelMesh = GetMesh();
	if (!BloodOverlay || !GS || !SkelMesh || !SkelMesh->GetSkinnedAsset())
	{
		return;
	}
	FName Bone = Hit.GetComponent() == SkelMesh ? Hit.BoneName : NAME_None;
	int32 BoneIndex = Bone != NAME_None ? SkelMesh->GetBoneIndex(Bone) : INDEX_NONE;
	if (BoneIndex == INDEX_NONE || Bone == TEXT("root"))
	{
		Bone = SkelMesh->FindClosestBone(Hit.ImpactPoint, nullptr, 0.f, /*bRequirePhysicsAsset*/ true);
		BoneIndex = Bone != NAME_None ? SkelMesh->GetBoneIndex(Bone) : INDEX_NONE;
	}
	if (BoneIndex == INDEX_NONE)
	{
		return;
	}
	const FVector OnBone = SkelMesh->GetBoneTransform(BoneIndex).InverseTransformPosition(Hit.ImpactPoint);
	const FTransform RefCS = FAnimationRuntime::GetComponentSpaceTransformRefPose(SkelMesh->GetSkinnedAsset()->GetRefSkeleton(), BoneIndex);
	const FVector Ref = RefCS.TransformPosition(OnBone);
	const float Radius = GS->BodyWoundRadius * EnemyData->BodyWoundScale * Scale * FMath::FRandRange(0.8f, 1.25f);
	BloodOverlay->SetVectorParameterValue(*FString::Printf(TEXT("Wound%d"), NextWound), FLinearColor(Ref.X, Ref.Y, Ref.Z, Radius));
	NextWound = (NextWound + 1) % 8;
}

void AAegisEnemyBase::UpdateBodyBlood(float DeltaSeconds)
{
	const UAegisGoreSettings* GS = EnemyData ? EnemyData->Gore.Get() : nullptr;
	if (!BloodOverlay || !GS || BodyBloodShown >= BodyBlood)
	{
		return;
	}
	BodyBloodShown = FMath::Min(BodyBlood, BodyBloodShown + DeltaSeconds * GS->BodyBloodMax / GS->BodyBloodSpreadTime);
	BloodOverlay->SetScalarParameterValue(TEXT("BloodAmount"), BodyBloodShown);
}

void AAegisEnemyBase::RefreshOverlay()
{
	// One overlay slot: the state glow (telegraph / glory stagger / bond) wins while it shows, else the blood layer.
	if (!bUsesCharacterMesh || !GetMesh())
	{
		return;
	}
	UMaterialInterface* Want = (bStateOverlayWanted && OverlayMaterial) ? OverlayMaterial.Get() : nullptr;
	if (GetMesh()->GetOverlayMaterial() != Want)
	{
		GetMesh()->SetOverlayMaterial(Want);
	}
}

void AAegisEnemyBase::ApplyHitReaction(const FAegisDamageResult& /*Result*/)
{
	if (!EnemyData)
	{
		return;
	}
	// A flinch push away from the shot, only for light enemies and not while staggered / executed.
	if (EnemyData->HitKnockback > 0.f && !bGloryStaggered && !bBeingExecuted && ShotHitsFrame == GFrameCounter && ShotHits.Num() > 0)
	{
		FVector Dir = ShotHits.Last().Value;
		Dir.Z = 0.f;
		GetCharacterMovement()->AddImpulse(Dir.GetSafeNormal() * EnemyData->HitKnockback, /*bVelChange*/ true);
	}
}

// ---------------------------------------------------------------- Tick / look

void AAegisEnemyBase::SetStandby(bool bStandby)
{
	SetActorHiddenInGame(bStandby);
	SetActorEnableCollision(!bStandby);
	SetActorTickEnabled(!bStandby);
	SetCinematicHold(bStandby);
	GetCharacterMovement()->GravityScale = bStandby ? 0.f : 1.f;
	TInlineComponentArray<UActorComponent*> All(this);
	for (UActorComponent* C : All) { C->SetComponentTickEnabled(!bStandby && C->PrimaryComponentTick.bStartWithTickEnabled); }
	if (!bStandby) { GetMesh()->SetComponentTickEnabled(true); GetCharacterMovement()->SetComponentTickEnabled(true); }
}

void AAegisEnemyBase::SetCinematicHold(bool bHold)
{
	if (bCinematicHold == bHold) { return; }
	bCinematicHold = bHold;
	AAIController* AI = Cast<AAIController>(GetController());
	if (bHold)
	{
		CancelAttack();
		if (IsChaining()) { CancelChain(); }
		if (AI) { AI->StopMovement(); }
		GetCharacterMovement()->StopMovementImmediately();
	}
	if (UBrainComponent* Brain = AI ? AI->GetBrainComponent() : nullptr)
	{
		if (bHold) { Brain->PauseLogic(TEXT("Cinematic")); }
		else { Brain->ResumeLogic(TEXT("Cinematic")); }
	}
}

void AAegisEnemyBase::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	LocalTime += DeltaSeconds;
	UpdateFootsteps(DeltaSeconds);
	UpdateHitReact();
	UpdateBodyBlood(DeltaSeconds);
	UpdateEmp();

	if (!bDead && bBeingExecuted && bHasExecFacing && EnemyData)
	{
		const FRotator Want(0.f, ExecFacingYaw, 0.f);
		const FRotator Now = FMath::RInterpConstantTo(GetActorRotation(), Want, DeltaSeconds, EnemyData->ExecutionTurnSpeed);
		SetActorRotation(Now);
		if (AController* C = GetController())
		{
			C->SetControlRotation(Now);
		}
	}
	if (!bDead && ReactEndTime >= 0.0 && LocalTime >= ReactEndTime)
	{
		ReactEndTime = -1.0;
		UpdateActionMontage();
	}

	if (!bDead)
	{
		const bool bStaggerOver = (bGloryStaggered || StaggerEndTime >= 0.0) && !bBeingExecuted && LocalTime >= StaggerEndTime;
		if (bStaggerOver)
		{
			EndStagger();
		}
		if (LocalTime < BurnEnd)
		{
			// Dragon's Breath: burn damage every 0.25 s.
			BurnAcc += DeltaSeconds;
			if (BurnAcc >= 0.25f)
			{
				const float Damage = BurnDPS * BurnAcc;
				BurnAcc = 0.f;
				UAegisDamageLibrary::ApplyDamage(BurnInstigator.Get(), this, Damage, AegisTags::Damage_Type_Fire, nullptr, false);
			}
		}
		if (!bCinematicHold)
		{
			UpdateAim();
			UpdateAttack();
			UpdateChain(DeltaSeconds);
		}
	}
	UpdateAimLaser();
	UpdateChainLine();
	UpdateBonds();
	UpdateBondBeams();
	UpdateWeakPoints();
	UpdateLook();
	UpdateAttackGlint();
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
	else if (bBeingExecuted)
	{
		// GDD §18.8: no state colour in the player's hands: the face and the wounds are what counts.
		Color = FLinearColor::White;
		Glow = 0.f;
	}
	else if (LocalTime < BurnEnd)
	{
		const float Flicker = 0.6f + 0.4f * FMath::Sin(static_cast<float>(LocalTime) * 25.f);
		Color = FLinearColor(1.f, 0.35f, 0.05f);
		Glow = 3.f * Flicker;
	}
	else if (LocalTime < EmpEnd)
	{
		// GDD §18.1.3: electric blue crackle while EMP-stunned.
		const float Crackle = FMath::FRand() < 0.35f ? 1.f : 0.3f;
		Color = FLinearColor(0.1f, 0.45f, 1.f);
		Glow = 1.6f * Crackle;
	}
	else if (bGloryStaggered)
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
			// GDD §19.2: no tint over the whole body for hits, attacks or a stagger; the execution mark over the head shows the glory kill (§18.8).
			bStateOverlayWanted = OverlayMaterial && !bDead && !bBeingExecuted && !bGloryStaggered && Glow > 0.f;
			RefreshOverlay();
		}
	}
}

int32 AAegisEnemyBase::GetStoryState() const
{
	if (bDead && !bRevivePending) { return 1; }
	const UAegisBossComponent* B = GetBoss();
	return B && B->GetPhaseIndex() > 0 ? 10 + B->GetPhaseIndex() : 0;
}

void AAegisEnemyBase::RestoreProgressState(int32 State)
{
	if (State >= 10)
	{
		if (const UAegisBossComponent* B = GetBoss()) { AbilitySystem->SetNumericAttributeBase(UAegisAttributeSet_Vitals::GetHealthAttribute(), GetMaxHealth() * B->GetPhaseThreshold(State - 10)); }
		return;
	}
	// Killed before the checkpoint: it stays in the level as "dead" (gates and story triggers ask it), but nothing of it is seen or heard.
	bDead = true;
	CancelAttack();
	AbilitySystem->SetNumericAttributeBase(UAegisAttributeSet_Vitals::GetHealthAttribute(), 0.f);
	SetActorHiddenInGame(true);
	SetActorEnableCollision(false);
	GetCharacterMovement()->DisableMovement();
	if (HeadActor) { HeadActor->SetActorHiddenInGame(true); }
	DetachFromControllerPendingDestroy();
	SetActorTickEnabled(false);
	GetMesh()->SetComponentTickEnabled(false);
	GetMesh()->bPauseAnims = true;
}
