using UnrealBuildTool;
public class AsterShaderMount : ModuleRules
{
    public AsterShaderMount(ReadOnlyTargetRules Target) : base(Target)
    {
        PCHUsage = PCHUsageMode.UseExplicitOrSharedPCHs;
        PrivateDependencyModuleNames.AddRange(new [] { "Core", "RenderCore" });
    }
}
