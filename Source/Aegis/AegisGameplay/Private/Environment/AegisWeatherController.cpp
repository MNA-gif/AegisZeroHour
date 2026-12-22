// GDD §7.1 Chapter 1 atmosphere [ZORUNLU] · Weather controller: rain, wetness, lightning every 20-40 s.

#include "Environment/AegisWeatherController.h"

#include "Data/AegisAirTuning.h"
#include "Data/AegisWeatherTuning.h"
#include "Environment/AegisAirComponent.h"
#include "Components/DirectionalLightComponent.h"
#include "EngineUtils.h"
#include "Kismet/KismetMaterialLibrary.h"
#include "Kismet/GameplayStatics.h"
#include "Camera/PlayerCameraManager.h"
#include "Materials/MaterialParameterCollection.h"
#include "NiagaraComponent.h"
#include "NiagaraSystem.h"

static const TCHAR* GAegisDefaultWeatherTuning = TEXT("/Game/Aegis/Data/DA_WeatherTuning.DA_WeatherTuning");

AAegisWeatherController::AAegisWeatherController()
{
	PrimaryActorTick.bCanEverTick = true;

	RootComponent = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));

	Rain = CreateDefaultSubobject<UNiagaraComponent>(TEXT("Rain"));
	Rain->SetupAttachment(RootComponent);
	Rain->SetAutoActivate(false);

	Air = CreateDefaultSubobject<UAegisAirComponent>(TEXT("Air"));
	Air->SetupAttachment(RootComponent);

	FlashLight = CreateDefaultSubobject<UDirectionalLightComponent>(TEXT("FlashLight"));
	FlashLight->SetupAttachment(RootComponent);
	FlashLight->SetMobility(EComponentMobility::Movable);
	FlashLight->SetRelativeRotation(FRotator(-55.f, 35.f, 0.f));
	FlashLight->SetIntensity(0.f);
	FlashLight->SetCastShadows(true);
	FlashLight->SetVisibility(false);
	// The flash must not steal the sun / atmosphere slot of the level's main directional light.
	FlashLight->SetAtmosphereSunLight(false);
}

void AAegisWeatherController::BeginPlay()
{
	Super::BeginPlay();

	if (!Tuning)
	{
		Tuning = LoadObject<UAegisWeatherTuning>(nullptr, GAegisDefaultWeatherTuning);
	}
	if (!Tuning)
	{
		UE_LOG(LogTemp, Warning, TEXT("AegisWeatherController: no DA_WeatherTuning, weather off"));
		return;
	}

	Collection = Tuning->WeatherCollection.LoadSynchronous();
	if (UAegisAirTuning* AirTuning = Tuning->Air.LoadSynchronous()) { Air->Setup(AirTuning); }
	else if (UNiagaraSystem* System = Tuning->RainSystem.LoadSynchronous())
	{
		Rain->SetAsset(System);
		Rain->Activate(true);
	}
	FlashLight->SetLightColor(Tuning->FlashColor);

	ApplyWeather(Tuning->Wetness, Tuning->RainIntensity);
	SetFlash(0.f);
	ScheduleNextLightning();
}

void AAegisWeatherController::ApplyWeather(float InWetness, float InRainIntensity)
{
	if (Collection)
	{
		UKismetMaterialLibrary::SetScalarParameterValue(this, Collection, TEXT("Wetness"), FMath::Clamp(InWetness, 0.f, 1.f));
		UKismetMaterialLibrary::SetScalarParameterValue(this, Collection, TEXT("RainIntensity"), FMath::Clamp(InRainIntensity, 0.f, 1.f));
	}
	if (Air) { Air->SetAmount(InRainIntensity); }
	if (Rain)
	{
		Rain->SetVisibility(InRainIntensity > 0.01f);
	}
}

