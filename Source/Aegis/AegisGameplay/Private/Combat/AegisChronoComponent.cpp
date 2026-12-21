// GDD §4.5 Chrono-Reflex

#include "Combat/AegisChronoComponent.h"
#include "Data/AegisAccessibilitySettings.h"
#include "Data/AegisModStore.h"
#include "Combat/AegisCombatEventsSubsystem.h"
#include "AegisPlayerCharacter.h"
#include "AegisGameplay.h"
#include "AegisGameplayTags.h"
#include "Data/AegisCombatTuning.h"
#include "GAS/AegisAttributeSet_Combat.h"
#include "AbilitySystemComponent.h"
#include "AbilitySystemGlobals.h"
#include "Camera/CameraComponent.h"
#include "Engine/World.h"
#include "GameFramework/WorldSettings.h"
#include "Kismet/GameplayStatics.h"
#include "Sound/SoundMix.h"
#include "Components/AudioComponent.h"
#include "Materials/MaterialInstanceDynamic.h"

bool UAegisChronoComponent::bInfiniteEnergy = false;

UAegisChronoComponent::UAegisChronoComponent()
{
	PrimaryComponentTick.bCanEverTick = true;
	PrimaryComponentTick.TickGroup = TG_PrePhysics;
}

const UAegisCombatTuning* UAegisChronoComponent::GetTuning() const
{
	const AAegisPlayerCharacter* Player = Cast<AAegisPlayerCharacter>(GetOwner());
	return Player ? Player->GetCombatTuning() : nullptr;
}

UAbilitySystemComponent* UAegisChronoComponent::GetASC() const
{
	return UAbilitySystemGlobals::GetAbilitySystemComponentFromActor(GetOwner());
}

void UAegisChronoComponent::BeginPlay()
{
	Super::BeginPlay();

	Camera = GetOwner()->FindComponentByClass<UCameraComponent>();

	if (UAegisCombatEventsSubsystem* Events = GetWorld()->GetSubsystem<UAegisCombatEventsSubsystem>())
	{
		Events->OnEnemyKilled.AddDynamic(this, &UAegisChronoComponent::HandleEnemyKilled);
	}
	if (AAegisPlayerCharacter* Player = Cast<AAegisPlayerCharacter>(GetOwner()))
	{
		Player->OnSlideKick.AddDynamic(this, &UAegisChronoComponent::HandleSlideKick);
	}
	if (!GetTuning())
	{
		UE_LOG(LogAegisGameplay, Warning, TEXT("%s: no CombatTuning, Chrono-Reflex is off."), *GetNameSafe(GetOwner()));
	}
	else if (UCameraComponent* Cam = Camera.Get(); Cam && GetTuning()->ChronoPulseMaterial)
	{
		// The shock ring material stays in the camera's blendables at weight 0 until Chrono starts.
		PulseMID = UMaterialInstanceDynamic::Create(GetTuning()->ChronoPulseMaterial, this);
		Cam->PostProcessSettings.WeightedBlendables.Array.Add(FWeightedBlendable(0.f, PulseMID));
	}
}

bool UAegisChronoComponent::IsHeartbeatPlaying() const
{
	return Heartbeat && Heartbeat->IsPlaying();
}

void UAegisChronoComponent::EndPlay(const EEndPlayReason::Type EndPlayReason)
{
	if (bActive)
	{
		ApplyTimeDilation(false);
		bActive = false;
	}
	SetSoundMix(false);
	if (Heartbeat)
	{
		Heartbeat->Stop();
	}
	Super::EndPlay(EndPlayReason);
}

float UAegisChronoComponent::GetEnergy() const
{
	const UAbilitySystemComponent* ASC = GetASC();
	return ASC ? ASC->GetNumericAttribute(UAegisAttributeSet_Combat::GetChronoEnergyAttribute()) : 0.f;
}

void UAegisChronoComponent::SetEnergy(float Percent)
{
	if (UAbilitySystemComponent* ASC = GetASC())
	{
		ASC->SetNumericAttributeBase(UAegisAttributeSet_Combat::GetChronoEnergyAttribute(), FMath::Clamp(Percent, 0.f, 100.f));
	}
}

