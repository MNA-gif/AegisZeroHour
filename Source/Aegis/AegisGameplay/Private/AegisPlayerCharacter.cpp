// GDD §14.3 Core classes · AAegisPlayerCharacter
// GDD §4.1 Controls, GDD §4.2 Movement system

#include "AegisPlayerCharacter.h"
#include "AegisGameplay.h"
#include "AegisCharacterMovementComponent.h"
#include "Data/AegisMovementTuning.h"
#include "Data/AegisVitalsTuning.h"
#include "GAS/AegisAttributeSet_Vitals.h"
#include "GAS/AegisAttributeSet_Combat.h"
#include "Weapons/AegisWeaponInventoryComponent.h"
#include "Abilities/GA_GloryKill.h"
#include "Abilities/GA_StealthTakedown.h"
#include "Interaction/AegisInteractable.h"
#include "Abilities/GA_ChronoReflex.h"
#include "Combat/AegisChronoComponent.h"
#include "Enemies/AegisEnemyBase.h"
#include "Data/AegisCombatTuning.h"
#include "Data/AegisEnemyData.h"
#include "GAS/AegisDamageLibrary.h"
#include "Engine/OverlapResult.h"
#include "Weapons/AegisWeaponBase.h"
#include "Data/AegisWeaponData.h"
#include "Data/AegisWeaponRules.h"
#include "AegisGameplayTags.h"
#include "AbilitySystemComponent.h"
#include "Camera/CameraComponent.h"
#include "Components/CapsuleComponent.h"
#include "EnhancedInputComponent.h"
#include "InputActionValue.h"

AAegisPlayerCharacter::AAegisPlayerCharacter(const FObjectInitializer& ObjectInitializer)
	: Super(ObjectInitializer.SetDefaultSubobjectClass<UAegisCharacterMovementComponent>(ACharacter::CharacterMovementComponentName))
{
	PrimaryActorTick.bCanEverTick = true;

	FirstPersonCamera = CreateDefaultSubobject<UCameraComponent>(TEXT("FirstPersonCamera"));
	FirstPersonCamera->SetupAttachment(GetCapsuleComponent());
	FirstPersonCamera->SetRelativeLocation(FVector(0.f, 0.f, BaseEyeHeight));
	FirstPersonCamera->bUsePawnControlRotation = true;

	// GAS: attribute sets created as subobjects are registered by the ASC automatically.
	AbilitySystem = CreateDefaultSubobject<UAbilitySystemComponent>(TEXT("AbilitySystem"));
	VitalsSet = CreateDefaultSubobject<UAegisAttributeSet_Vitals>(TEXT("VitalsSet"));
	CombatSet = CreateDefaultSubobject<UAegisAttributeSet_Combat>(TEXT("CombatSet"));

	WeaponInventory = CreateDefaultSubobject<UAegisWeaponInventoryComponent>(TEXT("WeaponInventory"));
	GloryKillAbilityClass = UGA_GloryKill::StaticClass();
	StealthTakedownAbilityClass = UGA_StealthTakedown::StaticClass();
	Chrono = CreateDefaultSubobject<UAegisChronoComponent>(TEXT("Chrono"));
	ChronoAbilityClass = UGA_ChronoReflex::StaticClass();

	// First person: the body turns with the controller yaw, the camera follows pitch.
	bUseControllerRotationYaw = true;
	bUseControllerRotationPitch = false;
	bUseControllerRotationRoll = false;
}

UAegisCharacterMovementComponent* AAegisPlayerCharacter::GetAegisMovement() const
{
	return Cast<UAegisCharacterMovementComponent>(GetCharacterMovement());
}

