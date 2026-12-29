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
IMPLEMENT_PRIMARY_GAME_MODULE(FDefaultGameModuleImpl, Aster, "Aster");

namespace {
struct FPortraitLook {float Angle,Height,FocusZ,Radius,Fov,Elev,Az,Power,FocusX,FocusY;};
constexpr FPortraitLook Looks[] = {
    {-6,0,111,223,50,16,2,4.35f,0,0}, // Halo
    {-31,0,95,145,47,18,-26,4.25f,-25,-34}, // Sail
    {-24,6,146.5f,110,38,17,-19,4.35f,0,0}, // Crest
    {-36,8,152.5f,87,27,19,-28,4.35f,0,-10}, // Prong
    {-31,0,95,145,47,29,151,4.25f,-25,-34}, // Satin
    {-31,0,95,145,47,25,59,4.25f,-25,-34}, // Cross
    {147,6,97,163,47,21,143,4.35f,-25,-33}, // Rear
    {-22,3,146,116,38,34,147,4.2f,0,0}, // Head
    {25,3,110,219,54,33,128,4.3f,0,0}, // Glide
    {33,8,146,113,37,21,74,4.4f,0,0}, // Ruby
    {-22,3,98,118,35,13,-15,4.5f,-29,-41}, // Veins
    {-9,1,86,300,57,18,27,4.45f,2,0}, // Full
    {14,9,111,218,53,52,-154,4.25f,0,0}, // Cold
    {-25,1,112,231,50,9,-35,4.4f,0,0}, // Dusk
};
struct FShot {const TCHAR* Name; int Look; int Style;};
const FShot Stills[] = {
    {TEXT("NewHalo"),0,0},
    {TEXT("OldHalo"),0,1},
    {TEXT("OffHalo"),0,2},
    {TEXT("EvenHalo"),0,3},
    {TEXT("FreeHalo"),0,4},
    {TEXT("PlainHalo"),0,5},
    {TEXT("NewSail"),1,0},
    {TEXT("OldSail"),1,1},
    {TEXT("OffSail"),1,2},
    {TEXT("EvenSail"),1,3},
    {TEXT("FreeSail"),1,4},
    {TEXT("PlainSail"),1,5},
    {TEXT("NewCrest"),2,0},
    {TEXT("OldCrest"),2,1},
    {TEXT("OffCrest"),2,2},
    {TEXT("EvenCrest"),2,3},
    {TEXT("FreeCrest"),2,4},
    {TEXT("PlainCrest"),2,5},
    {TEXT("NewProng"),3,0},
    {TEXT("OldProng"),3,1},
    {TEXT("OffProng"),3,2},
    {TEXT("EvenProng"),3,3},
    {TEXT("FreeProng"),3,4},
    {TEXT("PlainProng"),3,5},
    {TEXT("NewSatin"),4,0},
    {TEXT("OldSatin"),4,1},
    {TEXT("OffSatin"),4,2},
    {TEXT("EvenSatin"),4,3},
    {TEXT("NewCross"),5,0},
    {TEXT("OldCross"),5,1},
    {TEXT("OffCross"),5,2},
    {TEXT("EvenCross"),5,3},
    {TEXT("NewRear"),6,0},
    {TEXT("OldRear"),6,1},
    {TEXT("OffRear"),6,2},
    {TEXT("EvenRear"),6,3},
    {TEXT("NewHead"),7,0},
    {TEXT("OldHead"),7,1},
    {TEXT("OffHead"),7,2},
    {TEXT("EvenHead"),7,3},
    {TEXT("NewGlide"),8,0},
    {TEXT("OldGlide"),8,1},
    {TEXT("OffGlide"),8,2},
    {TEXT("EvenGlide"),8,3},
    {TEXT("NewRuby"),9,0},
    {TEXT("OldRuby"),9,1},
    {TEXT("OffRuby"),9,2},
    {TEXT("EvenRuby"),9,3},
    {TEXT("NewVeins"),10,0},
    {TEXT("OldVeins"),10,1},
    {TEXT("OffVeins"),10,2},
    {TEXT("EvenVeins"),10,3},
    {TEXT("NewFull"),11,0},
    {TEXT("OldFull"),11,1},
    {TEXT("OffFull"),11,2},
    {TEXT("EvenFull"),11,3},
    {TEXT("NewCold"),12,0},
    {TEXT("OldCold"),12,1},
    {TEXT("OffCold"),12,2},
    {TEXT("EvenCold"),12,3},
    {TEXT("NewDusk"),13,0},
    {TEXT("OldDusk"),13,1},
    {TEXT("OffDusk"),13,2},
    {TEXT("EvenDusk"),13,3},
    {TEXT("BlockSail"),1,6},
    {TEXT("BlockFreeSail"),1,7}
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
        const TCHAR* Names[]={TEXT("LH_Hair"),TEXT("LD_Wings")};
        const TCHAR* Paths[]={TEXT("/Game/AO051/MI_AO_Silk.MI_AO_Silk"),TEXT("/Game/Laseta/Materials/MI_LD_Wings.MI_LD_Wings")};
        for(int32 i=0;i<2;i++)
        {
            int32 Id=Hero->GetMaterialIndex(FName(Names[i]));
            auto* Old=LoadObject<UMaterialInterface>(nullptr,Paths[i]);
            if(Id!=INDEX_NONE && Old){DrakeSlots.Add(Id);PrevDrake.Add(Old);NewDrake.Add(Hero->GetMaterial(Id));}
        }
        UE_LOG(LogTemp,Display,TEXT("ASTER_DRAKE_SLOTS %d"),DrakeSlots.Num());
        SetDrake(0);
        SetAO(4);
        Ink=LoadObject<UMaterialInterface>(nullptr,TEXT("/Game/Hair04/MI_BrowInk.MI_BrowInk"));
        InkIndex=Hero->GetMaterialIndex(TEXT("LS_Features"));
        Veil(false);
        UE_LOG(LogTemp,Display,TEXT("ASTER_07 slot=%d overlay=%s"),InkIndex,*GetNameSafe(Hero->GetOverlayMaterial(true,InkIndex)));
        StartHead=Hero->GetSocketQuaternion(Head);
        const auto* Sk=Hero->GetSkeletalMeshAsset();
        UE_LOG(LogTemp,Display,TEXT("ASTER mesh=%s slots=%d bones=%d head=%d morphs=%d pos=%s"),*GetNameSafe(Sk),Hero->GetNumMaterials(),Hero->GetNumBones(),Hero->GetBoneIndex(Head),Sk ? Sk->GetMorphTargets().Num() : 0,*Hero->GetSocketLocation(Head).ToString());
        for(int32 Slot=0;Slot<Hero->GetNumMaterials();++Slot)
            UE_LOG(LogTemp,Display,TEXT("ASTER slot[%d] %s"),Slot,*GetNameSafe(Hero->GetMaterial(Slot)));
    }
    bReel=FParse::Param(FCommandLine::Get(),TEXT("AsterReel"));
    bCapture=bReel || FParse::Param(FCommandLine::Get(),TEXT("AsterCapture"));
    if (bReel) IFileManager::Get().MakeDirectory(*(FPaths::ProjectSavedDir()/TEXT("DrakeReel")),true);
    bBench=FParse::Param(FCommandLine::Get(),TEXT("AsterBench"));
    bQuick=FParse::Param(FCommandLine::Get(),TEXT("AsterQuick"));
    if (bBench || bCapture)
    {
        IFileManager::Get().MakeDirectory(*(FPaths::ProjectSavedDir()/TEXT("Aster")),true);
        if(!Hero.IsValid() || !Sun.IsValid()) { UE_LOG(LogTemp,Error,TEXT("ASTER Missing scene actors")); FPlatformMisc::RequestExitWithStatus(false,2); return; }
        Samples=TEXT("phase,frame,mode,gpu_ms,delta_ms,rhi_draws,rhi_prims\n");
        if(bReel)
        {
            SetAO(4);
            SetDrake(0);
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
void AAsterMode::SetDrake(int32 Mode)
{
    if(!Hero.IsValid()) return;
    DrakeMode=FMath::Clamp(Mode,0,5);
    for(int32 i=0;i<DrakeSlots.Num();i++)
        Hero->SetMaterial(DrakeSlots[i],DrakeMode==1?PrevDrake[i].Get():NewDrake[i].Get());
    Hero->SetCustomPrimitiveDataFloat(7,float(DrakeMode));
    UE_LOG(LogTemp,Display,TEXT("ASTER_DRAKE_MODE %d"),DrakeMode);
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
        const bool WarmSky=Look==0||Look==2||Look==11||Look==13;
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
        Camera->PostProcessSettings.DepthOfFieldFstop=(Look==3||Look==10)?22.f:13.f;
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
        SetDrake((Phase==1 || Phase==2)?1:0);
        return;
    }
    const auto& S=Stills[Phase];
    SetView(S.Look);
    SetDrake(S.Style==6?0:(S.Style==7?4:S.Style));
    ShadowMode(0);
    if(S.Style==6 && Sun.IsValid())
    {
        // Capture-only test: put a real occluder upstream on the path to the sun.
        FVector P(-31.,-40.f,94.);
        auto* Cube=LoadObject<UStaticMesh>(nullptr,TEXT("/Engine/BasicShapes/Cube.Cube"));
        auto* Test=GetWorld()->SpawnActor<AStaticMeshActor>();
        if(Test && Cube)
        {
            auto* Comp=Test->GetStaticMeshComponent();
            Comp->SetMobility(EComponentMobility::Movable);
            Comp->SetStaticMesh(Cube);
            Comp->SetCastShadow(true);
            Comp->SetCastHiddenShadow(true);
            Comp->SetCollisionEnabled(ECollisionEnabled::NoCollision);
            Test->SetActorHiddenInGame(true);
            Test->SetActorScale3D(FVector(.040,.119,.48));
            Test->SetActorLocationAndRotation(P-60.*Sun->GetActorForwardVector(),Sun->GetActorRotation());
            UE_LOG(LogTemp,Display,TEXT("ASTER_SHADOW_TEST_BLOCKER"));
        }
    }
    UE_LOG(LogTemp,Display,TEXT("ASTER pass %s"),S.Name);
}
void AAsterMode::Reel()
{
    // 4 shots at 30 frames per second. Use full engine draws at every sample.
    if(FScreenshotRequest::IsScreenshotRequested()) return;
    if(ReelFrame>=480){EndTest();return;}
    const int32 Segment=ReelFrame/120;
    const int32 I=ReelFrame%120;
    float t=float(I)/119.f;
    float ease=.5f-.5f*FMath::Cos(PI*t);
    if(Repeats==0)
    {
        const int32 Look=Segment==0?0:(Segment==1?1:(Segment==2?2:13));
        const float angle=Segment==0 ? -26.f+50.f*ease:(Segment==1?-31.f:(Segment==2?-42.f+81.f*ease:28.f-54.f*ease));
        const float height=Segment==0 ? 2.f:(Segment==1?1.f:(Segment==2?7.f:2.f));
        const float radius=Segment==0 ? 224.f:(Segment==1?144.f:(Segment==2?109.f:303.f-78.f*ease));
        const float aim=Segment==0?111.f:(Segment==1?95.f:(Segment==2?146.f:86.f+25.f*ease));
        const float fov=Segment==0 ? 51.f:(Segment==1?47.f:(Segment==2?38.f:57.f-5.f*ease));
        const float solar=Segment==0?14.f:(Segment==1?148.f-180.f*ease:(Segment==2?5.f:-37.f+22.f*ease));
        if(I==0) SetView(Look);
        SetLight(Segment==3?10.f:18.f,solar);
        FVector focus(Looks[Look].FocusX,Looks[Look].FocusY,aim);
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
        Expression(Segment==3?smileBlink:(Segment==0?normalBlink:0.f),Segment==3?smile*.78f:0.f);
    }
    ++Repeats;
    if(Repeats >= (I==0?(Segment==0?220:90):4))
    {
        FString file=FPaths::ConvertRelativePathToFull(FPaths::ProjectSavedDir()/TEXT("DrakeReel")/FString::Printf(TEXT("F%04d.png"),ReelFrame));
        FScreenshotRequest::RequestScreenshot(file,false,false);
        if((ReelFrame%30)==0)UE_LOG(LogTemp,Display,TEXT("ASTER_REEL %d / 480"),ReelFrame);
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
        if(PC->WasInputKeyJustPressed(EKeys::B)) SetDrake(DrakeMode==1?0:1);
        if(PC->WasInputKeyJustPressed(EKeys::U)) SetDrake(DrakeMode==2?0:2);
        if(PC->WasInputKeyJustPressed(EKeys::D)) SetDrake(DrakeMode==5?0:5);
        if(PC->WasInputKeyJustPressed(EKeys::C)) SetDrake(DrakeMode==3?0:3);
        if(PC->WasInputKeyJustPressed(EKeys::X)) SetDrake(DrakeMode==4?0:4);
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
                Cam->SetActorLocationAndRotation(Orbit.RotateVector(Cam->GetActorLocation()),Cam->GetActorRotation()+Orbit);
            }
        }
        if(Sun.IsValid())
        {
            if(PC->WasInputKeyJustPressed(EKeys::R)) {SetView(0);ShadowMode(0);SetDrake(0);SetAO(4);bPlainSkin=false;Hero->SetCustomPrimitiveDataFloat(4,0.f);Veil(false);bPlain=false;Hero->SetCustomPrimitiveDataFloat(29,0.f);Bangs(false);Expression(0,0);bEyeOff=false;Hero->SetCustomPrimitiveDataFloat(27,0);Shade(false);bNoSDF=false;if(Hero.IsValid()) Hero->SetCustomPrimitiveDataFloat(25,0.f);}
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
            Samples+=FString::Printf(TEXT("%d,%d,%s,%.5f,%.5f,%d,%d\n"),Phase,Frame,DrakeMode==1?TEXT("Old"):TEXT("New"),Ms,1000.0*DT,GNumDrawCallsRHI[0],GNumPrimitivesDrawnRHI[0]);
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
            if(++Phase>=(bQuick?24:static_cast<int32>(UE_ARRAY_COUNT(Stills)))){EndTest();return;}
            SetupPhase();
        }
    }
}
