// GDD §4.2 Movement system · AAegisBreakableProp: a crate / barrier / panel that shock waves and bullets break apart
// (Not in GDD: destruction by fall height, Karahan 13.12.2026). Values come from UAegisBreakableData.

#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "Data/AegisProgress.h"
#include "AegisBreakableProp.generated.h"

class UAegisBreakableData;
class UStaticMeshComponent;
class AAegisBreakableProp;

DECLARE_DYNAMIC_MULTICAST_DELEGATE_OneParam(FAegisBrokenSignature, AAegisBreakableProp*, Prop);

UCLASS()
class AEGISGAMEPLAY_API AAegisBreakableProp : public AActor, public IAegisProgress
{
	GENERATED_BODY()

public:
	virtual int32 GetProgressState() const override { return bBroken ? 1 : 0; }
	virtual void RestoreProgressState(int32 State) override;

	AAegisBreakableProp();

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Aegis|Breakable") TObjectPtr<UAegisBreakableData> Data;

	/** Takes damage (already scaled by the caller's kind). Force pushes the pieces (1 = data speed). Returns true if it broke now. */
	UFUNCTION(BlueprintCallable, Category = "Aegis|Breakable") virtual bool ApplyBreakDamage(float Damage, FVector From, float Force = 1.f);
	/** An enemy's shot or shell hit it (most props do not care: enemies do not break them; GDD 7.3 server tower does). */
	UFUNCTION(BlueprintCallable, Category = "Aegis|Breakable") virtual void TakeEnemyFire(float Damage, const FVector& From) {}
	/** A shot, blow or shell of anybody hit something: if it is a breakable prop it takes the damage. */
	static void HitByTrace(const FHitResult& Hit, float Damage, const FVector& Dir, bool bBarrelsOnly = false);
	/** A blast of anybody: every breakable prop around it takes the damage (less at the edge). */
	static void DamageInRadius(const UObject* WorldContext, const FVector& Centre, float Radius, float Damage, bool bBarrelsOnly = false);
	UFUNCTION(BlueprintCallable, Category = "Aegis|Breakable") void Break(FVector From, float Force = 1.f);
	/** Back to whole (tests, checkpoint reload). */
	UFUNCTION(BlueprintCallable, Category = "Aegis|Breakable") void Restore();

	UFUNCTION(BlueprintPure, Category = "Aegis|Breakable") bool IsBroken() const { return bBroken; }
	UFUNCTION(BlueprintPure, Category = "Aegis|Breakable") float GetHealth() const { return Health; }
	UFUNCTION(BlueprintPure, Category = "Aegis|Breakable") int32 GetPiecesSpawned() const { return PiecesSpawned; }
	UFUNCTION(BlueprintPure, Category = "Aegis|Breakable") UStaticMeshComponent* GetMesh() const { return Mesh; }

	UPROPERTY(BlueprintAssignable, Category = "Aegis|Breakable") FAegisBrokenSignature OnBroken;

	virtual void OnConstruction(const FTransform& Transform) override;

protected:
	virtual void BeginPlay() override;

	UPROPERTY(VisibleAnywhere, Category = "Aegis|Breakable") TObjectPtr<UStaticMeshComponent> Mesh;

private:
	float Health = 0.f;
	bool bBroken = false;
	int32 PiecesSpawned = 0;
};
