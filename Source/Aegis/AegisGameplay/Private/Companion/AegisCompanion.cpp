// GDD §4.13 Emre companion AI · AAegisCompanion

#include "Companion/AegisCompanion.h"
#include "Data/AegisCompanionTuning.h"
#include "Combat/AegisSubtitleSubsystem.h"
#include "Enemies/AegisEnemyBase.h"
#include "Enemies/AegisDetectionComponent.h"
#include "Data/AegisEnemyData.h"
#include "Data/AegisWeaponData.h"
#include "Data/AegisLootTuning.h"
#include "Loot/AegisLootSubsystem.h"
#include "Weapons/AegisWeaponBase.h"
#include "Weapons/AegisWeaponInventoryComponent.h"
#include "GAS/AegisDamageLibrary.h"
#include "AegisPlayerCharacter.h"
#include "AegisGameplayTags.h"
#include "AegisGameplay.h"
#include "AIController.h"
#include "Components/CapsuleComponent.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "Kismet/GameplayStatics.h"
#include "NavigationSystem.h"
#include "Navigation/PathFollowingComponent.h"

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
	GetCharacterMovement()->bUseRVOAvoidance = false;
}

const UAegisCompanionTuning* AAegisCompanion::GetTuning() const
{
	return Tuning ? Tuning.Get() : GetDefault<UAegisCompanionTuning>();
}

void AAegisCompanion::BeginPlay()
{
	Super::BeginPlay();
	GetCharacterMovement()->MaxWalkSpeed = GetTuning()->RunSpeed;
	NextChatter = GetWorld()->GetTimeSeconds() + GetTuning()->ChatterInterval * 0.5;
}

