// GDD §21.12 HUD · AAegisHUD outside the fight: the way back after a death, the cards of the cutscenes, goals and marks in the world.
// The same parts as the panels: glass with cut corners, a thin line of light, a sign, a way in and a way out. No bare text.

#include "AegisHUD.h"

#include "AegisGameplayTags.h"
#include "AegisHoloCanvas.h"
#include "AegisHUDData.h"
#include "AegisHudLook.h"
#include "AegisPlayerCharacter.h"
#include "Camera/PlayerCameraManager.h"
#include "Combat/AegisHoldSkip.h"
#include "Components/CapsuleComponent.h"
#include "Data/AegisAccessibilitySettings.h"
#include "Data/AegisBoatSceneData.h"
#include "Data/AegisEnemyData.h"
#include "Data/AegisSaveSubsystem.h"
#include "Enemies/AegisBossComponent.h"
#include "Enemies/AegisBossDeath.h"
#include "Enemies/AegisEnemyBase.h"
#include "Engine/Canvas.h"
#include "EngineUtils.h"
#include "Environment/AegisHackBarrier.h"
#include "Interaction/AegisHackTerminal.h"
#include "Interaction/AegisObjectiveMarker.h"
#include "Interaction/AegisObjectiveSubsystem.h"
#include "Story/AegisBoatScene.h"
#include "Story/AegisHelipadScene.h"
#include "Story/AegisStoryScene.h"

#define LOCTEXT_NAMESPACE "AegisHUDScenes"

void AegisHudLook::Band(FAegisHolo& H, float Y, float HalfWidth, float Height, const FLinearColor& Accent, float Dark, bool bLowerLine)
{
	const FLinearColor G = Fade(Glass, Dark), Z = Fade(Glass, 0.f);
	H.SlabFade(-HalfWidth, Y, HalfWidth, Height, 0.f, Z, G); H.SlabFade(0.f, Y, HalfWidth, Height, 0.f, G, Z);
	for (int32 i = 0; i < (bLowerLine ? 2 : 1); ++i)
	{
		const float L = Y + i * Height;
		H.Line({ -HalfWidth * 0.8f, L }, { 0.f, L }, 1.6f, Fade(Accent, 0.f), Fade(Accent, 0.9f)); H.Line({ 0.f, L }, { HalfWidth * 0.8f, L }, 1.6f, Fade(Accent, 0.9f), Fade(Accent, 0.f));
	}
}

void AegisHudLook::CutBox(FAegisHolo& H, float X, float Y, float W, float Ht, float Cut, const FLinearColor& Accent, float Dark, float Edge)
{
	const FVector2D P[6] = { { X + Cut, Y }, { X + W, Y }, { X + W, Y + Ht - Cut }, { X + W - Cut, Y + Ht }, { X, Y + Ht }, { X, Y + Cut } };
	H.Poly(P, Fade(Glass, Dark));
	for (int32 i = 0; i < 6; ++i) { H.Line(P[i], P[(i + 1) % 6], 1.4f, Fade(Accent, Edge)); }
	H.Rect(X, Y + Cut, FMath::Min(4.f, Ht * 0.12f), Ht - Cut, Accent);
}

namespace AegisHudSceneParts
{
	using namespace AegisHudLook;
	const FLinearColor IceLine(0.30f, 0.85f, 1.f, 1.f), Alarm(1.f, 0.16f, 0.10f, 1.f), Amber(1.f, 0.62f, 0.12f, 1.f);

	/** Row of leaning cells that fills from the left. */
	void Cells(FAegisHolo& H, float X, float Y, float W, float Ht, int32 Count, float Value, const FLinearColor& C)
	{
		const float Step = W / Count;
		for (int32 i = 0; i < Count; ++i)
		{
			const float F = FMath::Clamp(Value * Count - i, 0.f, 1.f);
			H.Slab(X + i * Step, Y, Step - 2.6f, Ht, 3.f, Fade(C, 0.17f));
			if (F > 0.f) { H.Slab(X + i * Step, Y, (Step - 2.6f) * F, Ht, 3.f, C); }
		}
	}

	void WarnSign(FAegisHolo& H, const FVector2D& At, float R, const FLinearColor& C)
	{
		const FVector2D P[3] = { At + FVector2D(0.f, -R), At + FVector2D(R * 1.05f, R * 0.8f), At + FVector2D(-R * 1.05f, R * 0.8f) };
		H.Poly(P, Fade(C, 0.22f));
		for (int32 i = 0; i < 3; ++i) { H.Line(P[i], P[(i + 1) % 3], 2.6f, C); }
		H.Rect(At.X - 1.6f, At.Y - R * 0.36f, 3.2f, R * 0.62f, C); H.Rect(At.X - 1.8f, At.Y + R * 0.4f, 3.6f, 3.6f, C);
	}

