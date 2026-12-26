using UnrealBuildTool;
public class Live : ModuleRules { public Live(ReadOnlyTargetRules T) : base(T) { PCHUsage = PCHUsageMode.UseExplicitOrSharedPCHs; PublicDependencyModuleNames.AddRange(new string[] { "Core", "CoreUObject", "Engine", "InputCore", "Sockets", "Networking", "RHI", "RenderCore" }); } }
