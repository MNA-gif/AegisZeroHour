// GDD §4.13 / §18.1 Emre companion AI 2.0 · AAegisCompanion

#include "Companion/AegisCompanion.h"
#include "Environment/AegisShotFX.h"
#include "Enemies/AegisBossComponent.h"
#include "Environment/AegisBreakableProp.h"
#include "Companion/AegisCompanionThrowable.h"
#include "Companion/AegisPlayerAssistComponent.h"
#include "Data/AegisCompanionTuning.h"
#include "Data/AegisFootstepSettings.h"
#include "Sound/SoundAttenuation.h"
#include "NiagaraSystem.h"
#include "Combat/AegisSubtitleSubsystem.h"
#include "Enemies/AegisEnemyBase.h"
#include "Combat/AegisBulletHoleSubsystem.h"
#include "Enemies/AegisDetectionComponent.h"
#include "Environment/AegisShockwaveFX.h"
#include "Data/AegisSlamFXSettings.h"
#include "Engine/StaticMesh.h"
#include "Materials/MaterialInterface.h"
#include "Data/AegisEnemyData.h"
#include "Weapons/AegisWeaponInventoryComponent.h"
#include "GAS/AegisDamageLibrary.h"
#include "AegisPlayerCharacter.h"
#include "AegisGameplayTags.h"
#include "AegisGameplay.h"
#include "AIController.h"
#include "Animation/AnimInstance.h"
#include "Animation/AegisLocomotionAnim.h"
#include "Animation/AegisLocomotionSet.h"
#include "Components/StaticMeshComponent.h"
#include "Data/AegisWeaponData.h"
#include "Animation/AnimMontage.h"
#include "Components/CapsuleComponent.h"
#include "Components/PointLightComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "Kismet/GameplayStatics.h"
#include "NavigationSystem.h"
#include "Navigation/PathFollowingComponent.h"
#include "NiagaraComponent.h"
#include "NiagaraFunctionLibrary.h"
#include "NiagaraDataInterfaceArrayFunctionLibrary.h"

AAegisCompanion::AAegisCompanion()
{
	PrimaryActorTick.bCanEverTick = true;
	AIControllerClass = AAIController::StaticClass();
	AutoPossessAI = EAutoPossessAI::PlacedInWorldOrSpawned;
	// He is never an obstacle and never in the way of a shot or a trace: only the world blocks him.
	UCapsuleComponent* Cap = GetCapsuleComponent();
	Cap->SetCollisionResponseToAllChannels(ECR_Ignore);
	Cap->SetCollisionResponseToChannel(ECC_WorldStatic, ECR_Block);
	Cap->SetCollisionResponseToChannel(ECC_WorldDynamic, ECR_Overlap);
	GetMesh()->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	UCharacterMovementComponent* Move = GetCharacterMovement();
	Move->bUseRVOAvoidance = false;
	Move->GetNavAgentPropertiesRef().bCanCrouch = true;
	Move->RotationRate = FRotator(0.f, 400.f, 0.f);
	// GDD §21.7: he speeds up and slows down like a body with weight; the animation leans into it.
	Move->GetNavMovementProperties()->bUseAccelerationForPaths = true;
	Move->MaxAcceleration = 1500.f;
	Move->BrakingDecelerationWalking = 1300.f;
	Move->GroundFriction = 6.f;

	Weapon = CreateDefaultSubobject<USkeletalMeshComponent>(TEXT("Weapon"));
	Weapon->bReceivesDecals = false;
	GetMesh()->bReceivesDecals = false;
	Weapon->SetupAttachment(GetMesh());
	Weapon->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Weapon->SetCastShadow(true);
	Gun = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Gun"));
	Gun->SetupAttachment(GetMesh());
	Gun->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Gun->bReceivesDecals = false;
	HandProp = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("HandProp"));
	HandProp->SetupAttachment(GetMesh());
	HandProp->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	HandProp->bReceivesDecals = false;
	HandProp->SetVisibility(false);
	PropGlow = CreateDefaultSubobject<UPointLightComponent>(TEXT("PropGlow"));
	PropGlow->SetupAttachment(HandProp);
	PropGlow->SetIntensityUnits(ELightUnits::Candelas);
	PropGlow->SetIntensity(0.f);
	PropGlow->SetAttenuationRadius(300.f);
	PropGlow->SetCastShadows(false);
	MuzzleFlash = CreateDefaultSubobject<UPointLightComponent>(TEXT("MuzzleFlash"));
	MuzzleFlash->SetupAttachment(Weapon);
	MuzzleFlash->SetIntensity(0.f);
	MuzzleFlash->SetAttenuationRadius(420.f);
	MuzzleFlash->SetCastShadows(false);
}

const UAegisCompanionTuning* AAegisCompanion::GetTuning() const
{
	return Tuning ? Tuning.Get() : GetDefault<UAegisCompanionTuning>();
}

void AAegisCompanion::OnConstruction(const FTransform& Transform)
{
	Super::OnConstruction(Transform);
	AttachWeapon();
}

void AAegisCompanion::AttachWeapon()
{
	const UAegisCompanionTuning* T = GetTuning();
	if (!Weapon) { return; }
	const bool bModel = T->GunData && T->GunData->GetWorldMesh();
	Gun->SetStaticMesh(bModel ? T->GunData->GetWorldMesh() : nullptr);
	Gun->SetVisibility(bModel && !bUnarmedNow);
	if (bModel)
	{
		FTransform OnHand(FQuat::Identity, FVector::ZeroVector, FVector(1.f / FMath::Max(0.01f, (float)GetMesh()->GetRelativeScale3D().X)));
		if (UAegisLocomotionAnim* B = GetBody())
		{
			if (T->Locomotion) { B->SetLocomotionSet(T->Locomotion); }
			OnHand = B->SetWeapon(bUnarmedNow ? nullptr : T->GunData.Get());
			if (bUnarmedNow) { OnHand = Gun->GetRelativeTransform(); }
		}
		Gun->AttachToComponent(GetMesh(), FAttachmentTransformRules::KeepRelativeTransform, TEXT("hand_r"));
		Gun->SetRelativeTransform(OnHand);
		MuzzleFlash->AttachToComponent(Gun, FAttachmentTransformRules::KeepRelativeTransform);
		MuzzleFlash->SetRelativeLocation(T->GunData->MuzzleOffset + FVector(0.f, 6.f, 0.f));
		MuzzleFlash->SetLightColor(T->MuzzleFlashColor);
		Weapon->SetSkeletalMeshAsset(nullptr);
		Weapon->SetVisibility(false);
		return;
	}
	Weapon->SetSkeletalMeshAsset(T->WeaponMesh);
	Weapon->SetVisibility(T->WeaponMesh != nullptr);
	if (GetMesh() && GetMesh()->DoesSocketExist(T->WeaponSocket))
	{
		Weapon->AttachToComponent(GetMesh(), FAttachmentTransformRules::SnapToTargetNotIncludingScale, T->WeaponSocket);
	}
	Weapon->SetRelativeLocationAndRotation(T->WeaponLocation, T->WeaponRotation);
	Weapon->SetRelativeScale3D(FVector(T->WeaponScale));
	MuzzleFlash->SetLightColor(T->MuzzleFlashColor);
	if (Weapon->DoesSocketExist(T->MuzzleSocket))
	{
		MuzzleFlash->AttachToComponent(Weapon, FAttachmentTransformRules::SnapToTargetNotIncludingScale, T->MuzzleSocket);
	}
}

void AAegisCompanion::BeginPlay()
{
	Super::BeginPlay();
	const UAegisCompanionTuning* T = GetTuning();
	GetCharacterMovement()->MaxWalkSpeed = T->RunSpeed;
	GetCharacterMovement()->MaxWalkSpeedCrouched = T->RunSpeed * 0.5f;
	NextChatter = GetWorld()->GetTimeSeconds() + T->ChatterInterval * 0.5;
	AmmoInMag = T->MagazineSize;
	AttachWeapon();
	SetFacing(nullptr);
}

AAegisPlayerCharacter* AAegisCompanion::GetPlayer() const
{
	return Cast<AAegisPlayerCharacter>(UGameplayStatics::GetPlayerPawn(this, 0));
}

UAegisPlayerAssistComponent* AAegisCompanion::GetAssist() const
{
	const AAegisPlayerCharacter* P = GetPlayer();
	return P ? P->FindComponentByClass<UAegisPlayerAssistComponent>() : nullptr;
}

void AAegisCompanion::Say(const FText& Text)
{
	if (Text.IsEmpty()) { return; }
	if (UAegisSubtitleSubsystem* Sub = UAegisSubtitleSubsystem::Get(this))
	{
		Sub->Push(Speaker, Text, GetTuning()->LineDuration);
	}
}

void AAegisCompanion::SayRandom(const TArray<FText>& Lines)
{
	if (Lines.Num() > 0) { Say(Lines[FMath::RandRange(0, Lines.Num() - 1)]); }
}

bool AAegisCompanion::Bark(const TArray<FText>& Lines, FName Key)
{
	if (Lines.Num() == 0) { return false; }
	const double Now = GetWorld()->GetTimeSeconds();
	const double* Last = LastBark.Find(Key);
	if (Last && Now - *Last < GetTuning()->BarkRepeatGap) { return false; }
	LastBark.Add(Key, Now);
	NextLine = FMath::Max(NextLine, Now + 2.5);
	SayRandom(Lines);
	return true;
}

void AAegisCompanion::ResetCooldowns()
{
	NextHealthSupply = 0.0; NextAmmoSupply = 0.0; NextSupplyCheck = 0.0; NextChatter = 0.0; NextLine = 0.0;
	LastCallout.Reset(); LastBark.Reset();
}

