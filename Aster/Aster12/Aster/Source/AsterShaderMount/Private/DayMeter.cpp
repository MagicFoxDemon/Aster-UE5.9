#include "DayMeter.h"
#include "Engine/World.h"
#include "GlobalShader.h"
#include "Misc/ScopeLock.h"
#include "RenderingThread.h"
#include "RenderGraphBuilder.h"
#include "RenderGraphUtils.h"
#include "RHIGPUReadback.h"
#include "SceneRenderTargetParameters.h"
#include "SceneView.h"
#include "SceneViewExtension.h"
#include "ShaderParameterStruct.h"

class FAsterDayMeterCS : public FGlobalShader
{
public:
    DECLARE_GLOBAL_SHADER(FAsterDayMeterCS);
    SHADER_USE_PARAMETER_STRUCT(FAsterDayMeterCS, FGlobalShader);
    BEGIN_SHADER_PARAMETER_STRUCT(FParameters, )
        SHADER_PARAMETER_STRUCT_REF(FViewUniformShaderParameters, View)
        SHADER_PARAMETER_RDG_TEXTURE(Texture2D, DayColor)
        SHADER_PARAMETER_RDG_TEXTURE(Texture2D, DayPigment)
        SHADER_PARAMETER_RDG_TEXTURE(Texture2D, DayTag)
        SHADER_PARAMETER_RDG_TEXTURE(Texture2D, DayDepth)
        SHADER_PARAMETER(FVector3f, DayHeadA)
        SHADER_PARAMETER(FVector3f, DayHeadB)
        SHADER_PARAMETER_RDG_BUFFER_UAV(RWStructuredBuffer<float4>, DaySums)
    END_SHADER_PARAMETER_STRUCT()
    static bool ShouldCompilePermutation(const FGlobalShaderPermutationParameters& Parameters)
    {
        return IsFeatureLevelSupported(Parameters.Platform, ERHIFeatureLevel::SM5);
    }
};
IMPLEMENT_GLOBAL_SHADER(FAsterDayMeterCS, "/Aster/Private/DayMeter.usf", "DayMeterCS", SF_Compute);

namespace
{
    constexpr int32 SlotCount = 4;
    constexpr int32 Tiles = 32;
    constexpr uint32 SampleBytes = 2 * Tiles * sizeof(FVector4f);

    float FromDayTiles(const FVector4f* Data)
    {
        FVector4f T(0.f,0.f,0.f,0.f);
        for (int32 I=0; I<Tiles; ++I) T+=Data[I];
        if (T.Y+T.W < 28.f) return -1.f;
        const float FaceWeight = 0.65f*FMath::Min(1.f,T.Y/45.f);
        const float BodyWeight = 0.35f*FMath::Min(1.f,T.W/72.f);
        const float Mean = (FaceWeight*T.X/FMath::Max(1.f,T.Y) + BodyWeight*T.Z/FMath::Max(1.f,T.W))
                         / (FaceWeight+BodyWeight);
        const float Value = 0.25f*(FMath::Exp2(Mean)-1.f);
        return FMath::IsFinite(Value) ? Value : -1.f;
    }

    class FDayMeterExtension final : public FWorldSceneViewExtension
    {
    public:
        FDayMeterExtension(const FAutoRegister& Register, UWorld* World)
            : FWorldSceneViewExtension(Register, World) {}

        void UpdateOrigins(const FVector& A, const FVector& B)
        {
            HeadA=A;
            HeadB=B;
            bHasOrigins=true;
        }

        bool Read(float& A,float& B)
        {
            FScopeLock Guard(&Mutex);
            A=LatestA;
            B=LatestB;
            return A>=0.f || B>=0.f;
        }

