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

void AAegisHUD::DrawDeathScreen(const AAegisPlayerCharacter* Player)
{
	const double Now = GetWorld()->GetRealTimeSeconds();
	if (DeathShownAt < 0.0) { DeathShownAt = Now; }
	const float A = FMath::SmoothStep(0.f, 0.6f, float(Now - DeathShownAt));
	const float W = Canvas->ClipX, H = Canvas->ClipY, S = H / 1080.f;
	const FLinearColor Red(1.f, 0.20f, 0.14f, A);
	// The visor goes dark red and the picture closes from above and below; the world stands still behind it.
	DrawRect(FLinearColor(0.10f, 0.f, 0.f, 0.62f * A), 0.f, 0.f, W, H);
	const float Lid = H * 0.16f * A;
	DrawRect(FLinearColor(0.f, 0.f, 0.f, 0.92f), 0.f, 0.f, W, Lid);
	DrawRect(FLinearColor(0.f, 0.f, 0.f, 0.92f), 0.f, H - Lid, W, Lid);
	DrawRect(FLinearColor(0.f, 0.f, 0.f, 0.45f * A), 0.f, H * 0.40f, W, H * 0.20f);
	if (!HUDData || !HUDData->CardFont) { return; }
	const float Flicker = A < 1.f && FMath::Fmod(Now * 23.0, 1.0) < 0.35 ? 0.45f : 1.f;
	DrawCardText(FText::FromString(TEXT("NEURAL LINK LOST")), 58.f, W * 0.5f, H * 0.425f, FLinearColor(Red.R, Red.G, Red.B, A * Flicker));
	const UAegisSaveSubsystem* Save = UAegisSaveSubsystem::Get(this);
	const bool bBack = Save && Save->AutoRespawnDelay > 0.f;
	if (!bBack) { return; }
	DrawCardText(FText::FromString(Save->HasCheckpoint() ? TEXT("VALKYRIE: RESTORING VITALS - BACK TO THE LAST CHECKPOINT") : TEXT("VALKYRIE: RESTORING VITALS - BACK TO THE START")),
		20.f, W * 0.5f, H * 0.515f, FLinearColor(0.88f, 0.88f, 0.88f, A));
	const float BarW = 420.f * S, X = (W - BarW) * 0.5f, Y = H * 0.562f;
	DrawRect(FLinearColor(1.f, 1.f, 1.f, 0.14f * A), X, Y, BarW, 4.f * S);
	DrawRect(Red, X, Y, BarW * Save->GetRespawnProgress(), 4.f * S);
}

