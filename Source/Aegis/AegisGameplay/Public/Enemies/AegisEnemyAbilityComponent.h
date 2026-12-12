// GDD §5.3 Chapter variants and elites · UAegisEnemyAbilityComponent: the special abilities of an enemy (FAegisEnemySpecial in its DA_Enemy).
// Revive, shield dome, heal, hover, aura slow, shield rush, teleport, burrow / ambush, death blast, beam.

#pragma once

#include "CoreMinimal.h"
#include "Components/ActorComponent.h"
#include "AegisEnemyAbilityComponent.generated.h"

class AAegisEnemyBase;
class UStaticMeshComponent;
class UMaterialInstanceDynamic;
enum class EAegisKillType : uint8;

DECLARE_DYNAMIC_MULTICAST_DELEGATE_OneParam(FAegisAbilityEventSignature, FName, EventName);

UCLASS(ClassGroup = "Aegis", meta = (BlueprintSpawnableComponent))
class AEGISGAMEPLAY_API UAegisEnemyAbilityComponent : public UActorComponent
{
	GENERATED_BODY()

public:
	UAegisEnemyAbilityComponent();
	virtual void BeginPlay() override;
	virtual void EndPlay(const EEndPlayReason::Type Reason) override;
	virtual void TickComponent(float DeltaTime, ELevelTick TickType, FActorComponentTickFunction* ThisTickFunction) override;

	/** Starts the beam attack (called by the enemy when its ranged mode is Beam). */
	void StartBeam(AActor* Target);
	UFUNCTION(BlueprintPure, Category = "Aegis|Enemy") bool IsBeamActive() const { return BeamEnd > Time; }
	UFUNCTION(BlueprintPure, Category = "Aegis|Enemy") int32 GetRevivesDone() const { return RevivesDone; }
	UFUNCTION(BlueprintPure, Category = "Aegis|Enemy") int32 GetTeleports() const { return Teleports; }
	UFUNCTION(BlueprintPure, Category = "Aegis|Enemy") int32 GetBurrows() const { return Burrows; }
	UFUNCTION(BlueprintPure, Category = "Aegis|Enemy") float GetBeamDamageDealt() const { return BeamDamageDealt; }
	UFUNCTION(BlueprintPure, Category = "Aegis|Enemy") float GetHealedTotal() const { return HealedTotal; }
	UFUNCTION(BlueprintPure, Category = "Aegis|Enemy") bool IsBuriedNow() const;
	/** Forces the next teleport / burrow now (tests). */
	UFUNCTION(BlueprintCallable, Category = "Aegis|Enemy") void TriggerTeleportNow();
	UFUNCTION(BlueprintCallable, Category = "Aegis|Enemy") void TriggerBurrowNow();
	UFUNCTION(BlueprintCallable, Category = "Aegis|Enemy") void Emerge();

	UPROPERTY(BlueprintAssignable, Category = "Aegis|Enemy") FAegisAbilityEventSignature OnAbilityEvent;

private:
	AAegisEnemyBase* Owner() const;
	AActor* GetPlayer() const;
	bool InCombat() const;
	void UpdateRevive();
	void UpdateDome();
	void UpdateHeal(float Dt);
	void UpdateAura();
	void UpdateCharge();
	void UpdateTeleport();
	void UpdateBurrow();
	void UpdateAmbush();
	void UpdateBeam(float Dt);
	void UpdateHover();
	void ClearDome();
	bool PickPointAroundPlayer(float MinR, float MaxR, FVector& Out) const;
	UFUNCTION() void HandleAnyKilled(AAegisEnemyBase* Enemy, AActor* Killer, EAegisKillType KillType, bool bHeadshot);
	UFUNCTION() void HandleOwnerDied(AAegisEnemyBase* Enemy, AActor* Killer, EAegisKillType KillType);

	struct FReviveJob { TWeakObjectPtr<AAegisEnemyBase> Ally; double Ready = 0.0; };
	TArray<FReviveJob> Jobs;
	TArray<TWeakObjectPtr<AAegisEnemyBase>> DomeAllies;
	UPROPERTY() TObjectPtr<UStaticMeshComponent> DomeMesh;
	UPROPERTY() TObjectPtr<UStaticMeshComponent> BeamMesh;
	UPROPERTY() TObjectPtr<UMaterialInstanceDynamic> BeamMat;
	double Time = 0.0;
	double NextTeleport = 0.0;
	double NextBurrow = 0.0;
	double BurrowEmergeAt = 0.0;
	FVector BurrowDest = FVector::ZeroVector;
	bool bBurrowing = false;
	bool bAmbushDone = false;
	int32 ChargesLeft = 0;
	int32 RevivesDone = 0;
	int32 Teleports = 0;
	int32 Burrows = 0;
	float HealedTotal = 0.f;
	float BaseRunSpeed = 0.f;
	float HoverBaseZ = 0.f;
	bool bHoverInit = false;
	// beam
	double BeamEnd = -1.0;
	FVector BeamDir = FVector::ForwardVector;
	TWeakObjectPtr<AActor> BeamTarget;
	float BeamTick = 0.f;
	float BeamDamageDealt = 0.f;
	bool bAuraApplied = false;
};