void AAegisPlayerCharacter::BeginPlay()
{
	Super::BeginPlay();

	if (UAegisCharacterMovementComponent* Move = GetAegisMovement())
	{
		Move->bOrientRotationToMovement = false;
		Move->SetTuning(MovementTuning);
		Move->OnLandingShockwave.AddDynamic(this, &AAegisPlayerCharacter::HandleLandingShockwave);
	}

	AbilitySystem->InitAbilityActorInfo(this, this);
	InitAttributes();

	if (GloryKillAbilityClass && HasAuthority())
	{
		AbilitySystem->GiveAbility(FGameplayAbilitySpec(GloryKillAbilityClass, 1));
	}
	if (StealthTakedownAbilityClass && HasAuthority())
	{
		AbilitySystem->GiveAbility(FGameplayAbilitySpec(StealthTakedownAbilityClass, 1));
	}
	if (ChronoAbilityClass && HasAuthority())
	{
		AbilitySystem->GiveAbility(FGameplayAbilitySpec(ChronoAbilityClass, 1));
	}
	if (!CombatTuning)
	{
		UE_LOG(LogAegisGameplay, Warning, TEXT("%s: CombatTuning is not set (no glory kill, no slide kick)."), *GetName());
	}

	BaseFieldOfView = FirstPersonCamera->FieldOfView;
}

void AAegisPlayerCharacter::InitAttributes()
{
	if (!VitalsTuning)
	{
		UE_LOG(LogAegisGameplay, Warning, TEXT("%s: VitalsTuning is not set, health and armor stay 0."), *GetName());
		return;
	}

	// Max values first: Health/Armor are clamped to them.
	AbilitySystem->SetNumericAttributeBase(UAegisAttributeSet_Vitals::GetMaxHealthAttribute(), VitalsTuning->MaxHealth);
	AbilitySystem->SetNumericAttributeBase(UAegisAttributeSet_Vitals::GetMaxArmorAttribute(), VitalsTuning->MaxArmor);
	AbilitySystem->SetNumericAttributeBase(UAegisAttributeSet_Vitals::GetHealthAttribute(), VitalsTuning->MaxHealth);
	AbilitySystem->SetNumericAttributeBase(UAegisAttributeSet_Vitals::GetArmorAttribute(), VitalsTuning->MaxArmor);
	AbilitySystem->SetNumericAttributeBase(UAegisAttributeSet_Combat::GetChronoEnergyAttribute(), 0.f);
	AbilitySystem->SetNumericAttributeBase(UAegisAttributeSet_Combat::GetStyleScoreAttribute(), 0.f);
	SyncMovementToAbilitySystem();
	bDiedBroadcast = false;

	UE_LOG(LogAegisGameplay, Log, TEXT("Vitals from %s: Health=%.0f Armor=%.0f (%d plates, armor takes %.0f%%)"),
		*VitalsTuning->GetName(), GetHealth(), GetArmor(), VitalsTuning->ArmorPlateCount, VitalsTuning->ArmorAbsorbShare * 100.f);
}

void AAegisPlayerCharacter::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	UpdateCameraTilt(DeltaSeconds);
	UpdateAimZoom(DeltaSeconds);
	UpdateSlideKick();
	SyncMovementToAbilitySystem();
	UpdateInteract(DeltaSeconds);
}

bool AAegisPlayerCharacter::IsInGloryKill() const
{
	return AbilitySystem && AbilitySystem->HasMatchingGameplayTag(AegisTags::State_Invulnerable_Execution);
}

bool AAegisPlayerCharacter::TryGloryKill()
{
	return AbilitySystem && GloryKillAbilityClass && !IsInGloryKill() && AbilitySystem->TryActivateAbilityByClass(GloryKillAbilityClass);
}

