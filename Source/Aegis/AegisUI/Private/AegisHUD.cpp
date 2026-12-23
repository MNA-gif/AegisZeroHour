// GDD §12 HUD, GDD §4.3 Armor feedback (helmet frame, PLATE LOST) · AAegisHUD, GDD §4.9 detection arcs, GDD §4.1 / §4.9 F / E prompts

#include "AegisHUD.h"
#include "Combat/AegisPlayerFreezeComponent.h"
#include "Story/AegisHelipadScene.h"
#include "Story/AegisBoatScene.h"
#include "Data/AegisSaveSubsystem.h"
#include "Data/AegisBoatSceneData.h"
#include "Story/AegisStoryScene.h"
#include "Abilities/GA_GloryKill.h"
#include "AegisHUDData.h"
#include "AegisHoloCanvas.h"
#include "AegisGameplayTags.h"
#include "Data/AegisEnemyData.h"
#include "AegisUI.h"
#include "Blueprint/UserWidget.h"
#include "AegisPlayerCharacter.h"
#include "AegisCharacterMovementComponent.h"
#include "Combat/AegisChronoComponent.h"
#include "Data/AegisCombatTuning.h"
#include "Data/AegisMovementTuning.h"
#include "Data/AegisWeaponData.h"
#include "Loot/AegisLootSubsystem.h"
#include "Weapons/AegisWeaponBase.h"
#include "Weapons/AegisFPRigComponent.h"
#include "Combat/AegisStyleSubsystem.h"
#include "Combat/AegisSubtitleSubsystem.h"
#include "Economy/AegisWorkbench.h"
#include "Economy/AegisEconomySubsystem.h"
#include "Data/AegisFeelTuning.h"
#include "Weapons/AegisWeaponInventoryComponent.h"
#include "Enemies/AegisEnemyBase.h"
#include "Enemies/AegisBossComponent.h"
#include "Combat/AegisHoldSkip.h"
#include "Enemies/AegisBossIntro.h"
#include "Enemies/AegisBossDeath.h"
#include "CanvasItem.h"
#include "Kismet/GameplayStatics.h"
#include "Sound/SoundBase.h"
#include "Environment/AegisHackBarrier.h"
#include "Fonts/SlateFontInfo.h"
#include "Interaction/AegisHackTerminal.h"
#include "Interaction/AegisObjectiveMarker.h"
#include "Interaction/AegisObjectiveSubsystem.h"
#include "Data/AegisAccessibilitySettings.h"
#include "Data/AegisBossData.h"
#include "Enemies/AegisDetectionComponent.h"
#include "Components/CapsuleComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "EngineUtils.h"
#include "Engine/Canvas.h"
#include "Engine/Engine.h"
#include "Engine/Font.h"
#include "Engine/Texture2D.h"
#include "Environment/AegisSnowfall.h"
#include "Companion/AegisPlayerAssistComponent.h"
#include "Companion/AegisCompanion.h"
#include "Data/AegisCompanionTuning.h"
#include "Engine/World.h"

float AAegisHUD::Now() const
{
	// Real time: Chrono slows the world, the HUD keeps its own pace.
	return GetWorld() ? GetWorld()->GetRealTimeSeconds() : 0.f;
}

float AAegisHUD::UIScale() const
{
	return Canvas ? Canvas->ClipY / 1080.f : 1.f;
}

void AAegisHUD::GetTextSize(const FString& Text, float& OutWidth, float& OutHeight, UFont* Font, float Scale) const
{
	const FVector2D Size = FAegisHolo::Measure(Text, Scale * (GEngine && Font == GEngine->GetLargeFont() ? 16.f : 13.f), 20.f);
	OutWidth = Size.X; OutHeight = Size.Y;
}

void AAegisHUD::DrawText(const FString& Text, const FLinearColor& TextColor, float ScreenX, float ScreenY, UFont* Font, float Scale)
{
	FCanvasTextItem Item(FVector2D(ScreenX, ScreenY), FText::FromString(Text), FAegisHolo::Font(Scale * (GEngine && Font == GEngine->GetLargeFont() ? 16.f : 13.f), 20.f), TextColor);
	Item.BlendMode = SE_BLEND_Translucent;
	Item.EnableShadow(FLinearColor(0.f, 0.f, 0.f, 0.6f * TextColor.A), FVector2D(1.f, 1.f));
	Canvas->DrawItem(Item);
}

void AAegisHUD::BeginPlay()
{
	Super::BeginPlay();

	APlayerController* PC = GetOwningPlayerController();
	if (!HUDData)
	{
		UE_LOG(LogAegisUI, Warning, TEXT("%s: HUDData (DA_HUD) is not set; only the helmet frame is shown."), *GetName());
	}
	if (!PC || !HelmetFrameClass)
	{
		UE_LOG(LogAegisUI, Warning, TEXT("%s: no owning player or HelmetFrameClass is not set."), *GetName());
		return;
	}

	HelmetFrame = CreateWidget<UUserWidget>(PC, HelmetFrameClass);
	if (HelmetFrame)
	{
		HelmetFrame->SetRenderOpacity(HelmetFrameOpacity);
		HelmetFrame->SetVisibility(ESlateVisibility::HitTestInvisible);
		HelmetFrame->AddToViewport(/*ZOrder*/ 100);
		UE_LOG(LogAegisUI, Log, TEXT("Helmet frame shown at opacity %.2f"), HelmetFrameOpacity);
	}
}

void AAegisHUD::EndPlay(const EEndPlayReason::Type Reason)
{
	if (AAegisPlayerCharacter* Player = BoundPlayer.Get())
	{
		Player->OnArmorPlateLost.RemoveDynamic(this, &AAegisHUD::HandlePlateLost);
	}
	if (UAegisLootSubsystem* Loot = GetWorld() ? GetWorld()->GetSubsystem<UAegisLootSubsystem>() : nullptr)
	{
		Loot->OnLootCollected.RemoveDynamic(this, &AAegisHUD::HandleLootCollected);
	}
	if (UAegisEconomySubsystem* E = UAegisEconomySubsystem::Get(this)) { E->OnStashOpened.RemoveDynamic(this, &AAegisHUD::HandleStashOpened); }
	Super::EndPlay(Reason);
}

void AAegisHUD::BindEvents(AAegisPlayerCharacter* Player)
{
	// The pawn can arrive after the HUD (and change on respawn): bind when it shows up.
	if (Player != BoundPlayer.Get())
	{
		if (AAegisPlayerCharacter* Old = BoundPlayer.Get())
		{
			Old->OnArmorPlateLost.RemoveDynamic(this, &AAegisHUD::HandlePlateLost);
			Old->OnHitConfirmed.RemoveDynamic(this, &AAegisHUD::HandleHitConfirmed);
			Old->OnDamaged.RemoveDynamic(this, &AAegisHUD::HandlePlayerDamaged);
		}
		if (Player)
		{
			Player->OnDamaged.AddUniqueDynamic(this, &AAegisHUD::HandlePlayerDamaged);
			Player->OnArmorPlateLost.AddUniqueDynamic(this, &AAegisHUD::HandlePlateLost);
			Player->OnHitConfirmed.AddUniqueDynamic(this, &AAegisHUD::HandleHitConfirmed);
		}
		BoundPlayer = Player;
	}
	if (!bLootBound)
	{
		if (UAegisLootSubsystem* Loot = GetWorld() ? GetWorld()->GetSubsystem<UAegisLootSubsystem>() : nullptr)
		{
			Loot->OnLootCollected.AddUniqueDynamic(this, &AAegisHUD::HandleLootCollected);
			if (UAegisEconomySubsystem* E = UAegisEconomySubsystem::Get(this)) { E->OnStashOpened.AddUniqueDynamic(this, &AAegisHUD::HandleStashOpened); }
			bLootBound = true;
		}
	}
}

