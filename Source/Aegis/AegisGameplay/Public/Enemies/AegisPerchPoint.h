// GDD §5.1 Glass Cannon: "takes position on high points or the back line" · a designer-placed shooting spot
// Ranged enemies with UAegisEnemyData::bUsesPerches claim one free perch that sees their target, walk to it and shoot from it.

#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "AegisPerchPoint.generated.h"

class AAegisEnemyBase;

UCLASS()
class AEGISGAMEPLAY_API AAegisPerchPoint : public AActor
{
	GENERATED_BODY()

public:
	AAegisPerchPoint();

	/** The enemy using this perch (null = free). A dead claimer frees it. */
	UFUNCTION(BlueprintPure, Category = "Aegis|Perch") AAegisEnemyBase* GetClaimer() const;
	UFUNCTION(BlueprintPure, Category = "Aegis|Perch") bool IsFreeFor(const AAegisEnemyBase* Enemy) const;
	void Claim(AAegisEnemyBase* Enemy);
	void Release(const AAegisEnemyBase* Enemy);

	/** Where a shooter's eyes are when it stands here (perch location + EyeHeight). */
	FVector GetEyeLocation() const { return GetActorLocation() + FVector(0.f, 0.f, EyeHeight); }

	/** Not in GDD: eye height above the perch point for the line of sight test. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Aegis|Perch", meta = (Units = "cm"))
	float EyeHeight = 150.f;

private:
	TWeakObjectPtr<AAegisEnemyBase> Claimer;
};