bool AAegisCompanion::IsInAimLine(const FVector& Where) const
{
	const AAegisPlayerCharacter* P = GetPlayer();
	if (!P) { return false; }
	const FVector Eye = P->GetPawnViewLocation();
	const FVector Aim = P->GetControlRotation().Vector();
	const FVector To = Where - Eye;
	if (To.IsNearlyZero()) { return true; }
	const float Cos = FVector::DotProduct(Aim, To.GetSafeNormal());
	return Cos > FMath::Cos(FMath::DegreesToRadians(GetTuning()->AimConeHalfAngle));
}

bool AAegisCompanion::CanSeePoint(const FVector& From, const FVector& To, const AActor* IgnoreA) const
{
	FHitResult Hit;
	FCollisionQueryParams Q(SCENE_QUERY_STAT(EmreSight), false, this);
	if (IgnoreA) { Q.AddIgnoredActor(IgnoreA); }
	if (const AActor* P = GetPlayer()) { Q.AddIgnoredActor(P); }
	return !GetWorld()->LineTraceSingleByChannel(Hit, From, To, ECC_Visibility, Q);
}

bool AAegisCompanion::CanSee(const AActor* Other) const
{
	return Other && CanSeePoint(GetActorLocation() + FVector(0, 0, 60), Other->GetActorLocation() + FVector(0, 0, 30), Other);
}

FVector AAegisCompanion::GetHandLocation() const
{
	if (GetMesh() && GetMesh()->DoesSocketExist(TEXT("hand_l"))) { return GetMesh()->GetSocketLocation(TEXT("hand_l")); }
	return GetActorLocation() + GetActorForwardVector() * 30.f + FVector(0, 0, 50);
}

FVector AAegisCompanion::GetMuzzleLocation() const
{
	const UAegisCompanionTuning* T = GetTuning();
	if (Gun && Gun->GetStaticMesh() && T->GunData) { return Gun->GetComponentTransform().TransformPosition(T->GunData->MuzzleOffset); }
	if (Weapon && Weapon->GetSkeletalMeshAsset())
	{
		if (Weapon->DoesSocketExist(T->MuzzleSocket)) { return Weapon->GetSocketLocation(T->MuzzleSocket); }
		return Weapon->GetComponentLocation() + Weapon->GetForwardVector() * T->MuzzleForward;
	}
	return GetActorLocation() + GetActorForwardVector() * 50.f + FVector(0, 0, 50);
}

UAegisLocomotionAnim* AAegisCompanion::GetBody() const
{
	return GetMesh() ? Cast<UAegisLocomotionAnim>(GetMesh()->GetAnimInstance()) : nullptr;
}

void AAegisCompanion::SetUnarmed(bool bUnarmed)
{
	if (bUnarmedNow == bUnarmed) { return; }
	bUnarmedNow = bUnarmed;
	AttachWeapon();
}

void AAegisCompanion::SetWorking(bool bWork, FVector At)
{
	UAegisLocomotionAnim* B = GetBody();
	if (!B) { return; }
	static const FName Type(TEXT("Type"));
	if (bWork)
	{
		// Turned to it, the hand on it (an arm's length ahead at most).
		const FVector To = (At - GetActorLocation()).GetSafeNormal2D();
		SetActorRotation(FMath::RInterpTo(GetActorRotation(), FRotator(0.f, To.Rotation().Yaw, 0.f), GetWorld()->GetDeltaSeconds(), 6.f));
		const float Reach = FMath::Min(58.f, (float)FVector::Dist2D(At, GetActorLocation()) - 8.f);
		At = FVector(GetActorLocation().X, GetActorLocation().Y, FMath::Clamp(At.Z, GetActorLocation().Z - 5.f, GetActorLocation().Z + 45.f)) + To * FMath::Max(30.f, Reach);
		B->SetHandTarget(At);
		if (B->GetMove() != Type) { B->PlayMove(Type); }
	}
	else if (B->GetMove() == Type) { B->StopMove(Type); }
}

AAegisEnemyBase* AAegisCompanion::GetMarkedEnemy() const
{
	AAegisEnemyBase* E = Marked.Get();
	return E && !E->IsDead() && GetMarkLeft() > 0.f ? E : nullptr;
}

float AAegisCompanion::GetMarkLeft() const
{
	return GetWorld() ? FMath::Max(0.f, float(MarkedUntil - GetWorld()->GetTimeSeconds())) : 0.f;
}

void AAegisCompanion::MarkEnemy(AAegisEnemyBase* Enemy)
{
	Marked = Enemy;
	MarkedUntil = GetWorld()->GetTimeSeconds() + GetTuning()->MarkTime;
	// He also points at it when his hands are free.
	UAegisLocomotionAnim* B = GetBody();
	if (B && Enemy && BurstLeft <= 0 && !IsReloading() && B->GetMove().IsNone())
	{
		const FVector Chest = GetActorLocation() + FVector(0.f, 0.f, 45.f);
		B->SetHandTarget(Chest + (Enemy->GetActorLocation() - Chest).GetSafeNormal() * 62.f);
		B->PlayMove(TEXT("Point"));
	}
}

FText AAegisCompanion::PickTrueLine(const TArray<FText>& Lines, const FVector& Where) const
{
	// GDD §21.7: left, right, above ... are meant from the player's eyes; a line that would be wrong now is not said.
	const AAegisPlayerCharacter* P = GetPlayer();
	if (!P || Lines.Num() == 0) { return FText::GetEmpty(); }
	const FVector Eye = P->GetPawnViewLocation(), To = Where - Eye;
	const FVector L = FRotator(0.f, P->GetControlRotation().Yaw, 0.f).UnrotateVector(To);
	const float Yaw = FMath::RadiansToDegrees(FMath::Atan2(L.Y, L.X)), Up = FMath::RadiansToDegrees(FMath::Atan2(L.Z, L.Size2D()));
	TArray<const FText*> True;
	for (const FText& Line : Lines)
	{
		const FString S = Line.ToString().ToLower();
		auto Has = [&S](const TCHAR* W) { return S.Contains(W); };
		bool bOk = true;
		if (Has(TEXT("sa\u011f "))|| Has(TEXT("sa\u011fda")) || Has(TEXT("sa\u011f\u0131n"))) { bOk &= Yaw > 12.f && Yaw < 140.f; }
		if (Has(TEXT("solda")) || Has(TEXT("sol ")) || Has(TEXT("solun"))) { bOk &= Yaw < -12.f && Yaw > -140.f; }
		if (Has(TEXT("\u00fcstte")) || Has(TEXT("yukar\u0131"))) { bOk &= Up > 9.f; }
		if (Has(TEXT("kar\u015f\u0131da"))) { bOk &= FMath::Abs(Yaw) < 25.f; }
		if (Has(TEXT("arkan"))) { bOk &= FMath::Abs(Yaw) > 130.f; }
		if (Has(TEXT("uzakta"))) { bOk &= To.Size() > 1500.f; }
		if (bOk) { True.Add(&Line); }
	}
	return True.Num() ? *True[FMath::RandRange(0, True.Num() - 1)] : FText::GetEmpty();
}

void AAegisCompanion::ShowProp(UStaticMesh* Prop, UMaterialInterface* Material, float Scale, const FLinearColor& Glow, bool bShow)
{
	PropHideAt = -1.0;
	HandProp->SetVisibility(bShow && Prop != nullptr);
	PropGlow->SetIntensity(bShow && Prop ? 14.f : 0.f);
	if (!bShow || !Prop) { return; }
	HandProp->SetStaticMesh(Prop);
	HandProp->EmptyOverrideMaterials();
	if (Material) { HandProp->SetMaterial(0, Material); }
	PropGlow->SetLightColor(Glow);
	const float Sc = FMath::Max(0.01f, (float)GetMesh()->GetRelativeScale3D().X);
	HandProp->AttachToComponent(GetMesh(), FAttachmentTransformRules::KeepRelativeTransform, TEXT("hand_l"));
	// In the palm: past the wrist toward the fingers (-Y of the bone), under the hand (-Z).
	HandProp->SetRelativeTransform(FTransform(FQuat::Identity, FVector(0.f, -9.f, -5.f) / Sc, FVector(Scale / Sc)));
}

bool AAegisCompanion::IsReloading() const
{
	return GetWorld() && GetWorld()->GetTimeSeconds() < ReloadEnd;
}

void AAegisCompanion::SetFacing(AActor* Focus)
{
	AAIController* AI = Cast<AAIController>(GetController());
	UCharacterMovementComponent* Move = GetCharacterMovement();
	bUseControllerRotationYaw = false;
	if (Focus)
	{
		if (AI) { AI->SetFocus(Focus); }
		Move->bOrientRotationToMovement = false;
		Move->bUseControllerDesiredRotation = true;
	}
	else
	{
		if (AI) { AI->ClearFocus(EAIFocusPriority::Gameplay); }
		Move->bOrientRotationToMovement = true;
		Move->bUseControllerDesiredRotation = false;
	}
}

bool AAegisCompanion::TeleportNearPlayer()
{
	const AAegisPlayerCharacter* P = GetPlayer();
	UNavigationSystemV1* NavSys = FNavigationSystem::GetCurrent<UNavigationSystemV1>(GetWorld());
	if (!P || !NavSys) { return false; }
	const UAegisCompanionTuning* T = GetTuning();
	const FVector PL = P->GetActorLocation();
	for (const FVector& Dir : { -P->GetActorForwardVector(), P->GetActorRightVector(), -P->GetActorRightVector(), P->GetActorForwardVector() })
	{
		FNavLocation Nav;
		if (NavSys->ProjectPointToNavigation(PL + Dir.GetSafeNormal2D() * T->FollowMinDistance, Nav, FVector(250.f, 250.f, 400.f)))
		{
			const float Half = GetCapsuleComponent()->GetScaledCapsuleHalfHeight();
			GetCharacterMovement()->StopMovementImmediately();
			return TeleportTo(Nav.Location + FVector(0.f, 0.f, Half + 5.f), GetActorRotation());
		}
	}
	return false;
}

