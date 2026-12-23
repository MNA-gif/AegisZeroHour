// GDD §21.12 HUD (Karahan 23.12.2026: "Crysis style, perspective, they move when the camera turns") · AAegisHUD: hologram panels.
// Vitals (left), weapon (right), rank, boss, objective: planes in front of the visor that hang on springs. The crosshair, the marks in the world,
// the key prompts and the subtitles stay flat and still.

#include "AegisHUD.h"

#include "AegisCharacterMovementComponent.h"
#include "AegisHoloCanvas.h"
#include "AegisHUDData.h"
#include "AegisHudLook.h"
#include "AegisPlayerCharacter.h"
#include "Camera/PlayerCameraManager.h"
#include "Companion/AegisPlayerAssistComponent.h"
#include "CanvasTypes.h"
#include "Combat/AegisChronoComponent.h"
#include "Combat/AegisStyleSubsystem.h"
#include "Combat/AegisSubtitleSubsystem.h"
#include "Data/AegisAccessibilitySettings.h"
#include "Data/AegisBossData.h"
#include "Data/AegisCombatTuning.h"
#include "Data/AegisMovementTuning.h"
#include "Data/AegisWeaponData.h"
#include "Economy/AegisEconomySubsystem.h"
#include "Economy/AegisStash.h"
#include "Enemies/AegisBossComponent.h"
#include "Enemies/AegisEnemyBase.h"
#include "Engine/Canvas.h"
#include "Engine/Texture2D.h"
#include "Interaction/AegisObjectiveSubsystem.h"
#include "Kismet/GameplayStatics.h"
#include "Weapons/AegisFPRigComponent.h"
#include "Weapons/AegisWeaponBase.h"
#include "Weapons/AegisWeaponInventoryComponent.h"

namespace AegisHudLook
{
	/** Glass of a panel: dark on the outer side, clear toward the middle of the screen; a lit rail and a cut corner on the outside. Dir +1 = opens to the right. */
	void Plate(FAegisHolo& H, float Dir, float Top, float Bottom, float Width, const FLinearColor& Accent, float Alpha, float Scan)
	{
		const float Cut = 26.f;
		const FVector2D P[5] = { { -20.f * Dir, Bottom }, { -20.f * Dir, Top + Cut }, { (-20.f + Cut) * Dir, Top }, { Width * Dir, Top }, { Width * Dir, Bottom } };
		const FLinearColor A = Fade(Glass, 0.56f * Alpha), Z = Fade(Glass, 0.f);
		const FLinearColor C[5] = { A, A, A, Z, Z };
		H.Poly(P, C, 1.f);
		// Fine lines on the glass.
		for (float Y = Top + 10.f; Y < Bottom - 2.f; Y += 7.f) { H.SlabFade(Dir > 0.f ? -18.f : -Width * 0.62f, Y, Width * 0.62f - 18.f, 0.6f, 0.f, Fade(Accent, Dir > 0.f ? 0.045f * Alpha : 0.f), Fade(Accent, Dir > 0.f ? 0.f : 0.045f * Alpha), 0.5f); }
		const FLinearColor Lit = Fade(Accent, 0.95f * Alpha), Dim = Fade(Accent, 0.f);
		H.Line({ -20.f * Dir, Bottom }, { -20.f * Dir, Top + Cut }, 2.4f, Fade(Accent, 0.25f * Alpha), Lit);
		H.Line({ -20.f * Dir, Top + Cut }, { (-20.f + Cut) * Dir, Top }, 2.4f, Lit, Lit);
		H.Line({ (-20.f + Cut) * Dir, Top }, { Width * 0.62f * Dir, Top }, 1.6f, Lit, Dim);
		H.Slab((-20.f + Cut) * Dir - (Dir > 0.f ? 0.f : 38.f), Top - 5.f, 38.f, 3.f, 0.f, Lit);
		// One band of light runs down the glass now and then.
		if (Scan >= 0.f && Scan <= 1.f)
		{
			const float Y = FMath::Lerp(Top, Bottom - 16.f, Scan), K = FMath::Sin(Scan * PI) * 0.10f * Alpha;
			H.Flush(); H.bAdditive = true;
			H.SlabFade(Dir > 0.f ? -18.f : -Width * 0.8f, Y, Width * 0.8f - 18.f, 14.f, 0.f, Fade(Accent, Dir > 0.f ? K : 0.f), Fade(Accent, Dir > 0.f ? 0.f : K), 9.f);
			H.Flush(); H.bAdditive = false;
		}
	}

	/** Small cut-corner chip with a sign for what was picked up. */
	void LootSign(FAegisHolo& H, EAegisLootType Type, float X, float Y, float R, const FLinearColor& C)
	{
		const float K = R * 0.35f;
		const FVector2D Chip[6] = { { X + K, Y }, { X + R, Y }, { X + R, Y + R - K }, { X + R - K, Y + R }, { X, Y + R }, { X, Y + K } };
		H.Poly(Chip, Fade(C, 0.20f)); H.Slab(X, Y + R - 2.f, R - K, 2.f, 0.f, C);
		const float M = X + R * 0.5f, N = Y + R * 0.5f, U = R * 0.5f;
		switch (Type)
		{
		case EAegisLootType::BioGelSmall: case EAegisLootType::BioGelLarge:
			H.Rect(M - U * 0.16f, N - U * 0.58f, U * 0.32f, U * 1.16f, C); H.Rect(M - U * 0.58f, N - U * 0.16f, U * 1.16f, U * 0.32f, C); break;
		case EAegisLootType::AmmoSmall: case EAegisLootType::AmmoUniversal:
			for (int32 i = -1; i <= 1; ++i)
			{
				const float Q = M + i * U * 0.46f;
				const FVector2D B[5] = { { Q - U * 0.15f, N + U * 0.55f }, { Q - U * 0.15f, N - U * 0.2f }, { Q, N - U * 0.6f }, { Q + U * 0.15f, N - U * 0.2f }, { Q + U * 0.15f, N + U * 0.55f } };
				H.Poly(B, C);
			}
			break;
		case EAegisLootType::ArmorShard:
		{
			const FVector2D B[5] = { { M - U * 0.52f, N - U * 0.5f }, { M + U * 0.52f, N - U * 0.5f }, { M + U * 0.46f, N + U * 0.1f }, { M, N + U * 0.62f }, { M - U * 0.46f, N + U * 0.1f } };
			H.Poly(B, C); break;
		}
		default:
		{
			FVector2D B[6];
			for (int32 i = 0; i < 6; ++i) { const float A = PI / 3.f * i; B[i] = { M + U * 0.58f * FMath::Cos(A), N + U * 0.58f * FMath::Sin(A) }; }
			H.Poly(B, Fade(C, 0.45f));
			for (int32 i = 0; i < 6; ++i) { H.Line(B[i], B[(i + 1) % 6], 1.8f, C); }
			break;
		}
		}
	}
}
using namespace AegisHudLook;

// ------------------------------------------------------------------------------------------------------------------ motion