void AAegisHUD::HandleHitConfirmed(const FAegisDamageResult& Result, AAegisEnemyBase* /*Enemy*/, EAegisHitKind HitKind)
{
	const AAegisPlayerCharacter* Player = BoundPlayer.Get();
	const UAegisFeelTuning* Feel = Player ? Player->GetFeelTuning() : GetDefault<UAegisFeelTuning>();
	// Marker kinds: 0 hit, 1 head, 2 kill, 3 weak point, 4 armor. A stronger marker is never replaced by a weaker one while it shows.
	const int32 Kind = Result.bKilled ? 2 : HitKind == EAegisHitKind::WeakPoint ? 3 : Result.bHeadshot ? 1 : HitKind == EAegisHitKind::Armor ? 4 : 0;
	static const int32 Rank[5] = { 1, 3, 5, 4, 2 };
	if (Rank[Kind] < Rank[MarkerKind] && Now() - MarkerStart < MarkerDuration)
	{
		return;
	}
	MarkerKind = Kind;
	MarkerStart = Now();
	MarkerDuration = Result.bKilled ? Feel->KillMarkerTime : Feel->MarkerTime;
}

float AAegisHUD::GetHitMarkerAlpha() const
{
	if (MarkerDuration <= 0.f)
	{
		return 0.f;
	}
	return FMath::Clamp(1.f - (Now() - MarkerStart) / MarkerDuration, 0.f, 1.f);
}

void AAegisHUD::DrawHitMarker()
{
	const float Alpha = GetHitMarkerAlpha();
	if (Alpha <= 0.f)
	{
		return;
	}
	const AAegisPlayerCharacter* Player = BoundPlayer.Get();
	const UAegisFeelTuning* Feel = Player ? Player->GetFeelTuning() : GetDefault<UAegisFeelTuning>();
	FLinearColor Color = Feel->MarkerColor;
	float Size = 11.f;
	switch (MarkerKind)
	{
	case 1: Color = Feel->HeadshotMarkerColor; Size = 13.f; break;
	case 2: Color = Feel->KillMarkerColor; Size = 17.f; break;
	case 3: Color = Feel->WeakPointMarkerColor; Size = 15.f; break;
	case 4: Color = Feel->ArmorMarkerColor; Size = 10.f; break;
	default: break;
	}
	Color.A *= Alpha;
	const float S = UIScale();
	const FVector2D Centre(Canvas->ClipX * 0.5f, Canvas->ClipY * 0.5f);
	// Four diagonal ticks; they open a little as the marker fades (a pop).
	const float Pop = 1.f + (1.f - Alpha) * 0.5f;
	const float Inner = (LastCrosshairGap + 6.f * S) * Pop;
	const float Outer = Inner + Size * S;
	const FVector2D Dirs[4] = { {1, 1}, {-1, 1}, {1, -1}, {-1, -1} };
	for (const FVector2D& D : Dirs)
	{
		const FVector2D N = D.GetSafeNormal();
		DrawLine(Centre.X + N.X * Inner, Centre.Y + N.Y * Inner, Centre.X + N.X * Outer, Centre.Y + N.Y * Outer, Color, MarkerKind == 2 ? 3.f * S : 2.f * S);
	}
}

void AAegisHUD::DrawMovementFx(const AAegisPlayerCharacter* Player)
{
	// Speed lines: streaks from the screen edge toward the centre; the dash adds a coloured streak sweep (GDD §4.2 feel).
	const UAegisFeelTuning* Feel = Player->GetFeelTuning();
	if (!Feel || !Feel->bSpeedLines)
	{
		LastSpeedLines = 0.f;
		return;
	}
	const float Lines = FMath::Max(Player->GetSpeedLines(), Player->GetDashStreak());
	LastSpeedLines = Lines;
	if (Lines < 0.02f)
	{
		return;
	}
	const float Dash = Player->GetDashStreak();
	const FVector2D Centre(Canvas->ClipX * 0.5f, Canvas->ClipY * 0.5f);
	const float Reach = FMath::Min(Canvas->ClipX, Canvas->ClipY) * 0.5f;
	const int32 Count = 24;
	for (int32 i = 0; i < Count; ++i)
	{
		// Stable pseudo-random per line, re-rolled several times a second so the lines flicker.
		const uint32 Seed = static_cast<uint32>(i * 7919 + FMath::FloorToInt(Now() * 24.f) * 104729);
		FRandomStream Rand(Seed);
		const float Angle = Rand.FRand() * 2.f * PI;
		const float R0 = Reach * (1.0f - 0.18f * Lines * (0.4f + Rand.FRand()));
		const float R1 = Reach * (1.55f + Rand.FRand() * 0.3f);
		const FVector2D Dir(FMath::Cos(Angle), FMath::Sin(Angle) * (Canvas->ClipY / Canvas->ClipX));
		FLinearColor C = FMath::Lerp(FLinearColor(1.f, 1.f, 1.f, 0.0f), Feel->DashStreakColor, Dash);
		C.A = (0.10f + 0.30f * Rand.FRand()) * Lines;
		if (Dash <= 0.f) { C = FLinearColor(0.85f, 0.95f, 1.f, C.A); }
		DrawLine(Centre.X + Dir.X * R0, Centre.Y + Dir.Y * R0, Centre.X + Dir.X * R1, Centre.Y + Dir.Y * R1, C, 1.5f);
	}
}

void AAegisHUD::HandlePlateLost(int32 PlatesLeft)
{
	PlateLostStart = Now();
	PlateLostIndex = PlatesLeft;   // the plate right after the ones still full
	VisorCrackStart = Now();
	VisorCrackVariant = FMath::RandRange(0, 3);   // flipped in x / y: four looks from one texture
	if (PlatesLeft <= 0) { VisorGlitchStart = Now(); }
}

void AAegisHUD::HandlePlayerDamaged(const FAegisDamageResult& Result)
{
	if (Result.bBlocked || Result.IncomingDamage <= 0.f || !HUDData)
	{
		return;
	}
	const float T = Now();
	// A weak hit does not dim a strong flash that is still on screen.
	const float Left = HurtFlashStrength * FMath::Clamp(1.f - (T - HurtFlashStart) / HUDData->HurtFlashTime, 0.f, 1.f);
	const float Strength = FMath::Lerp(HUDData->HurtFlashMinStrength, 1.f, FMath::Clamp(Result.IncomingDamage / HUDData->HurtFlashFullDamage, 0.f, 1.f));
	HurtFlashStrength = FMath::Max(Left, Strength);
	HurtFlashStart = T;
	bHurtFlashArmor = Result.ArmorDamage > Result.HealthDamage;

	AActor* Source = Result.Instigator.Get();
	if (!Source || Source == GetOwningPawn())
	{
		return;
	}
	for (FDamageArrow& A : DamageArrows)
	{
		if (A.Source.Get() == Source)
		{
			A.Start = T;
			A.Location = Source->GetActorLocation();
			return;
		}
	}
	DamageArrows.Add({ Source, Source->GetActorLocation(), T });
	if (DamageArrows.Num() > HUDData->MaxDamageArrows) { DamageArrows.RemoveAt(0); }
}