void AAegisCompanion::FellOutOfWorld(const UDamageType& DmgType)
{
	if (TeleportNearPlayer())
	{
		UE_LOG(LogAegisGameplay, Log, TEXT("%s fell out of the world: back next to the player"), *GetName());
		return;
	}
	// No navmesh near the player right now (he is falling too): park him at the player and try again later.
	GetCharacterMovement()->StopMovementImmediately();
	GetCharacterMovement()->SetMovementMode(MOVE_None);
	if (const AAegisPlayerCharacter* P = GetPlayer()) { SetActorLocation(P->GetActorLocation() + FVector(0.f, 0.f, 50.f)); }
	GetWorldTimerManager().SetTimerForNextTick([this]() { GetCharacterMovement()->SetMovementMode(MOVE_Walking); });
}

// ---------------------------------------------------------------- Following (out of combat)

void AAegisCompanion::UpdateFollow(float Dt)
{
	AAegisPlayerCharacter* P = GetPlayer();
	AAIController* AI = Cast<AAIController>(GetController());
	if (!P || !AI) { return; }
	const UAegisCompanionTuning* T = GetTuning();
	const FVector PL = P->GetActorLocation();
	const double Now = GetWorld()->GetTimeSeconds();
	// Catch up only to a player standing on the ground, onto the navmesh (17.12.2026: a teleport behind a falling player
	// dropped Emre below KillZ, the engine destroyed him and no terminal could be hacked any more).
	if (FVector::Dist(GetActorLocation(), PL) > T->CatchUpTeleportDistance && P->GetCharacterMovement()->IsMovingOnGround())
	{
		TeleportNearPlayer();
	}
	if (Now < NextRepath) { return; }
	NextRepath = Now + T->RepathInterval;
	// Pick a spot behind/aside of the player that is outside the aim cone and not on the player's path.
	const float Dist = bStealthCrouch ? T->StealthDistance : (T->FollowMinDistance + T->FollowMaxDistance) * 0.5f;
	const FVector Fwd = P->GetControlRotation().Vector().GetSafeNormal2D();
	UNavigationSystemV1* NavSys = FNavigationSystem::GetCurrent<UNavigationSystemV1>(GetWorld());
	FVector Best = PL; float BestScore = -1e9f;
	for (int32 i = 0; i < 8; ++i)
	{
		const float Ang = i * 45.f + 90.f;   // start behind/side, never straight ahead first
		const FVector Dir = Fwd.RotateAngleAxis(Ang, FVector::UpVector);
		FVector C = PL + Dir * Dist;
		FNavLocation Nav;
		if (NavSys && NavSys->ProjectPointToNavigation(C, Nav, FVector(200, 200, 300))) { C = Nav.Location; } else { continue; }
		if (IsInAimLine(C + FVector(0, 0, 80))) { continue; }
		// Keep out of the line the player walks along (doorways, corridors ahead).
		const FVector Vel = P->GetVelocity().GetSafeNormal2D();
		float Score = -FVector::Dist(C, GetActorLocation()) * 0.5f;
		if (!Vel.IsNearlyZero())
		{
			const FVector Rel = (C - PL).GetSafeNormal2D();
			Score -= FMath::Max(0.f, FVector::DotProduct(Rel, Vel)) * 800.f;
		}
		if (Score > BestScore) { BestScore = Score; Best = C; }
	}
	DesiredLocation = Best;
	const float D = FVector::Dist2D(GetActorLocation(), PL);
	if (D > T->FollowMaxDistance || IsInAimLine(GetActorLocation() + FVector(0, 0, 80)) || (bStealthCrouch && D < T->StealthDistance - 150.f))
	{
		AI->MoveToLocation(Best, 60.f, true, true, false, true);
	}
}

bool AAegisCompanion::IsQuietTime() const
{
	// No jokes over a cut scene, at a boss (also over his last words) or while somebody speaks.
	const AAegisPlayerCharacter* P = GetPlayer();
	if (!P || (P->GetAssist() && P->GetAssist()->IsCinematicLocked())) { return true; }
	if (const UAegisSubtitleSubsystem* Subs = UAegisSubtitleSubsystem::Get(this); Subs && Subs->GetActiveLines().Num() > 0) { return true; }
	TArray<UAegisBossComponent*> Bosses;
	UAegisBossComponent::GetActiveBosses(GetWorld(), Bosses);
	for (const UAegisBossComponent* B : Bosses)
	{
		if (B->GetOwner() && FVector::Dist(B->GetOwner()->GetActorLocation(), P->GetActorLocation()) < 6500.f) { return true; }
	}
	return false;
}

void AAegisCompanion::UpdateStealth()
{
	AAegisPlayerCharacter* P = GetPlayer();
	if (!P) { return; }
	const bool bNow = P->bIsCrouched && !bCombat;
	const bool bQuiet = IsQuietTime();
	if (bNow && !bStealthCrouch && !bQuiet) { SayRandom(GetTuning()->CrouchQuips); }
	bStealthCrouch = bNow;
	// Alarm bark once per alarm.
	bool bAlarm = false;
	for (TActorIterator<AAegisEnemyBase> It(GetWorld()); It; ++It)
	{
		if (!It->IsDead() && It->GetDetection() && It->GetDetection()->GetAlarmState() == EAegisAlarmState::Combat) { bAlarm = true; break; }
	}
	if (bAlarm && !bAlarmQuipped && !bQuiet) { SayRandom(GetTuning()->AlarmQuips); }
	bAlarmQuipped = bAlarm;
}

void AAegisCompanion::UpdateCallouts()
{
	const UAegisCompanionTuning* T = GetTuning();
	const double Now = GetWorld()->GetTimeSeconds();
	if (Now < NextLine) { return; }
	AAegisPlayerCharacter* P = GetPlayer();
	if (!P || (P->GetAssist() && P->GetAssist()->IsCinematicLocked())) { return; }
	// Worried about the player (§18.1.4).
	const float HealthFrac = P->GetMaxHealth() > 0.f ? P->GetHealth() / P->GetMaxHealth() : 1.f;
	if (HealthFrac < 0.5f && LastPlayerHealthFrac >= 0.5f && Bark(T->PlayerHurtLines, TEXT("Hurt"))) { LastPlayerHealthFrac = HealthFrac; return; }
	LastPlayerHealthFrac = HealthFrac;
	for (TActorIterator<AAegisEnemyBase> It(GetWorld()); It; ++It)
	{
		AAegisEnemyBase* E = *It;
		if (E->IsDead() || !E->GetEnemyData()) { continue; }
		if (FVector::Dist(E->GetActorLocation(), GetActorLocation()) > T->CalloutRange || !CanSee(E)) { continue; }
		const double* Last = LastCallout.Find(E);
		if (Last && Now - *Last < T->CalloutCooldown * 4.0) { continue; }
		const FGameplayTag EnemyRole = E->GetEnemyData()->Role;
		const TArray<FText>* Lines = nullptr;
		if (EnemyRole == AegisTags::Enemy_Role_GlassCannon) { Lines = &T->FragileLines; }
		else if (EnemyRole == AegisTags::Enemy_Role_Support) { Lines = &T->SupportLines; }
		else if (E->GetEnemyData()->bElite) { Lines = &T->RusherLines; }
		if (!Lines || Lines->Num() == 0) { continue; }
		const FText Line = PickTrueLine(*Lines, E->GetActorLocation() + FVector(0.f, 0.f, 40.f));
		if (Line.IsEmpty()) { continue; }
		Say(Line);
		MarkEnemy(E);
		LastCallout.Add(E, Now);
		NextLine = Now + T->CalloutCooldown;
		++Callouts;
		return;
	}
	if (!bCombat && Now >= NextChatter && !IsQuietTime() && (OwnChatter.Num() > 0 || T->ChatterLines.Num() > 0))
	{
		SayRandom(OwnChatter.Num() > 0 ? OwnChatter : T->ChatterLines);
		NextChatter = Now + T->ChatterInterval;
		NextLine = Now + T->CalloutCooldown;
	}
}

// ---------------------------------------------------------------- Fighting (§18.1.1)

bool AAegisCompanion::IsCombatNear() const
{
	const AAegisPlayerCharacter* P = GetPlayer();
	if (!P) { return false; }
	const float Range = GetTuning()->EngageRange;
	for (TActorIterator<AAegisEnemyBase> It(GetWorld()); It; ++It)
	{
		const AAegisEnemyBase* E = *It;
		if (E->IsDead() || E->IsBuried() || !E->GetDetection() || E->GetDetection()->GetAlarmState() != EAegisAlarmState::Combat) { continue; }
		if (FVector::Dist(E->GetActorLocation(), P->GetActorLocation()) < Range || FVector::Dist(E->GetActorLocation(), GetActorLocation()) < Range) { return true; }
	}
	return false;
}

float AAegisCompanion::ScoreTarget(const AAegisEnemyBase* E) const
{
	const AAegisPlayerCharacter* P = GetPlayer();
	if (!P) { return -1e9f; }
	float S = 0.f;
	const float ToPlayer = FVector::Dist(E->GetActorLocation(), P->GetActorLocation());
	if (E->IsAttacking() || E->IsChaining()) { S += 40.f; }                                // shooting / swinging at the player
	if (E->GetEnemyData() && E->GetEnemyData()->Role == AegisTags::Enemy_Role_Rusher && ToPlayer < 800.f) { S += 35.f; }
	const FVector View = P->GetControlRotation().Vector().GetSafeNormal2D();
	if (FVector::DotProduct(View, (E->GetActorLocation() - P->GetActorLocation()).GetSafeNormal2D()) < 0.5f) { S += 30.f; }   // flanking
	if (E->IsAimLaserOn()) { S += 50.f; }
	if (E->GetMaxHealth() > 0.f && E->GetHealth() / E->GetMaxHealth() < 0.3f) { S += 15.f; }
	if (E == Target.Get()) { S += 10.f; }                                                   // no flip-flopping
	S -= FVector::Dist(E->GetActorLocation(), GetActorLocation()) / 100.f;
	return S;
}