void AAegisHUD::UpdateHoloMotion(const AAegisPlayerCharacter* Player)
{
	const UAegisHUDData& D = *HUDData;
	const double T = FPlatformTime::Seconds();
	const float Real = HoloTime > 0.0 ? FMath::Clamp(static_cast<float>(T - HoloTime), 0.f, 0.1f) : 0.f;
	HoloTime = T;
	if (Real <= 0.f || UGameplayStatics::IsGamePaused(this)) { return; }
	const float Shake = UAegisAccessibilityLibrary::Get()->CameraShakeScale;
	const FRotator Look = Player->GetControlRotation();
	const FVector Vel = Player->GetVelocity();
	if (!bHoloReady) { bHoloReady = true; HoloLook = Look; HoloFall = Vel.Z; HoloTurn = FVector2D::ZeroVector; }
	const FRotator Step = (Look - HoloLook).GetNormalized();
	HoloLook = Look;
	// A mouse gives its counts in bursts: the rate is smoothed a little before it pulls.
	const FVector2D Rate(FMath::Abs(Step.Yaw) > 60.f ? 0.f : Step.Yaw / Real, FMath::Abs(Step.Pitch) > 60.f ? 0.f : Step.Pitch / Real);
	HoloTurn = FMath::Vector2DInterpTo(HoloTurn, Rate, Real, 24.f);

	const FVector Local = FRotationMatrix(FRotator(0.f, Look.Yaw, 0.f)).InverseTransformVector(Vel);
	const float Max = D.HoloLagMax;
	FVector2D Goal(-HoloTurn.X * D.HoloLagPerTurn - Local.Y * 0.012f, HoloTurn.Y * D.HoloLagPerTurn + FMath::Clamp(Vel.Z * 0.022f, -30.f, 24.f));
	Goal.X = Max * FMath::Tanh(Goal.X / Max);
	Goal.Y = Max * 0.7f * FMath::Tanh(Goal.Y / (Max * 0.7f));
	float GoalDepth = FMath::Clamp(Local.X * 0.03f, -18.f, 30.f);                    // a sprint or a dash pulls them back a little
	// Steps of a run.
	const float Speed = Vel.Size2D();
	const bool bGround = Player->GetCharacterMovement() && Player->GetCharacterMovement()->IsMovingOnGround();
	if (bGround && Speed > 150.f)
	{
		HoloStride += Real * FMath::Lerp(7.f, 12.f, FMath::Clamp(Speed / 900.f, 0.f, 1.f));
		Goal.X += FMath::Sin(HoloStride) * 2.4f; Goal.Y += FMath::Abs(FMath::Cos(HoloStride)) * 3.4f;
	}
	// Kicks: landing, shots, hits.
	if (HoloFall < -250.f && Vel.Z > HoloFall * 0.25f) { HoloVel.Y += FMath::Min(1500.f, -HoloFall * 1.15f); }
	HoloFall = Vel.Z;
	const UAegisWeaponInventoryComponent* Inv = Player->GetWeaponInventory();
	const AAegisWeaponBase* Gun = Inv ? Inv->GetCurrentWeapon() : nullptr;
	if (Gun)
	{
		const int32 Shots = Gun->GetShotsFired();
		if (HoloGun.Get() == Gun && Shots > HoloShots)
		{
			const float Heavy = Gun->GetWeaponData() ? FMath::Clamp(18.f / FMath::Max(1, Gun->GetWeaponData()->MagazineSize), 0.35f, 2.6f) : 1.f;
			HoloVel.Y -= 110.f * Heavy; HoloVel.X += FMath::FRandRange(-60.f, 60.f) * Heavy; HoloDepthVel -= 260.f * Heavy;
			HoloShotAt = Now();
		}
		HoloShots = Shots; HoloGun = Gun;
	}
	const float K = D.HoloSpring, C = 2.f * D.HoloDamping * FMath::Sqrt(K);
	for (float Left = Real; Left > 1.e-5f; )
	{
		const float H = FMath::Min(Left, 1.f / 120.f);
		HoloVel += ((Goal - HoloPos) * K - HoloVel * C) * H; HoloPos += HoloVel * H;
		HoloDepthVel += ((GoalDepth - HoloDepth) * K - HoloDepthVel * C) * H; HoloDepth += HoloDepthVel * H;
		Left -= H;
	}
	HoloPos = HoloPos.ClampAxes(-Max * 1.6f, Max * 1.6f);
	HoloScale = Shake;

	// Trails of the bars: the lost part stays for a moment, then runs after the bar.
	const float Health = Player->GetHealth();
	if (Health >= HealthTrail || Player->IsDead()) { HealthTrail = Health; TrailHold = 0.38f; }
	else { TrailHold -= Real; if (TrailHold <= 0.f) { HealthTrail = FMath::Max(Health, HealthTrail - Real * FMath::Max(28.f, (HealthTrail - Health) * 4.f)); } }
	if (Health < LastHealthSeen - 0.5f) { TrailHold = FMath::Max(TrailHold, 0.38f); }
	if (Health > LastHealthSeen + 0.5f) { HealedAt = Now(); }
	LastHealthSeen = Health;
}

void AAegisHUD::HoloPanel(const FVector2D& Pivot, float Yaw, float Pitch, float Follow, TFunctionRef<void(FAegisHolo&)> Draw)
{
	const float S = UIScale(), T = Now();
	const FVector2D L = HoloPos * HoloScale * Follow;
	FVector2D Offset = L * S;
	const float Hurt = HurtFlashStrength * FMath::Square(FMath::Clamp(1.f - (T - HurtFlashStart) / 0.45f, 0.f, 1.f));
	if (Hurt > 0.01f)
	{
		Offset += FVector2D(FMath::PerlinNoise1D(T * 31.f + Pivot.X), FMath::PerlinNoise1D(T * 37.f + 9.f + Pivot.Y)) * 30.f * S * Hurt * HoloScale;
	}
	const FMatrix M = FAegisHolo::MakeMatrix(Canvas, Pivot, Yaw + L.X * 0.10f, Pitch - L.Y * 0.09f, L.X * 0.022f, Offset, HoloDepth * HoloScale * Follow * S);
	// Colour ghosts while a hit still rings in the visor.
	const float Split = Hurt * UAegisAccessibilityLibrary::Get()->ChromaticScale;
	if (Split > 0.03f)
	{
		for (int32 i = -1; i <= 1; i += 2)
		{
			Canvas->Canvas->PushRelativeTransform(FTranslationMatrix(FVector(9.f * S * Split * i, 1.5f * S * Split * i, 0.f)) * M);
			{ FAegisHolo H(Canvas, Pivot, S); H.bAdditive = true; H.Tint = i < 0 ? FLinearColor(1.f, 0.05f, 0.03f, 0.5f * Split) : FLinearColor(0.02f, 0.45f, 1.f, 0.5f * Split); Draw(H); }
			Canvas->Canvas->PopTransform();
		}
	}
	Canvas->Canvas->PushRelativeTransform(M);
	{ FAegisHolo H(Canvas, Pivot, S); Draw(H); }
	Canvas->Canvas->PopTransform();
}

// ------------------------------------------------------------------------------------------------------------------ vitals

