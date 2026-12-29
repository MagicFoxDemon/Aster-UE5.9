using UnrealBuildTool;

public class AsterShaderMount : ModuleRules
{
    public AsterShaderMount(ReadOnlyTargetRules Target) : base(Target)
    {
        PCHUsage = PCHUsageMode.UseExplicitOrSharedPCHs;
        PublicDependencyModuleNames.Add("Core");
        PrivateDependencyModuleNames.AddRange(new [] { "CoreUObject", "Engine", "RenderCore", "RHI", "Renderer" });
    }
}
