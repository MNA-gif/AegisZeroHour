// GDD §14.3 Core classes · AAegisPlayerCharacter
// GDD §4.1 Controls, GDD §4.2 Movement system

#include "AegisPlayerCharacter.h"
#include "Environment/AegisShotFX.h"
#include "Containers/Ticker.h"
#include "Data/AegisSaveSubsystem.h"
#include "Combat/AegisSubtitleSubsystem.h"
#include "Combat/AegisFootsteps.h"
#include "Data/AegisAccessibilitySettings.h"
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
#include "Weapons/AegisFPRigComponent.h"
#include "Data/AegisFPRigData.h"
#include "Enemies/AegisEnemyBase.h"
#include "Data/AegisCombatTuning.h"
#include "Data/AegisEnemyData.h"
#include "GAS/AegisDamageLibrary.h"
#include "Engine/OverlapResult.h"
#include "Weapons/AegisWeaponBase.h"
#include "Data/AegisWeaponData.h"
#include "Data/AegisWeaponRules.h"
#include "Data/AegisFeelTuning.h"
#include "Data/AegisSlamFXSettings.h"
#include "Data/AegisBreakableData.h"
#include "Environment/AegisBreakableProp.h"
#include "Environment/AegisShockwaveFX.h"
#include "Enemies/AegisBossComponent.h"
#include "Data/AegisModStore.h"
#include "Kismet/GameplayStatics.h"
#include "EngineUtils.h"
#include "NiagaraFunctionLibrary.h"
#include "NiagaraSystem.h"
#include "AegisGameplayTags.h"
#include "AbilitySystemComponent.h"
#include "Data/AegisUserOptions.h"
#include "Camera/CameraComponent.h"
#include "Components/AudioComponent.h"
#include "Components/PointLightComponent.h"
#include "Components/PostProcessComponent.h"
#include "Combat/AegisPlayerFreezeComponent.h"
#include "Sound/SoundMix.h"
#include "Sound/SoundBase.h"
#include "Components/CapsuleComponent.h"
#include "EnhancedInputComponent.h"
#include "EnhancedInputSubsystems.h"
#include "Engine/LocalPlayer.h"
#include "InputActionValue.h"
#include "Enemies/AegisBossDeath.h"
#include "Companion/AegisPlayerAssistComponent.h"

AAegisPlayerCharacter::AAegisPlayerCharacter(const FObjectInitializer& ObjectInitializer)
	: Super(ObjectInitializer.SetDefaultSubobjectClass<UAegisCharacterMovementComponent>(ACharacter::CharacterMovementComponentName))
{
	PrimaryActorTick.bCanEverTick = true;

	FirstPersonCamera = CreateDefaultSubobject<UCameraComponent>(TEXT("FirstPersonCamera"));
	FirstPersonCamera->SetupAttachment(GetCapsuleComponent());
	FirstPersonCamera->SetRelativeLocation(FVector(0.f, 0.f, BaseEyeHeight));
	FirstPersonCamera->bUsePawnControlRotation = true;

	HurtPostProcess = CreateDefaultSubobject<UPostProcessComponent>(TEXT("HurtPostProcess"));
	HurtPostProcess->SetupAttachment(GetCapsuleComponent());
	HurtPostProcess->bUnbound = true;
	HurtPostProcess->BlendWeight = 0.f;
	HurtPostProcess->bEnabled = false;

	// GAS: attribute sets created as subobjects are registered by the ASC automatically.
	AbilitySystem = CreateDefaultSubobject<UAbilitySystemComponent>(TEXT("AbilitySystem"));
	VitalsSet = CreateDefaultSubobject<UAegisAttributeSet_Vitals>(TEXT("VitalsSet"));
	CombatSet = CreateDefaultSubobject<UAegisAttributeSet_Combat>(TEXT("CombatSet"));

	WeaponInventory = CreateDefaultSubobject<UAegisWeaponInventoryComponent>(TEXT("WeaponInventory"));
	GloryKillAbilityClass = UGA_GloryKill::StaticClass();
	StealthTakedownAbilityClass = UGA_StealthTakedown::StaticClass();
	Chrono = CreateDefaultSubobject<UAegisChronoComponent>(TEXT("Chrono"));
	FPRig = CreateDefaultSubobject<UAegisFPRigComponent>(TEXT("FPRig"));
	Footsteps = CreateDefaultSubobject<UAegisPlayerFootstepComponent>(TEXT("Footsteps"));
	Assist = CreateDefaultSubobject<UAegisPlayerAssistComponent>(TEXT("Assist"));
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
	if (FPRig)
	{
		FPRig->SetRigData(FPRigData);
		FPRig->OnMoveEvent.AddUniqueDynamic(this, &AAegisPlayerCharacter::HandleRigEvent);
	}
	Super::BeginPlay();
	UAegisAccessibilityLibrary::ApplyColorblind();
	UAegisAccessibilityLibrary::ApplyGameSpeed(this);   // the option was only applied when changed in the menu
	if (Chrono) { Chrono->OnEnergyGained.AddUniqueDynamic(this, &AAegisPlayerCharacter::HandleChronoGain); }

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
	CameraRest = FirstPersonCamera->GetRelativeLocation();

	if (UAegisCharacterMovementComponent* Move = GetAegisMovement())
	{
		Move->OnDashStarted.AddUniqueDynamic(this, &AAegisPlayerCharacter::HandleDashStarted);
		Move->OnSlideStarted.AddUniqueDynamic(this, &AAegisPlayerCharacter::HandleSlideStarted);
		Move->OnJumped.AddUniqueDynamic(this, &AAegisPlayerCharacter::HandleJumped);
		Move->OnGlideChanged.AddUniqueDynamic(this, &AAegisPlayerCharacter::HandleGlideChanged);
		Move->OnGroundSlamStarted.AddUniqueDynamic(this, &AAegisPlayerCharacter::HandleGroundSlam);
		Move->OnLandingShockwave.AddUniqueDynamic(this, &AAegisPlayerCharacter::HandleShockwaveFeel);
		Move->OnLandedFrom.AddUniqueDynamic(this, &AAegisPlayerCharacter::HandleLandedFrom);
	}
	if (UAegisSaveSubsystem* Save = UAegisSaveSubsystem::Get(this)) { Save->BeginLevel(this); }
}

// ---------------------------------------------------------------- Game feel

const UAegisFeelTuning* AAegisPlayerCharacter::GetFeelTuning() const
{
	return FeelTuning ? FeelTuning.Get() : GetDefault<UAegisFeelTuning>();
}

void AAegisPlayerCharacter::AddCameraShake(float Degrees)
{
	CameraShake = FMath::Min(CameraShake + Degrees * UAegisAccessibilityLibrary::Get()->CameraShakeScale, GetFeelTuning()->MaxShake);
}

void AAegisPlayerCharacter::AddFovPunch(float Degrees)
{
	FovPunch += Degrees;
}

void AAegisPlayerCharacter::StartHitStop(float Seconds)
{
	if (Seconds <= 0.f || (Chrono && Chrono->IsChronoActive()) || HitStopRemaining > 0.f)
	{
		return;
	}
	const float Scale = GetFeelTuning()->HitStopTimeScale;
	HitStopRemaining = Seconds;
	++HitStopCount;
	UAegisAccessibilityLibrary::SetWorldTimeScale(this, Scale);
	// The player and what it owns stay at game speed (same rule as Chrono-Reflex).
	SetOwnTimeScale(1.f / Scale);
}

void AAegisPlayerCharacter::SetOwnTimeScale(float Scale)
{
	OwnTimeScale = Scale;
	if (bOwnTimePending) { return; }
	bOwnTimePending = true;
	FTSTicker::GetCoreTicker().AddTicker(FTickerDelegate::CreateWeakLambda(this, [this](float)   // runs between two world ticks
	{
		bOwnTimePending = false;
		CustomTimeDilation = OwnTimeScale;
		for (AActor* Child : Children) { if (Child) { Child->CustomTimeDilation = OwnTimeScale; } }
		return false;
	}));
}

void AAegisPlayerCharacter::ExtendHitStop(float Seconds)
{
	if (HitStopRemaining > 0.f) { HitStopRemaining = FMath::Max(HitStopRemaining, Seconds); }
	else { StartHitStop(Seconds); }
}

void AAegisPlayerCharacter::EndHitStop()
{
	HitStopRemaining = 0.f;
	if (Chrono && Chrono->IsChronoActive())
	{
		return;   // Chrono owns the time dilation now
	}
	UAegisAccessibilityLibrary::SetWorldTimeScale(this, 1.f);   // back to the player's game speed, not 1.0
	SetOwnTimeScale(1.f);
}

void AAegisPlayerCharacter::NotifyHitConfirmed(const FAegisDamageResult& Result, AAegisEnemyBase* Enemy, EAegisHitKind Kind)
{
	const UAegisFeelTuning* Feel = GetFeelTuning();
	OnHitConfirmed.Broadcast(Result, Enemy, Kind);
	USoundBase* HitSnd = Result.bKilled ? Feel->KillSound.Get() : Kind == EAegisHitKind::WeakPoint ? Feel->WeakPointSound.Get()
		: Result.bHeadshot ? Feel->HeadshotSound.Get() : Kind == EAegisHitKind::Armor ? Feel->ArmorHitSound.Get() : Feel->HitSound.Get();
	if (HitSnd)
	{
		UGameplayStatics::PlaySound2D(this, HitSnd);
	}
	if (Result.bKilled)
	{
		AddFovPunch(Feel->KillFovPunch);
		AddCameraShake(Feel->KillShake);
		StartHitStop(Result.bHeadshot ? Feel->HeadshotKillHitStop : Feel->KillHitStop);
	}
	else
	{
		// Upgraded weapons land harder.
		const AAegisWeaponBase* W = WeaponInventory ? WeaponInventory->GetCurrentWeapon() : nullptr;
		const float Power = 1.f + Feel->UpgradeHitFovPerLevel * (W ? W->GetPowerLevel() : 0);
		AddFovPunch(((Result.bHeadshot || Kind == EAegisHitKind::WeakPoint) ? Feel->HeadshotFovPunch : Feel->HitFovPunch) * Power);
	}
}

void AAegisPlayerCharacter::ShowUpgradeBanner(const FText& Text)
{
	UpgradeBanner = Text;
	UpgradeBannerStart = GetWorld() ? GetWorld()->GetRealTimeSeconds() : 0.0;
	AddFovPunch(GetFeelTuning()->KillFovPunch);
}