void AAegisHUD::DrawHurtScreen(const AAegisPlayerCharacter* Player)
{
	const UAegisHUDData& D = *HUDData;
	const float T = Now();
	const float W = Canvas->ClipX, H = Canvas->ClipY;
	auto Edge = [&](const FLinearColor& C, float Alpha)
	{
		if (Alpha <= 0.005f) { return; }
		FLinearColor Col = C;
		Col.A *= Alpha;
		if (D.HurtEdgeTexture) { DrawTexture(D.HurtEdgeTexture, 0.f, 0.f, W, H, 0.f, 0.f, 1.f, 1.f, Col, BLEND_Translucent); }
		else
		{
			const float B = H * 0.08f;   // no texture: four bars
			DrawRect(Col, 0.f, 0.f, W, B); DrawRect(Col, 0.f, H - B, W, B); DrawRect(Col, 0.f, B, B, H - 2.f * B); DrawRect(Col, W - B, B, B, H - 2.f * B);
		}
	};
	// Low health: red edge beating with the heart.
	const float Low = Player->GetLowHealthAlpha();
	LastLowHealthEdge = Low * FMath::Lerp(D.LowHealthEdgeRest, 1.f, Player->GetHeartbeatPulse());
	Edge(D.LowHealthEdgeColor, LastLowHealthEdge);
	// Hit flash, fast in and out (squared fall-off).
	const float FlashT = FMath::Clamp((T - HurtFlashStart) / D.HurtFlashTime, 0.f, 1.f);
	LastHurtFlash = HurtFlashStrength * (1.f - FlashT) * (1.f - FlashT);
	Edge(bHurtFlashArmor ? D.HurtArmorFlashColor : D.HurtHealthFlashColor, LastHurtFlash);
	// Visor crack after a broken plate.
	const float CrackT = (T - VisorCrackStart) / D.VisorCrackTime;
	LastVisorCrack = (CrackT >= 0.f && CrackT < 1.f) ? 1.f - CrackT * CrackT : 0.f;
	if (D.VisorCrackTexture && LastVisorCrack > 0.005f)
	{
		FLinearColor C = D.VisorCrackColor;
		C.A *= LastVisorCrack;
		const bool bFlipX = (VisorCrackVariant & 1) != 0, bFlipY = (VisorCrackVariant & 2) != 0;
		DrawTexture(D.VisorCrackTexture, 0.f, 0.f, W, H, bFlipX ? 1.f : 0.f, bFlipY ? 1.f : 0.f, bFlipX ? -1.f : 1.f, bFlipY ? -1.f : 1.f, C, BLEND_Translucent);
	}
	// Last plate gone: short interference bars over the visor.
	const float GlitchT = (T - VisorGlitchStart) / FMath::Max(0.01f, D.VisorGlitchTime);
	if (GlitchT >= 0.f && GlitchT < 1.f)
	{
		FRandomStream Rand(FMath::FloorToInt(T * 30.f));
		for (int32 i = 0; i < 7; ++i)
		{
			FLinearColor C = D.VisorGlitchColor;
			C.A *= (1.f - GlitchT) * (0.4f + 0.6f * Rand.FRand());
			DrawRect(C, Rand.FRandRange(-0.1f, 0.1f) * W, Rand.FRand() * H, W * Rand.FRandRange(0.6f, 1.2f), H * Rand.FRandRange(0.004f, 0.025f));
		}
	}
}

void AAegisHUD::DrawDamageArrows(const AAegisPlayerCharacter* Player)
{
	const UAegisHUDData& D = *HUDData;
	const float T = Now();
	DamageArrows.RemoveAll([&](const FDamageArrow& A) { return T - A.Start >= D.DamageArrowTime; });
	LastDamageArrows = DamageArrows.Num();
	if (DamageArrows.Num() == 0) { return; }
	const float S = UIScale();
	const FVector2D Centre(Canvas->ClipX * 0.5f, Canvas->ClipY * 0.5f);
	const float ViewYaw = Player->GetControlRotation().Yaw;
	for (FDamageArrow& A : DamageArrows)
	{
		if (const AActor* Src = A.Source.Get()) { A.Location = Src->GetActorLocation(); }   // follows the attacker
		const FVector To = A.Location - Player->GetActorLocation();
		const float Rel = FRotator::NormalizeAxis(To.Rotation().Yaw - ViewYaw);   // + = to the right
		LastDamageArrowAngle = Rel;
		const float Deg = 180.f - Rel;   // DrawArc: 0 = down, 180 = up
		const float Life = FMath::Clamp((T - A.Start) / D.DamageArrowTime, 0.f, 1.f);
		const float Alpha = Life < 0.6f ? 1.f : 1.f - (Life - 0.6f) / 0.4f;
		FLinearColor Glow = D.DamageArrowColor; Glow.A *= 0.3f * Alpha;
		FLinearColor Core = D.DamageArrowColor; Core.A *= Alpha;
		const float R = D.DamageArrowRadius * S;
		DrawArc(Centre, R, Deg - D.DamageArrowHalfAngle, Deg + D.DamageArrowHalfAngle, D.DamageArrowThickness * 2.2f * S, Glow, 24);
		DrawArc(Centre, R, Deg - D.DamageArrowHalfAngle * 0.8f, Deg + D.DamageArrowHalfAngle * 0.8f, D.DamageArrowThickness * S, Core, 24);
	}
}

void AAegisHUD::HandleLootCollected(EAegisLootType Type, AAegisPickup* /*Pickup*/)
{
	const float MessageTime = HUDData ? HUDData->PickupMessageTime : 2.f;
	const float T = Now();
	for (int32 i = 0; i < PickupMessages.Num(); ++i)
	{
		if (PickupMessages[i].Type == Type && T - PickupMessages[i].StartTime < MessageTime)
		{
			FAegisHUDPickupMessage Message = PickupMessages[i];
			++Message.Count;
			Message.StartTime = T;
			PickupMessages.RemoveAt(i);
			PickupMessages.Insert(Message, 0);
			return;
		}
	}
	FAegisHUDPickupMessage Message;
	Message.Type = Type;
	Message.Count = 1;
	Message.StartTime = T;
	PickupMessages.Insert(Message, 0);
	const int32 MaxMessages = HUDData ? HUDData->MaxPickupMessages : 4;
	if (PickupMessages.Num() > MaxMessages)
	{
		PickupMessages.SetNum(MaxMessages);
	}
}

FString AAegisHUD::PickupMessageText(const FAegisHUDPickupMessage& Message) const
{
	const FText* Name = HUDData ? HUDData->PickupNames.Find(Message.Type) : nullptr;
	FString Text = Name ? Name->ToString() : UEnum::GetDisplayValueAsText(Message.Type).ToString();
	if (Message.Count > 1)
	{
		Text += FString::Printf(TEXT(" x%d"), Message.Count);
	}
	return Text;
}

TArray<FString> AAegisHUD::GetPickupMessages() const
{
	TArray<FString> Out;
	const float MessageTime = HUDData ? HUDData->PickupMessageTime : 2.f;
	for (const FAegisHUDPickupMessage& Message : PickupMessages)
	{
		if (Now() - Message.StartTime < MessageTime)
		{
			Out.Add(PickupMessageText(Message));
		}
	}
	return Out;
}

