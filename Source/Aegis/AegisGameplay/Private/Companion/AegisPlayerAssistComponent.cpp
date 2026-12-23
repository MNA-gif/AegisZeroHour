// GDD §18.1 Emre companion 2.0 · UAegisPlayerAssistComponent

#include "Companion/AegisPlayerAssistComponent.h"
#include "Companion/AegisCompanion.h"
#include "Data/AegisCompanionTuning.h"
#include "Data/AegisWeaponData.h"
#include "Weapons/AegisWeaponBase.h"
#include "Weapons/AegisWeaponInventoryComponent.h"
#include "Weapons/AegisFPRigComponent.h"
#include "Components/PointLightComponent.h"
#include "Data/AegisFPRigData.h"
#include "GAS/AegisDamageLibrary.h"
#include "AegisPlayerCharacter.h"
#include "AegisGameplayTags.h"
#include "AegisGameplay.h"
#include "AbilitySystemComponent.h"
#include "Camera/CameraComponent.h"
#include "Components/CapsuleComponent.h"
#include "EngineUtils.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "Kismet/GameplayStatics.h"

UAegisPlayerAssistComponent::UAegisPlayerAssistComponent()
{
	PrimaryComponentTick.bCanEverTick = true;
	PrimaryComponentTick.TickGroup = TG_PrePhysics;
}

void UAegisPlayerAssistComponent::BeginPlay()
{
	Super::BeginPlay();
	LastReviveTime = -1.0e6;
}

AAegisPlayerCharacter* UAegisPlayerAssistComponent::GetPlayer() const
{
	return Cast<AAegisPlayerCharacter>(GetOwner());
}

AAegisCompanion* UAegisPlayerAssistComponent::GetCompanion() const
{
	if (!Companion.IsValid() && GetWorld() && GetWorld()->GetTimeSeconds() >= NextCompanionSearch)
	{
		NextCompanionSearch = GetWorld()->GetTimeSeconds() + 1.0;
		for (TActorIterator<AAegisCompanion> It(GetWorld()); It; ++It) { Companion = *It; break; }
	}
	return Companion.Get();
}

bool UAegisPlayerAssistComponent::HasCompanion() const
{
	const AAegisCompanion* C = GetCompanion();
	const AActor* P = GetOwner();
	return C && P && !C->IsScriptedDead() && C->bHelpInCombat && C->GetTuning()->bCanRevive
		&& FVector::Dist(C->GetActorLocation(), P->GetActorLocation()) <= C->GetTuning()->ReviveMaxDistance;
}

const UAegisCompanionTuning* UAegisPlayerAssistComponent::GetTuning() const
{
	const AAegisCompanion* C = GetCompanion();
	return C ? C->GetTuning() : GetDefault<UAegisCompanionTuning>();
}

void UAegisPlayerAssistComponent::AddInvulnerability(float Seconds)
{
	if (!GetWorld()) { return; }
	InvulnUntil = FMath::Max(InvulnUntil, GetWorld()->GetTimeSeconds() + Seconds);
	SyncInvulnerableTag();
}

bool UAegisPlayerAssistComponent::IsAssistInvulnerable() const
{
	return bDowned || bCinematic || IsSupplyLocked() || (GetWorld() && GetWorld()->GetTimeSeconds() < InvulnUntil);
}

void UAegisPlayerAssistComponent::SetCinematicLock(bool bLock)
{
	bCinematic = bLock;
	SyncInvulnerableTag();
}

void UAegisPlayerAssistComponent::SyncInvulnerableTag()
{
	AAegisPlayerCharacter* P = GetPlayer();
	if (UAbilitySystemComponent* ASC = P ? P->GetAbilitySystemComponent() : nullptr)
	{
		ASC->SetLooseGameplayTagCount(AegisTags::State_Invulnerable_Scripted, IsAssistInvulnerable() ? 1 : 0);
	}
}

// ---------------------------------------------------------------- Supply lock

