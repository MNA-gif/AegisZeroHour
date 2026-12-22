// GDD §4.9 Stealth · UAegisDetectionComponent (detection meter + alarm states)

#include "Enemies/AegisDetectionComponent.h"
#include "Environment/AegisSandstorm.h"
#include "Data/AegisModStore.h"
#include "Enemies/AegisEnemyBase.h"
#include "Enemies/AegisLightVolume.h"
#include "Enemies/AegisAlarmZone.h"
#include "Data/AegisEnemyData.h"
#include "Data/AegisCombatTuning.h"
#include "Combat/AegisSubtitleSubsystem.h"
#include "GAS/AegisCombatant.h"
#include "AegisCharacterMovementComponent.h"
#include "Components/SpotLightComponent.h"
#include "GameFramework/Character.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "Kismet/GameplayStatics.h"
#include "EngineUtils.h"
#include "Engine/World.h"

UAegisDetectionComponent::UAegisDetectionComponent()
{
	PrimaryComponentTick.bCanEverTick = true;
	PrimaryComponentTick.TickGroup = TG_PrePhysics;
}

AAegisEnemyBase* UAegisDetectionComponent::GetEnemy() const
{
	return Cast<AAegisEnemyBase>(GetOwner());
}

const UAegisDetectionTuning* UAegisDetectionComponent::GetTuning() const
{
	const AAegisEnemyBase* Enemy = GetEnemy();
	const UAegisCombatTuning* Combat = Enemy ? Enemy->GetCombatTuning() : nullptr;
	return (Combat && Combat->DetectionTuning) ? Combat->DetectionTuning.Get() : GetDefault<UAegisDetectionTuning>();
}

void UAegisDetectionComponent::BeginPlay()
{
	Super::BeginPlay();
	AAegisEnemyBase* Enemy = GetEnemy();
	if (!Enemy)
	{
		return;
	}
	Enemy->OnDamaged.AddUniqueDynamic(this, &UAegisDetectionComponent::HandleOwnerDamaged);

	// GDD §4.9 Suspicious "turns its flashlight on" (off until then).
	const UAegisDetectionTuning* T = GetTuning();
	Flashlight = NewObject<USpotLightComponent>(Enemy, TEXT("Flashlight"));
	Flashlight->SetupAttachment(Enemy->GetRootComponent());
	Flashlight->SetRelativeLocationAndRotation(T->FlashlightOffset, FRotator(T->FlashlightPitch, 0.f, 0.f));
	Flashlight->SetIntensityUnits(ELightUnits::Unitless);
	Flashlight->SetIntensity(T->FlashlightIntensity);
	Flashlight->SetLightColor(T->FlashlightColor);
	Flashlight->SetAttenuationRadius(T->FlashlightRange);
	Flashlight->SetOuterConeAngle(T->FlashlightConeDegrees);
	Flashlight->SetInnerConeAngle(T->FlashlightConeDegrees * 0.6f);
	Flashlight->SetCastShadows(false);
	Flashlight->SetVisibility(false);
	Flashlight->RegisterComponent();

	if (AAegisAlarmZone* Found = AAegisAlarmZone::FindZoneAt(this, Enemy->GetActorLocation()))
	{
		Found->Register(this);
	}
	AlarmClock = LocalTime;
}

void UAegisDetectionComponent::EndPlay(const EEndPlayReason::Type Reason)
{
	if (AAegisAlarmZone* MyZone = Zone.Get())
	{
		MyZone->Unregister(this);
	}
	Super::EndPlay(Reason);
}

EAegisDetectionStage UAegisDetectionComponent::GetStage() const
{
	if (bDetected)
	{
		return EAegisDetectionStage::Detected;
	}
	if (Meter <= 0.f)
	{
		return EAegisDetectionStage::None;
	}
	return Meter >= GetTuning()->SuspiciousThreshold ? EAegisDetectionStage::Suspicious : EAegisDetectionStage::Noticing;
}

