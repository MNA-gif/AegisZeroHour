// GDD §14.2 Modules

using UnrealBuildTool;
using System.Collections.Generic;

public class AegisZeroHourEditorTarget : TargetRules
{
	public AegisZeroHourEditorTarget(TargetInfo Target) : base(Target)
	{
		Type = TargetType.Editor;
		DefaultBuildSettings = BuildSettingsVersion.V7;
		IncludeOrderVersion = EngineIncludeOrderVersion.Unreal5_8;
		ExtraModuleNames.Add("AegisCore");
		ExtraModuleNames.Add("AegisGameplay");
		ExtraModuleNames.Add("AegisAI");
		ExtraModuleNames.Add("AegisUI");
		ExtraModuleNames.Add("AegisEditor");
	}
}