void UAegisChronoComponent::GainEnergy(float Percent)
{
	const UAegisCombatTuning* Tuning = GetTuning();
	const UAbilitySystemComponent* ASC = GetASC();
	if (!Tuning || !ASC || Percent <= 0.f)
	{
		return;
	}

	// GDD §4.6: Overdrive fills the bar twice as fast.
	const float Gain = Percent * (1.f + UAegisModSubsystem::GetArmorStatsFor(this).ChronoGainBonus) * (ASC->HasMatchingGameplayTag(AegisTags::State_Overdrive_Active) ? Tuning->ChronoGainMultiplierOverdrive : 1.f);
	SetEnergy(GetEnergy() + Gain);
	UE_LOG(LogAegisGameplay, Verbose, TEXT("Chrono +%.1f%% -> %.1f%%"), Gain, GetEnergy());
	OnEnergyGained.Broadcast(Gain, GetEnergy());
}

bool UAegisChronoComponent::CanStartChrono() const
{
	const UAegisCombatTuning* Tuning = GetTuning();
	return Tuning && !bActive && CooldownRemaining <= 0.f && GetEnergy() >= Tuning->ChronoMinActivatePercent;
}

bool UAegisChronoComponent::StartChrono()
{
	if (!CanStartChrono())
	{
		return false;
	}

	bActive = true;
	ApplyTimeDilation(true);
	SetSoundMix(true);
	if (UAbilitySystemComponent* ASC = GetASC())
	{
		ASC->SetLooseGameplayTagCount(AegisTags::State_Chrono_Active, 1);
	}
	// GDD §4.5: "vuuum" in, heartbeat under everything while it runs.
	PulseTime = 0.f;
	if (const UAegisCombatTuning* Tuning = GetTuning())
	{
		if (Tuning->ChronoEnterSound)
		{
			UGameplayStatics::PlaySound2D(this, Tuning->ChronoEnterSound);
		}
		if (Tuning->ChronoHeartbeatSound)
		{
			if (!Heartbeat)
			{
				Heartbeat = UGameplayStatics::CreateSound2D(this, Tuning->ChronoHeartbeatSound, 1.f, 1.f, 0.f, nullptr, /*bPersistAcrossLevelTransition*/ false, /*bAutoDestroy*/ false);
			}
			if (Heartbeat)
			{
				Heartbeat->FadeIn(0.3f);
			}
		}
	}
	UE_LOG(LogAegisGameplay, Log, TEXT("Chrono-Reflex ON (bar %.1f%%)"), GetEnergy());
	OnChronoStarted.Broadcast();
	return true;
}

void UAegisChronoComponent::StopChrono()
{
	if (!bActive)
	{
		return;
	}

	bActive = false;
	ApplyTimeDilation(false);
	SetSoundMix(false);
	if (UAbilitySystemComponent* ASC = GetASC())
	{
		ASC->SetLooseGameplayTagCount(AegisTags::State_Chrono_Active, 0);
	}
	const UAegisCombatTuning* Tuning = GetTuning();
	CooldownRemaining = Tuning ? Tuning->ChronoCooldown : 0.f;
	SinceEnd = 0.f;
	ExitFlashTime = 0.f;
	if (Tuning && Tuning->ChronoExitSound)
	{
		UGameplayStatics::PlaySound2D(this, Tuning->ChronoExitSound);
	}
	if (Heartbeat)
	{
		Heartbeat->FadeOut(0.4f, 0.f);
	}
	UE_LOG(LogAegisGameplay, Log, TEXT("Chrono-Reflex OFF (bar %.1f%% kept)"), GetEnergy());
	OnChronoEnded.Broadcast();
}

void UAegisChronoComponent::ApplyTimeDilation(bool bOn)
{
	const UAegisCombatTuning* Tuning = GetTuning();
	const float Scale = (bOn && Tuning) ? Tuning->ChronoWorldTimeScale : 1.f;
	UAegisAccessibilityLibrary::SetWorldTimeScale(this, Scale);   // game speed x Chrono, back to game speed when off

	// The player and what it owns (weapons) run at game speed.
	AActor* Owner = GetOwner();
	const float Compensation = 1.f / Scale;
	Owner->CustomTimeDilation = Compensation;
	for (AActor* Child : Owner->Children)
	{
		if (Child)
		{
			Child->CustomTimeDilation = Compensation;
		}
	}
}