bool UAegisDetectionComponent::ShouldShowMeter() const
{
	const AAegisEnemyBase* Enemy = GetEnemy();
	if (!Enemy || Enemy->IsDead())
	{
		return false;
	}
	if (bDetected)
	{
		return bShowDetected && LocalTime - DetectedTime <= GetTuning()->DetectedShowTime;
	}
	return Meter > 0.f;
}

bool UAegisDetectionComponent::IsFlashlightOn() const
{
	return Flashlight && Flashlight->IsVisible();
}

void UAegisDetectionComponent::MarkDetected(AActor* Actor)
{
	if (!bDetected)
	{
		bDetected = true;
		bShowDetected = false;
		Meter = 1.f;
		DetectedActor = Actor;
		DetectedTime = LocalTime;
	}
	if (Actor)
	{
		LastStimulusLocation = Actor->GetActorLocation();
	}
	SetAlarmState(EAegisAlarmState::Combat);
	NoteContact();
}

void UAegisDetectionComponent::JoinCombat(AActor* Target)
{
	if (const AAegisEnemyBase* Enemy = GetEnemy(); Enemy && !Enemy->IsDead())
	{
		MarkDetected(Target);
	}
}

void UAegisDetectionComponent::ResetDetection()
{
	Meter = 0.f;
	bDetected = false;
	bShowDetected = false;
	DetectedActor.Reset();
	LastStimulusTime = -1000.0;
	NoisesHeard = 0;
	CorpsesSeen.Reset();
	SetAlarmState(EAegisAlarmState::Hidden);
	AlarmClock = LocalTime;
}

void UAegisDetectionComponent::ForceAlarmState(EAegisAlarmState NewState)
{
	if (NewState == EAegisAlarmState::Combat)
	{
		MarkDetected(UGameplayStatics::GetPlayerPawn(this, 0));
		return;
	}
	if (NewState == EAegisAlarmState::Search)
	{
		SearchCenter = LastStimulusLocation.IsZero() && GetOwner() ? GetOwner()->GetActorLocation() : LastStimulusLocation;
	}
	SetAlarmState(NewState);
}

void UAegisDetectionComponent::NoteContact(bool bShareWithZone)
{
	if (AlarmState != EAegisAlarmState::Combat)
	{
		return;
	}
	AlarmClock = LocalTime;
	if (bShareWithZone && Zone.IsValid())
	{
		Zone->ShareContact(this);
	}
}

float UAegisDetectionComponent::GetAlarmTimeLeft() const
{
	const UAegisDetectionTuning* T = GetTuning();
	switch (AlarmState)
	{
	case EAegisAlarmState::Suspicious: return FMath::Max(0.f, T->SuspiciousTimeout - float(LocalTime - FMath::Max(AlarmClock, LastStimulusTime)));
	case EAegisAlarmState::Search: return FMath::Max(0.f, T->SearchTimeout - float(LocalTime - AlarmClock));
	case EAegisAlarmState::Combat: return FMath::Max(0.f, T->CombatNoContactTimeout - float(LocalTime - AlarmClock));
	default: return 0.f;
	}
}

void UAegisDetectionComponent::SetAlarmState(EAegisAlarmState NewState)
{
	if (NewState == AlarmState)
	{
		if (NewState == EAegisAlarmState::Search)
		{
			AlarmClock = LocalTime;   // a new corpse starts the 60 s again
		}
		return;
	}
	const EAegisAlarmState Old = AlarmState;
	AlarmState = NewState;
	AlarmClock = LocalTime;
	if (NewState == EAegisAlarmState::Combat)
	{
		if (const AAegisEnemyBase* Me = Cast<AAegisEnemyBase>(GetOwner())) { UAegisSubtitleSubsystem::CaptionSound(Me, Me->GetCombatTuning(), TEXT("Alarm")); }
	}
	if (Old == EAegisAlarmState::Combat)
	{
		// Contact lost: the meter starts again from empty (the player can be detected again).
		bDetected = false;
		bShowDetected = false;
		Meter = 0.f;
		DetectedActor.Reset();
	}

	AAegisEnemyBase* Enemy = GetEnemy();
	if (const UAegisEnemyData* Data = Enemy ? Enemy->GetEnemyData() : nullptr)
	{
		Enemy->GetCharacterMovement()->MaxWalkSpeed = NewState == EAegisAlarmState::Combat ? Data->RunSpeed : Data->WalkSpeed;
	}
	UpdateFlashlight();
	OnAlarmStateChanged.Broadcast(Old, NewState);

	if (NewState == EAegisAlarmState::Combat && Zone.IsValid())
	{
		Zone->RaiseCombat(this, DetectedActor.Get());
	}
}