FText AAegisPlayerCharacter::GetUpgradeBanner() const
{
	return GetUpgradeBannerAlpha() > 0.f ? UpgradeBanner : FText::GetEmpty();
}

float AAegisPlayerCharacter::GetUpgradeBannerAlpha() const
{
	if (!GetWorld()) { return 0.f; }
	const float T = static_cast<float>(GetWorld()->GetRealTimeSeconds() - UpgradeBannerStart);
	const float Life = GetFeelTuning()->UpgradeBannerTime;
	if (T < 0.f || T > Life) { return 0.f; }
	return FMath::Clamp(FMath::Min(T / 0.15f, (Life - T) / 0.5f), 0.f, 1.f);
}

void AAegisPlayerCharacter::UpdateSlideSparks()
{
	// GDD §4.2: sparks from the floor while sliding.
	const UAegisCharacterMovementComponent* Move = GetAegisMovement();
	const UAegisFeelTuning* Feel = GetFeelTuning();
	if (!Move || !Move->IsSliding() || !GetWorld()) { return; }
	const double Now = GetWorld()->GetTimeSeconds();
	if (Now < NextSlideSpark) { return; }
	NextSlideSpark = Now + Feel->SlideSparkInterval;
	const FVector Vel = GetVelocity().GetSafeNormal2D();
	const FVector Feet = GetActorLocation() - FVector(0.f, 0.f, GetCapsuleComponent()->GetScaledCapsuleHalfHeight() - 2.f) + Vel * 40.f;
	if (AegisShotFX::Burst(GetWorld(), TEXT("SlideTrail"), Feet, -Vel + FVector(0.f, 0.f, 0.55f), 40.f) == 0 && Feel->SlideSparkFX) { UNiagaraFunctionLibrary::SpawnSystemAtLocation(this, Feel->SlideSparkFX, Feet, (-Vel + FVector(0, 0, 0.6f)).Rotation()); }
	++SlideSparksSpawned;
}

void AAegisPlayerCharacter::HandleDashStarted()
{
	const UAegisFeelTuning* Feel = GetFeelTuning();
	DashFovKick = Feel->DashFov;
	DashStreak = 1.f;
	AddCameraShake(Feel->DashShake);
	// Roll toward the side of the dash (strafe dash leans into it).
	const FVector Velocity = GetVelocity().GetSafeNormal2D();
	DashStreakDir = Velocity.IsNearlyZero() ? GetActorForwardVector() : Velocity;
	DashRollKick = FVector::DotProduct(DashStreakDir, GetActorRightVector()) * Feel->DashRoll;
	if (Feel->DashSound) { UGameplayStatics::PlaySound2D(this, Feel->DashSound); }
	{
		// The burst sits at the feet and points against the dash (thruster flash).
		if (AegisShotFX::Burst(GetWorld(), TEXT("Dash"), GetActorLocation() - DashStreakDir * 40.f - FVector(0.f, 0.f, 50.f), -DashStreakDir, 90.f) == 0 && Feel->DashFX)
		{
			UNiagaraFunctionLibrary::SpawnSystemAtLocation(this, Feel->DashFX, GetActorLocation() - FVector(0.f, 0.f, 60.f), (-DashStreakDir).Rotation());
		}
	}
}

void AAegisPlayerCharacter::HandleSlideStarted()
{
	const UAegisFeelTuning* Feel = GetFeelTuning();
	AddFovPunch(Feel->SlideStartFov);
	if (Feel->SlideSound) { UGameplayStatics::PlaySound2D(this, Feel->SlideSound); }
	if (AegisShotFX::Burst(GetWorld(), TEXT("Slide"), GetActorLocation() - FVector(0.f, 0.f, 80.f), GetActorForwardVector() + FVector(0.f, 0.f, 0.5f), 90.f) == 0 && Feel->SlideFX) { UNiagaraFunctionLibrary::SpawnSystemAtLocation(this, Feel->SlideFX, GetActorLocation() - FVector(0.f, 0.f, 80.f), GetActorRotation()); }
}

void AAegisPlayerCharacter::HandleJumped(int32 JumpIndex)
{
	if (JumpIndex >= 1)
	{
		const UAegisFeelTuning* Feel = GetFeelTuning();
		AddFovPunch(Feel->DoubleJumpFov);
		if (Feel->DoubleJumpSound) { UGameplayStatics::PlaySound2D(this, Feel->DoubleJumpSound); }
		if (AegisShotFX::Burst(GetWorld(), TEXT("DoubleJump"), GetActorLocation() - FVector(0.f, 0.f, 90.f), -FVector::UpVector, 90.f) == 0 && Feel->DoubleJumpFX) { UNiagaraFunctionLibrary::SpawnSystemAtLocation(this, Feel->DoubleJumpFX, GetActorLocation() - FVector(0.f, 0.f, 80.f), FRotator::ZeroRotator); }
	}
}

void AAegisPlayerCharacter::HandleGlideChanged(bool bGliding)
{
	if (!bGliding) { return; }
	const UAegisFeelTuning* Feel = GetFeelTuning();
	if (Feel->GlideStartSound) { UGameplayStatics::PlaySound2D(this, Feel->GlideStartSound, Feel->GlideStartVolume); }
	NextGlidePuff = 0.f;
	if (Feel->GlideLoopSound && !GlideAudio)
	{
		GlideAudio = UGameplayStatics::CreateSound2D(this, Feel->GlideLoopSound, 1.f, 1.f, 0.f, nullptr, false, false);
	}
	if (!GlideLight && Feel->GlideLightIntensity > 0.f)
	{
		GlideLight = NewObject<UPointLightComponent>(this, TEXT("GlideLight"));
		GlideLight->SetupAttachment(GetRootComponent());
		GlideLight->SetIntensity(0.f);
		GlideLight->SetCastShadows(false);
		GlideLight->SetAttenuationRadius(Feel->GlideLightRadius);
		GlideLight->SetLightColor(Feel->GlideLightColor);
		GlideLight->RegisterComponent();
		GlideLight->SetRelativeLocation(FVector(0.f, 0.f, -80.f));
	}
}

void AAegisPlayerCharacter::UpdateGlideFeel(float DeltaSeconds)
{
	const UAegisCharacterMovementComponent* Move = GetAegisMovement();
	const bool bGliding = Move && Move->IsGliding();
	if (!bGliding && GlideAlpha <= 0.f) { return; }
	const UAegisFeelTuning* Feel = GetFeelTuning();
	GlideAlpha = FMath::FInterpTo(GlideAlpha, bGliding ? 1.f : 0.f, DeltaSeconds, Feel->GlideBlendSpeed);
	if (!bGliding && GlideAlpha < 0.01f) { GlideAlpha = 0.f; }

	const float Flicker = 0.85f + 0.15f * FMath::PerlinNoise1D(static_cast<float>(FMath::Fmod(GetWorld()->GetTimeSeconds(), 1000.0)) * 14.f);
	if (GlideLight) { GlideLight->SetIntensity(Feel->GlideLightIntensity * GlideAlpha * Flicker); }
	if (GlideAudio)
	{
		if (bGliding && !GlideAudio->IsPlaying()) { GlideAudio->Play(FMath::FRandRange(0.f, 1.f)); }
		// Moving sideways through the air sounds faster than hanging still.
		const float Speed = FMath::Clamp(GetVelocity().Size2D() / 900.f, 0.f, 1.f);
		GlideAudio->SetVolumeMultiplier(FMath::Max(0.001f, Feel->GlideLoopVolume * GlideAlpha * FMath::Lerp(0.8f, 1.f, Speed)));
		GlideAudio->SetPitchMultiplier(FMath::Lerp(0.94f, 1.08f, Speed));
		if (GlideAlpha <= 0.f) { GlideAudio->Stop(); }
	}
	if (bGliding)
	{
		NextGlidePuff -= DeltaSeconds;
		if (NextGlidePuff <= 0.f)
		{
			NextGlidePuff = Feel->GlideFXInterval;
			if (AegisShotFX::Burst(GetWorld(), TEXT("Glide"), GetActorLocation() - FVector(0.f, 0.f, 95.f), -FVector::UpVector, 60.f) == 0 && Feel->GlideFX)
			{
				UNiagaraFunctionLibrary::SpawnSystemAtLocation(this, Feel->GlideFX, GetActorLocation() - FVector(0.f, 0.f, 95.f), FRotator(-90.f, 0.f, 0.f));
			}
		}
	}
}

void AAegisPlayerCharacter::HandleGroundSlam()
{
	AddCameraShake(GetFeelTuning()->SlamShake * 0.3f);
}

void AAegisPlayerCharacter::HandleShockwaveFeel(FVector Location, float Radius, bool bFromSlam)
{
	const UAegisFeelTuning* Feel = GetFeelTuning();
	const UAegisCharacterMovementComponent* Move = GetAegisMovement();
	const float Power = Move ? Move->GetLastShockwavePower() : 0.f;
	if (const UAegisSlamFXSettings* Fx = Feel->SlamFXSettings)
	{
		// GDD §4.2: crack decal, dust / water ring, short camera shake, hydraulic "puff" - all stronger with the fall height.
		const FAegisModStats ArmorMods = UAegisModSubsystem::GetArmorStatsFor(this);
		LastShockwaveFX = AAegisShockwaveFX::SpawnShockwave(GetWorld(), Fx, Location, Radius * ArmorMods.ShockwaveRadiusMultiplier, Power, this);
		AddCameraShake(Feel->SlamShake * FMath::Lerp(Fx->ShakeScaleMin, Fx->ShakeScaleMax, Power) * (bFromSlam ? 1.f : 0.8f));
		if (USoundBase* Snd = Fx->ShockSound ? Fx->ShockSound.Get() : Feel->SlamSound.Get())
		{
			UGameplayStatics::PlaySoundAtLocation(this, Snd, Location, FMath::Lerp(Fx->VolumeMin, Fx->VolumeMax, Power), FMath::Lerp(Fx->PitchMin, Fx->PitchMax, Power));
		}
		return;
	}
	AddCameraShake(Feel->SlamShake * (bFromSlam ? 1.f : 0.5f));
	if (USoundBase* Snd = bFromSlam ? Feel->SlamSound.Get() : Feel->LandSound.Get()) { UGameplayStatics::PlaySoundAtLocation(this, Snd, Location); }
	if (Feel->SlamFX && bFromSlam) { UNiagaraFunctionLibrary::SpawnSystemAtLocation(this, Feel->SlamFX, Location, FRotator::ZeroRotator); }
}

