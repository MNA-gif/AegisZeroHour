// GDD §4.5 Chrono-Reflex · the bar, its gains and the slow-motion itself (UGA_ChronoReflex switches it on and off).
// The world runs at ChronoWorldTimeScale; the owner and every actor it owns (its weapons) get CustomTimeDilation = 1 / scale,
// so the player moves, shoots and reloads in real time. Enemies are never touched one by one, so aegis.AI.Freeze
// (enemy CustomTimeDilation = 0) and Chrono do not overwrite each other.
// The bar lives in UAegisAttributeSet_Combat::ChronoEnergy (0..100 %); this component counts in real seconds.

#pragma once

#include "CoreMinimal.h"
#include "Components/ActorComponent.h"
#include "Enemies/AegisEnemyBase.h"
#include "AegisChronoComponent.generated.h"

class UAbilitySystemComponent;
class UAegisCombatTuning;
class UCameraComponent;
class UAudioComponent;
class UMaterialInstanceDynamic;

DECLARE_DYNAMIC_MULTICAST_DELEGATE(FAegisChronoEventSignature);
DECLARE_DYNAMIC_MULTICAST_DELEGATE_TwoParams(FAegisChronoGainSignature, float, Gained, float, NewEnergy);

UCLASS(ClassGroup = (Aegis), meta = (BlueprintSpawnableComponent))
class AEGISGAMEPLAY_API UAegisChronoComponent : public UActorComponent
{
	GENERATED_BODY()

public:
	UAegisChronoComponent();

	/** aegis.Chrono.Infinite: the bar never drains and is kept full. */
	static bool bInfiniteEnergy;

	UFUNCTION(BlueprintPure, Category = "Aegis|Chrono") float GetEnergy() const;
	UFUNCTION(BlueprintPure, Category = "Aegis|Chrono") bool IsChronoActive() const { return bActive; }
	UFUNCTION(BlueprintPure, Category = "Aegis|Chrono") float GetCooldownRemaining() const { return CooldownRemaining; }
	/** Enough bar, not running, no cooldown. */
	UFUNCTION(BlueprintPure, Category = "Aegis|Chrono") bool CanStartChrono() const;
	/** 0..1 blend of the Chrono screen look (for tests and the HUD). */
	UFUNCTION(BlueprintPure, Category = "Aegis|Chrono") float GetLookAlpha() const { return LookAlpha; }
	UFUNCTION(BlueprintPure, Category = "Aegis|Chrono") bool IsSoundMixPushed() const { return bMixPushed; }
	/** 0..1 progress of the entry shock ring (1 = done), for tests. */
	UFUNCTION(BlueprintPure, Category = "Aegis|Chrono") float GetPulseProgress() const { return PulseTime; }
	UFUNCTION(BlueprintPure, Category = "Aegis|Chrono") bool IsHeartbeatPlaying() const;
	/** Extra camera FOV this frame (entry punch), added by the player. */
	float GetFovOffset() const { return FovOffset; }

	/** Starts the slow-motion. Use UGA_ChronoReflex from gameplay; this is what the ability calls. */
	UFUNCTION(BlueprintCallable, Category = "Aegis|Chrono") bool StartChrono();
	/** Ends it; the rest of the bar is kept (GDD §4.5 early cancel). The cooldown starts. */
	UFUNCTION(BlueprintCallable, Category = "Aegis|Chrono") void StopChrono();

	/** Raw set, 0..100 (tests, cheats, the scripted full bar of the Chapter 1 tutorial). */
	UFUNCTION(BlueprintCallable, Category = "Aegis|Chrono") void SetEnergy(float Percent);
	/** Gameplay gain: Overdrive multiplier applied, broadcast OnEnergyGained. */
	UFUNCTION(BlueprintCallable, Category = "Aegis|Chrono") void GainEnergy(float Percent);

	UPROPERTY(BlueprintAssignable, Category = "Aegis|Chrono") FAegisChronoEventSignature OnChronoStarted;
	UPROPERTY(BlueprintAssignable, Category = "Aegis|Chrono") FAegisChronoEventSignature OnChronoEnded;
	UPROPERTY(BlueprintAssignable, Category = "Aegis|Chrono") FAegisChronoGainSignature OnEnergyGained;

	virtual void TickComponent(float DeltaTime, ELevelTick TickType, FActorComponentTickFunction* ThisTickFunction) override;

protected:
	virtual void BeginPlay() override;
	virtual void EndPlay(const EEndPlayReason::Type EndPlayReason) override;

	UFUNCTION() void HandleEnemyKilled(AAegisEnemyBase* Enemy, AActor* Killer, EAegisKillType KillType, bool bHeadshot);
	UFUNCTION() void HandleSlideKick(AAegisEnemyBase* Enemy);

private:
	const UAegisCombatTuning* GetTuning() const;
	UAbilitySystemComponent* GetASC() const;
	void ApplyTimeDilation(bool bOn);
	void UpdateLook(float RealDelta);
	void SetSoundMix(bool bOn);

	TWeakObjectPtr<UCameraComponent> Camera;
	UPROPERTY(Transient) TObjectPtr<UAudioComponent> Heartbeat;
	UPROPERTY(Transient) TObjectPtr<UMaterialInstanceDynamic> PulseMID;
	float PulseTime = 1.f;        // 0..1, entry ring
	float ExitFlashTime = 1.f;    // 0..1, exit flash
	float FovOffset = 0.f;
	float SinceEnd = 100.f;       // real seconds since Chrono ended (passive refill waits)
	float CooldownRemaining = 0.f;
	float LookAlpha = 0.f;
	bool bActive = false;
	bool bMixPushed = false;
};