void UAegisChronoComponent::SetSoundMix(bool bOn)
{
	const UAegisCombatTuning* Tuning = GetTuning();
	USoundMix* Mix = Tuning ? Tuning->ChronoSoundMix.Get() : nullptr;
	if (!Mix || bOn == bMixPushed)
	{
		return;
	}
	if (bOn)
	{
		UGameplayStatics::PushSoundMixModifier(this, Mix);
	}
	else
	{
		UGameplayStatics::PopSoundMixModifier(this, Mix);
	}
	bMixPushed = bOn;
}

void UAegisChronoComponent::TickComponent(float DeltaTime, ELevelTick TickType, FActorComponentTickFunction* ThisTickFunction)
{
	Super::TickComponent(DeltaTime, TickType, ThisTickFunction);

	// Real seconds, whatever the world and owner dilation are.
	const float RealDelta = GetWorld()->DeltaRealTimeSeconds;
	const UAegisCombatTuning* Tuning = GetTuning();

	if (bInfiniteEnergy && GetEnergy() < 100.f)
	{
		SetEnergy(100.f);
	}

	if (bActive && Tuning)
	{
		if (!bInfiniteEnergy)
		{
			SetEnergy(GetEnergy() - RealDelta * 100.f / (Tuning->ChronoFullBarDuration + UAegisModSubsystem::GetArmorStatsFor(this).ChronoDurationBonus));
		}
		// New weapons picked up during Chrono also run at real time.
		ApplyTimeDilation(true);

		if (GetEnergy() <= 0.f)
		{
			StopChrono();
		}
	}
	else
	{
		if (CooldownRemaining > 0.f)
		{
			CooldownRemaining = FMath::Max(0.f, CooldownRemaining - RealDelta);
		}
		// Slow passive refill after a short wait (kills fill it much faster).
		SinceEnd += RealDelta;
		if (Tuning && SinceEnd >= Tuning->ChronoRegenDelay && Tuning->ChronoRegenPerSecond > 0.f && GetEnergy() < 100.f)
		{
			SetEnergy(GetEnergy() + Tuning->ChronoRegenPerSecond * RealDelta);
		}
	}

	UpdateLook(RealDelta);
}