void AAegisPlayerCharacter::HandleLandedFrom(float FallHeight, bool bShockwave)
{
	// GDD §4.2: under 600 cm only a light camera dip (FP rig spring) and a metallic step.
	const UAegisFeelTuning* Feel = GetFeelTuning();
	if (bShockwave || !Feel->LandSound || FallHeight < Feel->LandSoundMinHeight)
	{
		return;
	}
	const float A = FMath::Clamp((FallHeight - Feel->LandSoundMinHeight) / FMath::Max(1.f, Feel->LandSoundFullHeight - Feel->LandSoundMinHeight), 0.f, 1.f);
	UGameplayStatics::PlaySoundAtLocation(this, Feel->LandSound, GetActorLocation() - FVector(0.f, 0.f, 90.f), FMath::Lerp(0.35f, 0.9f, A), FMath::Lerp(1.1f, 0.95f, A));
}

void AAegisPlayerCharacter::StartExecutionMotion(const FVector& To, const FRotator& Look, float LungeTime, int32 Variant, bool bCameraFromMove)
{
	const UAegisFeelTuning* Feel = GetFeelTuning();
	LastExecutionVariant = Variant;
	// An animated move brings its own camera keys; the old dip / roll is for the rig-less fallback.
	const FVector2D DipRoll = (!bCameraFromMove && Feel->GloryKillVariantDipRoll.IsValidIndex(Variant)) ? Feel->GloryKillVariantDipRoll[Variant] : FVector2D::ZeroVector;
	ExecDip = DipRoll.X;
	ExecRoll = DipRoll.Y;
	ExecFrom = GetActorLocation();
	ExecTo = To;
	if (APlayerController* PC = Cast<APlayerController>(GetController()))
	{
		ExecLookFrom = PC->GetControlRotation();
	}
	ExecLookTo = Look;
	ExecMoveDuration = FMath::Max(0.01f, LungeTime);
	ExecMoveTime = 0.f;
}

void AAegisPlayerCharacter::ExecutionStrike()
{
	const UAegisFeelTuning* Feel = GetFeelTuning();
	AddFovPunch(Feel->GloryKillFovPunch);
	AddCameraShake(Feel->GloryKillShake);
	StartHitStop(Feel->GloryKillHitStop);
	ExecCamRoll = ExecRoll;
}

void AAegisPlayerCharacter::ExecutionBlow(float Strength)
{
	const UAegisFeelTuning* Feel = GetFeelTuning();
	Strength = FMath::Max(0.f, Strength);
	AddFovPunch(Feel->GloryKillFovPunch * FMath::Min(1.f, 0.45f * Strength));
	AddCameraShake(Feel->GloryKillShake * FMath::Min(1.5f, 0.6f * Strength));
	StartHitStop(Feel->GloryKillHitStop * FMath::Min(1.f, 0.5f * Strength));
}

void AAegisPlayerCharacter::SetExecutionLookPitch(float Pitch, float DeltaSeconds)
{
	ExecLookTo.Pitch = Pitch;
	APlayerController* PC = Cast<APlayerController>(GetController());
	if (PC && ExecMoveTime >= ExecMoveDuration)
	{
		FRotator R = PC->GetControlRotation().GetNormalized();
		R.Pitch = FMath::FInterpTo(R.Pitch, Pitch, DeltaSeconds, 9.f);
		PC->SetControlRotation(R);
	}
}

void AAegisPlayerCharacter::SetExecutionLookYaw(float Yaw, float DeltaSeconds)
{
	APlayerController* PC = Cast<APlayerController>(GetController());
	if (PC && ExecMoveTime >= ExecMoveDuration)
	{
		FRotator R = PC->GetControlRotation().GetNormalized();
		R.Yaw += FMath::FindDeltaAngleDegrees(R.Yaw, Yaw) * (1.f - FMath::Exp(-8.f * DeltaSeconds));
		PC->SetControlRotation(R);
	}
}

TArray<FKey> AAegisPlayerCharacter::GetControlKeys(EAegisControl Control, bool bGamepad) const
{
	const UInputAction* Action = nullptr;
	switch (Control)
	{
	case EAegisControl::Move:       Action = MoveAction; break;
	case EAegisControl::Jump:       Action = JumpAction; break;
	case EAegisControl::Slide:      Action = SlideAction; break;
	case EAegisControl::Dash:       Action = DashAction; break;
	case EAegisControl::Fire:       Action = FireAction; break;
	case EAegisControl::AltFire:    Action = AltFireAction; break;
	case EAegisControl::Reload:     Action = ReloadAction; break;
	case EAegisControl::Weapons:    Action = WeaponSlotAction; break;
	case EAegisControl::Interact:   Action = InteractAction; break;
	case EAegisControl::Execute:    Action = ExecuteAction; break;
	case EAegisControl::Chrono:     Action = ChronoAction; break;
	case EAegisControl::Suppressor: Action = ToggleSuppressorAction; break;
	case EAegisControl::Special:    Action = SpecialAction; break;
	case EAegisControl::Inspect:    Action = InspectAction; break;
	}
	TArray<FKey> Out;
	const APlayerController* PC = Cast<APlayerController>(GetController());
	const UEnhancedInputLocalPlayerSubsystem* Input = PC ? ULocalPlayer::GetSubsystem<UEnhancedInputLocalPlayerSubsystem>(PC->GetLocalPlayer()) : nullptr;
	if (Input && Action)
	{
		for (const FKey& Key : Input->QueryKeysMappedToAction(Action))
		{
			if (Key.IsGamepadKey() == bGamepad) { Out.AddUnique(Key); }
		}
	}
	// The mapping order is W S A D: everybody reads W A S D.
	if (Out.Num() == 4 && Out[1] == EKeys::S && Out[2] == EKeys::A) { Out.Swap(1, 2); }
	return Out;
}

FString AAegisPlayerCharacter::GetKeyLabel(const FKey& Key)
{
	static const TMap<FKey, FString> Short = {
		{ EKeys::LeftMouseButton, TEXT("LMB") }, { EKeys::RightMouseButton, TEXT("RMB") }, { EKeys::MiddleMouseButton, TEXT("MMB") },
		{ EKeys::ThumbMouseButton, TEXT("MB4") }, { EKeys::ThumbMouseButton2, TEXT("MB5") }, { EKeys::SpaceBar, TEXT("SPACE") },
		{ EKeys::LeftShift, TEXT("SHIFT") }, { EKeys::RightShift, TEXT("R SHIFT") }, { EKeys::LeftControl, TEXT("CTRL") }, { EKeys::RightControl, TEXT("R CTRL") },
		{ EKeys::LeftAlt, TEXT("ALT") }, { EKeys::RightAlt, TEXT("R ALT") }, { EKeys::CapsLock, TEXT("CAPS") },
		{ EKeys::One, TEXT("1") }, { EKeys::Two, TEXT("2") }, { EKeys::Three, TEXT("3") }, { EKeys::Four, TEXT("4") }, { EKeys::Five, TEXT("5") },
		{ EKeys::Six, TEXT("6") }, { EKeys::Seven, TEXT("7") }, { EKeys::Eight, TEXT("8") }, { EKeys::Nine, TEXT("9") }, { EKeys::Zero, TEXT("0") } };
	const FString* Found = Short.Find(Key);
	return Found ? *Found : Key.GetFName().ToString().ToUpper();
}

FString AAegisPlayerCharacter::GetExecuteKeyName() const
{
	const APlayerController* PC = Cast<APlayerController>(GetController());
	const UEnhancedInputLocalPlayerSubsystem* Input = PC ? ULocalPlayer::GetSubsystem<UEnhancedInputLocalPlayerSubsystem>(PC->GetLocalPlayer()) : nullptr;
	if (Input && ExecuteAction)
	{
		for (const FKey& Key : Input->QueryKeysMappedToAction(ExecuteAction))
		{
			if (!Key.IsGamepadKey()) { return Key.GetDisplayName(false).ToString(); }
		}
	}
	return TEXT("F");
}

void AAegisPlayerCharacter::StartControlBlend(const FRotator& To, float Time)
{
	if (APlayerController* PC = Cast<APlayerController>(GetController()))
	{
		BlendFrom = PC->GetControlRotation();
	}
	BlendTo = To;
	BlendDuration = FMath::Max(0.001f, Time);
	BlendTime = 0.f;
}

void AAegisPlayerCharacter::UpdateExecutionMotion(float DeltaSeconds)
{
	APlayerController* PC = Cast<APlayerController>(GetController());
	if (ExecMoveTime < ExecMoveDuration)
	{
		ExecMoveTime = FMath::Min(ExecMoveDuration, ExecMoveTime + DeltaSeconds);
		const float A = ExecMoveTime / ExecMoveDuration;
		const float Ease = 1.f - FMath::Square(1.f - A);   // ease out: fast start, soft landing next to the enemy
		SetActorLocation(FMath::Lerp(ExecFrom, ExecTo, Ease), false, nullptr, ETeleportType::TeleportPhysics);
		if (PC)
		{
			FRotator R = FMath::Lerp(ExecLookFrom, ExecLookTo, Ease);
			R.Normalize();
			// Shortest way round.
			R = FQuat::Slerp(ExecLookFrom.Quaternion(), ExecLookTo.Quaternion(), Ease).Rotator();
			R.Pitch += ExecDip * FMath::Sin(A * PI);
			PC->SetControlRotation(R);
		}
	}
	if (BlendTime < BlendDuration && PC)
	{
		BlendTime = FMath::Min(BlendDuration, BlendTime + DeltaSeconds);
		const float A = BlendTime / BlendDuration;
		PC->SetControlRotation(FQuat::Slerp(BlendFrom.Quaternion(), BlendTo.Quaternion(), A * A * (3.f - 2.f * A)).Rotator());
	}
	// The roll of the blow eases out.
	ExecCamRoll = FMath::Lerp(ExecCamRoll, 0.f, 1.f - FMath::Exp(-8.f * DeltaSeconds));
}

