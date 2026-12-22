// GDD §12 Menus · the opening sequence (see SAegisIntro.h).

#include "Menu/SAegisIntro.h"

#include "Brushes/SlateColorBrush.h"
#include "Fonts/FontMeasure.h"
#include "Framework/Application/SlateApplication.h"
#include "Menu/AegisIntroSettings.h"
#include "Menu/AegisUIStyle.h"
#include "Rendering/DrawElements.h"

#define LOCTEXT_NAMESPACE "AegisIntro"

using namespace AegisUI;

UAegisIntroSettings::UAegisIntroSettings()
{
	TeamKicker = LOCTEXT("TeamKicker", "A GAME BY");
	TeamNames = { FText::FromString(TEXT("NEBIL ARSLAN")), FText::FromString(TEXT("KARAHAN Y\u00DCCE")), FText::FromString(TEXT("EMRECAN GARIP")), FText::FromString(TEXT("KARTAL YAVUZ")) };
	EngineLine = LOCTEXT("EngineLine", "MADE WITH UNREAL ENGINE 5.8");
	auto Add = [this](const TCHAR* From, const TCHAR* To, float Seconds, const FText& Kicker, const FText& Line)
	{
		FAegisIntroShot S;
		S.From = From; S.To = To; S.Seconds = Seconds; S.Kicker = Kicker; S.Line = Line;
		Shots.Add(S);
	};
	Add(TEXT("Intro_1A"), TEXT("Intro_1B"), 3.0f, LOCTEXT("K1", "ABANDONED CONTAINER PORT  //  MIDNIGHT"), LOCTEXT("L1", "HELIOS TOOK THE ONE MAN WITH THE PROOF."));
	Add(TEXT("Intro_2A"), TEXT("Intro_2B"), 2.8f, LOCTEXT("K2", "VALKYRIE MK-IX  //  FIELD READY"), LOCTEXT("L2", "AEGIS SENDS ONE SUIT."));
	Add(TEXT("Intro_3A"), TEXT("Intro_3B"), 2.8f, LOCTEXT("K3", "OPERATOR  //  KAELEN"), LOCTEXT("L3", "NO BACKUP. NO SECOND CHANCE."));
	Sound = TSoftObjectPtr<USoundBase>(FSoftObjectPath(TEXT("/Game/Aegis/Audio/UI/SFX_Intro_Opening.SFX_Intro_Opening")));
}

float UAegisIntroSettings::ZeroTime() const
{
	float T = ShotsStart() + CountdownSeconds;
	for (const FAegisIntroShot& S : Shots) { T += S.Seconds; }
	return T;
}

namespace AegisIntroDraw
{
	const FSlateBrush* White()
	{
		static const FSlateColorBrush Brush(FLinearColor::White);
		return &Brush;
	}

	struct FPen
	{
		FSlateWindowElementList& Out;
		const FGeometry& Geo;
		int32 Layer;

