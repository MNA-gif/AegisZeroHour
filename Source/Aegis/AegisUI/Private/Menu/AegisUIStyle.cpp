// GDD §12 Menus · shared front end look (see AegisUIStyle.h).

#include "Menu/AegisUIStyle.h"

#include "Engine/Font.h"
#include "Fonts/CompositeFont.h"
#include "HAL/PlatformTime.h"
#include "Kismet/GameplayStatics.h"
#include "Misc/Paths.h"
#include "Sound/SoundBase.h"

namespace AegisUI
{
	namespace
	{
		TSharedPtr<const FCompositeFont> MakeFont(const TCHAR* File)
		{
			const FString Path = FPaths::EngineContentDir() / TEXT("Slate/Fonts") / File;
			return MakeShared<FStandaloneCompositeFont>(NAME_None, Path, EFontHinting::Default, EFontLoadingPolicy::LazyLoad);
		}

		const TSharedPtr<const FCompositeFont>& FontCondensed() { static TSharedPtr<const FCompositeFont> F = MakeFont(TEXT("Roboto-BoldCondensed.ttf")); return F; }
		const TSharedPtr<const FCompositeFont>& FontRegular()   { static TSharedPtr<const FCompositeFont> F = MakeFont(TEXT("Roboto-Regular.ttf")); return F; }
		const TSharedPtr<const FCompositeFont>& FontLight()     { static TSharedPtr<const FCompositeFont> F = MakeFont(TEXT("Roboto-Light.ttf")); return F; }
		const TSharedPtr<const FCompositeFont>& FontMono()      { static TSharedPtr<const FCompositeFont> F = MakeFont(TEXT("DroidSansMono.ttf")); return F; }

		const TCHAR* SoundPath(ESound S)
		{
			switch (S)
			{
			case ESound::Hover:  return TEXT("/Game/Aegis/Audio/UI/SFX_UI_Hover.SFX_UI_Hover");
			case ESound::Select: return TEXT("/Game/Aegis/Audio/UI/SFX_UI_Select.SFX_UI_Select");
			case ESound::Back:   return TEXT("/Game/Aegis/Audio/UI/SFX_UI_Back.SFX_UI_Back");
			case ESound::Change: return TEXT("/Game/Aegis/Audio/UI/SFX_UI_Change.SFX_UI_Change");
			case ESound::Start:  return TEXT("/Game/Aegis/Audio/UI/SFX_UI_Start.SFX_UI_Start");
			case ESound::Boot:   return TEXT("/Game/Aegis/Audio/UI/SFX_UI_Boot.SFX_UI_Boot");
			}
			return TEXT("");
		}
	}

	UFont* HudFont()
	{
		// One runtime font out of the three faces: the canvas of the HUD draws only UFont objects, Slate takes it as well.
		static TStrongObjectPtr<UFont> Kept;
		static bool bTried = false;
		if (!bTried && IsInGameThread())
		{
			bTried = true;
			UFont* F = NewObject<UFont>(GetTransientPackage(), TEXT("AegisInterfaceFont"));
			F->FontCacheType = EFontCacheType::Runtime;
			for (const TCHAR* Face : { TEXT("Bold"), TEXT("SemiBold"), TEXT("Medium") })
			{
				const FString Path = FString::Printf(TEXT("/Game/Aegis/UI/Fonts/FF_Rajdhani_%s.FF_Rajdhani_%s"), Face, Face);
				if (UObject* Asset = LoadObject<UObject>(nullptr, *Path, nullptr, LOAD_NoWarn | LOAD_Quiet))
				{
					FTypefaceEntry& Entry = F->GetMutableInternalCompositeFont().DefaultTypeface.Fonts.AddDefaulted_GetRef();
					Entry.Name = Face;
					Entry.Font = FFontData(Asset);
				}
			}
			if (F->GetInternalCompositeFont().DefaultTypeface.Fonts.Num() > 0) { Kept.Reset(F); }
		}
		return Kept.Get();
	}

	FSlateFontInfo Heading(float Size, float LetterSpacing)
	{
		FSlateFontInfo F = HudFont() ? FSlateFontInfo(HudFont(), Size, TEXT("Bold")) : FSlateFontInfo(FontCondensed(), Size);
		F.LetterSpacing = FMath::RoundToInt(LetterSpacing);
		return F;
	}

	FSlateFontInfo Body(float Size)  { return FSlateFontInfo(FontRegular(), Size); }
	FSlateFontInfo Light(float Size) { return FSlateFontInfo(FontLight(), Size); }
	FSlateFontInfo Mono(float Size)  { return FSlateFontInfo(FontMono(), Size); }

	USoundBase* GetSound(ESound Sound)
	{
		// Loaded once and kept (TStrongObjectPtr keeps them alive across level changes).
		static TMap<uint8, TStrongObjectPtr<USoundBase>> Cache;
		if (const TStrongObjectPtr<USoundBase>* Found = Cache.Find(uint8(Sound))) { return Found->Get(); }
		USoundBase* Loaded = LoadObject<USoundBase>(nullptr, SoundPath(Sound), nullptr, LOAD_NoWarn | LOAD_Quiet);
		Cache.Add(uint8(Sound), TStrongObjectPtr<USoundBase>(Loaded));
		return Loaded;
	}

	void PlaySound(const UObject* WorldContext, ESound Sound)
	{
		if (!WorldContext) { return; }
		if (USoundBase* S = GetSound(Sound))
		{
			UGameplayStatics::PlaySound2D(WorldContext, S, 1.f, 1.f, 0.f, nullptr, nullptr, /*bIsUISound*/ true);
		}
	}

	double Now() { return FPlatformTime::Seconds(); }
}
