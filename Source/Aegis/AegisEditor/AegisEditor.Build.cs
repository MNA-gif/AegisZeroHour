// GDD §14.2 Modules · AegisEditor: Editor-only tools: level validation, collectible counter, economy report

using UnrealBuildTool;

public class AegisEditor : ModuleRules
{
	public AegisEditor(ReadOnlyTargetRules Target) : base(Target)
	{
		PCHUsage = PCHUsageMode.UseExplicitOrSharedPCHs;

		PublicDependencyModuleNames.AddRange(new string[] { "Core", "CoreUObject", "Engine", "AegisCore", "AegisGameplay", "AegisAI" });

		PrivateDependencyModuleNames.AddRange(new string[] { "UnrealEd", "Slate", "SlateCore", "PhysicsUtilities", "MeshUtilities", "MeshUtilitiesCommon", "AssetRegistry", "PhysicsCore" });
	}
}