void AAegisWeatherController::UpdateShelter()
{
	// The rain streaks follow the camera, so under a roof they fell through it (PROGRESS 16.12 (4)). A short trace up
	// from the camera hides them while something solid is overhead.
	const APlayerCameraManager* Cam = UGameplayStatics::GetPlayerCameraManager(this, 0);
	if (!Cam || !Rain || !Tuning || Tuning->RainIntensity <= 0.01f) { return; }
	const FVector From = Cam->GetCameraLocation();
	FCollisionQueryParams Params(SCENE_QUERY_STAT(AegisRainShelter), false, Cam->GetViewTarget());
	FHitResult Hit;
	const bool bRoof = (Air && Air->IsIndoors()) || GetWorld()->LineTraceSingleByChannel(Hit, From, From + FVector(0.f, 0.f, 3000.f), ECC_Visibility, Params);
	if (bRoof != bSheltered)
	{
		bSheltered = bRoof;
		Rain->SetVisibility(!bSheltered);
	}
}

void AAegisWeatherController::ScheduleNextLightning()
{
	const float Min = Tuning ? Tuning->LightningIntervalMin : 20.f;
	const float Max = Tuning ? FMath::Max(Tuning->LightningIntervalMax, Min) : 40.f;
	NextLightningTime = GetWorld()->GetTimeSeconds() + FMath::FRandRange(Min, Max);
}

void AAegisWeatherController::TriggerLightning()
{
	FlashStartTime = GetWorld()->GetTimeSeconds();
	bDoubleFlash = Tuning && FMath::FRand() < Tuning->DoubleFlashChance;
	++LightningCount;
	// The bolt stands somewhere on the horizon, mostly where the player can see it (M_NightSky draws it).
	const APlayerCameraManager* Cam = UGameplayStatics::GetPlayerCameraManager(this, 0);
	const float Yaw = (Cam ? float(Cam->GetCameraRotation().Yaw) : 0.f) + FMath::FRandRange(-75.f, 75.f);
	const FVector Dir = FRotator(0.f, Yaw, 0.f).Vector();
	if (Collection) { UKismetMaterialLibrary::SetVectorParameterValue(this, Collection, TEXT("StormDir"), FLinearColor(float(Dir.X), float(Dir.Y), FMath::FRand() * 50.f, 1.f)); }
	if (FlashLight) { FlashLight->SetWorldRotation(FRotator(-38.f, Yaw + 180.f, 0.f)); }
	ScheduleNextLightning();
}

void AAegisWeatherController::SetFlash(float Alpha)
{
	FlashAlpha = Alpha;
	if (Collection)
	{
		UKismetMaterialLibrary::SetScalarParameterValue(this, Collection, TEXT("LightningFlash"), Alpha);
	}
	if (FlashLight)
	{
		FlashLight->SetVisibility(Alpha > 0.001f);
		FlashLight->SetIntensity(Alpha * (Tuning ? Tuning->FlashLightIntensity : 0.f));
	}
}

void AAegisWeatherController::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	if (!Tuning)
	{
		return;
	}

	const float Now = GetWorld()->GetTimeSeconds();
	if (Now >= NextLightningTime)
	{
		TriggerLightning();
	}
	if (Now >= NextShelterCheck)
	{
		NextShelterCheck = Now + 0.2f;
		UpdateShelter();
	}

	if (FlashStartTime < 0.f)
	{
		return;
	}

	// Pulse shape: instant rise, quadratic fall. A double flash adds a weaker second pulse after a short gap.
	const float D = Tuning->FlashDuration;
	const float T = Now - FlashStartTime;
	auto Pulse = [D](float Local) { return (Local < 0.f || Local > D) ? 0.f : FMath::Square(1.f - Local / D); };
	float Alpha = Pulse(T);
	float End = D;
	if (bDoubleFlash)
	{
		const float Second = D + Tuning->DoubleFlashGap;
		Alpha = FMath::Max(Alpha, 0.8f * Pulse(T - Second));
		End = Second + D;
	}
	SetFlash(Alpha);
	if (T > End)
	{
		FlashStartTime = -1.f;
		SetFlash(0.f);
	}
}

static FAutoConsoleCommandWithWorldAndArgs GAegisLightningCommand(
	TEXT("aegis.Weather.Lightning"),
	TEXT("aegis.Weather.Lightning - flash lightning now on every AegisWeatherController."),
	FConsoleCommandWithWorldAndArgsDelegate::CreateLambda([](const TArray<FString>&, UWorld* World)
	{
		if (!World) { return; }
		for (TActorIterator<AAegisWeatherController> It(World); It; ++It)
		{
			It->TriggerLightning();
		}
	}),
	ECVF_Cheat);
