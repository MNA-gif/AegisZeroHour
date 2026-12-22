// GDD §19.10 NVIDIA DLSS and Reflex · UAegisGpuFeatures (see header).

#include "Data/AegisGpuFeatures.h"

#include "Data/AegisUserOptions.h"
#include "Engine/Engine.h"
#include "GameFramework/GameUserSettings.h"
#include "UObject/StructOnScope.h"

#define LOCTEXT_NAMESPACE "AegisGpu"

namespace
{
	const TCHAR* DLSSClass = TEXT("/Script/DLSSBlueprint.DLSSLibrary");
	const TCHAR* ReflexClass = TEXT("/Script/Reflex.ReflexBlueprintLibrary");

	/** One call of a static function of a plugin that may not be there. Parameters are set and read by name. */
	struct FPluginCall
	{
		FPluginCall(const TCHAR* ClassPath, const TCHAR* Name)
		{
			Class = FindObject<UClass>(nullptr, ClassPath);
			Function = Class ? Class->FindFunctionByName(Name) : nullptr;
			if (Function) { Params = MakeUnique<FStructOnScope>(Function); }
		}

		bool IsValid() const { return Function != nullptr; }

		FPluginCall& Set(const TCHAR* Name, int64 Value)
		{
			if (FProperty* P = Find(Name))
			{
				void* At = P->ContainerPtrToValuePtr<void>(Params->GetStructMemory());
				if (FBoolProperty* B = CastField<FBoolProperty>(P)) { B->SetPropertyValue(At, Value != 0); }
				else if (FEnumProperty* E = CastField<FEnumProperty>(P)) { E->GetUnderlyingProperty()->SetIntPropertyValue(At, Value); }
				else if (FNumericProperty* N = CastField<FNumericProperty>(P)) { N->SetIntPropertyValue(At, Value); }
			}
			return *this;
		}

		FPluginCall& Set(const TCHAR* Name, const FVector2D& Value)
		{
			FStructProperty* P = CastField<FStructProperty>(Find(Name));
			if (P && P->Struct == TBaseStructure<FVector2D>::Get()) { *P->ContainerPtrToValuePtr<FVector2D>(Params->GetStructMemory()) = Value; }
			return *this;
		}

		FPluginCall& Call()
		{
			if (Function) { Class->GetDefaultObject()->ProcessEvent(Function, Params->GetStructMemory()); }
			return *this;
		}

		double Get(const TCHAR* Name = TEXT("ReturnValue")) const
		{
			const FProperty* P = Find(Name);
			if (!P) { return 0.0; }
			const void* At = P->ContainerPtrToValuePtr<void>(Params->GetStructMemory());
			if (const FBoolProperty* B = CastField<FBoolProperty>(P)) { return B->GetPropertyValue(At) ? 1.0 : 0.0; }
			if (const FEnumProperty* E = CastField<FEnumProperty>(P)) { return double(E->GetUnderlyingProperty()->GetSignedIntPropertyValue(At)); }
			if (const FNumericProperty* N = CastField<FNumericProperty>(P)) { return N->IsFloatingPoint() ? N->GetFloatingPointPropertyValue(At) : double(N->GetSignedIntPropertyValue(At)); }
			return 0.0;
		}

	private:
		FProperty* Find(const TCHAR* Name) const { return Function ? Function->FindPropertyByName(Name) : nullptr; }

		UClass* Class = nullptr;
		UFunction* Function = nullptr;
		TUniquePtr<FStructOnScope> Params;
	};

	/** The plugin's mode enum by name, so a new entry in a later version does not shift our choice. */
	int64 PluginMode(EAegisUpscaler Mode)
	{
		static const TCHAR* Names[] = { TEXT("Off"), TEXT("DLAA"), TEXT("Quality"), TEXT("Balanced"), TEXT("Performance"), TEXT("UltraPerformance") };
		const UEnum* Enum = FindObject<UEnum>(nullptr, TEXT("/Script/DLSSBlueprint.UDLSSMode"));
		const int64 Value = Enum ? Enum->GetValueByNameString(Names[FMath::Clamp(int32(Mode), 0, 5)]) : INDEX_NONE;
		return Value == INDEX_NONE ? 0 : Value;
	}

	UGameUserSettings* Video() { return GEngine ? GEngine->GetGameUserSettings() : nullptr; }

	float CurrentScale()
	{
		float Normalized = 1.f, Current = 100.f, Min = 0.f, Max = 100.f;
		if (UGameUserSettings* V = Video()) { V->GetResolutionScaleInformationEx(Normalized, Current, Min, Max); }
		return Current > 1.f ? Current : 100.f;   // 0 = never set = native
	}
}