FVector AAegisCompanion::GetStandingEye() const
{
	const float Half = GetCapsuleComponent()->GetScaledCapsuleHalfHeight();
	return GetActorLocation() + FVector(0.f, 0.f, 145.f - Half);
}

bool AAegisCompanion::MayShoot(const AAegisEnemyBase* E) const
{
	if (!E || E->IsBeingExecuted() || E->IsCinematicHold()) { return false; }
	if (!E->IsGloryStaggered()) { return true; }
	const AAegisPlayerCharacter* P = GetPlayer();
	if (!P || P->IsInGloryKill()) { return false; }
	if (FVector::Dist(P->GetActorLocation(), E->GetActorLocation()) > GetTuning()->GloryLeaveRange) { return true; }   // the player cannot take it
	return LeftToPlayer.Get() == E && GetWorld()->GetTimeSeconds() - LeftToPlayerSince >= GetTuning()->GloryLeaveTime;
}

void AAegisCompanion::UpdateTarget()
{
	const double Now = GetWorld()->GetTimeSeconds();
	AAegisEnemyBase* Cur = Target.Get();
	// A glory-staggered enemy is the player's (§18.1.1) for a moment, while he is close enough to take it.
	if (Cur && Cur->IsGloryStaggered() && LeftToPlayer.Get() != Cur)
	{
		LeftToPlayer = Cur;
		LeftToPlayerSince = Now;
		Bark(GetTuning()->GloryLeaveLines, TEXT("GloryLeave"));
	}
	if (Cur && !MayShoot(Cur))
	{
		Cur = nullptr; Target = nullptr; NextTargetScore = 0.0;
	}
	const bool bInvalid = !Cur || Cur->IsDead() || Cur->IsBuried();
	if (!bInvalid && Now < NextTargetScore) { return; }
	NextTargetScore = Now + GetTuning()->TargetRescoreInterval;
	AAegisEnemyBase* Best = nullptr; float BestScore = -1e9f;
	const FVector Eye = GetStandingEye();   // kneeling behind cover must not lose the target
	for (TActorIterator<AAegisEnemyBase> It(GetWorld()); It; ++It)
	{
		AAegisEnemyBase* E = *It;
		if (E->IsDead() || E->IsBuried() || !MayShoot(E)) { continue; }
		if (!E->GetDetection() || E->GetDetection()->GetAlarmState() != EAegisAlarmState::Combat) { continue; }
		if (FVector::Dist(E->GetActorLocation(), GetActorLocation()) > GetTuning()->EngageRange) { continue; }
		if (!CanSeePoint(Eye, E->GetActorLocation() + FVector(0, 0, 30), E)) { continue; }
		const float S = ScoreTarget(E);
		if (S > BestScore) { BestScore = S; Best = E; }
	}
	if (Best != Target.Get())
	{
		Target = Best;
		TargetAcquired = Now;
		BurstLeft = 0;
		TargetHiddenSince = -1.0;
	}
	SetFacing(Best);
}

void AAegisCompanion::UpdateShooting()
{
	const UAegisCompanionTuning* T = GetTuning();
	const double Now = GetWorld()->GetTimeSeconds();
	if (Now >= MuzzleFlashEnd) { MuzzleFlash->SetIntensity(0.f); }
	AAegisEnemyBase* At = Target.Get();
	if (!At || !bCombat || !bFollowing) { BurstLeft = 0; return; }
	if (Now < ReloadEnd) { return; }
	if (AmmoInMag <= 0)
	{
		ReloadEnd = Now + T->ReloadTime;
		if (UAegisLocomotionAnim* B = GetBody()) { B->PlayMove(TEXT("Reload"), T->ReloadTime); }
		AmmoInMag = T->MagazineSize;
		BurstLeft = 0;
		if (T->ReloadSound) { UGameplayStatics::PlaySoundAtLocation(this, T->ReloadSound, GetActorLocation()); }
		if (FMath::FRand() < 0.5f) { Bark(T->ReloadLines, TEXT("Reload")); }
		return;
	}
	if (Now < TargetAcquired + T->ReactionDelay) { return; }
	// Only shoot what he faces and sees (turning takes a moment: it looks human).
	const FVector ToT = (At->GetActorLocation() - GetActorLocation()).GetSafeNormal2D();
	if (FVector::DotProduct(GetActorForwardVector().GetSafeNormal2D(), ToT) < 0.82f) { return; }
	// From the eye, not the muzzle: between bursts the pistol hangs below a low cover's edge.
	if (!CanSeePoint(GetStandingEye(), At->GetActorLocation() + FVector(0, 0, 30), At))
	{
		if (TargetHiddenSince < 0.0) { TargetHiddenSince = Now; }
		if (Now - TargetHiddenSince > 1.5) { NextTargetScore = 0.0; NextPosition = 0.0; }   // find another target / spot
		return;
	}
	TargetHiddenSince = -1.0;
	if (BurstLeft <= 0)
	{
		if (Now < NextBurst) { return; }
		BurstLeft = FMath::RandRange(T->BurstMin, FMath::Max(T->BurstMin, T->BurstMax));
		if (bIsCrouched) { NextShot = Now + T->StandUpTime; }   // up from behind the cover first (UpdatePose)
		if (!GetBody() && T->FireMontage && GetMesh() && GetMesh()->GetAnimInstance() && !GetMesh()->GetAnimInstance()->Montage_IsPlaying(T->FireMontage))
		{
			GetMesh()->GetAnimInstance()->Montage_Play(T->FireMontage, 1.f);
		}
	}
	if (Now < NextShot) { return; }
	FireShot(At);
	--BurstLeft;
	NextShot = Now + T->BurstShotInterval * FMath::FRandRange(0.85f, 1.15f);
	if (BurstLeft <= 0) { NextBurst = Now + FMath::FRandRange(T->BurstPauseMin, T->BurstPauseMax) * (bCoverSpot ? T->CoverPauseScale : 1.f); }
}

void AAegisCompanion::FireShot(AAegisEnemyBase* At)
{
	const UAegisCompanionTuning* T = GetTuning();
	const FVector Muzzle = GetMuzzleLocation();
	const float Dist = FVector::Dist(Muzzle, At->GetActorLocation());
	const float Far = FMath::Clamp((Dist - T->NearRange) / FMath::Max(1.f, T->FarRange - T->NearRange), 0.f, 1.f);
	const float HitChance = FMath::Lerp(T->HitChanceNear, T->HitChanceFar, Far);
	const bool bHeadAim = FMath::FRand() < T->HeadshotChance;
	FVector AimAt = At->GetActorLocation() + FVector(0, 0, 30);
	if (const USkeletalMeshComponent* M = At->GetMesh())
	{
		const FName Bone = bHeadAim ? FName(TEXT("head")) : FName(TEXT("spine_03"));
		if (M->DoesSocketExist(Bone)) { AimAt = M->GetSocketLocation(Bone); }
	}
	if (FMath::FRand() > HitChance)
	{
		// A miss: past the shoulder or into the cover next to him, never a laser-straight hit.
		const FVector Side = FVector::CrossProduct((AimAt - Muzzle).GetSafeNormal(), FVector::UpVector).GetSafeNormal();
		AimAt += Side * FMath::FRandRange(45.f, 110.f) * (FMath::RandBool() ? 1.f : -1.f) + FVector(0, 0, FMath::FRandRange(-40.f, 50.f));
	}
	const FVector Dir = FMath::VRandCone((AimAt - Muzzle).GetSafeNormal(), FMath::DegreesToRadians(0.6f));
	// The pistol is still coming up behind a low cover: the bullet goes over it from eye height (the tracer still starts at the gun).
	const FVector From = CanSeePoint(Muzzle, At->GetActorLocation() + FVector(0, 0, 30), At) ? Muzzle : GetStandingEye();
	const FVector ShotDir = From.Equals(Muzzle) ? Dir : (Muzzle + Dir * Dist - From).GetSafeNormal();
	const FVector End = From + ShotDir * (Dist + 400.f);
	FHitResult Hit;
	FCollisionQueryParams Q(SCENE_QUERY_STAT(EmreShot), true, this);
	if (AActor* P = GetPlayer()) { Q.AddIgnoredActor(P); }
	Q.bReturnPhysicalMaterial = true;
	const bool bHit = GetWorld()->LineTraceSingleByChannel(Hit, From, End, ECC_Visibility, Q);
	const FVector Impact = bHit ? FVector(Hit.ImpactPoint) : End;
	++ShotsFired;
	--AmmoInMag;
	if (UAegisLocomotionAnim* B = GetBody()) { B->AddKick(FMath::FRandRange(0.8f, 1.15f)); }
	if (bHit)
	{
		if (UAegisBulletHoleSubsystem* Holes = UAegisBulletHoleSubsystem::Get(this)) { Holes->AddHole(Hit, ShotDir); }
		if (!Cast<APawn>(Hit.GetActor())) { AegisShotFX::Impact(GetWorld(), Hit, ShotDir, TEXT("Companion")); }
		AAegisBreakableProp::HitByTrace(Hit, T->DamagePerShot, Dir);
		if (AAegisEnemyBase* E = Cast<AAegisEnemyBase>(Hit.GetActor()); E && !E->IsDead() && MayShoot(E))
		{
			const bool bHead = Hit.BoneName.ToString().Contains(TEXT("head")) || (Hit.GetComponent() && Hit.GetComponent()->ComponentHasTag(TEXT("Head")));
			E->NoteBulletHit(Hit, Dir);
			const float Dmg = E->ProcessPelletHit(Hit, Dir, T->DamagePerShot * (bHead ? T->HeadshotMultiplier : 1.f));
			UAegisDamageLibrary::ApplyDamage(this, E, Dmg, AegisTags::Damage_Type_Kinetic, nullptr, bHead);
			++ShotsHit;
			if (E->IsDead())
			{
				++Kills;
				UE_LOG(LogAegisGameplay, Log, TEXT("Emre killed %s"), *E->GetName());
				Bark(T->KillLines, TEXT("Kill"));
			}
		}
	}
	if (T->ShotSound) { UGameplayStatics::PlaySoundAtLocation(this, T->ShotSound, Muzzle, 0.8f, FMath::FRandRange(0.95f, 1.06f)); }
	const bool bOwnFX = AegisShotFX::Muzzle(GetWorld(), TEXT("Companion"), Muzzle, Dir) > 0;
	if (bOwnFX) { AegisShotFX::Tracer(GetWorld(), TEXT("Companion"), Muzzle, Impact); }
	if (T->TracerFX && !bOwnFX)
	{
		if (UNiagaraComponent* Tracer = UNiagaraFunctionLibrary::SpawnSystemAtLocation(this, T->TracerFX, Muzzle, Dir.Rotation(),
			FVector::OneVector, true, false, ENCPoolMethod::AutoRelease))
		{
			Tracer->SetVariablePosition(TEXT("User.MuzzlePosition"), Muzzle);
			UNiagaraDataInterfaceArrayFunctionLibrary::SetNiagaraArrayVector(Tracer, TEXT("User.ImpactPositions"), { Impact });
			Tracer->SetVariableBool(TEXT("User.Trigger"), true);
			Tracer->Activate(true);
		}
	}
	if (T->MuzzleFX && Weapon && !bOwnFX)
	{
		UNiagaraFunctionLibrary::SpawnSystemAtLocation(this, T->MuzzleFX, Muzzle, Dir.Rotation(), FVector(0.6f), true, true, ENCPoolMethod::AutoRelease);
	}
	MuzzleFlash->SetIntensity(T->MuzzleFlashIntensity * FMath::FRandRange(0.7f, 1.2f));
	MuzzleFlashEnd = GetWorld()->GetTimeSeconds() + 0.045;
}