void AAegisPlayerCharacter::UpdateSlideKick()
{
	const UAegisCharacterMovementComponent* Move = GetAegisMovement();
	if (!Move || !Move->IsSliding() || !CombatTuning)
	{
		SlideKickedThisSlide.Reset();
		return;
	}

	const FVector Velocity2D = FVector(GetVelocity().X, GetVelocity().Y, 0.f);
	if (Velocity2D.IsNearlyZero())
	{
		return;
	}

	const UCapsuleComponent* Capsule = GetCapsuleComponent();
	const FCollisionShape Shape = FCollisionShape::MakeCapsule(Capsule->GetScaledCapsuleRadius() + CombatTuning->SlideKickReach, Capsule->GetScaledCapsuleHalfHeight());
	FCollisionQueryParams Params(SCENE_QUERY_STAT(AegisSlideKick), false, this);
	TArray<FOverlapResult> Overlaps;
	GetWorld()->OverlapMultiByObjectType(Overlaps, GetActorLocation(), FQuat::Identity, FCollisionObjectQueryParams(ECC_Pawn), Shape, Params);

	for (const FOverlapResult& Overlap : Overlaps)
	{
		AAegisEnemyBase* Enemy = Cast<AAegisEnemyBase>(Overlap.GetActor());
		if (!Enemy || Enemy->IsDead() || SlideKickedThisSlide.Contains(Enemy))
		{
			continue;
		}
		// Only enemies in the slide direction (into their legs, not ones we slide away from).
		const FVector ToEnemy = (Enemy->GetActorLocation() - GetActorLocation()).GetSafeNormal2D();
		if (FVector::DotProduct(ToEnemy, Velocity2D.GetSafeNormal()) < 0.3f)
		{
			continue;
		}

		SlideKickedThisSlide.Add(Enemy);
		UAegisDamageLibrary::ApplyDamage(this, Enemy, CombatTuning->SlideKickDamage, AegisTags::Damage_Type_Kinetic);
		if (const UAegisEnemyData* EnemyData = Enemy->GetEnemyData())
		{
			Enemy->ApplyStagger(EnemyData->SlideKickStaggerTime);
		}
		OnSlideKick.Broadcast(Enemy);
	}
}

void AAegisPlayerCharacter::HandleLandingShockwave(FVector Location, float Radius, bool bFromSlam)
{
	if (!MovementTuning || Radius <= 0.f)
	{
		return;
	}

	FCollisionQueryParams Params(SCENE_QUERY_STAT(AegisShockwave), false, this);
	TArray<FOverlapResult> Overlaps;
	GetWorld()->OverlapMultiByObjectType(Overlaps, Location, FQuat::Identity, FCollisionObjectQueryParams(ECC_Pawn), FCollisionShape::MakeSphere(Radius), Params);

	TSet<AAegisEnemyBase*> Hit;
	for (const FOverlapResult& Overlap : Overlaps)
	{
		AAegisEnemyBase* Enemy = Cast<AAegisEnemyBase>(Overlap.GetActor());
		if (!Enemy || Enemy->IsDead() || Hit.Contains(Enemy))
		{
			continue;
		}
		Hit.Add(Enemy);

		// 40 in the centre -> 15 at the edge (horizontal distance).
		const float Alpha = FMath::Clamp(FVector::Dist2D(Enemy->GetActorLocation(), Location) / Radius, 0.f, 1.f);
		const float Damage = FMath::Lerp(MovementTuning->ShockwaveDamageCenter, MovementTuning->ShockwaveDamageEdge, Alpha);
		UAegisDamageLibrary::ApplyDamage(this, Enemy, Damage, AegisTags::Damage_Type_Kinetic);
		Enemy->ApplyStagger(MovementTuning->ShockwaveStaggerTime);
	}
}

void AAegisPlayerCharacter::UpdateAimZoom(float DeltaSeconds)
{
	const AAegisWeaponBase* Weapon = WeaponInventory ? WeaponInventory->GetCurrentWeapon() : nullptr;
	const UAegisWeaponData* WeaponData = Weapon ? Weapon->GetWeaponData() : nullptr;
	const float Zoom = (Weapon && Weapon->IsAiming() && WeaponData) ? FMath::Max(1.f, WeaponData->AimZoom) : 1.f;

	const UAegisWeaponRules* Rules = WeaponInventory ? WeaponInventory->GetRules() : nullptr;
	const float Speed = Rules ? Rules->AimZoomInterpSpeed : GetDefault<UAegisWeaponRules>()->AimZoomInterpSpeed;
	FirstPersonCamera->SetFieldOfView(FMath::FInterpTo(FirstPersonCamera->FieldOfView, BaseFieldOfView / Zoom, DeltaSeconds, Speed));
}