void UAegisChronoComponent::UpdateLook(float RealDelta)
{
	const UAegisCombatTuning* Tuning = GetTuning();
	UCameraComponent* Cam = Camera.Get();
	if (!Tuning || !Cam)
	{
		return;
	}

	const float Target = bActive ? 1.f : 0.f;
	const float Step = Tuning->ChronoLookBlendTime > 0.f ? RealDelta / Tuning->ChronoLookBlendTime : 1.f;
	// Stops at the target: stepping -Step at 1.0 made the look flicker between 1 and 0.89 every frame (Nebil 16.12.2026).
	LookAlpha = LookAlpha < Target ? FMath::Min(Target, LookAlpha + Step) : FMath::Max(Target, LookAlpha - Step);
	PulseTime = FMath::Min(1.f, PulseTime + RealDelta / Tuning->ChronoPulseTime);
	ExitFlashTime = FMath::Min(1.f, ExitFlashTime + RealDelta / Tuning->ChronoExitFlashTime);
	const bool bPulse = PulseTime < 1.f;
	const bool bFlash = ExitFlashTime < 1.f;
	if (LookAlpha <= 0.f && !bPulse && !bFlash && FovOffset == 0.f && !Cam->PostProcessSettings.bOverride_ColorSaturation)
	{
		return;
	}

	// Entry punch: the view snaps in and eases back out while the ring runs over the screen.
	const float PulseEnv = bPulse ? FMath::Sin(PI * FMath::Pow(PulseTime, 0.6f)) : 0.f;
	FovOffset = Tuning->ChronoPulseFov * PulseEnv;
	const float Chromatic = UAegisAccessibilityLibrary::Get()->ChromaticScale;
	// Exit: short white-blue visor flash (GDD §4.5).
	const float Flash = bFlash ? Tuning->ChronoExitFlash * (1.f - ExitFlashTime) * (1.f - ExitFlashTime) : 0.f;

	// GDD §4.5: saturation -30 %, ice-blue chromatic aberration at the screen edges; plus vignette, motion blur, grain, bloom.
	FPostProcessSettings& PP = Cam->PostProcessSettings;
	const bool bOn = LookAlpha > 0.f || bPulse || bFlash;
	PP.bOverride_ColorSaturation = bOn;
	PP.bOverride_ColorGain = bOn;
	PP.bOverride_ColorContrast = bOn;
	PP.bOverride_SceneFringeIntensity = bOn;
	PP.bOverride_VignetteIntensity = bOn;
	PP.bOverride_MotionBlurAmount = bOn;
	PP.bOverride_FilmGrainIntensity = bOn;
	PP.bOverride_BloomIntensity = bOn;
	const float Sat = FMath::Lerp(1.f, Tuning->ChronoSaturation, LookAlpha);
	PP.ColorSaturation = FVector4(Sat, Sat, Sat, 1.f);
	const FLinearColor Gain = FMath::Lerp(FLinearColor::White, Tuning->ChronoTint, LookAlpha) + FLinearColor(0.8f, 0.9f, 1.f) * Flash;
	PP.ColorGain = FVector4(Gain.R, Gain.G, Gain.B, 1.f);
	const float Contrast = FMath::Lerp(1.f, Tuning->ChronoContrast, LookAlpha);
	PP.ColorContrast = FVector4(Contrast, Contrast, Contrast, 1.f);
	PP.SceneFringeIntensity = (Tuning->ChronoFringeIntensity * LookAlpha + Tuning->ChronoPulseFringe * PulseEnv) * Chromatic;
	PP.VignetteIntensity = FMath::Lerp(0.4f, Tuning->ChronoVignette, LookAlpha);
	PP.MotionBlurAmount = FMath::Lerp(0.5f, Tuning->ChronoMotionBlur, LookAlpha);
	PP.FilmGrainIntensity = Tuning->ChronoGrain * LookAlpha;
	PP.BloomIntensity = FMath::Lerp(0.675f, Tuning->ChronoBloom, LookAlpha);
	if (!bOn)
	{
		FovOffset = 0.f;
	}
	if (PulseMID && PP.WeightedBlendables.Array.Num() > 0)
	{
		PulseMID->SetScalarParameterValue(TEXT("Pulse"), PulseTime);
		PulseMID->SetScalarParameterValue(TEXT("Strength"), Tuning->ChronoPulseStrength * Chromatic);
		for (FWeightedBlendable& B : PP.WeightedBlendables.Array)
		{
			if (B.Object == PulseMID)
			{
				B.Weight = bPulse ? 1.f : 0.f;
			}
		}
	}
}

void UAegisChronoComponent::HandleEnemyKilled(AAegisEnemyBase* Enemy, AActor* Killer, EAegisKillType KillType, bool bHeadshot)
{
	const UAegisCombatTuning* Tuning = GetTuning();
	if (!Tuning || Killer != GetOwner())
	{
		return;
	}

	switch (KillType)
	{
	case EAegisKillType::GloryKill:       GainEnergy(Tuning->ChronoGainGloryKill); break;
	case EAegisKillType::StealthTakedown: GainEnergy(Tuning->ChronoGainStealthTakedown); break;
	default:                              GainEnergy(bHeadshot ? Tuning->ChronoGainHeadshotKill : Tuning->ChronoGainKill); break;
	}
}

void UAegisChronoComponent::HandleSlideKick(AAegisEnemyBase* Enemy)
{
	// GDD §4.5: a slide kick that staggers the enemy.
	const UAegisCombatTuning* Tuning = GetTuning();
	if (Tuning && Enemy && !Enemy->IsDead())
	{
		GainEnergy(Tuning->ChronoGainSlideKick);
	}
}
