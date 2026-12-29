#include "Aster.h"
#include "Engine/DirectionalLight.h"
#include "Engine/PostProcessVolume.h"
#include "Engine/PointLight.h"
#include "Components/PointLightComponent.h"
#include "Components/ExponentialHeightFogComponent.h"
#include "Components/DirectionalLightComponent.h"
#include "Components/SkyLightComponent.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Materials/MaterialInterface.h"
#include "Engine/SkeletalMesh.h"
#include "Animation/SkeletalMeshActor.h"
#include "Components/SkeletalMeshComponent.h"
#include "Components/LightComponent.h"
#include "Camera/CameraActor.h"
#include "Camera/CameraComponent.h"
#include "UObject/SoftObjectPath.h"
#include "GameFramework/PlayerController.h"
#include "EngineUtils.h"
#include "Engine/Engine.h"
#include "Engine/World.h"
#include "UnrealClient.h"
#include "HAL/IConsoleManager.h"
#include "HAL/PlatformTime.h"
#include "HAL/FileManager.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
#include "Misc/CommandLine.h"
#include "Misc/Parse.h"
#include "DynamicRHI.h"
#include "RHIStats.h"
#if WITH_EDITOR
#include "AssetCompilingManager.h"
#endif
#include "Animation/AnimInstanceProxy.h"
#include "Animation/AnimNodeBase.h"
#include "TailCurl.inl"

// Preview only. No asset, socket, reference pose or weight edits.
struct FTailPreviewProxy final : public FAnimInstanceProxy
{
    explicit FTailPreviewProxy(UAnimInstance* In): FAnimInstanceProxy(In) {}
    bool bHasTail=false;
    int32 Ids[12]{};
    FQuat Deltas[12];
    virtual void PreUpdate(UAnimInstance* Instance,float Dt) override
    {
        FAnimInstanceProxy::PreUpdate(Instance,Dt);
        const auto* State=CastChecked<UTailPreviewAnim>(Instance);
        bHasTail=State->bTailValid;
        if(bHasTail) for(int i=0;i<12;++i)
        {
            Ids[i]=State->MeshIds[i];
            Deltas[i]=FQuat::Slerp(FQuat::Identity,State->Steps[i],State->Curl).GetNormalized();
        }
    }
    virtual bool Evaluate(FPoseContext& Output) override
    {
        Output.ResetToRefPose();
        if(bHasTail) for(int i=0;i<12;++i)
        {
            auto Index=Output.Pose.GetBoneContainer().MakeCompactPoseIndex(FMeshPoseBoneIndex(Ids[i]));
            if(Index.GetInt()!=INDEX_NONE)
            {
                auto& Bone=Output.Pose[Index];
                Bone.SetRotation((Deltas[i]*Bone.GetRotation()).GetNormalized());
            }
        }
        return true;
    }
};
FAnimInstanceProxy* UTailPreviewAnim::CreateAnimInstanceProxy(){return new FTailPreviewProxy(this);}
void UTailPreviewAnim::DestroyAnimInstanceProxy(FAnimInstanceProxy* Proxy){delete static_cast<FTailPreviewProxy*>(Proxy);}
void AAsterMode::InitTailPose()
{
    Hero->SetAnimInstanceClass(UTailPreviewAnim::StaticClass());
    auto* Anim=Cast<UTailPreviewAnim>(Hero->GetAnimInstance());
    if(!Anim){UE_LOG(LogTemp,Error,TEXT("ASTER_TAIL_NO_ANIM"));return;}
    const auto& Ref=Hero->GetSkeletalMeshAsset()->GetRefSkeleton();
    const auto& Locals=Ref.GetRefBonePose();
    FQuat Prev=FQuat::Identity;
    for(int i=0;i<12;++i)
    {
        const FName Id(*FString::Printf(TEXT("LD_Tail%02d"),i+1));
        const int32 Index=Hero->GetBoneIndex(Id);
        if(Index==INDEX_NONE){UE_LOG(LogTemp,Error,TEXT("ASTER_TAIL_INVALID %s"),*Id.ToString());return;}
        FQuat Parent=FQuat::Identity;
        for(int32 j=Ref.GetParentIndex(Index);j!=INDEX_NONE;j=Ref.GetParentIndex(j))
            Parent=Locals[j].GetRotation()*Parent;
        Parent=(Hero->GetComponentQuat()*Parent).GetNormalized();
        Anim->Steps[i]=(Parent.Inverse()*Prev.Inverse()*TailWorldDelta[i]*Parent).GetNormalized();
        Anim->MeshIds[i]=Index;
        Prev=TailWorldDelta[i];
    }
    Anim->bTailValid=true;
    Posing=Anim;
}
void AAsterMode::CurlTo(float Amount)
{
    Goal=FMath::Clamp(Amount,0.f,1.f);
    if(Posing.IsValid()) Posing->Curl=Goal;
}

IMPLEMENT_PRIMARY_GAME_MODULE(FDefaultGameModuleImpl, Aster, "Aster");