// GDD §7.3 hucumbot: black bars, the fade, and Kaelen's visor: two radio traces with the same time stamp, joined by a red line.
bool AAegisHUD::DrawBoatScene()
{
	const AAegisBoatScene* Scene = AAegisBoatScene::FindActive(this);
	if (!Scene || !Scene->Data) { return false; }
	const UAegisBoatSceneData* D = Scene->Data;
	const float T = Scene->GetSceneTime(), W = Canvas->ClipX, H = Canvas->ClipY, S = H / 1080.f, Black = Scene->GetBlack();
	if (T >= 0.f)
	{
		DrawRect(FLinearColor::Black, 0.f, 0.f, W, 92.f * S);
		DrawRect(FLinearColor::Black, 0.f, H - 92.f * S, W, 92.f * S);
	}
	const float On = FMath::Clamp((T - D->VisorOn) / 0.35f, 0.f, 1.f) * FMath::Clamp((D->VisorOff - T) / 0.25f, 0.f, 1.f);
	if (On > 0.f)
	{
		UFont* Font = GEngine ? GEngine->GetMediumFont() : nullptr;
		const FLinearColor Cyan(0.30f, 0.85f, 1.f, 0.95f * On), Dim(0.30f, 0.75f, 0.95f, 0.45f * On), Red(1.f, 0.10f, 0.07f, On);
		// Glass: a cold tint, brackets in the corners.
		DrawRect(FLinearColor(0.004f, 0.016f, 0.026f, 0.52f * On), 0.f, 92.f * S, W, H - 184.f * S);
		for (int32 i = 0; i < 4; ++i)
		{
			const float X = (i & 1) ? W - 70.f * S : 70.f * S, Y = (i & 2) ? H - 150.f * S : 150.f * S, Dx = (i & 1) ? -1.f : 1.f, Dy = (i & 2) ? -1.f : 1.f;
			DrawLine(X, Y, X + Dx * 60.f * S, Y, Cyan, 2.f * S);
			DrawLine(X, Y, X, Y + Dy * 36.f * S, Cyan, 2.f * S);
		}
		const float L = W * 0.19f, R = W * 0.81f, PW = R - L;
		DrawText(TEXT("VALKYRIE // S\u0130NYAL ANAL\u0130Z\u0130"), Cyan, L, H * 0.165f, Font, 1.05f * S);
		DrawText(FString::Printf(TEXT("TARAMA %.3f MHz"), 2241.0 + FMath::Fmod(T * 37.13, 58.0)), Dim, R - 250.f * S, H * 0.165f, Font, 0.95f * S);
		// The band he scans: bars that never rest, a cursor that walks over them.
		const int32 Bars = 96;
		for (int32 i = 0; i < Bars; ++i)
		{
			const float N = FMath::PerlinNoise1D(i * 0.37f + T * 1.9f) * 0.5f + 0.5f, Peak = FMath::Exp(-FMath::Square((i - 31.f) / 2.2f)) * FMath::Clamp((T - D->TraceA) * 2.f, 0.f, 1.f) + FMath::Exp(-FMath::Square((i - 66.f) / 2.2f)) * FMath::Clamp((T - D->TraceB) * 2.f, 0.f, 1.f);
			const float Bh = (8.f + 34.f * N * N + 52.f * Peak) * S;
			DrawRect(Peak > 0.4f ? Cyan : Dim, L + PW * i / Bars, H * 0.30f - Bh, PW / Bars * 0.62f, Bh);
		}
		const float Cur = L + PW * FMath::Frac(T * 0.21f);
		DrawLine(Cur, H * 0.205f, Cur, H * 0.305f, Cyan, 1.5f * S);
		// Two traces.
		auto Trace = [&](float From, float Y, const TCHAR* Name, float Shift)
		{
			const float K = FMath::Clamp((T - From) / 1.1f, 0.f, 1.f);
			if (K <= 0.f) { return; }
			DrawText(Name, Cyan, L, Y - 62.f * S, Font, 1.0f * S);
			DrawText(TEXT("14:22:07.314"), Cyan, R - 150.f * S, Y - 62.f * S, Font, 1.0f * S);
			const int32 Steps = 220;
			float Px = 0.f, Py = 0.f;
			for (int32 i = 0; i <= Steps * K; ++i)
			{
				// The same burst in both: what makes them match.
				const float X = L + PW * i / Steps, U = float(i) / Steps, Env = FMath::Exp(-FMath::Square((U - 0.36f) / 0.055f)) + 0.7f * FMath::Exp(-FMath::Square((U - 0.62f) / 0.03f));
				const float V = Env * FMath::Sin(i * 0.9f) * 34.f + FMath::PerlinNoise1D(i * 0.31f + Shift + T * 2.f) * 7.f;
				const float Yy = Y + V * S;
				if (i > 0) { DrawLine(Px, Py, X, Yy, Cyan, 1.6f * S); }
				Px = X; Py = Yy;
			}
		};
		Trace(D->TraceA, H * 0.45f, TEXT("VURAL // UYDU YUKARI BA\u011ELANTISI"), 3.f);
		Trace(D->TraceB, H * 0.645f, TEXT("HELIOS // OKYANUS MERKEZ R\u00D6LES\u0130"), 41.f);
		const float M = FMath::Clamp((T - D->Match) / 0.45f, 0.f, 1.f);
		if (M > 0.f)
		{
			for (const float U : { 0.36f, 0.62f })
			{
				const float X = L + PW * U, Y0 = H * 0.45f, Y1 = H * 0.645f;
				DrawLine(X, Y0, X, FMath::Lerp(Y0, Y1, M), Red, 3.f * S);
				DrawRect(Red, X - 6.f * S, Y0 - 6.f * S, 12.f * S, 12.f * S);
				if (M >= 1.f) { DrawRect(Red, X - 6.f * S, Y1 - 6.f * S, 12.f * S, 12.f * S); }
			}
			if (M >= 1.f && FMath::Fmod(T, 0.7f) < 0.5f) { DrawText(TEXT("E\u015ELE\u015EME  %99.8"), Red, L + PW * 0.40f, H * 0.53f, Font, 1.7f * S); }
		}
		// GDD L8. Nobody says a word about it.
		if (T >= D->Corner && T < D->Corner + D->CornerFor)
		{
			const FLinearColor C(0.30f, 0.75f, 0.95f, 0.6f * On);
			DrawText(TEXT("R\u00D6LE 02 // TANIMSIZ"), C, W - 262.f * S, H - 214.f * S, Font, 0.72f * S);
			DrawText(TEXT("14:22:07.314"), C, W - 262.f * S, H - 194.f * S, Font, 0.72f * S);
			DrawRect(C, W - 276.f * S, H - 206.f * S, 6.f * S, 6.f * S);
		}
	}
	if (Black > 0.f) { DrawRect(FLinearColor(0.f, 0.f, 0.f, Black), 0.f, 0.f, W, H); }
	if (T > 0.f) { DrawSkipHint(); }
	DrawSubtitles();
	return true;
}