void AAegisPlayerCharacter::SyncMovementToAbilitySystem()
{
	const UAegisCharacterMovementComponent* Move = GetAegisMovement();
	if (!Move || !AbilitySystem)
	{
		return;
	}

	// GDD §4.2: dash i-frame -> State.Invulnerable.Dash (blocks damage in the Vitals set).
	AbilitySystem->SetLooseGameplayTagCount(AegisTags::State_Invulnerable_Dash, Move->IsDashInvulnerable() ? 1 : 0);

	const float Charges = static_cast<float>(Move->GetDashCharges());
	if (AbilitySystem->GetNumericAttributeBase(UAegisAttributeSet_Combat::GetDashChargesAttribute()) != Charges)
	{
		AbilitySystem->SetNumericAttributeBase(UAegisAttributeSet_Combat::GetDashChargesAttribute(), Charges);
	}
}

float AAegisPlayerCharacter::GetHealth() const
{
	return AbilitySystem ? AbilitySystem->GetNumericAttribute(UAegisAttributeSet_Vitals::GetHealthAttribute()) : 0.f;
}

float AAegisPlayerCharacter::GetArmor() const
{
	return AbilitySystem ? AbilitySystem->GetNumericAttribute(UAegisAttributeSet_Vitals::GetArmorAttribute()) : 0.f;
}

bool AAegisPlayerCharacter::IsDead() const
{
	return VitalsTuning && GetHealth() <= 0.f;
}

void AAegisPlayerCharacter::HandleDamageResult(const FAegisDamageResult& Result)
{
	UE_LOG(LogAegisGameplay, Log, TEXT("Damage %.1f -> armor -%.1f, health -%.1f%s | Health=%.1f Armor=%.1f plates=%d"),
		Result.IncomingDamage, Result.ArmorDamage, Result.HealthDamage, Result.bBlocked ? TEXT(" (blocked)") : TEXT(""),
		GetHealth(), GetArmor(), Result.PlatesLeft);

	OnDamaged.Broadcast(Result);

	if (Result.PlatesLost > 0)
	{
		OnArmorPlateLost.Broadcast(Result.PlatesLeft);
	}

	if (Result.bKilled && !bDiedBroadcast)
	{
		bDiedBroadcast = true;
		UE_LOG(LogAegisGameplay, Log, TEXT("%s died"), *GetName());
		OnDied.Broadcast();
	}
}

void AAegisPlayerCharacter::UpdateCameraTilt(float DeltaSeconds)
{
	const UAegisCharacterMovementComponent* Move = GetAegisMovement();
	if (!Move || !MovementTuning)
	{
		return;
	}

	const float TargetRoll = Move->IsSliding() ? MovementTuning->SlideCameraTilt : 0.f;
	CameraRoll = FMath::FInterpTo(CameraRoll, TargetRoll, DeltaSeconds, MovementTuning->SlideCameraTiltSpeed);

	// The camera follows the control rotation, so the tilt is added as an additive offset.
	FirstPersonCamera->ClearAdditiveOffset();
	if (!FMath::IsNearlyZero(CameraRoll, 0.01f))
	{
		FirstPersonCamera->AddAdditiveOffset(FTransform(FRotator(0.f, 0.f, CameraRoll)), 0.f);
	}
}