void AAegisCompanion::UpdateCombatPosition()
{
	AAegisPlayerCharacter* P = GetPlayer();
	AAIController* AI = Cast<AAIController>(GetController());
	UNavigationSystemV1* NavSys = FNavigationSystem::GetCurrent<UNavigationSystemV1>(GetWorld());
	if (!P || !AI || !NavSys) { return; }
	const UAegisCompanionTuning* T = GetTuning();
	const double Now = GetWorld()->GetTimeSeconds();
	const FVector PL = P->GetActorLocation();
	if (FVector::Dist(GetActorLocation(), PL) > T->CatchUpTeleportDistance && P->GetCharacterMovement()->IsMovingOnGround()) { TeleportNearPlayer(); }
	// In the player's aim cone or too far from the player: move at once.
	const bool bInAim = IsInAimLine(GetActorLocation() + FVector(0, 0, 80)) && FVector::Dist(GetActorLocation(), PL) < 2500.f;
	const bool bFar = FVector::Dist2D(GetActorLocation(), PL) > T->CombatDistanceMax * 1.6f;
	if (Now < NextPosition && !bInAim && !bFar) { return; }
	NextPosition = Now + T->PositionInterval * FMath::FRandRange(0.85f, 1.2f);

	const AAegisEnemyBase* Threat = Target.Get();
	if (!Threat)
	{
		float BestD = 1e9f;
		for (TActorIterator<AAegisEnemyBase> It(GetWorld()); It; ++It)
		{
			if (It->IsDead() || !It->GetDetection() || It->GetDetection()->GetAlarmState() != EAegisAlarmState::Combat) { continue; }
			const float D = FVector::Dist(It->GetActorLocation(), PL);
			if (D < BestD) { BestD = D; Threat = *It; }
		}
	}
	TArray<const AAegisEnemyBase*> Close;
	for (TActorIterator<AAegisEnemyBase> It(GetWorld()); It; ++It)
	{
		if (!It->IsDead() && FVector::Dist(It->GetActorLocation(), PL) < T->CombatDistanceMax + T->EnemyKeepAway) { Close.Add(*It); }
	}
	const FVector Fwd = P->GetControlRotation().Vector().GetSafeNormal2D();
	const FVector Vel = P->GetVelocity().GetSafeNormal2D();
	FVector Best = GetActorLocation(); float BestScore = -1e9f; bool bBestCover = false; bool bFound = false;
	const int32 N = FMath::Max(4, T->PositionSamples);
	const float Phase = FMath::FRandRange(0.f, 360.f / N);
	const float FloorZ = PL.Z - P->GetCapsuleComponent()->GetScaledCapsuleHalfHeight();
	TArray<FVector, TInlineAllocator<64>> Candidates;
	if (bHaveCombatSpot) { Candidates.Add(CombatSpot); }   // staying is always an option
	for (int32 i = 0; i < N; ++i)
	{
		const float R = FMath::Lerp(T->CombatDistanceMin, T->CombatDistanceMax, (i % 3) / 2.f);
		const FVector S = PL + Fwd.RotateAngleAxis(Phase + i * 360.f / N, FVector::UpVector) * R;
		Candidates.Add(S);
		if (!Threat) { continue; }
		// A low wall between the sample and the threat: the spot right behind it.
		const FVector Low(S.X, S.Y, FloorZ + 60.f);
		const FVector Dir = (Threat->GetActorLocation() - S).GetSafeNormal2D();
		FHitResult Wall;
		FCollisionQueryParams Q(SCENE_QUERY_STAT(EmreCover), false, this);
		Q.AddIgnoredActor(P);
		if (GetWorld()->LineTraceSingleByChannel(Wall, Low, Low + Dir * T->CoverSearchLength, ECC_Visibility, Q)
			&& !Wall.bStartPenetrating && !Cast<APawn>(Wall.GetActor()))
		{
			const FVector Behind = Wall.ImpactPoint - Dir * 75.f;
			if (FVector::Dist2D(Behind, PL) <= T->CombatDistanceMax * 1.2f) { Candidates.Add(FVector(Behind.X, Behind.Y, FloorZ)); }
		}
	}
	for (FVector C : Candidates)
	{
		FNavLocation Nav;
		if (!NavSys->ProjectPointToNavigation(C, Nav, FVector(200, 200, 300))) { continue; }
		C = Nav.Location;
		if (FMath::Abs(C.Z - PL.Z) > 350.f) { continue; }
		if (IsInAimLine(C + FVector(0, 0, 80))) { continue; }
		const FVector Rel = (C - PL).GetSafeNormal2D();
		if (!Vel.IsNearlyZero() && FVector::DotProduct(Rel, Vel) > 0.8f) { continue; }   // never on the player's way
		float Score = 0.f;
		bool bCover = false;
		if (Threat)
		{
			const FVector ThreatAt = Threat->GetActorLocation() + FVector(0, 0, 30);
			if (CanSeePoint(C + FVector(0, 0, 140), ThreatAt, Threat)) { Score += 50.f; }
			const FVector ToThreat = (ThreatAt - C).GetSafeNormal2D();
			const bool bLow = !CanSeePoint(C + FVector(0, 0, 60), C + FVector(0, 0, 60) + ToThreat * T->CoverProbeLength);
			const bool bHigh = !CanSeePoint(C + FVector(0, 0, 150), C + FVector(0, 0, 150) + ToThreat * T->CoverProbeLength);
			if (bLow && !bHigh) { Score += 40.f; bCover = true; }
			else if (bLow && bHigh) { Score += 10.f; }
		}
		for (const AAegisEnemyBase* E : Close)
		{
			if (FVector::Dist(E->GetActorLocation(), C) < T->EnemyKeepAway) { Score -= 40.f; }
		}
		if (FVector::DotProduct(Rel, Fwd) > 0.5f) { Score -= 30.f; }   // stay beside / behind, not in front
		Score -= FVector::Dist(C, GetActorLocation()) * 0.02f;
		if (bHaveCombatSpot && FVector::Dist(C, CombatSpot) < 150.f) { Score += 15.f; }
		if (Score > BestScore) { BestScore = Score; Best = C; bBestCover = bCover; bFound = true; }
	}
	if (!bFound) { return; }
	DesiredLocation = Best;
	CombatSpot = Best;
	bHaveCombatSpot = true;
	bCoverSpot = bBestCover;
	if (FVector::Dist2D(Best, GetActorLocation()) > 120.f)
	{
		AI->MoveToLocation(Best, 50.f, true, true, false, true);
	}
}

