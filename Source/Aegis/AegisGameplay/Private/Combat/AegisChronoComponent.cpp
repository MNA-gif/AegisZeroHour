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
}

void UAegisChronoComponent::EndPlay(const EEndPlayReason::Type EndPlayReason)
{
	if (bActive)
	{
		ApplyTimeDilation(false);
		bActive = false;
	}
	SetSoundMix(false);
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
	UE_LOG(LogAegisGameplay, Log, TEXT("Chrono-Reflex OFF (bar %.1f%% kept)"), GetEnergy());
	OnChronoEnded.Broadcast();
}

void UAegisChronoComponent::ApplyTimeDilation(bool bOn)
{
	const UAegisCombatTuning* Tuning = GetTuning();
	const float Scale = (bOn && Tuning) ? Tuning->ChronoWorldTimeScale : 1.f;
	UGameplayStatics::SetGlobalTimeDilation(this, Scale);

	// The player and what it owns (weapons) run at real time.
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
	else if (CooldownRemaining > 0.f)
	{
		CooldownRemaining = FMath::Max(0.f, CooldownRemaining - RealDelta);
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
	if (LookAlpha == Target)
	{
		return;
	}
	const float Step = Tuning->ChronoLookBlendTime > 0.f ? RealDelta / Tuning->ChronoLookBlendTime : 1.f;
	LookAlpha = FMath::Clamp(LookAlpha + (Target > LookAlpha ? Step : -Step), 0.f, 1.f);

	// GDD §4.5: saturation -30 %, ice-blue chromatic aberration at the screen edges.
	FPostProcessSettings& PP = Cam->PostProcessSettings;
	const bool bOn = LookAlpha > 0.f;
	PP.bOverride_ColorSaturation = bOn;
	PP.bOverride_ColorGain = bOn;
	PP.bOverride_SceneFringeIntensity = bOn;
	const float Sat = FMath::Lerp(1.f, Tuning->ChronoSaturation, LookAlpha);
	PP.ColorSaturation = FVector4(Sat, Sat, Sat, 1.f);
	const FLinearColor Gain = FMath::Lerp(FLinearColor::White, Tuning->ChronoTint, LookAlpha);
	PP.ColorGain = FVector4(Gain.R, Gain.G, Gain.B, 1.f);
	PP.SceneFringeIntensity = Tuning->ChronoFringeIntensity * LookAlpha * UAegisAccessibilityLibrary::Get()->ChromaticScale;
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