void AAegisPlayerCharacter::SetupPlayerInputComponent(UInputComponent* PlayerInputComponent)
{
	Super::SetupPlayerInputComponent(PlayerInputComponent);

	UEnhancedInputComponent* Input = Cast<UEnhancedInputComponent>(PlayerInputComponent);
	if (!Input)
	{
		UE_LOG(LogAegisGameplay, Error, TEXT("%s needs an EnhancedInputComponent."), *GetName());
		return;
	}

	if (MoveAction)  { Input->BindAction(MoveAction, ETriggerEvent::Triggered, this, &AAegisPlayerCharacter::Input_Move); }
	if (LookAction)  { Input->BindAction(LookAction, ETriggerEvent::Triggered, this, &AAegisPlayerCharacter::Input_Look); }
	if (JumpAction)  { Input->BindAction(JumpAction, ETriggerEvent::Started, this, &AAegisPlayerCharacter::Input_JumpPressed); }
	if (SlideAction)
	{
		Input->BindAction(SlideAction, ETriggerEvent::Started, this, &AAegisPlayerCharacter::Input_SlidePressed);
		Input->BindAction(SlideAction, ETriggerEvent::Completed, this, &AAegisPlayerCharacter::Input_SlideReleased);
	}
	if (DashAction)  { Input->BindAction(DashAction, ETriggerEvent::Started, this, &AAegisPlayerCharacter::Input_DashPressed); }
	if (FireAction)
	{
		Input->BindAction(FireAction, ETriggerEvent::Started, this, &AAegisPlayerCharacter::Input_FirePressed);
		Input->BindAction(FireAction, ETriggerEvent::Completed, this, &AAegisPlayerCharacter::Input_FireReleased);
	}
	if (AltFireAction)
	{
		Input->BindAction(AltFireAction, ETriggerEvent::Started, this, &AAegisPlayerCharacter::Input_AltFirePressed);
		Input->BindAction(AltFireAction, ETriggerEvent::Completed, this, &AAegisPlayerCharacter::Input_AltFireReleased);
	}
	if (ReloadAction) { Input->BindAction(ReloadAction, ETriggerEvent::Started, this, &AAegisPlayerCharacter::Input_Reload); }
	if (WeaponSlotAction) { Input->BindAction(WeaponSlotAction, ETriggerEvent::Started, this, &AAegisPlayerCharacter::Input_WeaponSlot); }
	if (ExecuteAction) { Input->BindAction(ExecuteAction, ETriggerEvent::Started, this, &AAegisPlayerCharacter::Input_Execute); }
	if (InteractAction)
	{
		Input->BindAction(InteractAction, ETriggerEvent::Started, this, &AAegisPlayerCharacter::Input_InteractStarted);
		Input->BindAction(InteractAction, ETriggerEvent::Completed, this, &AAegisPlayerCharacter::Input_InteractCompleted);
		Input->BindAction(InteractAction, ETriggerEvent::Canceled, this, &AAegisPlayerCharacter::Input_InteractCompleted);
	}
	if (ChronoAction) { Input->BindAction(ChronoAction, ETriggerEvent::Started, this, &AAegisPlayerCharacter::Input_Chrono); }
	if (ToggleSuppressorAction)
	{
		Input->BindAction(ToggleSuppressorAction, ETriggerEvent::Started, this, &AAegisPlayerCharacter::Input_ToggleSuppressor);
	}
}

void AAegisPlayerCharacter::Input_ToggleSuppressor()
{
	if (AAegisWeaponBase* Weapon = WeaponInventory ? WeaponInventory->GetCurrentWeapon() : nullptr)
	{
		Weapon->ToggleSuppressor();
	}
}

void AAegisPlayerCharacter::Input_Move(const FInputActionValue& Value)
{
	const FVector2D Axis = Value.Get<FVector2D>();
	if (!Controller)
	{
		return;
	}

	const FRotator YawOnly(0.f, Controller->GetControlRotation().Yaw, 0.f);
	const FRotationMatrix YawMatrix(YawOnly);
	AddMovementInput(YawMatrix.GetUnitAxis(EAxis::X), Axis.Y);
	AddMovementInput(YawMatrix.GetUnitAxis(EAxis::Y), Axis.X);
}

void AAegisPlayerCharacter::Input_Look(const FInputActionValue& Value)
{
	const FVector2D Axis = Value.Get<FVector2D>();
	AddControllerYawInput(Axis.X);
	AddControllerPitchInput(Axis.Y);
}