FVector UAegisPlayerAssistComponent::GetCatchPoint() const
{
	const AAegisPlayerCharacter* P = GetPlayer();
	if (!P) { return FVector::ZeroVector; }
	const UCameraComponent* Cam = P->GetFirstPersonCamera();
	const FVector Eye = Cam ? Cam->GetComponentLocation() : P->GetPawnViewLocation();
	const FRotator View = P->GetControlRotation();
	const FRotationMatrix M(View);
	return Eye + M.GetUnitAxis(EAxis::X) * 45.f - M.GetUnitAxis(EAxis::Y) * 12.f - M.GetUnitAxis(EAxis::Z) * 14.f;
}

bool UAegisPlayerAssistComponent::BeginSupplyLock(AActor* Giver)
{
	AAegisPlayerCharacter* P = GetPlayer();
	if (!P || !Giver || P->IsDead() || bDowned || bCinematic || IsSupplyLocked() || P->IsInGloryKill() || !P->GetController()) { return false; }
	LockGiver = Giver;
	PreLockRot = P->GetControlRotation();
	LockStartRot = PreLockRot;
	LockTime = 0.f;
	LockPhase = ELockPhase::Turn;
	if (UAegisWeaponInventoryComponent* Inv = P->GetWeaponInventory()) { Inv->StopFire(); }
	SyncInvulnerableTag();
	return true;
}

void UAegisPlayerAssistComponent::CatchSupply(EAegisSupplyKind Kind)
{
	AAegisPlayerCharacter* P = GetPlayer();
	const UAegisCompanionTuning* T = GetTuning();
	if (!P) { return; }
	if (Kind == EAegisSupplyKind::Health)
	{
		P->Heal(T->HealAmount);
		if (T->CatchHealthSound) { UGameplayStatics::PlaySound2D(this, T->CatchHealthSound); }
	}
	else if (UAegisWeaponInventoryComponent* Inv = P->GetWeaponInventory())
	{
		const AAegisWeaponBase* W = Inv->GetCurrentWeapon();
		const UAegisWeaponData* D = W ? W->GetWeaponData() : nullptr;
		if (D)
		{
			const int32 Cap = Inv->GetReserveCap(D->AmmoPool);
			Inv->AddAmmo(D->AmmoPool, FMath::Max(D->MagazineSize, FMath::CeilToInt32(Cap * T->AmmoPoolShare)));
		}
		if (T->CatchAmmoSound) { UGameplayStatics::PlaySound2D(this, T->CatchAmmoSound); }
	}
	P->AddCameraShake(0.5f);
	P->AddFovPunch(-1.5f);
	++SuppliesCaught;
	UE_LOG(LogAegisGameplay, Log, TEXT("Emre supply caught: %s (health %.0f)"), Kind == EAegisSupplyKind::Health ? TEXT("health") : TEXT("ammo"), P->GetHealth());
	if (LockPhase == ELockPhase::Turn || LockPhase == ELockPhase::Hold)
	{
		// Hold a moment on the caught pack, then turn back.
		LockPhase = ELockPhase::Hold;
		LockTime = -T->CatchHold;   // counts up to 0, then the return starts
	}
}

void UAegisPlayerAssistComponent::CancelSupplyLock()
{
	if (!IsSupplyLocked()) { return; }
	AAegisPlayerCharacter* P = GetPlayer();
	ReturnFrom = P ? P->GetControlRotation() : PreLockRot;
	LockPhase = ELockPhase::Return;
	LockTime = 0.f;
}

