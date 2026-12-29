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
    {-14,2,119,165,54,32,143,4.35f}, // Day
    {14,4,114.5f,106,35,32,147,4.2f}, // Plate
    {-8,2,118.2f,64,19,33,-142,4.15f}, // Gem
    {-18,8,81,115,40,32,-128,4.3f}, // Belt
    {26,2,30.8f,137,49,29,147,4.22f}, // Boots
    {-8,1,86,300,57,30,142,4.35f}, // Full
    {-25,2,92.5f,121,32,34,105,4.15f}, // Cuff
    {154,9,109,187,50,31,-45,4.25f}, // Back
    {-9,0,116,155,51,26,133,4.2f}, // Cool
    {23,1,117,173,55,11,-51,4.45f}, // Gold
    {-32,4,112,114,41,23,82,4.35f}, // Side
    {11,15,113,143,48,74,164,4.25f}, // Top
    {-11,2,111,148,48,29,-114,4.25f}, // Left
    {-11,2,111,148,48,29,114,4.25f}, // Right
    {49,1,86,303,57,28,160,4.24f}, // Profile
    {-18,0,86,300,57,12,48,4.45f}, // Dusk
};
struct FShot {const TCHAR* Name; int Look; int Style;};
const FShot Stills[] = {
    {TEXT("NewDay"),0,0},
    {TEXT("OldDay"),0,1},
    {TEXT("PbrDay"),0,2},
    {TEXT("NewPlate"),1,0},
    {TEXT("OldPlate"),1,1},
    {TEXT("PbrPlate"),1,2},
    {TEXT("PlainPlate"),1,3},
    {TEXT("ClearPlate"),1,4},
    {TEXT("ShapePlate"),1,5},
    {TEXT("NewGem"),2,0},
    {TEXT("OldGem"),2,1},
    {TEXT("PbrGem"),2,2},
    {TEXT("PlainGem"),2,3},
    {TEXT("ClearGem"),2,4},
    {TEXT("ShapeGem"),2,5},
    {TEXT("NewBelt"),3,0},
    {TEXT("OldBelt"),3,1},
    {TEXT("PbrBelt"),3,2},
    {TEXT("PlainBelt"),3,3},
    {TEXT("ClearBelt"),3,4},
    {TEXT("ShapeBelt"),3,5},
    {TEXT("NewBoots"),4,0},
    {TEXT("OldBoots"),4,1},
    {TEXT("PbrBoots"),4,2},
    {TEXT("PlainBoots"),4,3},
    {TEXT("ClearBoots"),4,4},
    {TEXT("ShapeBoots"),4,5},
    {TEXT("NewFull"),5,0},
    {TEXT("OldFull"),5,1},
    {TEXT("PbrFull"),5,2},
    {TEXT("NewCuff"),6,0},
    {TEXT("OldCuff"),6,1},
    {TEXT("PbrCuff"),6,2},
    {TEXT("NewBack"),7,0},
    {TEXT("OldBack"),7,1},
    {TEXT("PbrBack"),7,2},
    {TEXT("NewCool"),8,0},
    {TEXT("OldCool"),8,1},
    {TEXT("PbrCool"),8,2},
    {TEXT("NewGold"),9,0},
    {TEXT("OldGold"),9,1},
    {TEXT("PbrGold"),9,2},
    {TEXT("NewSide"),10,0},
    {TEXT("OldSide"),10,1},
    {TEXT("PbrSide"),10,2},
    {TEXT("NewTop"),11,0},
    {TEXT("OldTop"),11,1},
    {TEXT("PbrTop"),11,2},
    {TEXT("NewLeft"),12,0},
    {TEXT("OldLeft"),12,1},
    {TEXT("PbrLeft"),12,2},
    {TEXT("NewRight"),13,0},
    {TEXT("OldRight"),13,1},
    {TEXT("PbrRight"),13,2},
    {TEXT("NewProfile"),14,0},
    {TEXT("OldProfile"),14,1},
    {TEXT("PbrProfile"),14,2},
    {TEXT("NewDusk"),15,0},
    {TEXT("OldDusk"),15,1},
    {TEXT("PbrDusk"),15,2},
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
        // Preserve one mesh. Only six material interfaces change in the old/new comparison.
        for(const TCHAR* Name : {TEXT("LA_Breastplate"),TEXT("LA_Pauldron"),TEXT("LA_Trim"),TEXT("LA_Pleats"),TEXT("LL_Gauntlet_Boot"),TEXT("LS_Lining")})
        {
            int32 Id=Hero->GetMaterialIndex(FName(Name));
            FString Path=FString::Printf(TEXT("/Game/Laseta/Materials/MI_%s.MI_%s"),Name,Name);
            auto* Old=LoadObject<UMaterialInterface>(nullptr,*Path);
            if(Id!=INDEX_NONE && Old) { WearSlots.Add(Id); PrevWear.Add(Old); NewWear.Add(Hero->GetMaterial(Id)); }
        }
        UE_LOG(LogTemp,Display,TEXT("ASTER_WARDROBE_SLOTS %d"), WearSlots.Num());
        SetWardrobe(0);
        SetAO(4);
        Ink=LoadObject<UMaterialInterface>(nullptr,TEXT("/Game/Hair04/MI_BrowInk.MI_BrowInk"));
        InkIndex=Hero->GetMaterialIndex(TEXT("LS_Features"));
        Veil(false);
        UE_LOG(LogTemp,Display,TEXT("ASTER_06 slot=%d overlay=%s"),InkIndex,*GetNameSafe(Hero->GetOverlayMaterial(true,InkIndex)));
        StartHead=Hero->GetSocketQuaternion(Head);
        const auto* Sk=Hero->GetSkeletalMeshAsset();
        UE_LOG(LogTemp,Display,TEXT("ASTER mesh=%s slots=%d bones=%d head=%d morphs=%d pos=%s"),*GetNameSafe(Sk),Hero->GetNumMaterials(),Hero->GetNumBones(),Hero->GetBoneIndex(Head),Sk ? Sk->GetMorphTargets().Num() : 0,*Hero->GetSocketLocation(Head).ToString());
        for(int32 Slot=0;Slot<Hero->GetNumMaterials();++Slot)
            UE_LOG(LogTemp,Display,TEXT("ASTER slot[%d] %s"),Slot,*GetNameSafe(Hero->GetMaterial(Slot)));
    }
    bReel=FParse::Param(FCommandLine::Get(),TEXT("AsterReel"));
    bCapture=bReel || FParse::Param(FCommandLine::Get(),TEXT("AsterCapture"));
    if (bReel) IFileManager::Get().MakeDirectory(*(FPaths::ProjectSavedDir()/TEXT("WardrobeReel")),true);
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
            SetWardrobe(0);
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
void AAsterMode::SetWardrobe(int32 Mode)
{
    if(!Hero.IsValid()) return;
    WearMode=FMath::Clamp(Mode,0,4);
    for(int32 i=0;i<WearSlots.Num();i++) Hero->SetMaterial(WearSlots[i], WearMode==1?PrevWear[i].Get():NewWear[i].Get());
    Hero->SetCustomPrimitiveDataFloat(6,float(WearMode));
    UE_LOG(LogTemp,Display,TEXT("ASTER_WEAR %d"),WearMode);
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
        const FLinearColor Tint=Look==8?FLinearColor(.65f,.81f,1.f,1.f):((Look==9||Look==15)?FLinearColor(1.f,.725f,.57f,1.f):Day);
        Key->SetLightColor(Tint);
    }
    const FVector Focus(Look==2?6.2:3.1, Look==6?-31.:0., I.FocusZ);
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
        Camera->PostProcessSettings.DepthOfFieldFstop=(Look==2||Look==1)?20.f:10.f;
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
        SetWardrobe((Phase==1 || Phase==2)?1:0);
        return;
    }
    const auto& S=Stills[Phase];
    SetView(S.Look);
    SetWardrobe(S.Style==5?0:S.Style);
    ShadowMode(S.Style==5?2:0);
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
        const int32 Look=Segment==0?0:(Segment==1?1:(Segment==2?3:9));
        const float angle=Segment==0 ? -30.f+59.f*ease:(Segment==1?14.f-21.f*ease:(Segment==2?-41.f+63.f*ease:28.f-48.f*ease));
        const float height=Segment==0 ? 4.f-3.f*ease:(Segment==1?3.f:(Segment==2?10.f:2.f));
        const float radius=Segment==0 ? 174.f-15.f*ease:(Segment==1?107.f-18.f*ease:(Segment==2?140.f:301.f-121.f*ease));
        const float aim=Segment==0?119.f:(Segment==1?115.f+2.f*ease:(Segment==2?81.f-11.f*ease:86.f+29.f*ease));
        const float fov=Segment==0 ? 54.f-4.f*ease:(Segment==1?36.f-8.f*ease:(Segment==2?39.f+12.f*ease:57.f-4.f*ease));
        const float solar=Segment==0?149.f:(Segment==1?255.f-170.f*ease:(Segment==2?212.f-83.f*ease:-56.f+8.f*ease));
        if(I==0) SetView(Look);
        SetLight(Segment==3?12.f:31.f,solar);
        FVector focus(3.1,0,aim);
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
        Expression(Segment==3?smileBlink:(Segment==0?normalBlink:0.f),Segment==3?smile*.78f:0.f);
    }
    ++Repeats;
    if(Repeats >= (I==0?(Segment==0?220:90):4))
    {
        FString file=FPaths::ConvertRelativePathToFull(FPaths::ProjectSavedDir()/TEXT("WardrobeReel")/FString::Printf(TEXT("F%04d.png"),ReelFrame));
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
        if(PC->WasInputKeyJustPressed(EKeys::B)) SetWardrobe(WearMode==1?0:1);
        if(PC->WasInputKeyJustPressed(EKeys::U)) SetWardrobe(WearMode==2?0:2);
        if(PC->WasInputKeyJustPressed(EKeys::D)) SetWardrobe(WearMode==3?0:3);
        if(PC->WasInputKeyJustPressed(EKeys::C)) SetWardrobe(WearMode==4?0:4);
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
        if(PC->WasInputKeyJustPressed(EKeys::G)) SetView(5);
        if(PC->WasInputKeyJustPressed(EKeys::H)) Bangs(!bBangsOff);
        if(PC->WasInputKeyJustPressed(EKeys::I) && Hero.IsValid()) {bEyeOff=!bEyeOff;Hero->SetCustomPrimitiveDataFloat(27,bEyeOff?1.f:0.f);}
        if(PC->WasInputKeyJustPressed(EKeys::Seven)) SetView(3);
        if(PC->WasInputKeyJustPressed(EKeys::Eight)) SetView(2);
        if(PC->WasInputKeyJustPressed(EKeys::Nine)) SetView(4);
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
            if(PC->WasInputKeyJustPressed(EKeys::R)) {SetView(0);ShadowMode(0);SetWardrobe(0);SetAO(4);bPlainSkin=false;Hero->SetCustomPrimitiveDataFloat(4,0.f);Veil(false);bPlain=false;Hero->SetCustomPrimitiveDataFloat(29,0.f);Bangs(false);Expression(0,0);bEyeOff=false;Hero->SetCustomPrimitiveDataFloat(27,0);Shade(false);bNoSDF=false;if(Hero.IsValid()) Hero->SetCustomPrimitiveDataFloat(25,0.f);}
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
            Samples+=FString::Printf(TEXT("%d,%d,%s,%.5f,%.5f,%d,%d\n"),Phase,Frame,WearMode==1?TEXT("Old"):TEXT("New"),Ms,1000.0*DT,GNumDrawCallsRHI[0],GNumPrimitivesDrawnRHI[0]);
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
            if(++Phase>=(bQuick?27:static_cast<int32>(UE_ARRAY_COUNT(Stills)))){EndTest();return;}
            SetupPhase();
        }
    }
}
