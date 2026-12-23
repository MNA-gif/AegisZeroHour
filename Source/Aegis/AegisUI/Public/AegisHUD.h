// GDD §12 HUD · helmet HUD drawn on the Canvas: crosshair, Chrono arc + dash notches under it, health + armor plates, GDD §4.9 detection arcs over enemies
// (bottom left), weapon / magazine / pool (bottom right), pickup messages, Overdrive tint.
// GDD §4.3 Armor feedback · helmet frame overlay, always on screen at 15 % opacity [ZORUNLU], "PLATE LOST".
// The HUD only shows: it reads the player and listens to events (OnArmorPlateLost, OnLootCollected); it never drives gameplay.

#pragma once

#include "CoreMinimal.h"
#include "GameFramework/HUD.h"
#include "Data/AegisLootTuning.h"
#include "GAS/AegisCombatant.h"
#include "AegisHUD.generated.h"

class UUserWidget;
class UAegisHUDData;
class AAegisPlayerCharacter;
class AAegisPickup;
class AAegisEnemyBase;
struct FAegisDamageResult;

/** One line of the pickup list. */
struct FAegisHUDPickupMessage
{
	EAegisLootType Type = EAegisLootType::BioGelSmall;
	int32 Count = 0;
	float StartTime = 0.f;
};

class AAegisWorkbench;

UCLASS()
class AEGISUI_API AAegisHUD : public AHUD
{
	GENERATED_BODY()

public:
	// ---------- What was drawn last frame (for tests) ----------
	UFUNCTION(BlueprintPure, Category = "Aegis|HUD") FString GetAmmoText() const { return LastAmmoText; }
	UFUNCTION(BlueprintPure, Category = "Aegis|HUD") float GetCrosshairGap() const { return LastCrosshairGap; }
	UFUNCTION(BlueprintPure, Category = "Aegis|HUD") FString GetVitalsText() const { return LastVitalsText; }
	UFUNCTION(BlueprintPure, Category = "Aegis|HUD") int32 GetPlatesShown() const { return LastPlatesShown; }
	UFUNCTION(BlueprintPure, Category = "Aegis|HUD") bool IsPlateLostShown() const { return bLastPlateLostShown; }
	UFUNCTION(BlueprintPure, Category = "Aegis|HUD") bool IsLowHealthShown() const { return bLastLowHealth; }
	/** Hurt feedback drawn in the last frame (tests): edge flash strength, its colour, direction arcs, low health edge, visor crack. */
	UFUNCTION(BlueprintPure, Category = "Aegis|HUD") float GetHurtFlashShown() const { return LastHurtFlash; }
	UFUNCTION(BlueprintPure, Category = "Aegis|HUD") bool IsHurtFlashArmor() const { return bHurtFlashArmor; }
	UFUNCTION(BlueprintPure, Category = "Aegis|HUD") int32 GetDamageArrowsShown() const { return LastDamageArrows; }
	/** Screen angle of the newest arc: 0 = top (in front), 90 = right, -90 = left, 180 = behind. */
	UFUNCTION(BlueprintPure, Category = "Aegis|HUD") float GetLastDamageArrowAngle() const { return LastDamageArrowAngle; }
	UFUNCTION(BlueprintPure, Category = "Aegis|HUD") float GetLowHealthEdgeShown() const { return LastLowHealthEdge; }
	UFUNCTION(BlueprintPure, Category = "Aegis|HUD") float GetVisorCrackShown() const { return LastVisorCrack; }
	/** Filled share of the Chrono arc (0..1). */
	UFUNCTION(BlueprintPure, Category = "Aegis|HUD") float GetChronoFillShown() const { return LastChronoFill; }
	UFUNCTION(BlueprintPure, Category = "Aegis|HUD") int32 GetDashNotchesShown() const { return LastDashShown; }
	UFUNCTION(BlueprintPure, Category = "Aegis|HUD") bool IsOverdriveTintShown() const { return bLastOverdriveTint; }
	/** Pickup messages on screen, newest first, e.g. "BIO-GEL x2". */
	UFUNCTION(BlueprintPure, Category = "Aegis|HUD") TArray<FString> GetPickupMessages() const;
	/** GDD §4.9 detection arcs drawn in the last frame, and the meter value / colour of each (tests). */
	UFUNCTION(BlueprintPure, Category = "Aegis|HUD") int32 GetDetectionArcsShown() const { return LastDetectionArcs.Num(); }
	/** Prompt under the crosshair in the last frame (empty = none) and the E hold ring fill (tests). */
	UFUNCTION(BlueprintPure, Category = "Aegis|HUD") FString GetPromptText() const { return LastPromptText; }
	UFUNCTION(BlueprintPure, Category = "Aegis|HUD") float GetHoldFill() const { return LastHoldFill; }
	UFUNCTION(BlueprintPure, Category = "Aegis|HUD") TArray<float> GetDetectionArcFills() const;
	/** Hit marker alpha now (0 = none) and its kind: 0 hit, 1 head, 2 kill, 3 weak point (tests). */
	UFUNCTION(BlueprintPure, Category = "Aegis|HUD") float GetHitMarkerAlpha() const;
	UFUNCTION(BlueprintPure, Category = "Aegis|HUD") int32 GetHitMarkerKind() const { return MarkerKind; }
	UFUNCTION(BlueprintPure, Category = "Aegis|HUD") float GetSpeedLinesShown() const { return LastSpeedLines; }
	UFUNCTION(BlueprintPure, Category = "Aegis|HUD") TArray<FLinearColor> GetDetectionArcColors() const;

protected:
	virtual void BeginPlay() override;
	virtual void EndPlay(const EEndPlayReason::Type Reason) override;
	virtual void DrawHUD() override;