	/** Soft round light, added to the picture. */
	void Halo(FAegisHolo& H, const FVector2D& At, float Rx, float Ry, const FLinearColor& C)
	{
		constexpr int32 Rings = 9, Parts = 40;
		H.Flush(); H.bAdditive = true;
		for (int32 R = 0; R < Rings; ++R)
		{
			const float K0 = float(R) / Rings, K1 = float(R + 1) / Rings;
			const FLinearColor A = Fade(C, FMath::Square(1.f - K0 * K0)), B = Fade(C, FMath::Square(1.f - K1 * K1));
			for (int32 i = 0; i < Parts; ++i)
			{
				const float U = i * 2.f * PI / Parts, V = (i + 1) * 2.f * PI / Parts;
				const FVector2D P(FMath::Cos(U) * Rx, FMath::Sin(U) * Ry), Q(FMath::Cos(V) * Rx, FMath::Sin(V) * Ry);
				const FVector2D Quad[4] = { At + P * K0, At + P * K1, At + Q * K1, At + Q * K0 };
				const FLinearColor Col[4] = { A, B, B, A };
				H.Poly(Quad, Col, -1.f);
			}
		}
		H.Flush(); H.bAdditive = false;
	}

	/** Heart line: beats until Dead (0..1 along the line), flat after it. */
	float Pulse(float U, float Dead)
	{
		if (U > Dead) { return 0.f; }
		const float B = FMath::Frac(U * 6.f);
		return FMath::Exp(-FMath::Square((B - 0.42f) / 0.025f)) * -1.f + FMath::Exp(-FMath::Square((B - 0.5f) / 0.03f)) * 0.55f + FMath::Exp(-FMath::Square((B - 0.72f) / 0.05f)) * -0.18f;
	}
}
using namespace AegisHudSceneParts;

// ------------------------------------------------------------------------------------------------------------------ death

void AAegisHUD::DrawDeathScreen(const AAegisPlayerCharacter* /*Player*/)
{
	const double Real = GetWorld()->GetRealTimeSeconds();
	if (DeathShownAt < 0.0) { DeathShownAt = Real; }
	const float Age = float(Real - DeathShownAt), A = FMath::SmoothStep(0.f, 0.6f, Age), W = Canvas->ClipX, High = Canvas->ClipY, S = UIScale();
	const bool bCalm = UAegisAccessibilityLibrary::Get()->bReduceFlicker;
	// The visor goes dark red and the picture closes from above and below; the world stands still behind it.
	DrawRect(FLinearColor(0.10f, 0.f, 0.f, 0.62f * A), 0.f, 0.f, W, High);
	const float Lid = High * 0.16f * A;
	DrawRect(FLinearColor(0.f, 0.f, 0.f, 0.92f), 0.f, 0.f, W, Lid);
	DrawRect(FLinearColor(0.f, 0.f, 0.f, 0.92f), 0.f, High - Lid, W, Lid);
	const UAegisSaveSubsystem* Save = UAegisSaveSubsystem::Get(this);
	const bool bBack = Save && Save->AutoRespawnDelay > 0.f;
	const float Way = bBack ? Save->GetRespawnProgress() : 0.f;

	FAegisHolo H(Canvas, FVector2D(W * 0.5f, High * 0.5f), S);
	H.Tint = FLinearColor(1.f, 1.f, 1.f, A);
	const float Open = Out3(Age / 0.5f), Half = 760.f * Open;
	Band(H, -132.f, Half, 236.f, Alarm, 0.78f, true);
	// His heart runs over the screen, stops, and starts again while the suit brings him back.
	const float Dead = FMath::Clamp(0.62f - Age * 0.5f, 0.f, 1.f), Head = FMath::Clamp(Age / 0.7f, 0.f, 1.f);
	FVector2D Last;
	for (int32 i = 0; i <= 150; ++i)
	{
		const float U = i / 150.f;
		if (U > Head) { break; }
		const float Alive = Pulse(U, Dead) + (Way > 0.55f ? Pulse(U, (Way - 0.55f) / 0.45f) : 0.f);
		const FVector2D P(FMath::Lerp(-560.f, 560.f, U), -84.f + 34.f * Alive);
		if (i > 0) { H.Line(Last, P, 2.2f, Fade(FMath::Lerp(Alarm, IceLine, Way), 0.25f + 0.75f * FMath::Sin(U * PI))); }
		Last = P;
	}
	const FString Title = LOCTEXT("LinkLost", "NEURAL LINK LOST").ToString();
	const float Split = bCalm ? 0.f : (1.f - Open) * 40.f + (FMath::Fmod(Age, 1.13f) < 0.05f ? 6.f : 0.f), Lit = !bCalm && Age < 0.6f && FMath::Fmod(Real * 23.0, 1.0) < 0.35 ? 0.45f : 1.f;
	if (Split > 0.5f)
	{
		H.Text(Title, 54.f, -Split, -48.f, Fade(Alarm, 0.5f), 1, 180.f, 0.f);
		H.Text(Title, 54.f, Split, -48.f, FLinearColor(0.1f, 0.75f, 1.f, 0.35f), 1, 180.f, 0.f);
	}
	H.Text(Title, 54.f, 0.f, -48.f, FLinearColor(1.f, 0.88f, 0.84f, Lit), 1, 180.f, 0.6f);
	if (!bBack) { return; }
	const float Late = Out3((Age - 0.35f) / 0.4f);
	H.Tint.A = A * Late;
	Cells(H, -260.f, 45.f, 520.f, 11.f, 40, Way, FMath::Lerp(Alarm, IceLine, Way));
	H.Text(FString::Printf(TEXT("%d%%"), FMath::FloorToInt(Way * 100.f)), 17.f, 276.f, 38.f, IceLine, 0, 40.f, 0.2f);
	H.Text(LOCTEXT("Vitals", "VALKYRIE").ToString(), 14.f, -276.f, 41.f, IceLine, 2, 200.f, 0.2f);
	H.Text((Save->HasCheckpoint() ? LOCTEXT("ToCheckpoint", "RESTORING VITALS  //  BACK TO THE LAST CHECKPOINT") : LOCTEXT("ToStart", "RESTORING VITALS  //  BACK TO THE START")).ToString(),
		15.f, 0.f, 68.f, FLinearColor(0.86f, 0.90f, 0.93f, 0.9f), 1, 110.f, 0.f);
}