bool UAegisGpuFeatures::IsDLSSAvailable()
{
	return FPluginCall(DLSSClass, TEXT("IsDLSSSupported")).Call().Get() > 0.0;
}

bool UAegisGpuFeatures::IsReflexAvailable()
{
	return FPluginCall(ReflexClass, TEXT("GetReflexAvailable")).Call().Get() > 0.0;
}

FText UAegisGpuFeatures::GetDLSSProblem()
{
	FPluginCall Query(DLSSClass, TEXT("QueryDLSSSupport"));
	if (!Query.IsValid()) { return LOCTEXT("NoPlugin", "The NVIDIA DLSS plugin is not installed: TSR is used."); }
	// UDLSSSupport: 0 supported, 2 wrong GPU, 3 old driver, 4 old Windows.
	switch (int32(Query.Call().Get()))
	{
	case 0: return FText::GetEmpty();
	case 2: return LOCTEXT("NoRtx", "DLSS needs an NVIDIA RTX graphics card: TSR is used.");
	case 3: return LOCTEXT("OldDriver", "Update the NVIDIA driver to use DLSS. Until then TSR is used.");
	case 4: return LOCTEXT("OldWindows", "This Windows version is too old for DLSS: TSR is used.");
	default: return LOCTEXT("NoDlss", "DLSS cannot run on this PC: TSR is used.");
	}
}

EAegisUpscaler UAegisGpuFeatures::GetUpscaler()
{
	const EAegisUpscaler Saved = EAegisUpscaler(FMath::Clamp(UAegisUserOptions::Get()->Upscaler, 0, int32(EAegisUpscaler::DLSSUltraPerformance)));
	return Saved != EAegisUpscaler::TSR && IsDLSSAvailable() ? Saved : EAegisUpscaler::TSR;
}

void UAegisGpuFeatures::SetUpscaler(EAegisUpscaler Mode)
{
	UAegisUserOptions* O = UAegisUserOptions::Get();
	// DLSS brings its own render resolution; the player's own scale for TSR is kept for the way back.
	if (GetUpscaler() == EAegisUpscaler::TSR) { O->TsrScale = CurrentScale(); }
	O->Upscaler = int32(Mode);
	UAegisUserOptions::Save();
	if (UGameUserSettings* V = Video(); V && GetUpscaler() == EAegisUpscaler::TSR) { V->SetResolutionScaleValueEx(FMath::Clamp(O->TsrScale, 25.f, 100.f)); }
	Apply();
}

float UAegisGpuFeatures::GetUpscalerScreenPercentage(EAegisUpscaler Mode)
{
	if (Mode == EAegisUpscaler::TSR) { return CurrentScale(); }
	const UGameUserSettings* V = Video();
	const FIntPoint Screen = V ? V->GetScreenResolution() : FIntPoint(1920, 1080);
	FPluginCall Info(DLSSClass, TEXT("GetDLSSModeInformation"));
	Info.Set(TEXT("DLSSMode"), PluginMode(Mode)).Set(TEXT("ScreenResolution"), FVector2D(Screen)).Call();
	const double Optimal = Info.Get(TEXT("OptimalScreenPercentage"));
	return Optimal > 1.0 ? float(Optimal) : 100.f;
}

EAegisReflex UAegisGpuFeatures::GetReflex()
{
	return EAegisReflex(FMath::Clamp(UAegisUserOptions::Get()->ReflexMode, 0, int32(EAegisReflex::OnBoost)));
}

void UAegisGpuFeatures::SetReflex(EAegisReflex Mode)
{
	UAegisUserOptions::Get()->ReflexMode = int32(Mode);
	UAegisUserOptions::Save();
	Apply();
}

float UAegisGpuFeatures::GetLatencyMs()
{
	return float(FPluginCall(ReflexClass, TEXT("GetGameToRenderLatencyInMs")).Call().Get());
}

void UAegisGpuFeatures::Apply()
{
	const EAegisUpscaler Mode = GetUpscaler();
	FPluginCall(DLSSClass, TEXT("EnableDLSS")).Set(TEXT("bEnabled"), Mode != EAegisUpscaler::TSR).Call();
	if (UGameUserSettings* V = Video(); V && Mode != EAegisUpscaler::TSR)
	{
		V->SetResolutionScaleValueEx(GetUpscalerScreenPercentage(Mode));
		V->ApplyNonResolutionSettings();
	}
	// EReflexMode: 0 off, 1 on, 3 on + boost.
	static const int32 Flags[] = { 0, 1, 3 };
	if (IsReflexAvailable()) { FPluginCall(ReflexClass, TEXT("SetReflexMode")).Set(TEXT("Mode"), Flags[int32(GetReflex())]).Call(); }
}

#undef LOCTEXT_NAMESPACE
