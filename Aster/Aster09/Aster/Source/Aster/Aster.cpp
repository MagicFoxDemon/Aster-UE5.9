#include "Aster.h"
#include "Engine/DirectionalLight.h"
#include "Engine/PostProcessVolume.h"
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
struct FPortraitLook {float Angle,Height,FocusZ,Radius,Fov,Elev,Az,Power,FocusX,FocusY,Curve;};
constexpr FPortraitLook Looks[] = {
    {-13,2,141.5f,126,41,31,145,4.28f,0,0,1}, // Portrait
    {-73,2,141,125,41,22,112,4.2f,0,0,1}, // Profile
    {12,3,141,78,32,33,159,4.18f,0,0,1}, // Bangs
    {20,0,112,196,54,17,41,4.5f,0,0,1}, // Rim
    {15,4,113,115,36,32,147,4.2f,0,0,1}, // Plate
    {-23,3,87,102,33,30,118,4.22f,1,-41,1}, // Hand
    {-17,7,81,117,41,32,-128,4.3f,0,0,1}, // Skirt
    {26,2,30.8f,137,49,29,147,4.22f,0,0,1}, // Boots
    {-31,0,95,145,47,18,-26,4.25f,-25,-34,1}, // Wing
    {-196,3,52,139,56,25,14,4.2f,-38,-23,1}, // Curl
    {-91,4,86,61,28,28,121,4.35f,-146,0,0}, // Blade
    {154,7,110,194,51,31,-45,4.25f,0,0,1}, // Back
    {-29,3,84,305,58,29,151,4.28f,-7,-8,1}, // Hero
    {-51,1,84,305,58,10,-41,4.4f,-9,-8,1}, // Dusk
    {-25,0,84,543,58,28,129,4.28f,-7,-7,1}, // Far
    {26,3,140.5f,119,40,18,-131,4.4f,0,0,1}, // Smile
};
struct FShot {const TCHAR* Name; int Look; int Style;};
const FShot Stills[] = {
    {TEXT("NewPortrait"),0,0},
    {TEXT("NewProfile"),1,0},
    {TEXT("NewBangs"),2,0},
    {TEXT("NewRim"),3,0},
    {TEXT("NewPlate"),4,0},
    {TEXT("NewHand"),5,0},
    {TEXT("NewSkirt"),6,0},
    {TEXT("NewBoots"),7,0},
    {TEXT("NewWing"),8,0},
    {TEXT("NewCurl"),9,0},
    {TEXT("NewBlade"),10,0},
    {TEXT("NewBack"),11,0},
    {TEXT("NewHero"),12,0},
    {TEXT("NewDusk"),13,0},
    {TEXT("NewFar"),14,0},
    {TEXT("NewSmile"),15,0},
    {TEXT("OffPortrait"),0,1},
    {TEXT("OffProfile"),1,1},
    {TEXT("OffBangs"),2,1},
    {TEXT("OffRim"),3,1},
    {TEXT("OffPlate"),4,1},
    {TEXT("OffHand"),5,1},
    {TEXT("OffSkirt"),6,1},
    {TEXT("OffBoots"),7,1},
    {TEXT("OffWing"),8,1},
    {TEXT("OffCurl"),9,1},
    {TEXT("OffBlade"),10,1},
    {TEXT("OffBack"),11,1},
    {TEXT("OffHero"),12,1},
    {TEXT("OffDusk"),13,1},
    {TEXT("OffFar"),14,1},
    {TEXT("OffSmile"),15,1},
    {TEXT("BlackPortrait"),0,2},
    {TEXT("BlackProfile"),1,2},
    {TEXT("BlackBangs"),2,2},
    {TEXT("BlackRim"),3,2},
    {TEXT("BlackPlate"),4,2},
    {TEXT("BlackHand"),5,2},
    {TEXT("BlackSkirt"),6,2},
    {TEXT("BlackBoots"),7,2},
    {TEXT("BlackWing"),8,2},
    {TEXT("BlackCurl"),9,2},
    {TEXT("BlackBlade"),10,2},
    {TEXT("BlackBack"),11,2},
    {TEXT("BlackHero"),12,2},
    {TEXT("BlackDusk"),13,2},
    {TEXT("BlackFar"),14,2},
    {TEXT("BlackSmile"),15,2},
    {TEXT("UniformPortrait"),0,3},
    {TEXT("UniformProfile"),1,3},
    {TEXT("UniformBangs"),2,3},
    {TEXT("UniformRim"),3,3},
    {TEXT("UniformPlate"),4,3},
    {TEXT("UniformHand"),5,3},
    {TEXT("UniformSkirt"),6,3},
    {TEXT("UniformBoots"),7,3},
    {TEXT("UniformWing"),8,3},
    {TEXT("UniformCurl"),9,3},
    {TEXT("UniformBlade"),10,3},
    {TEXT("UniformBack"),11,3},
    {TEXT("UniformHero"),12,3},
    {TEXT("UniformDusk"),13,3},
    {TEXT("UniformFar"),14,3},
    {TEXT("UniformSmile"),15,3},
    {TEXT("MaskPortrait"),0,4},
    {TEXT("MaskProfile"),1,4},
    {TEXT("MaskBangs"),2,4},
    {TEXT("MaskRim"),3,4},
    {TEXT("MaskPlate"),4,4},
    {TEXT("MaskHand"),5,4},
    {TEXT("MaskSkirt"),6,4},
    {TEXT("MaskBoots"),7,4},
    {TEXT("MaskWing"),8,4},
    {TEXT("MaskCurl"),9,4},
    {TEXT("MaskBlade"),10,4},
    {TEXT("MaskBack"),11,4},
    {TEXT("MaskHero"),12,4},
    {TEXT("MaskDusk"),13,4},
    {TEXT("MaskFar"),14,4},
    {TEXT("MaskSmile"),15,4},
};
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
        SetInk(0);
        SetAO(4);
        Ink=LoadObject<UMaterialInterface>(nullptr,TEXT("/Game/Hair04/MI_BrowInk.MI_BrowInk"));
        InkIndex=Hero->GetMaterialIndex(TEXT("LS_Features"));
        Veil(false);
        UE_LOG(LogTemp,Display,TEXT("ASTER_09 slot=%d overlay=%s"),InkIndex,*GetNameSafe(Hero->GetOverlayMaterial(true,InkIndex)));
        StartHead=Hero->GetSocketQuaternion(Head);
        const auto* Sk=Hero->GetSkeletalMeshAsset();
        UE_LOG(LogTemp,Display,TEXT("ASTER mesh=%s slots=%d bones=%d head=%d morphs=%d pos=%s"),*GetNameSafe(Sk),Hero->GetNumMaterials(),Hero->GetNumBones(),Hero->GetBoneIndex(Head),Sk ? Sk->GetMorphTargets().Num() : 0,*Hero->GetSocketLocation(Head).ToString());
        for(int32 Slot=0;Slot<Hero->GetNumMaterials();++Slot)
            UE_LOG(LogTemp,Display,TEXT("ASTER slot[%d] %s"),Slot,*GetNameSafe(Hero->GetMaterial(Slot)));
    }
    bReel=FParse::Param(FCommandLine::Get(),TEXT("AsterReel"));
    bCapture=bReel || FParse::Param(FCommandLine::Get(),TEXT("AsterCapture"));
    if (bReel) IFileManager::Get().MakeDirectory(*(FPaths::ProjectSavedDir()/TEXT("InkReel")),true);
    bBench=FParse::Param(FCommandLine::Get(),TEXT("AsterBench"));
    bQuick=FParse::Param(FCommandLine::Get(),TEXT("AsterQuick"));
    if (bBench || bCapture)
    {
        IFileManager::Get().MakeDirectory(*(FPaths::ProjectSavedDir()/TEXT("Aster")),true);
        if(!Hero.IsValid() || !Sun.IsValid() || !InkVolume.IsValid() || !Posing.IsValid()) { UE_LOG(LogTemp,Error,TEXT("ASTER Missing scene actors")); FPlatformMisc::RequestExitWithStatus(false,2); return; }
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
    else SetView(0);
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
void AAsterMode::SetLight(float Elev,float Az)
{
    if(Sun.IsValid()) Sun->SetActorRotation(FRotator(-Elev,Az,0.f));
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
void AAsterMode::SetView(int32 Look)
{
    Preset=Look;
    const auto& I=Looks[Look];
    CurlTo(I.Curve);
    Expression(Look==15?1.f:0.f,Look==15?.82f:0.f);
    Shot(1);
    SetLight(I.Elev,I.Az);
    if(Sun.IsValid())
    {
        auto* Key=Sun->GetLightComponent();
        Key->SetIntensity(I.Power);
        const FLinearColor Day(1.f,.932f,.86f,1.f);
        const bool WarmSky=Look==3||Look==8||Look==13;
        const FLinearColor Tint=Look==5?FLinearColor(.61f,.80f,1.f,1.f):(WarmSky?FLinearColor(1.f,.764f,.59f,1.f):Day);
        Key->SetLightColor(Tint);
    }
    const FVector Focus(I.FocusX,I.FocusY,I.FocusZ);
    const FVector Offset=FRotator(I.Height,I.Angle,0).Vector()*I.Radius;
    for(TActorIterator<ACameraActor> It(GetWorld());It;++It)
    {
        if(!It->ActorHasTag(TEXT("View1")))continue;
        It->SetActorLocationAndRotation(Focus+Offset,(-Offset).Rotation());
        UCameraComponent* Camera=It->GetCameraComponent();
        Camera->SetFieldOfView(I.Fov);
        Camera->PostProcessSettings.bOverride_DepthOfFieldFocalDistance=true;
        Camera->PostProcessSettings.DepthOfFieldFocalDistance=I.Radius-1.f;
        Camera->PostProcessSettings.bOverride_DepthOfFieldFstop=true;
        Camera->PostProcessSettings.DepthOfFieldFstop=(Look==0||Look==11||Look==13)?14.f:26.f;
        if(Look==2) Camera->PostProcessSettings.DepthOfFieldFocalDistance=I.Radius;
        break;
    }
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
    if(bBench)
    {
        SetView(FParse::Param(FCommandLine::Get(),TEXT("InkClose"))?0:12);
        SetInk((Phase==1 || Phase==2)?1:0);
        return;
    }
    const auto& S=Stills[Phase];
    SetView(S.Look);
    SetInk(S.Style);
    ShadowMode(0);
    UE_LOG(LogTemp,Display,TEXT("ASTER pass %s"),S.Name);
}
void AAsterMode::Reel()
{
    // 5 shots at 30 frames per second. Use full engine draws at every sample.
    if(FScreenshotRequest::IsScreenshotRequested()) return;
    if(ReelFrame>=600){EndTest();return;}
    const int32 Segment=ReelFrame/120;
    const int32 I=ReelFrame%120;
    const float t=float(I)/119.f;
    const float ease=.5f-.5f*FMath::Cos(PI*t);
    if(Repeats==0)
    {
        static constexpr int32 Index[]={0,2,4,8,12};
        const int32 Look=Index[Segment];
        if(I==0) SetView(Look);
        const auto& Chosen=Looks[Look];
        float angle=Chosen.Angle,height=Chosen.Height,radius=Chosen.Radius,fov=Chosen.Fov;
        FVector focus(Chosen.FocusX,Chosen.FocusY,Chosen.FocusZ);
        if(Segment==0)
        {
            angle=-13.f-60.f*ease;
            SetLight(30.f,145.f-29.f*ease);
        }
        else if(Segment==1)
        {
            angle=-21.f+48.f*ease;
            radius=82.f+24.f*ease;
            focus.Z=141.f-3.f*ease;
            SetLight(23.f,172.f+39.f*ease);
        }
        else if(Segment==2)
        {
            angle=19.f-51.f*ease;
            radius=119.f+28.f*ease;
            focus.Z=115.f-27.f*ease;
            SetLight(24.f,125.f+87.f*ease);
        }
        else if(Segment==3)
        {
            angle=-31.f+31.f*ease;
            radius=145.f+84.f*ease;
            focus=FVector(-25.+21.*ease,-34.+31.*ease,95.+14.*ease);
            SetLight(17.f,-26.f+32.f*ease);
        }
        else
        {
            angle=-38.f+52.f*ease;
            radius=306.f+117.f*ease;
            SetLight(29.f,135.f+24.f*ease);
        }
        FVector ray=FRotator(height,angle,0).Vector()*radius;
        for(TActorIterator<ACameraActor> It(GetWorld());It;++It)
        {
            if(!It->ActorHasTag(TEXT("View1")))continue;
            It->SetActorLocationAndRotation(focus+ray,(-ray).Rotation());
            It->GetCameraComponent()->SetFieldOfView(fov);
            It->GetCameraComponent()->PostProcessSettings.DepthOfFieldFocalDistance=radius-1.f;
            break;
        }
        const float normalBlink=FMath::SmoothStep(.306f,.341f,t)*(1.f-FMath::SmoothStep(.35f,.418f,t));
        const float smileBlink=FMath::SmoothStep(.36f,.47f,t)*(1.f-FMath::SmoothStep(.71f,.86f,t));
        const float smile=FMath::SmoothStep(.16f,.43f,t)*(1.f-.75f*FMath::SmoothStep(.71f,.94f,t));
        Expression(Segment==1?smileBlink:((Segment==0||Segment==4)?normalBlink:0.f),Segment==1?smile*.78f:0.f);
    }
    ++Repeats;
    if(Repeats >= (I==0?(Segment==0?220:90):4))
    {
        FString file=FPaths::ConvertRelativePathToFull(FPaths::ProjectSavedDir()/TEXT("InkReel")/FString::Printf(TEXT("F%04d.png"),ReelFrame));
        FScreenshotRequest::RequestScreenshot(file,false,false);
        if((ReelFrame%30)==0)UE_LOG(LogTemp,Display,TEXT("ASTER_REEL %d / 600"),ReelFrame);
        ++ReelFrame; Repeats=0;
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
    if(!bCapture && !bBench)
    {
        auto* PC=GetWorld()->GetFirstPlayerController();
        if(!PC) return;
        if(PC->WasInputKeyJustPressed(EKeys::One)) Shot(0);
        if(PC->WasInputKeyJustPressed(EKeys::SpaceBar)) {SetView((Preset+1)%UE_ARRAY_COUNT(Looks));}
        if(PC->WasInputKeyJustPressed(EKeys::LeftBracket)) {InkWidth=FMath::Max(1,InkWidth-1);SetInk(InkMode);}
        if(PC->WasInputKeyJustPressed(EKeys::RightBracket)) {InkWidth=FMath::Min(15,InkWidth+1);SetInk(InkMode);}
        if(PC->WasInputKeyJustPressed(EKeys::B)) SetInk(InkMode==1?0:1);
        if(PC->WasInputKeyJustPressed(EKeys::U)) SetInk(InkMode==2?0:2);
        if(PC->WasInputKeyJustPressed(EKeys::D)) SetInk(InkMode==4?0:4);
        if(PC->WasInputKeyJustPressed(EKeys::C)) SetInk(InkMode==3?0:3);
        if(PC->WasInputKeyJustPressed(EKeys::X)) Goal=Goal>.5f?0.f:1.f;
        if(Posing.IsValid()) Posing->Curl=FMath::FInterpConstantTo(Posing->Curl,Goal,DT,.49f);
        if(PC->WasInputKeyJustPressed(EKeys::O)) SetAO((AOMode+1)%5);
        if(PC->WasInputKeyJustPressed(EKeys::F5)) SetAO(0);
        if(PC->WasInputKeyJustPressed(EKeys::F6)) SetAO(1);
        if(PC->WasInputKeyJustPressed(EKeys::F7)) SetAO(2);
        if(PC->WasInputKeyJustPressed(EKeys::F8)) SetAO(3);
        if(PC->WasInputKeyJustPressed(EKeys::F9)) SetAO(4);
        if(PC->WasInputKeyJustPressed(EKeys::N) && Hero.IsValid()){ bPlainSkin=!bPlainSkin; Hero->SetCustomPrimitiveDataFloat(4,bPlainSkin?1.f:0.f); }
        if(PC->WasInputKeyJustPressed(EKeys::J)) ShadowMode(MergeMode==2?0:2);
        if(PC->WasInputKeyJustPressed(EKeys::P)) SetView(0);
        if(PC->WasInputKeyJustPressed(EKeys::T)) Veil(!bDry);
        if(PC->WasInputKeyJustPressed(EKeys::Y) && Hero.IsValid()){bPlain=!bPlain;Hero->SetCustomPrimitiveDataFloat(29,bPlain?1.f:0.f);}
        if(PC->WasInputKeyJustPressed(EKeys::V)) SetView(1);
        if(PC->WasInputKeyJustPressed(EKeys::G)) SetView(12);
        if(PC->WasInputKeyJustPressed(EKeys::H)) Bangs(!bBangsOff);
        if(PC->WasInputKeyJustPressed(EKeys::I) && Hero.IsValid()) {bEyeOff=!bEyeOff;Hero->SetCustomPrimitiveDataFloat(27,bEyeOff?1.f:0.f);}
        if(PC->WasInputKeyJustPressed(EKeys::Seven)) SetView(4);
        if(PC->WasInputKeyJustPressed(EKeys::Eight)) SetView(2);
        if(PC->WasInputKeyJustPressed(EKeys::Nine)) SetView(8);
        if(PC->WasInputKeyJustPressed(EKeys::Zero)) SetView(0);
        if(PC->IsInputKeyDown(EKeys::M))Expression(1.f,.78f);
        if(PC->WasInputKeyJustReleased(EKeys::M))Expression(0,0);
        if(PC->IsInputKeyDown(EKeys::L))Expression(1.f,0);
        if(Hero.IsValid()&&PC->WasInputKeyJustPressed(EKeys::A))Hero->SetMorphTarget(FName(TEXT("A")),.62f);
        if(Hero.IsValid()&&PC->WasInputKeyJustReleased(EKeys::A))Hero->SetMorphTarget(FName(TEXT("A")),0.f);
        if(Hero.IsValid()&&PC->WasInputKeyJustPressed(EKeys::K))Hero->SetMorphTarget(FName(TEXT("Blink_L")),1.f);
        if(Hero.IsValid()&&PC->WasInputKeyJustReleased(EKeys::K))Hero->SetMorphTarget(FName(TEXT("Blink_L")),0.f);
        if(PC->WasInputKeyJustReleased(EKeys::L))Expression(0,0);
        if(PC->WasInputKeyJustPressed(EKeys::Two)) Shot(1);
        if(PC->WasInputKeyJustPressed(EKeys::Three)) Shot(2);
        if(PC->WasInputKeyJustPressed(EKeys::Four)) Shade(!bBypass);
        if(PC->WasInputKeyJustPressed(EKeys::Six) && Hero.IsValid())
        {
            bNoSDF=!bNoSDF;
            Hero->SetCustomPrimitiveDataFloat(25,bNoSDF?1.f:0.f);
        }
        if (auto* Cam=Cast<ACameraActor>(PC->GetViewTarget()))
        {
            const float OrbitSpeed=(PC->IsInputKeyDown(EKeys::Left)?1.f:0.f)-(PC->IsInputKeyDown(EKeys::Right)?1.f:0.f);
            if(OrbitSpeed!=0.f)
            {
                const FRotator Orbit(0,OrbitSpeed*DT*35.f,0);
                const auto& ShotInfo=Looks[Preset];
                const FVector Pivot(ShotInfo.FocusX,ShotInfo.FocusY,ShotInfo.FocusZ);
                Cam->SetActorLocationAndRotation(Pivot+Orbit.RotateVector(Cam->GetActorLocation()-Pivot),Cam->GetActorRotation()+Orbit);
            }
        }
        if(Sun.IsValid())
        {
            if(PC->WasInputKeyJustPressed(EKeys::R)) {InkWidth=8;SetView(0);ShadowMode(0);SetInk(0);SetAO(4);bPlainSkin=false;Hero->SetCustomPrimitiveDataFloat(4,0.f);Veil(false);bPlain=false;Hero->SetCustomPrimitiveDataFloat(29,0.f);Bangs(false);Expression(0,0);bEyeOff=false;Hero->SetCustomPrimitiveDataFloat(27,0);Shade(false);bNoSDF=false;if(Hero.IsValid()) Hero->SetCustomPrimitiveDataFloat(25,0.f);}
            float Rise=(PC->IsInputKeyDown(EKeys::Up)?1.f:0.f)-(PC->IsInputKeyDown(EKeys::Down)?1.f:0.f);
            if(Rise!=0.f)
            {
                FRotator Current=Sun->GetActorRotation();
                Current.Pitch=FMath::Clamp(Current.Pitch-Rise*DT*16.f,-79.f,-3.f);
                Sun->SetActorRotation(Current);
            }
            if(PC->WasInputKeyJustPressed(EKeys::Five)) SetLight(9.5f,-55.f);
            float Turn=(PC->IsInputKeyDown(EKeys::E) ? 1.f : 0.f)-(PC->IsInputKeyDown(EKeys::Q) ? 1.f : 0.f);
            if(Turn!=0) Sun->AddActorWorldRotation(FRotator(0,Turn*DT*32,0));
        }
        return;
    }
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
        int32 At=Phase==0?220:89;
        if(Frame==At)
        {
            UE_LOG(LogTemp,Display,TEXT("ASTER_TAIL_POSE %s %.3f root=%s tip=%s end=%s"),Stills[Phase].Name,Goal,*Hero->GetSocketLocation(TEXT("LD_Tail01")).ToString(),*Hero->GetSocketLocation(TEXT("LD_Tail12")).ToString(),*Hero->GetSocketLocation(TEXT("LD_TailEnd")).ToString());
            const FString Dest=FPaths::ConvertRelativePathToFull(FPaths::ProjectSavedDir()/TEXT("Aster")/(FString(Stills[Phase].Name)+TEXT(".png")));
            FScreenshotRequest::RequestScreenshot(Dest,false,false);
        }
        if(Frame>At+8 && !FScreenshotRequest::IsScreenshotRequested())
        {
            if(++Phase>=(bQuick?24:static_cast<int32>(UE_ARRAY_COUNT(Stills)))){EndTest();return;}
            SetupPhase();
        }
    }
}