float AAegisHUD::DrawVitals(const AAegisPlayerCharacter* Player)
{
	const UAegisHUDData& D = *HUDData;
	const float S = UIScale(), T = Now();
	const bool bCalm = UAegisAccessibilityLibrary::Get()->bReduceFlicker;
	const float MaxHealth = FMath::Max(1.f, Player->GetMaxHealth()), Health = Player->GetHealth(), Frac = FMath::Clamp(Health / MaxHealth, 0.f, 1.f);
	const int32 Plates = FMath::Max(1, Player->GetArmorPlateCount()), PlatesLeft = Player->GetArmorPlatesLeft();
	const float Armor = Player->GetArmor(), PerPlate = FMath::Max(1.f, Player->GetMaxArmor()) / Plates;
	bLastLowHealth = Frac < D.LowHealthFraction;
	bLastPlateLostShown = T - PlateLostStart < D.PlateLostTime;
	LastPlatesShown = PlatesLeft;
	const FString HealthText = FString::FromInt(FMath::CeilToInt(Health)), ArmorText = FString::FromInt(FMath::CeilToInt(Armor));
	LastVitalsText = FString::Printf(TEXT("%s | %s | %d/%d"), *HealthText, *ArmorText, PlatesLeft, Plates);
	const float Beat = bLastLowHealth ? (bCalm ? 1.f : FMath::Pow(0.5f + 0.5f * FMath::Cos(T * D.LowHealthPulseRate * 2.f * PI), 3.f)) : 0.f;   // two quick beats, like the heart sound
	const float Healed = FMath::Clamp(1.f - (T - HealedAt) / 0.6f, 0.f, 1.f), Since = T - PlateLostStart;
	const FLinearColor Main = bLastLowHealth ? FMath::Lerp(D.WarningColor, FLinearColor(1.f, 0.12f, 0.06f, 1.f), Beat) : FMath::Lerp(D.HealthColor, FLinearColor(0.35f, 1.f, 0.55f, 1.f), Healed);
	const FLinearColor Rail = bLastLowHealth ? D.WarningColor : D.HoloAccent;
	const float Scan = FMath::Fmod(T, 6.f) / 1.4f;

	const auto Draw = [&](FAegisHolo& H)
	{
		const float W = 400.f, SegH = 19.f, Lean = 7.f;
		Plate(H, 1.f, -136.f, 14.f, 470.f, Rail, 1.f, bCalm ? -1.f : Scan);
		H.BendWidth = W; H.Bend = 5.f;
		// Health: twenty cells, the last one drains like a bar.
		const int32 Cells = 20;
		const float Pitch = W / Cells, CellW = Pitch - 3.2f, Trail = FMath::Clamp(HealthTrail / MaxHealth, 0.f, 1.f);
		for (int32 i = 0; i < Cells; ++i)
		{
			const float X = i * Pitch, Fill = FMath::Clamp(Frac * Cells - i, 0.f, 1.f), Lost = FMath::Clamp(Trail * Cells - i, 0.f, 1.f);
			H.Slab(X, -SegH, CellW, SegH, Lean, Fade(Rail, 0.13f));
			if (Lost > Fill) { H.Slab(X, -SegH, CellW * Lost, SegH, Lean, FLinearColor(1.f, 0.35f, 0.22f, 0.9f)); }
			if (Fill > 0.f)
			{
				const FLinearColor Deep = bLastLowHealth ? Main * FLinearColor(0.7f, 0.7f, 0.7f, 1.f) : FMath::Lerp(Main, Rail, 0.72f), Cell = FMath::Lerp(Deep, Main, float(i) / Cells);   // cold at the root, white at the tip
				H.Slab(X, -SegH, CellW * Fill, SegH, Lean, Fade(Cell, 0.92f));
				H.Slab(X + Lean * 0.75f, -SegH, CellW * Fill, 4.f, Lean * 0.25f, FLinearColor(1.f, 1.f, 1.f, 0.42f), 0.6f);
			}
		}
		if (!H.bAdditive)
		{
			const FVector2D G[4] = { { Lean, -SegH }, { W * Frac + Lean, -SegH }, { W * Frac, 0.f }, { 0.f, 0.f } };
			if (Frac > 0.01f) { H.Glow(G, Fade(FMath::Lerp(Rail, Main, FMath::Max(Beat, Healed)), 0.16f + 0.25f * Beat + 0.35f * Healed), 15.f); }
		}
		// Plates: one cut cell each; the broken one jumps out of the row and burns away.
		const float Gap = 7.f, PlateW = (W - Gap * (Plates - 1)) / Plates, PY = -SegH - 7.f, PH = 12.f;
		for (int32 i = 0; i < Plates; ++i)
		{
			const float X = i * (PlateW + Gap) + 9.f, Fill = FMath::Clamp((Armor - i * PerPlate) / PerPlate, 0.f, 1.f);
			H.Slab(X, PY - PH, PlateW, PH, 4.4f, Fade(D.ArmorColor, 0.15f));
			if (Fill > 0.f)
			{
				H.SlabFade(X, PY - PH, PlateW * Fill, PH, 4.4f, Fade(D.ArmorColor, 0.75f), D.ArmorColor);
				H.Slab(X + 3.3f, PY - PH, PlateW * Fill, 2.6f, 1.1f, FLinearColor(0.8f, 0.95f, 1.f, 0.55f), 0.6f);
			}
			if (bLastPlateLostShown && i == PlateLostIndex)
			{
				const float K = Out3(Since / 0.45f), A = bCalm ? 0.6f * (1.f - K) : (1.f - K) * (FMath::Frac(T * 14.f) < 0.6f ? 1.f : 0.35f);
				H.Slab(X + 10.f * K, PY - PH - 16.f * K, PlateW * 0.48f, PH, 4.4f, Fade(D.WarningColor, A));
				H.Slab(X + PlateW * 0.52f + 26.f * K, PY - PH - 9.f * K, PlateW * 0.48f, PH, 4.4f, Fade(D.WarningColor, A));
			}
		}
		H.BendWidth = 0.f;
		// Numbers: health large, armour smaller on the far side.
		const float NY = PY - PH - 60.f, Pop = 1.f + 0.10f * Beat + 0.12f * Healed;
		const float CX = 12.f, CY = NY + 33.f, R = 11.f * Pop;
		H.Rect(CX - R * 0.3f, CY - R, R * 0.6f, R * 2.f, Main); H.Rect(CX - R, CY - R * 0.3f, R * 2.f, R * 0.6f, Main);
		const FVector2D Big = H.Text(HealthText, 39.f, 34.f, NY - 1.f, FMath::Lerp(D.TextColor, Main, bLastLowHealth ? 1.f : 0.25f), 0, 10.f, 0.6f);
		H.Text(FString::Printf(TEXT("/ %d"), FMath::RoundToInt(MaxHealth)), 14.f, 40.f + Big.X, NY + 28.f, Fade(Rail, 0.65f), 0, 20.f, 0.f);
		const float AX = W + 9.f;
		const FVector2D Small = H.Text(ArmorText, 24.f, AX, NY + 17.f, Armor > 0.5f ? D.ArmorColor : Fade(D.TextColor, 0.35f), 2, 10.f, 0.6f);
		const float QX = AX - Small.X - 21.f, QY = NY + 25.f;
		const FVector2D Shield[5] = { { QX - 8.f, QY - 1.f }, { QX + 8.f, QY - 1.f }, { QX + 7.f, QY + 9.f }, { QX, QY + 18.f }, { QX - 7.f, QY + 9.f } };
		H.Poly(Shield, Armor > 0.5f ? D.ArmorColor : Fade(D.TextColor, 0.3f));
		if (bLastPlateLostShown)
		{
			const float In = Out3(Since / 0.18f), A = FMath::Clamp((D.PlateLostTime - Since) / 0.3f, 0.f, 1.f);
			H.Slab(150.f - 20.f * (1.f - In), NY + 21.f, 118.f, 23.f, 6.f, Fade(D.WarningColor, 0.22f * A));
			H.Text(D.PlateLostText.ToString(), 14.f, 212.f - 20.f * (1.f - In), NY + 23.f, Fade(D.WarningColor, A), 1, 60.f);
		}
		if (const UAegisPlayerAssistComponent* Aid = Player->GetAssist(); Aid && Aid->HasCompanion())   // can Emre help him up now?
		{
			const float Wait = Aid->GetReviveCooldownLeft();
			const FLinearColor C = Wait <= 0.f ? D.HoloAccent : Fade(D.TextColor, 0.45f);
			const FVector2D Dot[4] = { { 14.f, -128.f }, { 19.f, -123.f }, { 14.f, -118.f }, { 9.f, -123.f } };
			H.Poly(Dot, C);
			H.Text(Wait <= 0.f ? FString(TEXT("EMRE  READY")) : FString::Printf(TEXT("EMRE  %d:%02d"), FMath::FloorToInt(Wait / 60.f), FMath::FloorToInt(FMath::Fmod(Wait, 60.f))), 11.f, 26.f, -131.f, C, 0, 100.f, 0.f);
		}
		DrawPickupRows(H, -152.f);
	};
	const FVector2D Pivot(D.HoloMargin.X * S, Canvas->ClipY - D.HoloMargin.Y * S);
	HoloPanel(Pivot, -D.HoloYaw, -3.f, 1.f, Draw);
	return Pivot.Y - 140.f * S;
}

void AAegisHUD::DrawPickupRows(FAegisHolo& H, float Y)
{
	const UAegisHUDData& D = *HUDData;
	const float T = Now();
	for (const FAegisHUDPickupMessage& M : PickupMessages)
	{
		const float Age = T - M.StartTime, Left = D.PickupMessageTime - Age;
		if (Left <= 0.f) { continue; }
		const float In = M.Count > 1 ? 1.f : Out3(Age / 0.16f), A = FMath::Clamp(Left / FMath::Max(0.05f, D.PickupFadeTime), 0.f, 1.f) * In, Pop = FMath::Clamp(1.f - Age / 0.25f, 0.f, 1.f);
		const FLinearColor C = D.PickupColors.Contains(M.Type) ? D.PickupColors[M.Type] : D.TextColor;
		const float X = -60.f * (1.f - In);
		Y -= 34.f;
		H.SlabFade(X - 6.f, Y, 270.f, 30.f, 0.f, Fade(Glass, 0.55f * A), Fade(Glass, 0.f));
		LootSign(H, M.Type, X, Y + 3.f, 24.f, Fade(C, A));
		H.Text(PickupMessageText(M), 15.f + 2.f * Pop, X + 36.f, Y + 5.f, Fade(FMath::Lerp(C, D.TextColor, 0.35f + 0.4f * Pop), A), 0, 40.f);
	}
}

void AAegisHUD::DrawPickups(float /*VitalsTop*/)
{
	// Drawn with the vitals panel (DrawPickupRows); here the old ones go.
	const float T = Now(), Keep = HUDData->PickupMessageTime;
	PickupMessages.RemoveAll([&](const FAegisHUDPickupMessage& M) { return T - M.StartTime >= Keep; });
}

// ------------------------------------------------------------------------------------------------------------------ weapon

