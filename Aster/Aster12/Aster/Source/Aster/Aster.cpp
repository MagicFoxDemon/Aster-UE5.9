#include "Aster.h"
#include "Engine/Texture2D.h"
#include "Components/MeshComponent.h"
#include "DayMeter.h"
#include "Engine/DirectionalLight.h"
#include "Engine/PostProcessVolume.h"
#include "Engine/PointLight.h"
#include "Engine/SpotLight.h"
#include "Components/SpotLightComponent.h"
#include "Components/PointLightComponent.h"
#include "Components/ExponentialHeightFogComponent.h"
#include "Components/DirectionalLightComponent.h"
#include "Components/SkyLightComponent.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/StaticMeshActor.h"
#include "Materials/MaterialInterface.h"
#include "Engine/SkeletalMesh.h"
#include "Animation/SkeletalMeshActor.h"
#include "Components/SkeletalMeshComponent.h"
#include "Components/LightComponent.h"
#include "Camera/CameraActor.h"
#include "Camera/CameraComponent.h"
#include "Camera/PlayerCameraManager.h"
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
    TArray<TPair<int32,FTransform>> WalkBones;
    int32 Ids[12]{};
    FQuat Deltas[12];
    int32 TurnIds[2]={INDEX_NONE,INDEX_NONE};
    FQuat Turn[2]={FQuat::Identity,FQuat::Identity};
    virtual void PreUpdate(UAnimInstance* Instance,float Dt) override
    {
        FAnimInstanceProxy::PreUpdate(Instance,Dt);
        const auto* State=CastChecked<UTailPreviewAnim>(Instance);
        bHasTail=State->bTailValid;
        WalkBones=State->WalkBones;
        for(int i=0;i<2;++i){ TurnIds[i]=State->TurnIds[i]; Turn[i]=State->Turn[i]; }
        if(bHasTail) for(int i=0;i<12;++i)
        {
            Ids[i]=State->MeshIds[i];
            Deltas[i]=FQuat::Slerp(FQuat::Identity,State->Steps[i],State->Curl).GetNormalized();
        }
    }
    virtual bool Evaluate(FPoseContext& Output) override
    {
        Output.ResetToRefPose();
        for(int i=0;i<2;++i) if(TurnIds[i]!=INDEX_NONE && !Turn[i].IsIdentity())
        {
            const auto Id=Output.Pose.GetBoneContainer().MakeCompactPoseIndex(FMeshPoseBoneIndex(TurnIds[i]));
            if(Id.GetInt()==INDEX_NONE)continue;
            auto& Bone=Output.Pose[Id];
            Bone.SetRotation((Turn[i]*Bone.GetRotation()).GetNormalized());
        }
        if(bHasTail) for(int i=0;i<12;++i)
        {
            auto Index=Output.Pose.GetBoneContainer().MakeCompactPoseIndex(FMeshPoseBoneIndex(Ids[i]));
            if(Index.GetInt()!=INDEX_NONE)
            {
                auto& Bone=Output.Pose[Index];
                Bone.SetRotation((Deltas[i]*Bone.GetRotation()).GetNormalized());
            }
        }
        for(const auto& Entry:WalkBones)
        {
            const auto Id=Output.Pose.GetBoneContainer().MakeCompactPoseIndex(FMeshPoseBoneIndex(Entry.Key));
            if(Id.GetInt()!=INDEX_NONE)Output.Pose[Id]=Entry.Value;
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
    Anim->TurnIds[1]=Hero->GetBoneIndex(TEXT("J_Bip_C_Head"));
    Anim->TurnIds[0]=Hero->GetBoneIndex(TEXT("J_Bip_C_Neck"));
    for(int i=0;i<2;++i) if(Anim->TurnIds[i]!=INDEX_NONE)
    {
        FQuat Parent=FQuat::Identity;
        for(int j=Ref.GetParentIndex(Anim->TurnIds[i]);j!=INDEX_NONE;j=Ref.GetParentIndex(j))
            Parent=Locals[j].GetRotation()*Parent;
        Anim->TurnBasis[i]=(Hero->GetComponentQuat()*Parent).GetNormalized();
    }
    UE_LOG(LogTemp,Display,TEXT("EYE_RIG neck=%d head=%d"),Anim->TurnIds[0],Anim->TurnIds[1]);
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
constexpr int32 Minutes[]={340,480,720,930,1108,1290};
static const TCHAR* Scenes[]={TEXT("Dawn"),TEXT("Morning"),TEXT("Noon"),TEXT("Afternoon"),TEXT("Sunset"),TEXT("Night"),TEXT("Eaves"),TEXT("Window"),TEXT("Neon"),TEXT("Black"),TEXT("Torch")};
static const TCHAR* Views[]={TEXT("Wide"),TEXT("Close"),TEXT("Street"),TEXT("Water"),TEXT("Bay")};
constexpr int32 Rig[]={0,0,0,0,0,0,2,6,7,9,10};
const FVector Port(-23000.,0.,-1500.);
const FName Head(TEXT("J_Bip_C_Head"));
}
#include "LiquidLab.inl"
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
    InstallLights();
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
        ModernEye=Hero->GetMaterial(InkIndex);
        OriginalEye=LoadObject<UMaterialInterface>(nullptr,TEXT("/Game/Face03/MI_F03_LS_Features.MI_F03_LS_Features"));
        Veil(false);
        UE_LOG(LogTemp,Display,TEXT("ASTER_12 slot=%d overlay=%s"),InkIndex,*GetNameSafe(Hero->GetOverlayMaterial(true,InkIndex)));
        StartHead=Hero->GetSocketQuaternion(Head);
        AzureRest=Hero->GetOwner()->GetActorQuat();
        const auto* Sk=Hero->GetSkeletalMeshAsset();
        UE_LOG(LogTemp,Display,TEXT("ASTER mesh=%s slots=%d bones=%d head=%d morphs=%d pos=%s"),*GetNameSafe(Sk),Hero->GetNumMaterials(),Hero->GetNumBones(),Hero->GetBoneIndex(Head),Sk ? Sk->GetMorphTargets().Num() : 0,*Hero->GetSocketLocation(Head).ToString());
        for(int32 Slot=0;Slot<Hero->GetNumMaterials();++Slot)
            UE_LOG(LogTemp,Display,TEXT("ASTER slot[%d] %s"),Slot,*GetNameSafe(Hero->GetMaterial(Slot)));
    }
    bLiquidLab=FParse::Param(FCommandLine::Get(),TEXT("LiquidLab"));
    if(bLiquidLab){StartLiquid();return;}
    bReel=FParse::Param(FCommandLine::Get(),TEXT("AsterReel"));
    bEyeMovie=FParse::Param(FCommandLine::Get(),TEXT("AsterEyeMovie"));
    bEyeStill=FParse::Param(FCommandLine::Get(),TEXT("AsterEyeStill"));
    bEyePilot=FParse::Param(FCommandLine::Get(),TEXT("EyePilot"));
    bCapture=bEyeMovie || bEyeStill || bReel || FParse::Param(FCommandLine::Get(),TEXT("AsterCapture"));
    if (bReel) IFileManager::Get().MakeDirectory(*(FPaths::ProjectSavedDir()/TEXT("AfterlightReel")),true);
    bChromaStudio=FParse::Param(FCommandLine::Get(),TEXT("ChromaStudio"));
    bSilk=FParse::Param(FCommandLine::Get(),TEXT("SilkStudio"));
    bSilkParams=FParse::Param(FCommandLine::Get(),TEXT("TuneOnly"));
    bSilkOnly=FParse::Param(FCommandLine::Get(),TEXT("SilkOnly"));
    if(bSilkParams)SilkMode=1;
    bChromaFilm=FParse::Param(FCommandLine::Get(),TEXT("ChromaSweep"));
    bPure=FParse::Param(FCommandLine::Get(),TEXT("ChromaPure"));
    bBench=FParse::Param(FCommandLine::Get(),TEXT("AsterBench"));
    // Normal play uses the serialized Pearl + SilkInk pair. Archival studies
    // explicitly restore the pre-Silk pair to keep the control frames comparable.
    const bool Stock=FParse::Param(FCommandLine::Get(),TEXT("AsterVanilla"));
    RestoreLocalLighting();
    // Resolve the preset once, before registering Laseta and any Crowd copies.
    const TCHAR* BloomArgs=FCommandLine::Get();
    bVeilLab=FParse::Param(BloomArgs,TEXT("VeilLab"));
    bMotionLab=FParse::Param(BloomArgs,TEXT("MotionLab"));
    bBloomAudit=FParse::Param(FCommandLine::Get(),TEXT("BloomAudit"));
    bAzureAudit=FParse::Param(FCommandLine::Get(),TEXT("AzureAudit"));
    bLampLab=FParse::Param(FCommandLine::Get(),TEXT("LampLab"));
    bAudit15=FParse::Param(FCommandLine::Get(),TEXT("Audit15"));
    bFringeStudy=bCapture && FParse::Param(FCommandLine::Get(),TEXT("FringeStudy"));
    bNightReview=bFringeStudy || FParse::Param(FCommandLine::Get(),TEXT("NocturneStudy"));
    bCrossing=FParse::Param(FCommandLine::Get(),TEXT("NocturneCrossing"));
    const bool Archive=(bCapture || bBench || bChromaStudio || Stock) && !bSilk && !bNightReview && !bCrossing;
    bNightAvailable=!Archive && !bSilk && !Stock;
    const bool OldStudy=Archive || bSilk || bNightReview || bCrossing || bAudit15 || bLampLab || bAzureAudit;
    if(!Stock && !FParse::Param(BloomArgs,TEXT("BloomOff")))
    {
        if(FParse::Param(BloomArgs,TEXT("BloomPaint"))) BloomLook=EBloomLook::Paint;
        else if(FParse::Param(BloomArgs,TEXT("BloomLayers"))) BloomLook=EBloomLook::Layers;
        else if(FParse::Param(BloomArgs,TEXT("BloomCompare")) || FParse::Param(BloomArgs,TEXT("BloomSkin"))) BloomLook=EBloomLook::First;
        else if(!OldStudy) BloomLook=EBloomLook::Paint;
    }
    if(bSilk)RefreshMeter();
    if(bNightAvailable && Hero.IsValid())
    {
        StartDayMeter(GetWorld());
        bMeterStarted=true;
        RefreshMeter();
    }
    bChroma=bChromaStudio || !Archive || FParse::Param(FCommandLine::Get(),TEXT("Chroma"));
    if(Archive && Hero.IsValid()) {SilkMode=0;SilkApply();}
    bQuick=FParse::Param(FCommandLine::Get(),TEXT("AsterQuick"));
    bCrowdDemo=FParse::Param(FCommandLine::Get(),TEXT("Crowd"));
    if(bNightAvailable && !bNightReview && !bCrossing && !bAudit15)SetupCrowd();
    if(BloomLook!=EBloomLook::Off)ApplyBloom(Hero.Get());
    else UE_LOG(LogTemp,Display,TEXT("BLOOM_OFF"));
    if(bCrowdDemo){BeginCrowdPreview();return;}
    if(bNightReview || bCrossing)
    {
        if(!bNightAvailable || !Sun.IsValid() || !Dome.IsValid() || !Hero.IsValid() ||
           !InkVolume.IsValid() || !Posing.IsValid() || !SkyMat || !ModernEye)
        {
            UE_LOG(LogTemp,Error,TEXT("Nocturne scene incomplete"));FPlatformMisc::RequestExitWithStatus(false,2);return;
        }
        NightFolder=FPaths::ConvertRelativePathToFull(FPaths::ProjectSavedDir()/(bFringeStudy?TEXT("Fringe"):TEXT("Nocturne")));
        if(bCrossing)NightFolder/=TEXT("Crossing");
        if(bCapture)for(const TCHAR* Track:{TEXT("Before"),TEXT("After")})
            IFileManager::Get().MakeDirectory(*(NightFolder/Track),true);
        SetInk(0);SetAO(4);ShadowMode(0);
        SelectNightMode(bCapture && !bFringeStudy?0:2);
        if(bCrossing)BeginCrossing();
        return;
    }
    if (bBench || bCapture)
    {
        IFileManager::Get().MakeDirectory(*(FPaths::ProjectSavedDir()/TEXT("Aster")),true);
        if(CoastMats.Num()==0 || !SkyMat || !Dome.IsValid() || !Haze.IsValid() || !Hero.IsValid() || !Sun.IsValid() || !InkVolume.IsValid() || !Posing.IsValid()) { UE_LOG(LogTemp,Error,TEXT("ASTER Missing scene actors")); FPlatformMisc::RequestExitWithStatus(false,2); return; }
        Samples=TEXT("phase,frame,mode,gpu_ms,delta_ms,rhi_draws,rhi_prims\n");
        if(bChromaStudio)
        {
            for(const TCHAR* Folder:{TEXT("Before"),TEXT("After"),TEXT("NoEdge")})
                IFileManager::Get().MakeDirectory(*(FPaths::ProjectSavedDir()/TEXT("Croma")/Folder),true);
            ShadowMode(0);
        }
        else if(bEyeMovie || bEyeStill)
        {
            if(!ModernEye || !OriginalEye || ModernEye->GetName()!=TEXT("MI_AsterEye_Laseta") || Posing->TurnIds[1]==INDEX_NONE)
            {
                UE_LOG(LogTemp,Error,TEXT("Missing Aster Eye binding or head"));FPlatformMisc::RequestExitWithStatus(false,3);return;
            }
            SetAO(4); SetInk(0); ShadowMode(0);
            for(const TCHAR* Dir:{TEXT("On"),TEXT("Off"),TEXT("Before"),TEXT("After")})
                IFileManager::Get().MakeDirectory(*(FPaths::ProjectSavedDir()/TEXT("Eye")/Dir),true);
        }
        else if(bReel)
        {
            SetAO(4);
            SetInk(0);
            ShadowMode(0);
            UE_LOG(LogTemp,Display,TEXT("ASTER_REEL_AO Mix"));
        }
        else SetupPhase();
    }
    else if(bSilk){SetInk(0);ShadowMode(0);SilkView(0);}
    else if(bChromaStudio) {ShadowMode(0);ChromaView(0);}
    else
    {
        SetView(4);
        if(bNightAvailable)ApplyNocturne();
        if(Hero.IsValid() && InkVolume.IsValid())
        {
            const auto& Stack=InkVolume->Settings.WeightedBlendables.Array;
            const auto* Cam=CastChecked<ACameraActor>(GetWorld()->GetFirstPlayerController()->GetViewTarget());
            const int32 Bits=Cam->GetCameraComponent()->PostProcessSettings.UserFlags;
            UE_LOG(LogTemp,Display,TEXT("ASTER_NOCTURNE_DEFAULT automatic=%d enabled=%d slot=12"),
                int(bNightAvailable && NightMode==2),int((Bits&(1<<19))!=0));
            UE_LOG(LogTemp,Display,TEXT("ASTER_LOCAL_DEFAULT lantern=%d azure=%d"),
                int(bNightAvailable && bLocalKey),int(bNightAvailable && bLocalKey && bAzureEnabled));
            UE_LOG(LogTemp,Display,TEXT("ASTER_PLAY hair=%s post=%s chroma=%d edge=%d"),
                *GetNameSafe(Hero->GetMaterial(Hero->GetMaterialIndex(TEXT("LH_Hair")))),
                Stack.Num()==1?*GetNameSafe(Stack[0].Object.Get()):TEXT("invalid"),
                int((Bits & (1<<29))!=0),int((Bits & (1<<30))==0));
        }
    }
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
            MeterSkyShell=*It;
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
    if(Preset==2){SunAz=145.f;SunAlt=34.f;}
    if(Preset>=3 && Preset<=5){SunAz=243.f;SunAlt=38.f;}
    if(Preset==6){SunAz=114.f;SunAlt=20.5f;}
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
    if(InkVolume.IsValid()) InkVolume->bEnabled=true;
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
    const FVector Eye=Stage+Target-Facing.Vector()*Radius;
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
        P.DepthOfFieldFstop=bLegacy?(IsPortrait?9.f:20.f):(IsPortrait?7.8f:9.5f);
        break;
    }
}
void AAsterMode::InstallLights()
{
    for(int32 i=0;i<5;++i)
    {
        AActor* A=nullptr;
        if(i==3) A=GetWorld()->SpawnActor<ASpotLight>();
        else A=GetWorld()->SpawnActor<APointLight>();
        auto* P=A->FindComponentByClass<UPointLightComponent>();
        P->SetMobility(EComponentMobility::Movable);
        P->SetVisibility(false);
        P->SetCastShadows(true);
        P->SetIntensityUnits(ELightUnits::Lumens);
        P->SetIntensity(0.f);
        P->SetAttenuationRadius(i==3?845.f:463.f);
        P->SetSourceRadius(i==3?4.f:15.f);
        P->SetSoftSourceRadius(i==3?7.f:20.f);
        P->SetSpecularScale(i==3?.59f:.42f);
        if(auto* Spot=Cast<USpotLightComponent>(P))
        {
            Spot->SetOuterConeAngle(21.f);
            Spot->SetInnerConeAngle(9.f);
        }
        Practicals.Add(P);
    }
}
void AAsterMode::Relight()
{
    const bool Dark=Preset>=9;
    for(TActorIterator<AActor> It(GetWorld());It;++It)
        if(It->ActorHasTag(TEXT("Cumulus")))It->SetActorHiddenInGame(Dark);
    Haze->SetVisibility(!Dark);
    Dome->SetVisibility(!Dark);
    auto* Solar=Sun->FindComponentByClass<UDirectionalLightComponent>();
    Solar->SetVisibility(!Dark);
    if(Dark)
    {
        Solar->SetIntensity(0.f);
        Dome->SetIntensity(0.f);
        for(auto& P:PierLights)if(P.IsValid())P->SetIntensity(0.f);
    }
    if(Preset>=3 && Preset<=5)
    {
        Solar->SetLightColor(FLinearColor::White);
        Solar->SetIntensity(5.4f);
    }
    if(Preset==6)
    {
        Solar->SetLightColor(FLinearColor(.66f,.833f,1.f));
        Solar->SetIntensity(3.84f);
    }
    for(auto& P:Practicals)if(P.IsValid()){P->SetIntensity(0.f);P->SetVisibility(false);}
    auto Lamp=[&](int i,FVector Offset,FLinearColor Tint,float Flux)
    {
        auto* P=Practicals[i].Get();
        P->GetOwner()->SetActorLocation(Stage+Offset);
        if(i==3)P->GetOwner()->SetActorRotation((FVector(0.,3.,122.)-Offset).Rotation());
        P->SetLightColor(Tint);
        P->SetIntensity(Flux);
        P->SetVisibility(true);
    };
    if(Preset==6)Lamp(0,FVector(-56,135,133),FLinearColor(1.f,.453f,.187f),104.f);
    if(Preset==7)
    {
        Lamp(1,FVector(8,160,154),FLinearColor(.067f,.568f,1.f),99.f);
        Lamp(2,FVector(42,-135,147),FLinearColor(1.f,.055f,.194f),70.f);
    }
    // Cool harbour lamp across the warm pier light. Both exert a measurable influence.
    if(Preset==8)Lamp(4,FVector(85,-211,238),FLinearColor(.24f,.586f,1.f),145.f);
    if(Preset==10)Lamp(3,FVector(184,-41,166),FLinearColor(1.f,.927f,.852f),26.f);
}
// Post only. Both sides use the same 0.11.1 illumination and photometric exposure.
void AAsterMode::Version(bool Old)
{
    bLegacy=Old;
    if(auto* PC=GetWorld()->GetFirstPlayerController())
        if(PC->PlayerCameraManager)PC->PlayerCameraManager->SetGameCameraCutThisFrame();
    const float Night=1.f-FMath::SmoothStep(-11.f,-1.f,SunAlt);
    const float Gold=(1.f-FMath::SmoothStep(3.f,31.f,SunAlt))*(1.f-Night);
    const bool Portrait=Lens==1;
    for(TActorIterator<ACameraActor> It(GetWorld());It;++It)
    {
        if(!It->ActorHasTag(TEXT("View1")))continue;
        auto& P=It->GetCameraComponent()->PostProcessSettings;
        P.bOverride_UserFlags=true;
        // Bits 0..5 golden hour, 6 bypass, 7 reserved for legacy lighting (off),
        // 8 dawn, 9 bypass short-range lens diffusion. Keep scene and ink flags.
        P.UserFlags=(P.UserFlags&~1023)|FMath::RoundToInt(Gold*63.f)|(Old?64:0)|
            (Hour<12.f?256:0)|(bNoDiffuse?512:0);
        P.UserFlags=(P.UserFlags & ~((1<<29)|(1<<30))) | (bChroma?(1<<29):0) | (bChroma && !bPigment?(1<<30):0);
        P.bOverride_BloomSizeScale=!Old;
        P.bOverride_FilmShoulder=!Old;
        P.bOverride_FilmSlope=!Old;
        P.bOverride_Bloom1Tint=!Old;
        P.bOverride_Bloom2Tint=!Old;
        P.bOverride_Bloom3Tint=!Old;
        P.bOverride_Bloom4Tint=!Old;
        P.bOverride_Bloom5Tint=!Old;
        P.bOverride_Bloom6Tint=!Old;
        if(!Old)
        {
            P.FilmToe=.493f;
            P.FilmShoulder=.288f;
            P.FilmSlope=.891f;
            P.VignetteIntensity=.096f+.069f*Night+.021f*Gold;
            P.ColorSaturation=FVector4(1.002,1.012,1.027,1.018);
            P.ColorGainShadows=FVector4(.981,1.018,1.063,1.046);
            P.ColorGainHighlights=FVector4(1.036,1.019,.994,1.008);
            P.BloomIntensity=(.587f+.389f*Gold+.304f*Night)*(Portrait?.768f:1.f);
            P.BloomThreshold=(.89f-.249f*Gold-.512f*Night)+(Portrait?.125f:0.f);
            P.BloomSizeScale=4.046f+.81f*Gold+.43f*Night;
            P.Bloom1Tint=FLinearColor(.298f,.298f,.304f);
            P.Bloom2Tint=FLinearColor(.193f,.187f,.178f);
            P.Bloom3Tint=FLinearColor(.172f,.152f,.151f);
            P.Bloom4Tint=FLinearColor(.101f,.092f,.105f);
            P.Bloom5Tint=FLinearColor(.064f,.051f,.069f);
            P.Bloom6Tint=FLinearColor(.036f,.033f,.047f);
        }
    }
}
void AAsterMode::Compose()
{
    if(Study>=6)
    {
        const float Yaw=Preset==6?10.f:(Preset==7?-9.f:-15.f);
        if(Lens==1)Aim(FVector(2,0,140),Yaw+Orbit,2.f+Elev,126.f,41.f,true);
        else Aim(FVector(0,0,87),Yaw+Orbit,-2.f+Elev,335.f,58.f,false);
        return;
    }
    // Camera coordinates relative to the same promenade origin for every clock time.
    switch(Lens)
    {
        case 1: Aim(FVector(1,0,141),-37.f+Orbit,2.f+Elev,132.f,43.f,true);break;
        case 2: Aim(FVector(527,-1228+Travel,122),-92.f+Orbit,5.f+Elev,0.f,82.f,false);break;
        case 3: Aim(FVector(-250,-1620+Travel,96),-54.f+Orbit,-10.f+Elev,0.f,74.f,false);break;
        case 4: Aim(FVector(-1850,-2370+Travel,285),32.f+Orbit,1.f+Elev,0.f,57.f,false);break;
        default: Aim(FVector(-4,-3,87),-19.f+Orbit,-2.f+Elev,342.f,57.f,false);break;
    }
}
void AAsterMode::SetView(int32 Index)
{
    Study=(Index+11)%11;
    Preset=Rig[Study];
    if(Study>=6 && Lens>1)Lens=0;
    Stage=Port+FVector(220,0,0);
    if(Study>=6)Stage=FVector(32000.,4300.*double(Preset<8?Preset-2:Preset-3),1200.);
    if(bNightAvailable || bSilk){Reading=FPortraitLight();ResetCrowd();}
    Hero->GetOwner()->SetActorLocation(Stage,false,nullptr,ETeleportType::TeleportPhysics);
    Pulse=2.f;
    Shot(1);
    Compose();
    SetMoment(Study<6?Study:(Preset>=7?5:2));
    Relight();
    Version(bLegacy);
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
    int32 Pair=Phase/2;
    bLegacy=(Phase%2)==0;
    if(bBench)
    {
        static constexpr int32 Benches[]={21,7,35};
        Pair=Benches[Phase/4];
        bLegacy=Phase%4==0 || Phase%4==3;
    }
    else if(bQuick)
    {
        static constexpr int Checks[]={20,21,7,4,11,18,27,30,33,35,37,39};
        Pair=Checks[Pair];
    }
    Lens=Pair<30?Pair%5:(Pair-30)%2;
    SetView(Pair<30?Pair/5:6+(Pair-30)/2);
    ShadowMode(0);
    ShotName=FString(bLegacy?TEXT("Old_"):TEXT("New_"))+Scenes[Study]+TEXT("_")+Views[Lens];
    auto* Cam=CastChecked<ACameraActor>(GetWorld()->GetFirstPlayerController()->GetViewTarget());
    checkf(Cam->GetCameraComponent()->FieldOfView>=30.f,TEXT("Invalid review FOV"));
    const auto& P=Cam->GetCameraComponent()->PostProcessSettings;
    UE_LOG(LogTemp,Display,TEXT("ASTER pass %s xyz=%s rot=%s fov=%.3f ev=%.5f hero=%s"),
        *ShotName,*Cam->GetActorLocation().ToString(),*Cam->GetActorRotation().ToString(),
        Cam->GetCameraComponent()->FieldOfView,P.AutoExposureBias,*Hero->GetComponentLocation().ToString());
    UE_LOG(LogTemp,Display,TEXT("AFTERLIGHT shot=%s flags=%d aperture=%.3f focus=%.3f bloom=%.4f"),
        *ShotName,P.UserFlags,P.DepthOfFieldFstop,P.DepthOfFieldFocalDistance,P.BloomIntensity);
}
void AAsterMode::Reel()
{
    if(FScreenshotRequest::IsScreenshotRequested())return;
    if(ReelFrame>=960){EndTest();return;}
    static constexpr int32 Route[]={0,1,2,3,4,4,5,8};
    static constexpr int32 Lenses[]={4,2,1,3,0,1,2,1};
    const int32 Segment=ReelFrame/120;
    const int32 I=ReelFrame%60;
    if(Repeats==0)
    {
        const float t=float(I)/59.f;
        const float ease=.5f-.5f*FMath::Cos(PI*t);
        const float arc=2.f*ease-1.f;
        Lens=Lenses[Segment];
        Orbit=arc*(Lens==1?10.f:(Lens==0?13.f:4.75f));
        Elev=1.36f*FMath::Sin(PI*t);
        Travel=Lens==2?arc*159.f:(Lens>2?arc*89.f:0.f);
        if(I==0)
        {
            bLegacy=(ReelFrame%120)<60;
            SetView(Route[Segment]);
        }
        else Compose();
        const float Blink=FMath::SmoothStep(.434f,.482f,t)*(1.f-FMath::SmoothStep(.498f,.553f,t));
        Expression(Segment==2 || Segment==7?Blink:0.f,0.f);
    }
    ++Repeats;
    if(Repeats>=(I==0?(ReelFrame==0?229:153):3))
    {
        FString File=FPaths::ConvertRelativePathToFull(FPaths::ProjectSavedDir()/TEXT("AfterlightReel")/FString::Printf(TEXT("F%04d.png"),ReelFrame));
        FScreenshotRequest::RequestScreenshot(File,false,false);
        if(ReelFrame%30==0)UE_LOG(LogTemp,Display,TEXT("ASTER_REEL %d / 960"),ReelFrame);
        ++ReelFrame; Repeats=0;
    }
}
// Startup and ordinary play reset must agree, including explicit comparison flags.
void AAsterMode::RestoreLocalLighting()
{
    bLocalKey=!FParse::Param(FCommandLine::Get(),TEXT("LampOff"));
    bAzureEnabled=!FParse::Param(FCommandLine::Get(),TEXT("AzureOff"));
}
void AAsterMode::Interactive(float DT)
{
    APlayerController* PC=GetWorld()->GetFirstPlayerController();
    if(!PC)return;
    if(bSilk)
    {
        if(PC->WasInputKeyJustPressed(EKeys::SpaceBar))SilkView(SilkScene+1);
        if(PC->WasInputKeyJustPressed(EKeys::BackSpace))SilkView(SilkScene-1);
        if(PC->WasInputKeyJustPressed(EKeys::One)){SilkMode=0;SilkApply();}
        if(PC->WasInputKeyJustPressed(EKeys::Two)){SilkMode=1;SilkApply();}
        if(PC->WasInputKeyJustPressed(EKeys::Three)){SilkMode=2;SilkApply();}
        if(PC->WasInputKeyJustPressed(EKeys::Tab)){SilkRecipe=(SilkRecipe+1)%3;SilkMode=FMath::Max(1,SilkMode);SilkApply();}
        if(PC->WasInputKeyJustPressed(EKeys::R)){SilkMode=2;SilkRecipe=0;SilkView(0);}
        if(PC->WasInputKeyJustPressed(EKeys::M)){Hero->SetMorphTarget(TEXT("Blink_L"),0.f);Expression(1.f,.81f);}
        if(PC->WasInputKeyJustReleased(EKeys::M))SilkView(SilkScene);
        return;
    }
    if(bNightAvailable && PC->WasInputKeyJustPressed(EKeys::J))bLocalKey=!bLocalKey;
    if(bNightAvailable && PC->WasInputKeyJustPressed(EKeys::N))SelectNightMode((NightMode+1)%3);
    if(PC->WasInputKeyJustPressed(EKeys::P))
    {
        bChroma=!bChroma;
        if(!bChromaStudio){SilkMode=bChroma?2:0;SilkApply();}
        ChromaToggle();
    }
    if(PC->WasInputKeyJustPressed(EKeys::K)){bPigment=!bPigment;ChromaToggle();}
    if(bChromaStudio)
    {
        if(PC->WasInputKeyJustPressed(EKeys::SpaceBar))ChromaView(CScene+1);
        if(PC->WasInputKeyJustPressed(EKeys::BackSpace))ChromaView(CScene-1);
        if(PC->WasInputKeyJustPressed(EKeys::R)){bChroma=true;bPigment=true;ChromaView(0);}
        if(PC->WasInputKeyJustPressed(EKeys::M))Expression(1.f,.78f);
        if(PC->WasInputKeyJustReleased(EKeys::M))Expression(0.f,0.f);
        if(PC->WasInputKeyJustPressed(EKeys::E))UseEye(!bEyeOff);
        return;
    }
    if(PC->WasInputKeyJustPressed(EKeys::SpaceBar))SetView(Study+1);
    if(PC->WasInputKeyJustPressed(EKeys::BackSpace))SetView(Study-1);
    if(PC->WasInputKeyJustPressed(EKeys::V)){Lens=(Lens+1)%(Study<6?5:2);SetView(Study);}
    if(PC->WasInputKeyJustPressed(EKeys::E))UseEye(!bEyeOff);
    if(PC->WasInputKeyJustPressed(EKeys::B)){bLegacy=!bLegacy;SetView(Study);}
    if(PC->WasInputKeyJustPressed(EKeys::D)){bNoDiffuse=!bNoDiffuse;SetView(Study);}
    if(PC->WasInputKeyJustPressed(EKeys::C))ShadowMode(MergeMode==0?2:0);
    if(PC->WasInputKeyJustPressed(EKeys::I))SetInk(InkMode==1?0:1);
    if(PC->WasInputKeyJustPressed(EKeys::X))Goal=Goal>.5f?0.f:1.f;
    if(Posing.IsValid())Posing->Curl=FMath::FInterpConstantTo(Posing->Curl,Goal,DT,.49f);
    if(PC->WasInputKeyJustPressed(EKeys::R))
    {
        RestoreLocalLighting();
        if(bNightAvailable)SelectNightMode(2);
        bChroma=!FParse::Param(FCommandLine::Get(),TEXT("AsterVanilla"));
        bPigment=true;SilkRecipe=0;SilkMode=bChroma?2:0;SilkApply();
        UseEye(false); Orbit=0; Elev=0; Goal=1; SetInk(0); ShadowMode(0); Lens=0; bNoDiffuse=false; bLegacy=false; SetView(4);
    }
    static const FKey Keys[]={EKeys::One,EKeys::Two,EKeys::Three,EKeys::Four,EKeys::Five,EKeys::Six};
    for(int32 i=0;i<6;++i)if(PC->WasInputKeyJustPressed(Keys[i]))SetView(i);
    if(PC->WasInputKeyJustPressed(EKeys::M))Expression(1.f,.78f);
    if(PC->WasInputKeyJustReleased(EKeys::M))Expression(0.f,0.f);
    float Pan=(PC->IsInputKeyDown(EKeys::Right)?1.f:0.f)-(PC->IsInputKeyDown(EKeys::Left)?1.f:0.f);
    float Rise=(PC->IsInputKeyDown(EKeys::Up)?1.f:0.f)-(PC->IsInputKeyDown(EKeys::Down)?1.f:0.f);
    if(Pan!=0.f || Rise!=0.f)
    {
        Orbit=FMath::Clamp(Orbit+DT*Pan*28.f,-54.f,54.f);
        Elev=FMath::Clamp(Elev+DT*Rise*21.f,-15.f,14.f);
        Compose();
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
    if(bVeilLab){TickVeil(DT);return;}
    if(bLiquidLab){UpdateLiquid(DT);return;}
    if(Hero.IsValid())
    {
        const FQuat R=Hero->GetSocketQuaternion(Head) * StartHead.Inverse();
        Hero->SetCustomPrimitiveDataVector3(0,Hero->GetSocketLocation(Head)+R.RotateVector(FVector(2.10,0,11.70)));
        const float Blink=FMath::Clamp(Hero->GetMorphTarget(TEXT("Blink"))+Hero->GetMorphTarget(TEXT("SmileEye")),0.f,1.f);
        // Laseta UV left/right are image halves. The imported Blink_L closes the other half.
        Hero->SetCustomPrimitiveDataFloat(31,FMath::Clamp(Blink+Hero->GetMorphTarget(TEXT("Blink_L"))+Hero->GetMorphTarget(TEXT("SmileEye_L")),0.f,1.f));
        Hero->SetCustomPrimitiveDataFloat(30,FMath::Clamp(Blink+Hero->GetMorphTarget(TEXT("Blink_R"))+Hero->GetMorphTarget(TEXT("SmileEye_R")),0.f,1.f));
        Hero->SetCustomPrimitiveDataVector3(16,R.RotateVector(FVector::ForwardVector));
        Hero->SetCustomPrimitiveDataVector3(20,R.RotateVector(-FVector::RightVector));
        static const FName Vowels[]={TEXT("A"),TEXT("I"),TEXT("U"),TEXT("E"),TEXT("O"),TEXT("Smile"),TEXT("SmileMouth")};
        float Opening=0.f;
        for(const auto& Vowel:Vowels) Opening=FMath::Max(Opening,Hero->GetMorphTarget(Vowel));
        Hero->SetCustomPrimitiveDataFloat(28,1.f-FMath::SmoothStep(.01f,.11f,Opening));
    }
    if(bMotionLab){TickMotion(DT);return;}
    if(bCrowdDemo){TickCrowdPreview(DT);return;}
    if(bBloomAudit){AuditBloom(DT);return;}
    if(bAzureAudit){AuditAzure(DT);return;}
    if(bLampLab){AuditLamps(DT);return;}
    if(bAudit15){AuditBacklight();return;}
    if(bSilk && SilkMode==2)MeterHero(DT);
    if(bNightAvailable)
    {
#if WITH_EDITOR
        if(bCapture && FAssetCompilingManager::Get().GetNumRemainingAssets()>0 && Warm<2400){++Warm;return;}
#endif
        if(bCrossing){TickCrossing(DT);return;}
        if(bNightReview){CaptureNight();return;}
        Interactive(DT);
        MeterHero(DT);
        return;
    }
    if(!bCapture && !bBench){Interactive(DT);return;}
#if WITH_EDITOR
    if(FAssetCompilingManager::Get().GetNumRemainingAssets()>0 && Warm<1800) {++Warm;Frame=0;return;}
#endif
    if(bSilk && !bChromaFilm){SilkCapture();return;}
    if(bChromaStudio){if(bChromaFilm)ChromaSweep();else ChromaCapture();return;}
    if(bEyeMovie || bEyeStill){EyeSequence();return;}
    if(bReel){Reel();return;}
    ++Frame;
    if (bBench)
    {
        if(Frame>120 && Frame<=360)
        {
            const double Ms=FPlatformTime::ToMilliseconds(RHIGetGPUFrameCycles());
            Samples+=FString::Printf(TEXT("%d,%d,%s,%.5f,%.5f,%d,%d\n"),Phase,Frame,bLegacy?TEXT("Old"):TEXT("New"),Ms,1000.0*DT,GNumDrawCallsRHI[0],GNumPrimitivesDrawnRHI[0]);
        }
        if(Frame>=360){if(++Phase>=12){EndTest();return;} SetupPhase();}
    }
    else
    {
        int32 At=Preset>=9?340:(Phase==0?226:129);
        if(Frame==At)
        {
            const FString Dest=FPaths::ConvertRelativePathToFull(FPaths::ProjectSavedDir()/TEXT("Aster")/(ShotName+TEXT(".png")));
            FScreenshotRequest::RequestScreenshot(Dest,false,false);
        }
        if(Frame>At+8 && !FScreenshotRequest::IsScreenshotRequested())
        {
            if(++Phase>=(bQuick?24:80)){EndTest();return;}
            SetupPhase();
        }
    }
}

#include "EyeReview.inl"
#include "ChromaReview.inl"
#include "SilkReview.inl"
#include "Dayroom.inl"
#include "SunAccess.inl"
#include "Nocturne.inl"
#include "SilkAudit15.inl"
#include "LampAudit.inl"
#include "AzureAudit.inl"
#include "BloomAudit.inl"

#include "CrowdLighting.inl"
#include "LasetaWalk.inl"
#include "CrowdPreview.inl"
#include "MotionLab.inl"
#include "VeilLab.inl"