void AAegisPlayerCharacter::Input_JumpPressed()
{
	if (IsInGloryKill()) { return; }
	if (UAegisCharacterMovementComponent* Move = GetAegisMovement()) { Move->JumpPressed(); }
}

void AAegisPlayerCharacter::Input_SlidePressed()
{
	if (IsInGloryKill()) { return; }
	if (UAegisCharacterMovementComponent* Move = GetAegisMovement()) { Move->SlidePressed(); }
}

void AAegisPlayerCharacter::Input_SlideReleased()
{
	if (UAegisCharacterMovementComponent* Move = GetAegisMovement()) { Move->SlideReleased(); }
}

void AAegisPlayerCharacter::Input_DashPressed()
{
	if (IsInGloryKill()) { return; }
	if (UAegisCharacterMovementComponent* Move = GetAegisMovement()) { Move->DashPressed(); }
}

void AAegisPlayerCharacter::Input_FirePressed()      { if (WeaponInventory && !IsInGloryKill()) { WeaponInventory->StartFire(); } }
void AAegisPlayerCharacter::Input_FireReleased()     { if (WeaponInventory) { WeaponInventory->StopFire(); } }
void AAegisPlayerCharacter::Input_AltFirePressed()   { if (WeaponInventory && !IsInGloryKill()) { WeaponInventory->AltFirePressed(); } }
void AAegisPlayerCharacter::Input_AltFireReleased()  { if (WeaponInventory) { WeaponInventory->AltFireReleased(); } }
void AAegisPlayerCharacter::Input_Reload()           { if (WeaponInventory && !IsInGloryKill()) { WeaponInventory->Reload(); } }

void AAegisPlayerCharacter::Input_WeaponSlot(const FInputActionValue& Value)
{
	// Key 1 = value 1 = slot index 0.
	const int32 Slot = FMath::RoundToInt32(Value.Get<float>()) - 1;
	if (WeaponInventory && Slot >= 0)
	{
		WeaponInventory->EquipSlot(Slot);
	}
}

void AAegisPlayerCharacter::Input_Execute()
{
	// GDD §4.1 F: glory kill first (a staggered enemy), else a stealth takedown.
	if (!TryGloryKill())
	{
		TryStealthTakedown();
	}
}

bool AAegisPlayerCharacter::TryStealthTakedown()
{
	return AbilitySystem && StealthTakedownAbilityClass && !IsInGloryKill() && AbilitySystem->TryActivateAbilityByClass(StealthTakedownAbilityClass);
}

AAegisEnemyBase* AAegisPlayerCharacter::GetStealthTakedownTarget() const
{
	return IsInGloryKill() ? nullptr : UGA_StealthTakedown::FindTarget(this);
}

void AAegisPlayerCharacter::StartInteract()
{
	bInteractHeld = true;
	bInteractDone = false;
	InteractHeldTime = 0.f;
}

void AAegisPlayerCharacter::StopInteract()
{
	bInteractHeld = false;
	bInteractDone = false;
	InteractHeldTime = 0.f;
}

float AAegisPlayerCharacter::GetInteractProgress() const
{
	const IAegisInteractable* Target = Cast<IAegisInteractable>(FocusedInteractable.Get());
	if (!Target || !bInteractHeld)
	{
		return 0.f;
	}
	if (bInteractDone)
	{
		return 1.f;
	}
	const float Hold = Target->GetInteractHoldTime(this);
	return Hold > 0.f ? FMath::Clamp(InteractHeldTime / Hold, 0.f, 1.f) : 0.f;
}

FText AAegisPlayerCharacter::GetInteractPrompt() const
{
	const IAegisInteractable* Target = Cast<IAegisInteractable>(FocusedInteractable.Get());
	return Target ? Target->GetInteractPrompt(this) : FText::GetEmpty();
}

