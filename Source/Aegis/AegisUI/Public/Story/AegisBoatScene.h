// GDD §7.3 "Bölüm geçiş ara sahnesi (17:00-18:00)" · AAegisBoatScene: night, an attack boat on a stormy ocean. Emre plays with the Vektor on
// deck, Kaelen's visor compares two radio traces. Then the chapter ends. The set stands far outside the desert; the scene turns the
// level's sun, fog and sky light to night while it runs. Everything on the timeline: UAegisBoatSceneData.

#pragma once

#include "CoreMinimal.h"
#include "Combat/AegisHoldSkip.h"
#include "GameFramework/Actor.h"
#include "AegisBoatScene.generated.h"

class AAegisChapterExit;
class AAegisCompanion;
class AAegisSandstorm;
class AAegisWeaponPickup;
class ADirectionalLight;
class AExponentialHeightFog;
class ASkyLight;
class UAegisBoatSceneData;
class UAudioComponent;
class UBoxComponent;
class UCameraComponent;
class UMaterialInstanceDynamic;
class UPointLightComponent;
class USpotLightComponent;
class UStaticMeshComponent;

UCLASS()
class AEGISUI_API AAegisBoatScene : public AActor
{
	GENERATED_BODY()

public:
	/** The actor stands on the water line of the set, the bow looks along +X. */
	AAegisBoatScene();
	virtual void Tick(float DeltaSeconds) override;
	virtual void OnConstruction(const FTransform& Transform) override;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Aegis|Story") TObjectPtr<UAegisBoatSceneData> Data;
	/** Starts this long after the weapon was taken. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Aegis|Story") TObjectPtr<AAegisWeaponPickup> After;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Aegis|Story", meta = (Units = "s")) float AfterDelay = 6.f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Aegis|Story") TObjectPtr<AAegisChapterExit> ChapterExit;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Aegis|Story") TObjectPtr<ADirectionalLight> Sun;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Aegis|Story") TObjectPtr<AExponentialHeightFog> Fog;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Aegis|Story") TObjectPtr<ASkyLight> Sky;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Aegis|Story") TObjectPtr<AAegisSandstorm> Storm;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Aegis|Story") TObjectPtr<USceneComponent> Hull;
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Aegis|Story") TObjectPtr<UStaticMeshComponent> Boat;
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Aegis|Story") TObjectPtr<UStaticMeshComponent> Sea;
	/** Wheelhouse and deck gear. */
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Aegis|Story") TArray<TObjectPtr<UStaticMeshComponent>> Extras;
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Aegis|Story") TObjectPtr<UStaticMeshComponent> Dome;
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Aegis|Story") TObjectPtr<UStaticMeshComponent> Spray;
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Aegis|Story") TObjectPtr<UStaticMeshComponent> Gun;
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Aegis|Story") TObjectPtr<UStaticMeshComponent> Bottle;
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Aegis|Story") TObjectPtr<UStaticMeshComponent> Beam;
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Aegis|Story") TObjectPtr<UCameraComponent> Camera;

	UFUNCTION(BlueprintCallable, Category = "Aegis|Story") void Play();
	/** Seconds into the scene, below 0 = not started (the fade to black counts from -FadeOut). */
	UFUNCTION(BlueprintPure, Category = "Aegis|Story") float GetSceneTime() const { return Clock; }
	UFUNCTION(BlueprintPure, Category = "Aegis|Story") bool IsRunning() const { return bRunning; }
	UFUNCTION(BlueprintPure, Category = "Aegis|Story") bool IsDone() const { return bDone; }
	/** Tests and pictures: go to this second. */
	UFUNCTION(BlueprintCallable, Category = "Aegis|Story") void SetSceneTime(float Seconds) { Clock = Seconds; }
	UFUNCTION(BlueprintCallable, Category = "Aegis|Story") void Skip();
	/** HUD: 1 = black. */
	float GetBlack() const;
	static const AAegisBoatScene* FindActive(const UObject* WorldContext);

protected:
	virtual void BeginPlay() override;

private:
	void Night();
	void HoldGun();
	UPROPERTY(Transient) TObjectPtr<class USkeletalMeshComponent> GunHolder;
	void PlaceCamera(const FRotator& Roll, float Up);

	UPROPERTY(VisibleAnywhere, Category = "Aegis|Story") TObjectPtr<USpotLightComponent> DeckLight;
	UPROPERTY(VisibleAnywhere, Category = "Aegis|Story") TObjectPtr<UPointLightComponent> CabinLight;
	UPROPERTY(VisibleAnywhere, Category = "Aegis|Story") TObjectPtr<UPointLightComponent> PulseLight;
	UPROPERTY(VisibleAnywhere, Category = "Aegis|Story") TObjectPtr<USpotLightComponent> BowLight;
	UPROPERTY(VisibleAnywhere, Category = "Aegis|Story") TObjectPtr<UPointLightComponent> HelmLight;
	UPROPERTY(VisibleAnywhere, Category = "Aegis|Story") TObjectPtr<UAudioComponent> SeaAudio;
	UPROPERTY(VisibleAnywhere, Category = "Aegis|Story") TObjectPtr<UAudioComponent> EngineAudio;
	UPROPERTY(Transient) TObjectPtr<UMaterialInstanceDynamic> SeaMID;
	UPROPERTY(Transient) TObjectPtr<UMaterialInstanceDynamic> SkyMID;
	UPROPERTY(Transient) TObjectPtr<UMaterialInstanceDynamic> SprayMID;
	UPROPERTY(Transient) TObjectPtr<AAegisCompanion> Emre;
	float Waited = 0.f;
	float Clock = -100.f;
	float Travel = 0.f;
	int32 NextLine = 0;
	int32 NextFlash = 0;
	int32 Ticked = 0;
	float FlashLeft = 0.f, LastNose = 0.f, Burst = 0.f;
	FAegisHoldSkip SkipKey;
	bool bRunning = false, bNight = false, bDone = false, bPulse = false;
};
