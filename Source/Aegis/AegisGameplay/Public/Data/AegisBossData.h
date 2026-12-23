// GDD §8 Boss summary table + §6 boss fights · UAegisBossData (DA_Boss_*): phases, attack set, weak-point windows, twin bond. [AYAR]
// Health, speed and damage numbers are play-test guesses (GDD gives health, phase count and the phase health limits).

#pragma once

#include "CoreMinimal.h"
#include "Engine/DataAsset.h"
#include "GameplayTagContainer.h"
#include "AegisBossData.generated.h"

class AAegisEnemyBase;
class UAnimMontage;
class USoundBase;
class UAegisSlamFXSettings;

UENUM(BlueprintType)
enum class EAegisBossAttackType : uint8
{
	ShotgunBurst,   // fast hitscan volley, deadly up close (Malik's Breacher)
	Hook,           // red hook, 0.8 s telegraph, pulls the player in; dash dodges it (uses the enemy's chain data)
	Charge,         // straight-line rush; the boss is dazed (and open) afterwards
	MortarRain,     // red circles with a telegraph (Frost, Haddad, Polluks)
	GroundSlam,     // circle around the boss
	SummonAdds,     // reinforcements (capped)
	Teleport,       // blink next to the player (twin swap, Seraphim)
	FuelThrow,      // one big burning circle on the player (Malik phase 2)
	TwinTake,       // the survivor of the twins pulls the fallen one's weapon to himself (starts by itself)
	// GDD 21.8 signatures: what they do is in MoveClass
	ContainerDrop,  // Malik: the crane over the pier drops a container
	ChainBarrel,    // Malik: a fuel barrel on the chain, thrown, the floor burns
	FreezeWave,     // Frost: a wall of cold; who is caught stands in the ice
	IceSpikes,      // Frost: spikes out of the floor
	TwinChain,      // Kastor and Polluks: the lightning between them sweeps the room
	WolfSmoke,      // Vural: smoke and false images
	WolfDive,       // Vural: out of sight, then down on the mark
	Backstab,       // Vural: behind the player's back
	// GDD 21.10 SERAPHIM
	SeraphDive,     // up, then head first down on the mark
	SeraphWave,     // the charged sword throws a crescent of light
	SeraphOrbs,     // small orbs out of the open palm
	SeraphCombo,    // three cuts
	SeraphBlink,    // through the light, behind the player
	SeraphRain,     // swords fall from the sky
};

USTRUCT(BlueprintType)
struct AEGISGAMEPLAY_API FAegisBossAttack
{
	GENERATED_BODY()

	UPROPERTY(EditAnywhere, BlueprintReadWrite) EAegisBossAttackType Type = EAegisBossAttackType::ShotgunBurst;
	/** Wind-up before the strike. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, meta = (ClampMin = "0.1")) float Telegraph = 0.8f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite) float Damage = 20.f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite) float Radius = 300.f;
	/** Shots / shells / adds. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite) int32 Count = 3;
	UPROPERTY(EditAnywhere, BlueprintReadWrite) float Range = 1200.f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite) float Cooldown = 4.f;
	/** After the attack the boss is open: damage x WeakMultiplier for this long (0 = none). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite) float WeakWindow = 0.f;
	/** Charge speed (cm/s) or shell flight time for rains. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite) float Speed = 1800.f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite) FLinearColor Color = FLinearColor(1.f, 0.1f, 0.05f, 1.f);
	UPROPERTY(EditAnywhere, BlueprintReadWrite) TSubclassOf<AAegisEnemyBase> AddClass;
	/** Boss body language (Nebil 14.12.2026): played when the wind-up starts, stretched to last the Telegraph (aim, draw
	 *  back the arm). Not used by Hook: the enemy's chain plays the EnemyData TelegraphMontage. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite) TObjectPtr<UAnimMontage> WindupMontage;
	/** Played when the attack goes off (shotgun kick, throw release). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite) TObjectPtr<UAnimMontage> StrikeMontage;
	/** A signature attack (GDD 21.8): this actor runs it, with its looks and numbers from MoveData. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite) TSubclassOf<class AAegisBossMove> MoveClass;
	UPROPERTY(EditAnywhere, BlueprintReadWrite) TObjectPtr<UDataAsset> MoveData;
	/** Body move for the wind-up (UAegisLocomotionSet::Moves), stretched to the Telegraph; used when WindupMontage is empty. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite) FName BodyMove;
};

USTRUCT(BlueprintType)
struct AEGISGAMEPLAY_API FAegisBossPhase
{
	GENERATED_BODY()

	/** The phase begins when health falls to or under this fraction (phase 1 = 1.0). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, meta = (ClampMin = "0", ClampMax = "1")) float StartFraction = 1.f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite) FText Label;
	UPROPERTY(EditAnywhere, BlueprintReadWrite) float SpeedMultiplier = 1.f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite) float DamageMultiplier = 1.f;
	/** Pause between two attacks. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite) float AttackInterval = 2.5f;
	/** Scripted beat when the phase starts: the boss cannot be hurt and does nothing. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite) float TransitionSeconds = 1.5f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite) TArray<FAegisBossAttack> Attacks;
	/** Reinforcements when the phase starts (0 = none). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite) int32 AddsOnStart = 0;
	UPROPERTY(EditAnywhere, BlueprintReadWrite) TSubclassOf<AAegisEnemyBase> AddClass;
	/** Emre dies when this phase begins (Vural, GDD §7.5.4). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite) bool bKillsEmre = false;
};

/** One moment of the intro (GDD §18.2): a montage and / or a sound at Time; the impact shakes the camera and cracks the floor. */
USTRUCT(BlueprintType)
struct AEGISGAMEPLAY_API FAegisBossIntroBeat
{
	GENERATED_BODY()

