// GDD §4.9 Stealth · alarm zone: the enemies of one area share their alarm. Enemies inside the box (and the
// reinforcements of its Storm arena) are members. One member in Combat -> every member joins Combat and the zone's
// Storm route arena (GDD §4.9 "Combat: the zone's Storm arena starts, the AI Director sends reinforcements") starts.
// Contact (a member sees or hits the player) restarts the 45 s Combat timer of every member.

#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "Enemies/AegisDetectionComponent.h"
#include "AegisAlarmZone.generated.h"

class UBoxComponent;
class AAegisArenaDirector;

UCLASS()
class AEGISGAMEPLAY_API AAegisAlarmZone : public AActor
{
	GENERATED_BODY()

public:
	AAegisAlarmZone();

	virtual void Tick(float DeltaSeconds) override;

	/** The zone's Storm route arena: Combat starts it (once; a cleared arena stays cleared). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Aegis|Alarm")
	TObjectPtr<AAegisArenaDirector> StormArena;

	UFUNCTION(BlueprintPure, Category = "Aegis|Alarm") bool ContainsPoint(FVector Location) const;
	/** The most alarmed state of the living members. */
	UFUNCTION(BlueprintPure, Category = "Aegis|Alarm") EAegisAlarmState GetZoneState() const;
	UFUNCTION(BlueprintPure, Category = "Aegis|Alarm") TArray<UAegisDetectionComponent*> GetMembers() const;
	/** How many times a member pulled the zone into Combat (tests). */
	UFUNCTION(BlueprintPure, Category = "Aegis|Alarm") int32 GetCombatRaises() const { return CombatRaises; }

	static AAegisAlarmZone* FindZoneAt(const UObject* WorldContext, FVector Location);

	void Register(UAegisDetectionComponent* Member);
	void Unregister(UAegisDetectionComponent* Member);
	void RaiseCombat(UAegisDetectionComponent* Source, AActor* Target);
	void ShareContact(UAegisDetectionComponent* Source);

protected:
	UPROPERTY(VisibleAnywhere, Category = "Aegis|Alarm") TObjectPtr<UBoxComponent> Box;

private:
	TArray<TWeakObjectPtr<UAegisDetectionComponent>> Members;
	int32 CombatRaises = 0;
	bool bRaising = false;
	bool bSharing = false;
};