		void Box(FVector2f Pos, FVector2f Size, const FLinearColor& C) const
		{
			if (C.A <= 0.001f || Size.X <= 0.f || Size.Y <= 0.f) { return; }
			FSlateDrawElement::MakeBox(Out, Layer, Geo.ToPaintGeometry(Size, FSlateLayoutTransform(Pos)), White(), ESlateDrawEffect::None, C);
		}
		void Fade(FVector2f Pos, FVector2f Size, const FLinearColor& From, const FLinearColor& To, bool bAcross) const
		{
			TArray<FSlateGradientStop> Stops;
			Stops.Add(FSlateGradientStop(FVector2D(0, 0), From));
			Stops.Add(FSlateGradientStop(bAcross ? FVector2D(Size.X, 0) : FVector2D(0, Size.Y), To));
			FSlateDrawElement::MakeGradient(Out, Layer, Geo.ToPaintGeometry(Size, FSlateLayoutTransform(Pos)), Stops, bAcross ? Orient_Vertical : Orient_Horizontal);
		}
		/** The first part (0..1 of the length) of a polyline. */
		void Path(const TArray<FVector2f>& P, float Part, const FLinearColor& C, float Thickness) const
		{
			if (Part <= 0.f || C.A <= 0.001f) { return; }
			float Total = 0.f;
			for (int32 i = 1; i < P.Num(); ++i) { Total += FVector2f::Distance(P[i - 1], P[i]); }
			float Left = Total * FMath::Min(1.f, Part);
			TArray<FVector2f> Q = { P[0] };
			for (int32 i = 1; i < P.Num() && Left > 0.f; ++i)
			{
				const float L = FVector2f::Distance(P[i - 1], P[i]);
				Q.Add(L <= Left ? P[i] : FMath::Lerp(P[i - 1], P[i], Left / FMath::Max(L, 0.001f)));
				Left -= L;
			}
			if (Q.Num() > 1) { FSlateDrawElement::MakeLines(Out, Layer, Geo.ToPaintGeometry(), Q, ESlateDrawEffect::None, C, true, Thickness); }
		}
		static FVector2f Measure(const FString& S, const FSlateFontInfo& Font)
		{
			FSlateFontInfo Plain = Font;
			Plain.LetterSpacing = 0;
			return FVector2f(FSlateApplication::Get().GetRenderer()->GetFontMeasureService()->Measure(S, Plain));
		}
		/** Align 0 = Pos is the left end, 0.5 = the middle, 1 = the right end. */
		void Text(FVector2f Pos, const FString& S, const FSlateFontInfo& Font, const FLinearColor& C, float Align = 0.f) const
		{
			if (C.A <= 0.001f || S.IsEmpty()) { return; }
			// Plain text elements ignore the letter spacing of the font: with one, the letters are placed one by one.
			const float Gap = Font.LetterSpacing * Font.Size * 0.001f * (96.f / 72.f);
			if (Gap <= 0.f)
			{
				const FVector2f Size = Measure(S, Font);
				FSlateDrawElement::MakeText(Out, Layer, Geo.ToPaintGeometry(Size, FSlateLayoutTransform(Pos - FVector2f(Size.X * Align, 0.f))), S, Font, ESlateDrawEffect::None, C);
				return;
			}
			TArray<float> X = { 0.f };
			for (int32 i = 0; i < S.Len(); ++i) { X.Add(X.Last() + Measure(S.Mid(i, 1), Font).X + Gap); }
			const float Start = Pos.X - (X.Last() - Gap) * Align;
			for (int32 i = 0; i < S.Len(); ++i)
			{
				const FString Ch = S.Mid(i, 1);
				if (Ch != TEXT(" ")) { FSlateDrawElement::MakeText(Out, Layer, Geo.ToPaintGeometry(Measure(Ch, Font), FSlateLayoutTransform(FVector2f(Start + X[i], Pos.Y))), Ch, Font, ESlateDrawEffect::None, C); }
			}
		}
	};

	float Ramp(float T, float Start, float Length) { return FMath::Clamp((T - Start) / FMath::Max(Length, 0.001f), 0.f, 1.f); }
	float EaseOut(float X) { return 1.f - FMath::Pow(1.f - FMath::Clamp(X, 0.f, 1.f), 3.f); }
	/** Up at the start, down at the end of a part that lasts Length. */
	float InOut(float T, float Length, float In, float Out) { return FMath::Min(Ramp(T, 0.f, In), 1.f - Ramp(T, Length - Out, Out)); }

	FString ClockText(float Left)
	{
		const int32 Hundredths = FMath::Max(0, FMath::CeilToInt(Left * 100.f));
		return FString::Printf(TEXT("00:00:%02d.%02d"), Hundredths / 100, Hundredths % 100);
	}
}

using namespace AegisIntroDraw;

void SAegisIntro::Construct(const FArguments& InArgs)
{
	SetVisibility(EVisibility::HitTestInvisible);
	SetCanTick(true);
}

void SAegisIntro::Tick(const FGeometry& Geo, const double Time, const float Delta)
{
	if (!bPlaying) { return; }
	if (!bStarted)
	{
		SteadyFrames = Delta < 0.07f ? SteadyFrames + 1 : 0;
		Waited += Delta;
		bStarted = SteadyFrames >= 8 || Waited > 3.f;   // a slow machine never gets steady frames
		return;
	}
	Clock += FMath::Min(Delta, 0.1f);
	if (Clock >= UAegisIntroSettings::Get()->EndTime()) { bPlaying = false; }
}

