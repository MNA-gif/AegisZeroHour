// GDD §12 Menus / §13 Accessibility · settings panel (see header).

#include "Menu/SAegisSettingsPanel.h"

#include "Data/AegisAccessibilitySettings.h"
#include "Data/AegisDifficultySubsystem.h"
#include "Data/AegisGpuFeatures.h"
#include "Data/AegisUserOptions.h"
#include "Framework/Application/SlateApplication.h"
#include "GameFramework/GameUserSettings.h"
#include "Kismet/KismetSystemLibrary.h"
#include "Menu/AegisMenuWidgets.h"
#include "Menu/AegisUIStyle.h"
#include "Widgets/Input/SButton.h"
#include "Widgets/Layout/SBox.h"
#include "Widgets/Layout/SScrollBox.h"
#include "Widgets/Layout/SWidgetSwitcher.h"
#include "Widgets/Text/STextBlock.h"

#define LOCTEXT_NAMESPACE "AegisSettings"

using namespace AegisUI;

namespace
{
	FText OnOff(int32 V) { return V ? LOCTEXT("On", "ON") : LOCTEXT("Off", "OFF"); }
	FText Percent(int32 V) { return FText::FromString(FString::Printf(TEXT("%d%%"), V)); }
	int32 Pct(float V) { return FMath::RoundToInt(V * 100.f); }

	UGameUserSettings* Video() { return GEngine ? GEngine->GetGameUserSettings() : nullptr; }

	UAegisAccessibilitySettings* Access() { return GetMutableDefault<UAegisAccessibilitySettings>(); }
	void SaveAccess() { UAegisAccessibilityLibrary::SaveOptions(); }
}

void SAegisSettingsPanel::Construct(const FArguments& InArgs)
{
	WorldContext = InArgs._WorldContext;
	Rows.SetNum(ETab::TabCount);
	Scrolls.SetNum(ETab::TabCount);

	// Resolutions for the video tab (unique, sorted, the current one always included).
	UKismetSystemLibrary::GetSupportedFullscreenResolutions(Resolutions);
	if (UGameUserSettings* V = Video()) { Resolutions.AddUnique(V->GetScreenResolution()); }
	Resolutions.Sort([](const FIntPoint& A, const FIntPoint& B) { return A.X != B.X ? A.X < B.X : A.Y < B.Y; });

	TSharedRef<SWidgetSwitcher> SwitcherRef = SNew(SWidgetSwitcher).WidgetIndex_Lambda([this]() { return CurrentTab; });
	Switcher = SwitcherRef;
	for (int32 Tab = 0; Tab < ETab::TabCount; ++Tab) { SwitcherRef->AddSlot()[BuildTab(Tab)]; }

	ChildSlot
	[
		SNew(SVerticalBox)
		// Tab headers: [Q]  VIDEO  AUDIO  GAMEPLAY  ACCESSIBILITY  [E]
		+ SVerticalBox::Slot().AutoHeight().Padding(0, 0, 0, 18)
		[
			SNew(SHorizontalBox)
			+ SHorizontalBox::Slot().AutoWidth().VAlign(VAlign_Center).Padding(0, 0, 18, 0)
			[
				SNew(SAegisKeyLine).Text(LOCTEXT("PrevTab", "[Q]"))
			]
			+ SHorizontalBox::Slot().AutoWidth()[TabHeader(ETab::TabVideo, LOCTEXT("TabVideo", "VIDEO"))]
			+ SHorizontalBox::Slot().AutoWidth()[TabHeader(ETab::TabAudio, LOCTEXT("TabAudio", "AUDIO"))]
			+ SHorizontalBox::Slot().AutoWidth()[TabHeader(ETab::TabGameplay, LOCTEXT("TabGameplay", "GAMEPLAY"))]
			+ SHorizontalBox::Slot().AutoWidth()[TabHeader(ETab::TabAccessibility, LOCTEXT("TabAccess", "ACCESSIBILITY"))]
			+ SHorizontalBox::Slot().AutoWidth().VAlign(VAlign_Center).Padding(18, 0, 0, 0)
			[
				SNew(SAegisKeyLine).Text(LOCTEXT("NextTab", "[E]"))
			]
		]
		+ SVerticalBox::Slot().FillHeight(1.f)
		[
			SwitcherRef
		]
		// Description of the focused row.
		+ SVerticalBox::Slot().AutoHeight().Padding(0, 16, 0, 0)
		[
			SNew(SBox).WidthOverride(900.f).HeightOverride(48.f)
			[
				SNew(STextBlock)
				.Text_Lambda([this]() { return CurrentDescription; })
				.Font(Body(15.f))
				.AutoWrapText(true)
				.ColorAndOpacity(TextDim)
			]
		]
	];
}