// ------------------------------------------------------------------------------------------------------------------ cutscenes

void AAegisHUD::DrawSkipHint()
{
	float Held = 0.f, Hint = 0.f;
	if (!FAegisHoldSkip::GetShown(Held, Hint)) { return; }
	const float W = Canvas->ClipX, H = Canvas->ClipY, S = UIScale();
	const FString Text = TEXT("[SPACE] HOLD TO SKIP");
	DrawKeyPrompt(Text, W - FAegisHolo::Measure(Text, 15.f * S, 30.f).X * 0.5f - 84.f * S, H - 66.f * S, Held, FLinearColor(0.35f, 0.8f, 1.f, Hint));
}

// GDD §7.3 hucumbot: black bars, the fade, and Kaelen's visor: two radio traces with the same time stamp, joined by a red line.
bool AAegisHUD::DrawBoatScene()
{
	const AAegisBoatScene* Scene = AAegisBoatScene::FindActive(this);
	if (!Scene || !Scene->Data) { return false; }
	const UAegisBoatSceneData* D = Scene->Data;
	const float T = Scene->GetSceneTime(), W = Canvas->ClipX, High = Canvas->ClipY, S = UIScale(), Black = Scene->GetBlack(), Bar = 92.f;
	if (T >= 0.f)
	{
		DrawRect(FLinearColor::Black, 0.f, 0.f, W, Bar * S);
		DrawRect(FLinearColor::Black, 0.f, High - Bar * S, W, Bar * S);
	}
	const float On = FMath::Clamp((T - D->VisorOn) / 0.35f, 0.f, 1.f) * FMath::Clamp((D->VisorOff - T) / 0.25f, 0.f, 1.f);
	if (On > 0.f)
	{
		DrawRect(FLinearColor(0.004f, 0.016f, 0.026f, 0.52f * On), 0.f, Bar * S, W, High - 2.f * Bar * S);
		const float In = Out3((T - D->VisorOn) / 0.6f), Half = 640.f, Dim = 0.45f;
		FAegisHolo H(Canvas, FVector2D(W * 0.5f, 0.f), S);
		H.Tint = FLinearColor(1.f, 1.f, 1.f, On);
		// Corners of the visor, far out on a wide screen.
		for (int32 i = 0; i < 4; ++i)
		{
			const float Dx = (i & 1) ? -1.f : 1.f, Dy = (i & 2) ? -1.f : 1.f;
			const FVector2D P(-Dx * (W / S * 0.5f - 66.f), (i & 2) ? 1080.f - 150.f : 150.f);
			H.Line(P + FVector2D(Dx * 14.f, 0.f), P + FVector2D(Dx * 74.f, 0.f), 2.2f, IceLine, Fade(IceLine, 0.f)); H.Line(P + FVector2D(Dx * 14.f, 0.f), P + FVector2D(0.f, Dy * 14.f), 2.2f, IceLine); H.Line(P + FVector2D(0.f, Dy * 14.f), P + FVector2D(0.f, Dy * 56.f), 2.2f, IceLine, Fade(IceLine, 0.f));
		}
		// Head line of the analysis.
		CutBox(H, -Half, 166.f, 2.f * Half * In, 50.f, 14.f, IceLine, 0.66f, 0.45f);
		if (In > 0.6f)
		{
			H.Text(TEXT("S\u0130NYAL ANAL\u0130Z\u0130"), 21.f, -Half + 24.f, 175.f, FLinearColor::White, 0, 160.f, 0.4f);
			for (int32 i = 0; i < 3; ++i) { H.Slab(-190.f + i * 13.f, 187.f, 7.f, 8.f, 4.f, Fade(IceLine, FMath::Frac(T * 1.4f) * 3.f > i ? 0.95f : 0.2f)); }
			H.Text(FString::Printf(TEXT("%.3f MHz"), 2241.0 + FMath::Fmod(T * 37.13, 58.0)), 18.f, Half - 22.f, 177.f, IceLine, 2, 60.f, 0.2f);
			H.Text(TEXT("TARAMA"), 12.f, Half - 196.f, 183.f, Fade(IceLine, 0.6f), 2, 160.f, 0.f);
		}
		// The band he scans: bars that never rest, a cursor that walks over them.
		const int32 Bars = 96;
		const float Step = 2.f * Half / Bars, Floor = 324.f;
		for (int32 i = 0; i < Bars; ++i)
		{
			const float N = FMath::PerlinNoise1D(i * 0.37f + T * 1.9f) * 0.5f + 0.5f, Peak = FMath::Exp(-FMath::Square((i - 31.f) / 2.2f)) * FMath::Clamp((T - D->TraceA) * 2.f, 0.f, 1.f) + FMath::Exp(-FMath::Square((i - 66.f) / 2.2f)) * FMath::Clamp((T - D->TraceB) * 2.f, 0.f, 1.f);
			const float Bh = 8.f + 34.f * N * N + 52.f * Peak;
			H.Rect(-Half + i * Step, Floor - Bh, Step * 0.62f, Bh, Fade(IceLine, Peak > 0.4f ? 1.f : Dim), 0.6f);
		}
		H.Line({ -Half, Floor + 5.f }, { Half, Floor + 5.f }, 1.2f, Fade(IceLine, 0.35f));
		const float Cur = -Half + 2.f * Half * FMath::Frac(T * 0.21f);
		H.SlabFade(Cur - 60.f, 228.f, 60.f, Floor - 226.f, 0.f, Fade(IceLine, 0.f), Fade(IceLine, 0.22f)); H.Rect(Cur - 1.f, 226.f, 2.f, Floor - 218.f, IceLine);
		// Two traces, each in its own window.
		auto Trace = [&](float From, float Y, const TCHAR* Name, float Shift)
		{
			const float K = FMath::Clamp((T - From) / 1.1f, 0.f, 1.f), Box = Out3((T - From) / 0.35f);
			if (K <= 0.f) { return; }
			CutBox(H, -Half, Y - 86.f, 2.f * Half * Box, 150.f, 18.f, IceLine, 0.5f, 0.35f);
			if (Box > 0.7f)
			{
				H.Text(Name, 16.f, -Half + 24.f, Y - 78.f, IceLine, 0, 120.f, 0.25f);
				H.Text(TEXT("14:22:07.314"), 16.f, Half - 20.f, Y - 78.f, FLinearColor::White, 2, 60.f, 0.25f);
			}
			const int32 Steps = 220;
			FVector2D Last;
			for (int32 i = 0; i <= Steps * K; ++i)
			{
				// The same burst in both: what makes them match.
				const float U = float(i) / Steps, Env = FMath::Exp(-FMath::Square((U - 0.36f) / 0.055f)) + 0.7f * FMath::Exp(-FMath::Square((U - 0.62f) / 0.03f));
				const FVector2D P(-Half + 14.f + (2.f * Half - 28.f) * U, Y + Env * FMath::Sin(i * 0.9f) * 34.f + FMath::PerlinNoise1D(i * 0.31f + Shift + T * 2.f) * 7.f);
				if (i > 0) { H.Line(Last, P, 2.f, IceLine); }
				Last = P;
			}
			if (K < 1.f) { H.Rect(Last.X - 3.f, Last.Y - 3.f, 6.f, 6.f, FLinearColor::White); }
		};
		const float YA = 478.f, YB = 706.f;
		Trace(D->TraceA, YA, TEXT("VURAL  //  UYDU YUKARI BA\u011ELANTISI"), 3.f);
		Trace(D->TraceB, YB, TEXT("HELIOS  //  OKYANUS MERKEZ R\u00D6LES\u0130"), 41.f);
		const float M = FMath::Clamp((T - D->Match) / 0.45f, 0.f, 1.f);
		if (M > 0.f)
		{
			for (const float U : { 0.36f, 0.62f })
			{
				const float X = -Half + 14.f + (2.f * Half - 28.f) * U;
				H.Line({ X, YA }, { X, FMath::Lerp(YA, YB, Out3(M)) }, 3.f, Alarm);
				for (const float Y : { YA, YB })
				{
					if (Y > YA && M < 1.f) { break; }
					const FVector2D Q[4] = { { X, Y - 9.f }, { X + 9.f, Y }, { X, Y + 9.f }, { X - 9.f, Y } };
					H.Poly(Q, Alarm);
				}
			}
			const float Hit = Out3((T - D->Match - 0.45f) / 0.3f);
			if (Hit > 0.f)
			{
				const float Wide = 300.f * Hit, Beat = UAegisAccessibilityLibrary::Get()->bReduceFlicker ? 1.f : 0.72f + 0.28f * FMath::Sin(T * 9.f);
				CutBox(H, -Wide * 0.5f, 564.f, Wide, 54.f, 14.f, Alarm, 0.92f, 0.9f);
				H.Text(TEXT("E\u015ELE\u015EME  %99.8"), 25.f, 0.f, 572.f, Fade(FLinearColor(1.f, 0.5f, 0.42f, 1.f), Hit * Beat), 1, 90.f, 0.8f);
			}
		}
		// GDD L8. Nobody says a word about it.
		if (T >= D->Corner && T < D->Corner + D->CornerFor)
		{
			const float X = W / S * 0.5f - 92.f;
			H.Text(TEXT("R\u00D6LE 02 // TANIMSIZ"), 12.f, X, 1080.f - 214.f, Fade(IceLine, 0.6f), 2, 60.f, 0.f);
			H.Text(TEXT("14:22:07.314"), 12.f, X, 1080.f - 194.f, Fade(IceLine, 0.6f), 2, 60.f, 0.f);
		}
	}
	if (Black > 0.f) { DrawRect(FLinearColor(0.f, 0.f, 0.f, Black), 0.f, 0.f, W, High); }
	if (T > 0.f) { DrawSkipHint(); }
	DrawSubtitles();
	return true;
}