void AAegisCompanion::UpdatePose()
{
	// Combat: down behind cover between bursts and while reloading, up to shoot. Stealth: down with the player.
	bool bWantCrouch = false;
	if (Mode == EAegisEmreMode::Revive) { bWantCrouch = ReviveStep == EReviveStep::Reviving && !GetBody(); }
	else if (bCombat && bFollowing)
	{
		const bool bSettled = GetVelocity().Size2D() < 60.f;
		// A reload goes on one knee anywhere; behind cover he also stays down between bursts.
		bWantCrouch = bSettled && (IsReloading() || (bCoverSpot && BurstLeft <= 0));
	}
	else { bWantCrouch = bStealthCrouch; }
	if (bWantCrouch && !bIsCrouched) { Crouch(); }
	else if (!bWantCrouch && bIsCrouched) { UnCrouch(); }
	if (UAegisLocomotionAnim* B = GetBody())
	{
		// Behind cover and for a reload on one knee, sneaking with bent knees; a helping hand has its own move.
		const bool bKneel = bWantCrouch && !bStealthCrouch && Mode != EAegisEmreMode::Revive;
		B->SetKneeling(bKneel);
		B->SetCrouched(bWantCrouch && !bKneel && Mode != EAegisEmreMode::Revive);
		return;
	}
	// The ABP has no crouch pose: a looping kneel montage shows it (same slot as the fire montage, so each one interrupts the other).
	UAnimMontage* Kneel = GetTuning()->KneelMontage;
	UAnimInstance* Anim = GetMesh() ? GetMesh()->GetAnimInstance() : nullptr;
	if (Kneel && Anim)
	{
		const bool bKneeling = Anim->Montage_IsPlaying(Kneel);
		if (bWantCrouch && !bKneeling) { Anim->Montage_Play(Kneel, 1.f); }
		else if (!bWantCrouch && bKneeling) { Anim->Montage_Stop(0.2f, Kneel); }
	}
}

// ---------------------------------------------------------------- Supply (§18.1.2)

bool AAegisCompanion::StartSupply(EAegisSupplyKind Kind)
{
	AAegisPlayerCharacter* P = GetPlayer();
	UAegisPlayerAssistComponent* Assist = GetAssist();
	if (!P || !Assist || bDead || Mode == EAegisEmreMode::Revive || Mode == EAegisEmreMode::Supply) { return false; }
	if (!Assist->BeginSupplyLock(this)) { return false; }
	const UAegisCompanionTuning* T = GetTuning();
	const double Now = GetWorld()->GetTimeSeconds();
	Mode = EAegisEmreMode::Supply;
	SupplyKind = Kind;
	SupplyStart = Now;
	bSupplyThrown = false;
	if (Kind == EAegisSupplyKind::Health) { NextHealthSupply = Now + T->HealthCooldown; } else { NextAmmoSupply = Now + T->AmmoCooldown; }
	if (AAIController* AI = Cast<AAIController>(GetController())) { AI->StopMovement(); }
	SetFacing(P);
	if (bIsCrouched) { UnCrouch(); }
	if (UAegisLocomotionAnim* B = GetBody()) { B->PlayMove(TEXT("Throw")); }
	const bool bHealthPack = Kind == EAegisSupplyKind::Health;
	ShowProp(bHealthPack ? T->HealthPackMesh.Get() : T->AmmoPackMesh.Get(), nullptr, T->PackScale, bHealthPack ? T->HealthGlow : T->AmmoGlow);
	SayRandom(Kind == EAegisSupplyKind::Health ? T->HealthLines : T->AmmoLines);
	NextLine = Now + 2.5;
	UE_LOG(LogAegisGameplay, Log, TEXT("Emre throws %s to the player"), Kind == EAegisSupplyKind::Health ? TEXT("a health pack") : TEXT("an ammo box"));
	return true;
}

void AAegisCompanion::UpdateSupply()
{
	const UAegisCompanionTuning* T = GetTuning();
	const double Now = GetWorld()->GetTimeSeconds();
	AAegisPlayerCharacter* P = GetPlayer();
	UAegisPlayerAssistComponent* Assist = GetAssist();
	if (!P || !Assist) { return; }
	if (Mode == EAegisEmreMode::Supply)
	{
		if (!bSupplyThrown && Now >= SupplyStart + T->ThrowDelay)
		{
			bSupplyThrown = true;
			const bool bHealth = SupplyKind == EAegisSupplyKind::Health;
			if (bHealth) { ++HealthThrows; } else { ++AmmoThrows; }
			if (T->ThrowSound) { UGameplayStatics::PlaySoundAtLocation(this, T->ThrowSound, GetActorLocation()); }
			FActorSpawnParameters SP;
			SP.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
			const FVector From = HandProp->IsVisible() ? HandProp->GetComponentLocation() : GetHandLocation();
			ShowProp(nullptr, nullptr, 1.f, FLinearColor::Black, false);
			if (AAegisCompanionThrowable* Pack = GetWorld()->SpawnActor<AAegisCompanionThrowable>(AAegisCompanionThrowable::StaticClass(), From, FRotator::ZeroRotator, SP))
			{
				TWeakObjectPtr<UAegisPlayerAssistComponent> WeakAssist = Assist;
				TWeakObjectPtr<AAegisCompanion> WeakThis = this;
				const EAegisSupplyKind Kind = SupplyKind;
				Pack->Launch(bHealth ? EAegisThrowKind::HealthPack : EAegisThrowKind::AmmoBox, From, Assist->GetCatchPoint(), T->FlightTime, T->FlightArc,
					bHealth ? T->HealthPackMesh.Get() : T->AmmoPackMesh.Get(), nullptr, T->PackScale, bHealth ? T->HealthGlow : T->AmmoGlow,
					[WeakAssist]() { return WeakAssist.IsValid() ? WeakAssist->GetCatchPoint() : FVector::ZeroVector; },
					[WeakAssist, WeakThis, Kind](AAegisCompanionThrowable*)
					{
						if (WeakAssist.IsValid()) { WeakAssist->CatchSupply(Kind); }
						if (WeakThis.IsValid() && WeakThis->Mode == EAegisEmreMode::Supply) { WeakThis->Mode = EAegisEmreMode::Follow; WeakThis->SetFacing(nullptr); }
					});
			}
		}
		// Safety: never hold the player's view for long.
		if (Now > SupplyStart + T->ThrowDelay + T->FlightTime + 1.5)
		{
			Assist->CancelSupplyLock();
			Mode = EAegisEmreMode::Follow;
			SetFacing(nullptr);
		}
		return;
	}
	if (Now < NextSupplyCheck || !bHelpInCombat || Mode == EAegisEmreMode::Revive) { return; }
	NextSupplyCheck = Now + 0.25;
	if (P->IsDead() || Assist->IsDowned() || Assist->IsActionLocked() || P->IsInGloryKill() || (bStealthCrouch && !bCombat)) { return; }
	const float HealthFrac = P->GetMaxHealth() > 0.f ? P->GetHealth() / P->GetMaxHealth() : 1.f;
	const UAegisWeaponInventoryComponent* Inv = P->GetWeaponInventory();
	EAegisSupplyKind Kind;
	if (HealthFrac <= T->HealthThreshold && Now >= NextHealthSupply) { Kind = EAegisSupplyKind::Health; }
	else if (Inv && Inv->GetCurrentWeapon() && Inv->GetCurrentAmmoFraction() <= T->AmmoThreshold && Now >= NextAmmoSupply) { Kind = EAegisSupplyKind::Ammo; }
	else { return; }
	const FVector Eye = P->GetPawnViewLocation();
	if (FVector::Dist(GetActorLocation(), P->GetActorLocation()) > T->SupplyMaxDistance || !CanSeePoint(GetActorLocation() + FVector(0, 0, 60), Eye))
	{
		if (bFollowing) { if (AAIController* AI = Cast<AAIController>(GetController())) { AI->MoveToActor(P, T->SupplyMaxDistance * 0.5f); } }
		return;
	}
	StartSupply(Kind);
}

// ---------------------------------------------------------------- Revive (§18.1.3)

void AAegisCompanion::NotifyPlayerDowned()
{
	if (bDead) { return; }
	const UAegisCompanionTuning* T = GetTuning();
	bResumeTask = !bFollowing;
	Mode = EAegisEmreMode::Revive;
	ReviveStep = EReviveStep::Approach;
	ReviveStepStart = GetWorld()->GetTimeSeconds();
	ReviveStartTime = ReviveStepStart;
	NextReviveMove = 0.0;
	bEmpThrown = false;
	BurstLeft = 0;
	SetFacing(nullptr);
	GetCharacterMovement()->MaxWalkSpeed = T->SprintSpeed;
	if (bIsCrouched) { UnCrouch(); }
	SayRandom(T->DownedLines);
	NextLine = GetWorld()->GetTimeSeconds() + 2.5;
}

bool AAegisCompanion::IsEmpNeeded() const
{
	const AAegisPlayerCharacter* P = GetPlayer();
	if (!P) { return false; }
	const float R = GetTuning()->EmpRadius * GetTuning()->EmpNeededRadiusScale;
	for (TActorIterator<AAegisEnemyBase> It(GetWorld()); It; ++It)
	{
		if (It->IsDead() || It->IsBuried() || !It->GetDetection() || It->GetDetection()->GetAlarmState() != EAegisAlarmState::Combat) { continue; }
		if (FVector::Dist(It->GetActorLocation(), P->GetActorLocation()) < R) { return true; }
	}
	return false;
}

void AAegisCompanion::PlantEmp()
{
	const UAegisCompanionTuning* T = GetTuning();
	AAegisPlayerCharacter* P = GetPlayer();
	if (!P) { return; }
	bEmpThrown = true;
	bEmpBlown = false;
	++EmpThrows;
	ReviveStep = EReviveStep::Planting;
	ReviveStepStart = GetWorld()->GetTimeSeconds();
	if (AAIController* AI = Cast<AAIController>(GetController())) { AI->StopMovement(); }
	SetFacing(P);
	SayRandom(T->EmpLines);
	NextLine = ReviveStepStart + 2.5;
	if (UAegisLocomotionAnim* B = GetBody()) { B->PlayMove(TEXT("Emp")); }
	ShowProp(T->EmpMesh, T->EmpMaterial, T->EmpScale, T->EmpColor);
	if (T->EmpArmSound) { UGameplayStatics::PlaySoundAtLocation(this, T->EmpArmSound, GetActorLocation()); }
	UE_LOG(LogAegisGameplay, Log, TEXT("Emre plants an EMP next to the downed player"));
}