TSharedRef<SWidget> SAegisSettingsPanel::TabHeader(int32 Tab, const FText& Name)
{
	static FButtonStyle Invisible = []
	{
		FButtonStyle S;
		const FSlateNoResource None;
		S.SetNormal(None).SetHovered(None).SetPressed(None).SetDisabled(None);
		return S;
	}();

	return SNew(SButton)
		.ButtonStyle(&Invisible)
		.IsFocusable(false)
		.ContentPadding(FMargin(0.f, 0.f, 6.f, 0.f))
		.OnClicked_Lambda([this, Tab]() { SetTab(Tab); return FReply::Handled(); })
		[
			SNew(SAegisCutPanel).Cut(11.f).Bar(false).Padding(FMargin(16.f, 7.f, 18.f, 7.f))
			.Fill_Lambda([this, Tab]() { return CurrentTab == Tab ? WithAlpha(IceBlueDim, 0.75f) : WithAlpha(Ink, 0.5f); })
			.Edge_Lambda([this, Tab]() { return CurrentTab == Tab ? IceBlue : WithAlpha(Gunmetal, 0.6f); })
			[
				SNew(SHorizontalBox)
				+ SHorizontalBox::Slot().AutoWidth().VAlign(VAlign_Center).Padding(0, 0, 10, 0)
				[
					SNew(SAegisIcon).Size(20.f)
					.Icon(Tab == ETab::TabVideo ? EAegisMenuIcon::Screen : Tab == ETab::TabAudio ? EAegisMenuIcon::Speaker : Tab == ETab::TabGameplay ? EAegisMenuIcon::Pad : EAegisMenuIcon::Eye)
					.Color_Lambda([this, Tab]() { return CurrentTab == Tab ? FLinearColor::White : TextDim; })
				]
				+ SHorizontalBox::Slot().AutoWidth().VAlign(VAlign_Center)
				[
					SNew(STextBlock)
					.Text(Name)
					.Font(Heading(19.f, 160.f))
					.ColorAndOpacity_Lambda([this, Tab]() { return FSlateColor(CurrentTab == Tab ? FLinearColor::White : TextDim); })
				]
			]
		];
}

void SAegisSettingsPanel::AddHeader(TSharedRef<SVerticalBox> Box, const FText& Name)
{
	Box->AddSlot().AutoHeight().Padding(0, 18, 0, 6)
	[
		SNew(SHorizontalBox)
		+ SHorizontalBox::Slot().AutoWidth().VAlign(VAlign_Center).Padding(0, 0, 14, 0)
		[
			SNew(STextBlock).Text(Name).Font(Heading(15.f, 260.f)).ColorAndOpacity(IceBlue)
		]
		+ SHorizontalBox::Slot().FillWidth(1.f).VAlign(VAlign_Center)
		[
			SNew(SAegisRule).Width(600.f).Color(IceBlueDim)
		]
	];
}

void SAegisSettingsPanel::AddRow(int32 Tab, TSharedRef<SVerticalBox> Box, const FText& Label, const FText& Desc, int32 Min, int32 Max, int32 Step, bool bBar,
	TFunction<int32()> Get, TFunction<void(int32)> Set, TFunction<FText(int32)> Fmt, TAttribute<bool> Enabled)
{
	TSharedPtr<SAegisOptionRow> Row;
	Box->AddSlot().AutoHeight().Padding(0, 0, 0, 4)
	[
		SAssignNew(Row, SAegisOptionRow)
		.Label(Label).Description(Desc)
		.Min(Min).Max(Max).Step(Step).ShowBar(bBar)
		.Getter(MoveTemp(Get)).Setter(MoveTemp(Set)).Formatter(MoveTemp(Fmt))
		.Enabled(Enabled)
	];
	TWeakPtr<SAegisOptionRow> Weak = Row;
	Row->SetOnFocused(FSimpleDelegate::CreateSP(this, &SAegisSettingsPanel::OnRowFocused, Weak));
	Rows[Tab].Add(Row);
}

