// GDD §5.2 Attack token system [ZORUNLU] · UAegisAttackTokenSubsystem (GDD §14.3)
// At most N melee and M ranged enemies attack the player at the same time (limits from DA_CombatTuning).
// Enemies without a token keep their distance (flank / cover come with EQS later).

#pragma once

#include "CoreMinimal.h"
#include "Subsystems/WorldSubsystem.h"
#include "AegisAttackTokenSubsystem.generated.h"

UENUM(BlueprintType)
enum class EAegisAttackToken : uint8
{
	Melee,
	Ranged
};

UCLASS()
class AEGISAI_API UAegisAttackTokenSubsystem : public UTickableWorldSubsystem
{
	GENERATED_BODY()

public:
	/** True if Holder has (or now gets) a token of this type. */
	bool TryAcquire(EAegisAttackToken Type, AActor* Holder, int32 MaxHolders);
	/** True if Holder already has a token or one is free. */
	bool CanAcquire(EAegisAttackToken Type, const AActor* Holder, int32 MaxHolders) const;
	void Release(AActor* Holder);

	UFUNCTION(BlueprintPure, Category = "Aegis|AI") bool HasToken(const AActor* Holder) const;
	UFUNCTION(BlueprintPure, Category = "Aegis|AI") int32 GetHolderCount(EAegisAttackToken Type) const;

	virtual void Tick(float DeltaTime) override;
	virtual TStatId GetStatId() const override;

private:
	void RemoveInvalid();

	TMap<TWeakObjectPtr<AActor>, EAegisAttackToken> Holders;
};