void AAegisHUD::DrawHUD()
{
	Super::DrawHUD();
	AAegisPlayerCharacter* Player = Cast<AAegisPlayerCharacter>(GetOwningPawn());
	BindEvents(Player);
	if (!Canvas || !HUDData || !Player)
	{
		LastAmmoText.Reset();
		LastVitalsText.Reset();
		return;
	}

	bSceneOnScreen = true;
	if (DrawBoatScene() || DrawStoryScene()) { return; }
	if (DrawCutCard())
	{
		return;
	}
	if (Player->IsDead())
	{
		DrawDeathScreen(Player);
		return;
	}
	DeathShownAt = -1.0;
	if (DrawBossIntro() || DrawBossDeath())
	{
		DrawSkipHint();
		DrawSubtitles();
		return;
	}
	bSceneOnScreen = false;
	DrawVisorCold();
	DrawHurtScreen(Player);
	if (AAegisWorkbench::GetOpenBench(this))
	{
		DrawWorkbench();
		return;
	}
	DrawOverdrive(Player);
	DrawAssist(Player);
	if (Player->GetAssist() && Player->GetAssist()->IsDowned())
	{
		DrawSubtitles();
		DrawDamageArrows(Player);
		return;
	}
	UpdateHoloMotion(Player);
	DrawMovementFx(Player);
	DrawDetectionArcs();
	DrawCompanionMark();
	const float VitalsTop = DrawVitals(Player);
	DrawPickups(VitalsTop);
	DrawChronoAndDash(Player);
	DrawStyle();
	DrawSubtitles();
	DrawBosses();
	DrawHackObjective();
	DrawObjectiveMarkers();
	DrawRoleIcons();
	DrawGloryIcons(Player);
	if (DrawFrozen(Player)) { LastAmmoText.Reset(); return; }   // inside the ice: nothing to aim, one thing to do
	DrawPrompts(Player);
	DrawUpgradeBanner(Player);
	DrawHudCards(Player);

	const UAegisWeaponInventoryComponent* Inventory = Player->GetWeaponInventory();
	const AAegisWeaponBase* Weapon = Inventory ? Inventory->GetCurrentWeapon() : nullptr;
	if (Weapon && Weapon->GetWeaponData())
	{
		DrawCrosshair(Weapon);
		DrawHitMarker();
		DrawAmmo(Weapon, Inventory);
		DrawThermal(Weapon);
	}
	else
	{
		LastAmmoText.Reset();
	}
	DrawDamageArrows(Player);
}

void AAegisHUD::DrawAssist(const AAegisPlayerCharacter* Player)
{
	const UAegisPlayerAssistComponent* A = Player->GetAssist();
	if (!A) { return; }
	const float W = Canvas->ClipX, H = Canvas->ClipY, S = H / 1080.f;
	const double T = GetWorld()->GetRealTimeSeconds();

	// Supply lock: a cold blue edge = "no damage now".
	if (A->GetSupplyGlow() > 0.01f)
	{
		const float G = A->GetSupplyGlow();
		if (HUDData && HUDData->HurtEdgeTexture)
		{
			DrawTexture(HUDData->HurtEdgeTexture, 0.f, 0.f, W, H, 0.f, 0.f, 1.f, 1.f, FLinearColor(0.3f, 0.7f, 1.f, 0.55f * G), BLEND_Translucent);
		}
		else
		{
			const float B = H * 0.03f;
			const FLinearColor C(0.35f, 0.75f, 1.f, 0.2f * G);
			DrawRect(C, 0.f, 0.f, W, B); DrawRect(C, 0.f, H - B, W, B); DrawRect(C, 0.f, B, B, H - 2.f * B); DrawRect(C, W - B, B, B, H - 2.f * B);
		}
	}

	if (A->IsDowned())
	{
		const float D = A->GetDownedAlpha();
		// Dark red tunnel closing in as the bleed-out runs.
		const float Bleed = 1.f - A->GetBleedOutFraction();
		if (HUDData && HUDData->HurtEdgeTexture)
		{
			// Soft edge texture, drawn larger than the screen early and tighter as the bleed-out runs.
			const float Grow = FMath::Lerp(0.35f, 0.f, Bleed) * W;
			const FLinearColor C(0.35f, 0.f, 0.f, 0.9f * D);
			DrawTexture(HUDData->HurtEdgeTexture, -Grow, -Grow * H / W, W + 2.f * Grow, H + 2.f * Grow * H / W, 0.f, 0.f, 1.f, 1.f, C, BLEND_Translucent);
			DrawTexture(HUDData->HurtEdgeTexture, 0.f, 0.f, W, H, 0.f, 0.f, 1.f, 1.f, FLinearColor(0.1f, 0.f, 0.f, 0.6f * D * Bleed), BLEND_Translucent);
		}
		DrawRect(FLinearColor(0.05f, 0.f, 0.f, 0.18f * D), 0.f, 0.f, W, H);
		if (A->IsHelped())
		{
			// Emre's face and the two hands own the picture: only a thin line at the bottom fills up.
			const float P = A->GetReviveProgress(), BW = 260.f * S, X = W * 0.5f - BW * 0.5f, Y = H - 70.f * S;
			DrawRect(FLinearColor(0.f, 0.f, 0.f, 0.45f), X, Y, BW, 3.f * S);
			DrawRect(FLinearColor(0.55f, 0.88f, 1.f, 0.95f), X, Y, BW * P, 3.f * S);
			return;
		}
		// GDD §21.12: ring of cells that burn away, the seconds inside, words on a band of glass under it.
		const bool bReviving = A->GetReviveProgress() > 0.f;
		const float Pulse = 0.75f + 0.25f * FMath::Sin(T * 6.0), Left = A->GetBleedOutFraction();
		const FLinearColor Red(1.f, 0.16f, 0.10f, 1.f), Cold(0.35f, 0.8f, 1.f, 1.f), Glass(0.03f, 0.f, 0.f, 0.72f), Clear(0.03f, 0.f, 0.f, 0.f);
		FAegisHolo Ui(Canvas, FVector2D(W * 0.5f, H * 0.52f), S);
		Ui.Tint = FLinearColor(1.f, 1.f, 1.f, D);
		constexpr int32 Cells = 30;
		for (int32 i = 0; i < Cells; ++i)
		{
			const float From = 180.f - 360.f * (i + 1) / Cells + 1.6f, F = FMath::Clamp(Left * Cells - i, 0.f, 1.f);
			Ui.Arc(FVector2D::ZeroVector, 62.f, From, From + 360.f / Cells - 3.2f, 9.f, FLinearColor(Red.R, Red.G, Red.B, 0.16f));
			if (F > 0.f) { Ui.Arc(FVector2D::ZeroVector, 62.f, From, From + 360.f / Cells - 3.2f, 9.f, FLinearColor(Red.R, Red.G, Red.B, F * (Left < 0.35f ? Pulse : 1.f))); }
		}
		if (bReviving) { Ui.Arc(FVector2D::ZeroVector, 76.f, 180.f - 360.f * A->GetReviveProgress(), 180.f, 4.f, Cold); }
		const FString Secs = FString::FromInt(FMath::CeilToInt(A->GetBleedOutLeft()));
		Ui.Text(Secs, 44.f, 0.f, -36.f, FLinearColor(1.f, 0.88f, 0.84f, 1.f), 1, 0.f, 0.7f);
		Ui.SlabFade(-420.f, 96.f, 420.f, 84.f, 0.f, Clear, Glass); Ui.SlabFade(0.f, 96.f, 420.f, 84.f, 0.f, Glass, Clear);
		const FLinearColor Line = bReviving ? Cold : Red;
		Ui.Line({ -320.f, 96.f }, { 0.f, 96.f }, 1.8f, FLinearColor(Line.R, Line.G, Line.B, 0.f), Line); Ui.Line({ 0.f, 96.f }, { 320.f, 96.f }, 1.8f, Line, FLinearColor(Line.R, Line.G, Line.B, 0.f));
		Ui.Text(TEXT("DOWN"), 30.f, 0.f, 100.f, Red, 1, 420.f, 0.6f);
		Ui.Text(bReviving ? TEXT("EMRE IS GETTING YOU UP") : TEXT("HOLD ON - EMRE IS COMING"), 17.f, 0.f, 144.f, FLinearColor(0.88f, 0.94f, 1.f, bReviving ? 1.f : Pulse), 1, 120.f, 0.2f);
		return;
	}

	// Emre's revive status stands in the vitals panel (DrawVitals).
}