bool AAegisHUD::DrawStoryScene()
{
	const AAegisStoryScene* Scene = AAegisStoryScene::FindActive(this);
	if (!Scene || !Scene->Data) { return false; }
	const float T = Scene->GetSceneTime(), W = Canvas->ClipX, High = Canvas->ClipY, S = UIScale(), Black = Scene->GetBlack();
	if (T >= 0.f)
	{
		DrawRect(FLinearColor::Black, 0.f, 0.f, W, 96.f * S);
		DrawRect(FLinearColor::Black, 0.f, High - 96.f * S, W, 96.f * S);
	}
	if (Black > 0.f) { DrawRect(FLinearColor(0.f, 0.f, 0.f, Black), 0.f, 0.f, W, High); }
	for (const FAegisSceneCard& C : Scene->Data->Cards)
	{
		const float Age = T - C.At, A = FMath::Clamp(Age / 0.12f, 0.f, 1.f) * FMath::Clamp((C.At + C.Duration - T) / 0.3f, 0.f, 1.f);
		if (A <= 0.f) { continue; }
		const FString Text = C.Text.ToString();
		const float Size = 13.f * C.Size, In = Out3(Age / 0.35f);
		const FVector2D Wd = FAegisHolo::Measure(Text, Size * S, 80.f) / S;
		FAegisHolo H(Canvas, FVector2D(W * 0.5f, High * C.Y), S);
		H.Tint = FLinearColor(1.f, 1.f, 1.f, A);
		if (!C.bBlink)
		{
			Band(H, -14.f, (Wd.X * 0.5f + 150.f) * In, Wd.Y + 28.f, C.Color, 0.6f, true);
			H.Text(Text, Size, 0.f, 0.f, Fade(C.Color, In), 1, 80.f, 0.4f);
			continue;
		}
		// A warning of the suit or the house: sign, words, hazard stripes that run.
		const float Beat = UAegisAccessibilityLibrary::Get()->bReduceFlicker ? 1.f : 0.55f + 0.45f * FMath::Square(FMath::Cos(Age * PI / 0.6f)), Ht = Wd.Y + 34.f, Full = Wd.X + 150.f, Wide = Full * In, X = -Wide * 0.5f, Y = -17.f;
		CutBox(H, X, Y, Wide, Ht, 18.f, C.Color, 0.84f, 0.85f);
		for (int32 Row = 0; Row < 2; ++Row)
		{
			const float Top = Row ? Y + Ht + 7.f : Y - 13.f, Run = FMath::Frac(Age * 0.9f) * 22.f;
			for (float Q = X + (Row ? 22.f - Run : Run); Q < X + Wide - 12.f; Q += 22.f) { H.Slab(Q, Top, 11.f, 6.f, 6.f, Fade(C.Color, 0.75f * Beat)); }
		}
		if (In > 0.8f)
		{
			WarnSign(H, FVector2D(-Full * 0.5f + 48.f, Y + Ht * 0.5f + 2.f), 19.f, Fade(C.Color, Beat));
			H.Text(Text, Size, 34.f, 0.f, FMath::Lerp(C.Color, FLinearColor::White, 0.55f), 1, 80.f, 0.5f * Beat);
		}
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
	const float W = Canvas->ClipX, High = Canvas->ClipY, S = UIScale();
	if (A < 1.f)
	{
		// The ride: cinema bars, the boarding fade, subtitles.
		const float BarH = High * 0.115f * Scene->GetLetterbox();
		const float Black = Scene->GetBoardBlack();
		if (Black > 0.f) { DrawRect(FLinearColor(0.f, 0.f, 0.f, Black), 0.f, 0.f, W, High); }
		DrawRect(FLinearColor::Black, 0.f, 0.f, W, BarH);
		DrawRect(FLinearColor::Black, 0.f, High - BarH, W, BarH + 1.f);
		LastPromptText.Reset();
		DrawSubtitles();
	}
	DrawRect(FLinearColor(0.f, 0.f, 0.f, A), 0.f, 0.f, W, High);
	if (A < 1.f) { DrawSkipHint(); return true; }

	// A dark office: only the cold light of a screen and the ember of a cigarette.
	FAegisHolo H(Canvas, FVector2D(W * 0.5f, High * 0.5f), S);
	const float X = -390.f, Y = -150.f, Bw = 780.f, Bh = 290.f, Hum = 0.94f + 0.06f * FMath::Sin(T * 47.0) * FMath::Sin(T * 5.3);
	const FLinearColor Screen(0.24f, 0.52f, 0.78f, 1.f), Letters(0.80f, 0.93f, 1.f, 1.f), Green(0.35f, 0.92f, 0.52f, 1.f);
	Halo(H, FVector2D(0.f, Y + Bh * 0.5f), 1050.f, 620.f, Fade(Screen, 0.17f * Hum)); Halo(H, FVector2D(0.f, Y + Bh * 0.5f), 560.f, 300.f, Fade(Screen, 0.22f * Hum));
	const float Curl = 0.75f + 0.25f * FMath::Sin(T * 3.1) * FMath::Sin(T * 7.7);
	const FVector2D Tip(-W / S * 0.5f + 300.f, 322.f);
	Halo(H, Tip, 150.f, 150.f, FLinearColor(1.f, 0.22f, 0.04f, 0.10f * Curl)); Halo(H, Tip, 22.f, 20.f, FLinearColor(1.f, 0.30f, 0.06f, 0.8f * Curl)); Halo(H, Tip, 6.f, 5.f, FLinearColor(1.f, 0.75f, 0.4f, Curl));
	H.Flush();

	CutBox(H, X, Y, Bw, Bh, 26.f, Screen, 0.9f, 0.5f);
	H.SlabFade(X + 4.f, Y + 26.f, Bw * 0.7f, 40.f, 0.f, Fade(Screen, 0.22f), Fade(Screen, 0.f));
	// Padlock, the name of the line, three lamps.
	H.Rect(X + 24.f, Y + 43.f, 16.f, 12.f, Letters); H.Arc(FVector2D(X + 32.f, Y + 43.f), 5.5f, 90.f, 270.f, 2.4f, Letters);
	H.Text(LOCTEXT("SafeLine", "ENCRYPTED LINE").ToString(), 14.f, X + 54.f, Y + 37.f, Letters, 0, 200.f, 0.2f);
	for (int32 i = 0; i < 3; ++i) { H.Slab(X + Bw - 72.f + i * 15.f, Y + 43.f, 8.f, 9.f, 4.f, Fade(Screen, i == int32(FMath::Fmod(T * 2.0, 3.0)) ? 1.f : 0.3f)); }
	H.Line({ X + 4.f, Y + 72.f }, { X + Bw, Y + 72.f }, 1.2f, Fade(Screen, 0.7f), Fade(Screen, 0.15f));
	for (float L = Y + 80.f; L < Y + Bh - 8.f; L += 6.f) { H.Rect(X + 8.f, L, Bw - 16.f, 0.6f, Fade(Screen, 0.05f), 0.5f); }

	bool bSent = false;
	const FString Typed = Scene->GetCutTyped(bSent);
	const float Tx = X + 40.f, Ty = Y + 108.f;
	const FVector2D Size = H.Text(Typed, 25.f, Tx, Ty, Letters, 0, 30.f, 0.45f * Hum);
	if (!bSent && FMath::Fmod(T, 0.8) < 0.45) { H.Rect(Tx + (Typed.IsEmpty() ? 0.f : Size.X + 5.f), Ty + 5.f, 12.f, 27.f, Letters); }
	if (bSent)
	{
		if (CutSentAt < 0.0) { CutSentAt = T; }
		const float In = Out3(float(T - CutSentAt) / 0.35f), Sy = Y + Bh - 78.f;
		H.Tint.A = In;
		CutBox(H, Tx, Sy, 360.f * In, 44.f, 12.f, Green, 0.8f, 0.6f);
		H.Line({ Tx + 20.f, Sy + 22.f }, { Tx + 28.f, Sy + 31.f }, 3.f, Green); H.Line({ Tx + 28.f, Sy + 31.f }, { Tx + 43.f, Sy + 13.f }, 3.f, Green);
		H.Text(Scene->GetCutSentText().ToString(), 16.f, Tx + 60.f, Sy + 10.f, Green, 0, 90.f, 0.35f);
	}
	else { CutSentAt = -1.0; }
	H.Flush();
	DrawSkipHint();
	return true;
}

bool AAegisHUD::DrawBossDeath()
{
	const AAegisBossDeath* Scene = AAegisBossDeath::GetActive(this);
	if (!Scene || !Scene->GetData()) { return false; }
	const float W = Canvas->ClipX, High = Canvas->ClipY;
	const float BarH = High * 0.115f * Scene->GetLetterbox();
	DrawRect(FLinearColor::Black, 0.f, 0.f, W, BarH);
	DrawRect(FLinearColor::Black, 0.f, High - BarH, W, BarH + 1.f);
	LastPromptText.Reset();
	const AAegisPlayerCharacter* Player = Cast<AAegisPlayerCharacter>(GetOwningPawn());
	if (Scene->IsWaitingForShot() && Player)
	{
		const TArray<FKey> Keys = Player->GetControlKeys(EAegisControl::Fire);
		LastPromptText = FText::Format(HUDData->BossDeathPromptFormat, FText::FromString(Keys.Num() > 0 ? AAegisPlayerCharacter::GetKeyLabel(Keys[0]) : TEXT("LMB"))).ToString();
		const float Beat = 1.f + 0.03f * FMath::Sin(GetWorld()->GetRealTimeSeconds() * 5.0);
		DrawKeyPrompt(LastPromptText, W * 0.5f, High * 0.79f, 0.f, FLinearColor(1.f, 0.28f, 0.16f, 1.f), 1.6f * Beat);
	}
	return true;
}

// ------------------------------------------------------------------------------------------------------------------ goals and marks in the world

void AAegisHUD::DrawTag(const FVector2D& At, const FString& Words, const FString& Value, const FLinearColor& Accent, bool bAbove)
{
	const float S = UIScale(), Size = 13.f;
	const FVector2D A = Words.IsEmpty() ? FVector2D::ZeroVector : FAegisHolo::Measure(Words, Size * S, 70.f) / S, B = Value.IsEmpty() ? FVector2D::ZeroVector : FAegisHolo::Measure(Value, Size * S, 30.f) / S;
	const float Gap = A.X > 0.f && B.X > 0.f ? 15.f : 0.f, W = A.X + B.X + Gap + 24.f, Ht = 25.f, Room = W * 0.5f * S + 6.f;
	FAegisHolo H(Canvas, FVector2D(FMath::Clamp(At.X, Room, FMath::Max(Room, Canvas->ClipX - Room)), At.Y - (bAbove ? Ht * S : 0.f)), S);
	CutBox(H, -W * 0.5f, 0.f, W, Ht, 8.f, Accent, 0.66f, 0.55f);
	const float X = -W * 0.5f + 13.f, Y = (Ht - FMath::Max(A.Y, B.Y)) * 0.5f;
	if (A.X > 0.f) { H.Text(Words, Size, X, Y, FLinearColor(0.94f, 0.96f, 0.98f, Accent.A), 0, 70.f, 0.f); }
	if (Gap > 0.f) { H.Rect(X + A.X + 7.f, 7.f, 1.4f, Ht - 14.f, Fade(Accent, 0.7f)); }
	if (B.X > 0.f) { H.Text(Value, Size, X + A.X + Gap, Y, Accent, 0, 30.f, 0.2f); }
}

bool AAegisHUD::PlaceOnScreen(const FVector& Place, float Margin, FVector2D& Out, FVector2D& Dir) const
{
	Dir = FVector2D::ZeroVector;
	FVector Cam; FRotator CamR;
	PlayerOwner->GetPlayerViewPoint(Cam, CamR);
	const float W = Canvas->ClipX, High = Canvas->ClipY;
	if (FVector::DotProduct(Place - Cam, CamR.Vector()) > 0.f && PlayerOwner->ProjectWorldLocationToScreen(Place, Out) && Out.X > Margin && Out.X < W - Margin && Out.Y > Margin && Out.Y < High - Margin) { return true; }
	const FVector To = (Place - Cam).GetSafeNormal2D(), Fwd = CamR.Vector().GetSafeNormal2D();
	Dir = FVector2D(FVector::DotProduct(To, FVector::CrossProduct(FVector::UpVector, Fwd)), -FVector::DotProduct(To, Fwd)).GetSafeNormal();
	if (Dir.IsNearlyZero()) { Dir = FVector2D(0.f, -1.f); }
	const FVector2D C(W * 0.5f, High * 0.5f);
	Out = C + Dir * FMath::Min((C.X - Margin) / FMath::Max(0.01f, FMath::Abs(Dir.X)), (C.Y - Margin * 1.6f) / FMath::Max(0.01f, FMath::Abs(Dir.Y)));
	return false;
}

void AAegisHUD::DrawHackObjective()
{
	LastObjectiveText.Reset();
	const AAegisHackBarrier* B = AAegisHackBarrier::GetObjectiveBarrier(this);
	const APawn* Pawn = GetOwningPawn();
	if (!Pawn || !PlayerOwner) { return; }
	if (!B) { DrawObjectiveLine(); return; }
	const AAegisHackTerminal* T = B->GetCurrentTerminal();
	const int32 Total = B->Segments.Num(), Done = B->GetOpenCount();
	const bool bOpen = B->IsFullyOpen(), bNews = B->GetTimeSinceStrip() < 3.f || bOpen, bWork = T && !T->IsDone() && !bOpen;
	const float Pr = bWork ? T->GetProgress() : 0.f;

	// Line 1: what to do, or what just happened. The strips are the parts of the bar. Line 2: what Emre is doing right now.
	FAegisObjective O;
	if (bOpen) { O.Line = B->AllDownText; }
	else if (bNews) { O.Line = FText::Format(LOCTEXT("StripsLeft", "{0}  //  {1} KALDI"), B->StripDownText, FText::AsNumber(Total - Done)); }
	else { O.Line = FText::Format(LOCTEXT("StripOf", "{0}  {1}/{2}"), B->ObjectiveText, FText::AsNumber(Done + 1), FText::AsNumber(Total)); }
	O.Progress = Total > 0 ? (bOpen ? 1.f : (Done + Pr) / Total) : -1.f;
	O.bPercent = false;
	O.Color = bNews ? IceLine : Amber;
	if (bWork && T->IsHacking())
	{
		O.bAlarm = T->IsBlocked();
		O.Color = O.bAlarm ? Alarm : IceLine;
		O.State = O.bAlarm ? LOCTEXT("HackBlocked", "D\u00DC\u015EMANLAR HACK'\u0130 YAVA\u015ELATIYOR") : LOCTEXT("HackRuns", "EMRE HACK'L\u0130YOR");
	}
	else if (bWork) { O.State = LOCTEXT("HackWay", "EMRE TERM\u0130NALE G\u0130D\u0130YOR"); }
	DrawObjective(O, FMath::Max(1, Total));
	if (!bWork) { return; }

	// Ring over the terminal (at the edge when it is off the screen).
	const float S = UIScale();
	FVector2D P, Dir;
	const bool bSeen = PlaceOnScreen(T->GetActorLocation() + FVector(0, 0, 235.f), 90.f * S, P, Dir);
	const FLinearColor Ring = T->IsBlocked() ? Alarm : (T->IsHacking() ? IceLine : Amber);
	FAegisHolo H(Canvas, P, S);
	H.Arc(FVector2D::ZeroVector, 27.f, 0.f, 360.f, 12.f, Fade(Glass, 0.62f));
	constexpr int32 N = 20;
	for (int32 i = 0; i < N; ++i)
	{
		const float From = 180.f - 360.f * (i + 1) / N + 2.f, F = FMath::Clamp(Pr * N - i, 0.f, 1.f);
		H.Arc(FVector2D::ZeroVector, 27.f, From, From + 360.f / N - 4.f, 5.f, Fade(Ring, 0.2f + 0.8f * F));
	}
	if (!T->IsHacking())
	{
		const float Wave = FMath::Fmod(GetWorld()->GetTimeSeconds() * 0.9f, 1.f);
		H.Arc(FVector2D::ZeroVector, 27.f * (1.f + 0.7f * Wave), 0.f, 360.f, 2.f, Fade(Ring, 1.f - Wave));
	}
	if (!bSeen) { const FVector2D Side(-Dir.Y, Dir.X), Q[3] = { Dir * 52.f, Dir * 39.f + Side * 9.f, Dir * 39.f - Side * 9.f }; H.Poly(Q, Ring); }
	H.Text(FString::FromInt(FMath::FloorToInt(Pr * 100.f)), 15.f, 0.f, -11.f, FLinearColor::White, 1, 0.f, 0.2f);
	H.Flush();
	DrawTag(P + FVector2D(0.f, 40.f * S), FString(), FString::Printf(TEXT("%.0f m"), FVector::Dist(Pawn->GetActorLocation(), T->GetActorLocation()) / 100.f), Ring);
}

void AAegisHUD::DrawObjectiveMarkers()
{
	// GDD §13: target marker + wayfinding (off by default): a diamond with name and distance, with an arrow at the edge when it is off the screen.
	const APawn* Pawn = GetOwningPawn();
	if (!UAegisAccessibilityLibrary::Get()->bObjectiveMarker || !Pawn || !PlayerOwner) { return; }
	const float S = UIScale(), Beat = 0.5f + 0.5f * FMath::Sin(GetWorld()->GetTimeSeconds() * 3.f);
	const FLinearColor Gold(1.f, 0.80f, 0.22f, 1.f);
	for (TActorIterator<AAegisObjectiveMarker> It(GetWorld()); It; ++It)
	{
		if (!It->IsMarkerActive()) { continue; }
		FVector2D P, Dir;
		const bool bSeen = PlaceOnScreen(It->GetActorLocation(), 60.f * S, P, Dir);
		{
			FAegisHolo H(Canvas, P, S);
			auto Diamond = [&H](float R, const FLinearColor& C, bool bFull) { const FVector2D Q[4] = { { 0.f, -R }, { R, 0.f }, { 0.f, R }, { -R, 0.f } }; if (bFull) { H.Poly(Q, C); } else { for (int32 i = 0; i < 4; ++i) { H.Line(Q[i], Q[(i + 1) % 4], 2.f, C); } } };
			Diamond(17.f, Fade(Glass, 0.6f), true); Diamond(7.f, Gold, true); Diamond(14.f + 3.f * Beat, Fade(Gold, 0.9f - 0.4f * Beat), false);
			if (!bSeen) { const FVector2D Side(-Dir.Y, Dir.X), Q[3] = { Dir * 38.f, Dir * 26.f + Side * 9.f, Dir * 26.f - Side * 9.f }; H.Poly(Q, Gold); }
		}
		DrawTag(P + FVector2D(0.f, 25.f * S), It->Label.ToString().ToUpper(), FString::Printf(TEXT("%.0f m"), FVector::Dist(Pawn->GetActorLocation(), It->GetActorLocation()) / 100.f), Gold);
	}
}

void AAegisHUD::DrawRoleIcons()
{
	// GDD §13: role colours are also told apart by shape: Rusher triangle, Support cross, Glass Cannon diamond, Elite square, boss none (bar).
	const UAegisAccessibilitySettings* A = UAegisAccessibilityLibrary::Get();
	const APawn* Me = GetOwningPawn();
	if (!(A->bRoleIcons || A->Colorblind != EAegisColorblindMode::Off) || !Me || !PlayerOwner) { return; }
	const float S = UIScale();
	LastRoleIconCount = 0;
	for (TActorIterator<AAegisEnemyBase> It(GetWorld()); It; ++It)
	{
		const AAegisEnemyBase* E = *It;
		if (E->IsDead() || E->IsBuried() || E->GetBoss() || !E->GetEnemyData()) { continue; }
		if (FVector::Dist(E->GetActorLocation(), Me->GetActorLocation()) > 4000.f || !PlayerOwner->LineOfSightTo(E)) { continue; }
		FVector2D P;
		if (!PlayerOwner->ProjectWorldLocationToScreen(E->GetActorLocation() + FVector(0, 0, E->GetCapsuleComponent()->GetScaledCapsuleHalfHeight() + 40.f), P)) { continue; }
		FAegisHolo H(Canvas, P, S);
		const FLinearColor C(1.f, 1.f, 1.f, 0.92f);
		const float R = 8.f;
		H.Arc(FVector2D::ZeroVector, 6.5f, 0.f, 360.f, 13.f, Fade(Glass, 0.55f));
		const FGameplayTag EnemyRole = E->GetEnemyData()->GetDirectorRole();
		if (EnemyRole == AegisTags::Enemy_Role_Elite) { H.Rect(-R * 0.8f, -R * 0.8f, 1.6f * R, 1.6f * R, C); }
		else if (EnemyRole == AegisTags::Enemy_Role_Support) { H.Rect(-R, -R * 0.3f, 2.f * R, R * 0.6f, C); H.Rect(-R * 0.3f, -R, R * 0.6f, 2.f * R, C); }
		else if (EnemyRole == AegisTags::Enemy_Role_GlassCannon) { const FVector2D Q[4] = { { 0.f, -R }, { R, 0.f }, { 0.f, R }, { -R, 0.f } }; H.Poly(Q, C); }
		else { const FVector2D Q[3] = { { 0.f, -R }, { R, R * 0.75f }, { -R, R * 0.75f } }; H.Poly(Q, C); }
		++LastRoleIconCount;
	}
}

#undef LOCTEXT_NAMESPACE