void AAegisPlayerCharacter::UpdateFeel(float DeltaSeconds)
{
	UpdateExecutionMotion(DeltaSeconds);
	const UAegisFeelTuning* Feel = GetFeelTuning();
	// DeltaSeconds is the actor's own time (real time for the player during Chrono and hit-stop).
	if (HitStopRemaining > 0.f)
	{
		HitStopRemaining -= DeltaSeconds;
		if (HitStopRemaining <= 0.f || (Chrono && Chrono->IsChronoActive()))
		{
			EndHitStop();
		}
	}
	const float Decay = 1.f - FMath::Exp(-Feel->FovPunchRecovery * DeltaSeconds);
	FovPunch = FMath::Lerp(FovPunch, 0.f, Decay);
	DashFovKick = FMath::Lerp(DashFovKick, 0.f, 1.f - FMath::Exp(-6.f * DeltaSeconds));
	DashRollKick = FMath::Lerp(DashRollKick, 0.f, 1.f - FMath::Exp(-7.f * DeltaSeconds));
	CameraShake = FMath::Lerp(CameraShake, 0.f, 1.f - FMath::Exp(-Feel->ShakeDecay * DeltaSeconds));
	const float PunchDecay = 1.f - FMath::Exp(-Feel->HurtPunchRecovery * DeltaSeconds);
	HurtPunchPitch = FMath::Lerp(HurtPunchPitch, 0.f, PunchDecay);
	HurtPunchYaw = FMath::Lerp(HurtPunchYaw, 0.f, PunchDecay);
	UpdateLowHealth(DeltaSeconds);
	if (Feel->DashStreakTime > 0.f)
	{
		DashStreak = FMath::Max(0.f, DashStreak - DeltaSeconds / Feel->DashStreakTime);
	}
	const float Speed = GetVelocity().Size2D();
	const float Span = FMath::Max(1.f, Feel->SpeedLinesFullSpeed - Feel->SpeedLinesStartSpeed);
	const float TargetLines = FMath::Clamp((Speed - Feel->SpeedLinesStartSpeed) / Span, 0.f, 1.f);
	SpeedLines = FMath::FInterpTo(SpeedLines, TargetLines, DeltaSeconds, 6.f);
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
	AbilitySystem->SetNumericAttributeBase(UAegisAttributeSet_Combat::GetChronoEnergyAttribute(), CombatTuning ? CombatTuning->ChronoStartPercent : 0.f);
	AbilitySystem->SetNumericAttributeBase(UAegisAttributeSet_Combat::GetStyleScoreAttribute(), 0.f);
	SyncMovementToAbilitySystem();
	bDiedBroadcast = false;
	AppliedExtraArmor = 0.f;
	ApplyArmorMods();
	if (UAegisModSubsystem* Mods = UAegisModSubsystem::Get(this))
	{
		Mods->OnModBought.AddUniqueDynamic(this, &AAegisPlayerCharacter::HandleModBought);
	}

	UE_LOG(LogAegisGameplay, Log, TEXT("Vitals from %s: Health=%.0f Armor=%.0f (%d plates, armor takes %.0f%%)"),
		*VitalsTuning->GetName(), GetHealth(), GetArmor(), VitalsTuning->ArmorPlateCount, VitalsTuning->ArmorAbsorbShare * 100.f);
}

void AAegisPlayerCharacter::HandleModBought(const UAegisModData* Mod)
{
	if (Mod && Mod->Category == EAegisModCategory::Armor)
	{
		ApplyArmorMods();
	}
}

void AAegisPlayerCharacter::ApplyArmorMods()
{
	if (!VitalsTuning || !AbilitySystem) { return; }
	const float Extra = UAegisModSubsystem::GetArmorStatsFor(this).ExtraArmor;
	const float Delta = Extra - AppliedExtraArmor;
	if (FMath::IsNearlyZero(Delta)) { return; }
	AppliedExtraArmor = Extra;
	AbilitySystem->SetNumericAttributeBase(UAegisAttributeSet_Vitals::GetMaxArmorAttribute(), VitalsTuning->MaxArmor + Extra);
	if (Delta > 0.f) { AddArmor(Delta); }   // a new plate arrives full
	UE_LOG(LogAegisGameplay, Log, TEXT("[Mods] Max armor %.0f (+%.0f from mods)"), VitalsTuning->MaxArmor + Extra, Extra);
}

void AAegisPlayerCharacter::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	UpdateFeel(DeltaSeconds);
	UpdateGlideFeel(DeltaSeconds);
	UpdateCameraTilt(DeltaSeconds);
	UpdateAimZoom(DeltaSeconds);
	UpdateSlideKick();
	UpdateSlideSparks();
	SyncMovementToAbilitySystem();
	UpdateInteract(DeltaSeconds);
	if (FPRig && Assist)
	{
		DeathFall = IsDead() ? FMath::Min(1.f, DeathFall + DeltaSeconds / GetFeelTuning()->DeathFallTime) : 0.f;
		const UAegisFeelTuning* Feel = GetFeelTuning();
		const float Dropped = FMath::Clamp(DeathFall * Feel->DeathFallTime / FMath::Max(0.01f, Feel->DeathWeaponDropTime), 0.f, 1.f);
		FPRig->SetExternalHide(FMath::Max(Assist->GetWeaponHide(), Dropped * Dropped));
		FPRig->SetRigHidden(bSceneHidesRig || (Assist->GetDownedAlpha() > 0.35f && !Assist->IsHelped()) || Dropped >= 1.f);   // GDD §18.1.3: on the ground, no gun in view
	}
}

bool AAegisPlayerCharacter::IsInGloryKill() const
{
	return AbilitySystem && AbilitySystem->HasMatchingGameplayTag(AegisTags::State_Invulnerable_Execution);
}

bool AAegisPlayerCharacter::IsActionLocked() const
{
	const UAegisPlayerFreezeComponent* Ice = UAegisPlayerFreezeComponent::Find(this);
	return IsInGloryKill() || (Assist && Assist->IsActionLocked()) || (Ice && Ice->IsFrozen());
}

bool AAegisPlayerCharacter::TryPreventDeath(const FAegisDamageResult& /*Result*/)
{
	return Assist && Assist->TryEnterDowned();
}

bool AAegisPlayerCharacter::TryGloryKill()
{
	return AbilitySystem && GloryKillAbilityClass && !IsActionLocked() && AbilitySystem->TryActivateAbilityByClass(GloryKillAbilityClass);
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
	const FAegisModStats ArmorMods = UAegisModSubsystem::GetArmorStatsFor(this);
	Radius *= ArmorMods.ShockwaveRadiusMultiplier;   // Hydraulic Shockwave
	// Not in GDD (Karahan 13.12.2026): the fall height scales the damage too (GDD values at 600 cm).
	const UAegisCharacterMovementComponent* Move = GetAegisMovement();
	const float Power = Move ? Move->GetLastShockwavePower() : 0.f;
	const float DamageScale = FMath::Lerp(1.f, MovementTuning->ShockwaveMaxDamageScale, Power) * ArmorMods.ShockwaveDamageMultiplier;
	auto DamageAt = [&](const FVector& Where)
	{
		// 40 in the centre -> 15 at the edge (horizontal distance).
		const float Alpha = FMath::Clamp(FVector::Dist2D(Where, Location) / Radius, 0.f, 1.f);
		return FMath::Lerp(MovementTuning->ShockwaveDamageCenter, MovementTuning->ShockwaveDamageEdge, Alpha) * DamageScale;
	};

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
		const float Alpha = FMath::Clamp(FVector::Dist2D(Enemy->GetActorLocation(), Location) / Radius, 0.f, 1.f);
		FVector Out = (Enemy->GetActorLocation() - Location).GetSafeNormal2D();
		if (Out.IsNearlyZero())
		{
			Out = GetActorForwardVector().GetSafeNormal2D();
		}
		Enemy->SetRagdollDirection(Out + FVector(0.f, 0.f, 0.6f));   // a kill throws the corpse away from the impact
		UAegisDamageLibrary::ApplyDamage(this, Enemy, DamageAt(Enemy->GetActorLocation()), AegisTags::Damage_Type_Kinetic);
		if (Enemy->IsDead())
		{
			continue;
		}
		OnShockwaveHit.Broadcast(Enemy);
		if (Enemy->IsDead())
		{
			continue;   // shattered
		}
		Enemy->ApplyStagger(MovementTuning->ShockwaveStaggerTime);
		if (!Enemy->GetBoss())
		{
			const float Launch = FMath::Lerp(MovementTuning->ShockwaveLaunchMin, MovementTuning->ShockwaveLaunchMax, Power) * (1.f - 0.6f * Alpha);
			Enemy->LaunchCharacter(Out * Launch * 0.6f + FVector(0.f, 0.f, Launch), true, true);
		}
	}
	LastShockwaveEnemies = Hit.Num();

	// Breakable props break by the same damage (x their own scale): the higher the fall, the more comes apart.
	// Loose physics objects, gibs and fresh corpses are thrown.
	LastShockwaveBreaks = 0;
	TArray<FOverlapResult> WorldOverlaps;
	FCollisionObjectQueryParams WorldObjects;
	WorldObjects.AddObjectTypesToQuery(ECC_WorldStatic);
	WorldObjects.AddObjectTypesToQuery(ECC_WorldDynamic);
	WorldObjects.AddObjectTypesToQuery(ECC_PhysicsBody);
	GetWorld()->OverlapMultiByObjectType(WorldOverlaps, Location, FQuat::Identity, WorldObjects, FCollisionShape::MakeSphere(Radius), Params);
	TSet<AActor*> Done;
	for (const FOverlapResult& Overlap : WorldOverlaps)
	{
		AAegisBreakableProp* Prop = Cast<AAegisBreakableProp>(Overlap.GetActor());
		if (!Prop || Done.Contains(Prop) || Prop->IsBroken())
		{
			continue;
		}
		Done.Add(Prop);
		const FVector Centre = Prop->GetMesh()->Bounds.Origin;
		const float Scale = Prop->Data ? Prop->Data->ShockwaveDamageScale : 1.f;
		const float Alpha = FMath::Clamp(FVector::Dist2D(Centre, Location) / Radius, 0.f, 1.f);
		if (Prop->ApplyBreakDamage(DamageAt(Centre) * Scale, Location - FVector(0.f, 0.f, 60.f), (1.f + Power) * (1.f - 0.5f * Alpha)))
		{
			++LastShockwaveBreaks;
		}
	}
	// Second query: the pieces of props that just broke are in the world now and fly as well.
	WorldOverlaps.Reset();
	GetWorld()->OverlapMultiByObjectType(WorldOverlaps, Location, FQuat::Identity, FCollisionObjectQueryParams(ECC_PhysicsBody), FCollisionShape::MakeSphere(Radius), Params);
	TSet<UPrimitiveComponent*> Pushed;
	for (const FOverlapResult& Overlap : WorldOverlaps)
	{
		UPrimitiveComponent* Comp = Overlap.GetComponent();
		if (!Comp || Pushed.Contains(Comp) || !Comp->IsSimulatingPhysics())
		{
			continue;
		}
		Pushed.Add(Comp);
		if (AAegisEnemyBase* Corpse = Cast<AAegisEnemyBase>(Comp->GetOwner())) { Corpse->OnCorpsePushed(); }
		Comp->AddRadialImpulse(Location - FVector(0.f, 0.f, 40.f), Radius, MovementTuning->ShockwavePhysicsImpulse * (1.f + Power), RIF_Linear, true);
	}
	UE_LOG(LogAegisGameplay, Log, TEXT("Shock wave: radius %.0f power %.2f damage x%.2f, %d enemies, %d props broken"), Radius, Power, DamageScale, LastShockwaveEnemies, LastShockwaveBreaks);
}