void AAegisHUD::DrawAmmo(const AAegisWeaponBase* Weapon, const UAegisWeaponInventoryComponent* Inventory)
{
	const UAegisHUDData& D = *HUDData;
	const UAegisWeaponData* Data = Weapon->GetWeaponData();
	const float S = UIScale(), T = Now();
	const bool bCalm = UAegisAccessibilityLibrary::Get()->bReduceFlicker;
	const int32 Mag = Weapon->GetAmmoInMagazine(), Pool = Inventory->GetReserve(Data->AmmoPool), Size = FMath::Max(1, Data->MagazineSize);
	const bool bReload = Weapon->IsReloading(), bLow = !bReload && Mag <= FMath::FloorToInt(Size * D.AmmoLowFraction);
	const FString Name = Data->GetHUDName();
	LastAmmoText = FString::Printf(TEXT("%s%s | %d / %d"), *Name, bReload ? *(FString(TEXT("  ")) + D.ReloadingText.ToString()) : TEXT(""), Mag, Pool);

	if (ShownSlot != Inventory->GetCurrentSlot()) { SlotShownAt = ShownSlot == INDEX_NONE ? -100.0 : T; HoloGunAt = T; ShownSlot = Inventory->GetCurrentSlot(); }
	const float SlotAge = static_cast<float>(T - SlotShownAt), Enter = Out3((T - HoloGunAt) / 0.28f), Shot = FMath::Clamp(1.f - (T - HoloShotAt) / 0.12f, 0.f, 1.f);
	const float Pulse = bLow ? (bCalm ? 0.6f : 0.5f + 0.5f * FMath::Sin(T * 9.f)) : 0.f;
	const FLinearColor Rail = bLow ? FMath::Lerp(D.HoloAccent, D.WarningColor, 0.55f + 0.45f * Pulse) : D.HoloAccent, Count = bLow ? D.WarningColor : D.TextColor;
	const FAegisWorkbenchCard* Card = D.WorkbenchCards.Find(Data->WeaponId);
	const FTexture* Shape = Card && Card->Shape ? Card->Shape->GetResource() : nullptr;
	const float Scan = FMath::Fmod(T + 3.f, 6.f) / 1.4f;

	// Second fire mode (GDD §6.2).
	FString Alt; float AltFill = 1.f; bool bAltReady = true;
	switch (Data->AltFire)
	{
	case EAegisAltFire::ToggleFullAuto: Alt = Weapon->IsFullAuto() ? TEXT("FULL AUTO") : TEXT("SEMI"); break;
	case EAegisAltFire::AimGrenade: Alt = TEXT("SHOCK x2"); AltFill = Weapon->GetAltReadyAlpha(); bAltReady = Weapon->IsAltReady(); break;
	case EAegisAltFire::GravityWave: Alt = TEXT("GRAVITY"); AltFill = Weapon->GetAltReadyAlpha(); bAltReady = Weapon->IsAltReady(); break;
	case EAegisAltFire::Singularity: Alt = TEXT("SINGULARITY"); AltFill = Weapon->GetAltReadyAlpha(); bAltReady = Weapon->IsAltReady(); break;
	default: break;
	}

	const auto Draw = [&](FAegisHolo& H)
	{
		const float W = 400.f, SegH = 21.f, Lean = -7.f;
		Plate(H, -1.f, -136.f, 14.f, 470.f, Rail, 1.f, bCalm ? -1.f : Scan);
		// The weapon stands behind the numbers.
		if (Shape)
		{
			const float X = -424.f + 46.f * (1.f - Enter), GW = 262.f;
			H.Icon(Shape, X + 3.f, -148.f, GW, GW * 0.5f, FLinearColor(0.f, 0.f, 0.f, 0.45f * Enter));
			H.Icon(Shape, X, -151.f, GW, GW * 0.5f, Fade(FMath::Lerp(Rail, D.TextColor, 0.25f), (0.72f + 0.25f * Shot) * Enter));
		}
		// Magazine: one mark per round.
		H.BendWidth = W; H.Bend = 5.f;
		const int32 Marks = FMath::Min(Size, 60);
		const float Pitch = W / Marks, Mw = FMath::Max(1.6f, Pitch - FMath::Clamp(Pitch * 0.28f, 1.2f, 6.f)), Loaded = bReload ? Weapon->GetReloadProgress() * Marks : float(Mag) * Marks / Size;
		for (int32 i = 0; i < Marks; ++i)
		{
			const float X = -(i + 1) * Pitch + (Pitch - Mw), Fill = FMath::Clamp(Loaded - i, 0.f, 1.f);
			H.Slab(X, -SegH, Mw, SegH, Lean, Fade(Rail, 0.14f), 0.8f);
			if (Fill > 0.02f)
			{
				const FLinearColor C = bReload ? Fade(D.HoloAccent, 0.45f) : bLow ? Fade(D.WarningColor, 0.92f) : Fade(FMath::Lerp(FMath::Lerp(D.HealthColor, Rail, 0.72f), D.HealthColor, float(i) / Marks), 0.92f);
				H.Slab(X, -SegH * Fill, Mw, SegH * Fill, Lean * Fill, C, 0.8f);
			}
		}
		if (Shot > 0.f && !bReload && Mag < Size)                                     // the spent round falls out of the row
		{
			const float X = -(FMath::FloorToInt(Loaded) + 1) * Pitch + (Pitch - Mw), K = 1.f - Shot;
			H.Slab(X - 6.f * K, -SegH + 20.f * K, Mw, SegH, Lean, FLinearColor(1.f, 0.75f, 0.35f, Shot));
		}
		if (!H.bAdditive && Loaded > 0.f)
		{
			const float E = -FMath::Min(1.f, Loaded / Marks) * W;
			const FVector2D G[4] = { { E + Lean, -SegH }, { Lean, -SegH }, { 0.f, 0.f }, { E, 0.f } };
			H.Glow(G, Fade(bLow ? D.WarningColor : D.HoloAccent, 0.16f + 0.3f * Pulse), 14.f);
		}
		H.BendWidth = 0.f;
		// Numbers: the magazine large, the pool beside it.
		const FVector2D PoolSize = H.Text(FString::FromInt(Pool), 22.f, 0.f, -62.f, Fade(Pool > 0 ? D.TextColor : D.WarningColor, 0.8f), 2, 10.f, 0.3f);
		H.Line({ -PoolSize.X - 17.f, -34.f }, { -PoolSize.X - 8.f, -63.f }, 2.f, Fade(Rail, 0.7f));
		H.Text(FString::FromInt(Mag), 52.f * (1.f + 0.05f * Shot), -PoolSize.X - 24.f, -97.f - 3.f * Shot, Fade(FMath::Lerp(Count, FLinearColor::White, 0.5f * Shot), bReload ? 0.45f : 1.f), 2, 0.f, 0.6f + 0.6f * Pulse);
		// Name, active mods, state.
		const FVector2D NameSize = H.Text(Name, 16.f, 0.f, -129.f, Fade(D.TextColor, Enter), 2, 120.f, 0.4f);
		for (int32 i = 0; i < Weapon->GetPowerLevel(); ++i)
		{
			const float X = -NameSize.X - 20.f - i * 14.f;
			const FVector2D Diamond[4] = { { X, -125.f }, { X + 6.f, -118.f }, { X, -111.f }, { X - 6.f, -118.f } };
			H.Poly(Diamond, FLinearColor(1.f, 0.55f, 0.1f, 1.f));
		}
		if (bReload || Mag == 0)
		{
			const float A = bCalm ? 1.f : 0.65f + 0.35f * FMath::Sin(T * 12.f);
			H.Text(bReload ? D.ReloadingText.ToString() : D.EmptyText.ToString(), 13.f, -402.f, -44.f, Fade(bReload ? D.HoloAccent : D.WarningColor, A), 0, 120.f);
		}
		else if (!Alt.IsEmpty())
		{
			H.Text(Alt, 12.f, -402.f, -48.f, Fade(bAltReady ? D.TextColor : D.HoloAccent, bAltReady ? 0.95f : 0.55f), 0, 80.f);
			H.Slab(-402.f, -29.f, 118.f, 3.4f, 0.f, Fade(D.HoloAccent, 0.18f));
			H.Slab(-402.f, -29.f, 118.f * FMath::Clamp(AltFill, 0.f, 1.f), 3.4f, 0.f, bAltReady ? D.HealthColor : D.WarningColor);
		}
		// What he carries, for a moment after a change.
		if (SlotAge < D.SlotListTime)
		{
			const float A = FMath::Clamp((D.SlotListTime - SlotAge) / FMath::Max(0.01f, D.SlotListFade), 0.f, 1.f);
			float Y = -152.f;
			int32 Row = 0;
			for (int32 Key = Inventory->GetWeaponCount(); Key >= 1; --Key)
			{
				const AAegisWeaponBase* Other = Inventory->GetWeaponInSlot(Key - 1);
				if (!Other || !Other->GetWeaponData()) { continue; }
				const bool bHeld = Key - 1 == Inventory->GetCurrentSlot();
				const float In = Out3((SlotAge - 0.035f * Row++) / 0.18f), Ra = A * In * (bHeld ? 1.f : 0.72f), X = 50.f * (1.f - In);
				Y -= 38.f;
				H.SlabFade(X - 250.f, Y, 250.f, 34.f, 0.f, Fade(Glass, 0.f), Fade(bHeld ? Rail * FLinearColor(0.35f, 0.35f, 0.35f, 1.f) : Glass, 0.6f * Ra));
				if (bHeld) { H.Rect(X - 2.f, Y, 4.f, 34.f, Fade(Rail, Ra)); }
				const FAegisWorkbenchCard* Oc = D.WorkbenchCards.Find(Other->GetWeaponData()->WeaponId);
				if (Oc && Oc->Shape) { H.Icon(Oc->Shape->GetResource(), X - 108.f, Y + 1.f, 64.f, 32.f, Fade(bHeld ? D.TextColor : D.HoloAccent, Ra)); }
				H.Text(Other->GetWeaponData()->GetHUDName(), 13.f, X - 118.f, Y + 8.f, Fade(D.TextColor, Ra), 2, 60.f, 0.f);
				H.Text(FString::FromInt(Key), 16.f, X - 14.f, Y + 5.f, Fade(bHeld ? D.TextColor : D.HoloAccent, Ra), 2, 0.f, 0.f);
			}
		}
	};
	HoloPanel(FVector2D(Canvas->ClipX - D.HoloMargin.X * S, Canvas->ClipY - D.HoloMargin.Y * S), D.HoloYaw, -3.f, 1.f, Draw);
}

// ------------------------------------------------------------------------------------------------------------------ rank