void AAegisHUD::DrawSkipHint()
{
	float Held = 0.f, Hint = 0.f;
	if (!FAegisHoldSkip::GetShown(Held, Hint)) { return; }
	const float W = Canvas->ClipX, H = Canvas->ClipY, S = H / 1080.f;
	const FString Text = TEXT("[SPACE] HOLD TO SKIP");
	DrawKeyPrompt(Text, W - FAegisHolo::Measure(Text, 15.f * S, 30.f).X * 0.5f - 84.f * S, H - 66.f * S, Held, FLinearColor(0.35f, 0.8f, 1.f, Hint));
}

bool AAegisHUD::DrawStoryScene()
{
	const AAegisStoryScene* Scene = AAegisStoryScene::FindActive(this);
	if (!Scene || !Scene->Data) { return false; }
	const float T = Scene->GetSceneTime(), W = Canvas->ClipX, H = Canvas->ClipY, S = H / 1080.f, Black = Scene->GetBlack();
	if (T >= 0.f)
	{
		DrawRect(FLinearColor::Black, 0.f, 0.f, W, 96.f * S);
		DrawRect(FLinearColor::Black, 0.f, H - 96.f * S, W, 96.f * S);
	}
	if (Black > 0.f) { DrawRect(FLinearColor(0.f, 0.f, 0.f, Black), 0.f, 0.f, W, H); }
	UFont* Font = GEngine ? GEngine->GetMediumFont() : nullptr;
	for (const FAegisSceneCard& C : Scene->Data->Cards)
	{
		const float A = FMath::Clamp((T - C.At) / 0.25f, 0.f, 1.f) * FMath::Clamp((C.At + C.Duration - T) / 0.35f, 0.f, 1.f);
		if (A <= 0.f || (C.bBlink && FMath::Fmod(T - C.At, 0.6f) > 0.42f)) { continue; }
		const FString Text = C.Text.ToString();
		float Tw = 0.f, Th = 0.f;
		GetTextSize(Text, Tw, Th, Font, C.Size * S);
		DrawText(Text, FLinearColor(0.f, 0.f, 0.f, 0.7f * A), W * 0.5f - Tw * 0.5f + 2.f * S, H * C.Y + 2.f * S, Font, C.Size * S);
		DrawText(Text, C.Color.CopyWithNewOpacity(A), W * 0.5f - Tw * 0.5f, H * C.Y, Font, C.Size * S);
	}
	if (T > 0.f) { DrawSkipHint(); }
	DrawSubtitles();
	return true;
}

