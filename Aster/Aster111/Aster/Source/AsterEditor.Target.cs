using UnrealBuildTool;
public class AsterEditorTarget : TargetRules
{
    public AsterEditorTarget(TargetInfo Target) : base(Target)
    {
        Type = TargetType.Editor;
        DefaultBuildSettings = BuildSettingsVersion.V8;
        IncludeOrderVersion = EngineIncludeOrderVersion.Unreal5_9;
        ExtraModuleNames.AddRange(new [] { "Aster", "AsterShaderMount" });
    }
}
