// Chapter 4 · AAegisSkyShift (see header).

#include "Environment/AegisSkyShift.h"

#include "Camera/PlayerCameraManager.h"
#include "Components/DirectionalLightComponent.h"
#include "Components/ExponentialHeightFogComponent.h"
#include "Components/LightComponent.h"
#include "Components/SkyLightComponent.h"
#include "Engine/DirectionalLight.h"
#include "Engine/ExponentialHeightFog.h"
#include "Engine/PostProcessVolume.h"
#include "Engine/SkyLight.h"
#include "EngineUtils.h"
#include "Environment/AegisWeatherController.h"
#include "Kismet/GameplayStatics.h"

AAegisSkyShift::AAegisSkyShift()
{
	PrimaryActorTick.bCanEverTick = true;
	PrimaryActorTick.TickGroup = TG_PostPhysics;
	RootComponent = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
}

void AAegisSkyShift::BeginPlay()
{
	Super::BeginPlay();
	for (TActorIterator<AActor> It(GetWorld()); It; ++It)
	{
		if (It->ActorHasTag(LowTag)) { Groups[0].Add(*It); }
		else if (It->ActorHasTag(HighTag)) { Groups[1].Add(*It); }
	}
	Last = -1.f;
}

void AAegisSkyShift::SetSide(int32 NewSide)
{
	if (NewSide == Side) { return; }
	Side = NewSide;
	for (int32 G = 0; G < 2; ++G)
	{
		for (const TWeakObjectPtr<AActor>& A : Groups[G])
		{
			if (!A.IsValid()) { continue; }
			A->SetActorHiddenInGame(G != Side);
			TInlineComponentArray<ULightComponent*> Lights(A.Get());
			for (ULightComponent* L : Lights) { L->SetVisibility(G == Side); }
		}
	}
}

void AAegisSkyShift::Apply(float Alpha)
{
	const float K = FMath::SmoothStep(0.35f, 0.65f, Alpha), Cloud = FMath::Sin(FMath::Clamp(Alpha, 0.f, 1.f) * UE_PI);
	auto Mix = [K](float A, float B) { return FMath::Lerp(A, B, K); };
	auto MixC = [K](const FLinearColor& A, const FLinearColor& B) { return FMath::Lerp(A, B, K); };
	if (Sun)
	{
		Sun->SetActorRotation(K < 0.5f ? Low.SunAngle : High.SunAngle);
		// GetLightComponent: ADirectionalLight::GetComponent exists only in editor builds, a package would not compile.
		Sun->GetLightComponent()->SetIntensity(Mix(Low.SunIntensity, High.SunIntensity) * (1.f - 0.9f * Cloud));
		Sun->GetLightComponent()->SetLightColor(MixC(Low.SunColor, High.SunColor));
	}
	if (Sky)
	{
		Sky->GetLightComponent()->SetIntensity(Mix(Low.SkyIntensity, High.SkyIntensity));
		Sky->GetLightComponent()->SetLightColor(MixC(Low.SkyColor, High.SkyColor));
		Sky->SetActorLocation(FVector(Sky->GetActorLocation().X, Sky->GetActorLocation().Y, K < 0.5f ? ZLow * 0.3f : ZHigh + 3500.f));
	}
	if (Fog)
	{
		UExponentialHeightFogComponent* F = Fog->GetComponent();
		Fog->SetActorLocation(FVector(Fog->GetActorLocation().X, Fog->GetActorLocation().Y, FMath::Lerp(Mix(Low.FogHeight, High.FogHeight), 0.5f * (ZLow + ZHigh), Cloud)));
		F->SetFogDensity(FMath::Lerp(Mix(Low.FogDensity, High.FogDensity), CloudFog, FMath::Pow(Cloud, 3.f)));
		F->SetFogInscatteringColor(FMath::Lerp(MixC(Low.FogColor, High.FogColor), CloudColor, Cloud));
	}
	if (Post)
	{
		Post->Settings.WhiteTemp = Mix(Low.WhiteTemp, High.WhiteTemp);
		Post->Settings.AutoExposureBias = Mix(Low.Exposure, High.Exposure);
	}
	if (Weather && GetWorld()->IsGameWorld()) { Weather->ApplyWeather(Mix(Low.Wetness, High.Wetness), Mix(Low.Rain, High.Rain)); }
	if (GetWorld()->IsGameWorld()) { SetSide(K < 0.5f ? 0 : 1); }
}

void AAegisSkyShift::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	const APlayerCameraManager* Cam = UGameplayStatics::GetPlayerCameraManager(this, 0);
	if (!Cam) { return; }
	const float A = FMath::Clamp((float(Cam->GetCameraLocation().Z) - ZLow) / FMath::Max(ZHigh - ZLow, 1.f), 0.f, 1.f);
	if (FMath::IsNearlyEqual(A, Last, 0.0005f)) { return; }
	Last = A;
	Apply(A);
}