bool AAegisHUD::DrawCutCard()
{
	const AAegisHelipadScene* Scene = AAegisHelipadScene::FindActive(this);
	if (!Scene) { return false; }
	const float A = Scene->GetCutAlpha();
	const double T = GetWorld()->GetRealTimeSeconds();
	const float W = Canvas->ClipX, H = Canvas->ClipY, S = H / 1080.f;
	if (A < 1.f)
	{
		// The ride: cinema bars, the boarding fade, subtitles.
		const float BarH = H * 0.115f * Scene->GetLetterbox();
		const float Black = Scene->GetBoardBlack();
		if (Black > 0.f) { DrawRect(FLinearColor(0.f, 0.f, 0.f, Black), 0.f, 0.f, W, H); }
		DrawRect(FLinearColor::Black, 0.f, 0.f, W, BarH);
		DrawRect(FLinearColor::Black, 0.f, H - BarH, W, BarH + 1.f);
		LastPromptText.Reset();
		DrawSubtitles();
	}
	DrawRect(FLinearColor(0.f, 0.f, 0.f, A), 0.f, 0.f, W, H);
	DrawSkipHint();
	if (A < 1.f) { return true; }
	// A dark office: only the cold light of a screen and the ember of a cigarette.
	for (int32 i = 0; i < 6; ++i)
	{
		const float G = 1.f - i / 6.f;
		DrawRect(FLinearColor(0.10f, 0.20f, 0.30f, 0.035f * G), W * (0.18f - i * 0.02f), H * (0.30f - i * 0.025f), W * (0.64f + i * 0.04f), H * (0.34f + i * 0.05f));
	}
	const float Flicker = 0.75f + 0.25f * FMath::Sin(T * 3.1) * FMath::Sin(T * 7.7);
	const FVector2D Ember(W * 0.16f, H * 0.80f);
	for (int32 i = 0; i < 5; ++i)
	{
		const float R = (4.f + i * 7.f) * S;
		DrawRect(FLinearColor(1.f, 0.35f, 0.08f, (i == 0 ? 0.95f : 0.07f) * Flicker), Ember.X - R, Ember.Y - R, R * 2.f, R * 2.f);
	}
	bool bSent = false;
	const FString Typed = Scene->GetCutTyped(bSent);
	UFont* Font = GEngine ? GEngine->GetMediumFont() : nullptr;
	const bool bCursor = !bSent && FMath::Fmod(T, 0.8) < 0.45;
	const FString Line = TEXT("> ") + Typed + (bCursor ? TEXT("_") : TEXT(""));
	DrawText(Line, FLinearColor(0.62f, 0.86f, 1.f, 1.f), W * 0.24f, H * 0.44f, Font, 1.25f * S);
	if (bSent)
	{
		DrawText(Scene->GetCutSentText().ToString(), FLinearColor(0.35f, 0.85f, 0.45f, 0.9f), W * 0.24f, H * 0.44f + 42.f * S, Font, 0.95f * S);
	}
	return true;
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
		const FString Dist = FString::Printf(TEXT("%d m"), FMath::RoundToInt(FVector::Dist(Cam, E->GetActorLocation()) / 100.f));
		UFont* Font = GEngine->GetSmallFont();
		float TW = 0.f, TH = 0.f;
		GetTextSize(Dist, TW, TH, Font, 1.05f * S);
		const float TX = P.X - TW * 0.5f, TY = P.Y - Hop - 36.f * S * Pop - TH;
		DrawText(Dist, Dark, TX + 1.5f * S, TY + 1.5f * S, Font, 1.05f * S);
		DrawText(Dist, Main, TX, TY, Font, 1.05f * S);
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

void AAegisHUD::DrawRoleIcons()
{
	// GDD §13: role colours are also told apart by shape: Rusher triangle, Support cross, Glass Cannon diamond, Elite square, boss none (bar).
	const UAegisAccessibilitySettings* A = UAegisAccessibilityLibrary::Get();
	if (!(A->bRoleIcons || A->Colorblind != EAegisColorblindMode::Off) || !Canvas) { return; }
	APlayerController* PC = GetOwningPlayerController();
	const APawn* Me = PC ? PC->GetPawn() : nullptr;
	if (!Me) { return; }
	const float S = UIScale();
	LastRoleIconCount = 0;
	for (TActorIterator<AAegisEnemyBase> It(GetWorld()); It; ++It)
	{
		const AAegisEnemyBase* E = *It;
		if (E->IsDead() || E->IsBuried() || E->GetBoss() || !E->GetEnemyData()) { continue; }
		if (FVector::Dist(E->GetActorLocation(), Me->GetActorLocation()) > 4000.f) { continue; }
		if (!PC->LineOfSightTo(E)) { continue; }
		FVector2D P;
		const float HH = E->GetCapsuleComponent()->GetScaledCapsuleHalfHeight();
		if (!PC->ProjectWorldLocationToScreen(E->GetActorLocation() + FVector(0, 0, HH + 40.f), P)) { continue; }
		const float R = 7.f * S;
		const FLinearColor C(1.f, 1.f, 1.f, 0.9f);
		const UAegisEnemyData* D = E->GetEnemyData();
		const FGameplayTag EnemyRole = D->GetDirectorRole();
		if (EnemyRole == AegisTags::Enemy_Role_Elite)
		{
			DrawRect(C, P.X - R, P.Y - R, 2.f * R, 2.f * R);                                                   // square
		}
		else if (EnemyRole == AegisTags::Enemy_Role_Support)
		{
			DrawRect(C, P.X - R, P.Y - R * 0.3f, 2.f * R, R * 0.6f); DrawRect(C, P.X - R * 0.3f, P.Y - R, R * 0.6f, 2.f * R);   // cross
		}
		else if (EnemyRole == AegisTags::Enemy_Role_GlassCannon)
		{
			DrawLine(P.X, P.Y - R, P.X + R, P.Y, C, 2.f * S); DrawLine(P.X + R, P.Y, P.X, P.Y + R, C, 2.f * S);          // diamond
			DrawLine(P.X, P.Y + R, P.X - R, P.Y, C, 2.f * S); DrawLine(P.X - R, P.Y, P.X, P.Y - R, C, 2.f * S);
		}
		else
		{
			DrawLine(P.X - R, P.Y + R, P.X + R, P.Y + R, C, 2.f * S); DrawLine(P.X + R, P.Y + R, P.X, P.Y - R, C, 2.f * S);   // triangle
			DrawLine(P.X, P.Y - R, P.X - R, P.Y + R, C, 2.f * S);
		}
		++LastRoleIconCount;
	}
}

bool AAegisHUD::DrawBossDeath()
{
	const AAegisBossDeath* Scene = AAegisBossDeath::GetActive(this);
	if (!Scene || !Scene->GetData()) { return false; }
	const float W = Canvas->ClipX, H = Canvas->ClipY, S = H / 1080.f;
	const float BarH = H * 0.115f * Scene->GetLetterbox();
	DrawRect(FLinearColor::Black, 0.f, 0.f, W, BarH);
	DrawRect(FLinearColor::Black, 0.f, H - BarH, W, BarH + 1.f);
	LastPromptText.Reset();
	const AAegisPlayerCharacter* Player = Cast<AAegisPlayerCharacter>(GetOwningPawn());
	if (Scene->IsWaitingForShot() && Player)
	{
		const TArray<FKey> Keys = Player->GetControlKeys(EAegisControl::Fire);
		const FText Key = FText::FromString(Keys.Num() > 0 ? AAegisPlayerCharacter::GetKeyLabel(Keys[0]) : TEXT("LMB"));
		const FText Prompt = FText::Format(HUDData->BossDeathPromptFormat, Key);
		LastPromptText = Prompt.ToString();
		const FSlateFontInfo Font = FAegisHolo::Font(FMath::Max(10, FMath::RoundToInt(26.f * S)));
		FCanvasTextItem Item(FVector2D(W * 0.5f, H * 0.79f), Prompt, Font, FLinearColor(1.f, 0.97f, 0.93f));
		Item.BlendMode = SE_BLEND_Translucent;
		Item.bCentreX = true;
		Item.EnableShadow(FLinearColor(0.f, 0.f, 0.f, 0.85f), FVector2D(2.f * S, 2.f * S));
		Canvas->DrawItem(Item);
	}
	return true;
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
		P.SlabFade(0.f, 86.f, Wide * Cut, 3.f, 0.f, Hot, Hot.CopyWithNewOpacity(0.f));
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

FVector2D AAegisHUD::DrawCardText(const FText& Text, float Size, float CentreX, float Y, const FLinearColor& Color)
{
	const FSlateFontInfo Font = FAegisHolo::Font(FMath::Max(7, FMath::RoundToInt(Size * Canvas->ClipY / 1080.f)));
	FCanvasTextItem Item(FVector2D(CentreX, Y), Text, Font, Color);
	Item.BlendMode = SE_BLEND_Translucent;
	Item.bCentreX = true;
	Item.EnableShadow(FLinearColor(0.f, 0.f, 0.f, 0.85f * Color.A), FVector2D(1.5f, 1.5f));
	Canvas->DrawItem(Item);
	return Item.DrawnSize;
}

void AAegisHUD::DrawHackObjective()
{
	LastObjectiveText.Reset();
	const AAegisHackBarrier* B = AAegisHackBarrier::GetObjectiveBarrier(this);
	APlayerController* PC = GetOwningPlayerController();
	const APawn* Pawn = PC ? PC->GetPawn() : nullptr;
	if (!B && Pawn && HUDData->CardFont) { DrawObjectiveLine(); }
	if (!B || !Pawn || !HUDData->CardFont) { return; }
	const float S = Canvas->ClipY / 1080.f;
	const float CX = Canvas->ClipX * 0.5f;
	float Y = BossBarsBottom + 14.f * S;
	const int32 Total = B->Segments.Num(), Open = B->GetOpenCount();
	const FLinearColor Cyan(0.25f, 0.92f, 1.f, 1.f), Amber(1.f, 0.62f, 0.12f, 1.f), Red(1.f, 0.16f, 0.1f, 1.f);
	const float Since = B->GetTimeSinceStrip();
	const bool bFlash = Since < 3.f || B->IsFullyOpen();

	// Line 1: what to do, or what just happened.
	FString Line;
	if (B->IsFullyOpen()) { Line = B->AllDownText.ToString(); }
	else if (bFlash) { Line = FString::Printf(TEXT("%s \u2014 %d KALDI"), *B->StripDownText.ToString(), Total - Open); }
	else { Line = FString::Printf(TEXT("%s %d/%d"), *B->ObjectiveText.ToString(), Open + 1, Total); }
	LastObjectiveText = Line;
	const float Back = 640.f * S;
	DrawFadeBand(CX, Y - 5.f * S, Back, 82.f * S);
	const float Pop = bFlash ? 1.f + 0.25f * FMath::Square(FMath::Clamp(1.f - Since / 0.35f, 0.f, 1.f)) : 1.f;
	DrawCardText(FText::FromString(Line), 21.f * Pop, CX, Y, bFlash ? Cyan : FLinearColor::White);
	Y += 39.f * S;

	// The strips as pips; the one Emre works on fills up.
	const AAegisHackTerminal* T = B->GetCurrentTerminal();
	const float PipW = 78.f * S, Gap = 8.f * S;
	float X = CX - (PipW * Total + Gap * (Total - 1)) * 0.5f;
	for (int32 i = 0; i < Total; ++i)
	{
		const bool bDone = i < Open;
		DrawRect(bDone ? Cyan : FLinearColor(Red.R, Red.G, Red.B, 0.38f), X, Y, PipW, 6.f * S);
		if (!bDone && i == Open && T && !T->IsDone()) { DrawRect(Amber, X, Y, PipW * T->GetProgress(), 6.f * S); }
		X += PipW + Gap;
	}
	Y += 12.f * S;
	if (!T || T->IsDone() || B->IsFullyOpen()) { return; }

	// Line 2: what Emre is doing right now.
	FString State;
	FLinearColor StateCol = Amber;
	if (T->IsHacking() && T->IsBlocked()) { State = TEXT("D\u00DC\u015EMANLAR HACK'\u0130 YAVA\u015ELATIYOR"); StateCol = Red; }
	else if (T->IsHacking()) { State = TEXT("EMRE HACK'L\u0130YOR"); StateCol = Cyan; }
	else { State = TEXT("EMRE TERM\u0130NALE G\u0130D\u0130YOR"); }
	DrawCardText(FText::FromString(State), 13.f, CX, Y, StateCol);

	// World ring over the terminal (an edge marker when it is off screen).
	const FVector At = T->GetActorLocation() + FVector(0, 0, 235.f);
	FVector2D P;
	const float M = 90.f * S;
	const FVector Cam = PC->PlayerCameraManager ? PC->PlayerCameraManager->GetCameraLocation() : Pawn->GetActorLocation();
	const FRotator CamR = PC->GetControlRotation();
	const bool bFront = FVector::DotProduct(At - Cam, CamR.Vector()) > 0.f;
	if (!bFront || !PC->ProjectWorldLocationToScreen(At, P) || P.X < M || P.X > Canvas->ClipX - M || P.Y < M || P.Y > Canvas->ClipY - M)
	{
		const FVector Dir = (At - Cam).GetSafeNormal2D();
		const FVector Fwd = CamR.Vector().GetSafeNormal2D();
		const float Side = FVector::DotProduct(Dir, FVector::CrossProduct(FVector::UpVector, Fwd));
		const FVector2D V = FVector2D(Side, -FVector::DotProduct(Dir, Fwd)).GetSafeNormal();
		const FVector2D C(CX, Canvas->ClipY * 0.5f);
		P = C + V * FMath::Min((C.X - M) / FMath::Max(0.01f, FMath::Abs(V.X)), (C.Y - M * 1.6f) / FMath::Max(0.01f, FMath::Abs(V.Y)));
	}
	const float R = 26.f * S;
	const float Pr = T->GetProgress();
	const FLinearColor Ring = T->IsBlocked() ? Red : (T->IsHacking() ? Cyan : Amber);
	DrawArc(P, R, 0.f, 360.f, 7.f * S, FLinearColor(0.f, 0.f, 0.f, 0.55f), 12);
	DrawArc(P, R, 180.f - 360.f * Pr, 180.f, 5.f * S, Ring, 12);
	if (!T->IsHacking())
	{
		const float Pulse = FMath::Fmod(GetWorld()->GetTimeSeconds() * 0.9f, 1.f);
		DrawArc(P, R * (1.f + 0.7f * Pulse), 0.f, 360.f, 2.f * S, FLinearColor(Ring.R, Ring.G, Ring.B, 1.f - Pulse), 12);
	}
	DrawCardText(FText::FromString(FString::Printf(TEXT("%%%d"), FMath::FloorToInt(Pr * 100.f))), 12.f, P.X, P.Y - 10.f * S, FLinearColor::White);
	DrawCardText(FText::FromString(FString::Printf(TEXT("%.0f m"), FVector::Dist(Pawn->GetActorLocation(), T->GetActorLocation()) / 100.f)), 11.f, P.X, P.Y + R + 6.f * S, Ring);
}

void AAegisHUD::DrawFadeBand(float CX, float Y, float W, float H)
{
	// A dark band that fades out to both sides: four triangles with the alpha on their corners, so no steps show on a bright sky.
	const FLinearColor Dark(0.f, 0.f, 0.f, 0.6f), Clear(0.f, 0.f, 0.f, 0.f);
	const float X[4] = { CX - W * 0.5f, CX - W * 0.25f, CX + W * 0.25f, CX + W * 0.5f };
	const FLinearColor C[4] = { Clear, Dark, Dark, Clear };
	TArray<FCanvasUVTri> Tris;
	for (int32 i = 0; i < 3; ++i)
	{
		FCanvasUVTri A, B;
		A.V0_Pos = FVector2D(X[i], Y);         A.V0_Color = C[i];
		A.V1_Pos = FVector2D(X[i + 1], Y);     A.V1_Color = C[i + 1];
		A.V2_Pos = FVector2D(X[i], Y + H);     A.V2_Color = C[i];
		B.V0_Pos = FVector2D(X[i + 1], Y);     B.V0_Color = C[i + 1];
		B.V1_Pos = FVector2D(X[i + 1], Y + H); B.V1_Color = C[i + 1];
		B.V2_Pos = FVector2D(X[i], Y + H);     B.V2_Color = C[i];
		Tris.Add(A);
		Tris.Add(B);
	}
	FCanvasTriangleItem Item(Tris, GWhiteTexture);
	Item.BlendMode = SE_BLEND_Translucent;
	Canvas->DrawItem(Item);
}

void AAegisHUD::DrawObjectiveMarkers()
{
	// GDD §13: target marker + wayfinding (off by default): a diamond with the distance, or an edge arrow when it is off screen.
	if (!UAegisAccessibilityLibrary::Get()->bObjectiveMarker || !Canvas) { return; }
	APlayerController* PC = GetOwningPlayerController();
	APawn* Pawn = PC ? PC->GetPawn() : nullptr;
	if (!Pawn) { return; }
	const float S = UIScale();
	UFont* Font = GEngine ? GEngine->GetMediumFont() : nullptr;
	for (TActorIterator<AAegisObjectiveMarker> It(GetWorld()); It; ++It)
	{
		if (!It->IsMarkerActive()) { continue; }
		const FVector Loc = It->GetActorLocation();
		const float Dist = FVector::Dist(Pawn->GetActorLocation(), Loc) / 100.f;
		FVector2D Screen;
		bool bOn = PC->ProjectWorldLocationToScreen(Loc, Screen) && Screen.X > 0.f && Screen.X < Canvas->ClipX && Screen.Y > 0.f && Screen.Y < Canvas->ClipY;
		if (!bOn)
		{
			// clamp to the edge in the direction of the target
			FVector Dir = (Loc - Pawn->GetActorLocation()).GetSafeNormal2D();
			const FVector Fwd = PC->GetControlRotation().Vector().GetSafeNormal2D();
			const FVector Right = FVector::CrossProduct(FVector::UpVector, Fwd);
			const float X = FVector::DotProduct(Dir, Right), Y = -FVector::DotProduct(Dir, Fwd);
			const FVector2D C(Canvas->ClipX * 0.5f, Canvas->ClipY * 0.5f);
			FVector2D V(X, Y);
			V = V.GetSafeNormal();
			const float Scale = FMath::Min((C.X - 40.f * S) / FMath::Max(0.01f, FMath::Abs(V.X)), (C.Y - 40.f * S) / FMath::Max(0.01f, FMath::Abs(V.Y)));
			Screen = C + V * Scale;
		}
		const FLinearColor Col(1.f, 0.85f, 0.2f, 1.f);
		const float R = 9.f * S;
		DrawRect(Col, Screen.X - R * 0.5f, Screen.Y - R * 0.5f, R, R);
		const FString Txt = FString::Printf(TEXT("%s  %.0f m"), *It->Label.ToString(), Dist);
		float W = 0.f, H = 0.f;
		GetTextSize(Txt, W, H, Font, 0.9f * S);
		DrawText(Txt, Col, FMath::Clamp(Screen.X - W * 0.5f, 4.f, Canvas->ClipX - W - 4.f), Screen.Y + R, Font, 0.9f * S);
	}
}
