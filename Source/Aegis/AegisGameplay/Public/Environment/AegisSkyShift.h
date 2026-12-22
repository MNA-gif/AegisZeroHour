// Chapter 4 · AAegisSkyShift: the ocean platform lies under a storm, its golden floors stand above the clouds at dawn. The height of the
// camera decides which of the two is on: sun, sky light, fog, colours, rain, and the actors of each half (tags LowTag / HighTag: the
// other half is hidden, so it costs nothing). Between ZLow and ZHigh (the lift in the cloud) everything is grey for a moment.

#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "AegisSkyShift.generated.h"

class ADirectionalLight;
class AExponentialHeightFog;
class APostProcessVolume;
class ASkyLight;
class AAegisWeatherController;

USTRUCT(BlueprintType)
struct FAegisSkyLook
{
	GENERATED_BODY()
	UPROPERTY(EditAnywhere, BlueprintReadWrite) float SunIntensity = 1.f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite) FLinearColor SunColor = FLinearColor::White;
	UPROPERTY(EditAnywhere, BlueprintReadWrite) FRotator SunAngle = FRotator(-35.f, 0.f, 0.f);
	UPROPERTY(EditAnywhere, BlueprintReadWrite) float SkyIntensity = 1.f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite) FLinearColor SkyColor = FLinearColor::White;
	UPROPERTY(EditAnywhere, BlueprintReadWrite) float FogDensity = 0.02f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite) FLinearColor FogColor = FLinearColor(0.02f, 0.03f, 0.05f);
	UPROPERTY(EditAnywhere, BlueprintReadWrite) float FogHeight = 0.f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite) float WhiteTemp = 6500.f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite) float Exposure = 10.f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite) float Wetness = 1.f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite) float Rain = 1.f;
};

UCLASS()
class AEGISGAMEPLAY_API AAegisSkyShift : public AActor
{
	GENERATED_BODY()

public:
	AAegisSkyShift();
	virtual void Tick(float DeltaSeconds) override;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Aegis|Sky") float ZLow = 9400.f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Aegis|Sky") float ZHigh = 11000.f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Aegis|Sky") FAegisSkyLook Low;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Aegis|Sky") FAegisSkyLook High;
	/** Fog in the middle of the cloud. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Aegis|Sky") float CloudFog = 1.6f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Aegis|Sky") FLinearColor CloudColor = FLinearColor(0.12f, 0.13f, 0.16f);
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Aegis|Sky") FName LowTag = TEXT("OceanLow");
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Aegis|Sky") FName HighTag = TEXT("OceanHigh");
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Aegis|Sky") TObjectPtr<ADirectionalLight> Sun;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Aegis|Sky") TObjectPtr<ASkyLight> Sky;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Aegis|Sky") TObjectPtr<AExponentialHeightFog> Fog;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Aegis|Sky") TObjectPtr<APostProcessVolume> Post;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Aegis|Sky") TObjectPtr<AAegisWeatherController> Weather;

	UFUNCTION(BlueprintPure, Category = "Aegis|Sky") bool IsHigh() const { return Side == 1; }
	/** Editor and tests: show this look now (0 = storm, 1 = above the clouds). */
	UFUNCTION(BlueprintCallable, CallInEditor, Category = "Aegis|Sky") void PreviewLow() { Apply(0.f); }
	UFUNCTION(BlueprintCallable, CallInEditor, Category = "Aegis|Sky") void PreviewHigh() { Apply(1.f); }

protected:
	virtual void BeginPlay() override;

private:
	void Apply(float Alpha);
	void SetSide(int32 NewSide);
	float Last = -1.f;
	int32 Side = -1;
	TArray<TWeakObjectPtr<AActor>> Groups[2];
};
