using UnrealBuildTool;
public class AsterTarget : TargetRules
{
    public AsterTarget(TargetInfo Target) : base(Target)
    {
        Type = TargetType.Game;
        DefaultBuildSettings = BuildSettingsVersion.V8;
        IncludeOrderVersion = EngineIncludeOrderVersion.Unreal5_9;
        ExtraModuleNames.AddRange(new [] { "Aster", "AsterShaderMount" });
    }
}