void AAegisHUD::DrawVisorCold()
{
	float Frost = 0.f, Breath = 0.f;
	AAegisSnowfall::GetVisorCold(this, Frost, Breath);
	if (Frost <= 0.01f) { return; }
	if (!bVisorTexLoaded)
	{
		bVisorTexLoaded = true;   // made by Tools/Content/setup_ch2_ambience.py
		VisorFrostTex = LoadObject<UTexture2D>(nullptr, TEXT("/Game/Aegis/Textures/Ch2/T_VisorFrost.T_VisorFrost"));
		VisorBreathTex = LoadObject<UTexture2D>(nullptr, TEXT("/Game/Aegis/Textures/Ch2/T_VisorBreath.T_VisorBreath"));
	}
	if (VisorFrostTex)
	{
		DrawTexture(VisorFrostTex, 0.f, 0.f, Canvas->ClipX, Canvas->ClipY, 0.f, 0.f, 1.f, 1.f, FLinearColor(0.85f, 0.93f, 1.f, 0.55f * Frost), BLEND_Translucent);
	}
	if (VisorBreathTex && Breath > 0.01f)
	{
		DrawTexture(VisorBreathTex, 0.f, Canvas->ClipY * 0.45f, Canvas->ClipX, Canvas->ClipY * 0.55f, 0.f, 0.f, 1.f, 1.f, FLinearColor(0.9f, 0.95f, 1.f, 0.42f * Breath), BLEND_Translucent);
	}
}

TArray<float> AAegisHUD::GetDetectionArcFills() const
{
	TArray<float> Out;
	for (const TPair<float, FLinearColor>& Arc : LastDetectionArcs)
	{
		Out.Add(Arc.Key);
	}
	return Out;
}

TArray<FLinearColor> AAegisHUD::GetDetectionArcColors() const
{
	TArray<FLinearColor> Out;
	for (const TPair<float, FLinearColor>& Arc : LastDetectionArcs)
	{
		Out.Add(Arc.Value);
	}
	return Out;
}

void AAegisHUD::DrawPrompts(const AAegisPlayerCharacter* Player)
{
	const UAegisHUDData& D = *HUDData;
	LastPromptText.Reset();
	LastHoldFill = 0.f;
	FText Prompt;
	bool bExecution = false;
	if (UGA_GloryKill::FindTarget(Player))
	{
		bExecution = true;
		Prompt = D.GloryKillPromptText;
	}
	else if (Player->GetFocusedInteractable())
	{
		Prompt = FText::Format(D.InteractPromptFormat, Player->GetInteractPrompt());
		LastHoldFill = Player->GetInteractProgress();
	}
	else if (Player->GetStealthTakedownTarget())
	{
		bExecution = true;
		Prompt = D.TakedownPromptText;
	}
	if (Prompt.IsEmpty())
	{
		return;
	}
	const float S = UIScale();
	const FVector2D Centre(Canvas->ClipX * 0.5f, Canvas->ClipY * 0.5f);
	LastPromptText = Prompt.ToString();
	// GDD §18.8: executions have their marker on the enemy, no text under the crosshair.
	if (bExecution) { return; }
	DrawKeyPrompt(LastPromptText, Centre.X, Centre.Y + D.PromptOffsetY * S * 1.5f, LastHoldFill, D.HoloAccent);
}

bool AAegisHUD::DrawFrozen(const AAegisPlayerCharacter* Player)
{
	const UAegisPlayerFreezeComponent* Ice = UAegisPlayerFreezeComponent::Find(Player);
	if (!Ice || !Ice->IsFrozen()) { return false; }
	const float S = Canvas->ClipY / 1080.f, T = GetWorld()->GetRealTimeSeconds(), Hit = Ice->GetBlowPulse(), In = FMath::Clamp(Ice->GetIce() * 1.4f - 0.2f, 0.f, 1.f);
	if (In <= 0.f) { return true; }
	auto Tri = [this](const FVector2D& A, const FVector2D& B, const FVector2D& C, const FLinearColor& Col)
	{
		FCanvasTriangleItem Item(A, B, C, GWhiteTexture);
		Item.SetColor(Col);
		Item.BlendMode = SE_BLEND_Translucent;
		Canvas->DrawItem(Item);
	};
	const FVector2D Kick(FMath::Sin(T * 91.f) * 13.f * Hit * S, FMath::Cos(T * 77.f) * 9.f * Hit * S);
	const FVector2D At = FVector2D(Canvas->ClipX * 0.5f, Canvas->ClipY * 0.68f) + Kick;
	const float Beat = FMath::Pow(0.5f + 0.5f * FMath::Cos(T * 9.f), 3.f), R = (46.f + 5.f * Beat - 9.f * Hit) * S;
	const FLinearColor Frost(0.72f, 0.92f, 1.f, In), Deep(0.01f, 0.05f, 0.09f, 0.72f * In), White(1.f, 1.f, 1.f, In);
	// The key in a six-sided plate of ice.
	auto Hex = [&](float Rad, const FLinearColor& Col) { for (int32 i = 0; i < 6; ++i) { const float A = i * PI / 3.f, B = A + PI / 3.f; Tri(At, At + Rad * FVector2D(FMath::Cos(B), FMath::Sin(B)), At + Rad * FVector2D(FMath::Cos(A), FMath::Sin(A)), Col); } };
	Hex(R * 1.12f, FLinearColor(Frost.R, Frost.G, Frost.B, (0.55f + 0.45f * Beat) * In));
	Hex(R, Deep);
	// Blows left: long splinters on both sides and below; a struck one is a dark gap with a crack through it.
	const int32 N = Ice->GetBlowsNeeded(), Done = Ice->GetBlows();
	for (int32 i = 0; i < N; ++i)
	{
		const float X = (i - (N - 1) * 0.5f) * 74.f * S, W = 31.f * S, H = 21.f * S;
		const FVector2D C = At + FVector2D(X, R * 1.12f + 34.f * S + (i < Done ? 5.f * S : 0.f));
		const FVector2D L = C - FVector2D(W, 0), Rt = C + FVector2D(W, 0), U = C + FVector2D(-W * 0.35f, -H), D = C + FVector2D(W * 0.35f, H);
		const FLinearColor Col = i < Done ? FLinearColor(0.02f, 0.06f, 0.1f, 0.45f * In) : Frost;
		Tri(L, U, Rt, Col); Tri(L, Rt, D, FLinearColor(Col.R * 0.72f, Col.G * 0.8f, Col.B * 0.9f, Col.A));
		if (i < Done) { DrawLine(U.X, U.Y, D.X, D.Y, FLinearColor(0.6f, 0.85f, 1.f, 0.7f * In), 1.6f * S); }
	}
	if (HUDData->CardFont)
	{
		auto Text = [&](const FString& Str, float Size, const FVector2D& P, const FLinearColor& Col)
		{
			FCanvasTextItem Item(P, FText::FromString(Str), FAegisHolo::Font(FMath::Max(7, FMath::RoundToInt(Size * S))), Col);
			Item.BlendMode = SE_BLEND_Translucent;
			Item.bCentreX = Item.bCentreY = true;
			Item.EnableShadow(FLinearColor(0.f, 0.03f, 0.06f, 0.8f * In));
			Canvas->DrawItem(Item);
		};
		const FString Key = Player->GetExecuteKeyName();
		Text(Key, Key.Len() > 1 ? 22.f : 38.f, At, White);
		LastPromptText = TEXT("BREAK THE ICE");
		Text(LastPromptText, 19.f, At - FVector2D(0, R * 1.12f + 26.f * S), Frost);
	}
	return true;
}