void AAegisPlayerCharacter::UpdateInteract(float DeltaSeconds)
{
	// What is under the crosshair (GDD §4.1 E "interact, hold").
	AActor* Found = nullptr;
	if (FirstPersonCamera && CombatTuning && !IsInGloryKill())
	{
		const FVector Start = FirstPersonCamera->GetComponentLocation();
		const FVector End = Start + FirstPersonCamera->GetForwardVector() * CombatTuning->InteractRange;
		FCollisionQueryParams Params(SCENE_QUERY_STAT(AegisInteract), false, this);
		FHitResult Hit;
		if (GetWorld()->LineTraceSingleByChannel(Hit, Start, End, ECC_Visibility, Params) && Hit.GetActor())
		{
			const IAegisInteractable* I = Cast<IAegisInteractable>(Hit.GetActor());
			if (I && I->CanInteract(this))
			{
				Found = Hit.GetActor();
			}
		}
	}
	if (Found != FocusedInteractable.Get())
	{
		FocusedInteractable = Found;
		InteractHeldTime = 0.f;
		bInteractDone = false;
	}
	IAegisInteractable* Target = Cast<IAegisInteractable>(Found);
	if (!Target || !bInteractHeld || bInteractDone)
	{
		return;
	}
	InteractHeldTime += DeltaSeconds;
	if (InteractHeldTime >= Target->GetInteractHoldTime(this))
	{
		bInteractDone = true;   // one use per press: release E to use it again
		Target->Interact(this);
	}
}

bool AAegisPlayerCharacter::ToggleChrono()
{
	if (!Chrono || !AbilitySystem)
	{
		return false;
	}
	if (Chrono->IsChronoActive())
	{
		Chrono->StopChrono();   // GDD §4.5 early cancel: UGA_ChronoReflex ends with it, the rest of the bar stays
		return true;
	}
	return ChronoAbilityClass && AbilitySystem->TryActivateAbilityByClass(ChronoAbilityClass);
}

void AAegisPlayerCharacter::Input_Chrono()
{
	if (IsInGloryKill()) { return; }
	ToggleChrono();
}

float AAegisPlayerCharacter::GetMaxHealth() const
{
	return AbilitySystem ? AbilitySystem->GetNumericAttribute(UAegisAttributeSet_Vitals::GetMaxHealthAttribute()) : 0.f;
}

float AAegisPlayerCharacter::GetMaxArmor() const
{
	return AbilitySystem ? AbilitySystem->GetNumericAttribute(UAegisAttributeSet_Vitals::GetMaxArmorAttribute()) : 0.f;
}

int32 AAegisPlayerCharacter::GetArmorPlateCount() const
{
	return VitalsTuning ? FMath::Max(1, VitalsTuning->ArmorPlateCount) : 1;
}

int32 AAegisPlayerCharacter::GetArmorPlatesLeft() const
{
	const float Max = GetMaxArmor();
	if (Max <= 0.f)
	{
		return 0;
	}
	const float PerPlate = Max / GetArmorPlateCount();
	return FMath::Clamp(FMath::CeilToInt(GetArmor() / PerPlate - KINDA_SMALL_NUMBER), 0, GetArmorPlateCount());
}

bool AAegisPlayerCharacter::IsInOverdrive() const
{
	return AbilitySystem && AbilitySystem->HasMatchingGameplayTag(AegisTags::State_Overdrive_Active);
}

float AAegisPlayerCharacter::Heal(float Amount)
{
	if (!AbilitySystem || IsDead() || Amount <= 0.f)
	{
		return 0.f;
	}
	const float Old = GetHealth();
	AbilitySystem->SetNumericAttributeBase(UAegisAttributeSet_Vitals::GetHealthAttribute(), FMath::Min(Old + Amount, GetMaxHealth()));
	return GetHealth() - Old;
}

float AAegisPlayerCharacter::AddArmor(float Amount)
{
	if (!AbilitySystem || IsDead() || Amount <= 0.f)
	{
		return 0.f;
	}
	const float Old = GetArmor();
	AbilitySystem->SetNumericAttributeBase(UAegisAttributeSet_Vitals::GetArmorAttribute(), FMath::Min(Old + Amount, GetMaxArmor()));
	return GetArmor() - Old;
}