	void BindEvents(AAegisPlayerCharacter* Player);
	void DrawOverdrive(const AAegisPlayerCharacter* Player);
	/** Review 14.12 #4: dark red screen + "signal lost" while the player is dead (until the respawn). */
	void DrawDeathScreen(const AAegisPlayerCharacter* Player);
	/** GDD §7.1 "Kesme": black card while Vural types his message (AAegisHelipadScene). True = drawn, the HUD stays hidden. */
	bool DrawCutCard();
	/** GDD 7.3: the boat scene (bars, fade, visor). True = nothing else is drawn. */
	bool DrawBoatScene();
	/** Bars, cards, black and subtitles of a cutscene from data (AAegisStoryScene). */
	bool DrawStoryScene();
	/** "Hold to skip" of the running scene (FAegisHoldSkip). */
	void DrawSkipHint();
	/** GDD §7.2: frost on the visor edges and the breath fogging it in the cold (AAegisSnowfall). */
	void DrawVisorCold();
	/** GDD §18.1: downed screen (bleed-out ring, Emre coming / reviving), supply lock edge glow, Emre's revive status. */
	void DrawAssist(const AAegisPlayerCharacter* Player);
	UPROPERTY(Transient) TObjectPtr<class UTexture2D> VisorFrostTex;
	UPROPERTY(Transient) TObjectPtr<class UTexture2D> VisorBreathTex;
	bool bVisorTexLoaded = false;
	double DeathShownAt = -1.0;
	void DrawCrosshair(const class AAegisWeaponBase* Weapon);
	void DrawChronoAndDash(const AAegisPlayerCharacter* Player);
	void DrawStyle();
	void DrawSubtitles();
	void DrawBosses();
	/** GDD §18.2: cinema bars and name card. True while the scene owns the screen (no other HUD then). */
	bool DrawBossIntro();
	/** GDD §7.1: cinema bars and the trigger prompt of the boss death scene. True while it runs. */
	bool DrawBossDeath();
	void DrawThermal(const class AAegisWeaponBase* Weapon);
	void DrawObjectiveMarkers();
	/** GDD §18.3: the laser grid objective (line, strip pips, what Emre does) and the ring over his terminal. */
	void DrawHackObjective();
	/** The goal line of UAegisObjectiveSubsystem (storm, mirrors, server defence, drill pit). */
	void DrawObjectiveLine();
	/** One goal as a hologram panel; Parts > 1 splits the bar (laser strips). */
	void DrawObjective(const struct FAegisObjective& Goal, int32 Parts);
	/** Small glass tag for a mark in the world: words, then a value. At = its middle; bAbove = it stands on At. */
	void DrawTag(const FVector2D& At, const FString& Words, const FString& Value, const FLinearColor& Accent, bool bAbove = false);
	/** Where a place in the world is on the screen; false = held at the edge, Dir then points to it. */
	bool PlaceOnScreen(const FVector& Place, float Margin, FVector2D& Out, FVector2D& Dir) const;
	void DrawRoleIcons();
	void DrawUpgradeBanner(const AAegisPlayerCharacter* Player);
	void DrawGloryIcons(const AAegisPlayerCharacter* Player);
	/** GDD §18.8: spinning diamond with the key glyph and the time ring; Lock 0..1 = far -> in reach, Time 0..1 (< 0 = no ring). */
	void DrawExecutionMarker(const FVector2D& At, float Lock, float Time, const FLinearColor& Tint, const FString& Key);
	TWeakObjectPtr<AAegisEnemyBase> LockedEnemy;
	double LockStart = -10.0;
	bool bLastMarkerOnEdge = false;
	/** Stat panel of the workbench screen (screen pixels, S = UI scale). */
	void DrawStatPreview(const AAegisWorkbench* Bench, float X0, float X1, float Y0, float Y1, float S);
	int32 LastBenchTab = INDEX_NONE;
	int32 LastBenchSelection = INDEX_NONE;
	double BenchTabShownAt = -10.0;
public:
	/** Last drawn subtitle strings / role icon count (tests). */
	UFUNCTION(BlueprintPure, Category = "Aegis|HUD") TArray<FString> GetLastSubtitleTexts() const { return LastSubtitleTexts; }
	UFUNCTION(BlueprintPure, Category = "Aegis|HUD") int32 GetLastRoleIconCount() const { return LastRoleIconCount; }
	UFUNCTION(BlueprintPure, Category = "Aegis|HUD") int32 GetLastStatLineCount() const { return LastStatLineCount; }
	UFUNCTION(BlueprintPure, Category = "Aegis|HUD") int32 GetLastGloryIconCount() const { return LastGloryIconCount; }
	/** The last execution marker was an arrow at the screen edge (tests). */
	UFUNCTION(BlueprintPure, Category = "Aegis|HUD") bool IsLastGloryMarkerOnEdge() const { return bLastMarkerOnEdge; }
	UFUNCTION(BlueprintPure, Category = "Aegis|HUD") FString GetLastBannerText() const { return LastBannerText; }
	UFUNCTION(BlueprintPure, Category = "Aegis|HUD") FString GetLastObjectiveText() const { return LastObjectiveText; }
	/** Loot card on the screen, e.g. "CACHE OPENED | NANO-ALLOY +3". */
	UFUNCTION(BlueprintPure, Category = "Aegis|HUD") FString GetLastCardText() const { return LastCardText; }
	/** A cutscene owns the screen: key hints and cards stay away (set while drawing). */
	bool IsSceneOnScreen() const { return bSceneOnScreen; }
	/** How far the panels hang behind the camera now (1080p pixels). */
	UFUNCTION(BlueprintPure, Category = "Aegis|HUD") FVector2D GetPanelLag() const { return HoloPos * HoloScale; }
protected:
	TArray<FString> LastSubtitleTexts;
	int32 LastRoleIconCount = 0;
	int32 LastStatLineCount = 0;
	int32 LastGloryIconCount = 0;
	FString LastBannerText;
	FString LastObjectiveText;
	float BossBarsBottom = 0.f;
	bool bSceneOnScreen = false;
	double CutSentAt = -1.0;
	void DrawBossBar(class UAegisBossComponent* B, float& Y);
	/** Returns the top edge of the block (pickup messages stack above it). */
	float DrawVitals(const AAegisPlayerCharacter* Player);
	void DrawAmmo(const class AAegisWeaponBase* Weapon, const class UAegisWeaponInventoryComponent* Inventory);
	void DrawPickups(float VitalsTop);
	// ---------- GDD §21.12 hologram panels (AegisHUDPanels.cpp) ----------
	/** Springs of the panels: camera turn, movement, landing, shots; and the trails of the bars. */
	void UpdateHoloMotion(const AAegisPlayerCharacter* Player);
	/** Runs Draw inside a plane tilted around Pivot (pixels). Follow = how much of the lag it takes. While a hit rings it is drawn three times (colour ghosts): Draw must not change state. */
	void HoloPanel(const FVector2D& Pivot, float Yaw, float Pitch, float Follow, TFunctionRef<void(struct FAegisHolo&)> Draw);
	void DrawPickupRows(struct FAegisHolo& H, float Y);
	/** Key cap + words; "[E] Lights off". Hold 0..1 fills the cap. */
	void DrawKeyPrompt(const FString& Full, float CentreX, float Y, float Hold, const FLinearColor& Accent, float Big = 1.f);
	/** Card at the right: what a cache gave, a new weapon. */
	void DrawHudCards(const AAegisPlayerCharacter* Player);
	// The canvas text of AHUD, in the condensed font of the menus (sharp at any size).
	void GetTextSize(const FString& Text, float& OutWidth, float& OutHeight, UFont* Font = nullptr, float Scale = 1.f) const;
	void DrawText(const FString& Text, const FLinearColor& TextColor, float ScreenX, float ScreenY, UFont* Font = nullptr, float Scale = 1.f);
	void DrawDetectionArcs();
	/** GDD §21.7: the enemy Emre has just called out, for UAegisCompanionTuning::MarkTime (an arrow at the edge when it is off screen). */
	void DrawCompanionMark();
	/** For tests: 0 nothing, 1 over the enemy, 2 arrow at the edge. */
	UPROPERTY(BlueprintReadOnly, Category = "Aegis|HUD", meta = (AllowPrivateAccess = "true")) int32 LastCompanionMark = 0;
	void DrawPrompts(const AAegisPlayerCharacter* Player);
	/** GDD 21.8: frozen by Frost - the key and the blows left. True while the ice holds. */
	bool DrawFrozen(const AAegisPlayerCharacter* Player);
	/** A thick arc around Centre; angles in degrees, 0 = straight down, positive = to the player's right. */
	void DrawArc(const FVector2D& Centre, float Radius, float FromDeg, float ToDeg, float Thickness, const FLinearColor& Color, int32 Segments);
	FString PickupMessageText(const FAegisHUDPickupMessage& Message) const;
	float Now() const;
	float UIScale() const;

