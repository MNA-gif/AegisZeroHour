// GDD §14.2 Modules · AegisGameplay: Character, movement component, GAS (abilities, attribute sets, effects), weapons, loot, interaction

using UnrealBuildTool;

public class AegisGameplay : ModuleRules
{
	public AegisGameplay(ReadOnlyTargetRules Target) : base(Target)
	{
		PCHUsage = PCHUsageMode.UseExplicitOrSharedPCHs;

		PublicDependencyModuleNames.AddRange(new string[] { "Core", "CoreUObject", "Engine", "InputCore", "EnhancedInput", "GameplayTags", "GameplayAbilities", "GameplayTasks", "StateTreeModule", "DeveloperSettings", "Niagara", "PhysicsCore", "AegisCore" });

		PrivateDependencyModuleNames.AddRange(new string[] { "AssetRegistry", "AIModule", "NavigationSystem", "ProceduralMeshComponent", "Slate", "SlateCore" });
	}
}
