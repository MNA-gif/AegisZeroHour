// GDD §7.3 · light pictures.
//  - AAegisHoloRecord (L7): a broken recording in the niche of the seal hall. Two figures, one hand on a shoulder; cut after 3 seconds.
//  - AAegisHoloMap: the neural map that turns over the table when the download is through.

#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "Data/AegisProgress.h"
#include "AegisHoloRecord.generated.h"

class AAegisServerDefense;
class UAnimSequence;
class UBoxComponent;
class UMaterialInstanceDynamic;
class UMaterialInterface;
class UPointLightComponent;
class UPoseableMeshComponent;
class USkeletalMesh;
class USkeletalMeshComponent;
class USoundBase;
class UStaticMeshComponent;
class UTextRenderComponent;

UCLASS()
class AEGISGAMEPLAY_API AAegisHoloRecord : public AActor, public IAegisProgress
{
	GENERATED_BODY()

public:
	virtual int32 GetProgressState() const override { return bPlayed ? 1 : 0; }
	virtual void RestoreProgressState(int32 State) override { bPlayed = bSaid = true; Age = Seconds + 1.f; }

	AAegisHoloRecord();
	virtual void Tick(float DeltaSeconds) override;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Aegis|Holo") TObjectPtr<UBoxComponent> Trigger;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Aegis|Holo") TObjectPtr<USkeletalMesh> MeshA;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Aegis|Holo") TObjectPtr<USkeletalMesh> MeshB;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Aegis|Holo") TObjectPtr<UAnimSequence> IdleA;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Aegis|Holo") TObjectPtr<UAnimSequence> IdleB;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Aegis|Holo") float MeshYaw = -90.f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Aegis|Holo") float ScaleA = 1.f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Aegis|Holo") float ScaleB = 1.f;
	/** B stands here, A at the origin. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Aegis|Holo") FVector OffsetB = FVector(6.f, 74.f, 0.f);
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Aegis|Holo") TObjectPtr<UMaterialInterface> Material;
	/** Bones of A's arm and B's shoulder. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Aegis|Holo") FName ArmUpper = TEXT("upperarm_l");
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Aegis|Holo") FName ArmLower = TEXT("lowerarm_l");
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Aegis|Holo") FName ArmHand = TEXT("hand_l");
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Aegis|Holo") FName ShoulderB = TEXT("upperarm_r");
	/** Label of the recording ("GOZLEM 14"). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Aegis|Holo") FText Label;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Aegis|Holo", meta = (Units = "s")) float Seconds = 3.f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Aegis|Holo") TObjectPtr<USoundBase> Sound;
	/** Only said when Emre is close by. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Aegis|Holo") FText EmreLine;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Aegis|Holo", meta = (Units = "cm")) float EmreDistance = 1500.f;

	UFUNCTION(BlueprintCallable, Category = "Aegis|Holo") void Play();
	UFUNCTION(BlueprintPure, Category = "Aegis|Holo") bool HasPlayed() const { return bPlayed; }
	UFUNCTION(BlueprintPure, Category = "Aegis|Holo") bool IsPlaying() const { return bPlayed && Age < Seconds; }

protected:
	virtual void BeginPlay() override;

private:
	void Show(bool bOn);
	UPROPERTY(VisibleAnywhere, Category = "Aegis|Holo") TObjectPtr<USkeletalMeshComponent> SourceA;
	UPROPERTY(VisibleAnywhere, Category = "Aegis|Holo") TObjectPtr<USkeletalMeshComponent> SourceB;
	UPROPERTY(VisibleAnywhere, Category = "Aegis|Holo") TObjectPtr<UPoseableMeshComponent> FigureA;
	UPROPERTY(VisibleAnywhere, Category = "Aegis|Holo") TObjectPtr<UPoseableMeshComponent> FigureB;
	UPROPERTY(VisibleAnywhere, Category = "Aegis|Holo") TObjectPtr<UTextRenderComponent> Title;
	UPROPERTY(VisibleAnywhere, Category = "Aegis|Holo") TObjectPtr<UPointLightComponent> Light;
	bool bPlayed = false;
	bool bSaid = false;
	float Age = 0.f;
};

UCLASS()
class AEGISGAMEPLAY_API AAegisHoloMap : public AActor
{
	GENERATED_BODY()

public:
	AAegisHoloMap();
	virtual void Tick(float DeltaSeconds) override;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Aegis|Holo") TObjectPtr<UStaticMeshComponent> Map;
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Aegis|Holo") TObjectPtr<UPointLightComponent> Light;
	/** Lights up when this is done (null = always on). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Aegis|Holo") TObjectPtr<AAegisServerDefense> After;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Aegis|Holo") float DegreesPerSecond = 14.f;

	UFUNCTION(BlueprintPure, Category = "Aegis|Holo") float GetShown() const { return Shown; }

private:
	float Shown = 0.f;
};