void UAegisDetectionComponent::UpdateFlashlight()
{
	if (!Flashlight)
	{
		return;
	}
	const AAegisEnemyBase* Enemy = GetEnemy();
	const bool bOn = Enemy && !Enemy->IsDead() && (AlarmState == EAegisAlarmState::Suspicious || AlarmState == EAegisAlarmState::Search);
	if (Flashlight->IsVisible() != bOn)
	{
		Flashlight->SetVisibility(bOn);
	}
}

void UAegisDetectionComponent::AddMeter(float Amount, AActor* Source)
{
	if (bDetected || Amount <= 0.f)
	{
		return;
	}
	Meter = FMath::Min(1.f, Meter + Amount);
	if (Meter >= 1.f)
	{
		bDetected = true;
		bShowDetected = true;
		DetectedActor = Source;
		DetectedTime = LocalTime;
		OnDetected.Broadcast(Source);
		SetAlarmState(EAegisAlarmState::Combat);
		NoteContact();
	}
}

float UAegisDetectionComponent::GetStanceMultiplier(const APawn* Player) const
{
	const UAegisDetectionTuning* T = GetTuning();
	const UAegisCharacterMovementComponent* Move = Player->FindComponentByClass<UAegisCharacterMovementComponent>();
	if (Move && (Move->IsSliding() || Move->IsDashing()))
	{
		return T->SlideDashMultiplier;
	}
	const ACharacter* Character = Cast<ACharacter>(Player);
	if (Character && Character->bIsCrouched)
	{
		return T->CrouchMultiplier;
	}
	return T->RunMultiplier;
}

bool UAegisDetectionComponent::CanSeePoint(const FVector& Point, float Range, const AActor* IgnoreActor) const
{
	const AAegisEnemyBase* Enemy = GetEnemy();
	const UAegisEnemyData* Data = Enemy ? Enemy->GetEnemyData() : nullptr;
	if (!Data)
	{
		return false;
	}
	FVector Eye;
	FRotator EyeRotation;
	Enemy->GetActorEyesViewPoint(Eye, EyeRotation);
	const FVector ToTarget = Point - Eye;
	if (ToTarget.Size() > Range)
	{
		return false;
	}
	// The cone is measured on the ground plane from the body's facing (GDD §4.9: 70 degrees).
	const FVector Forward = Enemy->GetActorForwardVector().GetSafeNormal2D();
	const FVector Flat = ToTarget.GetSafeNormal2D();
	if (!Flat.IsNearlyZero() && FVector::DotProduct(Forward, Flat) < FMath::Cos(FMath::DegreesToRadians(Data->SightConeDegrees * 0.5f)))
	{
		return false;
	}
	FCollisionQueryParams Params(SCENE_QUERY_STAT(AegisDetectionSight), false, Enemy);
	Params.AddIgnoredActor(IgnoreActor);
	for (TActorIterator<AAegisEnemyBase> It(GetWorld()); It; ++It)
	{
		Params.AddIgnoredActor(*It);
	}
	FHitResult Block;
	return !GetWorld()->LineTraceSingleByChannel(Block, Eye, Point, ECC_Visibility, Params);
}

bool UAegisDetectionComponent::CheckSight(const APawn* Player, float& OutDistance) const
{
	FVector Eye;
	FRotator EyeRotation;
	GetOwner()->GetActorEyesViewPoint(Eye, EyeRotation);
	OutDistance = FVector::Dist(Eye, Player->GetActorLocation());
	return CanSeePoint(Player->GetActorLocation(), SightRadiusNow, Player);
}