TSharedRef<SWidget> SAegisSettingsPanel::BuildTab(int32 Tab)
{
	TSharedRef<SVerticalBox> Box = SNew(SVerticalBox);
	TWeakObjectPtr<UObject> Ctx = WorldContext;

	if (Tab == ETab::TabVideo)
	{
		AddHeader(Box, LOCTEXT("HDisplay", "DISPLAY"));
		AddRow(Tab, Box, LOCTEXT("WindowMode", "WINDOW MODE"), LOCTEXT("WindowModeD", "Fullscreen gives the lowest input latency."), 0, 2, 1, false,
			[]() { UGameUserSettings* V = Video(); return V ? int32(V->GetFullscreenMode()) : 0; },
			[this](int32 N) { if (UGameUserSettings* V = Video()) { V->SetFullscreenMode(EWindowMode::ConvertIntToWindowMode(N)); ApplyVideo(); } },
			[](int32 N) { return N == 0 ? LOCTEXT("Fullscreen", "FULLSCREEN") : (N == 1 ? LOCTEXT("Borderless", "BORDERLESS") : LOCTEXT("Windowed", "WINDOWED")); });
		AddRow(Tab, Box, LOCTEXT("Resolution", "RESOLUTION"), LOCTEXT("ResolutionD", "Screen resolution."), 0, FMath::Max(0, Resolutions.Num() - 1), 1, false,
			[this]() { UGameUserSettings* V = Video(); return V ? FMath::Max(0, Resolutions.IndexOfByKey(V->GetScreenResolution())) : 0; },
			[this](int32 N) { if (UGameUserSettings* V = Video(); V && Resolutions.IsValidIndex(N)) { V->SetScreenResolution(Resolutions[N]); ApplyVideo(); } },
			[this](int32 N) { return Resolutions.IsValidIndex(N) ? FText::FromString(FString::Printf(TEXT("%d x %d"), Resolutions[N].X, Resolutions[N].Y)) : FText::GetEmpty(); });
		AddRow(Tab, Box, LOCTEXT("VSync", "V-SYNC"), LOCTEXT("VSyncD", "Removes tearing; adds a little input latency."), 0, 1, 1, false,
			[]() { UGameUserSettings* V = Video(); return V && V->IsVSyncEnabled() ? 1 : 0; },
			[this](int32 N) { if (UGameUserSettings* V = Video()) { V->SetVSyncEnabled(N != 0); ApplyVideo(); } }, OnOff);
		AddRow(Tab, Box, LOCTEXT("FrameLimit", "FRAME RATE LIMIT"), LOCTEXT("FrameLimitD", "Caps the frame rate (performance target: 60 FPS)."), 0, 4, 1, false,
			[]() { const float L = Video() ? Video()->GetFrameRateLimit() : 0.f; return L <= 0.f ? 4 : (L <= 30.f ? 0 : (L <= 60.f ? 1 : (L <= 120.f ? 2 : 3))); },
			[this](int32 N) { static const float Values[] = { 30.f, 60.f, 120.f, 144.f, 0.f }; if (UGameUserSettings* V = Video()) { V->SetFrameRateLimit(Values[N]); ApplyVideo(); } },
			[](int32 N) { static const TCHAR* Names[] = { TEXT("30"), TEXT("60"), TEXT("120"), TEXT("144"), TEXT("UNLIMITED") }; return FText::FromString(Names[N]); });

		AddHeader(Box, LOCTEXT("HQuality", "QUALITY"));
		AddRow(Tab, Box, LOCTEXT("Preset", "QUALITY PRESET"), LOCTEXT("PresetD", "Sets every quality option below at once."), 0, 4, 1, false,
			[]() { UGameUserSettings* V = Video(); const int32 L = V ? V->GetOverallScalabilityLevel() : 3; return L < 0 ? 3 : L; },
			[this](int32 N) { if (UGameUserSettings* V = Video()) { V->SetOverallScalabilityLevel(N); ApplyVideo(); } },
			[](int32 N) { static const TCHAR* Names[] = { TEXT("LOW"), TEXT("MEDIUM"), TEXT("HIGH"), TEXT("EPIC"), TEXT("CINEMATIC") }; return FText::FromString(Names[FMath::Clamp(N, 0, 4)]); });
		// GDD §19.10: DLSS where the PC can run it, else TSR; the description says why.
		const bool bDLSS = UAegisGpuFeatures::IsDLSSAvailable();
		AddRow(Tab, Box, LOCTEXT("Upscaler", "UPSCALING"), bDLSS ? LOCTEXT("UpscalerD", "NVIDIA DLSS draws fewer pixels and rebuilds the picture with AI. DLAA keeps full resolution for the best edges.") : UAegisGpuFeatures::GetDLSSProblem(),
			0, bDLSS ? 5 : 0, 1, false,
			[]() { return int32(UAegisGpuFeatures::GetUpscaler()); },
			[](int32 N) { UAegisGpuFeatures::SetUpscaler(EAegisUpscaler(N)); if (UGameUserSettings* V = Video()) { V->ApplySettings(false); V->SaveSettings(); } },
			[](int32 N)
			{
				static const FText Names[] = { LOCTEXT("UpTsr", "TSR"), LOCTEXT("UpDlaa", "NVIDIA DLAA"), LOCTEXT("UpQ", "DLSS QUALITY"), LOCTEXT("UpB", "DLSS BALANCED"),
					LOCTEXT("UpP", "DLSS PERFORMANCE"), LOCTEXT("UpU", "DLSS ULTRA PERFORMANCE") };
				return Names[FMath::Clamp(N, 0, 5)];
			}, bDLSS);
		const bool bReflex = UAegisGpuFeatures::IsReflexAvailable();
		AddRow(Tab, Box, LOCTEXT("Reflex", "NVIDIA REFLEX"), bReflex ? LOCTEXT("ReflexD", "Shortens the time from your click to the picture. Boost keeps the GPU clock high for a little more.")
			: GIsEditor ? LOCTEXT("ReflexEdD", "Off inside the Unreal editor. Start the game itself to use it.") : LOCTEXT("ReflexNoD", "Needs an NVIDIA GeForce graphics card on Windows."), 0, 2, 1, false,
			[bReflex]() { return bReflex ? int32(UAegisGpuFeatures::GetReflex()) : 0; },
			[](int32 N) { UAegisGpuFeatures::SetReflex(EAegisReflex(N)); },
			[](int32 N) { return N == 0 ? LOCTEXT("ReflexOff", "OFF") : (N == 1 ? LOCTEXT("ReflexOn", "ON") : LOCTEXT("ReflexBoost", "ON + BOOST")); }, bReflex);
		AddRow(Tab, Box, LOCTEXT("ResScale", "RESOLUTION SCALE"), LOCTEXT("ResScaleD", "Internal render resolution, upscaled by TSR. Lower is faster. DLSS sets it by itself."), 25, 100, 5, true,
			[]() { UGameUserSettings* V = Video(); if (!V) { return 100; } float N, Cur, Min, Max; V->GetResolutionScaleInformationEx(N, Cur, Min, Max); return Cur > 1.f ? FMath::Clamp(FMath::RoundToInt(Cur), 25, 100) : 100; /* 0 = not set yet = native */ },
			[this](int32 N) { if (UGameUserSettings* V = Video()) { V->SetResolutionScaleValueEx(float(N)); ApplyVideo(); } }, Percent,
			TAttribute<bool>::CreateLambda([]() { return UAegisGpuFeatures::GetUpscaler() == EAegisUpscaler::TSR; }));
		struct FGroup { FText Name; FText Desc; int32 (UGameUserSettings::*Get)() const; void (UGameUserSettings::*Set)(int32); };
		const FGroup Groups[] = {
			{ LOCTEXT("QShadow", "SHADOWS"), LOCTEXT("QShadowD", "Virtual shadow map quality."), &UGameUserSettings::GetShadowQuality, &UGameUserSettings::SetShadowQuality },
			{ LOCTEXT("QGI", "GLOBAL ILLUMINATION"), LOCTEXT("QGID", "Lumen bounce light quality."), &UGameUserSettings::GetGlobalIlluminationQuality, &UGameUserSettings::SetGlobalIlluminationQuality },
			{ LOCTEXT("QRefl", "REFLECTIONS"), LOCTEXT("QReflD", "Lumen reflections (wet streets and neon)."), &UGameUserSettings::GetReflectionQuality, &UGameUserSettings::SetReflectionQuality },
			{ LOCTEXT("QPost", "POST PROCESSING"), LOCTEXT("QPostD", "Bloom, depth of field and lens effects."), &UGameUserSettings::GetPostProcessingQuality, &UGameUserSettings::SetPostProcessingQuality },
			{ LOCTEXT("QFx", "EFFECTS"), LOCTEXT("QFxD", "Particles: rain, sparks, gore, smoke."), &UGameUserSettings::GetVisualEffectQuality, &UGameUserSettings::SetVisualEffectQuality },
			{ LOCTEXT("QTex", "TEXTURES"), LOCTEXT("QTexD", "Texture streaming pool and detail."), &UGameUserSettings::GetTextureQuality, &UGameUserSettings::SetTextureQuality },
			{ LOCTEXT("QView", "VIEW DISTANCE"), LOCTEXT("QViewD", "How far detail is kept."), &UGameUserSettings::GetViewDistanceQuality, &UGameUserSettings::SetViewDistanceQuality },
		};
		for (const FGroup& G : Groups)
		{
			auto GetFn = G.Get; auto SetFn = G.Set;
			AddRow(Tab, Box, G.Name, G.Desc, 0, 4, 1, false,
				[GetFn]() { UGameUserSettings* V = Video(); return V ? FMath::Clamp((V->*GetFn)(), 0, 4) : 3; },
				[this, SetFn](int32 N) { if (UGameUserSettings* V = Video()) { (V->*SetFn)(N); ApplyVideo(); } },
				[](int32 N) { static const TCHAR* Names[] = { TEXT("LOW"), TEXT("MEDIUM"), TEXT("HIGH"), TEXT("EPIC"), TEXT("CINEMATIC") }; return FText::FromString(Names[FMath::Clamp(N, 0, 4)]); });
		}
	}
	else if (Tab == ETab::TabAudio)
	{
		struct FVol { FText Name; FText Desc; float UAegisUserOptions::* Field; };
		const FVol Vols[] = {
			{ LOCTEXT("VMaster", "MASTER VOLUME"), LOCTEXT("VMasterD", "Everything you hear."), &UAegisUserOptions::MasterVolume },
			{ LOCTEXT("VMusic", "MUSIC"), LOCTEXT("VMusicD", "Score and menu music."), &UAegisUserOptions::MusicVolume },
			{ LOCTEXT("VSfx", "EFFECTS"), LOCTEXT("VSfxD", "Weapons, the suit, enemies and the world."), &UAegisUserOptions::SfxVolume },
			{ LOCTEXT("VVoice", "VOICE"), LOCTEXT("VVoiceD", "VALKYRIE, radio and dialogue."), &UAegisUserOptions::VoiceVolume },
			{ LOCTEXT("VUI", "INTERFACE"), LOCTEXT("VUID", "Menu and HUD sounds."), &UAegisUserOptions::UIVolume },
		};
		AddHeader(Box, LOCTEXT("HVolume", "VOLUME"));
		for (const FVol& V : Vols)
		{
			float UAegisUserOptions::* Field = V.Field;
			AddRow(Tab, Box, V.Name, V.Desc, 0, 100, 5, true,
				[Field]() { return Pct(UAegisUserOptions::Get()->*Field); },
				[Ctx, Field](int32 N) { UAegisUserOptions::Get()->*Field = N / 100.f; UAegisUserOptions::ApplyAudio(Ctx.Get()); UAegisUserOptions::Save(); },
				Percent);
		}
	}
	else if (Tab == ETab::TabGameplay)
	{
		AddHeader(Box, LOCTEXT("HView", "VIEW"));
		AddRow(Tab, Box, LOCTEXT("Fov", "FIELD OF VIEW"), LOCTEXT("FovD", "Horizontal field of view in degrees (default 90)."), 80, 120, 1, true,
			[]() { return FMath::RoundToInt(UAegisUserOptions::Get()->FieldOfView); },
			[](int32 N) { UAegisUserOptions::Get()->FieldOfView = float(N); UAegisUserOptions::Save(); },
			[](int32 N) { return FText::AsNumber(N); });
		AddRow(Tab, Box, LOCTEXT("Shake", "CAMERA SHAKE"), LOCTEXT("ShakeD", "Strength of camera shake from landings, slams and hits."), 0, 100, 5, true,
			[]() { return Pct(Access()->CameraShakeScale); },
			[](int32 N) { Access()->CameraShakeScale = N / 100.f; SaveAccess(); }, Percent);
		AddHeader(Box, LOCTEXT("HInput", "MOUSE AND CONTROLLER"));
		AddRow(Tab, Box, LOCTEXT("Sens", "LOOK SENSITIVITY"), LOCTEXT("SensD", "Mouse and stick look speed."), 10, 300, 5, true,
			[]() { return Pct(UAegisUserOptions::Get()->MouseSensitivity); },
			[](int32 N) { UAegisUserOptions::Get()->MouseSensitivity = N / 100.f; UAegisUserOptions::Save(); },
			[](int32 N) { return FText::FromString(FString::Printf(TEXT("%.2f"), N / 100.f)); });
		AddRow(Tab, Box, LOCTEXT("Invert", "INVERT LOOK Y"), LOCTEXT("InvertD", "Moving the mouse up looks down."), 0, 1, 1, false,
			[]() { return UAegisUserOptions::Get()->bInvertY ? 1 : 0; },
			[](int32 N) { UAegisUserOptions::Get()->bInvertY = N != 0; UAegisUserOptions::Save(); }, OnOff);
		AddRow(Tab, Box, LOCTEXT("ToggleAim", "AIM MODE"), LOCTEXT("ToggleAimD", "Hold or toggle the aim button."), 0, 1, 1, false,
			[]() { return Access()->bToggleAim ? 1 : 0; },
			[](int32 N) { Access()->bToggleAim = N != 0; SaveAccess(); },
			[](int32 N) { return N ? LOCTEXT("Toggle", "TOGGLE") : LOCTEXT("Hold", "HOLD"); });
		AddRow(Tab, Box, LOCTEXT("ToggleSlide", "SLIDE MODE"), LOCTEXT("ToggleSlideD", "Hold or toggle the slide button."), 0, 1, 1, false,
			[]() { return Access()->bToggleSlide ? 1 : 0; },
			[](int32 N) { Access()->bToggleSlide = N != 0; SaveAccess(); },
			[](int32 N) { return N ? LOCTEXT("Toggle", "TOGGLE") : LOCTEXT("Hold", "HOLD"); });
		AddRow(Tab, Box, LOCTEXT("HoldChrono", "CHRONO-REFLEX MODE"), LOCTEXT("HoldChronoD", "Toggle Chrono with one press, or keep it on only while the button is held."), 0, 1, 1, false,
			[]() { return Access()->bHoldChrono ? 1 : 0; },
			[](int32 N) { Access()->bHoldChrono = N != 0; SaveAccess(); },
			[](int32 N) { return N ? LOCTEXT("Hold", "HOLD") : LOCTEXT("Toggle", "TOGGLE"); });
		AddHeader(Box, LOCTEXT("HHelp", "GUIDANCE"));
		AddRow(Tab, Box, LOCTEXT("Objective", "OBJECTIVE MARKER"), LOCTEXT("ObjectiveD", "Shows where to go next on the HUD."), 0, 1, 1, false,
			[]() { return Access()->bObjectiveMarker ? 1 : 0; },
			[](int32 N) { Access()->bObjectiveMarker = N != 0; SaveAccess(); }, OnOff);
		AddRow(Tab, Box, LOCTEXT("BossCp", "BOSS PHASE CHECKPOINTS"), LOCTEXT("BossCpD", "A checkpoint at the start of each boss phase from phase 2 on (not on Zero Hour)."), 0, 1, 1, false,
			[]() { return Access()->bBossPhaseCheckpoints ? 1 : 0; },
			[](int32 N) { Access()->bBossPhaseCheckpoints = N != 0; SaveAccess(); }, OnOff);
	}
	else if (Tab == ETab::TabAccessibility)
	{
		AddHeader(Box, LOCTEXT("HSubs", "SUBTITLES"));
		AddRow(Tab, Box, LOCTEXT("Subs", "SUBTITLES"), LOCTEXT("SubsD", "Dialogue and radio subtitles."), 0, 1, 1, false,
			[]() { return Access()->bSubtitles ? 1 : 0; }, [](int32 N) { Access()->bSubtitles = N != 0; SaveAccess(); }, OnOff);
		AddRow(Tab, Box, LOCTEXT("SubSize", "SUBTITLE SIZE"), LOCTEXT("SubSizeD", "Text size of subtitles and captions."), 75, 200, 25, true,
			[]() { return Pct(Access()->SubtitleScale); }, [](int32 N) { Access()->SubtitleScale = N / 100.f; SaveAccess(); }, Percent);
		AddRow(Tab, Box, LOCTEXT("SubBg", "SUBTITLE BACKGROUND"), LOCTEXT("SubBgD", "Opacity of the box behind subtitles."), 0, 100, 5, true,
			[]() { return Pct(Access()->SubtitleBackgroundOpacity); }, [](int32 N) { Access()->SubtitleBackgroundOpacity = N / 100.f; SaveAccess(); }, Percent);
		AddRow(Tab, Box, LOCTEXT("Speaker", "SPEAKER NAMES"), LOCTEXT("SpeakerD", "Shows who is talking."), 0, 1, 1, false,
			[]() { return Access()->bSubtitleSpeakerNames ? 1 : 0; }, [](int32 N) { Access()->bSubtitleSpeakerNames = N != 0; SaveAccess(); }, OnOff);
		AddRow(Tab, Box, LOCTEXT("Captions", "SOUND CAPTIONS"), LOCTEXT("CaptionsD", "Important sounds as text with a direction arrow."), 0, 1, 1, false,
			[]() { return Access()->bSfxCaptions ? 1 : 0; }, [](int32 N) { Access()->bSfxCaptions = N != 0; SaveAccess(); }, OnOff);

		AddHeader(Box, LOCTEXT("HVisual", "VISUALS"));
		AddRow(Tab, Box, LOCTEXT("Colorblind", "COLOUR VISION"), LOCTEXT("ColorblindD", "Colour correction for colour blindness. Role icons are always shown in these modes."), 0, 3, 1, false,
			[]() { return int32(Access()->Colorblind); },
			[](int32 N) { Access()->Colorblind = EAegisColorblindMode(N); SaveAccess(); UAegisAccessibilityLibrary::ApplyColorblind(); },
			[](int32 N) { static const TCHAR* Names[] = { TEXT("OFF"), TEXT("DEUTERANOPIA"), TEXT("PROTANOPIA"), TEXT("TRITANOPIA") }; return FText::FromString(Names[FMath::Clamp(N, 0, 3)]); });
		AddRow(Tab, Box, LOCTEXT("RoleIcons", "ENEMY ROLE ICONS"), LOCTEXT("RoleIconsD", "Shape icons over enemies, so roles do not depend on colour."), 0, 1, 1, false,
			[]() { return Access()->bRoleIcons ? 1 : 0; }, [](int32 N) { Access()->bRoleIcons = N != 0; SaveAccess(); }, OnOff);
		AddRow(Tab, Box, LOCTEXT("Chromatic", "CHROMATIC ABERRATION"), LOCTEXT("ChromaticD", "Colour fringes at the screen edges (Chrono-Reflex)."), 0, 100, 5, true,
			[]() { return Pct(Access()->ChromaticScale); }, [](int32 N) { Access()->ChromaticScale = N / 100.f; SaveAccess(); }, Percent);
		AddRow(Tab, Box, LOCTEXT("Flicker", "REDUCE FLASHING"), LOCTEXT("FlickerD", "Fewer and softer flashes: hit-stop, muzzle, damage and visor static."), 0, 1, 1, false,
			[]() { return Access()->bReduceFlicker ? 1 : 0; }, [](int32 N) { Access()->bReduceFlicker = N != 0; SaveAccess(); }, OnOff);

		AddHeader(Box, LOCTEXT("HContent", "CONTENT AND PACE"));
		AddRow(Tab, Box, LOCTEXT("Speed", "GAME SPEED"), LOCTEXT("SpeedD", "Slows the whole game down. Only on Novice and Operator."), 50, 100, 5, true,
			[]() { return Pct(Access()->GameSpeed); },
			[Ctx](int32 N) { Access()->GameSpeed = N / 100.f; SaveAccess(); if (UObject* C = Ctx.Get()) { UAegisAccessibilityLibrary::ApplyGameSpeed(C); } },
			Percent,
			TAttribute<bool>::CreateLambda([Ctx]() { const UAegisDifficultyData* D = UAegisDifficultySubsystem::GetCurrentData(Ctx.Get()); return !D || D->bGameSpeedAllowed; }));
		AddRow(Tab, Box, LOCTEXT("Violence", "VIOLENCE FILTER"), LOCTEXT("ViolenceD", "No dismemberment; blood becomes sparks."), 0, 1, 1, false,
			[]() { return Access()->bViolenceFilter ? 1 : 0; }, [](int32 N) { Access()->bViolenceFilter = N != 0; SaveAccess(); }, OnOff);
		AddRow(Tab, Box, LOCTEXT("Profanity", "PROFANITY FILTER"), LOCTEXT("ProfanityD", "Masks strong language in subtitles."), 0, 1, 1, false,
			[]() { return Access()->bProfanityFilter ? 1 : 0; }, [](int32 N) { Access()->bProfanityFilter = N != 0; SaveAccess(); }, OnOff);
	}

	TSharedRef<SScrollBox> Scroll = SNew(SScrollBox)
		.ScrollBarVisibility(EVisibility::Collapsed)
		+ SScrollBox::Slot()[Box];
	Scrolls[Tab] = Scroll;
	return Scroll;
}