void UAegisPlayerAssistComponent::UpdateLock(float Dt)
{
	if (LockPhase == ELockPhase::None)
	{
		SupplyGlow = FMath::FInterpTo(SupplyGlow, 0.f, Dt, 6.f);
		return;
	}
	AAegisPlayerCharacter* P = GetPlayer();
	AController* C = P ? P->GetController() : nullptr;
	const UAegisCompanionTuning* T = GetTuning();
	if (!C || P->IsDead() || bDowned)
	{
		LockPhase = ELockPhase::None;
		return;
	}
	SupplyGlow = FMath::FInterpTo(SupplyGlow, 1.f, Dt, 10.f);
	LockTime += Dt;
	const AActor* Giver = LockGiver.Get();
	if (LockPhase == ELockPhase::Turn || LockPhase == ELockPhase::Hold)
	{
		if (!Giver)
		{
			CancelSupplyLock();
			return;
		}
		// Look at his chest; ease out so the turn starts fast and settles (0.25 s).
		const UCameraComponent* Cam = P->GetFirstPersonCamera();
		const FVector Eye = Cam ? Cam->GetComponentLocation() : P->GetPawnViewLocation();
		const FVector Chest = Giver->GetActorLocation() + FVector(0.f, 0.f, 35.f);
		FRotator Want = (Chest - Eye).Rotation();
		Want.Roll = 0.f;
		const float A = (LockPhase == ELockPhase::Turn) ? FMath::Clamp(LockTime / T->LockTurnTime, 0.f, 1.f) : 1.f;
		const float Ease = 1.f - FMath::Pow(1.f - A, 3.f);
		FRotator R = FMath::Lerp(LockStartRot, LockStartRot + (Want - LockStartRot).GetNormalized(), Ease);
		C->SetControlRotation(R.GetNormalized());
		if (LockPhase == ELockPhase::Hold && LockTime >= 0.f)
		{
			ReturnFrom = C->GetControlRotation();
			LockPhase = ELockPhase::Return;
			LockTime = 0.f;
		}
		return;
	}
	// Return: back to where the player looked before the call (0.2 s).
	const float A = FMath::Clamp(LockTime / T->ReturnTime, 0.f, 1.f);
	const float Ease = A * A * (3.f - 2.f * A);
	C->SetControlRotation(FMath::Lerp(ReturnFrom, ReturnFrom + (PreLockRot - ReturnFrom).GetNormalized(), Ease).GetNormalized());
	if (A >= 1.f)
	{
		LockPhase = ELockPhase::None;
		AddInvulnerability(T->InvulnTail);
	}
}

// ---------------------------------------------------------------- Downed

float UAegisPlayerAssistComponent::GetReviveCooldownLeft() const
{
	if (!GetWorld()) { return 0.f; }
	return FMath::Max(0.f, float(LastReviveTime + GetTuning()->ReviveCooldown - GetWorld()->GetTimeSeconds()));
}

float UAegisPlayerAssistComponent::GetBleedOutLeft() const
{
	if (!bDowned || !GetWorld()) { return 0.f; }
	return FMath::Max(0.f, float(DownedStart + GetTuning()->BleedOutTime - GetWorld()->GetTimeSeconds()));
}

float UAegisPlayerAssistComponent::GetBleedOutFraction() const
{
	return bDowned ? GetBleedOutLeft() / FMath::Max(1.f, GetTuning()->BleedOutTime) : 0.f;
}

void UAegisPlayerAssistComponent::SetHelper(AAegisCompanion* InHelper)
{
	if (Helper.Get() == InHelper) { return; }
	const bool bHad = Helper.IsValid();
	Helper = InHelper;
	AAegisPlayerCharacter* P = GetPlayer();
	UAegisFPRigComponent* Rig = P ? P->FindComponentByClass<UAegisFPRigComponent>() : nullptr;
	if (!Rig || !Rig->GetRigData()) { return; }
	const FAegisFPMove& Move = Rig->GetRigData()->HelpUpMove;
	if (InHelper && Move.LeftHand.Num() > 0) { P->GetCharacterMovement()->StopMovementImmediately(); Rig->PlayMove(Move, InHelper); }
	else if (!InHelper && bHad && bDowned && Rig->GetMoveName() == Move.Name) { Rig->StopMove(); }
}

FVector UAegisPlayerAssistComponent::GetHelpPoint() const
{
	const AAegisPlayerCharacter* P = GetPlayer();
	const UCameraComponent* Cam = P ? P->GetFirstPersonCamera() : nullptr;
	if (!Cam) { return P ? P->GetActorLocation() : FVector::ZeroVector; }
	return Cam->GetComponentTransform().TransformPosition(FVector(66.f, 0.f, -13.f));
}