namespace {
struct FLookSky {float X,Y,Z,Yaw,Pitch,Fov,Radius;};
const FLookSky Looks[]={
    {747,-1228,122,-92,5,82,0}, // Street
    {738,-497,122,-146,20,73,0}, // Glass
    {1170,-1115,148,-146,4,61,0}, // Wall
    {598,-782,43,-82,-6,73,0}, // Road
    {211,1075,85,-117,1,61,0}, // Leaves
    {-30,-1620,79,-60,-25,74,0}, // Water
    {-1630,-2370,285,32,1,51,0}, // Beacon
    {214,-3,88,-21,-2,57,337}, // Hero
    {221,0,139,-37,3,43,127}, // Portrait
    {-3202,3021,1382,128,-10,84,0}, // Bay
};
constexpr int32 Minutes[]={340,480,720,930,1108,1290};
static const TCHAR* Moments[]={TEXT("Dawn"),TEXT("Morning"),TEXT("Noon"),TEXT("Afternoon"),TEXT("Sunset"),TEXT("Night")};
static const TCHAR* Shots[]={TEXT("Street"),TEXT("Glass"),TEXT("Wall"),TEXT("Road"),TEXT("Leaves"),TEXT("Water"),TEXT("Beacon"),TEXT("Hero"),TEXT("Portrait"),TEXT("Bay")};
const FVector Port(-23000.,0.,-1500.);
const FName Head(TEXT("J_Bip_C_Head"));
}
AAsterMode::AAsterMode()
{
    DefaultPawnClass=nullptr;
    // Keep the default, empty HUD so the controller can initialize normally.
    PrimaryActorTick.bCanEverTick=true;
    PrimaryActorTick.bStartWithTickEnabled=true;
    PrimaryActorTick.TickGroup=TG_PostUpdateWork;
}
void AAsterMode::BeginPlay()
{
    Super::BeginPlay();
    FindSky();
    for(TActorIterator<ADirectionalLight> It(GetWorld()); It; ++It)
        if(It->ActorHasTag(TEXT("Key"))) { Sun=*It; Morning=It->GetActorRotation(); }
    for(TActorIterator<ASkeletalMeshActor> It(GetWorld()); It; ++It)
        if(It->ActorHasTag(TEXT("Hero"))) Hero=It->GetSkeletalMeshComponent();
    if(Hero.IsValid())
    {
        for(TActorIterator<APostProcessVolume> It(GetWorld());It;++It)
            if(It->ActorHasTag(TEXT("AsterInk09"))) InkVolume=*It;
        UE_LOG(LogTemp,Display,TEXT("ASTER_INK_VOLUME %s"),*GetNameSafe(InkVolume.Get()));
        InitTailPose();
        CurlTo(1.f);
        SetInk(0);
        SetAO(4);
        Ink=LoadObject<UMaterialInterface>(nullptr,TEXT("/Game/Hair04/MI_BrowInk.MI_BrowInk"));
        InkIndex=Hero->GetMaterialIndex(TEXT("LS_Features"));
        Veil(false);
        UE_LOG(LogTemp,Display,TEXT("ASTER_11 slot=%d overlay=%s"),InkIndex,*GetNameSafe(Hero->GetOverlayMaterial(true,InkIndex)));
        StartHead=Hero->GetSocketQuaternion(Head);
        const auto* Sk=Hero->GetSkeletalMeshAsset();
        UE_LOG(LogTemp,Display,TEXT("ASTER mesh=%s slots=%d bones=%d head=%d morphs=%d pos=%s"),*GetNameSafe(Sk),Hero->GetNumMaterials(),Hero->GetNumBones(),Hero->GetBoneIndex(Head),Sk ? Sk->GetMorphTargets().Num() : 0,*Hero->GetSocketLocation(Head).ToString());
        for(int32 Slot=0;Slot<Hero->GetNumMaterials();++Slot)
            UE_LOG(LogTemp,Display,TEXT("ASTER slot[%d] %s"),Slot,*GetNameSafe(Hero->GetMaterial(Slot)));
    }
    bReel=FParse::Param(FCommandLine::Get(),TEXT("AsterReel"));
    bCapture=bReel || FParse::Param(FCommandLine::Get(),TEXT("AsterCapture"));
    if (bReel) IFileManager::Get().MakeDirectory(*(FPaths::ProjectSavedDir()/TEXT("CoastReel")),true);
    bBench=FParse::Param(FCommandLine::Get(),TEXT("AsterBench"));
    bQuick=FParse::Param(FCommandLine::Get(),TEXT("AsterQuick"));
    if (bBench || bCapture)
    {
        IFileManager::Get().MakeDirectory(*(FPaths::ProjectSavedDir()/TEXT("Aster")),true);
        if(CoastMats.Num()==0 || !SkyMat || !Dome.IsValid() || !Haze.IsValid() || !Hero.IsValid() || !Sun.IsValid() || !InkVolume.IsValid() || !Posing.IsValid()) { UE_LOG(LogTemp,Error,TEXT("ASTER Missing scene actors")); FPlatformMisc::RequestExitWithStatus(false,2); return; }
        Samples=TEXT("phase,frame,mode,gpu_ms,delta_ms,rhi_draws,rhi_prims\n");
        if(bReel)
        {
            SetAO(4);
            SetInk(0);
            ShadowMode(0);
            UE_LOG(LogTemp,Display,TEXT("ASTER_REEL_AO Mix"));
        }
        else SetupPhase();
    }
    else {SetView(0);SetMoment(3);}
}
void AAsterMode::Shot(int32 Index)
{
    APlayerController* PC=GetWorld()->GetFirstPlayerController();
    if (!PC) return;
    PC->bAutoManageActiveCameraTarget=false;
    for (TActorIterator<ACameraActor> It(GetWorld());It;++It)
    {
        if(It->ActorHasTag(FName(*FString::Printf(TEXT("View%d"),Index)))){PC->SetViewTarget(*It); return;}
    }
    UE_LOG(LogTemp,Warning,TEXT("ASTER camera absent %d"),Index);
}
void AAsterMode::Shade(bool bOff)
{
    bBypass=bOff;
    if (Hero.IsValid()) Hero->SetCustomPrimitiveDataFloat(24,bOff ? 1.f : 0.f);
}
void AAsterMode::FindSky()
{
    for(TActorIterator<AActor> It(GetWorld());It;++It)
    {
        if(It->ActorHasTag(TEXT("Sky")))Dome=It->FindComponentByClass<USkyLightComponent>();
        if(It->ActorHasTag(TEXT("Haze")))Haze=It->FindComponentByClass<UExponentialHeightFogComponent>();
        auto* Comp=It->FindComponentByClass<UStaticMeshComponent>();
        if(!Comp || !Comp->GetMaterial(0))continue;
        if(It->ActorHasTag(TEXT("Cumulus")))
        {
            SkyMat=Comp->CreateDynamicMaterialInstance(0);
        }
        else if(Comp->GetMaterial(0)->GetPathName().StartsWith(TEXT("/Game/Coast11/")))
        {
            auto* Coast=Comp->CreateDynamicMaterialInstance(0);
            if(Coast)CoastMats.Add(Coast);
        }
        else if(Comp->GetMaterial(0)->GetPathName().StartsWith(TEXT("/Game/Sky10/MI_Coast_")))
        {
            auto* Daylight=Comp->CreateDynamicMaterialInstance(0);
            if(Daylight)CityMats.Add(Daylight);
        }
    }
    const FVector Bulbs[]={FVector(347,330,315),FVector(347,-2170,315),FVector(347,2830,315),FVector(1372,-120,264),FVector(1372,1160,264),FVector(1380,-1440,264)};
    for(int i=0;i<6;++i)
    {
        auto* A=GetWorld()->SpawnActor<APointLight>();
        if(!A)continue;
        auto* Point=A->FindComponentByClass<UPointLightComponent>();
        Point->SetMobility(EComponentMobility::Movable);
        A->SetActorLocation(Port+Bulbs[i]);
        Point->SetCastShadows(false);
        Point->SetIntensityUnits(ELightUnits::Lumens);
        Point->SetIntensity(0.f);
        Point->SetAttenuationRadius(i<3?574.f:433.f);
        Point->SetSourceRadius(28.f);
        Point->SetSoftSourceRadius(47.f);
        Point->SetLightColor(i<3?FLinearColor(1.f,.642f,.397f):FLinearColor(1.f,.771f,.607f));
        Point->SetSpecularScale(.36f);
        PierLights.Add(Point);
    }
    UE_LOG(LogTemp,Display,TEXT("COAST_SETUP groups=%d practicals=%d"),CoastMats.Num(),PierLights.Num());
    const FString Path=FPaths::ConvertRelativePathToFull(FPaths::ProjectDir()/TEXT("../Pipeline/Light.bin"));
    if(!FFileHelper::LoadFileToArray(CloudFilter,*Path)||CloudFilter.Num()!=2048*256)
    {
        CloudFilter.Reset();
        UE_LOG(LogTemp,Warning,TEXT("SKY_MISSING_LIGHT_CURVE"));
    }
    UE_LOG(LogTemp,Display,TEXT("SKY_SETUP sky=%d dome=%d haze=%d architecture=%d grid=%d"),int(SkyMat!=nullptr),int(Dome.IsValid()),int(Haze.IsValid()),CityMats.Num(),CloudFilter.Num());
}
void AAsterMode::SetMoment(int32 Index)
{
    TimeIndex=(Index+6)%6;
    Hour=float(Minutes[TimeIndex])/60.f;
    ApplyTime(true);
}
void AAsterMode::ApplyTime(bool Report)
{
    Hour=FMath::Fmod(Hour+24.f,24.f);
    const float SinceRise=FMath::Fmod(Hour-5.38f+24.f,24.f);
    const bool IsDay=SinceRise<13.39f;
    const float PhaseOfDay=IsDay?SinceRise/13.39f:1.f+(SinceRise-13.39f)/10.61f;
    SunAlt=FMath::Sin(PI*PhaseOfDay)*(IsDay?61.5f:47.5f);
    SunAz=158.f+180.f*PhaseOfDay;
    const FVector Solar=FRotator(SunAlt,SunAz+180.f,0.f).Vector();
    // A stylized crescent, a little way up from the evening horizon.
    const float LunarHour=FMath::Fmod(Hour+24.f-17.6f,24.f);
    const float LunarH=16.5f+11.65f*FMath::Sin(PI*LunarHour/12.f);
    const FVector Lunar=FRotator(LunarH,180.f-47.f+LunarHour*11.f,0.f).Vector();
    const float Day=FMath::SmoothStep(2.f,30.f,SunAlt);
    const float AirLight=FMath::SmoothStep(-11.f,4.f,SunAlt);
    const float Night=1.f-FMath::SmoothStep(-11.f,-1.f,SunAlt);
    const float Dawn=FMath::SmoothStep(-6.f,6.5f,SunAlt);
    const float Red=FMath::SmoothStep(-8.f,.5f,SunAlt)*(1.f-FMath::SmoothStep(4.f,24.f,SunAlt));
    // Time-of-day phase and independent, continuous advection. Wind is in turns.
    Drift=.0085f*FMath::Sin(2.f*PI*(Hour-18.45f)/24.f)+Wind;
    float Cloud=0.f;
    if(CloudFilter.Num() && SunAlt<39.95f && SunAlt>0.f)
    {
        const float X=(.5f+SunAz/360.f+Drift)*2048.f-.5f;
        const float Y=FMath::Clamp((40.f-SunAlt)*(256.f/45.f)-.5f,0.f,254.999f);
        const int32 IX=FMath::FloorToInt(X), IY=FMath::FloorToInt(Y);
        auto Sample=[&](int32 j){return FMath::Lerp(float(CloudFilter[j*2048+(IX&2047)]),float(CloudFilter[j*2048+((IX+1)&2047)]),X-IX);};
        Cloud=FMath::Lerp(Sample(IY),Sample(IY+1),Y-IY)/255.f;
    }
    if(SkyMat)
    {
        SkyMat->SetVectorParameterValue(TEXT("SolarAxis"),FLinearColor(Solar.X,Solar.Y,Solar.Z,1.f));
        SkyMat->SetVectorParameterValue(TEXT("LunarAxis"),FLinearColor(Lunar.X,Lunar.Y,Lunar.Z,1.f));
        SkyMat->SetScalarParameterValue(TEXT("Advection"),Drift);
        SkyMat->SetScalarParameterValue(TEXT("ClockHour"),Hour);
    }
    const float Lamps=1.f-FMath::SmoothStep(-4.f,10.f,SunAlt);
    for(const auto& Mat:CityMats)Mat->SetScalarParameterValue(TEXT("Lantern"),Lamps);
    for(const auto& Mat:CoastMats)
    {
        Mat->SetScalarParameterValue(TEXT("Lantern"),Lamps);
        Mat->SetScalarParameterValue(TEXT("Wetness"),bDryStreet?0.f:1.f);
        if(Hero.IsValid() && Mat->Parent && Mat->Parent->GetName()==TEXT("MI_Walk"))
        {
            const FVector Anchor=Hero->GetComponentLocation();
            Mat->SetVectorParameterValue(TEXT("Anchor"),FLinearColor(Anchor.X,Anchor.Y,Anchor.Z,1.f));
        }
        Mat->SetScalarParameterValue(TEXT("Pulse"),Pulse);
        Mat->SetScalarParameterValue(TEXT("Advection"),Drift);
        Mat->SetScalarParameterValue(TEXT("ClockHour"),Hour);
        Mat->SetScalarParameterValue(TEXT("Occluded"),Cloud);
        Mat->SetVectorParameterValue(TEXT("SolarAxis"),FLinearColor(Solar.X,Solar.Y,Solar.Z,1.f));
        Mat->SetVectorParameterValue(TEXT("LunarAxis"),FLinearColor(Lunar.X,Lunar.Y,Lunar.Z,1.f));
    }
    for(int i=0;i<PierLights.Num();++i)if(PierLights[i].IsValid())PierLights[i]->SetIntensity(Lamps*(i<3?79.f:36.f));
    const bool MoonKey=SunAlt<-4.9f;
    const float Direct=MoonKey?.76f*FMath::SmoothStep(4.9f,12.f,-SunAlt):
        (2.91f+1.94f*FMath::SmoothStep(-.4f,23.f,SunAlt))*FMath::SmoothStep(-4.9f,3.75f,SunAlt)*(1.f-.37f*Cloud);
    if(Sun.IsValid())
    {
        auto* L=Sun->FindComponentByClass<UDirectionalLightComponent>();
        Sun->SetActorRotation(MoonKey?(-Lunar).Rotation():FRotator(-FMath::Max(.55f,SunAlt),SunAz,0.f));
        const FLinearColor KeyTint=FMath::Lerp(FLinearColor(1.f,.348f,.142f),FLinearColor(1.f,.941f,.837f),FMath::SmoothStep(.1f,26.f,SunAlt));
        if(L)
        {
            L->SetIntensity(FMath::Max(Direct,.00015f));
            L->SetLightColor(MoonKey?FLinearColor(.386f,.60f,1.f):KeyTint);
            L->SetLightSourceAngle(MoonKey?2.4f:1.28f+.9f*Cloud+.3f*Red);
            L->SetSpecularScale(MoonKey?.43f:.52f+.48f*Day);
        }
    }
    if(Dome.IsValid())
    {
        Dome->SetIntensity(.761f-.072f*Day+.148f*Night);
        Dome->SetLightColor(FMath::Lerp(FLinearColor(.735f,.803f,1.f),FLinearColor(1.f,.964f,1.f),Dawn));
    }
    if(Haze.IsValid())
    {
        FLinearColor Air=FMath::Lerp(FLinearColor(.027f,.044f,.142f),FLinearColor(.427f,.269f,.436f),AirLight);
        Air=FMath::Lerp(Air,FLinearColor(.232f,.47f,.841f),Day);
        FLinearColor Glow=FMath::Lerp(FLinearColor(.024f,.033f,.084f),FLinearColor(.357f,.404f,.532f),AirLight);
        Glow=FMath::Lerp(Glow,FLinearColor(.885f,.29f,.081f),Red);
        Haze->SetFogDensity(.0355f+.009f*Red+.006f*Night);
        Haze->SetStartDistance(1000.f+135.f*Day);
        Haze->SetFogMaxOpacity(.555f+.091f*Red);
        Haze->SetFogCutoffDistance(62000.f);
        Haze->SetFogInscatteringColor(Air);
        Haze->SetDirectionalInscatteringStartDistance(1550.f);
        Haze->SetDirectionalInscatteringExponent(10.f);
        Haze->SetDirectionalInscatteringColor(Glow);
    }
    for(TActorIterator<ACameraActor> It(GetWorld());It;++It)
    {
        if(!It->ActorHasTag(TEXT("View1")))continue;
        auto& P=It->GetCameraComponent()->PostProcessSettings;
        P.bOverride_UserFlags=true;
        P.UserFlags=(P.UserFlags&~(255<<10))|(FMath::RoundToInt(255.f*(1.f-AirLight))<<10);
        P.UserFlags=(P.UserFlags&~(1<<19))|(bUncoupled?(1<<19):0);
        P.bOverride_AutoExposureBias=true; P.AutoExposureBias=.395f+.298f*(1.f-AirLight)+.15f*Night;
        P.bOverride_BloomIntensity=true; P.BloomIntensity=.422f+.19f*Red+.175f*Night;
        P.bOverride_BloomThreshold=true; P.BloomThreshold=.986f-.394f*Night;
        P.bOverride_VignetteIntensity=true; P.VignetteIntensity=.064f+.096f*Night;
        P.bOverride_ColorSaturation=true; P.ColorSaturation=FVector4(1.012,1.026,1.037,1.011);
        P.bOverride_ColorGainShadows=true; P.ColorGainShadows=FVector4(.986,1.016,1.049,1.035);
        P.bOverride_ColorGainHighlights=true; P.ColorGainHighlights=FVector4(1.024,1.012,.988,1.002);
        P.bOverride_FilmToe=true; P.FilmToe=.5f;
    }
    if(Report)UE_LOG(LogTemp,Display,TEXT("SKY_TIME %.5f elevation=%.4f azimuth=%.4f key=%.4f moon=%d cloud=%.4f drift=%.5f"),Hour,SunAlt,SunAz,Direct,int(MoonKey),Cloud,Drift);
}
void AAsterMode::SetAO(int32 Mode)
{
    AOMode=FMath::Clamp(Mode,0,4);
    if(AOMode>0) LastAO=AOMode;
    if(Hero.IsValid()) Hero->SetCustomPrimitiveDataFloat(5,float(4-AOMode));
    UE_LOG(LogTemp,Display,TEXT("ASTER_OCCLUSION %d"),AOMode);
}
void AAsterMode::SetInk(int32 Mode)
{
    InkMode=FMath::Clamp(Mode,0,4);
    if(InkVolume.IsValid()) InkVolume->bEnabled=(InkMode!=1);
    for(TActorIterator<ACameraActor> It(GetWorld());It;++It)
    {
        if(!It->ActorHasTag(TEXT("View0"))&&!It->ActorHasTag(TEXT("View1"))&&!It->ActorHasTag(TEXT("View2")))continue;
        auto& PP=It->GetCameraComponent()->PostProcessSettings;
        PP.bOverride_UserFlags=true;
        PP.UserFlags=(PP.UserFlags & ~(127<<22)) | (InkMode<<22) | (InkWidth<<25);
    }
    UE_LOG(LogTemp,Display,TEXT("ASTER_INK_MODE %d width=%d/8"),InkMode,InkWidth);
}
void AAsterMode::Veil(bool Value)
{
    bDry=Value;
    if(Hero.IsValid() && InkIndex!=INDEX_NONE && Ink)
        Hero->SetOverlayMaterial(bDry?nullptr:Ink.Get(),true,InkIndex);
}
void AAsterMode::Bangs(bool Value)
{
    bBangsOff=Value;
    if(Hero.IsValid())Hero->SetCustomPrimitiveDataFloat(26,Value?1.f:0.f);
}
void AAsterMode::Expression(float Blink,float Smile)
{
    if(!Hero.IsValid()) return;
    Hero->SetMorphTarget(FName(TEXT("SmileEye")),Blink*FMath::Clamp(Smile*2.f,0.f,1.f));
    Hero->SetMorphTarget(FName(TEXT("Blink")),Blink*(1.f-FMath::Clamp(Smile*2.f,0.f,1.f)));
    Hero->SetMorphTarget(FName(TEXT("SmileMouth")),Smile);
    Hero->SetMorphTarget(FName(TEXT("Brow_Smile")),Smile*.68f);
}
void AAsterMode::Aim(FVector Target,float Yaw,float Pitch,float Radius,float Fov,bool IsPortrait)
{
    const FRotator Facing(Pitch,Yaw+180.f,0.f);
    const FVector Eye=Port+Target-Facing.Vector()*Radius;
    for(TActorIterator<ACameraActor> It(GetWorld());It;++It)
    {
        if(!It->ActorHasTag(TEXT("View1")))continue;
        It->SetActorLocationAndRotation(Eye,Facing);
        auto* Cam=It->GetCameraComponent();
        Cam->SetFieldOfView(Fov);
        auto& P=Cam->PostProcessSettings;
        P.bOverride_DepthOfFieldFocalDistance=true;
        P.DepthOfFieldFocalDistance=Radius<=0.f?0.f:(IsPortrait?Radius-9.f:Radius-1.f);
        P.bOverride_DepthOfFieldFstop=true;
        P.DepthOfFieldFstop=IsPortrait?9.f:20.f;
        break;
    }
}
void AAsterMode::SetView(int32 Index)
{
    Preset=FMath::Clamp(Index,0,9);
    const auto& A=Looks[Preset];
    Shot(1);
    Aim(FVector(A.X,A.Y,A.Z),A.Yaw,A.Pitch,A.Radius,A.Fov,Preset==8);
}
// Reserved per-view bits. Default mode merges shadowing. Preserve other user flags.
void AAsterMode::ShadowMode(int32 Mode)
{
    MergeMode=Mode;
    for(TActorIterator<ACameraActor> It(GetWorld());It;++It)
    {
        if(!It->ActorHasTag(TEXT("View0"))&&!It->ActorHasTag(TEXT("View1"))&&!It->ActorHasTag(TEXT("View2")))continue;
        auto& PP=It->GetCameraComponent()->PostProcessSettings;
        PP.bOverride_UserFlags=true;
        PP.UserFlags=(PP.UserFlags & ~(3<<20)) | ((Mode&3)<<20);
    }
    UE_LOG(LogTemp,Display,TEXT("ASTER_SHADOW_MODE %d"),Mode);
}
void AAsterMode::SetupPhase()
{
    Frame=0;
    if(bBench){SetView(Phase%2?7:0);SetMoment(3);SetInk(0);return;}
    int32 View=Phase%10,Time=Phase/10;
    // Quick checks sample representative combinations without changing parameters.
    if(bQuick)
    {
        static const int32 Tests[]={30,31,32,33,34,35,36,37,38,39,40,45,47,50,51,53,57,15,18,24};
        const int32 A=Tests[Phase];
        View=A%10;Time=A/10;
    }
    bUncoupled=false;
    bDryStreet=false;
    if(!bQuick && Phase>=60)
    {
        static constexpr int Aux[]={33,43,53,37,47,57,38,48,58,30};
        const int AuxView=Aux[Phase-60];
        View=AuxView%10;Time=AuxView/10;
        bDryStreet=View<4;
        bUncoupled=!bDryStreet;
    }
    Pulse=2.f;
    SetView(View);
    SetInk(0);
    ShadowMode(0);
    SetMoment(Time);
    UE_LOG(LogTemp,Display,TEXT("ASTER pass %s%s_%s"),bDryStreet?TEXT("Dry_"):(bUncoupled?TEXT("NoFill_"):TEXT("")),Moments[Time],Shots[View]);
}
void AAsterMode::Reel()
{
    if(FScreenshotRequest::IsScreenshotRequested())return;
    if(ReelFrame>=960){EndTest();return;}
    static constexpr int32 CutOrder[]={0,1,6,2,3,4,5,7};
    const int32 Segment=CutOrder[ReelFrame/120];
    const int32 I=ReelFrame%120;
    const float t=float(I)/119.f;
    const float ease=.5f-.5f*FMath::Cos(PI*t);
    if(Repeats==0)
    {
        static constexpr int32 Cams[]={0,1,3,4,7,5,2,6};
        if(I==0)SetView(Cams[Segment]);
        const auto& V=Looks[Cams[Segment]];
        Pulse=ReelFrame/30.f;
        Wind=Pulse*.000245f;
        FVector Focus(V.X,V.Y,V.Z);
        float Yaw=V.Yaw,Pitch=V.Pitch,Radius=V.Radius,Fov=V.Fov;
        if(Segment==0)
        {
            Hour=15.15f+.49f*ease;
            Focus.Y+=386.*ease;
            Pitch+=3.f*ease;
        }
        else if(Segment==1)
        {
            Hour=15.45f+.55f*ease;
            Focus.Y+=482.*ease;
            Yaw-=22.f*ease;
            Pitch+=6.f*ease;
        }
        else if(Segment==2)
        {
            Hour=13.76f+1.7f*ease;
            Focus.Y+=217.*ease;
            Focus.Z+=46.*ease;
            Pitch+=8.f*ease;
        }
        else if(Segment==3)
        {
            Hour=14.1f+1.55f*ease;
            Focus.Y+=96.*ease;
            Focus.Z+=52.*ease;
            Pitch+=26.f*ease;
        }
        else if(Segment==4)
        {
            Hour=15.2f+3.25f*ease;
            Focus=FVector(221.-3.*ease,0.,139.-52.*ease);
            Yaw=28.f-48.f*ease;Pitch=2.f-3.f*ease;
            Radius=127.f+210.f*ease;
            Fov=43.f+12.f*ease;
        }
        else if(Segment==6)
        {
            Hour=14.77f+1.22f*ease;
            Focus.Y+=42.*ease;
            Yaw-=7.f*ease;
            Fov-=7.f*ease;
        }
        else if(Segment==7)
        {
            Hour=18.52f+2.18f*ease;
            Focus+=FVector(-1041.*ease,438.*ease,172.*ease);
            Yaw+=7.f*ease;
            Fov+=5.f*ease;
        }
        else
        {
            Hour=17.89f+.63f*ease;
            Focus+=FVector(-493.*ease,165.*ease,154.*ease);
            Pitch=FMath::Lerp(V.Pitch,3.5f,ease);
            Yaw=FMath::Lerp(V.Yaw,-15.f,ease);
        }
        Aim(Focus,Yaw,Pitch,Radius,Fov,Segment==4);
        const float Blink=FMath::SmoothStep(.251f,.301f,t)*(1.f-FMath::SmoothStep(.315f,.388f,t));
        Expression(Segment==4?Blink:0.f,0.f);
        ApplyTime(I%30==0);
    }
    ++Repeats;
    if(Repeats>=(I==0?(Segment==0?225:109):4))
    {
        FString File=FPaths::ConvertRelativePathToFull(FPaths::ProjectSavedDir()/TEXT("CoastReel")/FString::Printf(TEXT("F%04d.png"),ReelFrame));
        FScreenshotRequest::RequestScreenshot(File,false,false);
        if(ReelFrame%30==0)UE_LOG(LogTemp,Display,TEXT("ASTER_REEL %d / 960"),ReelFrame);
        ++ReelFrame; Repeats=0;
    }
}
void AAsterMode::Interactive(float DT)
{
    APlayerController* PC=GetWorld()->GetFirstPlayerController();
    if(!PC)return;
    if(PC->WasInputKeyJustPressed(EKeys::SpaceBar))SetView((Preset+1)%10);
    if(PC->WasInputKeyJustPressed(EKeys::G))SetView(7);
    if(PC->WasInputKeyJustPressed(EKeys::P))SetView(8);
    if(PC->WasInputKeyJustPressed(EKeys::T))bClock=!bClock;
    if(PC->WasInputKeyJustPressed(EKeys::W))bWind=!bWind;
    if(PC->WasInputKeyJustPressed(EKeys::F)){bDryStreet=!bDryStreet;ApplyTime();}
    if(PC->WasInputKeyJustPressed(EKeys::I)){bUncoupled=!bUncoupled;ApplyTime();}
    if(PC->WasInputKeyJustPressed(EKeys::B))SetInk(InkMode==1?0:1);
    if(PC->WasInputKeyJustPressed(EKeys::X))Goal=Goal>.5f?0.f:1.f;
    if(Posing.IsValid())Posing->Curl=FMath::FInterpConstantTo(Posing->Curl,Goal,DT,.49f);
    if(PC->WasInputKeyJustPressed(EKeys::R))
    {
        bClock=false; bWind=true; bUncoupled=false; bDryStreet=false; Wind=0.f; Pulse=0.f; Goal=1.f; SetInk(0); SetView(0); SetMoment(3);
    }
    static const FKey Keys[]={EKeys::One,EKeys::Two,EKeys::Three,EKeys::Four,EKeys::Five,EKeys::Six,EKeys::Seven,EKeys::Eight,EKeys::Nine};
    for(int32 i=0;i<6;++i)if(PC->WasInputKeyJustPressed(Keys[i])){bClock=false;Wind=0.f;SetMoment(i);}
    const float Seek=(PC->IsInputKeyDown(EKeys::E)?1.f:0.f)-(PC->IsInputKeyDown(EKeys::Q)?1.f:0.f);
    if(Seek!=0.f)bClock=false;
    const float DeltaHour=DT*(bClock?Rate:Seek*.73f);
    Hour+=DeltaHour;
    if(bWind)Pulse+=DT;
    if(bWind) Wind=FMath::Fmod(Wind+DT*.000251f,1.f);
    if(bWind||DeltaHour!=0)ApplyTime();
    if(PC->WasInputKeyJustPressed(EKeys::M))Expression(1.f,.78f);
    if(PC->WasInputKeyJustReleased(EKeys::M))Expression(0.f,0.f);
    if(auto* Cam=Cast<ACameraActor>(PC->GetViewTarget()))
    {
        float Pan=(PC->IsInputKeyDown(EKeys::Right)?1.f:0.f)-(PC->IsInputKeyDown(EKeys::Left)?1.f:0.f);
        float Rise=(PC->IsInputKeyDown(EKeys::Up)?1.f:0.f)-(PC->IsInputKeyDown(EKeys::Down)?1.f:0.f);
        if(Pan!=0.f||Rise!=0.f)
        {
            auto Axis=Cam->GetActorRotation();
            Axis.Yaw+=DT*Pan*33.f;
            Axis.Pitch=FMath::Clamp(Axis.Pitch+DT*Rise*21.f,-56.,83.);
            const auto& A=Looks[Preset];
            Cam->SetActorLocationAndRotation(Port+FVector(A.X,A.Y,A.Z)-Axis.Vector()*A.Radius,Axis);
        }
    }
}
void AAsterMode::EndTest()
{
    if(bBench)
        FFileHelper::SaveStringToFile(Samples,*(FPaths::ProjectSavedDir()/TEXT("Aster/timing.csv")),FFileHelper::EEncodingOptions::ForceUTF8WithoutBOM);
    UE_LOG(LogTemp,Display,TEXT("ASTER test complete"));
    FPlatformMisc::RequestExit(false);
}
void AAsterMode::Tick(float DT)
{
    Super::Tick(DT);
    if(Hero.IsValid())
    {
        const FQuat R=Hero->GetSocketQuaternion(Head) * StartHead.Inverse();
        Hero->SetCustomPrimitiveDataVector3(0,Hero->GetSocketLocation(Head)+R.RotateVector(FVector(2.10,0,11.70)));
        const float Blink=FMath::Clamp(Hero->GetMorphTarget(TEXT("Blink"))+Hero->GetMorphTarget(TEXT("SmileEye")),0.f,1.f);
        Hero->SetCustomPrimitiveDataFloat(30,FMath::Max(Blink,Hero->GetMorphTarget(TEXT("Blink_L"))));
        Hero->SetCustomPrimitiveDataFloat(31,FMath::Max(Blink,Hero->GetMorphTarget(TEXT("Blink_R"))));
        Hero->SetCustomPrimitiveDataVector3(16,R.RotateVector(FVector::ForwardVector));
        Hero->SetCustomPrimitiveDataVector3(20,R.RotateVector(-FVector::RightVector));
        static const FName Vowels[]={TEXT("A"),TEXT("I"),TEXT("U"),TEXT("E"),TEXT("O"),TEXT("Smile"),TEXT("SmileMouth")};
        float Opening=0.f;
        for(const auto& Vowel:Vowels) Opening=FMath::Max(Opening,Hero->GetMorphTarget(Vowel));
        Hero->SetCustomPrimitiveDataFloat(28,1.f-FMath::SmoothStep(.01f,.11f,Opening));
    }
    if(!bCapture && !bBench){Interactive(DT);return;}
#if WITH_EDITOR
    if(FAssetCompilingManager::Get().GetNumRemainingAssets()>0 && Warm<1800) {++Warm;Frame=0;return;}
#endif
    if(bReel){Reel();return;}
    ++Frame;
    if (bBench)
    {
        if(Frame>120 && Frame<=360)
        {
            const double Ms=FPlatformTime::ToMilliseconds(RHIGetGPUFrameCycles());
            Samples+=FString::Printf(TEXT("%d,%d,%s,%.5f,%.5f,%d,%d\n"),Phase,Frame,InkMode==1?TEXT("Old"):TEXT("New"),Ms,1000.0*DT,GNumDrawCallsRHI[0],GNumPrimitivesDrawnRHI[0]);
        }
        if(Frame>=360){if(++Phase>=4){EndTest();return;} SetupPhase();}
    }
    else
    {
        int32 At=Phase==0?230:91;
        if(Frame==At)
        {
            FString ShotName=FString(bDryStreet?TEXT("Dry_"):(bUncoupled?TEXT("NoFill_"):TEXT("")))+Moments[TimeIndex]+TEXT("_")+Shots[Preset];
            const FString Dest=FPaths::ConvertRelativePathToFull(FPaths::ProjectSavedDir()/TEXT("Aster")/(ShotName+TEXT(".png")));
            FScreenshotRequest::RequestScreenshot(Dest,false,false);
        }
        if(Frame>At+8 && !FScreenshotRequest::IsScreenshotRequested())
        {
            if(++Phase>=(bQuick?20:70)){EndTest();return;}
            SetupPhase();
        }
    }
}
