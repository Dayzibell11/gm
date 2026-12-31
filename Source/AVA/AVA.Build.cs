using UnrealBuildTool;

public class AVA : ModuleRules
{
	public AVA(ReadOnlyTargetRules Target) : base(Target)
	{
		PCHUsage = PCHUsageMode.UseExplicitOrSharedPCHs;
		bUseUnity = false;
		PublicIncludePaths.Add(ModuleDirectory);
		PublicDependencyModuleNames.AddRange(new[] { "Core", "CoreUObject", "Engine", "InputCore", "EnhancedInput", "GameplayTags", "AIModule", "Slate", "SlateCore" });
		PrivateDependencyModuleNames.AddRange(new[] { "Json" });
	}
}
