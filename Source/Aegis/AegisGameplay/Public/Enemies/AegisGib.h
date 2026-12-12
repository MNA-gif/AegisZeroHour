// GDD §4.8 Gore rule · a limb shot off by the killing hit (Not in GDD: dismemberment on the killing shot only, decided by Nebil 09.12.2026).
// A physics-simulated static mesh piece; it never blocks pawns or weapon traces and removes itself after a while.

#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "AegisGib.generated.h"

class UStaticMesh;
class UStaticMeshComponent;

UCLASS(NotBlueprintable)
class AEGISGAMEPLAY_API AAegisGib : public AActor
{
	GENERATED_BODY()

public:
	AAegisGib();

	/** Sets the piece, scales it like the source mesh and throws it (velocity change, cm/s and deg/s). */
	void Launch(UStaticMesh* Mesh, const FVector& Scale, const FVector& Velocity, const FVector& SpinDegrees, float LifeTime);

	UFUNCTION(BlueprintPure, Category = "Aegis|Gib") UStaticMeshComponent* GetPiece() const { return Piece; }
	/** Gray-box colour (and glow) for plates and armor chips. */
	void SetTint(const FLinearColor& Color, float Glow = 0.f);

protected:
	UPROPERTY(VisibleAnywhere, Category = "Aegis|Gib") TObjectPtr<UStaticMeshComponent> Piece;
};