void UAegisDetectionComponent::LookForCorpses()
{
	// GDD §4.9: a seen corpse sends the enemy straight to Search.
	if (AlarmState == EAegisAlarmState::Combat)
	{
		return;
	}
	const AAegisEnemyBase* Self = GetEnemy();
	const UAegisDetectionTuning* T = GetTuning();
	for (TActorIterator<AAegisEnemyBase> It(GetWorld()); It; ++It)
	{
		AAegisEnemyBase* Body = *It;
		if (Body == Self || !Body->IsDead() || CorpsesSeen.Contains(Body))
		{
			continue;
		}
		const float Light = AAegisLightVolume::GetLightLevelAt(this, Body->GetActorLocation(), T->DefaultLightLevel);
		const float Range = FMath::Lerp(FMath::Min(T->DarkSightRadius, Self->GetEnemyData()->SightRadius), Self->GetEnemyData()->SightRadius, Light);
		if (CanSeePoint(Body->GetActorLocation(), Range, Body))
		{
			CorpsesSeen.Add(Body);
			SearchCenter = Body->GetActorLocation();
			LastStimulusLocation = SearchCenter;
			SetAlarmState(EAegisAlarmState::Search);
		}
	}
}

void UAegisDetectionComponent::UpdateAlarm()
{
	const UAegisDetectionTuning* T = GetTuning();
	switch (AlarmState)
	{
	case EAegisAlarmState::Hidden:
		if (LastStimulusTime > AlarmClock)
		{
			SetAlarmState(EAegisAlarmState::Suspicious);
		}
		break;
	case EAegisAlarmState::Suspicious:
		if (LocalTime - FMath::Max(AlarmClock, LastStimulusTime) > T->SuspiciousTimeout)
		{
			SetAlarmState(EAegisAlarmState::Hidden);
		}
		break;
	case EAegisAlarmState::Search:
		if (LocalTime - AlarmClock > T->SearchTimeout)
		{
			SetAlarmState(EAegisAlarmState::Suspicious);
		}
		break;
	case EAegisAlarmState::Combat:
		if (LocalTime - AlarmClock > T->CombatNoContactTimeout)
		{
			SearchCenter = LastStimulusLocation;   // where the player was last seen
			SetAlarmState(EAegisAlarmState::Search);
		}
		break;
	}
}

void UAegisDetectionComponent::TickComponent(float DeltaTime, ELevelTick TickType, FActorComponentTickFunction* ThisTickFunction)
{
	Super::TickComponent(DeltaTime, TickType, ThisTickFunction);
	LocalTime += DeltaTime;

	const AAegisEnemyBase* Enemy = GetEnemy();
	const UAegisEnemyData* Data = Enemy ? Enemy->GetEnemyData() : nullptr;
	APawn* Player = UGameplayStatics::GetPlayerPawn(this, 0);
	bSeesPlayer = false;
	if (Enemy && (Enemy->IsDead() || Enemy->IsBeingExecuted()))
	{
		UpdateFlashlight();
		return;
	}
	if (!Data || !Player || DeltaTime <= 0.f)
	{
		return;
	}
	const UAegisDetectionTuning* T = GetTuning();
	LightLevelNow = AAegisLightVolume::GetLightLevelAt(this, Player->GetActorLocation(), T->DefaultLightLevel);
	SightRadiusNow = FMath::Lerp(FMath::Min(T->DarkSightRadius, Data->SightRadius), Data->SightRadius, LightLevelNow);
	SightRadiusNow = FMath::Min(SightRadiusNow, AAegisSandstorm::GetSightLimit(GetWorld(), GetOwner()->GetActorLocation()));   // GDD 7.3
	StanceMultiplierNow = GetStanceMultiplier(Player);

	float Distance = 0.f;
	bSeesPlayer = CheckSight(Player, Distance);
	if (bDetected)
	{
		if (bSeesPlayer)
		{
			LastStimulusLocation = Player->GetActorLocation();
			NoteContact();
		}
	}
	else if (bSeesPlayer)
	{
		LastStimulusTime = LocalTime;
		LastStimulusLocation = Player->GetActorLocation();
		const float Far = FMath::Max(SightRadiusNow - T->NearDistance, 1.f);
		const float Alpha = FMath::Clamp((Distance - T->NearDistance) / Far, 0.f, 1.f);
		const float FillTime = FMath::Lerp(T->FillTimeNear, T->FillTimeFar, Alpha);
		const float Light = FMath::Lerp(T->DarkFillMultiplier, 1.f, LightLevelNow);
		AddMeter(DeltaTime / FillTime * StanceMultiplierNow * Light, Player);
	}
	else if (LocalTime - LastStimulusTime > T->DrainDelay)
	{
		Meter = FMath::Max(0.f, Meter - T->DrainPerSecond * DeltaTime);
	}

	LookForCorpses();
	UpdateAlarm();
}