	UFUNCTION() void HandlePlateLost(int32 PlatesLeft);
	UFUNCTION() void HandlePlayerDamaged(const FAegisDamageResult& Result);
	/** Edge flash, low health edge, visor crack and glitch (under the HUD elements). */
	void DrawHurtScreen(const AAegisPlayerCharacter* Player);
	/** Arcs around the crosshair pointing at the attackers. */
	void DrawDamageArrows(const AAegisPlayerCharacter* Player);
	UFUNCTION() void HandleHitConfirmed(const FAegisDamageResult& Result, AAegisEnemyBase* Enemy, EAegisHitKind Kind);
	void DrawHitMarker();
	/** GDD §4.11 workbench menu (while a bench is open). */
	void DrawWorkbench();
	void DrawMovementFx(const AAegisPlayerCharacter* Player);
	UFUNCTION() void HandleLootCollected(EAegisLootType Type, AAegisPickup* Pickup);
	UFUNCTION() void HandleStashOpened(class AAegisStash* Stash);

	/** DA_HUD: all sizes, colours, times and texts. */
	UPROPERTY(EditDefaultsOnly, Category = "Aegis|HUD")
	TObjectPtr<UAegisHUDData> HUDData;

	/** WBP_HelmetFrame. */
	UPROPERTY(EditDefaultsOnly, Category = "Aegis|Helmet")
	TSubclassOf<UUserWidget> HelmetFrameClass;