void AAegisHUD::DrawExecutionMarker(const FVector2D& At, float Lock, float Time, const FLinearColor& Tint, const FString& Key)
{
	const UAegisHUDData& D = *HUDData;
	const float S = Canvas->ClipY / 1080.f;
	const float T = GetWorld()->GetRealTimeSeconds();
	const float Since = static_cast<float>(T - LockStart);
	// Locking on: a short overshoot, then a hard heartbeat.
	const float Snap = Lock > 0.5f ? 0.35f * FMath::Exp(-9.f * Since) : 0.f;
	const float Beat = FMath::Pow(0.5f + 0.5f * FMath::Cos(T * (Lock > 0.5f ? 14.f : 7.f)), 3.f);
	const float R = FMath::Lerp(D.GloryMarkerSizeFar, D.GloryMarkerSizeNear, Lock) * S * (1.f + Snap + 0.07f * Beat);
	const float Alpha = FMath::Lerp(0.62f, 1.f, Lock);
	FLinearColor Main = FMath::Lerp(Tint, FLinearColor(1.f, 0.96f, 0.9f, 1.f), 0.75f * Lock);
	Main.A = Alpha;
	const FLinearColor Dark(0.02f, 0.01f, 0.01f, 0.72f * Alpha);
	auto Tri = [this](const FVector2D& A, const FVector2D& B, const FVector2D& C, const FLinearColor& Col)
	{
		FCanvasTriangleItem Item(A, B, C, GWhiteTexture);
		Item.SetColor(Col);
		Item.BlendMode = SE_BLEND_Translucent;
		Canvas->DrawItem(Item);
	};
	auto Diamond = [&](float Rad, const FLinearColor& Col)
	{
		const FVector2D Up = At - FVector2D(0, Rad), Dn = At + FVector2D(0, Rad), Lf = At - FVector2D(Rad, 0), Rt = At + FVector2D(Rad, 0);
		Tri(Up, Rt, Lf, Col);
		Tri(Dn, Lf, Rt, Col);
	};
	// Solid core: dark diamond with a tinted rim, so the glyph reads on blood, snow and sky alike.
	Diamond(R * 0.86f, FLinearColor(Tint.R, Tint.G, Tint.B, (0.55f + 0.45f * Beat) * Alpha));
	Diamond(R * 0.74f, Dark);
	// Four spinning corner brackets.
	const float Spin = T * D.GloryMarkerSpin * 2.f * PI;
	const float Rf = R * (1.18f + 0.10f * Beat);
	for (int32 i = 0; i < 4; ++i)
	{
		const float A = Spin + i * HALF_PI;
		const FVector2D Tip = At + Rf * FVector2D(FMath::Sin(A), -FMath::Cos(A));
		for (float Side : { -1.f, 1.f })
		{
			const float A2 = A + Side * HALF_PI;
			const FVector2D Next = At + Rf * FVector2D(FMath::Sin(A2), -FMath::Cos(A2));
			const FVector2D End = FMath::Lerp(Tip, Next, 0.27f);
			DrawLine(Tip.X, Tip.Y, End.X, End.Y, FLinearColor(0.f, 0.f, 0.f, 0.5f * Alpha), 6.f * S);
			DrawLine(Tip.X, Tip.Y, End.X, End.Y, Main, 3.2f * S);
		}
	}
	// Time left in the stagger: a ring that runs out, red for the last third.
	if (Time >= 0.f)
	{
		const float Rr = R * 1.62f;
		DrawArc(At, Rr, 0.f, 360.f, 5.f * S, FLinearColor(0.f, 0.f, 0.f, 0.45f * Alpha), 16);
		const FLinearColor Ring = Time < 0.33f ? FLinearColor(1.f, 0.08f, 0.03f, Alpha) : FLinearColor(Tint.R, Tint.G, Tint.B, Alpha);
		DrawArc(At, Rr, 180.f - 360.f * FMath::Clamp(Time, 0.f, 1.f), 180.f, 3.2f * S, Ring, 16);
	}
	if (D.CardFont)
	{
		const float Size = R / S * (Key.Len() > 1 ? 0.42f : 0.72f);
		const FSlateFontInfo Font = FAegisHolo::Font(FMath::Max(7, FMath::RoundToInt(Size * S)));
		FCanvasTextItem Item(At, FText::FromString(Key), Font, FLinearColor(1.f, 1.f, 1.f, Alpha));
		Item.BlendMode = SE_BLEND_Translucent;
		Item.bCentreX = Item.bCentreY = true;
		Canvas->DrawItem(Item);
	}
}

void AAegisHUD::DrawGloryIcons(const AAegisPlayerCharacter* Player)
{
	// GDD §4.8 / §18.8: the execution marker over every glory-staggered enemy; it locks on to the one in reach, and an
	// enemy outside the view gets it at the screen edge with an arrow.
	const UAegisHUDData& D = *HUDData;
	LastGloryIconCount = 0;
	bLastMarkerOnEdge = false;
	APlayerController* PC = GetOwningPlayerController();
	if (!PC || !PC->PlayerCameraManager || Player->IsInGloryKill()) { return; }
	const float S = Canvas->ClipY / 1080.f;
	const double T = GetWorld()->GetRealTimeSeconds();
	const float Window = Player->GetCombatTuning() ? FMath::Max(0.1f, Player->GetCombatTuning()->GloryStaggerWindow) : 4.f;
	AAegisEnemyBase* InReach = UGA_GloryKill::FindTarget(Player);
	AAegisEnemyBase* Quiet = InReach ? nullptr : Player->GetStealthTakedownTarget();
	AAegisEnemyBase* Lock = InReach ? InReach : Quiet;
	if (LockedEnemy.Get() != Lock)
	{
		LockedEnemy = Lock;
		LockStart = T;
		if (Lock && D.GloryLockSound) { UGameplayStatics::PlaySound2D(this, D.GloryLockSound, InReach ? 0.5f : 0.25f, 1.7f); }
	}
	const FString Key = Player->GetExecuteKeyName();
	const FVector Cam = PC->PlayerCameraManager->GetCameraLocation();
	const FRotator CamR = PC->PlayerCameraManager->GetCameraRotation();
	for (TActorIterator<AAegisEnemyBase> It(GetWorld()); It; ++It)
	{
		const bool bQuiet = *It == Quiet;
		if (!bQuiet && (!It->IsGloryKillable() || FVector::Dist(It->GetActorLocation(), Player->GetActorLocation()) > D.GloryIconMaxDistance)) { continue; }
		// Over the head bone when the model has one (a staggered enemy bends over, far below its capsule top); in reach on
		// the upper body, or it would sit above the screen.
		const USkeletalMeshComponent* Body = It->GetMesh();
		const bool bHead = Body && Body->DoesSocketExist(TEXT("head"));
		const float Top = It->GetCapsuleComponent() ? It->GetCapsuleComponent()->GetScaledCapsuleHalfHeight() : 90.f;
		const FVector Head = bHead ? Body->GetSocketLocation(TEXT("head")) : It->GetActorLocation() + FVector(0.f, 0.f, Top);
		const float LockA = *It == Lock ? FMath::Clamp(static_cast<float>(T - LockStart) / 0.12f, 0.f, 1.f) : 0.f;
		const FVector Chest = Body && Body->DoesSocketExist(TEXT("pelvis")) ? (Head + Body->GetSocketLocation(TEXT("pelvis"))) * 0.5f + FVector(0.f, 0.f, 8.f) : It->GetActorLocation() + FVector(0.f, 0.f, 25.f);
		const FVector At = FMath::Lerp(Head + FVector(0.f, 0.f, D.GloryIconHeight), Chest, LockA);
		FVector2D P;
		const float M = 80.f * S;
		const bool bFront = FVector::DotProduct(At - Cam, CamR.Vector()) > 0.f && PC->ProjectWorldLocationToScreen(At, P);
		const bool bOn = bFront && P.X > M && P.X < Canvas->ClipX - M && P.Y > M && P.Y < Canvas->ClipY - M;
		if (!bOn && LockA > 0.f)
		{
			// In reach but outside the view (right below / beside the player): keep it inside the screen without an arrow.
			if (!bFront) { P = FVector2D(Canvas->ClipX * 0.5f, Canvas->ClipY - 2.6f * M); }
			P.X = FMath::Clamp(P.X, 2.f * M, Canvas->ClipX - 2.f * M);
			P.Y = FMath::Clamp(P.Y, 2.f * M, Canvas->ClipY - 2.6f * M);
		}
		else if (!bOn)
		{
			const FVector Local = CamR.UnrotateVector(At - Cam);
			FVector2D V = FVector2D(Local.Y, -Local.Z * 0.6f + (Local.X < 0.f ? 0.4f * FMath::Abs(Local.X) : 0.f)).GetSafeNormal();
			if (V.IsNearlyZero()) { V = FVector2D(0.f, 1.f); }
			const FVector2D C(Canvas->ClipX * 0.5f, Canvas->ClipY * 0.5f);
			P = C + V * FMath::Min((C.X - M) / FMath::Max(0.01f, FMath::Abs(V.X)), (C.Y - 1.5f * M) / FMath::Max(0.01f, FMath::Abs(V.Y)));
			bLastMarkerOnEdge = true;
			const FVector2D N(-V.Y, V.X);
			const FVector2D Tip = P + V * 58.f * S;
			FCanvasTriangleItem Arrow(Tip, Tip - V * 17.f * S + N * 12.f * S, Tip - V * 17.f * S - N * 12.f * S, GWhiteTexture);
			Arrow.SetColor(D.GloryIconColor);
			Arrow.BlendMode = SE_BLEND_Translucent;
			Canvas->DrawItem(Arrow);
		}
		DrawExecutionMarker(P, LockA, bQuiet ? -1.f : It->GetStaggerTimeLeft() / Window, bQuiet ? D.TakedownMarkerColor : D.GloryIconColor, Key);
		if (!bQuiet) { ++LastGloryIconCount; }
	}
}

