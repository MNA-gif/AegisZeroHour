// GDD §18.5 Explosive red barrels · AAegisFireballFX: the fireball of an explosion (boiling fire cards that cool down to black
// smoke, and a flash of light). Used by the red barrels and, tinted, by the boss area attacks (GDD §8). Look only, removes itself.

#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "AegisFireballFX.generated.h"

class UAegisExplosiveData;
class UMaterialBillboardComponent;
class UMaterialInstanceDynamic;
class UPointLightComponent;

UCLASS()
class AEGISGAMEPLAY_API AAegisFireballFX : public AActor
{
	GENERATED_BODY()

public:
	AAegisFireballFX();
	virtual void Tick(float DeltaSeconds) override;

	/** Scale 1 = a barrel. Tint multiplies the fire colour and the light (white = plain fire). */
	static AAegisFireballFX* SpawnFireball(UWorld* World, const UAegisExplosiveData* Look, const FVector& Centre, float Scale = 1.f, const FLinearColor& Tint = FLinearColor::White);

private:
	void Start(const UAegisExplosiveData* InLook, float InScale, const FLinearColor& Tint);

	struct FCard
	{
		FVector Velocity;
		float Size;
	};
	UPROPERTY(VisibleAnywhere, Category = "Aegis|Fire") TObjectPtr<UPointLightComponent> Light;
	UPROPERTY(Transient) TObjectPtr<const UAegisExplosiveData> Look;
	UPROPERTY(Transient) TArray<TObjectPtr<UMaterialBillboardComponent>> Cards;
	UPROPERTY(Transient) TArray<TObjectPtr<UMaterialInstanceDynamic>> Materials;
	TArray<FCard> CardState;
	float Scale = 1.f;
	float Age = 0.f;
};
