using UnrealBuildTool;
public class LiveEditorTarget : TargetRules { public LiveEditorTarget(TargetInfo T) : base(T) { Type = TargetType.Editor; DefaultBuildSettings = BuildSettingsVersion.V6; IncludeOrderVersion = EngineIncludeOrderVersion.Latest; ExtraModuleNames.Add("Live"); } }
