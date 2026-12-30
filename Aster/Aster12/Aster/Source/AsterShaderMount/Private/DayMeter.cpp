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
        SHADER_PARAMETER_RDG_TEXTURE(Texture2D, DayNormal)
        SHADER_PARAMETER_RDG_TEXTURE(Texture2D, DayModel)
        SHADER_PARAMETER_RDG_TEXTURE(Texture2D, DayPigment)
        SHADER_PARAMETER_RDG_TEXTURE(Texture2D, DayTag)
        SHADER_PARAMETER(uint32, DayCount)
        SHADER_PARAMETER_RDG_BUFFER_UAV(RWStructuredBuffer<uint4>, DaySums)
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
    constexpr int32 MaxOwners = 4095;
    struct FDayBin
    {
        uint32 FaceSum, FaceCount, SkinSum, SkinCount;
    };
    static_assert(sizeof(FDayBin) == 16);

    float FromDayBin(const FDayBin& T)
    {
        if (T.FaceCount + T.SkinCount < 28u) return -1.f;
        const float Faces = float(T.FaceCount);
        const float Skin = float(T.SkinCount);
        const float FaceWeight = .65f * FMath::Min(1.f, Faces/45.f);
        const float SkinWeight = .35f * FMath::Min(1.f, Skin/72.f);
        const float Mean = (FaceWeight * float(T.FaceSum)/FMath::Max(1.f, Faces)
                          + SkinWeight * float(T.SkinSum)/FMath::Max(1.f, Skin))
                         / (4096.f * (FaceWeight + SkinWeight));
        const float Value = .25f * (FMath::Exp2(Mean)-1.f);
        return FMath::IsFinite(Value) ? Value : -1.f;
    }

    struct FDaySlot
    {
        TUniquePtr<FRHIGPUBufferReadback> Readback;
        uint32 Epoch = 0;
        int32 Count = 0;
        uint32 Bytes() const { return uint32(Count) * uint32(sizeof(FDayBin)); }
    };

    class FDayMeterExtension final : public FWorldSceneViewExtension
    {
    public:
        FDayMeterExtension(const FAutoRegister& Register, UWorld* World)
            : FWorldSceneViewExtension(Register, World) {}

        void SetRosterRT(int32 Count, uint32 Epoch)
        {
            RenderCount = Count;
            RenderEpoch = Epoch;
        }

        bool Consume(TArray<float>& Out, int32 Count, uint32 Epoch)
        {
            FScopeLock Guard(&Mutex);
            if (Latest.Num() != Count || LatestEpoch != Epoch || Count <= 0) return false;
            Swap(Out, Latest);
            Latest.Reset();
            return true;
        }

        virtual void PrePostProcessPass_RenderThread(FRDGBuilder& GraphBuilder,
            const FSceneView& View, const FPostProcessingInputs&) override
        {
            if (!View.bIsGameView || View.bIsSceneCapture || View.bIsReflectionCapture ||
                View.bIsPlanarReflection || !View.Family || View.Family->Views.IsEmpty() ||
                View.Family->Views[0] != &View || !View.ViewUniformBuffer.IsValid() ||
                View.GetFeatureLevel() < ERHIFeatureLevel::SM5) return;

            // Every pending copy carries its own byte count and ID generation.
            // The render thread never waits on a GPU fence or scans all pixels per actor.
            while (Pending && Ring[Oldest].Readback->IsReady())
            {
                FDaySlot& Slot = Ring[Oldest];
                if (Slot.Epoch == RenderEpoch && Slot.Count == RenderCount)
                {
                    const FDayBin* Data = static_cast<const FDayBin*>(Slot.Readback->Lock(Slot.Bytes()));
                    if (Data)
                    {
                        Scratch.SetNumUninitialized(Slot.Count);
                        for (int32 I=0; I<Slot.Count; ++I) Scratch[I] = FromDayBin(Data[I]);
                        Slot.Readback->Unlock();
                        FScopeLock Guard(&Mutex);
                        Swap(Scratch, Latest);
                        LatestEpoch = Slot.Epoch;
                    }
                }
                Oldest = (Oldest+1) % SlotCount;
                --Pending;
            }
            if (Pending == SlotCount || RenderCount == 0) return;
            const auto SceneUB = CreateSceneTextureUniformBuffer(GraphBuilder, View,
                ESceneTextureSetupMode::SceneColor | ESceneTextureSetupMode::GBufferA | ESceneTextureSetupMode::GBufferB |
                ESceneTextureSetupMode::GBufferC | ESceneTextureSetupMode::GBufferD);
            if (!SceneUB) return;
            const auto* Inputs = SceneUB->GetContents();
            if (!Inputs->SceneColorTexture || !Inputs->GBufferATexture || !Inputs->GBufferBTexture ||
                !Inputs->GBufferDTexture || !Inputs->GBufferCTexture) return;

            FRDGBufferRef Result = GraphBuilder.CreateBuffer(
                FRDGBufferDesc::CreateStructuredDesc(sizeof(FDayBin), RenderCount), TEXT("Aster.DayMeterBins"));
            auto* P = GraphBuilder.AllocParameters<FAsterDayMeterCS::FParameters>();
            P->View = View.ViewUniformBuffer;
            P->DayColor = Inputs->SceneColorTexture;
            P->DayNormal = Inputs->GBufferATexture;
            P->DayModel = Inputs->GBufferBTexture;
            P->DayPigment = Inputs->GBufferCTexture;
            P->DayTag = Inputs->GBufferDTexture;
            P->DayCount = uint32(RenderCount);
            P->DaySums = GraphBuilder.CreateUAV(Result);
            AddClearUAVPass(GraphBuilder, P->DaySums, 0u);
            TShaderMapRef<FAsterDayMeterCS> Shader(GetGlobalShaderMap(View.GetFeatureLevel()));
            FComputeShaderUtils::AddPass(GraphBuilder, RDG_EVENT_NAME("Aster.DayMeter"), Shader, P, FIntVector(16,16,1));

            FDaySlot& Next = Ring[(Oldest+Pending) % SlotCount];
            if (!Next.Readback)
                Next.Readback = MakeUnique<FRHIGPUBufferReadback>(FName(TEXT("Aster.DayMeterReadback")));
            Next.Epoch = RenderEpoch;
            Next.Count = RenderCount;
            Next.Readback->ResetReady();
            AddEnqueueCopyPass(GraphBuilder, Next.Readback.Get(), Result, Next.Bytes());
            ++Pending;
        }
    private:
        FDaySlot Ring[SlotCount];
        int32 Oldest = 0, Pending = 0, RenderCount = 0;
        uint32 RenderEpoch = 0;
        TArray<float> Scratch;
        FCriticalSection Mutex;
        TArray<float> Latest;
        uint32 LatestEpoch = 0;
    };

    TSharedPtr<FDayMeterExtension, ESPMode::ThreadSafe> DayExtension;
    int32 GameCount = 0;
    uint32 GameEpoch = 0;
}