        virtual void PrePostProcessPass_RenderThread(FRDGBuilder& GraphBuilder,
            const FSceneView& View, const FPostProcessingInputs&) override
        {
            if(!View.bIsGameView || View.bIsSceneCapture || View.bIsReflectionCapture ||
               View.bIsPlanarReflection || !View.Family || View.Family->Views.IsEmpty() ||
               View.Family->Views[0]!=&View || !View.ViewUniformBuffer.IsValid() ||
               View.GetFeatureLevel()<ERHIFeatureLevel::SM5) return;

            // Consume in submission order. A saturated ring skips sampling
            // instead of waiting on the GPU or flushing its command queue.
            while(Pending>0 && Ring[Oldest]->IsReady())
            {
                const FVector4f* Data=static_cast<const FVector4f*>(Ring[Oldest]->Lock(SampleBytes));
                if(Data)
                {
                    const float A=FromDayTiles(Data);
                    const float B=FromDayTiles(Data+Tiles);
                    Ring[Oldest]->Unlock();
                    FScopeLock Guard(&Mutex);
                    LatestA=A;
                    LatestB=B;
                }
                Oldest=(Oldest+1)%SlotCount;
                --Pending;
            }
            if(Pending==SlotCount || !bHasOrigins) return;
            const auto SceneUB=CreateSceneTextureUniformBuffer(GraphBuilder,View,
                ESceneTextureSetupMode::SceneColor | ESceneTextureSetupMode::SceneDepth |
                ESceneTextureSetupMode::GBufferC | ESceneTextureSetupMode::GBufferD);
            if(!SceneUB) return;
            const auto* Inputs=SceneUB->GetContents();
            if(!Inputs->SceneColorTexture || !Inputs->GBufferCTexture ||
               !Inputs->GBufferDTexture || !Inputs->SceneDepthTexture) return;
            FRDGBufferRef Result=GraphBuilder.CreateBuffer(
                FRDGBufferDesc::CreateStructuredDesc(sizeof(FVector4f),2*Tiles),TEXT("Aster.DayMeterTiles"));
            auto* P=GraphBuilder.AllocParameters<FAsterDayMeterCS::FParameters>();
            P->View=View.ViewUniformBuffer;
            P->DayColor=Inputs->SceneColorTexture;
            P->DayPigment=Inputs->GBufferCTexture;
            P->DayTag=Inputs->GBufferDTexture;
            P->DayDepth=Inputs->SceneDepthTexture;
            P->DayHeadA=FVector3f(HeadA+View.ViewMatrices.GetPreViewTranslation());
            P->DayHeadB=FVector3f(HeadB+View.ViewMatrices.GetPreViewTranslation());
            P->DaySums=GraphBuilder.CreateUAV(Result);
            TShaderMapRef<FAsterDayMeterCS> Shader(GetGlobalShaderMap(View.GetFeatureLevel()));
            FComputeShaderUtils::AddPass(GraphBuilder,RDG_EVENT_NAME("Aster.DayMeter"),Shader,P,FIntVector(4,4,2));
            auto& Next=Ring[(Oldest+Pending)%SlotCount];
            if(!Next) Next=MakeUnique<FRHIGPUBufferReadback>(FName(TEXT("Aster.DayMeterReadback")));
            Next->ResetReady();
            AddEnqueueCopyPass(GraphBuilder,Next.Get(),Result,SampleBytes);
            ++Pending;
        }
    private:
        TUniquePtr<FRHIGPUBufferReadback> Ring[SlotCount];
        int32 Oldest=0;
        int32 Pending=0;
        FVector HeadA=FVector::ZeroVector, HeadB=FVector::ZeroVector;
        bool bHasOrigins=false;
        FCriticalSection Mutex;
        float LatestA=-1.f, LatestB=-1.f;
    };

    TSharedPtr<FDayMeterExtension,ESPMode::ThreadSafe> DayExtension;
}

void StartDayMeter(UWorld* World)
{
    check(IsInGameThread());
    DayExtension.Reset();
    if(World && World->IsGameWorld())
        DayExtension=FSceneViewExtensions::NewExtension<FDayMeterExtension>(World);
}

void StopDayMeter()
{
    check(IsInGameThread());
    DayExtension.Reset();
}

void SetDayMeterOrigins(const FVector& A, const FVector& B)
{
    check(IsInGameThread());
    if(!DayExtension) return;
    // Queue each origin update before the matching world frame; a shared
    // game/render-thread position can be a frame ahead at a fast doorway.
    auto Extension=DayExtension;
    ENQUEUE_RENDER_COMMAND(AsterDayMeterOriginUpdate)(
        [Extension,A,B](FRHICommandListImmediate&)
        {
            Extension->UpdateOrigins(A,B);
        });
}

bool ReadDayMeter(float& A,float& B)
{
    check(IsInGameThread());
    A=B=-1.f;
    return DayExtension.IsValid() && DayExtension->Read(A,B);
}