	/** GDD §4.3: helmet frame opacity 15 %. */
	UPROPERTY(EditDefaultsOnly, Category = "Aegis|Helmet", meta = (ClampMin = "0", ClampMax = "1"))
	float HelmetFrameOpacity = 0.15f;

	UPROPERTY(Transient)
	TObjectPtr<UUserWidget> HelmetFrame;

private:
	struct FHudCard { FString Title, Name, Amount, Note; FLinearColor Color = FLinearColor::White; EAegisLootType Sign = EAegisLootType::NanoFragment; TWeakObjectPtr<class UTexture2D> Shape; float Start = -1.f; };
	TArray<FHudCard> HudCards;
	FString LastCardText, PromptShown, ObjectiveShown;
	int32 KnownWeapons = -1, HoloShots = 0, HoloRank = 0;
	float HudStartedAt = 0.f, PromptAt = -100.f, PromptSeenAt = -100.f, ObjectiveAt = -100.f, HoloShotAt = -100.f, HoloGunAt = -100.f, HoloRankAt = -100.f;
	float ChronoBusyAt = 0.f, ChronoReadyAt = -100.f, DashBusyAt = 0.f, HealedAt = -100.f;
	bool bChronoWasReady = true, bHoloReady = false;
	double HoloTime = 0.0;
	FRotator HoloLook = FRotator::ZeroRotator;
	FVector2D HoloTurn = FVector2D::ZeroVector, HoloPos = FVector2D::ZeroVector, HoloVel = FVector2D::ZeroVector;
	float HoloDepth = 0.f, HoloDepthVel = 0.f, HoloFall = 0.f, HoloStride = 0.f, HoloScale = 1.f;
	TWeakObjectPtr<const class AAegisWeaponBase> HoloGun;
	float HealthTrail = 0.f, TrailHold = 0.f, LastHealthSeen = 0.f;
	struct FBossTrail { float Value = 0.f, Last = 0.f, Hold = 0.f, HitAt = -100.f, SeenAt = -1.f; };
	TMap<TWeakObjectPtr<class UAegisBossComponent>, FBossTrail> BossTrails;

