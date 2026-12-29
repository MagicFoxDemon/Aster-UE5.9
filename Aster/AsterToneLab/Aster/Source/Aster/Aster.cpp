#include "Aster.h"
#include "Engine/DirectionalLight.h"
#include "Engine/PostProcessVolume.h"
#include "Components/ExponentialHeightFogComponent.h"
#include "Components/SkyLightComponent.h"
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
    {-29,3,84,305,58,29,151,4.28f,-7,-8,1}, // Day
    {20,0,112,196,54,17,41,4.5f,0,0,1}, // Rim
    {-12,5,95,496,65,24,115,4.3f,-9,104,1}, // Roof
    {-21,-9,106,376,62,36,61,4.5f,-6,-59,1}, // Cloud
    {-31,-3,91,324,57,11,-47,4.38f,-8,-46,1}, // Gold
    {-51,1,84,305,58,10,-41,4.4f,-9,-8,1}, // Sunset
    {15,-3,112,595,73,21,-12,4.32f,6,112,1}, // Wide
};
struct FShot {const TCHAR* Name; int Look; int Style;};
const FShot Stills[] = {
    {TEXT("BasePortrait"),0,0},
    {TEXT("BaseDay"),1,0},
    {TEXT("BaseRim"),2,0},
    {TEXT("BaseRoof"),3,0},
    {TEXT("BaseCloud"),4,0},
    {TEXT("BaseGold"),5,0},
    {TEXT("BaseSunset"),6,0},
    {TEXT("BaseWide"),7,0},
    {TEXT("GradePortrait"),0,1},
    {TEXT("GradeDay"),1,1},
    {TEXT("GradeRim"),2,1},
    {TEXT("GradeRoof"),3,1},
    {TEXT("GradeCloud"),4,1},
    {TEXT("GradeGold"),5,1},
    {TEXT("GradeSunset"),6,1},
    {TEXT("GradeWide"),7,1},
    {TEXT("ScenePortrait"),0,2},
    {TEXT("SceneDay"),1,2},
    {TEXT("SceneRim"),2,2},
    {TEXT("SceneRoof"),3,2},
    {TEXT("SceneCloud"),4,2},
    {TEXT("SceneGold"),5,2},
    {TEXT("SceneSunset"),6,2},
    {TEXT("SceneWide"),7,2},
    {TEXT("TogetherPortrait"),0,3},
    {TEXT("TogetherDay"),1,3},
    {TEXT("TogetherRim"),2,3},
    {TEXT("TogetherRoof"),3,3},
    {TEXT("TogetherCloud"),4,3},
    {TEXT("TogetherGold"),5,3},
    {TEXT("TogetherSunset"),6,3},
    {TEXT("TogetherWide"),7,3},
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
    CacheWorld();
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
    else SetView(1);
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
// Lab only. Store both palettes in memory so a mode change never edits a source asset.
void AAsterMode::CacheWorld()
{
    for(TActorIterator<AActor> It(GetWorld());It;++It)
    {
        if(It->ActorHasTag(TEXT("Haze")))
        {
            Haze=It->FindComponentByClass<UExponentialHeightFogComponent>();
            if(Haze.IsValid())
            {
                FogOriginal=Haze->FogInscatteringLuminance;
                SunFogOriginal=Haze->DirectionalInscatteringLuminance;
                OriginalDensity=Haze->FogDensity;
                OriginalStart=Haze->StartDistance;
                OriginalMax=Haze->FogMaxOpacity;
                OriginalCut=Haze->FogCutoffDistance;
            }
        }
        if(It->ActorHasTag(TEXT("Sky")))
        {
            Dome=It->FindComponentByClass<USkyLightComponent>();
            if(Dome.IsValid()) OriginalSky=Dome->Intensity;
        }
        auto* Comp=It->FindComponentByClass<UStaticMeshComponent>();
        if(!Comp || !Comp->GetMaterial(0))continue;
        UMaterialInterface* Mat=Comp->GetMaterial(0);
        const bool IsSky=It->ActorHasTag(TEXT("Cumulus"));
        if(!IsSky && !Mat->GetPathName().StartsWith(TEXT("/Game/Harbour/MI_")))continue;
        const FString Target=IsSky?TEXT("M_ClearSky"):TEXT("MI_Coast_")+Mat->GetName().RightChop(3);
        const FString Path=FString::Printf(TEXT("/Game/ToneLab/%s.%s"),*Target,*Target);
        UMaterialInterface* Alt=LoadObject<UMaterialInterface>(nullptr,*Path);
        if(Alt){Batches.Add(Comp); Plain.Add(Mat); Clear.Add(Alt);}
        else UE_LOG(LogTemp,Error,TEXT("LOOK_MISSING %s"),*Target);
    }
    UE_LOG(LogTemp,Display,TEXT("LOOK_WORLD batches=%d fog=%d sky=%d L=%.3f fogdensity=%.4f fogstart=%.1f"),Batches.Num(),int(Haze.IsValid()),int(Dome.IsValid()),OriginalSky,OriginalDensity,OriginalStart);
}
void AAsterMode::SetTone(int32 Mode)
{
    ToneMode=FMath::Clamp(Mode,0,3);
    SetView(Preset);
}
void AAsterMode::SetView(int32 Look)
{
    Preset=Look;
    const auto& I=Looks[Look];
    const bool World=(ToneMode&2)!=0;
    const bool Grade=(ToneMode&1)!=0;
    const float Late=1.f-FMath::SmoothStep(9.f,27.f,I.Elev);
    for(int32 i=0;i<Batches.Num();++i)
        if(Batches[i].IsValid())Batches[i]->SetMaterial(0,World?Clear[i].Get():Plain[i].Get());
    if(Dome.IsValid())Dome->SetIntensity(World?.741f-.033f*Late:OriginalSky);
    if(Haze.IsValid())
    {
        const FLinearColor Air=FMath::Lerp(FLinearColor(.244f,.471f,.803f),FLinearColor(.496f,.21f,.317f),Late);
        const FLinearColor AirGlow=FMath::Lerp(FLinearColor(.273f,.361f,.49f),FLinearColor(.768f,.277f,.105f),Late);
        Haze->SetFogDensity(World?.0435f:OriginalDensity);
        Haze->SetStartDistance(World?1130.f:OriginalStart);
        Haze->SetFogMaxOpacity(World?.595f:OriginalMax);
        Haze->SetFogCutoffDistance(World?62000.f:OriginalCut);
        Haze->SetFogInscatteringColor(World?Air:FogOriginal);
        Haze->SetDirectionalInscatteringColor(World?AirGlow:SunFogOriginal);
    }
    if(Haze.IsValid() && Dome.IsValid())UE_LOG(LogTemp,Display,TEXT("LOOK physical density=%.4f start=%.0f cutoff=%.0f sky=%.3f"),Haze->FogDensity,Haze->StartDistance,Haze->FogCutoffDistance,Dome->Intensity);
    UE_LOG(LogTemp,Display,TEXT("LOOK state=%d scene=%d grade=%d camera=%d elev=%.1f az=%.1f"),ToneMode,int(World),int(Grade),Look,I.Elev,I.Az);
    CurlTo(I.Curve);
    Expression(Look==15?1.f:0.f,Look==15?.82f:0.f);
    Shot(1);
    SetLight(I.Elev,I.Az);
    if(Sun.IsValid())
    {
        auto* Key=Sun->GetLightComponent();
        Key->SetIntensity(I.Power);
        const FLinearColor Day(1.f,.932f,.86f,1.f);
        const bool WarmSky=Look==2||Look==5||Look==6||Look==7;
        const FLinearColor Tint=(WarmSky?FLinearColor(1.f,.764f,.59f,1.f):Day);
        const FLinearColor ClearTint=FMath::Lerp(FLinearColor(1.f,.921f,.778f),FLinearColor(1.f,.575f,.325f),Late);
        Key->SetLightColor(World?ClearTint:Tint);
        if(World)Key->SetIntensity(I.Power*(1.066f+.071f*Late));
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
        Camera->PostProcessSettings.DepthOfFieldFstop=(Look==0||Look==6)?14.f:26.f;
        auto& PP=Camera->PostProcessSettings;
        PP.bOverride_UserFlags=true;
        PP.UserFlags=(PP.UserFlags&~(3<<18))|((ToneMode&3)<<18);
        PP.bOverride_AutoExposureBias=Grade;
        PP.AutoExposureBias=.429f+.013f*Late;
        PP.bOverride_BloomIntensity=Grade;
        PP.BloomIntensity=.525f+.009f*Late;
        PP.bOverride_BloomThreshold=Grade;
        PP.BloomThreshold=.965f;
        PP.bOverride_VignetteIntensity=Grade;
        PP.VignetteIntensity=.074f;
        PP.bOverride_ColorSaturation=Grade;
        PP.ColorSaturation=FVector4(1.017,1.023,1.034,1.017);
        PP.bOverride_ColorGainShadows=Grade;
        PP.ColorGainShadows=FVector4(.984,1.028,1.082,1.054);
        PP.bOverride_ColorGainHighlights=Grade;
        PP.ColorGainHighlights=FVector4(1.029,1.012,.987,1.002);
        PP.bOverride_ColorContrast=Grade;
        PP.ColorContrast=FVector4(1.,1.,1.,1.031);
        PP.bOverride_FilmToe=Grade;
        PP.FilmToe=.496f;
        if(Grade)
        {
            PP.DepthOfFieldFstop=Look==0?7.2f:(Look==2||Look==5?9.f:(Look==7||Look==3?24.f:14.f));
            PP.DepthOfFieldFocalDistance=I.Radius-(Look==0?9.f:2.f);
        }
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
        ToneMode=(Phase==1||Phase==2)?0:3;
        SetView(1);
        SetInk(0);
        return;
    }
    const auto& S=Stills[Phase];
    ToneMode=S.Style;
    SetView(S.Look);
    SetInk(0);
    ShadowMode(0);
    UE_LOG(LogTemp,Display,TEXT("ASTER pass %s"),S.Name);
}
void AAsterMode::Reel(){ EndTest(); }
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
        if(PC->WasInputKeyJustPressed(EKeys::One))SetTone(0);
        if(PC->WasInputKeyJustPressed(EKeys::Two))SetTone(1);
        if(PC->WasInputKeyJustPressed(EKeys::Three))SetTone(2);
        if(PC->WasInputKeyJustPressed(EKeys::Four))SetTone(3);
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
        if(PC->WasInputKeyJustPressed(EKeys::G)) SetView(6);
        if(PC->WasInputKeyJustPressed(EKeys::H)) Bangs(!bBangsOff);
        if(PC->WasInputKeyJustPressed(EKeys::I) && Hero.IsValid()) {bEyeOff=!bEyeOff;Hero->SetCustomPrimitiveDataFloat(27,bEyeOff?1.f:0.f);}
        if(PC->WasInputKeyJustPressed(EKeys::Seven)) SetView(4);
        if(PC->WasInputKeyJustPressed(EKeys::Eight)) SetView(2);
        if(PC->WasInputKeyJustPressed(EKeys::Nine)) SetView(7);
        if(PC->WasInputKeyJustPressed(EKeys::Zero)) SetView(0);
        if(PC->IsInputKeyDown(EKeys::M))Expression(1.f,.78f);
        if(PC->WasInputKeyJustReleased(EKeys::M))Expression(0,0);
        if(PC->IsInputKeyDown(EKeys::L))Expression(1.f,0);
        if(Hero.IsValid()&&PC->WasInputKeyJustPressed(EKeys::A))Hero->SetMorphTarget(FName(TEXT("A")),.62f);
        if(Hero.IsValid()&&PC->WasInputKeyJustReleased(EKeys::A))Hero->SetMorphTarget(FName(TEXT("A")),0.f);
        if(Hero.IsValid()&&PC->WasInputKeyJustPressed(EKeys::K))Hero->SetMorphTarget(FName(TEXT("Blink_L")),1.f);
        if(Hero.IsValid()&&PC->WasInputKeyJustReleased(EKeys::K))Hero->SetMorphTarget(FName(TEXT("Blink_L")),0.f);
        if(PC->WasInputKeyJustReleased(EKeys::L))Expression(0,0);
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
            if(PC->WasInputKeyJustPressed(EKeys::R)) {InkWidth=8;ToneMode=3;SetView(1);ShadowMode(0);SetInk(0);SetAO(4);bPlainSkin=false;Hero->SetCustomPrimitiveDataFloat(4,0.f);Veil(false);bPlain=false;Hero->SetCustomPrimitiveDataFloat(29,0.f);Bangs(false);Expression(0,0);bEyeOff=false;Hero->SetCustomPrimitiveDataFloat(27,0);Shade(false);bNoSDF=false;if(Hero.IsValid()) Hero->SetCustomPrimitiveDataFloat(25,0.f);}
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
            Samples+=FString::Printf(TEXT("%d,%d,%s,%.5f,%.5f,%d,%d\n"),Phase,Frame,ToneMode==0?TEXT("Old"):TEXT("New"),Ms,1000.0*DT,GNumDrawCallsRHI[0],GNumPrimitivesDrawnRHI[0]);
        }
        if(Frame>=360){if(++Phase>=4){EndTest();return;} SetupPhase();}
    }
    else
    {
        int32 At=Phase==0?225:122;
        if(Frame==At)
        {
            UE_LOG(LogTemp,Display,TEXT("ASTER_TAIL_POSE %s %.3f root=%s tip=%s end=%s"),Stills[Phase].Name,Goal,*Hero->GetSocketLocation(TEXT("LD_Tail01")).ToString(),*Hero->GetSocketLocation(TEXT("LD_Tail12")).ToString(),*Hero->GetSocketLocation(TEXT("LD_TailEnd")).ToString());
            const FString Dest=FPaths::ConvertRelativePathToFull(FPaths::ProjectSavedDir()/TEXT("Aster")/(FString(Stills[Phase].Name)+TEXT(".png")));
            FScreenshotRequest::RequestScreenshot(Dest,false,false);
        }
        if(Frame>At+8 && !FScreenshotRequest::IsScreenshotRequested())
        {
            if(++Phase>=(bQuick?8:static_cast<int32>(UE_ARRAY_COUNT(Stills)))){EndTest();return;}
            SetupPhase();
        }
    }
}