void AAegisHUD::DrawStyle()
{
	// GDD §4.14: style rank (D .. VALKYRIE) top right; optional element, on by default.
	const UAegisStyleSubsystem* Style = UAegisStyleSubsystem::Get(this);
	if (!Style || !Style->IsHudVisible() || Style->GetScore() < 1.f) { return; }
	const UAegisHUDData& D = *HUDData;
	const float S = UIScale(), T = Now();
	const int32 Rank = static_cast<int32>(Style->GetRank());
	if (Rank != HoloRank) { if (Rank > HoloRank) { HoloRankAt = T; } HoloRank = Rank; }
	const float Pop = FMath::Square(FMath::Clamp(1.f - (T - HoloRankAt) / 0.35f, 0.f, 1.f));
	const FString Name = UAegisStyleSubsystem::RankName(Style->GetRank());
	const FLinearColor C = Style->GetRank() >= EAegisStyleRank::S ? FLinearColor(1.f, 0.62f, 0.12f, 1.f) : D.TextColor;
	const auto Draw = [&](FAegisHolo& H)
	{
		H.SlabFade(-260.f, 0.f, 276.f, 86.f, 0.f, Fade(Glass, 0.f), Fade(Glass, 0.5f));
		H.Line({ 16.f, 86.f }, { 16.f, 0.f }, 2.4f, Fade(C, 0.2f), C);
		H.Text(Name, (Name.Len() > 2 ? 34.f : 46.f) * (1.f + 0.45f * Pop), 0.f, Name.Len() > 2 ? 14.f : 2.f, FMath::Lerp(C, FLinearColor::White, Pop), 2, 40.f, 0.7f + Pop);
		for (int32 i = 0; i < 10; ++i)
		{
			const float X = -18.4f * (10 - i), Fill = FMath::Clamp(Style->GetRankProgress() * 10.f - i, 0.f, 1.f);
			H.Slab(X, 72.f, 15.4f, 6.f, -2.f, Fade(C, 0.16f));
			if (Fill > 0.f) { H.Slab(X, 72.f, 15.4f * Fill, 6.f, -2.f, C); }
		}
	};
	HoloPanel(FVector2D(Canvas->ClipX - D.HoloMargin.X * S, D.HoloMargin.Y * 0.8f * S), D.HoloYaw, 3.f, 0.9f, Draw);
}

// ------------------------------------------------------------------------------------------------------------------ around the crosshair (still)

void AAegisHUD::DrawCrosshair(const AAegisWeaponBase* Weapon)
{
	const UAegisHUDData& D = *HUDData;
	const float S = UIScale();
	// GDD §21.4: through the sight only its own red dot is left (the cross would cover the target), and no cross while a weapon is looked at.
	const AAegisPlayerCharacter* Holder = Cast<AAegisPlayerCharacter>(GetOwningPawn());
	const UAegisFPRigComponent* Rig = Holder ? Holder->GetFPRig() : nullptr;
	const float A = Rig && Rig->IsInspecting() ? 0.f : 1.f - FMath::SmoothStep(0.25f, 0.7f, Weapon->GetAimAlpha());
	const float Kick = FMath::Clamp(1.f - (Now() - HoloShotAt) / 0.16f, 0.f, 1.f);
	const float Spread = Weapon->GetWeaponData()->SpreadDegrees * (Weapon->IsAiming() ? D.CrosshairAimSpreadScale : 1.f);
	const float Gap = D.CrosshairBaseGap + D.CrosshairGapPerDegree * Spread + 5.f * Kick * Kick;
	LastCrosshairGap = (A <= 0.01f ? D.CrosshairBaseGap : Gap) * S;
	if (A <= 0.01f) { return; }
	FAegisHolo H(Canvas, FVector2D(Canvas->ClipX * 0.5f, Canvas->ClipY * 0.5f), S);
	const FLinearColor C = Fade(D.CrosshairColor, A), Edge(0.f, 0.f, 0.f, 0.45f * A);
	const float Th = D.CrosshairThickness;
	if (Spread >= 2.5f)                                                               // pellets: four brackets of the cone
	{
		for (int32 i = 0; i < 4; ++i)
		{
			const float Mid = 45.f + 90.f * i;
			H.Arc(FVector2D::ZeroVector, Gap + 7.f, Mid - 24.f, Mid + 24.f, Th + 2.f, Edge);
			H.Arc(FVector2D::ZeroVector, Gap + 7.f, Mid - 23.f, Mid + 23.f, Th, C);
		}
	}
	else
	{
		const FVector2D Dirs[4] = { { 1, 0 }, { -1, 0 }, { 0, 1 }, { 0, -1 } };
		for (const FVector2D& V : Dirs)
		{
			H.Line(V * (Gap - 1.f), V * (Gap + D.CrosshairLength + 1.f), Th + 2.f, Edge);
			H.Line(V * Gap, V * (Gap + D.CrosshairLength), Th, C);
		}
	}
	H.Rect(-1.8f, -1.8f, 3.6f, 3.6f, Edge); H.Rect(-1.f, -1.f, 2.f, 2.f, C);
}

void AAegisHUD::DrawChronoAndDash(const AAegisPlayerCharacter* Player)
{
	const UAegisHUDData& D = *HUDData;
	const float S = UIScale(), T = Now();
	FAegisHolo H(Canvas, FVector2D(Canvas->ClipX * 0.5f, Canvas->ClipY * 0.5f), S);
	// ---- Chrono: cells on an arc under the crosshair. Full and unused it steps back, so the middle of the picture stays clear. ----
	if (const UAegisChronoComponent* Chrono = Player->GetChrono())
	{
		const float Fill = FMath::Clamp(Chrono->GetEnergy() / 100.f, 0.f, 1.f);
		const UAegisCombatTuning* Tuning = Player->GetCombatTuning();
		const float MinFill = Tuning ? FMath::Clamp(Tuning->ChronoMinActivatePercent / 100.f, 0.f, 1.f) : 0.f;
		const bool bActive = Chrono->IsChronoActive(), bCan = Chrono->CanStartChrono();
		if (bCan && !bChronoWasReady) { ChronoReadyAt = T; }
		bChronoWasReady = bCan;
		if (FMath::Abs(Fill - LastChronoFill) > 0.002f || bActive || Fill < 0.99f) { ChronoBusyAt = T; }
		const float Rest = FMath::Lerp(1.f, 0.38f, FMath::SmoothStep(1.5f, 2.4f, T - ChronoBusyAt)), Flash = FMath::Clamp(1.f - (T - ChronoReadyAt) / 0.5f, 0.f, 1.f);
		const FLinearColor C = FMath::Lerp(bActive ? D.ChronoActiveColor : bCan ? D.ChronoReadyColor : D.ChronoChargingColor, FLinearColor::White, 0.7f * Flash);
		const int32 Cells = 16;
		const float Half = D.ChronoArcHalfAngle, Step = 2.f * Half / Cells, R = D.ChronoArcRadius + (bActive ? 2.f * FMath::Sin(T * 9.f) : 0.f) + 5.f * Flash;
		for (int32 i = 0; i < Cells; ++i)
		{
			const float From = -Half + i * Step + 0.7f, Span = Step - 1.4f, F = FMath::Clamp(Fill * Cells - i, 0.f, 1.f);
			H.Arc(FVector2D::ZeroVector, R, From, From + Span, D.ChronoArcThickness, Fade(D.EmptyColor, Rest));
			if (F > 0.f) { H.Arc(FVector2D::ZeroVector, R, From, From + Span * F, D.ChronoArcThickness, Fade(C, Rest)); }
		}
		if (bActive || Flash > 0.f) { H.Flush(); H.bAdditive = true; H.Arc(FVector2D::ZeroVector, R, -Half, -Half + 2.f * Half * Fill, 13.f, Fade(C, 0.10f + 0.25f * Flash)); H.Flush(); H.bAdditive = false; }
		const float Mark = FMath::DegreesToRadians(-Half + 2.f * Half * MinFill);     // from here on it can be switched on
		const FVector2D Dir(FMath::Sin(Mark), FMath::Cos(Mark));
		H.Line(Dir * (R + 4.f), Dir * (R + 4.f + D.ChronoMarkLength), 1.6f, Fade(D.TextColor, 0.8f * Rest));
		LastChronoFill = Fill;
	}
	// ---- Dash: a chevron per charge on the smaller arc ----
	const UAegisCharacterMovementComponent* Move = Player->GetAegisMovement();
	const UAegisMovementTuning* MoveTuning = Move ? Move->GetTuning() : nullptr;
	if (Move && MoveTuning)
	{
		const int32 Max = FMath::Max(1, MoveTuning->DashCharges), Charges = FMath::Clamp(Move->GetDashCharges(), 0, Max);
		if (Charges < Max) { DashBusyAt = T; }
		const float Rest = FMath::Lerp(1.f, 0.38f, FMath::SmoothStep(1.5f, 2.4f, T - DashBusyAt)), Total = Max * D.DashNotchAngle + (Max - 1) * D.DashNotchGapAngle;
		for (int32 i = 0; i < Max; ++i)
		{
			const float From = -Total * 0.5f + i * (D.DashNotchAngle + D.DashNotchGapAngle), F = i < Charges ? 1.f : i == Charges ? FMath::Clamp(Move->GetDashRechargeAlpha(), 0.f, 1.f) : 0.f;
			H.Arc(FVector2D::ZeroVector, D.DashArcRadius, From, From + D.DashNotchAngle, D.DashNotchThickness, Fade(D.EmptyColor, Rest));
			if (F > 0.f) { H.Arc(FVector2D::ZeroVector, D.DashArcRadius, From, From + D.DashNotchAngle * F, D.DashNotchThickness, Fade(D.DashReadyColor, Rest * (i < Charges ? 1.f : 0.5f))); }
		}
		LastDashShown = Charges;
	}
}

void AAegisHUD::DrawArc(const FVector2D& Centre, float Radius, float FromDeg, float ToDeg, float Thickness, const FLinearColor& Color, int32 /*Segments*/)
{
	FAegisHolo H(Canvas, Centre, 1.f);
	H.Arc(FVector2D::ZeroVector, Radius, FromDeg, ToDeg, Thickness, Color);
}

