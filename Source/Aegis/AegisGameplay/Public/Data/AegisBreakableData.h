// GDD §4.2 Movement system · breakable props (Not in GDD: "destruction by fall height", Karahan 13.12.2026).
// A prop has an intact mesh and pre-fractured pieces that share its pivot; shock waves and bullets break it.

#pragma once

#include "CoreMinimal.h"
#include "Engine/DataAsset.h"
#include "AegisBreakableData.generated.h"

class UStaticMesh;
class USoundBase;
class UNiagaraSystem;

UCLASS(BlueprintType)
class AEGISGAMEPLAY_API UAegisBreakableData : public UDataAsset
{
	GENERATED_BODY()

public:
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Breakable") TObjectPtr<UStaticMesh> IntactMesh;
	/** Fracture pieces, modelled in the intact mesh's space (same pivot): spawned at the prop's transform. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Breakable") TArray<TObjectPtr<UStaticMesh>> Pieces;
	/** Damage it takes before it breaks. A shock wave hits props with its damage x ShockwaveDamageScale. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Breakable", meta = (ClampMin = "1")) float Health = 60.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Breakable", meta = (ClampMin = "0")) float ShockwaveDamageScale = 3.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Breakable", meta = (ClampMin = "0")) float BulletDamageScale = 1.f;
	/** Piece speed away from the blow at force 1, cm/s (plus up speed), and spin, deg/s. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Breakable", meta = (ClampMin = "0")) float PieceSpeed = 420.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Breakable", meta = (ClampMin = "0")) float PieceUpSpeed = 300.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Breakable", meta = (ClampMin = "0")) float PieceSpin = 420.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Breakable", meta = (ClampMin = "0")) float MaxForce = 2.5f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Breakable", meta = (ClampMin = "0.5", Units = "s")) float PieceLife = 12.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Breakable") TObjectPtr<USoundBase> BreakSound;
	/** Dust / splinter burst at the centre when it breaks. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Breakable") TObjectPtr<UNiagaraSystem> BreakFX;
	/** Bullet hit on a prop that holds (chips). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Breakable") TObjectPtr<UNiagaraSystem> HitFX;
};
