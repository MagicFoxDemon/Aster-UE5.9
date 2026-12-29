#include "Aster.h"
#include "Engine/DirectionalLight.h"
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
IMPLEMENT_PRIMARY_GAME_MODULE(FDefaultGameModuleImpl, Aster, "Aster");

namespace {
struct FPortraitLook {float Angle,Height,FocusZ,Radius,Fov,Elev,Az,Power;};
constexpr FPortraitLook Looks[] = {
    {-13,2,120,168,52,34,-137,4.35f}, // Day
    {-36,5,122,110,36,32,-122,4.25f}, // Shoulder
    {-10,1,116,150,46,24,86,4.35f}, // Side
    {-22,1,116,125,42,36,135,4.15f}, // Upper
    {1,2,117,158,50,30,180,4.35f}, // Front
    {-19,-2,127,109,35,27,121,4.3f}, // Collar
    {17,2,121,168,54,12,-48,4.35f}, // Dusk
    {-19,2,72,168,51,32,121,4.35f}, // Legs
    {34,4,119,165,52,28,133,4.2f}, // Turn
    {-12,10,120,162,51,71,163,4.15f}, // Sky
    {-15,1,117,156,50,34,128,4.35f}, // Cool
    {-17,2,115,164,53,15,56,4.25f}, // Gold
    {-7,3,86,300,57,28,-139,4.4f}, // Outfit
    {31,1,86,300,57,22,114,4.3f}, // Pose
    {-48,2,114,124,39,38,103,4.15f}, // Cuff
    {-61,3,115,138,45,30,65,4.15f}, // Grazing
    {16,0,104,157,46,47,-120,4.4f}, // Armor
    {-12,2,121,161,51,21,-28,4.3f}, // Rim
    {-14,1,115,152,46,31,-105,4.25f}, // LightL
    {-14,1,115,152,46,31,180,4.25f}, // LightC
    {-14,1,115,152,46,31,105,4.25f}, // LightR
    {-14,1,115,152,46,31,51,4.25f}, // LightBack
    {136,4,116,167,55,39,-21,4.25f}, // Back
    {-36,2,77,215,51,26,-115,4.35f}, // Walk
};
struct FShot {const TCHAR* Name;int Look;bool Old=false;bool IgnoreCast=false;bool Plain=false;};
const FShot Stills[] = {
    {TEXT("Day"),0}, {TEXT("PrevDay"),0,true}, {TEXT("ShapeDay"),0,false,true}, {TEXT("PlainDay"),0,false,false,true},
    {TEXT("Shoulder"),1}, {TEXT("PrevShoulder"),1,true}, {TEXT("ShapeShoulder"),1,false,true}, {TEXT("PlainShoulder"),1,false,false,true},
    {TEXT("Side"),2}, {TEXT("PrevSide"),2,true}, {TEXT("ShapeSide"),2,false,true}, {TEXT("PlainSide"),2,false,false,true},
    {TEXT("Upper"),3}, {TEXT("PrevUpper"),3,true}, {TEXT("ShapeUpper"),3,false,true}, {TEXT("PlainUpper"),3,false,false,true},
    {TEXT("Front"),4}, {TEXT("PrevFront"),4,true},
    {TEXT("Collar"),5}, {TEXT("PrevCollar"),5,true},
    {TEXT("Dusk"),6}, {TEXT("PrevDusk"),6,true},
    {TEXT("Legs"),7}, {TEXT("PrevLegs"),7,true}, {TEXT("ShapeLegs"),7,false,true}, {TEXT("PlainLegs"),7,false,false,true},
    {TEXT("Turn"),8}, {TEXT("PrevTurn"),8,true},
    {TEXT("Sky"),9}, {TEXT("PrevSky"),9,true},
    {TEXT("Cool"),10}, {TEXT("PrevCool"),10,true},
    {TEXT("Gold"),11}, {TEXT("PrevGold"),11,true},
    {TEXT("Outfit"),12}, {TEXT("PrevOutfit"),12,true},
    {TEXT("Pose"),13}, {TEXT("PrevPose"),13,true},
    {TEXT("Cuff"),14}, {TEXT("PrevCuff"),14,true}, {TEXT("ShapeCuff"),14,false,true}, {TEXT("PlainCuff"),14,false,false,true},
    {TEXT("Grazing"),15}, {TEXT("PrevGrazing"),15,true},
    {TEXT("Armor"),16}, {TEXT("PrevArmor"),16,true}, {TEXT("ShapeArmor"),16,false,true}, {TEXT("PlainArmor"),16,false,false,true},
    {TEXT("Rim"),17}, {TEXT("PrevRim"),17,true},
    {TEXT("LightL"),18}, {TEXT("PrevLightL"),18,true},
    {TEXT("LightC"),19}, {TEXT("PrevLightC"),19,true},
    {TEXT("LightR"),20}, {TEXT("PrevLightR"),20,true}, {TEXT("ShapeLightR"),20,false,true}, {TEXT("PlainLightR"),20,false,false,true},
    {TEXT("LightBack"),21}, {TEXT("PrevLightBack"),21,true},
    {TEXT("Back"),22}, {TEXT("PrevBack"),22,true},
    {TEXT("Walk"),23}, {TEXT("PrevWalk"),23,true},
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
        for(const TCHAR* Id : {TEXT("LS_Skin")})
        {
            const int32 Index=Hero->GetMaterialIndex(FName(Id));
            FString Path=FString::Printf(TEXT("/Game/Laseta/Materials/MI_%s.MI_%s"),Id,Id);
            auto* Source=LoadObject<UMaterialInterface>(nullptr,*Path);
            if(Index!=INDEX_NONE && Source)
            {
                Slots.Add(Index); Original.Add(Source);Modern.Add(Hero->GetMaterial(Index));
            }
        }
        Ink=LoadObject<UMaterialInterface>(nullptr,TEXT("/Game/Hair04/MI_BrowInk.MI_BrowInk"));
        InkIndex=Hero->GetMaterialIndex(TEXT("LS_Features"));
        Veil(false);
        UE_LOG(LogTemp,Display,TEXT("ASTER_SKIN05 old=%d slot=%d overlay=%s"),Slots.Num(),InkIndex,*GetNameSafe(Hero->GetOverlayMaterial(true,InkIndex)));
        StartHead=Hero->GetSocketQuaternion(Head);
        const auto* Sk=Hero->GetSkeletalMeshAsset();
        UE_LOG(LogTemp,Display,TEXT("ASTER mesh=%s slots=%d bones=%d head=%d morphs=%d pos=%s"),*GetNameSafe(Sk),Hero->GetNumMaterials(),Hero->GetNumBones(),Hero->GetBoneIndex(Head),Sk ? Sk->GetMorphTargets().Num() : 0,*Hero->GetSocketLocation(Head).ToString());
        for(int32 Slot=0;Slot<Hero->GetNumMaterials();++Slot)
            UE_LOG(LogTemp,Display,TEXT("ASTER slot[%d] %s"),Slot,*GetNameSafe(Hero->GetMaterial(Slot)));
    }
    bReel=FParse::Param(FCommandLine::Get(),TEXT("AsterReel"));
    bCapture=bReel || FParse::Param(FCommandLine::Get(),TEXT("AsterCapture"));
    if (bReel) IFileManager::Get().MakeDirectory(*(FPaths::ProjectSavedDir()/TEXT("SkinReel")),true);
    bBench=FParse::Param(FCommandLine::Get(),TEXT("AsterBench"));
    bQuick=FParse::Param(FCommandLine::Get(),TEXT("AsterQuick"));
    if (bBench || bCapture)
    {
        IFileManager::Get().MakeDirectory(*(FPaths::ProjectSavedDir()/TEXT("Aster")),true);
        if(!Hero.IsValid() || !Sun.IsValid()) { UE_LOG(LogTemp,Error,TEXT("ASTER Missing scene actors")); FPlatformMisc::RequestExitWithStatus(false,2); return; }
        Samples=TEXT("phase,frame,mode,gpu_ms,delta_ms,rhi_draws,rhi_prims\n");
        SetupPhase();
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
void AAsterMode::SetOld(bool Value)
{
    if(!Hero.IsValid())return;
    for(int32 i=0;i<Slots.Num();++i) Hero->SetMaterial(Slots[i],Value?Original[i].Get():Modern[i].Get());
    bOld=Value;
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
    Shot(1);
    SetLight(I.Elev,I.Az);
    if(Sun.IsValid())
    {
        auto* Key=Sun->GetLightComponent();
        Key->SetIntensity(I.Power);
        const FLinearColor Day(1.f,.932f,.86f,1.f);
        const FLinearColor Tint=Look==10?FLinearColor(.70f,.85f,1.f,1.f):((Look==6||Look==11)?FLinearColor(1.f,.767f,.645f,1.f):Day);
        Key->SetLightColor(Tint);
    }
    const FVector Focus(4.0,0,I.FocusZ);
    const FVector Offset=FRotator(I.Height,I.Angle,0).Vector()*I.Radius;
    for(TActorIterator<ACameraActor> It(GetWorld());It;++It)
    {
        if(!It->ActorHasTag(TEXT("View1")))continue;
        It->SetActorLocationAndRotation(Focus+Offset,(-Offset).Rotation());
        UCameraComponent* Camera=It->GetCameraComponent();
        Camera->SetFieldOfView(I.Fov);
        Camera->PostProcessSettings.bOverride_DepthOfFieldFocalDistance=true;
        Camera->PostProcessSettings.DepthOfFieldFocalDistance=I.Radius-4.f;
        Camera->PostProcessSettings.bOverride_DepthOfFieldFstop=true;
        Camera->PostProcessSettings.DepthOfFieldFstop=7.5f;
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
        SetView(2);
        SetOld(Phase==1 || Phase==2);
        return;
    }
    const auto& S=Stills[Phase];
    SetView(S.Look);
    SetOld(S.Old);
    ShadowMode(S.IgnoreCast?2:0);
    Hero->SetCustomPrimitiveDataFloat(4,S.Plain?1.f:0.f);
    UE_LOG(LogTemp,Display,TEXT("ASTER_SKIN_SLOT %s"),*GetNameSafe(Hero->GetMaterial(Hero->GetMaterialIndex(TEXT("LS_Skin")))));
    UE_LOG(LogTemp,Display,TEXT("ASTER pass %s"),S.Name);
}
void AAsterMode::Reel()
{
    // 3 shots at 30 frames per second. Use full engine draws at every sample.
    if(FScreenshotRequest::IsScreenshotRequested()) return;
    if(ReelFrame>=360){EndTest();return;}
    const int32 Segment=ReelFrame/120;
    const int32 I=ReelFrame%120;
    float t=float(I)/119.f;
    float ease=.5f-.5f*FMath::Cos(PI*t);
    if(Repeats==0)
    {
        const int32 Look=Segment==0?0:(Segment==1?18:6);
        const float angle=Segment==0 ? -39.f+64.f*ease : (Segment==1?-14.f:30.f-55.f*ease);
        const float height=Segment==0 ? 3.f-2.f*ease : (Segment==1?1.f:2.f);
        const float radius=Segment==0 ? 171.f-11.f*ease : (Segment==1?152.f:230.f-62.f*ease);
        const float aim=Segment==0?118.f-1.f*ease:(Segment==1?115.f:102.f+18.f*ease);
        const float fov=Segment==0 ? 53.f-2.f*ease : (Segment==1?46.f:57.f-3.f*ease);
        const float solar=Segment==0?145.f:(Segment==1?271.f-220.f*ease:-61.f+14.f*ease);
        if(I==0) SetView(Look);
        SetLight(Segment==0?34.f:(Segment==1?31.f:16.f-4.f*ease),solar);
        FVector focus(4,0,aim);
        FVector ray=FRotator(height,angle,0).Vector()*radius;
        for(TActorIterator<ACameraActor> It(GetWorld());It;++It)
        {
            if(!It->ActorHasTag(TEXT("View1")))continue;
            It->SetActorLocationAndRotation(focus+ray,(-ray).Rotation());
            It->GetCameraComponent()->SetFieldOfView(fov);
            It->GetCameraComponent()->PostProcessSettings.DepthOfFieldFocalDistance=radius-4.f;
            break;
        }
        const float normalBlink=FMath::SmoothStep(.306f,.341f,t)*(1.f-FMath::SmoothStep(.35f,.418f,t));
        const float smileBlink=FMath::SmoothStep(.36f,.47f,t)*(1.f-FMath::SmoothStep(.71f,.86f,t));
        const float smile=FMath::SmoothStep(.16f,.43f,t)*(1.f-.75f*FMath::SmoothStep(.71f,.94f,t));
        Expression(Segment==2?smileBlink:(Segment==0?normalBlink:0.f),Segment==2?smile*.78f:0.f);
    }
    ++Repeats;
    if(Repeats >= (I==0?(Segment==0?220:90):4))
    {
        FString file=FPaths::ConvertRelativePathToFull(FPaths::ProjectSavedDir()/TEXT("SkinReel")/FString::Printf(TEXT("F%04d.png"),ReelFrame));
        FScreenshotRequest::RequestScreenshot(file,false,false);
        if((ReelFrame%30)==0)UE_LOG(LogTemp,Display,TEXT("ASTER_REEL %d / 360"),ReelFrame);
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
        if(PC->WasInputKeyJustPressed(EKeys::B)) SetOld(!bOld);
        if(PC->WasInputKeyJustPressed(EKeys::N) && Hero.IsValid()){ bPlainSkin=!bPlainSkin; Hero->SetCustomPrimitiveDataFloat(4,bPlainSkin?1.f:0.f); }
        if(PC->WasInputKeyJustPressed(EKeys::J)) ShadowMode(MergeMode==2?0:2);
        if(PC->WasInputKeyJustPressed(EKeys::P)) SetView(0);
        if(PC->WasInputKeyJustPressed(EKeys::T)) Veil(!bDry);
        if(PC->WasInputKeyJustPressed(EKeys::Y) && Hero.IsValid()){bPlain=!bPlain;Hero->SetCustomPrimitiveDataFloat(29,bPlain?1.f:0.f);}
        if(PC->WasInputKeyJustPressed(EKeys::V)) SetView(1);
        if(PC->WasInputKeyJustPressed(EKeys::G)) SetView(12);
        if(PC->WasInputKeyJustPressed(EKeys::H)) Bangs(!bBangsOff);
        if(PC->WasInputKeyJustPressed(EKeys::I) && Hero.IsValid()) {bEyeOff=!bEyeOff;Hero->SetCustomPrimitiveDataFloat(27,bEyeOff?1.f:0.f);}
        if(PC->WasInputKeyJustPressed(EKeys::Seven)) SetView(7);
        if(PC->WasInputKeyJustPressed(EKeys::Eight)) SetView(5);
        if(PC->WasInputKeyJustPressed(EKeys::Nine)) SetView(9);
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
                Cam->SetActorLocationAndRotation(Orbit.RotateVector(Cam->GetActorLocation()),Cam->GetActorRotation()+Orbit);
            }
        }
        if(Sun.IsValid())
        {
            if(PC->WasInputKeyJustPressed(EKeys::R)) {SetView(0);ShadowMode(0);SetOld(false);bPlainSkin=false;Hero->SetCustomPrimitiveDataFloat(4,0.f);Veil(false);bPlain=false;Hero->SetCustomPrimitiveDataFloat(29,0.f);Bangs(false);Expression(0,0);bEyeOff=false;Hero->SetCustomPrimitiveDataFloat(27,0);Shade(false);bNoSDF=false;if(Hero.IsValid()) Hero->SetCustomPrimitiveDataFloat(25,0.f);}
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
            Samples+=FString::Printf(TEXT("%d,%d,%s,%.5f,%.5f,%d,%d\n"),Phase,Frame,bOld?TEXT("Skin041"):TEXT("Skin05"),Ms,1000.0*DT,GNumDrawCallsRHI[0],GNumPrimitivesDrawnRHI[0]);
        }
        if(Frame>=360){if(++Phase>=4){EndTest();return;} SetupPhase();}
    }
    else
    {
        int32 At=Phase==0?220:115;
        if(Frame==At)
        {
            const FString Dest=FPaths::ConvertRelativePathToFull(FPaths::ProjectSavedDir()/TEXT("Aster")/(FString(Stills[Phase].Name)+TEXT(".png")));
            FScreenshotRequest::RequestScreenshot(Dest,false,false);
        }
        if(Frame>At+8 && !FScreenshotRequest::IsScreenshotRequested())
        {
            if(++Phase>=(bQuick?12:static_cast<int32>(UE_ARRAY_COUNT(Stills)))){EndTest();return;}
            SetupPhase();
        }
    }
}
