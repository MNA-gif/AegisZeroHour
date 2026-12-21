// GDD §4.4 Health, armor and damage model · anything that can take damage through the Vitals attribute set
// (the player now, enemies from M0 step 6).

#pragma once

#include "CoreMinimal.h"
#include "GameplayTagContainer.h"
#include "UObject/Interface.h"
#include "AegisCombatant.generated.h"

class UAegisVitalsTuning;

/** What a player hit landed on (marker colour, feel). Higher value = stronger marker. */
UENUM(BlueprintType)
enum class EAegisHitKind : uint8
{
	Normal,
	Armor,       // an armor plate absorbed the hit
	Head,
	WeakPoint,   // the glowing spot of a shed plate
};

/** What one damage hit did. Sent to the target after the attribute set resolved it. */
USTRUCT(BlueprintType)
struct AEGISGAMEPLAY_API FAegisDamageResult
{
	GENERATED_BODY()

	UPROPERTY(BlueprintReadOnly, Category = "Damage") float IncomingDamage = 0.f;
	UPROPERTY(BlueprintReadOnly, Category = "Damage") float ArmorDamage = 0.f;
	UPROPERTY(BlueprintReadOnly, Category = "Damage") float HealthDamage = 0.f;
	UPROPERTY(BlueprintReadOnly, Category = "Damage") int32 PlatesLost = 0;
	UPROPERTY(BlueprintReadOnly, Category = "Damage") int32 PlatesLeft = 0;
	/** True if a State.Invulnerable tag blocked the hit (dash i-frame, execution, cheat). */
	UPROPERTY(BlueprintReadOnly, Category = "Damage") bool bBlocked = false;
	UPROPERTY(BlueprintReadOnly, Category = "Damage") bool bKilled = false;
	/** The hit had a Damage.Headshot tag (GDD §4.5: headshot kill fills more Chrono). */
	UPROPERTY(BlueprintReadOnly, Category = "Damage") bool bHeadshot = false;
	UPROPERTY(BlueprintReadOnly, Category = "Damage") FGameplayTag DamageType;
	UPROPERTY(BlueprintReadOnly, Category = "Damage") TObjectPtr<AActor> Instigator = nullptr;
};

UINTERFACE(MinimalAPI, meta = (CannotImplementInterfaceInBlueprint))
class UAegisCombatant : public UInterface
{
	GENERATED_BODY()
};

class AEGISGAMEPLAY_API IAegisCombatant
{
	GENERATED_BODY()

public:
	virtual const UAegisVitalsTuning* GetVitalsTuning() const = 0;
	virtual void HandleDamageResult(const FAegisDamageResult& Result) = 0;
	/** A hit is about to kill: return true to keep 1 health instead (GDD §18.1.3 downed state). */
	virtual bool TryPreventDeath(const FAegisDamageResult& Result) { return false; }
};