void AAegisHUD::DrawKeyPrompt(const FString& Full, float CentreX, float Y, float Hold, const FLinearColor& Accent, float Big)
{
	// "[E] Lights off" -> a key cap and the words on glass; the cap fills while the key is held.
	FString Key, Words = Full;
	if (Full.StartsWith(TEXT("["))) { Full.RightChop(1).Split(TEXT("]"), &Key, &Words); Words.TrimStartInline(); }
	const UAegisHUDData& D = *HUDData;
	const float S = UIScale() * Big, T = Now();
	if (Full != PromptShown || T - PromptSeenAt > 0.15f) { PromptShown = Full; PromptAt = T; }
	PromptSeenAt = T;
	const float In = Out3((T - PromptAt) / 0.16f), Size = 15.f * D.PromptTextScale;
	const FVector2D Kw = Key.IsEmpty() ? FVector2D::ZeroVector : FAegisHolo::Measure(Key, Size * S, 0.f) / S, Ww = FAegisHolo::Measure(Words, Size * S, 30.f) / S;
	const float Cap = Key.IsEmpty() ? 0.f : FMath::Max(30.f, Kw.X + 18.f), W = Cap + (Cap > 0.f ? 13.f : 0.f) + Ww.X, X = -W * 0.5f, Ht = 30.f;
	FAegisHolo H(Canvas, FVector2D(CentreX, Y + 8.f * (1.f - In) * S), S);
	H.Tint = FLinearColor(1.f, 1.f, 1.f, In * Accent.A);
	const FLinearColor G = Fade(Glass, 0.62f), Z = Fade(Glass, 0.f);
	H.SlabFade(X - 60.f, -6.f, 60.f, Ht + 12.f, 0.f, Z, G); H.Rect(X, -6.f, W, Ht + 12.f, G); H.SlabFade(X + W, -6.f, 60.f, Ht + 12.f, 0.f, G, Z);
	H.Line({ X - 40.f, Ht + 6.f }, { 0.f, Ht + 6.f }, 1.4f, Fade(Accent, 0.f), Fade(Accent, 0.8f)); H.Line({ 0.f, Ht + 6.f }, { X + W + 40.f, Ht + 6.f }, 1.4f, Fade(Accent, 0.8f), Fade(Accent, 0.f));
	if (Cap > 0.f)
	{
		const float K = 7.f;
		const FVector2D P[6] = { { X + K, 0.f }, { X + Cap, 0.f }, { X + Cap, Ht - K }, { X + Cap - K, Ht }, { X, Ht }, { X, K } };
		H.Poly(P, Fade(Accent, 0.18f));
		for (int32 i = 0; i < 6; ++i) { H.Line(P[i], P[(i + 1) % 6], 1.6f, Accent); }
		if (Hold > 0.f) { const float F = Ht * FMath::Clamp(Hold, 0.f, 1.f); H.Rect(X + 2.f, Ht - F, Cap - 4.f, F, Fade(Accent, 0.85f)); }
		H.Text(Key, Size, X + Cap * 0.5f, (Ht - Kw.Y) * 0.5f, Hold > 0.5f ? FLinearColor(0.01f, 0.02f, 0.03f, 1.f) : FLinearColor::White, 1, 0.f, 0.f);
	}
	H.Text(Words, Size, X + W, (Ht - Ww.Y) * 0.5f, D.TextColor, 2, 30.f, 0.2f);
}

// ------------------------------------------------------------------------------------------------------------------ bosses, objective

void AAegisHUD::DrawBosses()
{
	// GDD §8: every boss has a health bar at the top with its name and phase notches; a 2-3 s name card at the start.
	TArray<UAegisBossComponent*> Bosses;
	UAegisBossComponent::GetActiveBosses(GetWorld(), Bosses);
	const float S = UIScale();
	float Y = HUDData->Margin * 0.75f * S;
	BossBarsBottom = Y;
	for (UAegisBossComponent* B : Bosses)
	{
		if (!B->IsEngaged() || !B->GetData()) { continue; }
		if (const AAegisEnemyBase* Twin = B->GetTwin())
		{
			const UAegisBossComponent* TB = Twin->GetBoss();
			if (TB && TB < B && !TB->IsDefeated()) { continue; }   // a pair is drawn once, by the lower pointer
		}
		if (B->IsDefeated()) { continue; }
		DrawBossBar(B, Y);
		BossBarsBottom = Y;
		const float A = B->GetNameCardAlpha();
		if (A > 0.01f && !B->HadIntro())   // the intro scene shows its own card
		{
			FAegisHolo H(Canvas, FVector2D(Canvas->ClipX * 0.5f, Canvas->ClipY * 0.27f), S);
			H.Tint = FLinearColor(1.f, 1.f, 1.f, A);
			const FLinearColor G = Fade(Glass, 0.7f), Z = Fade(Glass, 0.f), C = HUDData->WarningColor;
			H.SlabFade(-620.f, 0.f, 620.f, 118.f, 0.f, Z, G); H.SlabFade(0.f, 0.f, 620.f, 118.f, 0.f, G, Z);
			H.Line({ -480.f * A, 0.f }, { 0.f, 0.f }, 2.f, Fade(C, 0.f), C); H.Line({ 0.f, 0.f }, { 480.f * A, 0.f }, 2.f, C, Fade(C, 0.f));
			H.Text(B->GetData()->BossName.ToString().ToUpper(), 44.f, 0.f, 10.f, HUDData->TextColor, 1, 160.f, 0.5f);
			H.Text(B->GetData()->Title.ToString().ToUpper(), 17.f, 0.f, 80.f, C, 1, 320.f, 0.3f);
		}
	}
}

void AAegisHUD::DrawBossBar(UAegisBossComponent* B, float& Y)
{
	const UAegisHUDData& D = *HUDData;
	const float S = UIScale(), T = Now(), Dt = FMath::Clamp(FApp::GetDeltaTime(), 0.0, 0.1);
	TArray<UAegisBossComponent*> Bars;
	Bars.Add(B);
	if (AAegisEnemyBase* Twin = B->GetTwin()) { if (UAegisBossComponent* TB = Twin->GetBoss()) { Bars.Add(TB); } }
	for (UAegisBossComponent* Bar : Bars)
	{
		FBossTrail& Tr = BossTrails.FindOrAdd(Bar);
		const float F = Bar->GetHealthFraction();
		if (F >= Tr.Value) { Tr.Value = F; Tr.Hold = 0.5f; }
		else if (F < Tr.Last - 0.0005f) { Tr.Hold = 0.5f; Tr.HitAt = T; }
		if ((Tr.Hold -= Dt) <= 0.f) { Tr.Value = FMath::Max(F, Tr.Value - Dt * FMath::Max(0.05f, (Tr.Value - F) * 3.f)); }
		Tr.Last = F;
		if (Tr.SeenAt < 0.f) { Tr.SeenAt = T; }
	}
	const float Open = Out3((T - BossTrails[B].SeenAt) / 0.7f), W = 780.f * Open;
	const FAegisBossPhase* Ph = B->GetData()->Phases.IsValidIndex(B->GetPhaseIndex()) ? &B->GetData()->Phases[B->GetPhaseIndex()] : nullptr;
	const FString Name = B->GetData()->BossName.ToString().ToUpper(), Label = Ph ? Ph->Label.ToString() : FString();
	const float Row = 25.f, High = 40.f + Row * Bars.Num() + (Label.IsEmpty() ? 0.f : 19.f);
	const auto Draw = [&](FAegisHolo& H)
	{
		const FLinearColor G = Fade(Glass, 0.62f), Z = Fade(Glass, 0.f);
		H.SlabFade(-W * 0.62f, -8.f, W * 0.62f, High + 10.f, 0.f, Z, G); H.SlabFade(0.f, -8.f, W * 0.62f, High + 10.f, 0.f, G, Z);
		H.Text(Name, 21.f, 0.f, 0.f, Fade(D.TextColor, Open), 1, 220.f, 0.45f);
		float BY = 37.f;
		for (UAegisBossComponent* Bar : Bars)
		{
			const FBossTrail& Tr = BossTrails[Bar];
			const float F = Bar->GetHealthFraction(), X = -W * 0.5f, BH = 13.f, Lean = 8.f, Hit = FMath::Clamp(1.f - (T - Tr.HitAt) / 0.12f, 0.f, 1.f);
			const bool bWeak = Bar->IsWeakWindowOpen();
			FLinearColor Fill = bWeak ? FLinearColor(1.f, 0.62f, 0.1f, 1.f) : Bar->IsEnraged() ? FLinearColor(1.f, 0.10f, 0.05f, 1.f) : FLinearColor(0.86f, 0.16f, 0.10f, 1.f);
			if (Bar->IsInTransition()) { Fill = FLinearColor(0.6f, 0.65f, 0.7f, 1.f); }
			H.Slab(X - 3.f, BY - 3.f, W + 6.f, BH + 6.f, Lean + 2.f, FLinearColor(0.f, 0.f, 0.f, 0.55f));
			H.Slab(X, BY, W, BH, Lean, Fade(Fill, 0.14f));
			if (Tr.Value > F) { H.Slab(X + W * F, BY, W * (Tr.Value - F), BH, Lean, FLinearColor(1.f, 0.86f, 0.62f, 0.85f)); }
			if (F > 0.f)
			{
				H.SlabFade(X, BY, W * F, BH, Lean, Fill * FLinearColor(0.62f, 0.62f, 0.62f, 1.f), FMath::Lerp(Fill, FLinearColor::White, 0.6f * Hit));
				H.Slab(X + Lean * 0.7f, BY, W * F, 3.4f, Lean * 0.3f, FLinearColor(1.f, 1.f, 1.f, 0.26f), 0.6f);
				const FVector2D Shape[4] = { { X + Lean, BY }, { X + W * F + Lean, BY }, { X + W * F, BY + BH }, { X, BY + BH } };
				if (!H.bAdditive) { H.Glow(Shape, Fade(Fill, 0.16f + 0.25f * Hit + (bWeak ? 0.2f + 0.15f * FMath::Sin(T * 10.f) : 0.f)), 13.f); }
			}
			for (int32 i = 1; i < Bar->GetPhaseCount(); ++i)                          // phase notch
			{
				const float Nx = X + W * Bar->GetPhaseThreshold(i) + Lean * 0.5f;
				const FVector2D N[4] = { { Nx, BY - 6.f }, { Nx + 5.f, BY - 0.5f }, { Nx, BY + 5.f }, { Nx - 5.f, BY - 0.5f } };
				H.Line({ Nx + Lean * 0.5f, BY }, { Nx - Lean * 0.5f, BY + BH }, 2.4f, FLinearColor(0.f, 0.f, 0.f, 0.9f));
				H.Poly(N, F > Bar->GetPhaseThreshold(i) ? D.TextColor : Fade(D.TextColor, 0.35f));
			}
			if (const float Left = Bar->GetReviveCountdown(); Left > 0.f) { H.Text(FString::FromInt(FMath::CeilToInt(Left)), 20.f, X + W + 22.f, BY - 8.f, D.WarningColor); }
			BY += Row;
		}
		if (!Label.IsEmpty()) { H.Text(Label, 13.f, 0.f, BY - 4.f, Fade(D.TextColor, 0.75f * Open), 1, 90.f, 0.f); }
	};
	HoloPanel(FVector2D(Canvas->ClipX * 0.5f, Y), 0.f, 13.f, 0.55f, Draw);
	Y += (High + 8.f) * S;
}

