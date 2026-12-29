#include "Aster.h"
#include "Engine/DirectionalLight.h"
#include "Engine/StaticMeshActor.h"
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
    {-29,3,84,305,58,29,151,4.28f,-7,-8,1}, // Hero
    {-196,3,52,139,56,25,14,4.2f,-38,-23,1}, // Curl
    {-89,1,85,84,28,27,74,4.22f,-75,0,0}, // Scales
    {-91,4,86,61,28,28,121,4.35f,-146,0,0}, // Blade
    {-93,-39,84,82,29,14,91,4.3f,-69,0,0}, // Belly
    {-115,13,86,70,33,14,-126,4.32f,-107,0,0}, // Ridge
    {-91,4,86,61,28,23,-112,4.5f,-146,0,0}, // Sunset
    {-89,9,85,188,47,16,117,4.35f,-80,0,0}, // Straight
    {-123,6,64,164,51,26,32,4.3f,-58,-23,0.5f}, // Bend
    {-145,1,51,137,55,18,-148,4.4f,-37,-24,1}, // Dawn
    {86,2,86,56,29,22,-125,4.25f,-145,0,0}, // Gold
    {-65,1,86,326,58,26,135,4.25f,-43,0,0}, // Full
    {-159,7,51,140,54,39,24,4.35f,-37,-24,1}, // Cool
    {-51,1,84,305,58,10,-41,4.4f,-9,-8,1}, // Dusk
    {-86,6,85,87,29,11,-77,4.25f,-63,0,0}, // Flank
    {129,1,55,158,54,23,-21,4.3f,-31,-21,1}, // Arc
};
struct FShot {const TCHAR* Name; int Look; int Style;};
const FShot Stills[] = {
    {TEXT("NewHero"),0,0},
    {TEXT("NewCurl"),1,0},
    {TEXT("NewScales"),2,0},
    {TEXT("NewBlade"),3,0},
    {TEXT("NewBelly"),4,0},
    {TEXT("NewRidge"),5,0},
    {TEXT("NewSunset"),6,0},
    {TEXT("NewStraight"),7,0},
    {TEXT("NewBend"),8,0},
    {TEXT("NewDawn"),9,0},
    {TEXT("NewGold"),10,0},
    {TEXT("NewFull"),11,0},
    {TEXT("NewCool"),12,0},
    {TEXT("NewDusk"),13,0},
    {TEXT("NewFlank"),14,0},
    {TEXT("NewArc"),15,0},
    {TEXT("OldHero"),0,1},
    {TEXT("OldCurl"),1,1},
    {TEXT("OldScales"),2,1},
    {TEXT("OldBlade"),3,1},
    {TEXT("OldBelly"),4,1},
    {TEXT("OldRidge"),5,1},
    {TEXT("OldSunset"),6,1},
    {TEXT("OldStraight"),7,1},
    {TEXT("OldBend"),8,1},
    {TEXT("OldDawn"),9,1},
    {TEXT("OldGold"),10,1},
    {TEXT("OldFull"),11,1},
    {TEXT("OldCool"),12,1},
    {TEXT("OldDusk"),13,1},
    {TEXT("OldFlank"),14,1},
    {TEXT("OldArc"),15,1},
    {TEXT("FlatCurl"),1,2},
    {TEXT("FlatScales"),2,2},
    {TEXT("FlatBelly"),4,2},
    {TEXT("FlatRidge"),5,2},
    {TEXT("FlatBend"),8,2},
    {TEXT("FlatFlank"),14,2},
    {TEXT("OffBlade"),3,3},
    {TEXT("OffRidge"),5,3},
    {TEXT("OffSunset"),6,3},
    {TEXT("OffGold"),10,3},
    {TEXT("DryCurl"),1,4},
    {TEXT("DryRidge"),5,4},
    {TEXT("DryScales"),2,4},
    {TEXT("DryBlade"),3,4},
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
        const TCHAR* Names[]={TEXT("LD_Scales"),TEXT("LD_Ridge"),TEXT("LD_Gold")};
        for(int32 i=0;i<3;i++)
        {
            int32 Id=Hero->GetMaterialIndex(FName(Names[i]));
            const FString Path=FString::Printf(TEXT("/Game/Laseta/Materials/MI_%s.MI_%s"),Names[i],Names[i]);
            auto* Old=LoadObject<UMaterialInterface>(nullptr,*Path);
            if(Id!=INDEX_NONE && Old){TailSlots.Add(Id);PrevTail.Add(Old);NewTail.Add(Hero->GetMaterial(Id));}
        }
        UE_LOG(LogTemp,Display,TEXT("ASTER_TAIL_SLOTS %d"),TailSlots.Num());
        InitTailPose();
        SetTail(0);
        SetAO(4);
        Ink=LoadObject<UMaterialInterface>(nullptr,TEXT("/Game/Hair04/MI_BrowInk.MI_BrowInk"));
        InkIndex=Hero->GetMaterialIndex(TEXT("LS_Features"));
        Veil(false);
        UE_LOG(LogTemp,Display,TEXT("ASTER_08 slot=%d overlay=%s"),InkIndex,*GetNameSafe(Hero->GetOverlayMaterial(true,InkIndex)));
        StartHead=Hero->GetSocketQuaternion(Head);
        const auto* Sk=Hero->GetSkeletalMeshAsset();
        UE_LOG(LogTemp,Display,TEXT("ASTER mesh=%s slots=%d bones=%d head=%d morphs=%d pos=%s"),*GetNameSafe(Sk),Hero->GetNumMaterials(),Hero->GetNumBones(),Hero->GetBoneIndex(Head),Sk ? Sk->GetMorphTargets().Num() : 0,*Hero->GetSocketLocation(Head).ToString());
        for(int32 Slot=0;Slot<Hero->GetNumMaterials();++Slot)
            UE_LOG(LogTemp,Display,TEXT("ASTER slot[%d] %s"),Slot,*GetNameSafe(Hero->GetMaterial(Slot)));
    }
    bReel=FParse::Param(FCommandLine::Get(),TEXT("AsterReel"));
    bCapture=bReel || FParse::Param(FCommandLine::Get(),TEXT("AsterCapture"));
    if (bReel) IFileManager::Get().MakeDirectory(*(FPaths::ProjectSavedDir()/TEXT("TailReel")),true);
    bBench=FParse::Param(FCommandLine::Get(),TEXT("AsterBench"));
    bQuick=FParse::Param(FCommandLine::Get(),TEXT("AsterQuick"));
    if (bBench || bCapture)
    {
        IFileManager::Get().MakeDirectory(*(FPaths::ProjectSavedDir()/TEXT("Aster")),true);
        if(!Hero.IsValid() || !Sun.IsValid() || TailSlots.Num()!=3 || !Posing.IsValid()) { UE_LOG(LogTemp,Error,TEXT("ASTER Missing scene actors")); FPlatformMisc::RequestExitWithStatus(false,2); return; }
        Samples=TEXT("phase,frame,mode,gpu_ms,delta_ms,rhi_draws,rhi_prims\n");
        if(bReel)
        {
            SetAO(4);
            SetTail(0);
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
void AAsterMode::SetTail(int32 Mode)
{
    if(!Hero.IsValid()) return;
    TailMode=FMath::Clamp(Mode,0,4);
    for(int32 i=0;i<TailSlots.Num();i++)
        Hero->SetMaterial(TailSlots[i],TailMode==1?PrevTail[i].Get():NewTail[i].Get());
    Hero->SetCustomPrimitiveDataFloat(8,float(TailMode));
    UE_LOG(LogTemp,Display,TEXT("ASTER_TAIL_MODE %d"),TailMode);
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
    Shot(1);
    SetLight(I.Elev,I.Az);
    if(Sun.IsValid())
    {
        auto* Key=Sun->GetLightComponent();
        Key->SetIntensity(I.Power);
        const FLinearColor Day(1.f,.932f,.86f,1.f);
        const bool WarmSky=Look==6||Look==9||Look==13;
        const FLinearColor Tint=Look==12?FLinearColor(.61f,.80f,1.f,1.f):(WarmSky?FLinearColor(1.f,.764f,.59f,1.f):Day);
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
        SetView(0);
        SetTail((Phase==1 || Phase==2)?1:0);
        return;
    }
    const auto& S=Stills[Phase];
    SetView(S.Look);
    SetTail(S.Style);
    ShadowMode(0);
    UE_LOG(LogTemp,Display,TEXT("ASTER pass %s"),S.Name);
}
void AAsterMode::Reel()
{
    // 5 shots at 30 frames per second. Use full engine draws at every sample.
    if(FScreenshotRequest::IsScreenshotRequested()) return;
    if(ReelFrame>=600){EndTest();return;}
    static constexpr int32 Order[]={0,4,1,2,3};
    const int32 Segment=Order[ReelFrame/120];
    const int32 I=ReelFrame%120;
    float t=float(I)/119.f;
    float ease=.5f-.5f*FMath::Cos(PI*t);
    if(Repeats==0)
    {
        const int32 Look=Segment==4?6:Segment==0?2:(Segment==1?7:(Segment==2?1:0));
        if(I==0) SetView(Look);
        float angle=-89.f,height=1.f,radius=87.f,fov=29.f;
        FVector focus(-60.-40.*ease,0,85);
        if(Segment==0)
        {
            SetLight(22.f+18.f*ease,105.f-184.f*ease);
        }
        else if(Segment==4)
        {
            angle=-91.f;
            height=4.f;
            radius=61.f;
            fov=28.f;
            focus=FVector(-146,0,86);
            SetLight(23.f,113.f+135.f*ease);
        }
        else if(Segment==1)
        {
            float a=FMath::SmoothStep(.06f,.93f,t);
            CurlTo(a);
            angle=-92.f-53.f*a;
            height=8.f-5.f*a;
            radius=201.f-56.f*a+18.f*FMath::Sin(PI*a);
            fov=49.f+7.f*a;
            float wave=FMath::Sin(PI*a);
            focus=FVector(-79.+42.*a,-24.*a-8.*wave,85.-34.*a-3.*wave);
            SetLight(28.f,99.f-32.f*a);
        }
        else if(Segment==2)
        {
            angle=-145.f-77.f*ease;
            height=1.f+9.f*ease;
            radius=137.f;
            fov=55.f;
            focus=FVector(-37,-24,51);
            SetLight(28.f-12.f*ease,67.f+115.f*ease);
        }
        else
        {
            angle=-60.f+39.f*ease;
            height=3.f;
            radius=304.f;
            fov=58.f;
            focus=FVector(-9,-9,83);
            SetLight(24.f,130.f+35.f*ease);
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
        Expression(Segment==3?smileBlink:(Segment==1?normalBlink:0.f),Segment==3?smile*.78f:0.f);
    }
    ++Repeats;
    if(Repeats >= (I==0?(Segment==0?220:90):4))
    {
        FString file=FPaths::ConvertRelativePathToFull(FPaths::ProjectSavedDir()/TEXT("TailReel")/FString::Printf(TEXT("F%04d.png"),ReelFrame));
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
        if(PC->WasInputKeyJustPressed(EKeys::SpaceBar)) {SetView((Preset+1)%UE_ARRAY_COUNT(Looks)); Expression(0,0);}
        if(PC->WasInputKeyJustPressed(EKeys::B)) SetTail(TailMode==1?0:1);
        if(PC->WasInputKeyJustPressed(EKeys::U)) SetTail(TailMode==2?0:2);
        if(PC->WasInputKeyJustPressed(EKeys::D)) SetTail(TailMode==4?0:4);
        if(PC->WasInputKeyJustPressed(EKeys::C)) SetTail(TailMode==3?0:3);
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
        if(PC->WasInputKeyJustPressed(EKeys::G)) SetView(11);
        if(PC->WasInputKeyJustPressed(EKeys::H)) Bangs(!bBangsOff);
        if(PC->WasInputKeyJustPressed(EKeys::I) && Hero.IsValid()) {bEyeOff=!bEyeOff;Hero->SetCustomPrimitiveDataFloat(27,bEyeOff?1.f:0.f);}
        if(PC->WasInputKeyJustPressed(EKeys::Seven)) SetView(3);
        if(PC->WasInputKeyJustPressed(EKeys::Eight)) SetView(2);
        if(PC->WasInputKeyJustPressed(EKeys::Nine)) SetView(6);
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
            if(PC->WasInputKeyJustPressed(EKeys::R)) {SetView(0);ShadowMode(0);SetTail(0);SetAO(4);bPlainSkin=false;Hero->SetCustomPrimitiveDataFloat(4,0.f);Veil(false);bPlain=false;Hero->SetCustomPrimitiveDataFloat(29,0.f);Bangs(false);Expression(0,0);bEyeOff=false;Hero->SetCustomPrimitiveDataFloat(27,0);Shade(false);bNoSDF=false;if(Hero.IsValid()) Hero->SetCustomPrimitiveDataFloat(25,0.f);}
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
            Samples+=FString::Printf(TEXT("%d,%d,%s,%.5f,%.5f,%d,%d\n"),Phase,Frame,TailMode==1?TEXT("Old"):TEXT("New"),Ms,1000.0*DT,GNumDrawCallsRHI[0],GNumPrimitivesDrawnRHI[0]);
        }
        if(Frame>=360){if(++Phase>=4){EndTest();return;} SetupPhase();}
    }
    else
    {
        int32 At=Phase==0?220:115;
        if(Frame==At)
        {
            UE_LOG(LogTemp,Display,TEXT("ASTER_TAIL_POSE %s %.3f root=%s tip=%s end=%s"),Stills[Phase].Name,Goal,*Hero->GetSocketLocation(TEXT("LD_Tail01")).ToString(),*Hero->GetSocketLocation(TEXT("LD_Tail12")).ToString(),*Hero->GetSocketLocation(TEXT("LD_TailEnd")).ToString());
            const FString Dest=FPaths::ConvertRelativePathToFull(FPaths::ProjectSavedDir()/TEXT("Aster")/(FString(Stills[Phase].Name)+TEXT(".png")));
            FScreenshotRequest::RequestScreenshot(Dest,false,false);
        }
        if(Frame>At+8 && !FScreenshotRequest::IsScreenshotRequested())
        {
            if(++Phase>=(bQuick?16:static_cast<int32>(UE_ARRAY_COUNT(Stills)))){EndTest();return;}
            SetupPhase();
        }
    }
}
