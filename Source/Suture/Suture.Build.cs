using UnrealBuildTool;

public class Suture : ModuleRules
{
	public Suture(ReadOnlyTargetRules Target) : base(Target)
	{
		PCHUsage = PCHUsageMode.UseExplicitOrSharedPCHs;
		// Files are compiled one by one: grouped together, their local names collide.
		bUseUnity = false;
		PublicIncludePaths.Add(ModuleDirectory);
		PublicDependencyModuleNames.AddRange(new string[] {
			"Core", "CoreUObject", "Engine", "InputCore", "EnhancedInput", "AIModule", "NavigationSystem",
			"Slate", "SlateCore", "UMG", "ApplicationCore", "OnlineSubsystem", "OnlineSubsystemUtils", "RHI", "RenderCore", "AudioMixer", "MoviePlayer", "ProceduralMeshComponent"
		});
	}
}
