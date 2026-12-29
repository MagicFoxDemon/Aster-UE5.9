// Project-scoped shader source routing. No writes to the stock installation.
#include "CoreMinimal.h"
#include "Modules/ModuleManager.h"
#include "ShaderCore.h"
#include "Misc/Paths.h"
#include "Misc/CommandLine.h"
#include "Misc/Parse.h"
#include "HAL/PlatformProperties.h"
#include "Runtime/Launch/Resources/Version.h"

class FAsterShaderMount final : public IModuleInterface
{
public:
    virtual void StartupModule() override
    {
        // Global shader registration also needs to resolve in stock comparison runs.
        if (!FPlatformProperties::RequiresCookedData())
        {
            const FString MeterRoot=FPaths::ConvertRelativePathToFull(FPaths::ProjectDir()/TEXT("Shaders"));
            AddShaderSourceDirectoryMapping(TEXT("/Aster"),MeterRoot);
        }
        if (FPlatformProperties::RequiresCookedData() || FParse::Param(FCommandLine::Get(), TEXT("AsterVanilla")))
        {
            return;
        }
#if ENGINE_MAJOR_VERSION != 5 || ENGINE_MINOR_VERSION != 9 || ENGINE_PATCH_VERSION != 0
        UE_LOG(LogTemp, Fatal, TEXT("Aster requires a new shader comparison before changing the engine release."));
#else
        FString Dir = FPaths::ConvertRelativePathToFull(FPaths::ProjectDir() / TEXT("../ShaderMirror/Private"));
        FPaths::NormalizeDirectoryName(Dir);
        FPaths::CollapseRelativeDirectories(Dir);
        if (!FPaths::FileExists(Dir / TEXT("AsterNocturne.ush")) || !FPaths::FileExists(Dir / TEXT("AsterLighting.ush")) || !FPaths::FileExists(Dir / TEXT("DeferredLightingCommon.ush")))
        {
            UE_LOG(LogTemp, Fatal, TEXT("Aster shader sources missing. Run Tools/sync_shaders.py first."));
        }
        const FString Prefix(TEXT("/Engine/Private"));
        if (AllShaderSourceDirectoryMappings().Contains(Prefix))
        {
            UE_LOG(LogTemp, Fatal, TEXT("An existing module already registered /Engine/Private."));
        }
        AddShaderSourceDirectoryMapping(Prefix, Dir);
        const FString Resolved = GetShaderSourceFilePath(Prefix / TEXT("DeferredLightingCommon.ush"));
        if (!FPaths::IsSamePath(Resolved, Dir / TEXT("DeferredLightingCommon.ush")))
        {
            UE_LOG(LogTemp, Fatal, TEXT("Aster deferred lighting shader mapping failed."));
        }
        UE_LOG(LogTemp, Display, TEXT("ASTER_SHADER_MOUNT_OK %s"), *Resolved);
#endif
    }
};
IMPLEMENT_MODULE(FAsterShaderMount, AsterShaderMount)
