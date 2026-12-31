using UnrealBuildTool;
public class Aster : ModuleRules
{
    public Aster(ReadOnlyTargetRules target) : base(target)
    {
        PCHUsage = PCHUsageMode.UseExplicitOrSharedPCHs;
        PublicDependencyModuleNames.AddRange(new [] {"Core", "CoreUObject", "Engine", "InputCore", "RHI", "RenderCore", "AsterShaderMount"});
    }
}
