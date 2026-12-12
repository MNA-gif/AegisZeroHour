// GDD §6.2 ARC-9 chain arc / Vektor feedback · a short-lived glowing line between two points (gray box beam).

#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "AegisBeamFx.generated.h"

class UStaticMeshComponent;

UCLASS(NotBlueprintable)
class AEGISGAMEPLAY_API AAegisBeamFx : public AActor
{
	GENERATED_BODY()

public:
	AAegisBeamFx();

	/** Draws the beam from A to B for Life seconds (fades out). */
	void Init(const FVector& A, const FVector& B, const FLinearColor& Color, float Width, float Life);
	virtual void Tick(float DeltaSeconds) override;

protected:
	UPROPERTY(VisibleAnywhere) TObjectPtr<UStaticMeshComponent> Mesh;
	UPROPERTY(Transient) TObjectPtr<class UMaterialInstanceDynamic> Material;
	FLinearColor BeamColor = FLinearColor::White;
	float LifeTotal = 0.1f;
	float LifeLeft = 0.1f;
};
