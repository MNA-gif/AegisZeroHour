// GDD §14.2 Modules · AegisUI: HUD, CommonUI menus, workbench screen, subtitles

using UnrealBuildTool;

public class AegisUI : ModuleRules
{
	public AegisUI(ReadOnlyTargetRules Target) : base(Target)
	{
		PCHUsage = PCHUsageMode.UseExplicitOrSharedPCHs;

		PublicDependencyModuleNames.AddRange(new string[] { "Core", "CoreUObject", "Engine", "GameplayTags", "UMG", "CommonUI", "CommonInput", "AegisCore", "AegisGameplay", "GameplayAbilities" });

		PrivateDependencyModuleNames.AddRange(new string[] { "RenderCore", "Slate", "SlateCore", "InputCore", "MoviePlayer", "DeveloperSettings", "AssetRegistry" });
	}
}
