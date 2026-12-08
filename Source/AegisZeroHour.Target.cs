// GDD §14.2 Modules

using UnrealBuildTool;
using System.Collections.Generic;

public class AegisZeroHourTarget : TargetRules
{
	public AegisZeroHourTarget(TargetInfo Target) : base(Target)
	{
		Type = TargetType.Game;
		DefaultBuildSettings = BuildSettingsVersion.V7;
		IncludeOrderVersion = EngineIncludeOrderVersion.Unreal5_8;
		ExtraModuleNames.Add("AegisCore");
		ExtraModuleNames.Add("AegisGameplay");
		ExtraModuleNames.Add("AegisAI");
		ExtraModuleNames.Add("AegisUI");
	}
}
