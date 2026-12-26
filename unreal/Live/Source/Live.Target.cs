using UnrealBuildTool;
public class LiveTarget : TargetRules { public LiveTarget(TargetInfo T) : base(T) { Type = TargetType.Game; DefaultBuildSettings = BuildSettingsVersion.V6; IncludeOrderVersion = EngineIncludeOrderVersion.Latest; ExtraModuleNames.Add("Live"); } }