bool UAegisPlayerAssistComponent::TryEnterDowned()
{
	AAegisPlayerCharacter* P = GetPlayer();
	if (!P || bDowned || bNoDownedNow || !HasCompanion() || !IsReviveReady()) { return false; }
	const UAegisCompanionTuning* T = GetTuning();
	bDowned = true;
	DownedStart = GetWorld()->GetTimeSeconds();
	ReviveProgress = 0.f;
	++DownedCount;
	CancelSupplyLock();
	LockPhase = ELockPhase::None;
	SyncInvulnerableTag();
	if (UAegisWeaponInventoryComponent* Inv = P->GetWeaponInventory()) { Inv->StopFire(); }
	UCharacterMovementComponent* Move = P->GetCharacterMovement();
	SavedCrouchSpeed = Move->MaxWalkSpeedCrouched;
	Move->MaxWalkSpeedCrouched = T->DownedCrawlSpeed;
	Move->StopMovementImmediately();
	P->Crouch();
	if (T->DownedSound) { UGameplayStatics::PlaySound2D(this, T->DownedSound); }
	P->AddCameraShake(2.f);
	UE_LOG(LogAegisGameplay, Log, TEXT("%s is downed (bleed-out %.0f s); Emre comes"), *P->GetName(), T->BleedOutTime);
	if (AAegisCompanion* C = GetCompanion()) { C->NotifyPlayerDowned(); }
	return true;
}

void UAegisPlayerAssistComponent::Revive(float HealthFraction, float InvulnTime)
{
	AAegisPlayerCharacter* P = GetPlayer();
	if (!P || !bDowned) { return; }
	const UAegisCompanionTuning* T = GetTuning();
	bDowned = false;
	Helper.Reset();
	ReviveProgress = 0.f;
	LastReviveTime = GetWorld()->GetTimeSeconds();
	++ReviveCount;
	P->GetCharacterMovement()->MaxWalkSpeedCrouched = SavedCrouchSpeed > 0.f ? SavedCrouchSpeed : P->GetCharacterMovement()->MaxWalkSpeedCrouched;
	P->UnCrouch();
	P->SetVitals(P->GetMaxHealth() * HealthFraction, P->GetArmor());
	AddInvulnerability(InvulnTime);
	if (T->ReviveSound) { UGameplayStatics::PlaySound2D(this, T->ReviveSound); }
	P->AddFovPunch(4.f);
	UE_LOG(LogAegisGameplay, Log, TEXT("%s revived by Emre: health %.0f, next revive in %.0f s"), *P->GetName(), P->GetHealth(), T->ReviveCooldown);
}

void UAegisPlayerAssistComponent::BleedOut()
{
	AAegisPlayerCharacter* P = GetPlayer();
	if (!P) { return; }
	UE_LOG(LogAegisGameplay, Log, TEXT("%s bled out (Emre did not make it)"), *P->GetName());
	bDowned = false;
	P->GetCharacterMovement()->MaxWalkSpeedCrouched = SavedCrouchSpeed > 0.f ? SavedCrouchSpeed : P->GetCharacterMovement()->MaxWalkSpeedCrouched;
	P->UnCrouch();
	InvulnUntil = 0.0;
	SyncInvulnerableTag();
	bNoDownedNow = true;
	UAegisDamageLibrary::ApplyDamage(P, P, 1.0e6f, AegisTags::Damage_Type_Kinetic);
	bNoDownedNow = false;
}

