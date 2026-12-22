// GDD §4.11 Workbench screen · AAegisHUD::DrawWorkbench: weapon cards with side illustrations, the open weapon large, its mods as
// cards, the stats with the selected mod. Front end look (AegisUIStyle.h). Layout in pixels at 1920x1080, centred on wider screens.

#include "AegisHUD.h"
#include "AegisHUDData.h"
#include "CanvasItem.h"
#include "Economy/AegisEconomySubsystem.h"
#include "Economy/AegisWorkbench.h"
#include "Engine/Canvas.h"
#include "Engine/Font.h"
#include "Engine/GameInstance.h"
#include "Engine/Texture2D.h"
#include "Fonts/FontMeasure.h"
#include "Framework/Application/SlateApplication.h"
#include "Menu/AegisUIStyle.h"
#include "TextureResource.h"

namespace AegisBench
{
	/** Drawing helper: 1080p layout pixels -> screen. */
	struct FPainter
	{
		UCanvas* Canvas = nullptr;
		/** Any runtime-cached UFont: canvas text needs one next to the Slate font it really draws with. */
		const UFont* CacheFont = nullptr;
		float S = 1.f;
		float OX = 0.f;
		float OY = 0.f;

		// Slate sizes are points at 96 dpi: 1 px = 0.75 pt.
		FSlateFontInfo Head(float Px) const { return AegisUI::Heading(Px * 0.75f * S); }
		FSlateFontInfo Body(float Px) const { return AegisUI::Body(Px * 0.75f * S); }

		void Rect(float X, float Y, float W, float H, const FLinearColor& C) const
		{
			FCanvasTileItem Item(FVector2D(OX + X * S, OY + Y * S), FVector2D(W * S, H * S), C);
			Item.BlendMode = SE_BLEND_Translucent;
			Canvas->DrawItem(Item);
		}

		/** Fits the picture into the box, centred, keeping its shape. */
		void Picture(const UTexture2D* T, float X, float Y, float W, float H, const FLinearColor& C) const
		{
			if (!T || !T->GetResource()) { return; }
			const float Aspect = float(T->GetSizeX()) / FMath::Max(1.f, float(T->GetSizeY()));
			const float PW = FMath::Min(W, H * Aspect), PH = PW / Aspect;
			FCanvasTileItem Item(FVector2D(OX + (X + (W - PW) * 0.5f) * S, OY + (Y + (H - PH) * 0.5f) * S), T->GetResource(), FVector2D(PW * S, PH * S), C);
			Item.BlendMode = SE_BLEND_Translucent;
			Canvas->DrawItem(Item);
		}

		float Width(const FString& T, const FSlateFontInfo& F) const
		{
			return FSlateApplication::IsInitialized() ? FSlateApplication::Get().GetRenderer()->GetFontMeasureService()->Measure(T, F).X / S : 0.f;
		}

		/** Align: 0 = X is the left edge, 1 = X is the right edge. */
		void Text(const FString& T, const FSlateFontInfo& F, float X, float Y, const FLinearColor& C, float Align = 0.f) const
		{
			const float X0 = Align > 0.f ? X - Width(T, F) * Align : X;
			FCanvasTextItem Item(FVector2D(OX + X0 * S, OY + Y * S), FText::FromString(T), F, C);
			Item.Font = CacheFont;
			Item.BlendMode = SE_BLEND_Translucent;
			Canvas->DrawItem(Item);
		}

		/** Word wrap inside MaxW. */
		void Paragraph(const FString& T, const FSlateFontInfo& F, float X, float Y, float MaxW, float LineH, const FLinearColor& C) const
		{
			TArray<FString> Words;
			T.ParseIntoArray(Words, TEXT(" "));
			FString Line;
			for (const FString& Word : Words)
			{
				const FString Try = Line.IsEmpty() ? Word : Line + TEXT(" ") + Word;
				if (!Line.IsEmpty() && Width(Try, F) > MaxW)
				{
					Text(Line, F, X, Y, C);
					Y += LineH;
					Line = Word;
				}
				else { Line = Try; }
			}
			if (!Line.IsEmpty()) { Text(Line, F, X, Y, C); }
		}
	};

	const FLinearColor Panel = FLinearColor::FromSRGBColor(FColor(0x0D, 0x12, 0x16));
	const FLinearColor PanelSelected = FLinearColor::FromSRGBColor(FColor(0x1A, 0x26, 0x30));
	constexpr float Left = 70.f, Right = 1850.f, ModsRight = 1276.f, ModsBottom = 932.f;
}