bool SAegisIntro::IsPastZero() const { return !bPlaying || Clock >= UAegisIntroSettings::Get()->ZeroTime(); }

int32 SAegisIntro::GetShot(float& OutAlpha) const
{
	const UAegisIntroSettings& D = *UAegisIntroSettings::Get();
	float T = Clock - D.ShotsStart();
	OutAlpha = 0.f;
	if (T < 0.f || !bPlaying) { return -1; }
	for (int32 i = 0; i < D.Shots.Num(); ++i)
	{
		if (T < D.Shots[i].Seconds) { OutAlpha = T / D.Shots[i].Seconds; return i; }
		T -= D.Shots[i].Seconds;
	}
	return -1;
}

int32 SAegisIntro::OnPaint(const FPaintArgs& Args, const FGeometry& Geo, const FSlateRect& Cull, FSlateWindowElementList& Out, int32 Layer, const FWidgetStyle& Style, bool bParentEnabled) const
{
	if (!bPlaying) { return Layer; }
	const UAegisIntroSettings& D = *UAegisIntroSettings::Get();
	const FVector2f S = FVector2f(Geo.GetLocalSize());
	const FVector2f Mid = S * 0.5f;
	const float K = FMath::Clamp(FMath::Min(S.Y / 1080.f, S.X / 1920.f), 0.35f, 3.f);
	const float Zero = D.ZeroTime(), T = Clock;
	FPen Pen{ Out, Geo, Layer };
	auto Next = [&Pen]() { ++Pen.Layer; };

	float ShotAlpha = 0.f;
	const int32 Shot = GetShot(ShotAlpha);

	if (Shot < 0 && T < Zero)
	{
		Pen.Box(FVector2f(0, 0), S, FLinearColor::Black);
	}

	// ---------- Team card ----------
	const float Card = T - D.StartBlack;
	if (Card >= 0.f && Card < D.TeamSeconds)
	{
		Next();
		const float A = InOut(Card, D.TeamSeconds, 0.35f, 0.35f);
		const float Wide = EaseOut(Card / D.TeamSeconds);
		const float RowH = 62.f * K, Top = Mid.Y - 0.5f * RowH * D.TeamNames.Num();
		// A rule that opens from the middle, over and under the names.
		const float Half = 330.f * K * EaseOut(Ramp(Card, 0.f, 0.7f));
		for (const float Y : { Top - 22.f * K, Top + RowH * D.TeamNames.Num() + 14.f * K })
		{
			Pen.Fade(FVector2f(Mid.X - Half, Y), FVector2f(Half, 1.5f), WithAlpha(IceBlue, 0.f), WithAlpha(IceBlue, 0.9f * A), true);
			Pen.Fade(FVector2f(Mid.X, Y), FVector2f(Half, 1.5f), WithAlpha(IceBlue, 0.9f * A), WithAlpha(IceBlue, 0.f), true);
		}
		Next();
		Pen.Text(FVector2f(Mid.X, Top - 62.f * K), D.TeamKicker.ToString(), Mono(17.f * K), WithAlpha(IceBlue, A), 0.5f);
		for (int32 i = 0; i < D.TeamNames.Num(); ++i)
		{
			const float R = Ramp(Card, 0.22f + i * 0.2f, 0.45f);
			const float Slide = (1.f - EaseOut(R)) * ((i % 2) ? 46.f : -46.f) * K;
			Pen.Text(FVector2f(Mid.X + Slide, Top + i * RowH), D.TeamNames[i].ToString(), Heading(38.f * K, 300.f + 90.f * Wide), WithAlpha(Text, A * R), 0.5f);
		}
		Pen.Text(FVector2f(Mid.X, Top + RowH * D.TeamNames.Num() + 34.f * K), D.EngineLine.ToString(), Mono(14.f * K), WithAlpha(TextDim, A * Ramp(Card, 1.2f, 0.5f)), 0.5f);
	}

	// ---------- Camera shots: letterbox, a line of text, a flash on every cut ----------
	if (Shot >= 0)
	{
		const FAegisIntroShot& Sh = D.Shots[Shot];
		const float Local = ShotAlpha * Sh.Seconds, Bar = S.Y * 0.115f;
		Pen.Fade(FVector2f(0, S.Y * 0.55f), FVector2f(S.X, S.Y * 0.45f), WithAlpha(Ink, 0.f), WithAlpha(Ink, 0.9f), false);
		Next();
		Pen.Box(FVector2f(0, 0), FVector2f(S.X, Bar), FLinearColor::Black);
		Pen.Box(FVector2f(0, S.Y - Bar), FVector2f(S.X, Bar), FLinearColor::Black);
		Next();
		const float A = InOut(Local, Sh.Seconds, 0.15f, 0.2f);
		const FString Kick = Sh.Kicker.ToString(), Line = Sh.Line.ToString();
		const FVector2f P(S.X * 0.075f, S.Y - Bar - 128.f * K);
		Pen.Box(FVector2f(P.X, P.Y + 4.f * K), FVector2f(4.f * K, 84.f * K * EaseOut(Ramp(Local, 0.05f, 0.4f))), WithAlpha(IceBlue, A));
		Pen.Text(P + FVector2f(24.f, 0.f) * K, Kick.Left(int32(Local * 80.f)), Mono(16.f * K), WithAlpha(IceBlue, A));
		Pen.Text(P + FVector2f(22.f + 26.f * (1.f - EaseOut(Ramp(Local, 0.3f, 0.6f))), 30.f) * K, Line, Heading(40.f * K, 130.f), WithAlpha(FLinearColor::White, A * Ramp(Local, 0.3f, 0.35f)));
		// Black at the very start of the first shot, a short cold flash on the later cuts (lightning).
		if (Shot == 0) { Pen.Box(FVector2f(0, 0), S, FLinearColor(0, 0, 0, 1.f - Ramp(Local, 0.f, 0.6f))); }
		else { Pen.Box(FVector2f(0, Bar), FVector2f(S.X, S.Y - 2.f * Bar), FLinearColor(0.62f, 0.8f, 1.f, 0.55f * FMath::Square(1.f - Ramp(Local, 0.f, 0.22f)))); }
	}

	// ---------- The countdown: small in the frame, alone and big right before zero ----------
	Next();
	const float Left = Zero - T, Big = Zero - D.CountdownSeconds;
	if (Left > 0.f)
	{
		if (T < Big)
		{
			const float A = Ramp(T, 0.15f, 0.4f);
			Pen.Text(FVector2f(S.X * 0.925f, S.Y * 0.0575f - 15.f * K), TEXT("ZERO HOUR IN  ") + ClockText(Left), Mono(19.f * K), WithAlpha(IceBlue, 0.9f * A), 1.f);
			if (T > 1.f) { Pen.Text(FVector2f(S.X * 0.925f, S.Y * 0.9425f - 11.f * K), LOCTEXT("Skip", "[ANY KEY]  SKIP").ToString(), Mono(14.f * K), WithAlpha(TextOff, Ramp(T, 1.f, 0.5f)), 1.f); }
		}
		else
		{
			// The digits grow and turn from ice blue to red; every half second they beat.
			const float X = Ramp(T, Big, D.CountdownSeconds);
			const float Beat = FMath::Exp(-8.f * FMath::Fmod(T - Big, 0.4f));
			const FLinearColor C = FMath::Lerp(IceBlue, Danger, X);
			const FSlateFontInfo F = Mono((92.f + 26.f * X + 7.f * Beat) * K);
			const FString Str = ClockText(Left);
			const FVector2f Sz = FPen::Measure(Str, F);
			Pen.Text(FVector2f(Mid.X, Mid.Y - Sz.Y * 0.5f), Str, F, WithAlpha(C, 0.75f + 0.25f * Beat), 0.5f);
		}
		return Pen.Layer;
	}

	// ---------- Zero: the logo ----------
	const float L = T - Zero;
	const float End = 1.f - Ramp(L, D.LogoSeconds - D.LogoFade, D.LogoFade);
	// Black that opens on the title shot of the suit.
	Pen.Box(FVector2f(0, 0), S, FLinearColor(0, 0, 0, FMath::Lerp(1.f, 0.55f, Ramp(L, 0.5f, 1.4f)) * End));
	Next();
	const float Shake = 15.f * K * FMath::Exp(-7.f * L);
	const FVector2f J(FMath::Sin(L * 71.f) * Shake, FMath::Cos(L * 59.f) * Shake);
	// Shock line across the screen.
	const float Shock = FMath::Exp(-4.5f * L), Reach = S.X * 0.62f * EaseOut(Ramp(L, 0.f, 0.35f));
	const float LineY = Mid.Y + 40.f * K;
	Pen.Fade(FVector2f(Mid.X - Reach, LineY - 1.5f * K) + J, FVector2f(Reach, 3.f * K), WithAlpha(IceBlue, 0.f), WithAlpha(FLinearColor::White, Shock), true);
	Pen.Fade(FVector2f(Mid.X, LineY - 1.5f * K) + J, FVector2f(Reach, 3.f * K), WithAlpha(FLinearColor::White, Shock), WithAlpha(IceBlue, 0.f), true);
	Next();
	// The shield, the chevron and the orbit draw themselves (same shape as SAegisLogo).
	const float LS = 270.f * K;
	const FVector2f O = Mid + FVector2f(-LS * 0.5f, -LS - 10.f * K) + J;
	auto P = [&](float X, float Y) { return O + FVector2f(X, Y) * LS; };
	const float Draw = EaseOut(Ramp(L, 0.f, 0.75f));
	const FLinearColor Hot = WithAlpha(FMath::Lerp(FLinearColor::White, IceBlue, Ramp(L, 0.1f, 0.7f)), End);
	const float Th = LS * 0.022f;
	TArray<FVector2f> Ring;
	const float Tilt = FMath::DegreesToRadians(-18.f);
	for (int32 i = 0; i <= 72; ++i)
	{
		const float Ang = 2.f * PI * i / 72.f;
		const FVector2f E(FMath::Cos(Ang) * 0.49f, FMath::Sin(Ang) * 0.15f);
		Ring.Add(P(0.5f + E.X * FMath::Cos(Tilt) - E.Y * FMath::Sin(Tilt), 0.52f + E.X * FMath::Sin(Tilt) + E.Y * FMath::Cos(Tilt)));
	}
	for (const bool bRight : { false, true })
	{
		auto Q = [&](float X, float Y) { return P(bRight ? 1.f - X : X, Y); };
		Pen.Path({ Q(0.5f, 0.06f), Q(0.22f, 0.16f), Q(0.22f, 0.50f), Q(0.5f, 0.93f) }, Draw, Hot, Th);
		Pen.Path({ Q(0.34f, 0.70f), Q(0.5f, 0.30f) }, EaseOut(Ramp(L, 0.2f, 0.5f)), Hot, Th * 1.3f);
	}
	Pen.Path({ P(0.41f, 0.56f), P(0.59f, 0.56f) }, EaseOut(Ramp(L, 0.45f, 0.35f)), Hot, Th);
	Pen.Path({ P(0.5f, 0.06f), P(0.5f, 0.24f) }, EaseOut(Ramp(L, 0.45f, 0.35f)), WithAlpha(Hot, 0.6f * End), Th * 0.6f);
	Pen.Path(Ring, EaseOut(Ramp(L, 0.35f, 0.9f)), WithAlpha(Hot, 0.7f * End), Th * 0.7f);
	// The name: the letters move apart as they settle.
	const float N = EaseOut(Ramp(L, 0.f, 1.1f));
	Pen.Text(FVector2f(Mid.X, Mid.Y + 8.f * K) + J, TEXT("AEGIS"), Heading(150.f * K, 60.f + 380.f * N + 14.f * L), WithAlpha(FLinearColor::White, End), 0.5f);
	const float Z = Ramp(L, 0.5f, 0.35f);
	const float Flick = (Z < 1.f && FMath::Fmod(L * 23.f, 1.f) < 0.4f) ? 0.3f : 1.f;
	Pen.Text(FVector2f(Mid.X, Mid.Y + 212.f * K) + J, TEXT("ZERO HOUR"), Heading(40.f * K, 900.f + 30.f * L), WithAlpha(IceBlue, Z * Flick * End), 0.5f);
	// White hit on the frame of zero.
	Next();
	Pen.Box(FVector2f(0, 0), S, FLinearColor(0.85f, 0.94f, 1.f, 0.9f * FMath::Exp(-11.f * L)));
	return Pen.Layer;
}

#undef LOCTEXT_NAMESPACE
