#include "AsterVeilComponent.h"
#include "VeilWet.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Components/SceneCaptureComponent2D.h"
#include "Camera/CameraComponent.h"
#include "Camera/CameraActor.h"
#include "Engine/GameViewportClient.h"
#include "Engine/LocalPlayer.h"
#include "SceneView.h"
#include "Engine/TextureRenderTarget2D.h"
#include "Engine/Texture2D.h"
#include "Engine/World.h"
#include "GameFramework/PlayerController.h"
#include "Engine/SkeletalMesh.h"

UAsterVeilComponent::UAsterVeilComponent()
{
    PrimaryComponentTick.bCanEverTick=true;
    PrimaryComponentTick.TickGroup=TG_PostUpdateWork;
    PrimaryComponentTick.bStartWithTickEnabled=false;
}
bool UAsterVeilComponent::AttachShirt(USkeletalMeshComponent* InMesh,FName MaterialSlot,USkeletalMesh* LiningOnly)
{
    if(!InMesh || InMesh->GetMaterialIndex(MaterialSlot)<0)return false;
    if(Cloth && Mode!=EVeilMode::Plain)SetMode(EVeilMode::Plain);
    Cloth=InMesh;
    FaceSlot=Cloth->GetMaterialIndex(TEXT("Face"));HandsSlot=Cloth->GetMaterialIndex(TEXT("Body"));
    FaceBase=FaceSlot>=0?Cloth->GetMaterial(FaceSlot):nullptr;
    HandsBase=HandsSlot>=0?Cloth->GetMaterial(HandsSlot):nullptr;
    SkinInitFailed=false;
    Slot=Cloth->GetMaterialIndex(MaterialSlot);
    Base=Cloth->GetMaterial(Slot);
    Backing=LiningOnly;
    AddTickPrerequisiteComponent(Cloth);
    return Base!=nullptr;
}
void UAsterVeilComponent::RemoveProxy()
{
    if(Capture){Capture->TextureTarget=nullptr;Capture->DestroyComponent();Capture=nullptr;}
    if(Proxy){Proxy->DestroyComponent();Proxy=nullptr;}
    Inner=nullptr;
}
bool UAsterVeilComponent::CreateProxy()
{
    if(!Backing || !Cloth)return false;
    // Restrict the second draw to an explicitly supplied, textile-only mesh.
    if(Backing->GetMaterials().Num()!=2 ||
       Backing->GetMaterials()[0].MaterialSlotName!=TEXT("Liner") ||
       Backing->GetMaterials()[1].MaterialSlotName!=TEXT("Bottoms"))return false;
    Proxy=NewObject<USkeletalMeshComponent>(GetOwner());
    Proxy->SetupAttachment(Cloth);
    Proxy->SetSkeletalMesh(Backing);
    Proxy->SetCastShadow(false);
    Proxy->SetCollisionEnabled(ECollisionEnabled::NoCollision);
    Proxy->SetVisibleInSceneCaptureOnly(true);
    Proxy->SetVisibleInRayTracing(false);
    Proxy->bVisibleInReflectionCaptures=false;
    Proxy->SetAffectDynamicIndirectLighting(false);
    Proxy->SetComponentTickEnabled(false);
    Proxy->SetLeaderPoseComponent(Cloth);
    Proxy->SetBoundsScale(1.6f);
    Proxy->RegisterComponent();
    Inner=NewObject<UTextureRenderTarget2D>(this);
    Inner->ClearColor=FLinearColor(0,0,0,0);
    Inner->Filter=TF_Nearest;
    Inner->AddressX=TA_Clamp; Inner->AddressY=TA_Clamp;
    Inner->InitCustomFormat(960,600,PF_FloatRGBA,true);
    Inner->UpdateResourceImmediate(true);
    Capture=NewObject<USceneCaptureComponent2D>(GetOwner());
    Capture->bCaptureEveryFrame=false;
    Capture->bCaptureOnMovement=false;
    Capture->bAlwaysPersistRenderingState=false;
    Capture->PrimitiveRenderMode=ESceneCapturePrimitiveRenderMode::PRM_UseShowOnlyList;
    Capture->ShowOnlyComponent(Proxy);
    Capture->TextureTarget=Inner;
    Capture->CaptureSource=ESceneCaptureSource::SCS_SceneColorSceneDepth;
    Capture->ShowFlags.SetLighting(false);
    Capture->ShowFlags.SetFog(false);
    Capture->ShowFlags.SetAtmosphere(false);
    Capture->ShowFlags.SetVolumetricFog(false);
    Capture->ShowFlags.SetDynamicShadows(false);
    Capture->ShowFlags.SetPostProcessing(false);
    Capture->ShowFlags.SetAntiAliasing(false);
    Capture->ShowFlags.SetMotionBlur(false);
    Capture->ShowFlags.SetSkyLighting(false);
    Capture->ShowFlags.SetEyeAdaptation(false);
    Capture->PostProcessSettings.bOverride_AutoExposureMethod=true;
    Capture->PostProcessSettings.AutoExposureMethod=EAutoExposureMethod::AEM_Manual;
    Capture->PostProcessSettings.bOverride_AutoExposureApplyPhysicalCameraExposure=true;
    Capture->PostProcessSettings.AutoExposureApplyPhysicalCameraExposure=false;
    Capture->PostProcessSettings.bOverride_AutoExposureBias=true;
    Capture->PostProcessSettings.AutoExposureBias=0.f;
    Capture->PostProcessBlendWeight=1.f;
    Capture->RegisterComponent();
    Shirt->SetTextureParameterValue(TEXT("InnerBuffer"),Inner);
    return true;
}
bool UAsterVeilComponent::SetMode(EVeilMode NewMode)
{
    if(!Cloth || !Base || Slot<0)return false;
    if(NewMode==Mode)return true;
    if(NewMode==EVeilMode::DoubleLayer && !Backing)return false;
    UMaterialInstanceDynamic* Next=nullptr;
    if(NewMode!=EVeilMode::Plain)
    {
        FString Key=RainDetail?TEXT("MI_V_Rain"):TEXT("MI_V_");
        Key+=(NewMode==EVeilMode::Single?TEXT("Single"):TEXT("Double"));
        auto* Mother=LoadObject<UMaterialInterface>(nullptr,*(FString(TEXT("/Game/Veil/Looks/"))+Key+TEXT(".")+Key));
        if(!Mother)return false;
        Next=UMaterialInstanceDynamic::Create(Mother,this);
    }
    RemoveProxy();
    Shirt=Next; Mode=NewMode;
    if(Mode==EVeilMode::DoubleLayer && !CreateProxy())
    {
        SetMode(EVeilMode::Plain);
        return false;
    }
    Cloth->SetMaterial(Slot,Shirt?static_cast<UMaterialInterface*>(Shirt.Get()):Base.Get());
    if(!Shirt)
    {
        RestoreSkin();Pulse=FVector3f::ZeroVector;
        WetMap=nullptr;Field.Reset();Contact=false;Elapsed=0.f;
        SetComponentTickEnabled(false);
    }
    else
    {
        if(WetMap)Shirt->SetTextureParameterValue(TEXT("Moisture"),WetMap);
        SetComponentTickEnabled(AutoUpdate);
    }
    UE_LOG(LogTemp,Display,TEXT("VEIL_MODE mode=%d material=%s proxy=%d wet=%d"),int(Mode),*GetNameSafe(Cloth->GetMaterial(Slot)),int(Proxy!=nullptr),int(WetMap!=nullptr));
    return true;
}
bool UAsterVeilComponent::BeginWater()
{
    if(!Shirt)return false;
    if(Field)return true;
    Field=MakeShared<FVeilWet>();
    if(!Field->Init(Cloth,Slot))
    {
        UE_LOG(LogTemp,Error,TEXT("VEIL_WATER_FAIL LOD 0 CPU buffers or UV0 not available for shirt"));
        Field.Reset();
        return false;
    }
    WetMap=UTexture2D::CreateTransient(FVeilWet::Size,FVeilWet::Size,PF_B8G8R8A8);
    WetMap->NeverStream=true; WetMap->SRGB=false; WetMap->Filter=TF_Bilinear;
    WetMap->AddressX=TA_Clamp;WetMap->AddressY=TA_Clamp;
    WetMap->UpdateResource();
    Shirt->SetTextureParameterValue(TEXT("Moisture"),WetMap);
    Elapsed=1.f/60.f; Paint();
    return true;
}
void UAsterVeilComponent::WaterPlane(bool Enabled,float WorldZ)
{
    Contact=Enabled && BeginWater();
    Level=WorldZ;
}
void UAsterVeilComponent::SplashAt(FVector Position,float RadiusCm,float Amount,float FlowCm,float Speed)
{
    if(BeginWater())Field->HitWorld(Position,RadiusCm,Amount,FlowCm,Speed);
}
bool UAsterVeilComponent::PickShirt(FVector Origin,FVector Direction,FVector& SurfacePosition)
{
    return BeginWater() && Field->TraceShirt(Cloth,Origin,Direction,SurfacePosition);
}
void UAsterVeilComponent::SplashUV(FVector2D UV,float RadiusCm,float Amount,float FlowCm,float Speed)
{
    if(BeginWater())Field->HitUV(UV,RadiusCm,Amount,FlowCm,Speed);
}
void UAsterVeilComponent::ClearWater()
{
    Pulse=FVector3f::ZeroVector;FaceWater=LeftHandWater=RightHandWater=0.f;
    SkinClock=HandDownL=HandDownR=0.f;RestoreSkin();
    Contact=false;
    Front=Back=LeftSleeve=RightSleeve=Wetness=Collar=0.f;
    if(Field){Field->Clear();Paint();}
}
void UAsterVeilComponent::Paint()
{
    constexpr uint32 Side=FVeilWet::Size;
    constexpr uint32 Bytes=Side*Side*4;
    uint8* Data=static_cast<uint8*>(FMemory::Malloc(Bytes));
    FMemory::Memcpy(Data,Field->Pixels.GetData(),Bytes);
    WetMap->UpdateTextureRegions(0,1,new FUpdateTextureRegion2D(0,0,0,0,Side,Side),Side*4,4,Data,
        [](uint8* Ptr,const FUpdateTextureRegion2D* Region){FMemory::Free(Ptr);delete Region;});
    ++Uploads;
}
FVector4f UAsterVeilComponent::ReadWetStats() const
{
    FVector4f Amount(0,0,0,0);
    if(Field)for(const auto& P:Field->Pixels){Amount.X+=P.R;Amount.Y+=P.G;Amount.Z+=P.B;Amount.W+=P.A;}
    return Amount*(1.f/255.f);
}
FString UAsterVeilComponent::ProbeLayer() const
{
    if(!Inner)return TEXT("off");
    TArray<FFloat16Color> Values;
    if(!Inner->GameThread_GetRenderTargetResource()->ReadFloat16Pixels(Values))return TEXT("read-failed");
    int32 N=0,M=0,K=0;
    float Low=1.e7f,High=0.f,MaxPixel=0.f;
    for(const auto& P:Values)
    {
        const float D=P.A.GetFloat(), R=P.R.GetFloat(), G=P.G.GetFloat(), B=P.B.GetFloat();
        const float Peak=FMath::Max3(R,G,B);
        if(D>1.f && D<950.f && Peak>.004f)
        {
            if(B>R+.04f && B>.20f)++K;
            else if(Peak<.20f)++M;
            else ++N;
            Low=FMath::Min(Low,D); High=FMath::Max(High,D);MaxPixel=FMath::Max(MaxPixel,Peak);
        }
    }
    return FString::Printf(TEXT("skin=%d bra=%d skirt=%d z=%.2f..%.2f peak=%.3f"),N,K,M,Low,High,MaxPixel);
}
void UAsterVeilComponent::UpdateVeil(float Dt,UCameraComponent* Camera,float VisibleSun)
{
    if(!Shirt || !Cloth)return;
    if(Field)
    {
        Field->ImmersionDecay=ImmersionDecay;Field->SplashDecay=SplashDecay;
        Field->TrailDecay=TrailDecay;Field->FilmDecay=FilmDecay;
        Field->WickHeight=FMath::Clamp(WickHeight,0.f,4.f);
        Elapsed+=FMath::Max(0.f,Dt);
        if(Elapsed>=.03332f)
        {
            if(Field->Step(Cloth,FMath::Min(.10f,Elapsed)*FMath::Max(0.f,WaterSpeed),Contact,Level))Paint();
            Elapsed=0.f;
        }
    }
    if(RainDetail)UpdateRain(FMath::Max(0.f,Dt*WaterSpeed));
    if(Mode==EVeilMode::DoubleLayer)
    {
        bool Ready=EnableUnderCapture && Camera && Capture && Proxy && Proxy->LeaderPoseComponent.Get()==Cloth.Get();
        if(Ready)
        {
            // Match the main camera's exact live projection (MaintainYFOV / any aspect ratio).
            FMinimalViewInfo ViewInfo;
            Camera->GetCameraView(Dt,ViewInfo);
            FIntPoint VPSize(1600,1000);
            if(UWorld* W=GetWorld())
            {
                if(UGameViewportClient* GVC=W->GetGameViewport())
                {
                    if(FViewport* VP=GVC->Viewport)
                    {
                        const FIntPoint Sz=VP->GetSizeXY();
                        if(Sz.X>0 && Sz.Y>0)VPSize=Sz;
                    }
                }
            }
            TEnumAsByte<EAspectRatioAxisConstraint> Constraint=AspectRatio_MaintainYFOV;
            if(UWorld* W=GetWorld())
            {
                if(APlayerController* PC=W->GetFirstPlayerController())
                {
                    if(ULocalPlayer* LP=PC->GetLocalPlayer())
                        Constraint=LP->AspectRatioAxisConstraint;
                }
            }
            FSceneViewProjectionData ProjData;
            const FIntRect ViewRect(0,0,VPSize.X,VPSize.Y);
            ProjData.SetViewRectangle(ViewRect);
            FMinimalViewInfo::CalculateProjectionMatrixGivenViewRectangle(ViewInfo,Constraint,ViewRect,ProjData);
            const float MainMx=FMath::Max(.05f,FMath::Abs(float(ProjData.ProjectionMatrix.M[0][0])));
            const float MainMy=FMath::Max(.05f,FMath::Abs(float(ProjData.ProjectionMatrix.M[1][1])));
            constexpr float RtAspect=960.f/600.f;
            const float TanHalfX=FMath::Max(1.f/MainMx,RtAspect/MainMy);
            const float CapHFOV=FMath::Clamp(FMath::RadiansToDegrees(2.f*FMath::Atan(TanHalfX)),5.f,170.f);
            const float CapMx=1.f/FMath::Tan(FMath::DegreesToRadians(CapHFOV*.5f));
            const float CapMy=CapMx*RtAspect;

            Proxy->RefreshBoneTransforms();
            Proxy->MarkRenderDynamicDataDirty();
            Capture->SetWorldLocationAndRotation(Camera->GetComponentLocation(),Camera->GetComponentRotation());
            Capture->UpdateComponentToWorld();
            Capture->FOVAngle=CapHFOV;
            Capture->CaptureSceneDeferred();
            LastCapProj=FVector2f(CapMx,CapMy);
            Shirt->SetVectorParameterValue(TEXT("CapProj"),FLinearColor(CapMx,CapMy,0.f,0.f));
            ++Captures;
        }
        Shirt->SetScalarParameterValue(TEXT("InnerReady"),Ready?1.f:0.f);
    }
    auto Sat=[](float X){return FMath::Clamp(X,0.f,1.f);};
    Shirt->SetVectorParameterValue(TEXT("ZoneWet"),FLinearColor(Sat(Front),Sat(Back),Sat(Collar)));
    Shirt->SetVectorParameterValue(TEXT("SleeveWet"),FLinearColor(Sat(LeftSleeve),Sat(RightSleeve),Sat(Wetness)));
    Shirt->SetVectorParameterValue(TEXT("WetMix"),FLinearColor(Sat(ImmersionGain),Sat(SplashGain),Sat(TrailGain)));
    Shirt->SetVectorParameterValue(TEXT("BorderTint"),BorderTint);
    Shirt->SetVectorParameterValue(TEXT("UnderTint"),UnderTint);
    Shirt->SetScalarParameterValue(TEXT("FieldReady"),WetMap?1.f:0.f);
    Shirt->SetScalarParameterValue(TEXT("VisibleSun"),Sat(VisibleSun));
    Shirt->SetScalarParameterValue(TEXT("DepthRange"),FMath::Clamp(DepthRange,1.01f,12.f));
    Shirt->SetScalarParameterValue(TEXT("DebugVeil"),DebugVeil);
    Shirt->SetScalarParameterValue(TEXT("ThroughLight"),Sat(ThroughLight));
    Shirt->SetScalarParameterValue(TEXT("PanelContrast"),Sat(PanelContrast));
    Shirt->SetScalarParameterValue(TEXT("DryTransfer"),Sat(DryTransfer));
    Shirt->SetScalarParameterValue(TEXT("WetTransfer"),Sat(WetTransfer));
    Shirt->SetScalarParameterValue(TEXT("AbsorbTint"),Sat(AbsorbTint));
    Shirt->SetScalarParameterValue(TEXT("DyeFilter"),Sat(DyeFilter));
    Shirt->SetScalarParameterValue(TEXT("Porosity"),Sat(Porosity));
    Shirt->SetScalarParameterValue(TEXT("WetDeepen"),Sat(WetDeepen));
    Shirt->SetScalarParameterValue(TEXT("WetMaskMode"),float(FMath::Clamp(WetMaskMode,0,5)));
    Shirt->SetVectorParameterValue(TEXT("WetParams"),WetParams);
    if(WetMaskTex)
    {
        Shirt->SetTextureParameterValue(TEXT("WetMask"),WetMaskTex);
    }
    else
    {
        if(!DefaultWhiteMask)
        {
            DefaultWhiteMask=UTexture2D::CreateTransient(2,2,PF_B8G8R8A8);
            if(DefaultWhiteMask)
            {
                DefaultWhiteMask->SRGB=false;
                DefaultWhiteMask->NeverStream=true;
                DefaultWhiteMask->Filter=TF_Bilinear;
                DefaultWhiteMask->AddressX=TA_Clamp;
                DefaultWhiteMask->AddressY=TA_Clamp;
                if(FTexture2DMipMap* Mip=&DefaultWhiteMask->GetPlatformData()->Mips[0])
                {
                    FColor* Dst=static_cast<FColor*>(Mip->BulkData.Lock(LOCK_READ_WRITE));
                    for(int32 I=0;I<4;++I)Dst[I]=FColor::White;
                    Mip->BulkData.Unlock();
                    DefaultWhiteMask->UpdateResource();
                }
            }
        }
        if(DefaultWhiteMask)Shirt->SetTextureParameterValue(TEXT("WetMask"),DefaultWhiteMask);
    }
    Shirt->SetScalarParameterValue(TEXT("FilmGloss"),Sat(FilmGloss));
    Shirt->SetScalarParameterValue(TEXT("Droplet"),Sat(Droplet));
    Shirt->SetScalarParameterValue(TEXT("FilmLevel"),Sat(FilmLevel));
}
void UAsterVeilComponent::TickComponent(float Dt,ELevelTick Kind,FActorComponentTickFunction* ThisTick)
{
    Super::TickComponent(Dt,Kind,ThisTick);
    if(!AutoUpdate)return;
    auto* PC=GetWorld()->GetFirstPlayerController();
    auto* Target=PC?PC->GetViewTarget():nullptr;
    UpdateVeil(Dt,Target?Target->FindComponentByClass<UCameraComponent>():nullptr,SunVisibility);
}
FLinearColor UAsterVeilComponent::PreviewTip()const{return Field?Field->HeadUV(0):FLinearColor::Black;}
float UAsterVeilComponent::PreviewFace()const{return FMath::Max(Pulse.X,FaceWater);}
void UAsterVeilComponent::RestoreSkin()
{
    if(Cloth && WetFace && FaceBase)Cloth->SetMaterial(FaceSlot,FaceBase);
    if(Cloth && WetHands && HandsBase)Cloth->SetMaterial(HandsSlot,HandsBase);
    WetFace=nullptr;WetHands=nullptr;
}
void UAsterVeilComponent::SetRainDetail(bool Enabled)
{
    if(Enabled==RainDetail)return;
    const EVeilMode Last=Mode;
    RestoreSkin();RainDetail=Enabled;
    if(Last!=EVeilMode::Plain)
    {
        Mode=EVeilMode::Plain;
        if(!SetMode(Last)){Mode=Last;SetMode(EVeilMode::Plain);}
    }
}
void UAsterVeilComponent::SplashSkin(float F,float L,float R)
{
    if(!Shirt || !RainDetail)return;
    if(Pulse.GetMax()<.005f)SkinClock=HandDownL=HandDownR=0.f;
    Pulse.X=FMath::Max(Pulse.X,FMath::Clamp(F,0.f,1.f));
    Pulse.Y=FMath::Max(Pulse.Y,FMath::Clamp(L,0.f,1.f));
    Pulse.Z=FMath::Max(Pulse.Z,FMath::Clamp(R,0.f,1.f));
}
void UAsterVeilComponent::UpdateRain(float Delta)
{
    auto Sat=[](float V){return FMath::Clamp(V,0.f,1.f);};
    Shirt->SetScalarParameterValue(TEXT("ClothPull"),Sat(ClothPull));
    Shirt->SetScalarParameterValue(TEXT("TensionFold"),Sat(TensionFold));
    Shirt->SetScalarParameterValue(TEXT("DropSpark"),Sat(DropSpark));
    static const FName Tips[]={TEXT("Tip0"),TEXT("Tip1"),TEXT("Tip2"),TEXT("Tip3"),TEXT("Tip4"),TEXT("Tip5")};
    if(Field)for(int32 J=0;J<6;++J)Shirt->SetVectorParameterValue(Tips[J],Field->HeadUV(J));
    Pulse*=FMath::Exp(-FMath::Max(0.f,SkinDrying)*Delta);
    const float A=Sat(PreviewFace()),L=Sat(FMath::Max(Pulse.Y,LeftHandWater)),R=Sat(FMath::Max(Pulse.Z,RightHandWater));
    if(FMath::Max3(A,L,R)<.005f && !Field && LeftSleeve<=0.f && RightSleeve<=0.f && Wetness<=0.f)
        {if(bManageSkinMaterials && (WetFace || WetHands))RestoreSkin();return;}
    if(!bManageSkinMaterials)return;
    if(SkinInitFailed || !FaceBase || !HandsBase)return;
    if(!WetFace)
    {
        const bool Old=Cloth->GetSkeletalMeshAsset()->GetName()==TEXT("VOld");
        auto* FM=LoadObject<UMaterialInterface>(nullptr,TEXT("/Game/Veil/Looks/MI_V_RainFace.MI_V_RainFace"));
        auto* BM=LoadObject<UMaterialInterface>(nullptr,Old?
            TEXT("/Game/Veil/Looks/MI_V_RainBodyOld.MI_V_RainBodyOld"):
            TEXT("/Game/Veil/Looks/MI_V_RainBodyNew.MI_V_RainBodyNew"));
        if(!FM || !BM){SkinInitFailed=true;UE_LOG(LogTemp,Error,TEXT("VEIL_FAILED Rain skin"));return;}
        WetFace=UMaterialInstanceDynamic::Create(FM,this);WetHands=UMaterialInstanceDynamic::Create(BM,this);
        Cloth->SetMaterial(FaceSlot,WetFace);Cloth->SetMaterial(HandsSlot,WetHands);
    }
    const float Flow=FMath::Clamp(SkinDropSpeed,0.f,3.f)*Delta;
    SkinClock+=Flow;
    auto Down=[&](FName Hand,FName Finger){
        const FVector D=Cloth->GetSocketLocation(Hand)-Cloth->GetSocketLocation(Finger);
        return float(D.GetSafeNormal().Z);
    };
    HandDownL+=Flow*Down(TEXT("J_Bip_L_Hand"),TEXT("J_Bip_L_Middle1"));
    HandDownR+=Flow*Down(TEXT("J_Bip_R_Hand"),TEXT("J_Bip_R_Middle1"));
    for(auto* MI:{WetFace.Get(),WetHands.Get()})
    {
        MI->SetVectorParameterValue(TEXT("SkinWater"),FLinearColor(A,L,R));
        MI->SetVectorParameterValue(TEXT("RainTime"),FLinearColor(SkinClock,HandDownL,HandDownR));
        MI->SetScalarParameterValue(TEXT("SkinGloss"),Sat(SkinGloss));
        MI->SetScalarParameterValue(TEXT("SkinDrops"),Sat(SkinDrops));
        MI->SetScalarParameterValue(TEXT("ArmGuard"),bArmGuard?1.f:0.f);
    }
    if(WetHands && bFullBodyCov)
    {
        if(auto* FullT=LoadObject<UTexture>(nullptr,TEXT("/Game/Veil/Maps/T_V_BodyNew.T_V_BodyNew")))
            WetHands->SetTextureParameterValue(TEXT("Coverage"),FullT);
    }
}
void UAsterVeilComponent::SetProxySlotVisible(int32 SlotIdx,bool bVisible)
{
    if(Proxy && SlotIdx>=0 && SlotIdx<Proxy->GetNumMaterials())
    {
        Proxy->ShowMaterialSection(SlotIdx,SlotIdx,bVisible,0);
    }
}
void UAsterVeilComponent::SetSkinArmGuard(bool bEnable)
{
    bArmGuard=bEnable;
    if(WetHands)WetHands->SetScalarParameterValue(TEXT("ArmGuard"),bArmGuard?1.f:0.f);
}
void UAsterVeilComponent::SetSkinFullBody(bool bFull)
{
    bFullBodyCov=bFull;
    if(WetHands)
    {
        const TCHAR* Path=bFull?TEXT("/Game/Veil/Maps/T_V_BodyNew.T_V_BodyNew"):TEXT("/Game/Veil/Maps/T_V_BodyOld.T_V_BodyOld");
        if(auto* CovT=LoadObject<UTexture>(nullptr,Path))
            WetHands->SetTextureParameterValue(TEXT("Coverage"),CovT);
    }
}
void UAsterVeilComponent::EndPlay(const EEndPlayReason::Type Reason)
{
    RestoreSkin();
    if(Cloth && Base && Slot>=0)Cloth->SetMaterial(Slot,Base);
    RemoveProxy();
    Field.Reset();
    Super::EndPlay(Reason);
}