	TArray<FAegisHUDPickupMessage> PickupMessages;   // newest first

	TWeakObjectPtr<AAegisPlayerCharacter> BoundPlayer;
	bool bLootBound = false;
	float PlateLostStart = -1000.f;
	int32 PlateLostIndex = -1;
	struct FDamageArrow { TWeakObjectPtr<AActor> Source; FVector Location; float Start = 0.f; };
	TArray<FDamageArrow> DamageArrows;   // newest last
	float HurtFlashStart = -1000.f;
	float HurtFlashStrength = 0.f;
	bool bHurtFlashArmor = false;
	float VisorCrackStart = -1000.f;
	int32 VisorCrackVariant = 0;
	float VisorGlitchStart = -1000.f;
	float LastHurtFlash = 0.f;
	int32 LastDamageArrows = 0;
	float LastDamageArrowAngle = 0.f;
	float LastLowHealthEdge = 0.f;
	float LastVisorCrack = 0.f;

	FString LastAmmoText;
	int32 ShownSlot = INDEX_NONE;
	double SlotShownAt = -100.0;
	FString LastVitalsText;
	float LastCrosshairGap = 0.f;
	float MarkerStart = -100.f;
	float MarkerDuration = 0.f;
	int32 MarkerKind = 0;
	float LastSpeedLines = 0.f;
	float LastChronoFill = 0.f;
	int32 LastPlatesShown = 0;
	int32 LastDashShown = 0;
	bool bLastPlateLostShown = false;
	bool bLastLowHealth = false;
	bool bLastOverdriveTint = false;
	TArray<TPair<float, FLinearColor>> LastDetectionArcs;
	FString LastPromptText;
	float LastHoldFill = 0.f;
};
