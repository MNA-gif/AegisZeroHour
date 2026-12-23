// GDD §12 Menus · main menu level classes: AAegisMenuGameMode (no gameplay pawn), AAegisMenuPlayerController (shows SAegisFrontEnd,
// moves the camera between the title and menu shots), AAegisMenuShowcase (the Valkyrie suit posed from its T-pose, with a slow idle).

#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "GameFramework/GameModeBase.h"
#include "GameFramework/PlayerController.h"
#include "Menu/AegisMenuShowData.h"
#include "AegisMenuGameMode.generated.h"

class SAegisFrontEnd;
class USkeletalMeshComponent;
class UStaticMeshComponent;
class ULightComponent;
class UAudioComponent;
class ACameraActor;
class USoundBase;

UCLASS()
class AEGISUI_API AAegisMenuGameMode : public AGameModeBase
{
	GENERATED_BODY()
public:
	AAegisMenuGameMode();
};

UCLASS()
class AEGISUI_API AAegisMenuPlayerController : public APlayerController
{
	GENERATED_BODY()

public:
	AAegisMenuPlayerController();

	// ---------- Tests / automation (Python: get_menu_screen, menu_go_to, menu_activate, get_menu_entries) ----------
	UFUNCTION(BlueprintPure, Category = "Aegis|Menu") int32 GetMenuScreen() const;
	UFUNCTION(BlueprintCallable, Category = "Aegis|Menu") void MenuGoTo(int32 Screen);
	UFUNCTION(BlueprintCallable, Category = "Aegis|Menu") bool MenuActivate(const FString& Label);
	UFUNCTION(BlueprintPure, Category = "Aegis|Menu") TArray<FString> GetMenuEntries() const;
	UFUNCTION(BlueprintCallable, Category = "Aegis|Menu") void MenuBack();
	/** Seconds the opening sequence has played, -1 when it is over or was not shown. */
	UFUNCTION(BlueprintPure, Category = "Aegis|Menu") float GetIntroTime() const;
	UFUNCTION(BlueprintCallable, Category = "Aegis|Menu") void IntroSeek(float Seconds);
	UFUNCTION(BlueprintCallable, Category = "Aegis|Menu") void IntroSkip();

	/** Seconds the camera takes to move between shots. */
	UPROPERTY(EditDefaultsOnly, Category = "Aegis|Menu") float CameraBlendTime = 1.6f;

	/** Menu music (GDD §10: the Aegis theme in the main menu); falls back to /Game/Aegis/Audio/Music/MUS_MainMenu when empty. */
	UPROPERTY(EditDefaultsOnly, Category = "Aegis|Menu") TObjectPtr<USoundBase> MenuMusic;

protected:
	virtual void BeginPlay() override;
	virtual void EndPlay(const EEndPlayReason::Type Reason) override;
	virtual void PlayerTick(float DeltaTime) override;

private:
	void HandleScreenChanged(int32 Screen);
	void StartMusic(float FadeSeconds);
	/** Opening sequence: moves its camera along the shot that is up, starts its sound, starts the music at zero. */
	void TickIntro();
	AActor* FindCamera(FName Tag) const;
	class AAegisMenuShowcase* FindShowcase() const;

	TSharedPtr<SAegisFrontEnd> Menu;
	UPROPERTY(Transient) TObjectPtr<UAudioComponent> Music;
	UPROPERTY(Transient) TObjectPtr<ACameraActor> IntroCamera;
	UPROPERTY(Transient) TObjectPtr<UAudioComponent> IntroSound;
	FName CurrentShot;
	int32 IntroShot = -1;
	bool bIntro = false;
	bool bMusicStarted = false;
};

/** GDD §21.12: the suit behind the menu. It never just stands there: one execution after the other (UAegisMenuShowData). */
UCLASS()
class AEGISUI_API AAegisMenuShowcase : public AActor
{
	GENERATED_BODY()

public:
	AAegisMenuShowcase();
	virtual void OnConstruction(const FTransform& Transform) override;
	virtual void BeginPlay() override;
	virtual void Tick(float DeltaSeconds) override;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Aegis|Menu") TObjectPtr<USceneComponent> Floor;
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Aegis|Menu") TObjectPtr<USkeletalMeshComponent> Mesh;
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Aegis|Menu") TObjectPtr<USkeletalMeshComponent> Victim;
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Aegis|Menu") TObjectPtr<UStaticMeshComponent> Prop;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Aegis|Menu") TObjectPtr<UAegisMenuShowData> Data;

	/** false: the suit alone (opening sequence); true: the executions begin. */
	UFUNCTION(BlueprintCallable, Category = "Aegis|Menu") void SetExecutions(bool bOn);
	/** Shows execution Index (-1 = alone) from its start. */
	UFUNCTION(BlueprintCallable, Category = "Aegis|Menu") void ShowExecution(int32 Index);
	/** Tests: stays on the current one. */
	UPROPERTY(BlueprintReadWrite, Category = "Aegis|Menu") bool bHold = false;
	UFUNCTION(BlueprintPure, Category = "Aegis|Menu") int32 GetExecution() const { return Index; }
	UFUNCTION(BlueprintPure, Category = "Aegis|Menu") float GetExecutionTime() const { return Clock; }
	/** Camera jolt of this frame (cm, camera space); the menu controller adds it. */
	FVector GetShake() const { return Shake; }

private:
	struct FLamp { TWeakObjectPtr<ULightComponent> Light; float Intensity; };
	const FAegisMenuExecution* Current() const;
	void Pose();
	void ClearPieces();
	void Fire(const FAegisMenuCueData& Cue);
	void Lamps(float DeltaSeconds);
	void PlayCue(USoundBase* Sound, const FVector& At) const;

	TArray<FLamp> Stage;
	FLamp Moon;
	UPROPERTY(Transient) TArray<TObjectPtr<USceneComponent>> Pieces;
	UPROPERTY(Transient) TObjectPtr<UStaticMeshComponent> Held;
	FTransform HeldFrom;
	FTransform HeldTo;
	float HeldTime = 1.f;
	TArray<FName> Hidden;
	TArray<bool> Done;
	FVector Shake = FVector::ZeroVector;
	float ShakeLeft = 0.f;
	float Clock = 0.f;
	/** Seconds since the lamps failed (< 0: they burn). */
	float Dark = -1.f;
	float Flash = 0.f;
	int32 Index = -1;
	int32 Next = -1;
	bool bExecutions = false;
	bool bSwapped = false;
};