void AAegisCompanion::DetonateEmp(const FVector& Where, const FVector& Device)
{
	const UAegisCompanionTuning* T = GetTuning();
	if (T->EmpBlastSound) { UGameplayStatics::PlaySoundAtLocation(this, T->EmpBlastSound, Device); }
	if (T->EmpBlastFX) { AAegisShockwaveFX::SpawnShockwave(GetWorld(), T->EmpBlastFX, Device, T->EmpRadius, 1.f, this); }
	int32 Hit = 0;
	for (TActorIterator<AAegisEnemyBase> It(GetWorld()); It; ++It)
	{
		AAegisEnemyBase* E = *It;
		if (E->IsDead() || E->IsBuried()) { continue; }
		const float D = FVector::Dist2D(E->GetActorLocation(), Where);
		if (D > T->EmpRadius) { continue; }
		FVector Away = (E->GetActorLocation() - Where).GetSafeNormal2D();
		if (Away.IsNearlyZero()) { Away = FVector(FMath::FRandRange(-1.f, 1.f), FMath::FRandRange(-1.f, 1.f), 0.f).GetSafeNormal(); }
		const float Strength = 1.f - D / FMath::Max(1.f, T->EmpRadius);
		const FVector Push = Away * FMath::Lerp(T->EmpPushMin, T->EmpPushMax, Strength) + FVector(0, 0, T->EmpPushUp * (0.5f + 0.5f * Strength));
		E->ApplyEmpStun(E->GetBoss() ? T->EmpBossSlowTime : T->EmpStunTime, E->GetBoss() ? FVector::ZeroVector : Push, T->EmpSparkFX);
		++Hit;
	}
	EmpStunned += Hit;
	if (AAegisPlayerCharacter* P = GetPlayer()) { P->AddCameraShake(3.f); }
	UE_LOG(LogAegisGameplay, Log, TEXT("EMP: %d enemies stunned and pushed"), Hit);
}

void AAegisCompanion::EndRevive()
{
	const UAegisCompanionTuning* T = GetTuning();
	Mode = bResumeTask ? EAegisEmreMode::Task : EAegisEmreMode::Follow;
	bFollowing = !bResumeTask;
	GetCharacterMovement()->MaxWalkSpeed = T->RunSpeed;
	SetFacing(nullptr);
	if (UAegisPlayerAssistComponent* Assist = GetAssist()) { Assist->SetHelper(nullptr); }
	if (HandProp->GetAttachParent() == GetMesh()) { ShowProp(nullptr, nullptr, 1.f, FLinearColor::Black, false); }
	if (bResumeTask && bHaveTaskSpot) { MoveNear(TaskSpot); }
	NextPosition = 0.0;
	NextTargetScore = 0.0;
}

void AAegisCompanion::BeginHelp()
{
	const UAegisCompanionTuning* T = GetTuning();
	if (AAIController* AI = Cast<AAIController>(GetController())) { AI->StopMovement(); }
	ReviveStep = EReviveStep::Reviving;
	ReviveStepStart = GetWorld()->GetTimeSeconds();
	HelpFrom = GetActorLocation();
	bClasped = false;
	SetFacing(GetPlayer());
	if (UAegisPlayerAssistComponent* Assist = GetAssist()) { Assist->SetHelper(this); }
	if (UAegisLocomotionAnim* B = GetBody()) { B->PlayMove(TEXT("Help"), T->ReviveTime); }
}

void AAegisCompanion::UpdateRevive()
{
	const UAegisCompanionTuning* T = GetTuning();
	AAegisPlayerCharacter* P = GetPlayer();
	UAegisPlayerAssistComponent* Assist = GetAssist();
	AAIController* AI = Cast<AAIController>(GetController());
	if (!P || !Assist || !AI || !Assist->IsDowned() || P->IsDead())
	{
		EndRevive();
		return;
	}
	const double Now = GetWorld()->GetTimeSeconds();
	const FVector PL = P->GetActorLocation();
	const float D = FMath::Abs(GetActorLocation().Z - PL.Z) > 260.f ? FVector::Dist(GetActorLocation(), PL) : FVector::Dist2D(GetActorLocation(), PL);   // a floor below is not near
	switch (ReviveStep)
	{
	case EReviveStep::Approach:
	{
		// GDD §21.7: right next to the player he slams the EMP down; if he cannot get that close, from where he is.
		const bool bNoCloser = Now - ReviveStepStart > 3.5 && D <= T->EmpThrowRange && GetVelocity().Size2D() < 10.f;
		if (!bEmpThrown && (D <= T->EmpPlantRange || bNoCloser) && IsEmpNeeded())
		{
			PlantEmp();
			return;
		}
		// He may come to rest a little outside the reach (a step, an edge of the navmesh, another body): he bends down there all the same.
		// 23.12.2026: he stood 161 cm away with a reach of 160 and let the player bleed out.
		const bool bAtRest = Now - ReviveStepStart > 1.5 && D <= T->ReviveReach * 1.5f && GetVelocity().Size2D() < 10.f;
		if ((D <= T->ReviveReach || bAtRest) && (bEmpThrown || !IsEmpNeeded()))
		{
			AI->StopMovement();
			BeginHelp();
			return;
		}
		if (Now >= NextReviveMove)
		{
			NextReviveMove = Now + 0.5;
			const FVector Side = (GetActorLocation() - PL).GetSafeNormal2D();
			if (!MoveNear(PL + Side * 40.f)) { AI->MoveToActor(P, 40.f); }   // a walk ends up to 75 cm before its goal (acceptance + capsule)
			bFollowing = false;
		}
		// Stuck (no path, a gap): give it 7 s, then appear next to the player rather than let him bleed out.
		if (Now - ReviveStepStart > 7.0 && D > T->ReviveReach * 2.f)
		{
			TeleportNearPlayer();
			ReviveStepStart = Now;
		}
		break;
	}
	case EReviveStep::Planting:
	{
		const double Age = Now - ReviveStepStart;
		PropGlow->SetIntensity(20.f + 60.f * FMath::Square(FMath::Abs(FMath::Sin(float(Age) * (6.f + 22.f * float(Age))))));   // beeps faster and faster
		if (!bEmpBlown && Age >= T->EmpSlamTime)
		{
			bEmpBlown = true;
			auto Floor = [this, P](FVector At)
			{
				FHitResult Ground;
				FCollisionQueryParams Q(SCENE_QUERY_STAT(EmpGround), false, P);
				Q.AddIgnoredActor(this);
				if (GetWorld()->LineTraceSingleByChannel(Ground, At + FVector(0, 0, 40), At - FVector(0, 0, 400), ECC_Visibility, Q)) { At = Ground.ImpactPoint; }
				return At;
			};
			const FVector Device = Floor(HandProp->IsVisible() ? HandProp->GetComponentLocation() : GetHandLocation());
			// It stays on the floor, burnt out, until the player stands again.
			HandProp->DetachFromComponent(FDetachmentTransformRules::KeepWorldTransform);
			HandProp->SetWorldLocationAndRotation(Device + FVector(0, 0, 3.f), FRotator(0.f, GetActorRotation().Yaw, 0.f));
			PropGlow->SetIntensity(4.f);
			PropHideAt = Now + 6.0;
			DetonateEmp(Floor(PL), Device + FVector(0, 0, 8.f));
		}
		if (Age >= T->EmpEndTime)
		{
			if (D <= T->ReviveReach * 1.6f) { BeginHelp(); }
			else { ReviveStep = EReviveStep::Approach; ReviveStepStart = Now; NextReviveMove = 0.0; }
		}
		break;
	}
	case EReviveStep::Reviving:
	{
		if (D > T->ReviveReach * 1.6f + 60.f)
		{
			Assist->SetHelper(nullptr);
			if (UAegisLocomotionAnim* B = GetBody()) { B->StopMove(TEXT("Help")); }
			// The player crawled away: follow and start again.
			Assist->SetReviveProgress(0.f);
			ReviveStep = EReviveStep::Approach;
			ReviveStepStart = Now;
			NextReviveMove = 0.0;
			break;
		}
		const float Prog = FMath::Clamp(float(Now - ReviveStepStart) / T->ReviveTime, 0.f, 1.f);
		Assist->SetReviveProgress(Prog);
		// He slides in to an arm's length while he goes down on the knee.
		{
			const FVector Away = (HelpFrom - PL).GetSafeNormal2D();
			const float A = FMath::SmoothStep(0.f, 1.f, Prog / 0.16f);
			const FVector Goal = PL + Away * FMath::Lerp((float)FVector::Dist2D(HelpFrom, PL), T->HelpDistance, A);
			SetActorLocation(FVector(Goal.X, Goal.Y, GetActorLocation().Z), true);
		}
		if (UAegisLocomotionAnim* B = GetBody())
		{
			B->SetHandTarget(Assist->GetHelpPoint());
			B->SetLook(true, P->GetPawnViewLocation());
		}
		if (!bClasped && Prog >= 0.38f)
		{
			bClasped = true;
			P->AddCameraShake(0.7f);
			if (T->HandClaspSound) { UGameplayStatics::PlaySoundAtLocation(this, T->HandClaspSound, Assist->GetHelpPoint()); }
		}
		if (Prog >= 1.f)
		{
			Assist->Revive(T->ReviveHealthFraction, T->ReviveInvulnTime);
			++Revives;
			SayRandom(T->ReviveLines);
			NextLine = Now + 2.5;
			EndRevive();
		}
		break;
	}
	}
}

// ---------------------------------------------------------------- Scripted moves

