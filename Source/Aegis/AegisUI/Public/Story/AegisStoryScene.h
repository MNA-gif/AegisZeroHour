// AAegisStoryScene: a cutscene from data (Chapter 4: Emre's death, Sterling on the throne, the ending). Everything on the timeline is in
// UAegisStorySceneData, in the space of this actor: who stands where, moves, animations, camera shots, lines, cards, sounds.
// It starts when the player walks into Trigger (or after WaitForDead is dead), hides the real Emre, holds the player, and at the end it
// wakes Sleeper (a boss that was not there before), lets Emre die (Overdrive), opens the credits - whatever is switched on.

#pragma once

#include "CoreMinimal.h"
#include "Combat/AegisHoldSkip.h"
#include "Engine/DataAsset.h"
#include "GameFramework/Actor.h"
#include "Data/AegisProgress.h"
#include "AegisStoryScene.generated.h"

class AAegisElevator;
class AAegisEnemyBase;
class UAnimSequence;
class UAudioComponent;
class UBoxComponent;
class UCameraComponent;
class UMaterialInterface;
class UPointLightComponent;
class USkeletalMesh;
class USoundBase;
class UStaticMesh;

USTRUCT(BlueprintType)
struct FAegisSceneActor
{
	GENERATED_BODY()
	UPROPERTY(EditAnywhere, BlueprintReadWrite) FName Id;
	/** One of the two. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite) TObjectPtr<USkeletalMesh> Mesh;
	UPROPERTY(EditAnywhere, BlueprintReadWrite) TObjectPtr<UStaticMesh> Prop;
	UPROPERTY(EditAnywhere, BlueprintReadWrite) TObjectPtr<UAnimSequence> Anim;
	/** Which way the animation was recorded: turn of the mesh that makes it face +X (Lyra clips: -90). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite) float AnimYaw = 0.f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite) TObjectPtr<UMaterialInterface> Material;
	UPROPERTY(EditAnywhere, BlueprintReadWrite) FVector At = FVector::ZeroVector;
	UPROPERTY(EditAnywhere, BlueprintReadWrite) FRotator Turn = FRotator::ZeroRotator;
	UPROPERTY(EditAnywhere, BlueprintReadWrite) float Scale = 1.f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite) bool bHidden = false;
	/** In the hand (or on any bone) of this other actor: At / Turn / Scale count from the bone. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite) FName HeldBy;
	UPROPERTY(EditAnywhere, BlueprintReadWrite) FName Bone;
	/** A lamp that travels with it (cd, 0 = none), LightAt above its origin. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite) float LightCd = 0.f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite) FVector LightAt = FVector::ZeroVector;
	UPROPERTY(EditAnywhere, BlueprintReadWrite) FLinearColor LightColor = FLinearColor(1.f, 0.7f, 0.4f);
	UPROPERTY(EditAnywhere, BlueprintReadWrite) float LightRadius = 1500.f;
};

UENUM(BlueprintType)
enum class EAegisSceneEvent : uint8 { Anim, Move, Show, Hide, Sound, Flash, Shake, Music, Cue, Lightning };

USTRUCT(BlueprintType)
struct FAegisSceneBeat
{
	GENERATED_BODY()
	UPROPERTY(EditAnywhere, BlueprintReadWrite, meta = (Units = "s")) float At = 0.f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite) EAegisSceneEvent Type = EAegisSceneEvent::Anim;
	UPROPERTY(EditAnywhere, BlueprintReadWrite) FName Who;
	UPROPERTY(EditAnywhere, BlueprintReadWrite) TObjectPtr<UAnimSequence> Anim;
	UPROPERTY(EditAnywhere, BlueprintReadWrite) float AnimYaw = 0.f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite) bool bLoop = true;
	/** Anim: loops. Move: soft start and stop; off = even speed (walking). */
	/** Move: here, turned to Turn, over Seconds. Flash: a light here (Who empty) or at Who. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite) FVector To = FVector::ZeroVector;
	UPROPERTY(EditAnywhere, BlueprintReadWrite) FRotator Turn = FRotator::ZeroRotator;
	UPROPERTY(EditAnywhere, BlueprintReadWrite) float Seconds = 1.f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite) TObjectPtr<USoundBase> Sound;
	/** Cue: a word to the Sleeper on the stage (AAegisBossRig::Cue), over Seconds. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite) FName Cue;
	/** Sound volume, flash (cd), shake (cm). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite) float Value = 1.f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite) FLinearColor Color = FLinearColor::White;
};

USTRUCT(BlueprintType)
struct FAegisSceneShot
{
	GENERATED_BODY()
	UPROPERTY(EditAnywhere, BlueprintReadWrite, meta = (Units = "s")) float At = 0.f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite) FVector From = FVector::ZeroVector;
	UPROPERTY(EditAnywhere, BlueprintReadWrite) FVector To = FVector::ZeroVector;
	UPROPERTY(EditAnywhere, BlueprintReadWrite) FVector LookFrom = FVector::ZeroVector;
	UPROPERTY(EditAnywhere, BlueprintReadWrite) FVector LookTo = FVector::ZeroVector;
	UPROPERTY(EditAnywhere, BlueprintReadWrite) float Fov = 60.f;
	/** Hand-held unrest (cm). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite) float Unrest = 1.2f;
	/** The camera rides with this one of the cast: every place counts from where he stands at that moment. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite) FName Ride;
	/** Even speed instead of a soft start and stop. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite) bool bEven = false;
	/** Soft background: aperture, 0 = all sharp. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite) float Fstop = 4.f;
};

USTRUCT(BlueprintType)
struct FAegisSceneLine
{
	GENERATED_BODY()
	UPROPERTY(EditAnywhere, BlueprintReadWrite, meta = (Units = "s")) float At = 0.f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite) FName Speaker;
	UPROPERTY(EditAnywhere, BlueprintReadWrite) FText Text;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, meta = (Units = "s")) float Duration = 3.f;
};

/** Big text in the picture (visor warning, last card). */
USTRUCT(BlueprintType)
struct FAegisSceneCard
{
	GENERATED_BODY()
	UPROPERTY(EditAnywhere, BlueprintReadWrite, meta = (Units = "s")) float At = 0.f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, meta = (Units = "s")) float Duration = 3.f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite) FText Text;
	UPROPERTY(EditAnywhere, BlueprintReadWrite) FLinearColor Color = FLinearColor::White;
	UPROPERTY(EditAnywhere, BlueprintReadWrite) float Size = 2.f;
	/** Height on the screen, 0 = top. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite) float Y = 0.5f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite) bool bBlink = false;
};

UCLASS(BlueprintType)
class AEGISUI_API UAegisStorySceneData : public UDataAsset
{
	GENERATED_BODY()

public:
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Scene") TArray<FAegisSceneActor> Cast;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Scene") TArray<FAegisSceneBeat> Beats;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Scene") TArray<FAegisSceneShot> Shots;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Scene") TArray<FAegisSceneLine> Lines;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Scene") TArray<FAegisSceneCard> Cards;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Scene", meta = (Units = "s")) float End = 10.f;
	/** To black before the first shot, out of black after it, and to black at the end (0 = hard cut). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Scene", meta = (Units = "s")) float FadeOut = 0.5f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Scene", meta = (Units = "s")) float FadeIn = 0.7f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Scene", meta = (Units = "s")) float EndFade = 0.5f;
	/** Soft light beside the camera (cd). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Scene") float KeyLight = 30.f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Scene") FLinearColor KeyColor = FLinearColor(1.f, 0.9f, 0.78f);
};

UCLASS()
class AEGISUI_API AAegisStoryScene : public AActor, public IAegisProgress
{
	GENERATED_BODY()

public:
	virtual int32 GetProgressState() const override { return bDone ? 1 : 0; }
	virtual void RestoreProgressState(int32 State) override;

	AAegisStoryScene();
	virtual void Tick(float DeltaSeconds) override;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Aegis|Story") TObjectPtr<UBoxComponent> Trigger;
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Aegis|Story") TObjectPtr<UCameraComponent> Camera;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Aegis|Story") TObjectPtr<UAegisStorySceneData> Data;
	/** It waits for this enemy to be dead (then the player only has to be inside Trigger). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Aegis|Story") TObjectPtr<AAegisEnemyBase> WaitForDead;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Aegis|Story", meta = (Units = "s")) float WaitAfter = 2.5f;
	/** Not there until the scene is over: hidden, holds still. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Aegis|Story") TObjectPtr<AAegisEnemyBase> Sleeper;
	/** The Sleeper is there from the start and plays himself (SERAPHIM on his throne): he gets the Cue beats. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Aegis|Story") bool bSleeperActs = false;
	/** Where he waits (actor space); the floor would pull him out of a seat before the stage is set. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Aegis|Story") FTransform SleeperSeat;
	/** The scene is the ride of this lift: it waits until the lift is unlocked, holds it while it plays, and the lift is up when it ends. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Aegis|Story") TObjectPtr<AAegisElevator> Lift;
	/** Level actors that are out of the picture while it runs (the real one of somebody in the cast), and for good after it. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Aegis|Story") TArray<TObjectPtr<AActor>> HideDuring;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Aegis|Story") TArray<TObjectPtr<AActor>> HideAfter;
	/** The player stands here afterwards (actor space); switched on by bMovePlayer. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Aegis|Story") bool bMovePlayer = false;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Aegis|Story") FVector PlayerAfter = FVector::ZeroVector;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Aegis|Story") float PlayerYaw = 0.f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Aegis|Story") bool bEmreDies = false;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Aegis|Story") bool bCredits = false;
	/** A save loaded further on: farther than this along the actor's X the scene counts as seen (0 = off). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Aegis|Story") float SeenBeyond = 0.f;

	UFUNCTION(BlueprintCallable, Category = "Aegis|Story") void Play();
	UFUNCTION(BlueprintPure, Category = "Aegis|Story") bool IsRunning() const { return bRunning; }
	UFUNCTION(BlueprintPure, Category = "Aegis|Story") bool IsDone() const { return bDone; }
	/** The scene brings its own music: the chapter music is silent meanwhile. */
	bool HasOwnMusic() const;
	UFUNCTION(BlueprintPure, Category = "Aegis|Story") float GetSceneTime() const { return Clock; }
	/** Tests and pictures: jump ahead (every beat on the way happens). */
	UFUNCTION(BlueprintCallable, Category = "Aegis|Story") void SetSceneTime(float Seconds) { Clock = FMath::Max(Clock, Seconds); }
	float GetBlack() const;
	UFUNCTION(BlueprintCallable, Category = "Aegis|Story") void Skip();
	static const AAegisStoryScene* FindActive(const UObject* WorldContext);