	UPROPERTY(EditAnywhere, BlueprintReadWrite) float Time = 0.f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite) TObjectPtr<UAnimMontage> Montage;
	UPROPERTY(EditAnywhere, BlueprintReadWrite) float PlayRate = 1.f;
	/** The montage starts at this second. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite) float StartAt = 0.f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite) TObjectPtr<USoundBase> Sound;
	UPROPERTY(EditAnywhere, BlueprintReadWrite) float Volume = 1.f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite) float Pitch = 1.f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite) bool bImpact = false;
};

/** One line of the last words, with its own camera shot. Angles are around the head: 0 = from his feet, 90 = his side. */
USTRUCT(BlueprintType)
struct AEGISGAMEPLAY_API FAegisBossDeathLine
{
	GENERATED_BODY()

	UPROPERTY(EditAnywhere, BlueprintReadWrite) FText Text;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, meta = (Units = "s")) float Delay = 0.4f;
	/** At least this long; a longer recording holds the line. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, meta = (Units = "s")) float Duration = 3.f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, meta = (Units = "deg")) float CamAngle = 70.f;
	/** The camera goes this far around him during the line. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, meta = (Units = "deg")) float CamOrbit = 8.f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, meta = (Units = "cm")) float CamDistance = 190.f;
	/** Above the floor. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, meta = (Units = "cm")) float CamHeight = 70.f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite) float CamFov = 45.f;
	/** The shot looks at a point this far from the head toward the feet. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, meta = (Units = "cm")) float LookToFeet = 20.f;
	/** Blood out of the mouth when the line starts (0 = none). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite) float CoughBlood = 0.25f;
	/** Face animation made from the recording (Tools/Content/setup_malik_head.py); needs a HeadActorClass on the enemy. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite) TObjectPtr<class UAnimSequenceBase> FaceAnim;
};

UCLASS(BlueprintType)
class AEGISGAMEPLAY_API UAegisBossData : public UPrimaryDataAsset
{
	GENERATED_BODY()

public:
	/** "KAPTAN 'KANCA' MALIK" */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Boss") FText BossName;
	/** "LIMANIN SAHIBI" */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Boss") FText Title;
	/** GDD §8: 2-3 s name card at the start. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Boss", meta = (ClampMin = "1")) float NameCardSeconds = 2.5f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Boss") TArray<FAegisBossPhase> Phases;
	/** The fight begins by itself when the player comes this close (0 = only when the boss notices the player). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Boss", meta = (ClampMin = "0")) float EngageRadius = 2600.f;
	/** Damage multiplier while a weak window is open (GDD: x2). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Boss") float WeakMultiplier = 2.f;
	/** The boss sends its reinforcements at the player, never anyone else. Max adds alive at the same time. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Boss") int32 MaxAdds = 4;
	/** Bosses cannot be glory killed or staggered by the player (GDD §4.5 table). */

