// GDD §14.2 Modules · AegisCore: Game mode, player state, save system, subsystems, helper libraries

using UnrealBuildTool;

public class AegisCore : ModuleRules
{
	public AegisCore(ReadOnlyTargetRules Target) : base(Target)
	{
		PCHUsage = PCHUsageMode.UseExplicitOrSharedPCHs;

		PublicDependencyModuleNames.AddRange(new string[] { "Core", "CoreUObject", "Engine", "InputCore", "EnhancedInput", "GameplayTags" });

		PrivateDependencyModuleNames.AddRange(new string[] {  });
	}
}