void AAegisHUD::DrawDetectionArcs()
{
	// GDD §4.9: a filling arc over each enemy that is noticing the player (white -> yellow -> red).
	LastDetectionArcs.Reset();
	const float S = UIScale();
	for (TActorIterator<AAegisEnemyBase> It(GetWorld()); It; ++It)
	{
		const UAegisDetectionComponent* Detection = It->GetDetection();
		if (!Detection || !Detection->ShouldShowMeter())
		{
			continue;
		}
		const float Top = It->GetCapsuleComponent() ? It->GetCapsuleComponent()->GetScaledCapsuleHalfHeight() : 90.f;
		FVector2D Screen;
		if (!PlayerOwner || !PlayerOwner->ProjectWorldLocationToScreen(It->GetActorLocation() + FVector(0.f, 0.f, Top + HUDData->DetectionArcHeight), Screen, true))
		{
			continue;
		}
		FLinearColor Color = HUDData->DetectionNoticeColor;
		switch (Detection->GetStage())
		{
		case EAegisDetectionStage::Suspicious: Color = HUDData->DetectionSuspiciousColor; break;
		case EAegisDetectionStage::Detected: Color = HUDData->DetectionDetectedColor; break;
		default: break;
		}
		const float Fill = FMath::Clamp(Detection->GetMeter(), 0.f, 1.f);
		const float Radius = HUDData->DetectionArcRadius * S;
		const float Thick = HUDData->DetectionArcThickness * S;
		// Empty ring, then the filled part from the top, clockwise.
		DrawArc(Screen, Radius, -180.f, 180.f, Thick, HUDData->EmptyColor, 32);
		if (Fill > 0.f)
		{
			DrawArc(Screen, Radius, 180.f - 360.f * Fill, 180.f, Thick, Color, FMath::Max(2, FMath::RoundToInt(32 * Fill)));
		}
		LastDetectionArcs.Emplace(Fill, Color);
	}
}

void AAegisHUD::DrawCompanionMark()
{
	LastCompanionMark = 0;
	const AAegisCompanion* Emre = nullptr;
	for (TActorIterator<AAegisCompanion> It(GetWorld()); It; ++It) { Emre = *It; break; }
	const AAegisEnemyBase* E = Emre ? Emre->GetMarkedEnemy() : nullptr;
	if (!E || !PlayerOwner) { return; }
	const float S = UIScale(), Left = Emre->GetMarkLeft(), Age = Emre->GetTuning()->MarkTime - Left;
	const float In = FMath::Clamp(Age / 0.22f, 0.f, 1.f), Out = FMath::Clamp(Left / 0.45f, 0.f, 1.f), Pop = 1.f + 1.6f * FMath::Square(1.f - In);
	const float Beat = 0.5f + 0.5f * FMath::Sin(Age * 9.f);
	const FLinearColor Main(1.f, 0.42f, 0.08f, 0.95f * In * Out), Dark(0.02f, 0.01f, 0.f, 0.6f * In * Out);
	const float HH = E->GetCapsuleComponent() ? E->GetCapsuleComponent()->GetScaledCapsuleHalfHeight() : 90.f;
	const FVector At = E->GetActorLocation() + FVector(0.f, 0.f, HH + 34.f);
	FVector Cam; FRotator CamR;
	PlayerOwner->GetPlayerViewPoint(Cam, CamR);
	const float W = Canvas->ClipX, H = Canvas->ClipY, M = 90.f * S;
	FVector2D P;
	auto Line = [&](const FVector2D& A, const FVector2D& B, float Th, const FLinearColor& C) { DrawLine(A.X, A.Y, B.X, B.Y, C, Th); };
	auto Chevron = [&](const FVector2D& Tip, const FVector2D& Dir, float Size, float Th, const FLinearColor& C)
	{
		const FVector2D Side(-Dir.Y, Dir.X);
		Line(Tip, Tip - Dir * Size + Side * Size, Th, C);
		Line(Tip, Tip - Dir * Size - Side * Size, Th, C);
	};
	const bool bFront = FVector::DotProduct(At - Cam, CamR.Vector()) > 0.f && PlayerOwner->ProjectWorldLocationToScreen(At, P);
	if (bFront && P.X > M && P.X < W - M && P.Y > M && P.Y < H - M)
	{
		LastCompanionMark = 1;
		// Two chevrons that fall onto the head, brackets round it, how far it is.
		const FVector2D Down(0.f, 1.f);
		const float Sz = 13.f * S * Pop, Hop = (4.f + 5.f * Beat) * S;
		for (int32 i = 0; i < 2; ++i)
		{
			const FVector2D Tip = P - FVector2D(0.f, Hop + i * 11.f * S * Pop);
			FLinearColor C = Main; C.A *= i ? 0.55f : 1.f;
			Chevron(Tip + FVector2D(0.f, 1.5f * S), Down, Sz, 6.f * S, Dark);
			Chevron(Tip, Down, Sz, 3.2f * S, C);
		}
		DrawTag(P - FVector2D(0.f, Hop + 34.f * S * Pop), FString(), FString::Printf(TEXT("%d m"), FMath::RoundToInt(FVector::Dist(Cam, E->GetActorLocation()) / 100.f)), Main, true);
		return;
	}
	// Off the screen: an arrow on an ellipse round the centre, toward the enemy as seen from the player's view.
	LastCompanionMark = 2;
	const FVector L = CamR.UnrotateVector(E->GetActorLocation() - Cam);
	FVector2D Dir2((float)L.Y, -(float)L.Z);
	if (L.X < 0.f && FMath::Abs(Dir2.X) < 1.f) { Dir2.X = 1.f; }
	if (L.X < 0.f) { Dir2.Y = FMath::Abs(Dir2.Y) * 0.3f; }   // behind: to the side it is on
	Dir2 = Dir2.GetSafeNormal();
	const FVector2D Tip(W * 0.5f + Dir2.X * (W * 0.5f - M), H * 0.5f + Dir2.Y * (H * 0.5f - M));
	const FVector2D Push = Dir2 * (6.f * S * Beat);
	for (int32 i = 0; i < 3; ++i)
	{
		FLinearColor C = Main; C.A *= 1.f - 0.3f * i;
		Chevron(Tip + Push - Dir2 * (i * 13.f * S) + FVector2D(0.f, 1.5f * S), Dir2, 17.f * S * Pop, 7.f * S, Dark);
		Chevron(Tip + Push - Dir2 * (i * 13.f * S), Dir2, 17.f * S * Pop, 4.f * S, C);
	}
}