	// ----- Intro (GDD §18.2). Distances and heights are in capsule half heights, so every boss size frames the same. -----
	/** Its own scene instead of the standard one (KOLOS, GDD §21.9). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Intro") TSubclassOf<class AAegisBossIntro> IntroClass;
	/** 0 = no intro. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Intro", meta = (ClampMin = "0", Units = "s")) float IntroSeconds = 4.5f;
	/** Second and later tries of the same boss (any key skips it). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Intro", meta = (ClampMin = "0.6", Units = "s")) float IntroShortSeconds = 1.5f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Intro") TArray<FAegisBossIntroBeat> IntroBeats;
	/** The name card slides in at this time (on the impact). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Intro", meta = (ClampMin = "0", Units = "s")) float IntroCardTime = 2.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Intro") float IntroStartDistance = 5.5f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Intro") float IntroEndDistance = 2.1f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Intro") float IntroStartHeight = -0.6f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Intro") float IntroEndHeight = 0.15f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Intro", meta = (Units = "deg")) float IntroOrbit = 26.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Intro") float IntroStartFov = 58.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Intro") float IntroEndFov = 44.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Intro") float IntroFstop = 2.8f;
	/** He drops in from this high and lands on the impact beat (0 = he just stands there). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Intro", meta = (ClampMin = "0", Units = "cm")) float IntroDropHeight = 0.f;
	/** Scene brightness during the shot (the levels are lit for play: lamps behind the boss burn out in a close-up). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Intro") float IntroExposureGain = 0.3f;
	/** Key light on the boss, from the side of the camera (candela). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Intro") float IntroKeyLight = 480.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Intro") FLinearColor IntroKeyColor = FLinearColor(0.75f, 0.87f, 1.f);
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Intro") TObjectPtr<UAegisSlamFXSettings> IntroImpactFX;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Intro") float IntroImpactRadius = 450.f;

	/** What moves by itself on him: wings, halo, sword, flight (GDD 21.10). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Look") TSubclassOf<class AAegisBossRig> RigClass;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Look") TObjectPtr<UDataAsset> RigData;

	// ----- Twins (Kastor and Polluks, GDD §6 Ch4) -----
	/** The gun he holds with both hands (grips of the first-person data) and shoots with; needs Locomotion in the enemy data. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Look") TObjectPtr<class UAegisWeaponData> Gun;
	/** What he carries: on this hand, all the time (GDD 21.8: the arc hammer, the arc cannon, the wolf's knife). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Look") TObjectPtr<class UStaticMesh> HandWeapon;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Look") FName HandBone = TEXT("hand_r");
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Look") FTransform HandOffset;
	/** Plays when his twin has fallen (Type TwinTake). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Twin") FAegisBossAttack TakeOver;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Twin") bool bTwin = false;
	/** The first twin comes back with this much health if the other lives past the window. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Twin") float TwinReviveWindow = 10.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Twin") float TwinReviveHealth = 0.5f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Twin") float TwinEnrageSpeed = 1.4f;

	// ----- Death Scene (GDD §7.1, AAegisBossDeath) -----
	/** His last words. Empty = no scene, he just dies. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Death Scene") TArray<FAegisBossDeathLine> DeathLines;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Death Scene") FName DeathSpeaker;
	/** Lying, breathing, moving a little: loops while he talks (without it he lies still). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Death Scene") TObjectPtr<UAnimMontage> DeathLoopMontage;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Death Scene", meta = (Units = "s")) float DeathFallSeconds = 0.9f;
	/** Blood on his clothes while he lies there, and the burst from the wound as he goes down. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Death Scene") float DeathBodyBlood = 0.55f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Death Scene") float DeathWoundBlood = 1.f;
	/** From the feet to the head when he lies: he only falls where there is floor for this. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Death Scene", meta = (Units = "cm")) float DeathBodyLength = 200.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Death Scene", meta = (Units = "deg")) float DeathFallCamAngle = 70.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Death Scene", meta = (Units = "cm")) float DeathFallCamDistance = 480.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Death Scene", meta = (Units = "cm")) float DeathFallCamHeight = 70.f;
	/** Share of the camera distance left at the end of a line. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Death Scene") float DeathPushIn = 0.85f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Death Scene") float DeathFstop = 4.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Death Scene") float DeathExposureGain = 0.45f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Death Scene") float DeathKeyLight = 60.f;
	/** Where the player stands for the last shot: around the head (0 = at his feet) and how far. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Death Scene", meta = (Units = "deg")) float DeathStandAngle = 65.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Death Scene", meta = (Units = "cm")) float DeathStandDistance = 130.f;
	/** The weapon goes off by itself after this long without the trigger. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Death Scene", meta = (Units = "s")) float DeathAimWait = 6.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Death Scene", meta = (Units = "s")) float DeathAfterShot = 1.8f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Death Scene") float DeathShotShake = 1.5f;
	/** The scene waits this long for the player to be free (in the air, in an execution), then the boss simply dies. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Death Scene", meta = (Units = "s")) float DeathStartTimeout = 8.f;

	// ----- Ending -----
	/** Vural: the Overdrive ends when he falls (GDD §7.5.4). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Ending") bool bEndsOverdrive = false;
};