protected:
	virtual void BeginPlay() override;

private:
	struct FMove { TWeakObjectPtr<USceneComponent> Who; FVector From, To; FQuat FromQ, ToQ; float Start = 0.f, Seconds = 1.f; bool bSoft = true; };
	void BuildCast();
	void Finish();
	void Sleep(bool bAsleep);
	void HoldWorld(bool bHold);
	void DoBeat(const FAegisSceneBeat& B);
	void PlaceCamera(float Dt);
	USceneComponent* Find(FName Id) const;

	UPROPERTY(VisibleAnywhere, Category = "Aegis|Story") TObjectPtr<UPointLightComponent> Key;
	UPROPERTY(VisibleAnywhere, Category = "Aegis|Story") TObjectPtr<UPointLightComponent> FlashLight;
	UPROPERTY(Transient) TMap<FName, TObjectPtr<USceneComponent>> People;
	UPROPERTY(Transient) TMap<FName, TObjectPtr<USceneComponent>> Pivots;
	UPROPERTY(Transient) TObjectPtr<UAudioComponent> Music;
	TArray<TWeakObjectPtr<UAudioComponent>> Sounds;   // of this scene; they end with it
	UPROPERTY(Transient) TArray<TObjectPtr<UPointLightComponent>> Lamps;
	TArray<FMove> Moves;
	void Seat();
	float Clock = -100.f, Waited = 0.f, Shake = 0.f, FlashLeft = 0.f, FlashFor = 1.f, FlashPower = 0.f, SeenCheck = 1.f;
	FAegisHoldSkip SkipKey;
	int32 NextBeat = 0, NextLine = 0;
	bool bRunning = false, bDone = false, bInside = false, bOnStage = false;
};
