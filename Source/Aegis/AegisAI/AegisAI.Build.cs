// GDD §14.2 Modules · AegisAI: Enemy controller, StateTree tasks, EQS tests, attack tokens, AI Director, detection

using UnrealBuildTool;

public class AegisAI : ModuleRules
{
	public AegisAI(ReadOnlyTargetRules Target) : base(Target)
	{
		PCHUsage = PCHUsageMode.UseExplicitOrSharedPCHs;

		PublicDependencyModuleNames.AddRange(new string[] { "Core", "CoreUObject", "Engine", "GameplayTags", "AIModule", "NavigationSystem", "StateTreeModule", "GameplayStateTreeModule", "AegisCore", "AegisGameplay" });

		PrivateDependencyModuleNames.AddRange(new string[] {  });
	}
}
