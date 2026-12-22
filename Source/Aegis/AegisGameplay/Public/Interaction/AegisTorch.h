// GDD §7.3 katakomplar · AAegisTorch: a burning torch on the wall. A shot (or a blow) puts it out, like a fuse box does with the lamps of
// Chapter 1: the light volume it stands in gets darker with every torch, and one or two guards come to see what happened.

#pragma once

#include "CoreMinimal.h"
#include "Environment/AegisBreakableProp.h"
#include "AegisTorch.generated.h"

class AAegisFireFX;
class AAegisLightVolume;
class UAegisFireData;
class UPointLightComponent;
class USoundBase;

UCLASS()
class AEGISGAMEPLAY_API AAegisTorch : public AAegisBreakableProp
{
	GENERATED_BODY()

public:
	AAegisTorch();
	virtual bool ApplyBreakDamage(float Damage, FVector From, float Force = 1.f) override;

	/** The flame, relative to the holder. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Aegis|Torch") FVector FlameOffset = FVector(30.f, 0.f, 42.f);
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Aegis|Torch") float FlameScale = 0.34f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Aegis|Torch") TObjectPtr<UAegisFireData> FireData;
	/** The part of the catacombs it lights; its level falls with the share of torches that are out. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Aegis|Torch") TObjectPtr<AAegisLightVolume> Volume;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Aegis|Torch") TObjectPtr<USoundBase> OutSound;

	UFUNCTION(BlueprintPure, Category = "Aegis|Torch") bool IsLit() const { return bLit; }
	UFUNCTION(BlueprintCallable, Category = "Aegis|Torch") void PutOut();
	/** Guards sent to look (tests). */
	UFUNCTION(BlueprintPure, Category = "Aegis|Torch") int32 GetCheckers() const { return Checkers; }

protected:
	virtual void BeginPlay() override;

private:
	UPROPERTY(Transient) TObjectPtr<AAegisFireFX> Fire;
	/** The volume's level with every torch burning. */
	float FullLevel = 1.f;
	bool bLit = true;
	int32 Checkers = 0;
};