int32 SAegisSettingsPanel::GetRowCount(int32 Tab) const
{
	return Rows.IsValidIndex(Tab) ? Rows[Tab].Num() : 0;
}

void SAegisSettingsPanel::OnRowFocused(TWeakPtr<SAegisOptionRow> Row)
{
	if (TSharedPtr<SAegisOptionRow> R = Row.Pin())
	{
		CurrentDescription = R->GetDescription();
		if (Scrolls.IsValidIndex(CurrentTab) && Scrolls[CurrentTab].IsValid())
		{
			Scrolls[CurrentTab]->ScrollDescendantIntoView(R, true, EDescendantScrollDestination::IntoView, 40.f);
		}
		if (GEngine && GEngine->GameViewport) { PlaySound(GEngine->GameViewport->GetWorld(), ESound::Hover); }
	}
}

void SAegisSettingsPanel::ApplyVideo()
{
	if (UGameUserSettings* V = Video())
	{
		UAegisGpuFeatures::Apply();   // a quality preset also changes the render scale: DLSS takes its own back
		V->ApplySettings(false);
		V->SaveSettings();
	}
}

void SAegisSettingsPanel::FocusFirst()
{
	if (Rows.IsValidIndex(CurrentTab) && Rows[CurrentTab].Num() > 0)
	{
		FSlateApplication::Get().SetAllUserFocus(Rows[CurrentTab][0], EFocusCause::Navigation);
		if (Scrolls[CurrentTab].IsValid()) { Scrolls[CurrentTab]->ScrollToStart(); }
	}
}

void SAegisSettingsPanel::SetTab(int32 Tab)
{
	const int32 N = (Tab % ETab::TabCount + ETab::TabCount) % ETab::TabCount;
	if (N == CurrentTab) { return; }
	CurrentTab = N;
	if (GEngine && GEngine->GameViewport) { PlaySound(GEngine->GameViewport->GetWorld(), ESound::Change); }
	FocusFirst();
}

FReply SAegisSettingsPanel::OnKeyDown(const FGeometry& Geo, const FKeyEvent& Key)
{
	const FKey K = Key.GetKey();
	if (K == EKeys::Q || K == EKeys::Gamepad_LeftShoulder) { SetTab(CurrentTab - 1); return FReply::Handled(); }
	if (K == EKeys::E || K == EKeys::Gamepad_RightShoulder || K == EKeys::Tab) { SetTab(CurrentTab + 1); return FReply::Handled(); }
	return SCompoundWidget::OnKeyDown(Geo, Key);
}

#undef LOCTEXT_NAMESPACE