void AAegisHUD::DrawWorkbench()
{
	using namespace AegisUI;
	AAegisWorkbench* Bench = AAegisWorkbench::GetOpenBench(this);
	if (!Bench || !Canvas) { return; }
	const float W = Canvas->ClipX, H = Canvas->ClipY;
	AegisBench::FPainter P;
	P.Canvas = Canvas;
	P.CacheFont = HUDData ? HUDData->CardFont.Get() : nullptr;
	P.S = FMath::Max(0.1f, FMath::Min(W / 1920.f, H / 1080.f));
	P.OX = (W - 1920.f * P.S) * 0.5f;
	P.OY = (H - 1080.f * P.S) * 0.5f;
	if (!P.CacheFont) { return; }
	const double Time = FPlatformTime::Seconds();   // the game is paused while the bench is open
	const int32 Tab = Bench->GetTab(), Selection = Bench->GetSelection();
	if (Tab != LastBenchTab) { BenchTabShownAt = Time; }
	if (LastBenchTab != INDEX_NONE && Time - BenchTabShownAt < 1000.0 && (Tab != LastBenchTab || Selection != LastBenchSelection))
	{
		PlaySound(this, ESound::Change);
	}
	LastBenchTab = Tab;
	LastBenchSelection = Selection;

	DrawRect(WithAlpha(Ink, 0.955f), 0.f, 0.f, W, H);

	// ---- Title and wallet ----
	P.Text(TEXT("WORKBENCH"), P.Head(46.f), AegisBench::Left, 44.f, AegisUI::Text);
	const UAegisEconomySubsystem* Economy = GetGameInstance() ? GetGameInstance()->GetSubsystem<UAegisEconomySubsystem>() : nullptr;
	float WX = AegisBench::Right;
	auto Wallet = [&](const TCHAR* Label, EAegisResourceType Type)
	{
		const FSlateFontInfo F = P.Head(28.f);
		const FString Count = FString::FromInt(Economy ? Economy->GetUnits(Type) : 0);
		P.Text(Count, F, WX, 54.f, IceBlue, 1.f);
		WX -= P.Width(Count, F) + 10.f;
		P.Text(Label, F, WX, 54.f, TextDim, 1.f);
		WX -= P.Width(Label, F) + 36.f;
	};
	Wallet(TEXT("BIO-POLYMER"), EAegisResourceType::BioPolymer);
	Wallet(TEXT("NANO-ALLOY"), EAegisResourceType::NanoAlloy);

	// ---- Cards ----
	const int32 Tabs = FMath::Max(1, Bench->GetTabCount());
	const float CardGap = 32.f;
	const float CardW = (AegisBench::Right - AegisBench::Left - CardGap * (Tabs - 1)) / Tabs;
	for (int32 i = 0; i < Tabs; ++i)
	{
		const FAegisWorkbenchCard* Card = HUDData ? HUDData->WorkbenchCards.Find(Bench->GetTabId(i)) : nullptr;
		const bool bWeapon = Bench->GetTabId(i) != FName("Armor");
		const int32 Slot = Bench->GetTabSlot(i);
		const bool bFound = !bWeapon || Slot > 0;
		const bool bSel = i == Tab;
		const float X = AegisBench::Left + i * (CardW + CardGap), Y = 128.f;
		P.Rect(X, Y, CardW, 129.f, bSel ? AegisBench::PanelSelected : AegisBench::Panel);
		P.Rect(X, Y + 129.f, CardW, 3.f, bSel ? Warning : Graphite);
		if (Card) { P.Picture(bFound ? Card->Art : Card->Shape, X + 20.f, Y + 7.f, CardW - 40.f, 87.f, bFound ? FLinearColor::White : Gunmetal); }
		const FString Name = !bFound ? FString(TEXT("NOT FOUND")) : (Card ? Card->ShortName.ToString() : Bench->GetTabName(i).ToString());
		P.Text(Name, P.Head(21.f), X + 16.f, Y + 95.f, bFound ? AegisUI::Text : TextOff);
		if (Slot > 0) { P.Text(FString::FromInt(Slot), P.Head(18.f), X + CardW - 14.f, Y + 98.f, TextDim, 1.f); }
	}

	// ---- The open weapon ----
	const FName TabId = Bench->GetTabId(Tab);
	const bool bArmorTab = TabId == FName("Armor");
	const bool bOpenFound = bArmorTab || Bench->GetTabSlot(Tab) > 0;
	const FAegisWorkbenchCard* Open = HUDData ? HUDData->WorkbenchCards.Find(TabId) : nullptr;
	const TArray<FAegisWorkbenchRow> Rows = Bench->GetRows();
	const int32 Cols = Rows.Num() > 3 ? 4 : 3;
	const int32 Lines = FMath::Max(1, FMath::DivideAndRoundUp(Rows.Num(), Cols));
	const float ModGap = 24.f, ModH = Lines > 1 ? 218.f : 226.f;
	const float ModsTop = AegisBench::ModsBottom - Lines * ModH - (Lines - 1) * ModGap;
	// The picture slides in a little when the tab changes.
	const float In = FMath::InterpEaseOut(0.f, 1.f, FMath::Clamp(float(Time - BenchTabShownAt) / 0.18f, 0.f, 1.f), 2.f);
	if (Open && Lines == 1)
	{
		P.Picture(bOpenFound ? Open->Art : Open->Shape, 330.f + 40.f * (1.f - In), 318.f, 860.f, ModsTop - 318.f - 20.f,
			WithAlpha(bOpenFound ? FLinearColor::White : Graphite, In));
	}
	P.Text(Bench->GetTabName(Tab).ToString(), P.Head(58.f), AegisBench::Left, 290.f, AegisUI::Text);
	FString Sub = Open ? Open->TypeName.ToString() : FString();
	if (!bOpenFound) { Sub += TEXT("  -  NOT FOUND YET"); }
	P.Text(Sub, P.Head(24.f), AegisBench::Left + 2.f, 364.f, bOpenFound ? TextDim : Warning);
	const int32 Power = Bench->GetTabPowerLevel();
	if (Power >= 0)
	{
		const float PX = AegisBench::ModsRight - 114.f;
		P.Text(TEXT("POWER"), P.Head(22.f), PX - 14.f, 312.f, TextDim, 1.f);
		for (int32 i = 0; i < 3; ++i) { P.Rect(PX + i * 40.f, 320.f, 34.f, 14.f, i < Power ? Warning : Graphite); }
	}

	// ---- Mods ----
	const float ModW = (AegisBench::ModsRight - AegisBench::Left - ModGap * (Cols - 1)) / Cols;
	for (int32 i = 0; i < Rows.Num(); ++i)
	{
		const FAegisWorkbenchRow& R = Rows[i];
		const bool bSel = i == Selection;
		const float X = AegisBench::Left + (i % Cols) * (ModW + ModGap);
		const float Y = ModsTop + (i / Cols) * (ModH + ModGap);
		P.Rect(X, Y, ModW, ModH, bSel ? AegisBench::PanelSelected : AegisBench::Panel);
		P.Rect(X, Y, 4.f, ModH, bSel ? Warning : (R.bActive ? IceBlueDim : Graphite));
		P.Text(R.Name.ToString().ToUpper(), P.Head(Cols > 3 ? 23.f : 26.f), X + 22.f, Y + 17.f, AegisUI::Text);
		P.Paragraph(R.Description.ToString(), P.Body(18.f), X + 22.f, Y + 58.f, ModW - 42.f, 25.f, TextDim);
		FString State;
		FLinearColor C = AegisUI::Text;
		if (R.bOwned)
		{
			State = R.bActive ? TEXT("INSTALLED") : TEXT("SWITCHED OFF");
			C = R.bActive ? IceBlue : TextOff;
		}
		else if (R.bLocked) { State = TEXT("NEEDS PREVIOUS LEVEL"); C = TextOff; }
		else
		{
			State = FString::Printf(TEXT("%d %s"), R.Cost, R.bArmor ? TEXT("BIO-POLYMER") : TEXT("NANO-ALLOY"));
			C = R.bAffordable ? (bSel ? Warning : AegisUI::Text) : Danger;
		}
		P.Text(State, P.Head(22.f), X + 22.f, Y + ModH - 45.f, C);
	}

	// ---- Stats ----
	P.Rect(1346.f, 296.f, 504.f, AegisBench::ModsBottom - 296.f, AegisBench::Panel);
	const bool bPreview = Rows.IsValidIndex(Selection) && !Rows[Selection].bOwned;
	P.Text(bPreview ? TEXT("STATS WITH THIS UPGRADE") : TEXT("STATS"), P.Head(28.f), 1376.f, 314.f, AegisUI::Text);
	DrawStatPreview(Bench, P.OX + 1376.f * P.S, P.OX + 1826.f * P.S, P.OY + 384.f * P.S, P.OY + 916.f * P.S, P.S);
	if (!bOpenFound) { P.Paragraph(TEXT("Find this weapon to see its stats."), P.Body(18.f), 1376.f, 384.f, 440.f, 25.f, TextDim); }

	// ---- Keys and message ----
	const bool bToggle = Rows.IsValidIndex(Selection) && Rows[Selection].bOwned;
	const TPair<FString, FString> Keys[] = { { TEXT("A / D"), bArmorTab ? TEXT("tab") : TEXT("weapon") }, { TEXT("W / S"), TEXT("upgrade") },
		{ TEXT("E"), bToggle ? TEXT("switch on / off") : TEXT("install") }, { TEXT("ESC"), TEXT("close") } };
	float KX = AegisBench::Left;
	for (const TPair<FString, FString>& K : Keys)
	{
		P.Text(K.Key, P.Head(21.f), KX, 984.f, AegisUI::Text);
		KX += P.Width(K.Key, P.Head(21.f)) + 8.f;
		P.Text(K.Value, P.Body(20.f), KX, 983.f, TextDim);
		KX += P.Width(K.Value, P.Body(20.f)) + 30.f;
	}
	const float Flash = Bench->GetInstallFlash();
	if (!Bench->GetMessage().IsEmpty())
	{
		const bool bGood = Rows.IsValidIndex(Selection) && Rows[Selection].bOwned;
		P.Text(Bench->GetMessage().ToString().ToUpper(), P.Head(24.f), AegisBench::ModsRight, 980.f, bGood ? IceBlue : Danger, 1.f);
	}
	// Install flash: a short warm wash over the screen.
	if (Flash >= 0.f && Flash < 0.45f)
	{
		DrawRect(WithAlpha(Warning, 0.22f * (1.f - Flash / 0.45f)), 0.f, 0.f, W, H);
	}
}