void StartDayMeter(UWorld* World)
{
    check(IsInGameThread());
    StopDayMeter();
    if (World && World->IsGameWorld())
        DayExtension = FSceneViewExtensions::NewExtension<FDayMeterExtension>(World);
}

void StopDayMeter()
{
    check(IsInGameThread());
    GameCount = 0;
    GameEpoch = 0;
    if (!DayExtension) return;
    // Keep pending graph copies alive through already queued render work.
    auto Retiring = MoveTemp(DayExtension);
    ENQUEUE_RENDER_COMMAND(AsterDayMeterStop)(
        [Retiring](FRHICommandListImmediate&)
        {
            Retiring->SetRosterRT(0, 0);
        });
}

void SetDayMeterRoster(int32 Count, uint32 Epoch)
{
    check(IsInGameThread());
    if (!DayExtension) return;
    Count = FMath::Clamp(Count, 0, MaxOwners);
    if (GameCount == Count && GameEpoch == Epoch) return;
    GameCount = Count;
    GameEpoch = Epoch;
    auto Extension = DayExtension;
    ENQUEUE_RENDER_COMMAND(AsterDayMeterRosterUpdate)(
        [Extension, Count, Epoch](FRHICommandListImmediate&)
        {
            Extension->SetRosterRT(Count, Epoch);
        });
}

bool ReadDayMeterRoster(TArray<float>& Out, uint32 Epoch)
{
    check(IsInGameThread());
    Out.Reset();
    return DayExtension.IsValid() && Epoch == GameEpoch && DayExtension->Consume(Out, GameCount, Epoch);
}
