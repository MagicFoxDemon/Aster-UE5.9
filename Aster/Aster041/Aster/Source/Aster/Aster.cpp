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
    {  0, 1, 137.9f, 108, 32,  28,-144,4.50f},
    { 33, 4, 138.0f, 108, 33,  37, 127,4.40f},
    {-39, 0, 137.6f, 107, 33,  23,-118,4.15f},
    { -8,-3, 137.7f, 108, 34,  26,  94,4.15f},
    { 24, 0, 138.9f, 115, 38,  10, -50,4.50f},
    { -6,12, 137.6f, 106, 34,  76, 155,4.50f},
    {-68, 0, 137.8f, 115, 36,  26, 125,4.30f},
    {  8,-4, 140.0f, 124, 41,  25,-147,4.50f},
    { 19, 5, 139.1f, 119, 39,  26,-146,4.45f},
    {  0, 2, 137.6f, 106, 25,  28,-144,4.50f},
    {  0, 1, 137.9f, 108, 32,  28, 144,4.50f},
    { -21,4, 139.2f, 113, 38,  32, 148,4.15f},
    { 15, 2, 139.4f, 116, 36,  12, -36,4.35f},
    { -12,-6, 137.6f, 115, 36, 37,-128,4.10f},
    {  0, 1, 137.9f, 108, 32,  35, 180,4.15f},
    { 22,-1, 139.2f, 114, 36,  18,-117,4.35f},
    { 43, 15,139.3f,105,28,32,145,4.25f},
    {-44, 11,139.2f,108,31,23,-153,4.12f},
    {154, 17,139.7f,117,41,35,-17,4.10f},
    {101,  6,138.6f,118,40,29,-68,4.31f},
    {-29, 21,139.7f,110,33,38,-153,4.34f},
    { -9,  4,140.1f,115,37,25,-109,4.20f},
    { -9,  4,140.1f,115,37,25, 112,4.20f},
    { 30, 23,139.4f,108,24,29,-150,4.12f},
    {-8,4,139.2f,114,39,26,66,4.35f},
    {-9,4,139.2f,114,39,25,74,4.35f},
    {-9,4,139.2f,114,39,25,54,4.35f},
    {-9,4,139.2f,114,39,25,44,4.35f},
    {-9,4,139.2f,114,39,25,83,4.35f},
    {-9,4,139.2f,114,39,22,34,4.35f},
    {-9,4,139.2f,114,39,38,65,4.35f},
    {-9,4,139.2f,114,39,37,47,4.35f},
    {-9,4,139.2f,114,39,49,65,4.35f},
    {8,0,139.2f,114,40,25,-62,4.35f},
    {-8,4,131.7f,120,45,26,66,4.35f},
    {-8,4,131.7f,120,45,40,110,4.35f},
    {-18,4,133,123,45,52,150,4.35f},
    {-8,6,139.2f,115,38,15,65,4.35f},
    {-9,4,139.2f,114,39,25,90,4.35f},
    {-9,4,139.2f,114,39,13,47,4.35f}
};
struct FShot {const TCHAR* Name;int Look;int Mode=0;};
const FShot Stills[] = {
    {TEXT("Horn"),24}, {TEXT("PrevHorn"),24,1}, {TEXT("ShapeHorn"),24,2},
    {TEXT("Lateral"),25}, {TEXT("PrevLateral"),25,1}, {TEXT("ShapeLateral"),25,2},
    {TEXT("Amber"),26}, {TEXT("PrevAmber"),26,1}, {TEXT("ShapeAmber"),26,2},
    {TEXT("Twist"),27}, {TEXT("PrevTwist"),27,1}, {TEXT("ShapeTwist"),27,2},
    {TEXT("Eighty"),28}, {TEXT("PrevEighty"),28,1}, {TEXT("ShapeEighty"),28,2},
    {TEXT("Low"),29}, {TEXT("PrevLow"),29,1}, {TEXT("ShapeLow"),29,2},
    {TEXT("Height"),30}, {TEXT("PrevHeight"),30,1}, {TEXT("ShapeHeight"),30,2},
    {TEXT("Tilt"),31}, {TEXT("PrevTilt"),31,1}, {TEXT("ShapeTilt"),31,2},
    {TEXT("Sky"),32}, {TEXT("PrevSky"),32,1}, {TEXT("ShapeSky"),32,2},
    {TEXT("Reverse"),33}, {TEXT("PrevReverse"),33,1}, {TEXT("ShapeReverse"),33,2},
    {TEXT("Arm"),34}, {TEXT("PrevArm"),34,1}, {TEXT("ShapeArm"),34,2},
    {TEXT("Chest"),35}, {TEXT("PrevChest"),35,1}, {TEXT("ShapeChest"),35,2},
    {TEXT("Soft"),36}, {TEXT("PrevSoft"),36,1}, {TEXT("ShapeSoft"),36,2},
    {TEXT("Fire"),37}, {TEXT("PrevFire"),37,1}, {TEXT("ShapeFire"),37,2},
    {TEXT("Half"),38}, {TEXT("PrevHalf"),38,1}, {TEXT("ShapeHalf"),38,2},
    {TEXT("Sunset"),39}, {TEXT("PrevSunset"),39,1}, {TEXT("ShapeSunset"),39,2},
    {TEXT("Dusk"),4}, {TEXT("PrevDusk"),4,1}, {TEXT("ShapeDusk"),4,2},
    {TEXT("Sweep"),22}, {TEXT("PrevSweep"),22,1}, {TEXT("ShapeSweep"),22,2},
    {TEXT("Noon"),5}, {TEXT("PrevNoon"),5,1}, {TEXT("ShapeNoon"),5,2},
    {TEXT("Front"),0}, {TEXT("PrevFront"),0,1}, {TEXT("ShapeFront"),0,2},
    {TEXT("Braid"),16}, {TEXT("PrevBraid"),16,1}, {TEXT("ShapeBraid"),16,2},
    {TEXT("Armor"),7}, {TEXT("PrevArmor"),7,1}, {TEXT("ShapeArmor"),7,2},
    {TEXT("Rear"),18}, {TEXT("PrevRear"),18,1}, {TEXT("ShapeRear"),18,2}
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
        for(const TCHAR* Id : {TEXT("LH_Hair")})
        {
            const int32 Index=Hero->GetMaterialIndex(FName(Id));
            FString Path=FString::Printf(TEXT("/Game/Face03/MI_F03_%s.MI_F03_%s"),Id,Id);
            auto* Source=LoadObject<UMaterialInterface>(nullptr,*Path);
            if(Index!=INDEX_NONE && Source)
            {
                Slots.Add(Index); Original.Add(Source);Modern.Add(Hero->GetMaterial(Index));
            }
        }
        Ink=LoadObject<UMaterialInterface>(nullptr,TEXT("/Game/Hair04/MI_BrowInk.MI_BrowInk"));
        InkIndex=Hero->GetMaterialIndex(TEXT("LS_Features"));
        Veil(false);
        UE_LOG(LogTemp,Display,TEXT("ASTER_HAIR04 old=%d slot=%d overlay=%s"),Slots.Num(),InkIndex,*GetNameSafe(Hero->GetOverlayMaterial(true,InkIndex)));
        StartHead=Hero->GetSocketQuaternion(Head);
        const auto* Sk=Hero->GetSkeletalMeshAsset();
        UE_LOG(LogTemp,Display,TEXT("ASTER mesh=%s slots=%d bones=%d head=%d morphs=%d pos=%s"),*GetNameSafe(Sk),Hero->GetNumMaterials(),Hero->GetNumBones(),Hero->GetBoneIndex(Head),Sk ? Sk->GetMorphTargets().Num() : 0,*Hero->GetSocketLocation(Head).ToString());
        for(int32 Slot=0;Slot<Hero->GetNumMaterials();++Slot)
            UE_LOG(LogTemp,Display,TEXT("ASTER slot[%d] %s"),Slot,*GetNameSafe(Hero->GetMaterial(Slot)));
    }
    bReel=FParse::Param(FCommandLine::Get(),TEXT("AsterReel"));
    bCapture=bReel || FParse::Param(FCommandLine::Get(),TEXT("AsterCapture"));
    if (bReel) IFileManager::Get().MakeDirectory(*(FPaths::ProjectSavedDir()/TEXT("HairReel")),true);
    bBench=FParse::Param(FCommandLine::Get(),TEXT("AsterBench"));
    bQuick=FParse::Param(FCommandLine::Get(),TEXT("AsterQuick"));
    if (bBench || bCapture)
    {
        IFileManager::Get().MakeDirectory(*(FPaths::ProjectSavedDir()/TEXT("Aster")),true);
        if(!Hero.IsValid() || !Sun.IsValid()) { UE_LOG(LogTemp,Error,TEXT("ASTER Missing scene actors")); FPlatformMisc::RequestExitWithStatus(false,2); return; }
        Samples=TEXT("phase,frame,mode,gpu_ms,delta_ms,rhi_draws,rhi_prims\n");
        SetupPhase();
    }
    else SetView(27);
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
    Veil(bDry);
}
void AAsterMode::Veil(bool Value)
{
    bDry=Value;
    if(Hero.IsValid() && InkIndex!=INDEX_NONE && Ink)
        Hero->SetOverlayMaterial((bDry||bOld)?nullptr:Ink.Get(),true,InkIndex);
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
        const FLinearColor Tint=Look==13?FLinearColor(.70f,.85f,1.f,1.f):(Look==15?FLinearColor(1.f,.65f,.66f,1.f):Day);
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
        SetView(24);
        ShadowMode((Phase==1 || Phase==2)?1:0);
        return;
    }
    const auto& S=Stills[Phase];
    SetView(S.Look);
    ShadowMode(S.Mode);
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
        const int32 Look=Segment==0?11:(Segment==1?9:12);
        const float angle=Segment==0 ? -54.f+105.f*ease : (Segment==1?-13.f:138.f-113.f*ease);
        const float height=Segment==0 ? 8.f-4.f*ease : (Segment==1?4.f:13.f-10.f*ease);
        const float radius=Segment==0 ? 117.f-7.f*ease : (Segment==1?107.f:116.f+6.f*ease);
        const float aim=Segment==0?139.7f-.6f*ease:(Segment==1?140.25f:139.5f);
        const float fov=Segment==0 ? 34.f-3.f*ease : (Segment==1?36.f:41.f-4.f*ease);
        const float solar=Segment==0?154.f:(Segment==1?267.f-174.f*ease:-48.f+11.f*ease);
        if(I==0) SetView(Look);
        SetLight(Segment==0?32.f:(Segment==1?31.f:14.f-4.f*ease),solar);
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
        FString file=FPaths::ConvertRelativePathToFull(FPaths::ProjectSavedDir()/TEXT("HairReel")/FString::Printf(TEXT("F%04d.png"),ReelFrame));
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
        if(PC->WasInputKeyJustPressed(EKeys::SpaceBar)) {SetView((Preset+1)%UE_ARRAY_COUNT(Looks)); Expression(Preset==8?1.f:0.f,Preset==8?.72f:0.f);}
        if(PC->WasInputKeyJustPressed(EKeys::B)) ShadowMode(MergeMode==1?0:1);
        if(PC->WasInputKeyJustPressed(EKeys::J)) ShadowMode(MergeMode==2?0:2);
        if(PC->WasInputKeyJustPressed(EKeys::P)) SetView(27);
        if(PC->WasInputKeyJustPressed(EKeys::T)) Veil(!bDry);
        if(PC->WasInputKeyJustPressed(EKeys::Y) && Hero.IsValid()){bPlain=!bPlain;Hero->SetCustomPrimitiveDataFloat(29,bPlain?1.f:0.f);}
        if(PC->WasInputKeyJustPressed(EKeys::V)) SetView(16);
        if(PC->WasInputKeyJustPressed(EKeys::G)) SetView(18);
        if(PC->WasInputKeyJustPressed(EKeys::H)) Bangs(!bBangsOff);
        if(PC->WasInputKeyJustPressed(EKeys::I) && Hero.IsValid()) {bEyeOff=!bEyeOff;Hero->SetCustomPrimitiveDataFloat(27,bEyeOff?1.f:0.f);}
        if(PC->WasInputKeyJustPressed(EKeys::Seven)) SetView(7);
        if(PC->WasInputKeyJustPressed(EKeys::Eight)) SetView(9);
        if(PC->WasInputKeyJustPressed(EKeys::Nine)) SetView(5);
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
            if(PC->WasInputKeyJustPressed(EKeys::R)) {SetView(27);ShadowMode(0);SetOld(false);Veil(false);bPlain=false;Hero->SetCustomPrimitiveDataFloat(29,0.f);Bangs(false);Expression(0,0);bEyeOff=false;Hero->SetCustomPrimitiveDataFloat(27,0);Shade(false);bNoSDF=false;if(Hero.IsValid()) Hero->SetCustomPrimitiveDataFloat(25,0.f);}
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
            Samples+=FString::Printf(TEXT("%d,%d,%s,%.5f,%.5f,%d,%d\n"),Phase,Frame,MergeMode==1?TEXT("Legacy"):TEXT("Merged"),Ms,1000.0*DT,GNumDrawCallsRHI[0],GNumPrimitivesDrawnRHI[0]);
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
            if(++Phase>=(bQuick?9:static_cast<int32>(UE_ARRAY_COUNT(Stills)))){EndTest();return;}
            SetupPhase();
        }
    }
}