void AAegisHUD::DrawObjectiveLine()
{
	const UAegisObjectiveSubsystem* Sub = UAegisObjectiveSubsystem::Get(this);
	FAegisObjective O;
	if (!Sub || !Sub->GetTop(O)) { ObjectiveShown.Reset(); return; }
	DrawObjective(O, 1);
}

void AAegisHUD::DrawObjective(const FAegisObjective& O, int32 Parts)
{
	const float S = UIScale(), T = Now();
	LastObjectiveText = O.Line.ToString();
	if (ObjectiveShown != LastObjectiveText) { ObjectiveShown = LastObjectiveText; ObjectiveAt = T; }
	const float In = Out3((T - ObjectiveAt) / 0.4f), News = FMath::Clamp(1.f - (T - ObjectiveAt) / 1.2f, 0.f, 1.f);
	const float Beat = O.bAlarm && !UAegisAccessibilityLibrary::Get()->bReduceFlicker ? 0.6f + 0.4f * FMath::Sin(T * 11.f) : 1.f;
	const bool bBar = O.Progress >= 0.f, bState = !O.State.IsEmpty();
	const FLinearColor C = O.Color;
	const auto Draw = [&](FAegisHolo& H)
	{
		const float High = 40.f + (bBar ? 19.f : 0.f) + (bState ? 23.f : 0.f), W = 380.f * In;
		const FLinearColor G = Fade(Glass, 0.62f), Z = Fade(Glass, 0.f);
		H.SlabFade(-W, -6.f, W, High + 6.f, 0.f, Z, G); H.SlabFade(0.f, -6.f, W, High + 6.f, 0.f, G, Z);
		H.Line({ -W * 0.8f, -6.f }, { 0.f, -6.f }, 1.6f, Fade(C, 0.f), Fade(C, 0.9f)); H.Line({ 0.f, -6.f }, { W * 0.8f, -6.f }, 1.6f, Fade(C, 0.9f), Fade(C, 0.f));
		const FVector2D Size = H.Text(O.Line.ToString(), 19.f, 0.f, 0.f, Fade(FMath::Lerp(O.bAlarm ? C : FLinearColor::White, C, News), In * Beat), 1, 90.f, 0.35f + News);
		for (int32 i = -1; i <= 1; i += 2)                                            // a chevron on both sides
		{
			const float X = i * (Size.X * 0.5f + 26.f + 14.f * News), Y = Size.Y * 0.52f;
			H.Line({ X, Y - 7.f }, { X - i * 7.f, Y }, 2.4f, Fade(C, In)); H.Line({ X - i * 7.f, Y }, { X, Y + 7.f }, 2.4f, Fade(C, In));
		}
		float Y = 36.f;
		if (bBar)
		{
			const int32 Cells = 24;
			const float K = FMath::Clamp(O.Progress, 0.f, 1.f), Bw = 432.f, Step = Bw / Cells;
			for (int32 i = 0; i < Cells; ++i)
			{
				const float X = -Bw * 0.5f + i * Step + (Parts > 1 ? (i * Parts / Cells - (Parts - 1) * 0.5f) * 12.f : 0.f), F = FMath::Clamp(K * Cells - i, 0.f, 1.f);
				H.Slab(X, Y, Step - 2.6f, 9.f, 3.f, Fade(C, 0.17f));
				if (F > 0.f) { H.Slab(X, Y, (Step - 2.6f) * F, 9.f, 3.f, Fade(C, 0.95f * Beat)); }
			}
			if (O.bPercent) { H.Text(FString::Printf(TEXT("%%%d"), FMath::FloorToInt(K * 100.f)), 19.f, Bw * 0.5f + 16.f + (Parts - 1) * 6.f, Y - 10.f, C); }
			Y += 17.f;
		}
		if (bState) { H.Text(O.State.ToString(), 13.f, 0.f, Y, Fade(C, In), 1, 70.f, 0.2f); }
	};
	HoloPanel(FVector2D(Canvas->ClipX * 0.5f, BossBarsBottom + 14.f * S), 0.f, 13.f, 0.55f, Draw);
}

// ------------------------------------------------------------------------------------------------------------------ words

void AAegisHUD::DrawSubtitles()
{
	// GDD §13: subtitles at the bottom centre; size, background and speaker name are options; SFX captions get a direction arrow.
	const UAegisSubtitleSubsystem* Sub = UAegisSubtitleSubsystem::Get(this);
	if (!Sub) { return; }
	const TArray<FAegisSubtitleLine> Lines = Sub->GetActiveLines();
	const UAegisAccessibilitySettings* A = UAegisAccessibilityLibrary::Get();
	const float S = UIScale(), Size = 17.f * A->SubtitleScale;
	const APlayerController* PC = GetOwningPlayerController();
	float Y = -150.f;
	LastSubtitleTexts.Reset();
	FAegisHolo H(Canvas, FVector2D(Canvas->ClipX * 0.5f, Canvas->ClipY), S);
	for (int32 i = Lines.Num() - 1; i >= 0; --i)
	{
		const FAegisSubtitleLine& L = Lines[i];
		FString Who, Words = L.Text.ToString();
		if (L.bSfx)
		{
			// left / right / behind arrow from the view direction to the sound
			FString Arrow;
			if (PC && PC->GetPawn())
			{
				const FVector To = (L.Location - PC->GetPawn()->GetActorLocation()).GetSafeNormal2D(), Fwd = PC->GetControlRotation().Vector().GetSafeNormal2D();
				const float Side = FVector::CrossProduct(Fwd, To).Z, Front = FVector::DotProduct(Fwd, To);
				Arrow = Front < -0.5f ? TEXT("v ") : (Side > 0.25f ? TEXT("> ") : (Side < -0.25f ? TEXT("< ") : TEXT("^ ")));
			}
			Words = FString::Printf(TEXT("%s[%s]"), *Arrow, *Words);
			LastSubtitleTexts.Add(Words);
		}
		else
		{
			LastSubtitleTexts.Add(A->bSubtitleSpeakerNames ? FString::Printf(TEXT("%s: %s"), *L.Speaker.ToString(), *Words) : Words);
			if (A->bSubtitleSpeakerNames) { Who = L.Speaker.ToString().ToUpper(); }
		}
		// Long lines break: the words must stay between the two panels in the lower corners.
		const float Spacing = 15.f, Widest = 900.f;
		const FVector2D Nd = Who.IsEmpty() ? FVector2D::ZeroVector : FAegisHolo::Measure(Who, Size * 0.86f * S, 80.f) / S;
		const float Gap = Who.IsEmpty() ? 0.f : 20.f;
		TArray<FString> Rows;
		{
			const float Full = FAegisHolo::Measure(Words, Size * S, Spacing).X / S, Room = Widest - Nd.X - Gap;
			const int32 Want = FMath::Max(1, FMath::CeilToInt(Full / Room));
			TArray<FString> Parts;
			Words.ParseIntoArray(Parts, TEXT(" "));
			FString Row;
			for (const FString& P : Parts)
			{
				const FString Next = Row.IsEmpty() ? P : Row + TEXT(" ") + P;
				// Rows of about the same length, never wider than the room.
				if (!Row.IsEmpty() && Want > 1 && (FAegisHolo::Measure(Next, Size * S, Spacing).X / S > Room || (Rows.Num() < Want - 1 && FAegisHolo::Measure(Row, Size * S, Spacing).X / S >= Full / Want * 0.97f))) { Rows.Add(Row); Row = P; }
				else { Row = Next; }
			}
			Rows.Add(Row);
		}
		float Longest = 0.f, RowHt = 0.f;
		for (const FString& Row : Rows) { const FVector2D M = FAegisHolo::Measure(Row, Size * S, Spacing) / S; Longest = FMath::Max(Longest, M.X); RowHt = FMath::Max(RowHt, M.Y); }
		const float W = Longest + Nd.X + Gap, X = -W * 0.5f, Ht = RowHt * Rows.Num() + 10.f;
		Y -= Ht;
		if (A->SubtitleBackgroundOpacity > 0.01f)
		{
			const FLinearColor G(0.f, 0.f, 0.f, A->SubtitleBackgroundOpacity), Z(0.f, 0.f, 0.f, 0.f);
			H.SlabFade(X - 46.f, Y, 46.f, Ht, 0.f, Z, G, 0.3f); H.Rect(X, Y, W, Ht, G, 0.3f); H.SlabFade(X + W, Y, 46.f, Ht, 0.f, G, Z, 0.3f);
		}
		const FLinearColor C = L.bSfx ? FLinearColor(0.75f, 0.78f, 0.8f, 1.f) : L.Speaker == TEXT("Valkyrie") ? HUDData->ArmorColor : L.Speaker == TEXT("Emre") ? FLinearColor(0.35f, 0.95f, 0.85f, 1.f) : FLinearColor(1.f, 0.66f, 0.28f, 1.f);
		if (!Who.IsEmpty())
		{
			H.Text(Who, Size * 0.86f, X, Y + 5.f + (RowHt - Nd.Y) * 0.6f, C, 0, 80.f, 0.f);
			H.Rect(X + Nd.X + 9.f, Y + 9.f, 2.f, Ht - 18.f, Fade(C, 0.8f));
		}
		for (int32 R = 0; R < Rows.Num(); ++R) { H.Text(Rows[R], Size, X + Nd.X + Gap, Y + 5.f + R * RowHt, L.bSfx ? C : HUDData->TextColor, 0, Spacing, 0.f); }
		Y -= 7.f;
	}
}