void UAegisDetectionComponent::WitnessTakedown(FVector Location, AActor* Victim)
{
	const AAegisEnemyBase* Enemy = GetEnemy();
	if (!Enemy || Enemy->IsDead() || AlarmState == EAegisAlarmState::Combat || !CanSeePoint(Location, SightRadiusNow, Victim))
	{
		return;
	}
	++TakedownsWitnessed;
	if (Victim)
	{
		CorpsesSeen.Add(Victim);   // GDD: a witness becomes Suspicious, not Search
	}
	LastStimulusTime = LocalTime;
	LastStimulusLocation = Location;
	if (AlarmState == EAegisAlarmState::Hidden)
	{
		SetAlarmState(EAegisAlarmState::Suspicious);
	}
}

bool UAegisDetectionComponent::Investigate(FVector Location)
{
	const AAegisEnemyBase* Enemy = GetEnemy();
	if (!Enemy || Enemy->IsDead() || AlarmState == EAegisAlarmState::Combat)
	{
		return false;
	}
	LastStimulusTime = LocalTime;
	LastStimulusLocation = Location;
	if (AlarmState == EAegisAlarmState::Hidden)
	{
		SetAlarmState(EAegisAlarmState::Suspicious);
	}
	return true;
}

void UAegisDetectionComponent::HandleOwnerDamaged(const FAegisDamageResult& Result)
{
	const APawn* Attacker = Cast<APawn>(Result.Instigator);
	if (!Result.bKilled && Attacker && Attacker->IsPlayerControlled())
	{
		LastStimulusLocation = Attacker->GetActorLocation();
		NoteContact();
	}
}

void UAegisDetectionComponent::HearNoise(FVector Location, EAegisNoiseType Type, AActor* NoiseInstigator)
{
	const AAegisEnemyBase* Enemy = GetEnemy();
	if (!Enemy || Enemy->IsDead())
	{
		return;
	}
	const UAegisDetectionTuning* T = GetTuning();
	float NoiseScale = 1.f;
	const APawn* NoisePawn = Cast<APawn>(NoiseInstigator);
	if (NoisePawn && NoisePawn->IsPlayerControlled() && (Type == EAegisNoiseType::Dash || Type == EAegisNoiseType::GroundSlam))
	{
		NoiseScale = UAegisModSubsystem::GetArmorStatsFor(this).MovementNoiseMultiplier;   // Silent Servos
	}
	if (FVector::Dist(Location, Enemy->GetActorLocation()) > T->GetNoiseRadius(Type) * NoiseScale)
	{
		return;
	}
	++NoisesHeard;
	LastStimulusTime = LocalTime;
	LastStimulusLocation = Location;
	if (AlarmState == EAegisAlarmState::Search)
	{
		SearchCenter = Location;
	}
	OnNoiseHeard.Broadcast(Location, Type);
	AddMeter(T->NoiseGain, NoiseInstigator);
}

void UAegisDetectionComponent::ReportNoise(const UObject* WorldContext, FVector Location, EAegisNoiseType Type, AActor* NoiseInstigator)
{
	const UWorld* World = WorldContext ? WorldContext->GetWorld() : nullptr;
	if (!World)
	{
		return;
	}
	for (TActorIterator<AAegisEnemyBase> It(World); It; ++It)
	{
		if (UAegisDetectionComponent* Detection = It->GetDetection())
		{
			Detection->HearNoise(Location, Type, NoiseInstigator);
		}
	}
}

void UAegisDetectionComponent::SetZone(AAegisAlarmZone* InZone)
{
	Zone = InZone;
}
