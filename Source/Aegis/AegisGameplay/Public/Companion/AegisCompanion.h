// GDD §4.13 Emre companion AI (Chapters 2-5) · AAegisCompanion: follows outside the aim line, calls out threats, fires non-lethal
// support shots, throws ammo, hacks terminals, ducks with the player. Enemies never target him.

#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Character.h"
#include "AegisCompanion.generated.h"

class UAegisCompanionTuning;
class AAegisPlayerCharacter;
class AAegisEnemyBase;

UCLASS()
class AEGISGAMEPLAY_API AAegisCompanion : public ACharacter
{
	GENERATED_BODY()

public:
	AAegisCompanion();

	virtual void Tick(float DeltaSeconds) override;
	virtual void BeginPlay() override;
	/** Below KillZ (he followed the player off an edge): back next to the player instead of being destroyed (no hacker = soft lock). */
	virtual void FellOutOfWorld(const class UDamageType& DmgType) override;
	/** Puts him on the navmesh near the player; false if there is no navmesh there. */
	bool TeleportNearPlayer();

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Aegis|Companion") TObjectPtr<UAegisCompanionTuning> Tuning;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Aegis|Companion") FName Speaker = TEXT("Emre");
	/** Scripted tasks (hack) switch following off. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Aegis|Companion") bool bFollowing = true;
	/** Combat help off (cutscenes). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Aegis|Companion") bool bHelpInCombat = true;

	UFUNCTION(BlueprintPure, Category = "Aegis|Companion") const UAegisCompanionTuning* GetTuning() const;
	UFUNCTION(BlueprintPure, Category = "Aegis|Companion") bool IsCrouching() const { return bStealthCrouch; }
	/** The spot he wants right now (tests). */
	UFUNCTION(BlueprintPure, Category = "Aegis|Companion") FVector GetDesiredLocation() const { return DesiredLocation; }
	UFUNCTION(BlueprintCallable, Category = "Aegis|Companion") void MoveToHack(const FVector& Where);
	/** Stops following and walks to the navmesh spot nearest Where (searched within 1.5 m); false if there is none or no path. */
	UFUNCTION(BlueprintCallable, Category = "Aegis|Companion") bool MoveNear(const FVector& Where);
	UFUNCTION(BlueprintCallable, Category = "Aegis|Companion") void Say(const FText& Text);
	UFUNCTION(BlueprintCallable, Category = "Aegis|Companion") void SayRandom(const TArray<FText>& Lines);
	/** True when Where is inside the player's aim cone (the forbidden zone). */
	UFUNCTION(BlueprintPure, Category = "Aegis|Companion") bool IsInAimLine(const FVector& Where) const;
	/** Scripted death (GDD §7.5.4): he is hidden, Overdrive starts. */
	UFUNCTION(BlueprintCallable, Category = "Aegis|Companion") void ScriptedDeath();

	UFUNCTION(BlueprintPure, Category = "Aegis|Companion") int32 GetCalloutCount() const { return Callouts; }
	UFUNCTION(BlueprintPure, Category = "Aegis|Companion") int32 GetSupportShots() const { return SupportShots; }
	UFUNCTION(BlueprintPure, Category = "Aegis|Companion") int32 GetAmmoThrows() const { return AmmoThrows; }
	/** Tests: allow the next ammo toss at once. */
	UFUNCTION(BlueprintCallable, Category = "Aegis|Companion") void ResetCooldowns();

protected:
	void UpdateFollow(float Dt);
	void UpdateCallouts();
	void UpdateSupportShot();
	void UpdateAmmoToss();
	void UpdateStealth();
	bool CanSee(const AActor* Target) const;
	AAegisPlayerCharacter* GetPlayer() const;

	UPROPERTY() TMap<TWeakObjectPtr<AAegisEnemyBase>, double> LastCallout;
	FVector DesiredLocation = FVector::ZeroVector;
	double NextRepath = 0.0;
	double NextShot = 0.0;
	double NextAmmo = 0.0;
	double NextChatter = 0.0;
	double NextLine = 0.0;
	bool bStealthCrouch = false;
	bool bAlarmQuipped = false;
	bool bDead = false;
	int32 Callouts = 0;
	int32 SupportShots = 0;
	int32 AmmoThrows = 0;
};