void AAegisHUD::DrawUpgradeBanner(const AAegisPlayerCharacter* Player)
{
	const float A = Player->GetUpgradeBannerAlpha();
	if (A <= 0.f) { LastBannerText.Reset(); return; }
	LastBannerText = Player->GetUpgradeBanner().ToString();
	const float S = UIScale(), In = Out3(A);
	FAegisHolo H(Canvas, FVector2D(Canvas->ClipX * 0.5f, Canvas->ClipY * 0.28f), S);
	H.Tint = FLinearColor(1.f, 1.f, 1.f, A);
	const FLinearColor C(1.f, 0.6f, 0.14f, 1.f), G = Fade(Glass, 0.75f), Z = Fade(Glass, 0.f);
	const float W = 520.f * In;
	H.SlabFade(-W, 0.f, W, 74.f, 0.f, Z, G); H.SlabFade(0.f, 0.f, W, 74.f, 0.f, G, Z);
	for (const float Y : { 0.f, 74.f }) { H.Line({ -W * 0.8f, Y }, { 0.f, Y }, 2.f, Fade(C, 0.f), C); H.Line({ 0.f, Y }, { W * 0.8f, Y }, 2.f, C, Fade(C, 0.f)); }
	H.Text(LastBannerText, 32.f, 0.f, 14.f, FLinearColor(1.f, 0.82f, 0.45f, 1.f), 1, 120.f, 0.7f);
}

// ------------------------------------------------------------------------------------------------------------------ what a box gave him

void AAegisHUD::HandleStashOpened(AAegisStash* Stash)
{
	const UAegisEconomySubsystem* E = UAegisEconomySubsystem::Get(this);
	if (!Stash || !E || !HUDData) { return; }
	const bool bNano = Stash->Resource == EAegisResourceType::NanoAlloy;
	const EAegisLootType Type = bNano ? EAegisLootType::NanoFragment : EAegisLootType::BioPolymerFragment;
	FHudCard C;
	C.Title = HUDData->CacheTitle.ToString();
	C.Name = (bNano ? HUDData->NanoAlloyName : HUDData->BioPolymerName).ToString();
	C.Amount = FString::Printf(TEXT("+%d"), Stash->Units);
	C.Note = FText::Format(HUDData->CacheTotalFormat, FText::AsNumber(E->GetUnits(Stash->Resource))).ToString();
	C.Color = !bNano && HUDData->PickupColors.Contains(Type) ? HUDData->PickupColors[Type] : HUDData->HoloAccent;
	C.Sign = Type;
	HudCards.Add(C);
}

void AAegisHUD::DrawHudCards(const AAegisPlayerCharacter* Player)
{
	const UAegisHUDData& D = *HUDData;
	// A new weapon announces itself too.
	if (const UAegisWeaponInventoryComponent* Inv = Player->GetWeaponInventory())
	{
		const int32 N = Inv->GetWeaponCount();
		const AAegisWeaponBase* W = Inv->GetCurrentWeapon();
		if (KnownWeapons >= 0 && N > KnownWeapons && W && W->GetWeaponData() && Now() - HudStartedAt > 3.f)
		{
			FHudCard C;
			C.Title = D.NewWeaponTitle.ToString();
			C.Name = W->GetWeaponData()->GetHUDName();
			C.Color = FLinearColor(1.f, 0.62f, 0.14f, 1.f);
			if (const FAegisWorkbenchCard* K = D.WorkbenchCards.Find(W->GetWeaponData()->WeaponId)) { C.Note = K->TypeName.ToString(); C.Shape = K->Shape; }
			HudCards.Add(C);
		}
		if (KnownWeapons < 0) { HudStartedAt = Now(); }
		KnownWeapons = N;
	}
	LastCardText.Reset();
	if (HudCards.IsEmpty()) { return; }
	FHudCard& C = HudCards[0];
	const float T = Now(), S = UIScale();
	if (C.Start < 0.f) { C.Start = T; }
	const float Age = T - C.Start, Left = D.LootCardTime - Age;
	if (Left <= 0.f) { HudCards.RemoveAt(0); return; }
	const float In = Out3(Age / 0.3f), A = In * FMath::Clamp(Left / 0.35f, 0.f, 1.f), Flash = FMath::Clamp(1.f - Age / 0.45f, 0.f, 1.f), Slide = 70.f * (1.f - In) + 50.f * (1.f - FMath::Clamp(Left / 0.35f, 0.f, 1.f));
	LastCardText = FString::Printf(TEXT("%s | %s %s"), *C.Title, *C.Name, *C.Amount);
	const auto Draw = [&](FAegisHolo& H)
	{
		H.At.X += Slide * H.S;
		H.Tint.A *= A;
		const float W = 372.f, Ht = 92.f, K = 20.f;
		const FVector2D P[6] = { { -W + K, 0.f }, { 0.f, 0.f }, { 0.f, Ht - K }, { -K, Ht }, { -W, Ht }, { -W, K } };
		H.Poly(P, Fade(Glass, 0.78f));
		for (int32 i = 0; i < 6; ++i) { H.Line(P[i], P[(i + 1) % 6], 1.5f, Fade(C.Color, 0.55f)); }
		H.Rect(-W, K, 4.f, Ht - K, C.Color);
		H.SlabFade(-W + 4.f, K, 170.f, Ht - K, 0.f, Fade(C.Color, 0.20f + 0.35f * Flash), Fade(C.Color, 0.f));
		if (C.Shape.IsValid()) { H.Icon(C.Shape->GetResource(), -W + 14.f, 20.f, 116.f, 58.f, D.TextColor); }
		else { LootSign(H, C.Sign, -W + 24.f, 20.f, 54.f, C.Color); }
		const float X = -W + (C.Shape.IsValid() ? 142.f : 96.f);
		H.Text(C.Title, 12.f, X, 11.f, Fade(C.Color, 0.95f), 0, 160.f, 0.f);
		H.Text(C.Name, 21.f, X, 29.f, D.TextColor, 0, 50.f, 0.4f);
		H.Text(C.Note, 12.f, X, 63.f, Fade(D.TextColor, 0.6f), 0, 60.f, 0.f);
		H.Text(C.Amount, 34.f * (1.f + 0.25f * Flash), -20.f, 20.f, C.Color, 2, 0.f, 0.8f);
		if (!H.bAdditive && Flash > 0.f) { H.Glow(P, Fade(C.Color, 0.35f * Flash), 26.f); }
	};
	HoloPanel(FVector2D(Canvas->ClipX - D.HoloMargin.X * S, Canvas->ClipY * 0.40f), D.HoloYaw, 0.f, 0.9f, Draw);
}