void AAegisHUD::DrawStatPreview(const AAegisWorkbench* Bench, float X0, float X1, float Y0, float Y1, float S)
{
	using namespace AegisUI;
	const TArray<FAegisStatLine> Lines = Bench->GetStatPreview();
	LastStatLineCount = Lines.Num();
	if (Lines.IsEmpty()) { return; }
	AegisBench::FPainter P;
	P.Canvas = Canvas;
	P.CacheFont = HUDData ? HUDData->CardFont.Get() : nullptr;
	P.S = S;
	const float L = X0 / S, R = X1 / S, Step = FMath::Min(56.f, (Y1 - Y0) / S / Lines.Num());
	const float BarX = L + 172.f, BarW = 150.f;
	const FSlateFontInfo Font = P.Head(19.f);
	float Y = Y0 / S;
	for (const FAegisStatLine& Stat : Lines)
	{
		const float A = FMath::Clamp(Stat.Current / FMath::Max(Stat.Max, 0.001f), 0.f, 1.f);
		const float B = FMath::Clamp(Stat.Preview / FMath::Max(Stat.Max, 0.001f), 0.f, 1.f);
		const bool bChanged = !FMath::IsNearlyEqual(Stat.Current, Stat.Preview, 0.001f);
		const bool bBetter = bChanged && ((Stat.Preview > Stat.Current) == Stat.bHigherIsBetter);
		const FLinearColor Delta = bBetter ? IceBlue : Danger;
		P.Text(Stat.Label.ToString(), Font, L, Y, TextDim);
		P.Rect(BarX, Y + 7.f, BarW, 12.f, Graphite);
		P.Rect(BarX, Y + 7.f, BarW * FMath::Min(A, B), 12.f, AegisUI::Text);
		if (bChanged) { P.Rect(BarX + BarW * FMath::Min(A, B), Y + 7.f, BarW * FMath::Abs(B - A), 12.f, Delta); }
		auto Fmt = [&Stat](float V)
		{
			const bool bOne = Stat.Format.Contains(TEXT("%.1f"));
			const FString Num = bOne ? FString::Printf(TEXT("%.1f"), V) : FString::Printf(TEXT("%.0f"), V);
			return Stat.Format.Replace(bOne ? TEXT("%.1f") : TEXT("%.0f"), *Num).Replace(TEXT("%%"), TEXT("%"));
		};
		FString Value = Fmt(Stat.Current);
		if (bChanged) { Value += FString(TEXT(" > ")) + Fmt(Stat.Preview); }
		P.Text(Value, Font, R, Y, bChanged ? Delta : AegisUI::Text, 1.f);
		Y += Step;
	}
}
