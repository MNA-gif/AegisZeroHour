// GDD §21.8 Warden Frost · UAegisPlayerFreezeComponent: the player is caught in ice. They cannot move or fire, the cold takes health slowly,
// nobody else attacks or hurts them meanwhile, and three blows with the execute key (F) break the ice from the inside.
// The look: ice grows over the view (post material M_IceView: Amount, Cracks, Flash) and over the arms; every blow leaves a crack.

#pragma once

#include "CoreMinimal.h"
#include "Components/ActorComponent.h"
#include "AegisPlayerFreezeComponent.generated.h"

class AAegisPlayerCharacter;
class UAudioComponent;
class UMaterialInstanceDynamic;
class UMaterialInterface;
class USoundBase;

UCLASS(BlueprintType)
class AEGISGAMEPLAY_API UAegisPlayerFreezeData : public UPrimaryDataAsset
{
	GENERATED_BODY()

public:
	/** Blows that free the player. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Freeze", meta = (ClampMin = "1")) int32 Blows = 3;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Freeze", meta = (Units = "s")) float BlowInterval = 0.32f;
	/** The cold, health per second. It stops at MinHealth: the ice alone does not kill. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Freeze") float DamagePerSecond = 7.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Freeze") float MinHealth = 8.f;
	/** The ice melts by itself after this long. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Freeze", meta = (Units = "s")) float MaxSeconds = 7.f;
	/** Free again: no new ice for this long, and nobody hits for the first moment. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Freeze", meta = (Units = "s")) float Immunity = 4.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Freeze", meta = (Units = "s")) float Grace = 0.8f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Freeze") float LookScale = 0.06f;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Look") TObjectPtr<UMaterialInterface> ViewMaterial;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Look") TObjectPtr<UMaterialInterface> ArmsMaterial;
	/** Ice pieces and mist. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Look") TObjectPtr<class UAegisPuffData> Puffs;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Sound") TObjectPtr<USoundBase> FreezeSound;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Sound") TObjectPtr<USoundBase> CrackSound;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Sound") TObjectPtr<USoundBase> ShatterSound;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Sound") TObjectPtr<USoundBase> ColdLoop;
};

UCLASS(ClassGroup = "Aegis")
class AEGISGAMEPLAY_API UAegisPlayerFreezeComponent : public UActorComponent
{
	GENERATED_BODY()

public:
	UAegisPlayerFreezeComponent();
	virtual void TickComponent(float DeltaTime, ELevelTick TickType, FActorComponentTickFunction* ThisTickFunction) override;
	virtual void EndPlay(const EEndPlayReason::Type Reason) override;

	/** Freezes the player (adds the component when needed). False: immune, dead, down, in a scene or an execution. */
	UFUNCTION(BlueprintCallable, Category = "Aegis|Freeze") static bool FreezePlayer(AAegisPlayerCharacter* Player, AActor* Source);
	UFUNCTION(BlueprintPure, Category = "Aegis|Freeze") static UAegisPlayerFreezeComponent* Find(const AActor* Player);
	/** Enemies of this world hold their fire. */
	static bool HoldsFire(const UWorld* World);
	/** Damage that may pass while frozen (only the cold itself). */
	static bool BlocksDamage(const AActor* Target);

	UFUNCTION(BlueprintPure, Category = "Aegis|Freeze") bool IsFrozen() const { return bFrozen; }
	UFUNCTION(BlueprintPure, Category = "Aegis|Freeze") int32 GetBlows() const { return Blows; }
	UFUNCTION(BlueprintPure, Category = "Aegis|Freeze") int32 GetBlowsNeeded() const;
	UFUNCTION(BlueprintPure, Category = "Aegis|Freeze") float GetIce() const { return Ice; }
	/** 1 at the moment of a blow, then falls (HUD). */
	UFUNCTION(BlueprintPure, Category = "Aegis|Freeze") float GetBlowPulse() const { return Flash; }
	UFUNCTION(BlueprintPure, Category = "Aegis|Freeze") float GetLookScale() const;
	/** F while frozen. */
	UFUNCTION(BlueprintCallable, Category = "Aegis|Freeze") bool Strike();

private:
	void Begin(AActor* Source);
	void Release(bool bShatter);
	AAegisPlayerCharacter* Player() const;
	void SetArmsIced(bool bIced);

	UPROPERTY(Transient) TObjectPtr<const UAegisPlayerFreezeData> Data;
	UPROPERTY(Transient) TObjectPtr<UMaterialInstanceDynamic> ViewMat;
	UPROPERTY(Transient) TObjectPtr<UAudioComponent> Cold;
	TWeakObjectPtr<AActor> From;
	double Now = 0.0, FrozenAt = 0.0, FreeAt = -100.0, LastBlow = -10.0;
	float Ice = 0.f, Flash = 0.f, Cracks = 0.f, DamageClock = 0.f;
	int32 Blows = 0;
	bool bFrozen = false;
};