void UAegisPlayerAssistComponent::UpdateDowned(float Dt)
{
	const UAegisCompanionTuning* T = GetTuning();
	const bool bHelp = IsHelped();
	AAegisPlayerCharacter* Me = GetPlayer();
	if (bHelp && Me && !VisorLight)
	{
		VisorLight = NewObject<UPointLightComponent>(Me);
		VisorLight->SetupAttachment(Me->GetFirstPersonCamera());
		VisorLight->RegisterComponent();
		VisorLight->SetRelativeLocation(FVector(6.f, -16.f, 14.f));
		VisorLight->SetIntensityUnits(ELightUnits::Candelas);
		VisorLight->SetIntensity(0.f);
		VisorLight->SetAttenuationRadius(320.f);
		VisorLight->SetSourceRadius(12.f);
		VisorLight->SetLightColor(FLinearColor(0.80f, 0.90f, 1.f));
		VisorLight->SetCastShadows(false);
	}
	if (VisorLight) { VisorLight->SetIntensity(FMath::FInterpTo(VisorLight->Intensity, bHelp ? GetTuning()->HelpLight : 0.f, Dt, 5.f)); }
	// The pull lifts the view from the floor before the player is on the feet again.
	const float Up = bHelp ? FMath::SmoothStep(0.f, 1.f, (ReviveProgress - 0.46f) / 0.40f) : 0.f;
	if (Up > 0.f) { DownedAlpha = FMath::Min(DownedAlpha, 1.f - Up); }
	else { DownedAlpha = FMath::FInterpConstantTo(DownedAlpha, bDowned ? 1.f : 0.f, Dt, 1.f / (bDowned ? T->DownedFallTime : 0.6f)); }
	const bool bHide = bDowned || IsSupplyLocked();
	WeaponHide = FMath::FInterpTo(WeaponHide, bDowned ? 1.f : (bHide ? 0.35f : 0.f), Dt, 8.f);
	if (!bDowned) { return; }
	AAegisPlayerCharacter* P = GetPlayer();
	if (!P) { return; }
	if (P->IsDead())
	{
		bDowned = false;
		return;
	}
	if (bHelp)
	{
		// The eyes go to his hand, then to his face.
		if (AController* C = P->GetController())
		{
			const UCameraComponent* Cam = P->GetFirstPersonCamera();
			const FVector Eye = Cam ? Cam->GetComponentLocation() : P->GetPawnViewLocation();
			const FVector Face = Helper->GetMesh()->DoesSocketExist(TEXT("head")) ? Helper->GetMesh()->GetSocketLocation(TEXT("head")) : Helper->GetActorLocation() + FVector(0, 0, 50);
			const FVector Chest = Helper->GetActorLocation() + FVector(0, 0, 25);
			FRotator Want = (FMath::Lerp(Chest, Face, 0.35f + 0.55f * FMath::SmoothStep(0.45f, 0.9f, ReviveProgress)) - Eye).Rotation();
			Want.Pitch = FMath::Clamp(Want.Pitch, -30.f, 45.f); Want.Roll = 0.f;
			C->SetControlRotation(FMath::RInterpTo(C->GetControlRotation(), Want, Dt, 5.5f));
		}
		if (ReviveProgress > 0.5f) { if (P->bIsCrouched) { P->UnCrouch(); } }
		return;
	}
	if (!P->bIsCrouched) { P->Crouch(); }
	if (GetBleedOutLeft() <= 0.f) { BleedOut(); }
}

FVector UAegisPlayerAssistComponent::GetCameraLocationOffset() const
{
	if (DownedAlpha <= 0.f) { return FVector::ZeroVector; }
	const float Ease = DownedAlpha * DownedAlpha * (3.f - 2.f * DownedAlpha);
	const float Breath = GetWorld() ? FMath::Sin(GetWorld()->GetTimeSeconds() * 1.7f) * 1.5f : 0.f;
	return FVector(0.f, 0.f, -GetTuning()->DownedEyeDrop * Ease + Breath * Ease);
}

FRotator UAegisPlayerAssistComponent::GetCameraRotationOffset() const
{
	if (DownedAlpha <= 0.f) { return FRotator::ZeroRotator; }
	const float Ease = DownedAlpha * DownedAlpha * (3.f - 2.f * DownedAlpha);
	const float T = GetWorld() ? GetWorld()->GetTimeSeconds() : 0.f;
	// Lying on the side, the head rolls a little with the breath.
	return FRotator(FMath::Sin(T * 1.7f) * 0.8f * Ease, 0.f, GetTuning()->DownedRoll * Ease + FMath::Sin(T * 0.9f) * 1.2f * Ease);
}

void UAegisPlayerAssistComponent::TickComponent(float DeltaTime, ELevelTick TickType, FActorComponentTickFunction* ThisTickFunction)
{
	Super::TickComponent(DeltaTime, TickType, ThisTickFunction);
	UpdateLock(DeltaTime);
	UpdateDowned(DeltaTime);
	SyncInvulnerableTag();
}
