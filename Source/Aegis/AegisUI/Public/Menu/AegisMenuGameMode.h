// GDD §12 Menus · main menu level classes: AAegisMenuGameMode (no gameplay pawn), AAegisMenuPlayerController (shows SAegisFrontEnd,
// moves the camera between the title and menu shots), AAegisMenuShowcase (the Valkyrie suit posed from its T-pose, with a slow idle).

#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "GameFramework/GameModeBase.h"
#include "GameFramework/PlayerController.h"
#include "AegisMenuGameMode.generated.h"

class SAegisFrontEnd;
class UPoseableMeshComponent;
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

	TSharedPtr<SAegisFrontEnd> Menu;
	UPROPERTY(Transient) TObjectPtr<UAudioComponent> Music;
	UPROPERTY(Transient) TObjectPtr<ACameraActor> IntroCamera;
	UPROPERTY(Transient) TObjectPtr<UAudioComponent> IntroSound;
	FName CurrentShot;
	int32 IntroShot = -1;
	bool bIntro = false;
	bool bMusicStarted = false;
};

/** One bone of the showcase pose: a rotation about a component-space axis, applied on top of the bind pose (parents first). */
USTRUCT(BlueprintType)
struct FAegisShowcaseBone
{
	GENERATED_BODY()
	UPROPERTY(EditAnywhere, Category = "Pose") FName Bone;
	UPROPERTY(EditAnywhere, Category = "Pose") FVector Axis = FVector::XAxisVector;
	UPROPERTY(EditAnywhere, Category = "Pose") float Degrees = 0.f;
};

UCLASS()
class AEGISUI_API AAegisMenuShowcase : public AActor
{
	GENERATED_BODY()

public:
	AAegisMenuShowcase();
	virtual void OnConstruction(const FTransform& Transform) override;
	virtual void BeginPlay() override;
	virtual void Tick(float DeltaSeconds) override;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Aegis|Menu") TObjectPtr<UPoseableMeshComponent> Mesh;

	/** Standing pose built from the T-pose (default: arms down, slight elbow bend, wider stance, chin down). */
	UPROPERTY(EditAnywhere, Category = "Aegis|Menu") TArray<FAegisShowcaseBone> Pose;

	/** Idle: chest breathing (degrees) and a slow head scan (degrees). */
	UPROPERTY(EditAnywhere, Category = "Aegis|Menu") float BreathDegrees = 1.2f;
	UPROPERTY(EditAnywhere, Category = "Aegis|Menu") float BreathPeriod = 4.2f;
	UPROPERTY(EditAnywhere, Category = "Aegis|Menu") float HeadScanDegrees = 6.f;
	UPROPERTY(EditAnywhere, Category = "Aegis|Menu") float HeadScanPeriod = 11.f;

	/** Applies Pose (editor preview and play). */
	UFUNCTION(CallInEditor, BlueprintCallable, Category = "Aegis|Menu") void ApplyPose();

private:
	FQuat SpineRest = FQuat::Identity;
	FQuat HeadRest = FQuat::Identity;
	float Clock = 0.f;
	bool bPosed = false;
};