void AAegisPlayerCharacter::UpdateAimZoom(float DeltaSeconds)
{
	const AAegisWeaponBase* Weapon = WeaponInventory ? WeaponInventory->GetCurrentWeapon() : nullptr;
	const UAegisWeaponData* WeaponData = Weapon ? Weapon->GetWeaponData() : nullptr;
	const float Zoom = (Weapon && Weapon->IsAiming() && WeaponData) ? Weapon->GetAimZoom() : 1.f;

	const UAegisWeaponRules* Rules = WeaponInventory ? WeaponInventory->GetRules() : nullptr;
	const float Speed = (Rules ? Rules->AimZoomInterpSpeed : GetDefault<UAegisWeaponRules>()->AimZoomInterpSpeed) * (Weapon ? Weapon->GetAimSpeedScale() : 1.f);
	// Base FOV (aim zoom interpolated) + feel kicks; the interpolated part is kept without the kicks.
	// GDD §11 FOV slider (80..120, UAegisUserOptions): shifts the camera's base FOV (90 = the Blueprint value).
	const float BaseFov = BaseFieldOfView + (UAegisUserOptions::Get()->FieldOfView - 90.f);
	AimFov = FMath::FInterpTo(AimFov > 0.f ? AimFov : BaseFov, BaseFov / Zoom, DeltaSeconds, Speed);
	FirstPersonCamera->SetFieldOfView(AimFov + (FovPunch + DashFovKick + GetFeelTuning()->GlideFov * GlideAlpha + (Chrono ? Chrono->GetFovOffset() : 0.f)) * (Zoom > 1.f ? 0.3f : 1.f));
}