AAegisPlayerCharacter* AAegisCompanion::GetPlayer() const
{
	return Cast<AAegisPlayerCharacter>(UGameplayStatics::GetPlayerPawn(this, 0));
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

void AAegisCompanion::ResetCooldowns()
{
	NextAmmo = 0.0; NextShot = 0.0; NextChatter = 0.0; NextLine = 0.0; LastCallout.Reset();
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

bool AAegisCompanion::CanSee(const AActor* Target) const
{
	FHitResult Hit;
	FCollisionQueryParams Q(SCENE_QUERY_STAT(EmreSight), false, this);
	Q.AddIgnoredActor(Target);
	return !GetWorld()->LineTraceSingleByChannel(Hit, GetActorLocation() + FVector(0, 0, 60), Target->GetActorLocation(), ECC_Visibility, Q);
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

void AAegisCompanion::UpdateFollow(float Dt)
{
	AAegisPlayerCharacter* P = GetPlayer();
	AAIController* AI = Cast<AAIController>(GetController());
	if (!P || !AI) { return; }
	const UAegisCompanionTuning* T = GetTuning();
	const FVector PL = P->GetActorLocation();
	const FVector Flat = FVector(PL.X, PL.Y, 0.f);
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
	const FVector Right = FVector::CrossProduct(FVector::UpVector, Fwd);
	FVector Best = PL; float BestScore = -1e9f;
	for (int32 i = 0; i < 8; ++i)
	{
		const float Ang = i * 45.f + 90.f;   // start behind/side, never straight ahead first
		const FVector Dir = Fwd.RotateAngleAxis(Ang, FVector::UpVector);
		FVector C = PL + Dir * Dist;
		FNavLocation Nav;
		UNavigationSystemV1* NavSys = FNavigationSystem::GetCurrent<UNavigationSystemV1>(GetWorld());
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
		Score -= FMath::Abs(FVector::DotProduct((C - PL).GetSafeNormal2D(), Right)) < 0.2f ? 0.f : 0.f;
		if (Score > BestScore) { BestScore = Score; Best = C; }
	}
	DesiredLocation = Best;
	const float D = FVector::Dist2D(GetActorLocation(), PL);
	if (D > T->FollowMaxDistance || IsInAimLine(GetActorLocation() + FVector(0, 0, 80)) || (bStealthCrouch && D < T->StealthDistance - 150.f))
	{
		AI->MoveToLocation(Best, 60.f, true, true, false, true);
	}
}

void AAegisCompanion::UpdateStealth()
{
	AAegisPlayerCharacter* P = GetPlayer();
	if (!P) { return; }
	const bool bNow = P->bIsCrouched;
	if (bNow && !bStealthCrouch) { SayRandom(GetTuning()->CrouchQuips); }
	bStealthCrouch = bNow;
	if (bNow) { Crouch(); } else { UnCrouch(); }
	// Alarm bark once per alarm.
	bool bAlarm = false;
	for (TActorIterator<AAegisEnemyBase> It(GetWorld()); It; ++It)
	{
		if (!It->IsDead() && It->GetDetection() && It->GetDetection()->GetAlarmState() == EAegisAlarmState::Combat) { bAlarm = true; break; }
	}
	if (bAlarm && !bAlarmQuipped) { SayRandom(GetTuning()->AlarmQuips); }
	bAlarmQuipped = bAlarm;
}

void AAegisCompanion::UpdateCallouts()
{
	const UAegisCompanionTuning* T = GetTuning();
	const double Now = GetWorld()->GetTimeSeconds();
	if (Now < NextLine) { return; }
	AAegisPlayerCharacter* P = GetPlayer();
	if (!P) { return; }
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
		SayRandom(*Lines);
		LastCallout.Add(E, Now);
		NextLine = Now + T->CalloutCooldown;
		++Callouts;
		return;
	}
	if (Now >= NextChatter && T->ChatterLines.Num() > 0)
	{
		SayRandom(T->ChatterLines);
		NextChatter = Now + T->ChatterInterval;
		NextLine = Now + T->CalloutCooldown;
	}
}

void AAegisCompanion::UpdateSupportShot()
{
	const UAegisCompanionTuning* T = GetTuning();
	const double Now = GetWorld()->GetTimeSeconds();
	if (Now < NextShot || !bHelpInCombat) { return; }
	AAegisPlayerCharacter* P = GetPlayer();
	if (!P) { return; }
	float PlayerDmg = T->FallbackPlayerDamage;
	if (const UAegisWeaponInventoryComponent* Inv = P->GetWeaponInventory())
	{
		if (const AAegisWeaponBase* W = Inv->GetCurrentWeapon(); W && W->GetWeaponData()) { PlayerDmg = W->GetWeaponData()->Damage; }
	}
	const float Dmg = PlayerDmg * T->PlayerDamageFraction;
	AAegisEnemyBase* Pick = nullptr; float PickD = T->ShotRange;
	for (TActorIterator<AAegisEnemyBase> It(GetWorld()); It; ++It)
	{
		AAegisEnemyBase* E = *It;
		if (E->IsDead() || !E->GetDetection() || E->GetDetection()->GetAlarmState() != EAegisAlarmState::Combat) { continue; }
		const float D = FVector::Dist(E->GetActorLocation(), GetActorLocation());
		if (D < PickD && CanSee(E)) { Pick = E; PickD = D; }
	}
	if (!Pick) { return; }
	NextShot = Now + T->ShotInterval;
	// Never the killing blow: leave LeaveHealthFraction of max health.
	const float Floor = Pick->GetMaxHealth() * T->LeaveHealthFraction;
	const float Room = Pick->GetHealth() + Pick->GetArmor() - Floor;
	const float Amount = FMath::Min(Dmg, Room);
	if (Amount <= 0.f) { return; }
	SetActorRotation((Pick->GetActorLocation() - GetActorLocation()).Rotation());
	UAegisDamageLibrary::ApplyDamage(this, Pick, Amount, AegisTags::Damage_Type_Kinetic, nullptr, false);
	++SupportShots;
}

void AAegisCompanion::UpdateAmmoToss()
{
	const UAegisCompanionTuning* T = GetTuning();
	const double Now = GetWorld()->GetTimeSeconds();
	if (Now < NextAmmo) { return; }
	AAegisPlayerCharacter* P = GetPlayer();
	UAegisWeaponInventoryComponent* Inv = P ? P->GetWeaponInventory() : nullptr;
	if (!Inv || Inv->GetCurrentAmmoFraction() >= T->AmmoThreshold) { return; }
	UAegisLootSubsystem* Loot = GetWorld()->GetSubsystem<UAegisLootSubsystem>();
	if (!Loot) { return; }
	NextAmmo = Now + T->AmmoCooldown;
	SayRandom(T->AmmoLines);
	const FVector Spot = P->GetActorLocation() + (GetActorLocation() - P->GetActorLocation()).GetSafeNormal2D() * 150.f;
	Loot->SpawnDrops({ EAegisLootType::AmmoUniversal }, Spot);
	++AmmoThrows;
}

void AAegisCompanion::MoveToHack(const FVector& Where)
{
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

void AAegisCompanion::Tick(float Dt)
{
	Super::Tick(Dt);
	if (bDead) { return; }
	UpdateStealth();
	if (bFollowing) { UpdateFollow(Dt); }
	UpdateCallouts();
	UpdateSupportShot();
	UpdateAmmoToss();
}