void AAegisCompanion::MoveToHack(const FVector& Where)
{
	if (!bHaveTaskSpot || FVector::Dist(TaskSpot, Where) > 50.f) { TaskNearest = MAX_flt; }   // a terminal repeats its call every second
	TaskSpot = Where;
	bHaveTaskSpot = true;
	if (Mode == EAegisEmreMode::Revive || Mode == EAegisEmreMode::Supply)
	{
		bResumeTask = true;   // after the revive / throw he goes back to the terminal
		return;
	}
	Mode = EAegisEmreMode::Task;
	if (!MoveNear(Where))
	{
		bFollowing = false;
		if (AAIController* AI = Cast<AAIController>(GetController())) { AI->MoveToLocation(Where, 40.f, true, true, true, true); }
	}
}

bool AAegisCompanion::MoveNear(const FVector& Where)
{
	bFollowing = false;
	AAIController* AI = Cast<AAIController>(GetController());
	UNavigationSystemV1* NavSys = FNavigationSystem::GetCurrent<UNavigationSystemV1>(GetWorld());
	if (!AI || !NavSys) { return false; }
	// A spot near a ledge or a jetty edge is outside the navmesh: the AI drops such an order and he stands still.
	FNavLocation Nav;
	if (!NavSys->ProjectPointToNavigation(Where, Nav, FVector(150.f, 150.f, 300.f))) { return false; }
	return AI->MoveToLocation(Nav.Location, 40.f, true, true, false, true) != EPathFollowingRequestResult::Failed;
}

void AAegisCompanion::ScriptedDeath()
{
	bDead = true;
	bFollowing = false;
	bHelpInCombat = false;
	if (AAIController* AI = Cast<AAIController>(GetController())) { AI->StopMovement(); }
	SetActorHiddenInGame(true);
	SetActorEnableCollision(false);
	if (AAegisPlayerCharacter* P = GetPlayer()) { P->BeginOverdrive(); }
}

void AAegisCompanion::UpdateFootsteps(float Dt)
{
	// GDD §10: he is heard running along, a little softer than the enemies.
	const int32 Plants = FootPlants.Update(GetMesh(), Dt);
	const float Speed = GetVelocity().Size2D();
	const double Now = GetWorld()->GetTimeSeconds();
	const UAegisFootstepSettings* S = UAegisFootstepSettings::Get();
	if (Plants <= 0 || Speed < 80.f || !GetCharacterMovement()->IsMovingOnGround() || Now - LastStepTime < S->MinStepInterval) { return; }
	LastStepTime = Now;
	FAegisStepParams P;
	P.Volume = S->CompanionVolume * FMath::Lerp(0.55f, 1.f, FMath::Clamp(Speed / 500.f, 0.f, 1.f));
	P.Pitch = 1.03f;
	P.Attenuation = S->CompanionAttenuation.LoadSynchronous();
	AegisFootsteps::PlayStep(this, GetActorLocation() - FVector(0.f, 0.f, GetSimpleCollisionHalfHeight()), P);
	++StepCount;
}

void AAegisCompanion::UpdateBody(float Dt)
{
	if (PropHideAt > 0.0 && GetWorld()->GetTimeSeconds() > PropHideAt) { ShowProp(nullptr, nullptr, 1.f, FLinearColor::Black, false); }
	UAegisLocomotionAnim* B = GetBody();
	if (!B) { return; }
	const UAegisCompanionTuning* T = GetTuning();
	const AAegisEnemyBase* At = Target.Get();
	const bool bFight = bCombat && bFollowing && At && Mode != EAegisEmreMode::Revive && Mode != EAegisEmreMode::Supply;
	B->SetAim(bFight && !IsReloading() && (BurstLeft > 0 || !bIsCrouched), bFight ? At->GetActorLocation() + FVector(0, 0, 30) : FVector::ZeroVector);
	// Looks at the player when he is near and nothing happens, else ahead.
	const AAegisPlayerCharacter* P = GetPlayer();
	if (Mode != EAegisEmreMode::Revive)
	{
		const bool bLook = P && !bCombat && GetVelocity().Size2D() < 60.f && FVector::Dist(P->GetActorLocation(), GetActorLocation()) < 700.f && B->GetMove() != TEXT("Type");
		B->SetLook(bLook || Mode == EAegisEmreMode::Supply, P ? P->GetPawnViewLocation() : FVector::ZeroVector);
	}
	float Speed = Mode == EAegisEmreMode::Revive ? T->SprintSpeed : bFight ? T->CombatSpeed : bStealthCrouch ? T->StealthSpeed : T->RunSpeed;
	if (Mode == EAegisEmreMode::Follow && P && !bStealthCrouch)
	{
		// Walks when he is nearly there, runs when the player is far: never a run of two steps.
		const float D = FVector::Dist2D(GetActorLocation(), P->GetActorLocation());
		Speed = FMath::GetMappedRangeValueClamped(FVector2D(T->FollowMaxDistance * 0.7f, T->FollowMaxDistance * 1.6f), FVector2D(300.f, T->RunSpeed), D);
	}
	GetCharacterMovement()->MaxWalkSpeed = FMath::FInterpTo(GetCharacterMovement()->MaxWalkSpeed, Speed, Dt, 5.f);
	GetCharacterMovement()->MaxWalkSpeedCrouched = GetCharacterMovement()->MaxWalkSpeed;
}

void AAegisCompanion::Tick(float Dt)
{
	Super::Tick(Dt);
	UpdateFootsteps(Dt);
	if (bDead) { return; }
	UpdateBody(Dt);
	// Off an edge or through a gap: back to the player before he is gone (also while the player lies on the ground).
	FallTime = GetCharacterMovement()->IsFalling() ? FallTime + Dt : 0.f;
	if (FallTime > 1.4f && !GetAttachParentActor() && TeleportNearPlayer()) { FallTime = 0.f; GetCharacterMovement()->StopMovementImmediately(); }
	// Pressed against the player's eyes in a tight room his head filled the whole screen: not drawn while the camera is that close.
	if (const AAegisPlayerCharacter* Near = GetPlayer())
	{
		const FVector Eye = Near->GetPawnViewLocation();
		const float Gap = FMath::PointDistToSegment(Eye, GetActorLocation() - FVector(0, 0, 60.f), GetActorLocation() + FVector(0, 0, 85.f));
		const bool bHide = Gap < (!GetMesh()->IsVisible() ? 85.f : 62.f);
		if (GetMesh()->IsVisible() == bHide) { GetMesh()->SetVisibility(!bHide, true); }
	}
	const double Now = GetWorld()->GetTimeSeconds();
	if (Now >= MuzzleFlashEnd && MuzzleFlash) { MuzzleFlash->SetIntensity(0.f); }
	bCombat = bHelpInCombat && IsCombatNear();
	UpdateStealth();
	if (Mode == EAegisEmreMode::Revive)
	{
		UpdateRevive();
		UpdatePose();
		return;
	}
	UpdateSupply();
	if (Mode == EAegisEmreMode::Supply) { UpdatePose(); return; }

	if (!bFollowing) { Mode = EAegisEmreMode::Task; }
	if (Mode == EAegisEmreMode::Task && bHaveTaskSpot)
	{
		// A closed door or a gap on the way to the terminal: after 8 s without getting closer he appears next to the player
		// (who stands in the right room) and walks from there, or the chapter could not go on.
		const float Left = FVector::Dist2D(GetActorLocation(), TaskSpot);
		// Left far behind he would walk there for up to a minute: the catch-up rule of following counts here too.
		const AAegisPlayerCharacter* Ahead = GetPlayer();
		if (Ahead && Now >= NextTaskCatchUp && FVector::Dist(GetActorLocation(), Ahead->GetActorLocation()) > GetTuning()->CatchUpTeleportDistance
			&& FVector::Dist2D(Ahead->GetActorLocation(), TaskSpot) < Left && Ahead->GetCharacterMovement()->IsMovingOnGround())
		{
			NextTaskCatchUp = Now + 1.0;
			if (TeleportNearPlayer())
			{
				TaskNearest = MAX_flt;
				TaskNearestAt = Now;
				MoveToHack(FVector(TaskSpot));
			}
		}
		else if (Left < TaskNearest - 50.f) { TaskNearest = Left; TaskNearestAt = Now; }
		else if (Left < 250.f) { TaskNearestAt = Now; }
		else if (Now - TaskNearestAt > 8.0)
		{
			TaskNearestAt = Now;
			const AAegisPlayerCharacter* P = GetPlayer();
			if (P && FVector::Dist2D(P->GetActorLocation(), TaskSpot) < Left && TeleportNearPlayer())
			{
				TaskNearest = MAX_flt;
				MoveToHack(FVector(TaskSpot));
			}
		}
	}
	else { Mode = bCombat ? EAegisEmreMode::Combat : EAegisEmreMode::Follow; }
	if (bCombat && bFollowing)
	{
		UpdateTarget();
		UpdateCombatPosition();
		UpdateShooting();
		// GDD §18.1 test: never more than 1 s inside the player's aim cone.
		const AAegisPlayerCharacter* P = GetPlayer();
		if (P && IsInAimLine(GetActorLocation() + FVector(0, 0, 80)) && FVector::Dist(GetActorLocation(), P->GetActorLocation()) < 2500.f)
		{
			AimLineTime += Dt;
			LongestAimLine = FMath::Max(LongestAimLine, AimLineTime);
		}
		else { AimLineTime = 0.f; }
	}
	else
	{
		if (Target.IsValid()) { Target = nullptr; SetFacing(nullptr); }
		bHaveCombatSpot = false;
		bCoverSpot = false;
		AimLineTime = 0.f;
		if (bFollowing) { UpdateFollow(Dt); }
	}
	UpdatePose();
	UpdateCallouts();
}
