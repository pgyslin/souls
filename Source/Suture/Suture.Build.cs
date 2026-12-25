using UnrealBuildTool;

public class Suture : ModuleRules
{
	public Suture(ReadOnlyTargetRules Target) : base(Target)
	{
		PCHUsage = PCHUsageMode.UseExplicitOrSharedPCHs;
		PublicIncludePaths.Add(ModuleDirectory);
		PublicDependencyModuleNames.AddRange(new string[] {
			"Core", "CoreUObject", "Engine", "InputCore", "EnhancedInput", "AIModule", "NavigationSystem",
			"Slate", "SlateCore", "UMG", "ApplicationCore", "OnlineSubsystem", "OnlineSubsystemUtils", "RHI", "RenderCore", "AudioMixer", "MoviePlayer", "ProceduralMeshComponent"
		});
	}
}