float AAegisPlayerCharacter::GetAimLookScale() const
{
	const UAegisWeaponRules* Rules = WeaponInventory ? WeaponInventory->GetRules() : nullptr;
	const float Strength = Rules ? Rules->AimLookScaleStrength : GetDefault<UAegisWeaponRules>()->AimLookScaleStrength;
	const float HipFov = BaseFieldOfView + (UAegisUserOptions::Get()->FieldOfView - 90.f);
	if (Strength <= 0.f || AimFov <= 0.f || AimFov >= HipFov - 0.01f)
	{
		return 1.f;
	}
	// Same axis (UE FOV is horizontal) for both: the fps-shooter ADS formula.
	const float Ratio = FMath::Tan(FMath::DegreesToRadians(AimFov) * 0.5f) / FMath::Tan(FMath::DegreesToRadians(HipFov) * 0.5f);
	return FMath::Lerp(1.f, Ratio, Strength);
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

void AAegisPlayerCharacter::PlayHurtFeedback(const FAegisDamageResult& Result)
{
	if (Result.bBlocked || Result.IncomingDamage <= 0.f)
	{
		return;
	}
	const UAegisFeelTuning* Feel = GetFeelTuning();
	const double Now = GetWorld()->GetRealTimeSeconds();
	// Plates: a metal tick per hit (at most one per PlayerArmorHitInterval), a crack when one breaks.
	if (Result.PlatesLost > 0 && Feel->PlayerPlateBreakSound)
	{
		UGameplayStatics::PlaySound2D(this, Feel->PlayerPlateBreakSound, Feel->PlayerPlateBreakVolume, FMath::FRandRange(0.95f, 1.05f));
		++ArmorHitSoundCount;
		LastArmorHitTime = Now;
	}
	else if (Result.ArmorDamage > 0.f && Feel->PlayerArmorHitSound && Now - LastArmorHitTime >= Feel->PlayerArmorHitInterval)
	{
		UGameplayStatics::PlaySound2D(this, Feel->PlayerArmorHitSound, Feel->PlayerArmorHitVolume, FMath::FRandRange(0.9f, 1.1f));
		++ArmorHitSoundCount;
		LastArmorHitTime = Now;
	}
	// Grunt when health is hit (not on the killing blow: the death has its own moment).
	if (Result.HealthDamage > 0.f && !Result.bKilled && Now - LastGruntTime >= Feel->HurtGruntCooldown)
	{
		const TArray<TObjectPtr<USoundBase>>& Pool = (Result.HealthDamage >= Feel->HeavyHitDamage && Feel->HeavyHurtGrunts.Num() > 0) ? Feel->HeavyHurtGrunts : Feel->HurtGrunts;
		if (Pool.Num() > 0)
		{
			int32 Index = FMath::RandRange(0, Pool.Num() - 1);
			if (Pool.Num() > 1 && Index == LastGruntIndex) { Index = (Index + 1) % Pool.Num(); }
			LastGruntIndex = Index;
			if (Pool[Index])
			{
				UGameplayStatics::PlaySound2D(this, Pool[Index], Feel->HurtGruntVolume, FMath::FRandRange(0.97f, 1.03f));
				++HurtGruntCount;
				LastGruntTime = Now;
			}
		}
	}
	// View punch away from the attacker for heavy hits: from the front the view kicks up, from the side it turns away.
	if (Result.IncomingDamage >= Feel->HurtPunchMinDamage && Feel->HurtPunchPerPoint > 0.f)
	{
		const float Size = FMath::Min(Result.IncomingDamage * Feel->HurtPunchPerPoint, Feel->MaxHurtPunch) * UAegisAccessibilityLibrary::Get()->CameraShakeScale;
		FVector Local(1.f, 0.f, 0.f);
		if (Result.Instigator && Result.Instigator != this)
		{
			const FVector To = (Result.Instigator->GetActorLocation() - GetActorLocation()).GetSafeNormal2D();
			Local = FRotator(0.f, GetControlRotation().Yaw, 0.f).UnrotateVector(To);
		}
		HurtPunchPitch = FMath::Clamp(HurtPunchPitch + Size * (0.35f + 0.65f * Local.X), -Feel->MaxHurtPunch, Feel->MaxHurtPunch);
		HurtPunchYaw = FMath::Clamp(HurtPunchYaw - Size * Local.Y, -Feel->MaxHurtPunch, Feel->MaxHurtPunch);
	}
}

void AAegisPlayerCharacter::UpdateLowHealth(float DeltaSeconds)
{
	const UAegisFeelTuning* Feel = GetFeelTuning();
	const float Max = GetMaxHealth();
	const float Ratio = Max > 0.f ? GetHealth() / Max : 1.f;
	const bool bLow = GetHealth() > 0.f && Feel->LowHealthFraction > 0.f && Ratio < Feel->LowHealthFraction;
	// Stronger the lower health goes: half at the threshold, full near zero.
	float Target = bLow ? FMath::Lerp(0.5f, 1.f, 1.f - Ratio / Feel->LowHealthFraction) : 0.f;
	if (Assist && Assist->IsDowned()) { Target = 1.f; }   // GDD §18.1.3: grey and red on the ground
	LowHealthAlpha = FMath::FInterpConstantTo(LowHealthAlpha, Target, DeltaSeconds, Feel->LowHealthFadeSpeed);

	if (bLow != bLowHealthMixOn)
	{
		bLowHealthMixOn = bLow;
		if (Feel->LowHealthMix)
		{
			if (bLow) { UGameplayStatics::PushSoundMixModifier(this, Feel->LowHealthMix); }
			else { UGameplayStatics::PopSoundMixModifier(this, Feel->LowHealthMix); }
		}
		BreathTimer = 0.f;   // the first breath comes right away
		HeartbeatPhase = 1.f;
	}
	if (bLow)
	{
		HeartbeatPhase += DeltaSeconds / Feel->HeartbeatInterval;
		if (HeartbeatPhase >= 1.f)
		{
			HeartbeatPhase = FMath::Fmod(HeartbeatPhase, 1.f);
			if (Feel->HeartbeatSound) { UGameplayStatics::PlaySound2D(this, Feel->HeartbeatSound, Feel->HeartbeatVolume * LowHealthAlpha); }
			++HeartbeatCount;
		}
		BreathTimer -= DeltaSeconds;
		if (BreathTimer <= 0.f)
		{
			BreathTimer = Feel->LowHealthBreathInterval;
			if (Feel->LowHealthBreathSound) { UGameplayStatics::PlaySound2D(this, Feel->LowHealthBreathSound, Feel->LowHealthBreathVolume); }
		}
	}
	else
	{
		HeartbeatPhase = FMath::Min(1.f, HeartbeatPhase + DeltaSeconds);
	}

	if (HurtPostProcess)
	{
		HurtPostProcess->bEnabled = LowHealthAlpha > 0.001f;
		HurtPostProcess->BlendWeight = LowHealthAlpha;
		FPostProcessSettings& PP = HurtPostProcess->Settings;
		PP.bOverride_ColorSaturation = true;
		PP.ColorSaturation = FVector4(Feel->LowHealthSaturation, Feel->LowHealthSaturation, Feel->LowHealthSaturation, 1.f);
		PP.bOverride_ColorGain = true;
		PP.ColorGain = FVector4(Feel->LowHealthTint.R, Feel->LowHealthTint.G, Feel->LowHealthTint.B, 1.f);
		PP.bOverride_VignetteIntensity = true;
		PP.VignetteIntensity = Feel->LowHealthVignette;
	}
}

void AAegisPlayerCharacter::HandleDamageResult(const FAegisDamageResult& Result)
{
	UE_LOG(LogAegisGameplay, Log, TEXT("Damage %.1f -> armor -%.1f, health -%.1f%s | Health=%.1f Armor=%.1f plates=%d"),
		Result.IncomingDamage, Result.ArmorDamage, Result.HealthDamage, Result.bBlocked ? TEXT(" (blocked)") : TEXT(""),
		GetHealth(), GetArmor(), Result.PlatesLeft);

	if (Result.bBlocked && Assist && Assist->IsAssistInvulnerable()) { Assist->NoteBlockedHit(); }
	OnDamaged.Broadcast(Result);
	if (FPRig) { FPRig->CutInspect(); }
	AddCameraShake(FMath::Min(Result.IncomingDamage * GetFeelTuning()->DamageShakePerPoint, GetFeelTuning()->MaxShake));
	PlayHurtFeedback(Result);

	if (Result.PlatesLost > 0)
	{
		OnArmorPlateLost.Broadcast(Result.PlatesLeft);
		SayValkyrie(Result.PlatesLeft <= 0 ? FName(TEXT("ArmorDepleted")) : FName(TEXT("ArmorPlateLost")));
	}
	if (CombatTuning && GetMaxHealth() > 0.f)
	{
		const bool bLow = GetHealth() > 0.f && GetHealth() / GetMaxHealth() < CombatTuning->ValkyrieLowHealthFraction;
		if (bLow && !bValkyrieLowHealth) { SayValkyrie(TEXT("VitalsCritical")); }
		bValkyrieLowHealth = bLow;
	}

	if (Result.bKilled && !bDiedBroadcast)
	{
		bDiedBroadcast = true;
		UE_LOG(LogAegisGameplay, Log, TEXT("%s died"), *GetName());
		// A dead player can no longer run or shoot while the respawn timer runs.
		ReleaseEverything();
		if (APlayerController* PC = Cast<APlayerController>(GetController())) { DisableInput(PC); }
		GetCharacterMovement()->StopMovementImmediately();
		OnDied.Broadcast();
	}
}

void AAegisPlayerCharacter::ReleaseEverything()
{
	if (WeaponInventory)
	{
		WeaponInventory->StopFire();
		WeaponInventory->AltFireReleased();
		WeaponInventory->AimReleased();
		if (AAegisWeaponBase* Weapon = WeaponInventory->GetCurrentWeapon())
		{
			Weapon->CancelReload();
		}
	}
	if (FPRig) { FPRig->StopMove(); }
	if (Chrono && Chrono->IsChronoActive()) { Chrono->StopChrono(); }
	EndHitStop();
	StopInteract();
	if (UAegisCharacterMovementComponent* Move = GetAegisMovement())
	{
		Move->SlideReleased();
		Move->JumpReleased();
	}
}

void AAegisPlayerCharacter::ReviveAt(const FTransform& Where)
{
	ReleaseEverything();
	DeathFall = 0.f;
	InitAttributes();
	AppliedExtraArmor = 0.f;
	ApplyArmorMods();
	TeleportTo(Where.GetLocation() + FVector(0.f, 0.f, 100.f), Where.Rotator());
	if (AController* C = GetController()) { C->SetControlRotation(Where.Rotator()); }
	GetCharacterMovement()->Velocity = FVector::ZeroVector;
	if (GetCharacterMovement()->MovementMode == MOVE_None) { GetCharacterMovement()->SetMovementMode(MOVE_Falling); }
	if (APlayerController* PC = Cast<APlayerController>(GetController())) { EnableInput(PC); }
	CustomTimeDilation = 1.f;
	UE_LOG(LogAegisGameplay, Log, TEXT("%s revived"), *GetName());
}

void AAegisPlayerCharacter::SetVitals(float InHealth, float InArmor)
{
	if (!AbilitySystem) { return; }
	AbilitySystem->SetNumericAttributeBase(UAegisAttributeSet_Vitals::GetHealthAttribute(), FMath::Clamp(InHealth, 1.f, GetMaxHealth()));
	AbilitySystem->SetNumericAttributeBase(UAegisAttributeSet_Vitals::GetArmorAttribute(), FMath::Clamp(InArmor, 0.f, GetMaxArmor()));
}

void AAegisPlayerCharacter::FellOutOfWorld(const UDamageType& DmgType)
{
	// Called every frame while below KillZ: die once, stop the fall, wait for the respawn.
	GetCharacterMovement()->StopMovementImmediately();
	GetCharacterMovement()->DisableMovement();
	if (!IsDead())
	{
		UE_LOG(LogAegisGameplay, Log, TEXT("%s fell out of the world at z %.0f"), *GetName(), GetActorLocation().Z);
		if (Assist) { Assist->bNoDownedNow = true; }   // a fall into the void is never a downed state
		UAegisDamageLibrary::ApplyDamage(this, this, 1.0e6f, AegisTags::Damage_Type_Kinetic);
		if (Assist) { Assist->bNoDownedNow = false; }
		if (!IsDead())
		{
			// God mode / i-frames: put the player back at once instead of leaving him stuck under the map.
			UAegisSaveSubsystem* Save = UAegisSaveSubsystem::Get(this);
			if (!Save || (!Save->RespawnAtCheckpoint(this) && !Save->RespawnAtLevelStart(this)))
			{
				GetCharacterMovement()->SetMovementMode(MOVE_Falling);
			}
		}
	}
}

void AAegisPlayerCharacter::UpdateCameraTilt(float DeltaSeconds)
{
	const UAegisCharacterMovementComponent* Move = GetAegisMovement();
	if (!Move || !MovementTuning)
	{
		return;
	}

	UpdateStepEase(DeltaSeconds);
	const float TargetRoll = Move->IsSliding() ? MovementTuning->SlideCameraTilt : 0.f;
	CameraRoll = FMath::FInterpTo(CameraRoll, TargetRoll, DeltaSeconds, MovementTuning->SlideCameraTiltSpeed);

	// The camera follows the control rotation, so the tilt is added as an additive offset.
	FirstPersonCamera->ClearAdditiveOffset();
	const float Roll = CameraRoll + DashRollKick + ExecCamRoll;
	FRotator Offset(0.f, 0.f, Roll);
	FVector OffsetLocation = FVector::ZeroVector;
	if (FPRig)
	{
		// Walk bob, strafe roll, landing dip and the camera keys of melee / glory kill moves.
		Offset += FPRig->GetCameraRotationOffset();
		OffsetLocation = FPRig->GetCameraLocationOffset();
	}
	if (Assist)
	{
		// GDD §18.1.3: on the ground the view lies low and tilted.
		Offset += Assist->GetCameraRotationOffset();
		// The camera itself goes down, not only the picture: the player's hand and Emre's have to meet there (GDD §21.7).
		CrouchEase = FMath::FInterpTo(CrouchEase, 0.f, DeltaSeconds, Assist->IsHelped() ? 4.f : 16.f);
		FirstPersonCamera->SetRelativeLocation(CameraRest + Assist->GetCameraLocationOffset() + FVector(0.f, 0.f, CrouchEase + StepEase));
	}
	if (DeathFall > 0.f)
	{
		// Down on the ground, like a body that gives way. The view falls after the weapon has left the picture: the hands stay at the
		// height of the shoulders, a falling view would show them from below.
		const UAegisFeelTuning* Feel = GetFeelTuning();
		const float Wait = FMath::Clamp(Feel->DeathWeaponDropTime / FMath::Max(0.01f, Feel->DeathFallTime), 0.f, 0.9f);
		const float Fall = FMath::SmoothStep(Wait * 0.6f, 1.f, DeathFall);
		Offset += GetFeelTuning()->DeathCameraTilt * Fall;
		OffsetLocation += FirstPersonCamera->GetComponentQuat().UnrotateVector(FVector(0.f, 0.f, -GetFeelTuning()->DeathCameraDrop * Fall));
	}
	Offset.Pitch += HurtPunchPitch;
	Offset.Yaw += HurtPunchYaw;
	if (CameraShake > 0.01f)
	{
		// Smooth noise in real time (a hit-stop must not freeze the shake).
		const float T = static_cast<float>(FMath::Fmod(GetWorld()->GetRealTimeSeconds(), 1000.0)) * GetFeelTuning()->ShakeFrequency;
		Offset.Pitch += FMath::PerlinNoise1D(T) * CameraShake * 1.6f;
		Offset.Yaw += FMath::PerlinNoise1D(T + 137.31f) * CameraShake * 1.6f;
		Offset.Roll += FMath::PerlinNoise1D(T + 291.77f) * CameraShake * 0.8f;
	}
	if (!Offset.IsNearlyZero(0.01f) || !OffsetLocation.IsNearlyZero(0.01f))
	{
		FirstPersonCamera->AddAdditiveOffset(FTransform(Offset, OffsetLocation), 0.f);
	}
}

void AAegisPlayerCharacter::UpdateStepEase(float DeltaSeconds)
{
	// The capsule climbs a step in one frame. The eye follows a line through the steps: it knows the speed of the climb, so it does not
	// lag behind on ramps and stairs, only the teeth disappear.
	const UCharacterMovementComponent* Move = GetCharacterMovement();
	const float Feet = static_cast<float>(GetActorLocation().Z) - GetCapsuleComponent()->GetScaledCapsuleHalfHeight();
	const bool bGround = Move->IsMovingOnGround();
	const float Rise = Feet - StepFeetZ;
	StepFeetZ = Feet;
	if (!bGround || !bStepGround || FMath::Abs(Rise) > 90.f || DeltaSeconds <= UE_SMALL_NUMBER)
	{
		// In the air, landing, carried away: what is left of the offset runs out by itself.
		bStepGround = bGround;
		StepSpeed = 0.f;
		StepEase = FMath::FInterpTo(StepEase, 0.f, DeltaSeconds, 14.f);
		StepEyeZ = Feet + StepEase;
		return;
	}
	StepSpeed = FMath::Lerp(StepSpeed, FMath::Clamp(Rise / DeltaSeconds, -900.f, 900.f), 1.f - FMath::Exp(-9.f * DeltaSeconds));
	if (GetVelocity().SizeSquared2D() < 400.f) { StepSpeed = 0.f; }
	StepEyeZ += StepSpeed * DeltaSeconds;
	StepEyeZ = FMath::Lerp(StepEyeZ, Feet, 1.f - FMath::Exp(-13.f * DeltaSeconds));
	StepEase = FMath::Clamp(StepEyeZ - Feet, -42.f, 42.f);
	StepEyeZ = Feet + StepEase;
}

void AAegisPlayerCharacter::OnStartCrouch(float HalfHeightAdjust, float ScaledHalfHeightAdjust)
{
	Super::OnStartCrouch(HalfHeightAdjust, ScaledHalfHeightAdjust);
	if (GetCharacterMovement()->bCrouchMaintainsBaseLocation) { CrouchEase += ScaledHalfHeightAdjust; }
}

void AAegisPlayerCharacter::OnEndCrouch(float HalfHeightAdjust, float ScaledHalfHeightAdjust)
{
	Super::OnEndCrouch(HalfHeightAdjust, ScaledHalfHeightAdjust);
	if (GetCharacterMovement()->bCrouchMaintainsBaseLocation) { CrouchEase -= ScaledHalfHeightAdjust; }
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
	if (JumpAction)
	{
		Input->BindAction(JumpAction, ETriggerEvent::Completed, this, &AAegisPlayerCharacter::Input_JumpReleased);
		Input->BindAction(JumpAction, ETriggerEvent::Canceled, this, &AAegisPlayerCharacter::Input_JumpReleased);
	}
	if (SlideAction)
	{
		Input->BindAction(SlideAction, ETriggerEvent::Started, this, &AAegisPlayerCharacter::Input_SlidePressed);
		Input->BindAction(SlideAction, ETriggerEvent::Completed, this, &AAegisPlayerCharacter::Input_SlideReleased);
	}
	if (DashAction)  { Input->BindAction(DashAction, ETriggerEvent::Started, this, &AAegisPlayerCharacter::Input_DashPressed); }
	if (FireAction)
	{
		Input->BindAction(FireAction, ETriggerEvent::Started, this, &AAegisPlayerCharacter::Input_FirePressed);
		Input->BindAction(FireAction, ETriggerEvent::Triggered, this, &AAegisPlayerCharacter::Input_FireHeld);
		Input->BindAction(FireAction, ETriggerEvent::Completed, this, &AAegisPlayerCharacter::Input_FireReleased);
	}
	if (AltFireAction)
	{
		Input->BindAction(AltFireAction, ETriggerEvent::Started, this, &AAegisPlayerCharacter::Input_AltFirePressed);
		Input->BindAction(AltFireAction, ETriggerEvent::Completed, this, &AAegisPlayerCharacter::Input_AltFireReleased);
	}
	if (SpecialAction)
	{
		Input->BindAction(SpecialAction, ETriggerEvent::Started, this, &AAegisPlayerCharacter::Input_SpecialPressed);
		Input->BindAction(SpecialAction, ETriggerEvent::Completed, this, &AAegisPlayerCharacter::Input_SpecialReleased);
	}
	if (InspectAction) { Input->BindAction(InspectAction, ETriggerEvent::Started, this, &AAegisPlayerCharacter::Input_Inspect); }
	if (ReloadAction) { Input->BindAction(ReloadAction, ETriggerEvent::Started, this, &AAegisPlayerCharacter::Input_Reload); }
	if (WeaponSlotAction) { Input->BindAction(WeaponSlotAction, ETriggerEvent::Started, this, &AAegisPlayerCharacter::Input_WeaponSlot); }
	if (ExecuteAction) { Input->BindAction(ExecuteAction, ETriggerEvent::Started, this, &AAegisPlayerCharacter::Input_Execute); }
	if (InteractAction)
	{
		Input->BindAction(InteractAction, ETriggerEvent::Started, this, &AAegisPlayerCharacter::Input_InteractStarted);
		Input->BindAction(InteractAction, ETriggerEvent::Completed, this, &AAegisPlayerCharacter::Input_InteractCompleted);
		Input->BindAction(InteractAction, ETriggerEvent::Canceled, this, &AAegisPlayerCharacter::Input_InteractCompleted);
	}
	if (ChronoAction)
	{
		Input->BindAction(ChronoAction, ETriggerEvent::Started, this, &AAegisPlayerCharacter::Input_Chrono);
		Input->BindAction(ChronoAction, ETriggerEvent::Completed, this, &AAegisPlayerCharacter::Input_ChronoReleased);
	}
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
	const UAegisPlayerFreezeComponent* Ice = UAegisPlayerFreezeComponent::Find(this);
	if (!Controller || (Assist && Assist->IsMoveLocked()) || (Ice && Ice->IsFrozen()))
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
	// GDD §12 settings: mouse / stick sensitivity and inverted Y (UAegisUserOptions).
	if (Assist && Assist->IsLookLocked()) { return; }   // GDD §18.1.2: the view is on Emre during his throw
	const UAegisUserOptions* Options = UAegisUserOptions::Get();
	FVector2D Axis = Value.Get<FVector2D>() * Options->MouseSensitivity * GetAimLookScale();
	if (Assist && Assist->IsDowned()) { Axis *= 0.45f; }   // on the ground: slow, heavy looking around
	if (const UAegisPlayerFreezeComponent* Ice = UAegisPlayerFreezeComponent::Find(this)) { Axis *= Ice->GetLookScale(); }
	AddControllerYawInput(Axis.X);
	AddControllerPitchInput(Options->bInvertY ? -Axis.Y : Axis.Y);
}

void AAegisPlayerCharacter::Input_JumpPressed()
{
	if (IsActionLocked()) { return; }
	if (UAegisCharacterMovementComponent* Move = GetAegisMovement()) { Move->JumpPressed(); }
}

void AAegisPlayerCharacter::Input_JumpReleased()
{
	if (UAegisCharacterMovementComponent* Move = GetAegisMovement()) { Move->JumpReleased(); }
}

void AAegisPlayerCharacter::Input_SlidePressed()
{
	if (IsActionLocked()) { return; }
	if (UAegisCharacterMovementComponent* Move = GetAegisMovement())
	{
		// GDD §13 toggle option: one press starts the slide, the next one ends it.
		if (UAegisAccessibilityLibrary::Get()->bToggleSlide && Move->IsSliding()) { Move->SlideReleased(); return; }
		Move->SlidePressed();
	}
}

void AAegisPlayerCharacter::Input_SlideReleased()
{
	if (UAegisAccessibilityLibrary::Get()->bToggleSlide) { return; }
	if (UAegisCharacterMovementComponent* Move = GetAegisMovement()) { Move->SlideReleased(); }
}

void AAegisPlayerCharacter::Input_DashPressed()
{
	if (IsActionLocked()) { return; }
	if (UAegisCharacterMovementComponent* Move = GetAegisMovement()) { Move->DashPressed(); }
}

void AAegisPlayerCharacter::Input_FirePressed()
{
	if (AAegisBossDeath* Scene = AAegisBossDeath::GetActive(this)) { Scene->FirePressed(); return; }   // the last shot of a boss death scene
	if (WeaponInventory && !IsActionLocked()) { WeaponInventory->StartFire(); }
}
void AAegisPlayerCharacter::Input_FireReleased()     { if (WeaponInventory) { WeaponInventory->StopFire(); } }
void AAegisPlayerCharacter::Input_FireHeld()
{
	// A press during a glory kill is ignored; holding the trigger through it must not leave the weapon silent afterwards.
	if (WeaponInventory && !WeaponInventory->IsFireHeld() && !IsActionLocked())
	{
		WeaponInventory->StartFire();
	}
}
// GDD §21.4: the right mouse button looks through the sights of every weapon.
void AAegisPlayerCharacter::Input_AltFirePressed()
{
	if (!WeaponInventory || IsActionLocked()) { return; }
	const AAegisWeaponBase* W = WeaponInventory->GetCurrentWeapon();
	// GDD §13 toggle option for aiming: the second press leaves the aim.
	if (UAegisAccessibilityLibrary::Get()->bToggleAim && W && W->IsAiming())
	{
		WeaponInventory->AimReleased();
		return;
	}
	WeaponInventory->AimPressed();
}

void AAegisPlayerCharacter::Input_AltFireReleased()
{
	if (WeaponInventory && !UAegisAccessibilityLibrary::Get()->bToggleAim) { WeaponInventory->AimReleased(); }
}

void AAegisPlayerCharacter::Input_SpecialPressed()
{
	if (WeaponInventory && !IsActionLocked()) { WeaponInventory->SpecialPressed(); }
}

void AAegisPlayerCharacter::Input_SpecialReleased()
{
	if (WeaponInventory) { WeaponInventory->SpecialReleased(); }
}

void AAegisPlayerCharacter::Input_Inspect()
{
	if (FPRig && !IsActionLocked()) { FPRig->PlayInspect(); }
}

void AAegisPlayerCharacter::Input_Reload()           { if (WeaponInventory && !IsActionLocked()) { WeaponInventory->Reload(); } }

void AAegisPlayerCharacter::Input_WeaponSlot(const FInputActionValue& Value)
{
	const int32 Key = FMath::RoundToInt32(Value.Get<float>());
	if (WeaponInventory && Key >= 1 && !IsActionLocked())
	{
		WeaponInventory->EquipSlot(Key - 1);
	}
}

void AAegisPlayerCharacter::Input_Execute()
{
	// GDD §4.1 F: glory kill first (a staggered enemy), else a stealth takedown, else a stock bash.
	if (Assist && Assist->IsActionLocked()) { return; }
	if (UAegisPlayerFreezeComponent* Ice = UAegisPlayerFreezeComponent::Find(this); Ice && Ice->IsFrozen()) { Ice->Strike(); return; }   // GDD 21.8: three blows break the ice
	if (!TryGloryKill() && !TryStealthTakedown())
	{
		TryMelee();
	}
}

bool AAegisPlayerCharacter::TryMelee()
{
	const double Now = GetWorld()->GetTimeSeconds();
	if (!FPRig || !FPRigData || !CombatTuning || IsActionLocked() || FPRig->IsPlayingMove() || Now < MeleeReadyTime)
	{
		return false;
	}
	if (AAegisWeaponBase* Weapon = WeaponInventory ? WeaponInventory->GetCurrentWeapon() : nullptr)
	{
		Weapon->CancelReload();   // the bash interrupts a reload (it restarts on the next R)
	}
	MeleeReadyTime = Now + CombatTuning->MeleeCooldown;
	return FPRig->PlayMove(FPRigData->MeleeMove, nullptr);
}

void AAegisPlayerCharacter::HandleRigEvent(EAegisFPEvent Event, FName /*Bone*/, float /*Strength*/, AActor* /*Target*/)
{
	if (Event != EAegisFPEvent::Strike || !FPRigData || !FPRig) { return; }
	if (const UAegisCombatTuning* T = CombatTuning; T && FPRig->GetMoveName() == FPRigData->MeleeMove.Name)
	{
		FAegisMeleeStrike Bash;
		Bash.Damage = T->MeleeDamage; Bash.Range = T->MeleeRange; Bash.ConeAngle = T->MeleeConeAngle; Bash.MaxTargets = T->MeleeMaxTargets;
		Bash.StaggerTime = T->MeleeStaggerTime; Bash.Knockback = T->MeleeKnockback; Bash.KnockUp = T->MeleeKnockUp;
		Bash.HitStop = T->MeleeHitStop; Bash.Shake = T->MeleeShake; Bash.FovPunch = T->MeleeFovPunch;
		Bash.HitSounds.Add(T->MeleeHitSound); Bash.WorldHitSounds.Add(T->MeleeWorldHitSound);
		DoMeleeHit(Bash);
	}
}

void AAegisPlayerCharacter::DoMeleeHit(const FAegisMeleeStrike& S)
{
	const FAegisMeleeStrike* T = &S;
	auto PlayOne = [this](const TArray<TObjectPtr<USoundBase>>& List, const FVector& At)
	{
		if (USoundBase* Sound = List.IsEmpty() ? nullptr : List[FMath::RandHelper(List.Num())].Get())
		{
			UGameplayStatics::PlaySoundAtLocation(this, Sound, At, FRotator::ZeroRotator, 1.f, FMath::FRandRange(0.95f, 1.05f));
		}
	};
	const FVector Eye = FirstPersonCamera->GetComponentLocation();
	const FVector Fwd = GetControlRotation().Vector();
	const float CosCone = FMath::Cos(FMath::DegreesToRadians(T->ConeAngle));

	// Enemies in the cone, nearest first, line of sight from the eye.
	TArray<TPair<float, AAegisEnemyBase*>> Found;
	for (TActorIterator<AAegisEnemyBase> It(GetWorld()); It; ++It)
	{
		AAegisEnemyBase* E = *It;
		if (!E || E->IsDead())
		{
			continue;
		}
		const FVector Closest = E->GetActorLocation() + FVector(0.f, 0.f, FMath::Clamp(Eye.Z - E->GetActorLocation().Z, -60.f, 60.f));
		const FVector To = Closest - Eye;
		const float Dist = To.Size() - E->GetSimpleCollisionRadius();
		if (Dist > T->Range || FVector::DotProduct(To.GetSafeNormal(), Fwd) < CosCone)
		{
			continue;
		}
		FHitResult Block;
		FCollisionQueryParams Q(SCENE_QUERY_STAT(AegisMelee), false, this);
		Q.AddIgnoredActor(E);
		if (GetWorld()->LineTraceSingleByChannel(Block, Eye, Closest, ECC_Visibility, Q))
		{
			continue;
		}
		Found.Add({ Dist, E });
	}
	Found.Sort([](const TPair<float, AAegisEnemyBase*>& A, const TPair<float, AAegisEnemyBase*>& B) { return A.Key < B.Key; });

	int32 Hit = 0;
	for (const TPair<float, AAegisEnemyBase*>& P : Found)
	{
		if (Hit >= T->MaxTargets)
		{
			break;
		}
		AAegisEnemyBase* E = P.Value;
		const FVector At = E->GetActorLocation() - Fwd * E->GetSimpleCollisionRadius() * 0.7f + FVector(0.f, 0.f, FMath::Clamp(Eye.Z - 25.f - E->GetActorLocation().Z, -40.f, 45.f));
		const bool bBehind = FVector::DotProduct(E->GetActorForwardVector(), (E->GetActorLocation() - GetActorLocation()).GetSafeNormal2D()) > 0.35f;
		UAegisDamageLibrary::ApplyDamage(this, E, T->Damage * (bBehind ? T->BackMultiplier : 1.f), AegisTags::Damage_Type_Kinetic);
		if (T->Blood > 0.f)
		{
			E->SpawnWoundFX(At, (GetActorRightVector() * 0.8f - Fwd * 0.5f).GetSafeNormal(), T->Blood);
		}
		if (!E->IsDead())
		{
			if (T->StaggerTime > 0.f) { E->ApplyStagger(T->StaggerTime); }
			if (T->Knockback + T->KnockUp > 0.f)
			{
				E->LaunchCharacter(FVector(Fwd.X, Fwd.Y, 0.f).GetSafeNormal() * T->Knockback + FVector::UpVector * T->KnockUp, true, true);
			}
		}
		PlayOne(T->HitSounds, At);
		++Hit;
	}
	if (Hit > 0)
	{
		++MeleeHits;
		StartHitStop(T->HitStop);
		AddCameraShake(T->Shake);
		AddFovPunch(T->FovPunch);
		return;
	}
	// Nothing alive in reach: a wall / prop gets the stock (sound + small shake).
	FHitResult WorldHit;
	FCollisionQueryParams Q(SCENE_QUERY_STAT(AegisMeleeWorld), false, this);
	if (GetWorld()->LineTraceSingleByChannel(WorldHit, Eye, Eye + Fwd * T->Range * 0.7f, ECC_Visibility, Q))
	{
		PlayOne(T->WorldHitSounds, WorldHit.ImpactPoint);
		AddCameraShake(T->Shake * 0.5f);
		AAegisBreakableProp::HitByTrace(WorldHit, T->PropDamage, Fwd);
		if (UPrimitiveComponent* C = WorldHit.GetComponent(); C && C->IsSimulatingPhysics())
		{
			C->AddImpulseAtLocation(Fwd * FMath::Max(T->Knockback, 150.f) * 20.f, WorldHit.ImpactPoint);
		}
	}
}

bool AAegisPlayerCharacter::TryStealthTakedown()
{
	return AbilitySystem && StealthTakedownAbilityClass && !IsActionLocked() && AbilitySystem->TryActivateAbilityByClass(StealthTakedownAbilityClass);
}

AAegisEnemyBase* AAegisPlayerCharacter::GetStealthTakedownTarget() const
{
	return IsActionLocked() ? nullptr : UGA_StealthTakedown::FindTarget(this);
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
	if (HeldInteractable.IsValid() && !IsActionLocked())
	{
		Found = HeldInteractable.Get();
	}
	else if (FirstPersonCamera && CombatTuning && !IsActionLocked())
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
		// Thin things (a mirror seen from the side) are hard to hit with a line: a small sphere helps, but never through a wall.
		if (!Found && CombatTuning->InteractAssistRadius > 0.f
			&& GetWorld()->SweepSingleByChannel(Hit, Start, End, FQuat::Identity, ECC_Visibility, FCollisionShape::MakeSphere(CombatTuning->InteractAssistRadius), Params) && Hit.GetActor())
		{
			const IAegisInteractable* I = Cast<IAegisInteractable>(Hit.GetActor());
			if (I && I->CanInteract(this)) { Found = Hit.GetActor(); }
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
	if (IsActionLocked()) { return; }
	ToggleChrono();
}

void AAegisPlayerCharacter::Input_ChronoReleased()
{
	// GDD §13 hold option: Chrono only runs while Q is held.
	if (UAegisAccessibilityLibrary::Get()->bHoldChrono && Chrono && Chrono->IsChronoActive()) { Chrono->StopChrono(); }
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

void AAegisPlayerCharacter::BeginOverdrive()
{
	if (!AbilitySystem || IsInOverdrive()) { return; }
	AbilitySystem->SetLooseGameplayTagCount(AegisTags::State_Overdrive_Active, 1);
	if (UAegisSubtitleSubsystem* Sub = UAegisSubtitleSubsystem::Get(this))
	{
		const UAegisCombatTuning* T = GetCombatTuning();
		Sub->Push(TEXT("Valkyrie"), T->OverdriveStartText, T->OverdriveTextSeconds);
	}
	UE_LOG(LogAegisGameplay, Log, TEXT("Overdrive begins"));
}

void AAegisPlayerCharacter::EndOverdrive()
{
	if (!AbilitySystem || !IsInOverdrive()) { return; }
	AbilitySystem->SetLooseGameplayTagCount(AegisTags::State_Overdrive_Active, 0);
	OverdriveEndedTime = GetWorld()->GetTimeSeconds();
	if (UAegisSubtitleSubsystem* Sub = UAegisSubtitleSubsystem::Get(this))
	{
		const UAegisCombatTuning* T = GetCombatTuning();
		Sub->Push(TEXT("Valkyrie"), T->OverdriveEndText, T->OverdriveTextSeconds);
	}
	UE_LOG(LogAegisGameplay, Log, TEXT("Overdrive ends"));
}

float AAegisPlayerCharacter::GetOverdriveEndAlpha() const
{
	const double Dt = GetWorld()->GetTimeSeconds() - OverdriveEndedTime;
	return Dt < 2.5 ? FMath::Clamp(1.f - static_cast<float>(Dt) / 2.5f, 0.f, 1.f) : 0.f;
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


bool AAegisPlayerCharacter::SayValkyrie(FName Key)
{
	const UAegisCombatTuning* T = CombatTuning;
	UAegisSubtitleSubsystem* Sub = UAegisSubtitleSubsystem::Get(this);
	const FText* Line = T ? T->ValkyrieLines.Find(Key) : nullptr;
	if (!Sub || !Line || Line->IsEmpty()) { return false; }
	return Sub->SayOnce(TEXT("Valkyrie"), Key, *Line, T->ValkyrieLineSeconds, T->ValkyrieRepeatSeconds);
}

void AAegisPlayerCharacter::HandleChronoGain(float Gained, float NewEnergy)
{
	if (NewEnergy >= 99.9f && NewEnergy - Gained < 99.9f) { SayValkyrie(TEXT("ChronoFull")); }
}

void AAegisPlayerCharacter::BreakTemporarySuppressor()
{
	if (!WeaponInventory) { return; }
	for (int32 i = 0; i < WeaponInventory->GetWeaponCount(); ++i)
	{
		AAegisWeaponBase* W = WeaponInventory->GetWeaponInSlot(i);
		if (W && W->HasRemovableSuppressor()) { W->SetHasSuppressor(false, false); }
	}
	SayValkyrie(TEXT("SuppressorFailed"));
}
