// GDD §21.12 Main menu · the executions that play behind the menu, one after the other (data of AAegisMenuShowcase).

#pragma once

#include "CoreMinimal.h"
#include "Engine/DataAsset.h"
#include "AegisMenuShowData.generated.h"

class UAegisGoreSettings;
class UAnimSequence;
class USkeletalMesh;
class USoundBase;
class UStaticMesh;

UENUM(BlueprintType)
enum class EAegisMenuCue : uint8
{
	Blood,			// a spray from the bone
	Stream,			// the wound pumps for Seconds
	Sever,			// the bone comes off; the piece goes into HoldBone of the killer, or flies
	HeadBurst,		// the head is gone in all directions
	Pool,			// a puddle under the bone
	Sound,
	Shake,			// the camera jolts
	DropPiece		// the held piece falls out of the hand
};

/** Something that happens at one moment of an execution. */
USTRUCT(BlueprintType)
struct FAegisMenuCueData
{
	GENERATED_BODY()
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Cue", meta = (Units = "s")) float Time = 0.f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Cue") EAegisMenuCue Kind = EAegisMenuCue::Blood;
	/** Bone of the victim. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Cue") FName Bone;
	/** Direction in the space of the killer (x ahead of him, y to his right). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Cue") FVector Dir = FVector::UpVector;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Cue") float Strength = 1.f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Cue", meta = (Units = "s")) float Seconds = 2.f;
	/** Sever: the piece, and the hand of the killer that keeps it (none = it flies along Dir). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Cue") TObjectPtr<UStaticMesh> Piece;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Cue") FName HoldBone;
	/** Sever: this bone of the piece ends in the palm (none = the piece stays where it was cut). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Cue") FName GripBone;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Cue") TObjectPtr<USoundBase> Sound;
};

USTRUCT(BlueprintType)
struct FAegisMenuExecution
{
	GENERATED_BODY()
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Execution") FName Name;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Execution") TObjectPtr<UAnimSequence> KillerAnim;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Execution") TObjectPtr<UAnimSequence> VictimAnim;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Execution") TObjectPtr<USkeletalMesh> VictimMesh;
	/** Place of the victim beside the killer (mesh units of the killer). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Execution") FTransform VictimAt;
	/** The whole stage is turned (profile shots). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Execution", meta = (Units = "deg")) float Yaw = 0.f;
	/** Something the killer wears or carries. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Execution") TObjectPtr<UStaticMesh> Prop;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Execution") FName PropBone;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Execution") FTransform PropAt;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Execution") TArray<FAegisMenuCueData> Cues;
	/** The clips are played once and hold their last pose until this time. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Execution", meta = (Units = "s")) float Seconds = 9.f;
};

UCLASS(BlueprintType)
class AEGISUI_API UAegisMenuShowData : public UPrimaryDataAsset
{
	GENERATED_BODY()

public:
	/** Shown during the opening sequence and with the violence filter: the suit alone. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Show") FAegisMenuExecution Alone;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Show") TArray<FAegisMenuExecution> Executions;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Show") TObjectPtr<UAegisGoreSettings> Gore;
	/** Between two of them the lamps fail; the change happens in the dark, then lightning shows the next one. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Show", meta = (Units = "s")) float DarkSeconds = 0.55f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Show", meta = (Units = "s")) float FlickerSeconds = 0.5f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Show") float LightningIntensity = 9.f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Show") TObjectPtr<USoundBase> LampFailSound;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Show") TObjectPtr<USoundBase> ThunderSound;
	/** The menu music and voices stay in front. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Show", meta = (ClampMin = "0", ClampMax = "2")) float SoundVolume = 0.6f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Show", meta = (Units = "cm")) float ShakeSize = 2.2f;
};