void AAegisHUD::DrawOverdrive(const AAegisPlayerCharacter* Player)
{
	if (const float EndA = Player->GetOverdriveEndAlpha(); EndA > 0.f)
	{
		DrawRect(FLinearColor(0.1f, 0.4f, 1.f, 0.14f * EndA), 0.f, 0.f, Canvas->ClipX, Canvas->ClipY);
	}
	bLastOverdriveTint = Player->IsInOverdrive();
	if (bLastOverdriveTint)
	{
		DrawRect(HUDData->OverdriveTint, 0.f, 0.f, Canvas->ClipX, Canvas->ClipY);
	}
}

bool AAegisHUD::DrawBossIntro()
{
	const AAegisBossIntro* Intro = AAegisBossIntro::GetActive(this);
	const float Bars = Intro ? Intro->GetLetterbox() : 0.f;
	if (!Intro || !Intro->GetData()) { return false; }
	const float W = Canvas->ClipX, H = Canvas->ClipY, S = H / 1080.f;
	const float BarH = H * 0.115f * Bars;
	DrawRect(FLinearColor::Black, 0.f, 0.f, W, BarH);
	DrawRect(FLinearColor::Black, 0.f, H - BarH, W, BarH + 1.f);
	const float A = Intro->GetCardAlpha();
	if (A > 0.01f)
	{
		// No band behind it: a blade of light runs in, the name splits out of it and closes, the title follows.
		const FString Name = Intro->GetData()->BossName.ToString().ToUpper(), Title = Intro->GetData()->Title.ToString().ToUpper();
		const float Since = Intro->IsShort() ? 1.f : FMath::Max(0.f, Intro->GetElapsed() - Intro->GetData()->IntroCardTime);
		const float Cut = 1.f - FMath::Pow(1.f - FMath::Clamp(Since / 0.45f, 0.f, 1.f), 3.f), In = 1.f - FMath::Pow(1.f - FMath::Clamp((Since - 0.12f) / 0.5f, 0.f, 1.f), 4.f), Late = FMath::Clamp((Since - 0.45f) / 0.4f, 0.f, 1.f);
		const FLinearColor Hot(1.f, 0.16f, 0.08f, A), Bone(1.f, 0.965f, 0.92f, A);
		FAegisHolo P(Canvas, FVector2D(W * 0.055f, H * 0.655f), S);
		const FVector2D Size = FAegisHolo::Measure(Name, 74.f * S, 60.f) / S;
		const float Wide = FMath::Max(Size.X, 420.f);
		const FVector2D Shade[] = { FVector2D(-20.f, 0.f), FVector2D(Wide * 0.9f, 0.f), FVector2D(Wide * 0.8f, 128.f), FVector2D(-20.f, 128.f) };
		P.Poly(Shade, FLinearColor(0.f, 0.f, 0.f, 0.34f * A), 90.f);
		P.Slab(-30.f, -6.f, 8.f, 142.f * Cut, 0.f, Hot);
		P.Slab(-18.f, -6.f + 40.f * (1.f - Cut), 3.f, 62.f * Cut, 0.f, Hot.CopyWithNewOpacity(0.45f * A));
		const float Split = (1.f - In) * 34.f + (Since < 1.1f && FMath::Fmod(Since, 0.37f) < 0.05f ? 5.f : 0.f);
		if (Split > 0.4f)
		{
			P.Text(Name, 74.f, -Split * 1.6f, -8.f, FLinearColor(1.f, 0.05f, 0.03f, 0.55f * A * In), 0, 60.f, 0.f);
			P.Text(Name, 74.f, Split, -8.f, FLinearColor(0.1f, 0.75f, 1.f, 0.35f * A * In), 0, 60.f, 0.f);
		}
		P.Text(Name, 74.f, 0.f, -8.f, Bone.CopyWithNewOpacity(A * In), 0, 60.f, 0.25f);
		P.SlabFade(0.f, 91.f, Wide * Cut, 3.f, 0.f, Hot, Hot.CopyWithNewOpacity(0.f));
		for (int32 i = 0; i < 5; ++i) { P.Slab(Wide * Cut * 0.55f + i * 13.f, 92.f, 7.f, 7.f, 4.f, Hot.CopyWithNewOpacity(A * Late * (1.f - i * 0.17f))); }
		P.Text(Title, 24.f, 2.f + (1.f - Late) * 18.f, 98.f, FLinearColor(1.f, 0.45f, 0.32f, A * Late), 0, 260.f, 0.2f);
	}
	return true;
}

void AAegisHUD::DrawThermal(const AAegisWeaponBase* Weapon)
{
	// GDD §6.2 Kodiak thermal scope mod: aiming shows warm bodies through walls and dust.
	if (!Weapon->IsThermalActive() || !Canvas) { return; }
	DrawRect(FLinearColor(0.02f, 0.08f, 0.25f, 0.32f), 0.f, 0.f, Canvas->ClipX, Canvas->ClipY);
	APlayerController* PC = GetOwningPlayerController();
	if (!PC) { return; }
	for (TActorIterator<AAegisEnemyBase> It(GetWorld()); It; ++It)
	{
		const AAegisEnemyBase* E = *It;
		if (E->IsDead() || E->IsBuried()) { continue; }
		const UCapsuleComponent* Cap = E->GetCapsuleComponent();
		const float HH = Cap->GetScaledCapsuleHalfHeight();
		FVector2D Top, Bottom;
		if (!PC->ProjectWorldLocationToScreen(E->GetActorLocation() + FVector(0, 0, HH), Top) || !PC->ProjectWorldLocationToScreen(E->GetActorLocation() - FVector(0, 0, HH), Bottom)) { continue; }
		const float Hgt = FMath::Abs(Bottom.Y - Top.Y);
		const float Wd = Hgt * 0.38f;
		DrawRect(FLinearColor(1.f, 0.55f, 0.1f, 0.55f), Top.X - Wd * 0.5f, FMath::Min(Top.Y, Bottom.Y), Wd, Hgt);
		DrawRect(FLinearColor(1.f, 0.95f, 0.6f, 0.65f), Top.X - Wd * 0.25f, FMath::Min(Top.Y, Bottom.Y), Wd * 0.5f, Hgt * 0.35f);
	}
}

