#include "AsterVeilComponent.h"
#include "Animation/AnimSequence.h"
struct FVeilRun
{
    TWeakObjectPtr<USkeletalMeshComponent> Sample;
    TWeakObjectPtr<UAsterVeilComponent> Surface;
    FAsterPngQueue Writer;
    bool Film=false,Dry=false,Probe=false,Old=false,SingleShot=false,Pause=false,Auto=false,Pool=false,Check=false;
    int32 Rig=0,Count=0,LastStep=-1,Mode=2,Shots=0;
    bool Rain=false,Before=false;
    double Clock=0.;
    float PoolLevel=93.f;
    FString Folder,Trace;
    static const TCHAR* Plate(int32 ID)
    {
        static const TCHAR* Names[]={TEXT("Noon"),TEXT("Sunset"),TEXT("Side"),TEXT("Back"),TEXT("Neon")};
        return Names[ID];
    }
    static const TCHAR* Label(int32 ID)
    {
        static const TCHAR* Names[]={TEXT("Plain"),TEXT("Single"),TEXT("Double")};
        return Names[ID];
    }
};
void AAsterMode::TickVeil(float Dt)
{
    if(FScreenshotRequest::IsScreenshotRequested())return;
#if WITH_EDITOR
    if(FAssetCompilingManager::Get().GetNumRemainingAssets()>0 && Warm++<2700)return;
#endif
    const TCHAR* Args=FCommandLine::Get();
    auto Fail=[](const TCHAR* What){UE_LOG(LogTemp,Error,TEXT("VEIL_FAILED %s"),What);FPlatformMisc::RequestExitWithStatus(false,7);};
    if(!VeilRun)
    {
        if(!Hero.IsValid() || !Sun.IsValid() || !bCrowdEnabled || !Dome.IsValid()){Fail(TEXT("scene"));return;}
        VeilRun=MakeShared<FVeilRun>();
        auto& T=*VeilRun;
        T.Dry=FParse::Param(Args,TEXT("VeilDry"));T.Film=FParse::Param(Args,TEXT("VeilFilm"));
        T.Check=FParse::Param(Args,TEXT("VeilCheck"));T.Probe=FParse::Param(Args,TEXT("VeilProbe"));
        T.Auto=T.Film||T.Probe||FParse::Param(Args,TEXT("VeilAuto"));
        T.SingleShot=FParse::Value(Args,TEXT("VeilRig="),T.Rig);
        T.Rig=FMath::Clamp(T.Rig,0,4);
        FParse::Value(Args,TEXT("VeilMode="),T.Mode);
        T.Mode=FMath::Clamp(T.Mode,0,2);
        T.Rain=FParse::Param(Args,TEXT("Rain"))||!(T.Film||T.Dry||T.Probe||T.Check);
        T.Before=FParse::Param(Args,TEXT("VeilBefore"));
        T.Old=FParse::Param(Args,TEXT("VeilOld"))||(!T.Rain && !T.Check && (T.Dry||T.Film||T.Probe) && T.Mode!=2);
        if(T.Old)T.Mode=FMath::Min(T.Mode,1);
        FString Model=T.Old?TEXT("VOld"):TEXT("VNew");
        FString Prefix=FString(TEXT("/Game/Veil/"))+Model+TEXT("/")+Model;
        auto* Asset=LoadObject<USkeletalMesh>(nullptr,*(Prefix+TEXT(".")+Model));
        auto* Anim=LoadObject<UAnimSequence>(nullptr,*(Prefix+TEXT("_Anim.")+Model+TEXT("_Anim")));
        USkeletalMesh* Backing=T.Old?nullptr:LoadObject<USkeletalMesh>(nullptr,TEXT("/Game/Veil/VLining/VLining.VLining"));
        if(!Asset || !Anim || (!T.Old && !Backing)){Fail(TEXT("assets"));return;}
        Hero->SetVisibility(false,true);Hero->SetHiddenInGame(true,true);Hero->SetCastShadow(false);
        Hero->SetCollisionEnabled(ECollisionEnabled::NoCollision);
        UnregisterCrowdCharacter(Hero.Get());
        auto* A=GetWorld()->SpawnActor<ASkeletalMeshActor>();
        auto* M=A->GetSkeletalMeshComponent();
        T.Sample=M;
        M->SetMobility(EComponentMobility::Movable);M->SetSkeletalMesh(Asset);
        M->SetCollisionEnabled(ECollisionEnabled::NoCollision);M->SetCastShadow(true);M->SetForcedLOD(1);
        M->VisibilityBasedAnimTickOption=EVisibilityBasedAnimTickOption::AlwaysTickPoseAndRefreshBones;
        M->bEnableUpdateRateOptimizations=false;M->SetBoundsScale(1.25f);
        M->SetAnimationMode(EAnimationMode::AnimationSingleNode);
        M->PlayAnimation(Anim,false);M->SetPlayRate(0.f);M->SetComponentTickEnabled(false);
        if(M->GetBoneIndex(Head)==INDEX_NONE || RegisterCrowdCharacter(M)!=1){Fail(TEXT("head/owner"));return;}
        const FQuat Base=FRotator(0.,-90.,0.).Quaternion();
        AzureRest=Base;
        FTransform Rest=FTransform::Identity;
        auto& Skeleton=Asset->GetRefSkeleton();
        for(int32 J=M->GetBoneIndex(Head);J>=0;J=Skeleton.GetParentIndex(J))Rest=Rest*Skeleton.GetRefBonePose()[J];
        StartHead=(Base*Rest.GetRotation()).GetNormalized();
        auto* V=NewObject<UAsterVeilComponent>(A);
        V->AutoUpdate=false;V->RegisterComponent();T.Surface=V;
        V->SetRainDetail(!T.Before);
        if(!V->AttachShirt(M,TEXT("Tops"),Backing) || !V->SetMode(EVeilMode(T.Mode))){Fail(TEXT("shirt binding"));return;}
        FParse::Value(Args,TEXT("VeilDebug="),V->DebugVeil);
        FParse::Value(Args,TEXT("VeilDryGain="),V->DryTransfer);
        FParse::Value(Args,TEXT("VeilWetGain="),V->WetTransfer);
        FParse::Value(Args,TEXT("VeilLight="),V->ThroughLight);
        FParse::Value(Args,TEXT("VeilDepth="),V->DepthRange);
        FParse::Value(Args,TEXT("VeilAbsorb="),V->AbsorbTint);
        FParse::Value(Args,TEXT("ClothPull="),V->ClothPull);
        FParse::Value(Args,TEXT("TensionFold="),V->TensionFold);
        FParse::Value(Args,TEXT("DropSpark="),V->DropSpark);
        FParse::Value(Args,TEXT("SkinGloss="),V->SkinGloss);
        FParse::Value(Args,TEXT("SkinDrops="),V->SkinDrops);
        FParse::Value(Args,TEXT("SkinDropSpeed="),V->SkinDropSpeed);
        V->EnableUnderCapture=!FParse::Param(Args,TEXT("VeilNoUnder"));
        if(T.Film||T.Dry||T.Probe||T.Check)
        {
            const TCHAR* Class=T.Check?TEXT("Check"):T.Probe?TEXT("Test"):T.Film?(T.Rig==1?TEXT("FilmSunset"):TEXT("Film")):TEXT("Dry");
            T.Folder=FPaths::ConvertRelativePathToFull(FPaths::ProjectSavedDir()/TEXT("Veil")/Class/FVeilRun::Label(T.Mode));
            if(T.Rain)T.Folder=FPaths::ConvertRelativePathToFull(FPaths::ProjectSavedDir()/TEXT("Veil")/TEXT("Rain")/
                (T.Check?TEXT("Check"):T.Probe?TEXT("Probe"):TEXT("Film"))/FVeilRun::Plate(T.Rig)/
                (T.Before?TEXT("Before"):TEXT("After")));
            if(!IFileManager::Get().MakeDirectory(*T.Folder,true)){Fail(TEXT("mkdir"));return;}
            T.Writer.Bind();
            T.Trace=TEXT("frame,time,scene,mode,water_z,immersion,impact,trail,film,captures,uploads,head_x,head_y,head_z,sun,night\n");
            if(T.Rain){T.Trace.RemoveFromEnd(TEXT("\n"));T.Trace+=TEXT(",tip_u,tip_v,tip_strength,cheek,angle,radius\n");}
        }
        UE_LOG(LogTemp,Display,TEXT("VEIL_START asset=%s head=%s duration=%.3f mode=%d old=%d"),*Model,*Rest.GetTranslation().ToString(),Anim->GetPlayLength(),T.Mode,int(T.Old));
    }
    auto& T=*VeilRun;
    auto* Mesh=T.Sample.Get();auto* V=T.Surface.Get();
    if(!Mesh || !V || T.Writer.Error || !T.Writer.Expected.IsEmpty()){Fail(TEXT("mesh or writer"));return;}
    auto* PC=GetWorld()->GetFirstPlayerController();
    const bool Live=!(T.Film||T.Dry||T.Probe||T.Check);
    if(Live)
    {
        auto Key=[&](FKey K){return PC->WasInputKeyJustPressed(K);};
        if(Key(EKeys::One))V->SetMode(EVeilMode::Plain);
        if(Key(EKeys::Two))V->SetMode(EVeilMode::Single);
        if(Key(EKeys::Three))V->SetMode(EVeilMode::DoubleLayer);
        if(Key(EKeys::Y))V->SetRainDetail(!V->RainDetail);
        if(Key(EKeys::I))V->SplashSkin(1.f,0.f,0.f);
        if(Key(EKeys::O))V->SplashSkin(0.f,1.f,1.f);
        if(Key(EKeys::P))V->ClothPull=V->ClothPull>.1f?0.f:.88f;
        int32 Step=int(Key(EKeys::Right))-int(Key(EKeys::Left));
        if(Step){T.Rig=(T.Rig+Step+5)%5;T.Count=0;}
        if(Key(EKeys::SpaceBar))T.Pause=!T.Pause;
        if(Key(EKeys::Q))V->SplashUV({.804,.155},6.1f,1.f,18.f,10.f);
        if(Key(EKeys::E))V->SplashUV({.196,.155},5.6f,1.f,17.f,12.f);
        if(Key(EKeys::F))V->SplashUV({.562,.474},5.2f,.95f,19.f,10.f);
        if(Key(EKeys::W))T.Pool=!T.Pool;
        if(Key(EKeys::LeftMouseButton)){
            FVector From,Dir,Hit;
            if(PC->DeprojectMousePositionToWorld(From,Dir) && V->PickShirt(From,Dir,Hit))
                V->SplashAt(Hit,5.3f,1.f,19.f,11.f);
        }
        if(Key(EKeys::Up))T.PoolLevel=FMath::Min(131.f,T.PoolLevel+3.f);
        if(Key(EKeys::Down))T.PoolLevel=FMath::Max(76.f,T.PoolLevel-3.f);
        if(Key(EKeys::R)){V->ClearWater();V->WaterSpeed=1.f;T.Pool=false;T.Clock=0.;T.LastStep=-1;T.Auto=false;}
        if(Key(EKeys::A)){V->ClearWater();T.Pool=false;T.Clock=0.;T.LastStep=-1;T.Auto=true;}
        if(Key(EKeys::D))V->DebugVeil=FMath::Fmod(V->DebugVeil+1.f,3.f);
        if(Key(EKeys::G))V->EnableUnderCapture=!V->EnableUnderCapture;
        if(Key(EKeys::Z))V->LeftSleeve=V->LeftSleeve<.5f?1.f:0.f;
        if(Key(EKeys::X))V->RightSleeve=V->RightSleeve<.5f?1.f:0.f;
        if(Key(EKeys::C))V->Front=V->Front<.5f?1.f:0.f;
        if(Key(EKeys::V))V->Back=V->Back<.5f?1.f:0.f;
        if(Key(EKeys::B))V->Collar=V->Collar<.5f?1.f:0.f;
        if(Key(EKeys::H))V->Wetness=V->Wetness<.5f?1.f:0.f;
        if(Key(EKeys::U)){
            bool On=V->Front<.5f;
            V->Front=On?.88f:0.f;V->Back=On?.82f:0.f;
            V->LeftSleeve=On?.90f:0.f;V->RightSleeve=On?.90f:0.f;
            if(On)V->SplashSkin(.85f,.85f,.85f);
        }
    }
    if(T.Count==0)
    {
        if(Live){PC->SetShowMouseCursor(true);PC->SetInputMode(FInputModeGameAndUI().SetHideCursorDuringCapture(false));}
        bChromaStudio=true;bLegacy=false;SilkMode=2;SilkRecipe=0;Orbit=0;Elev=0;
        SetInk(0);SetAO(4);ShadowMode(0);
        const int32 ViewIDs[]={5,4,5,5,7};
        SilkView(ViewIDs[T.Rig]);
        if(T.Rig!=4)Stage+=FVector(61.,-155.,0.);
        Hero->SetVisibility(false,true);Hero->SetHiddenInGame(true,true);Hero->SetCastShadow(false);
        Hero->SetCollisionEnabled(ECollisionEnabled::NoCollision);
        if(T.Rig==4)
        {
            Stage+=FVector(0.,-98.,0.);
            for(int32 K=0;K<3;++K)if(Practicals.IsValidIndex(K)&&Practicals[K].IsValid())
            {
                auto* Item=Practicals[K].Get();
                Item->GetOwner()->SetActorLocation(Stage+(K==0?FVector(52.,-139.,154.):FVector(61.,153.,161.)));
                Item->SetLightColor(K==0?FLinearColor(1.f,.063f,.26f):FLinearColor(.052f,.58f,1.f));
                Item->SetIntensity(K==0?139.f:K==1?151.f:0.f);
                Item->SetVisibility(K!=2);
            }
        }
        RefreshMeter();ResetCrowd();
    }
    auto Finish=[&]()
    {
        if(!T.Writer.Drain()|| T.Writer.Written!=T.Shots){Fail(TEXT("write count"));return;}
        if(!FFileHelper::SaveStringToFile(T.Trace,*(T.Folder/TEXT("track.csv")),FFileHelper::EEncodingOptions::ForceUTF8WithoutBOM))
        {Fail(TEXT("track"));return;}
        UE_LOG(LogTemp,Display,TEXT("VEIL_DONE images=%d captures=%d uploads=%d"),T.Writer.Written,V->Captures,V->Uploads);
        FPlatformMisc::RequestExit(false);
    };
    if(!Live && (T.Dry?(T.SingleShot?T.Shots>=1:T.Shots>=5):(T.Film?T.Shots>=(T.Rain?240:360):(T.Check?T.Shots>=9:T.Shots>=8))))
    {Finish();return;}
    const int32 Pre=T.Dry?114:128;
    const int32 N=T.Count-Pre;
    const int32 Step=Live?int32(T.Clock*30.):FMath::Max(0,N/2);
    const double Seconds=Live?T.Clock:double(FMath::Max(0,N))/60.;
    const float Delta=Live?(T.Pause?0.f:FMath::Min(Dt,.065f)):1.f/60.f;
    const double Angle[]={-7.,9.,44.,164.,-14.};
    const float YawOffset=(T.Dry||T.Check)?0.f:float(7.*FMath::Sin(Seconds*.56));
    double Turn=Angle[T.Rig]+YawOffset;
    float Radius=216.f,Pitch=-1.8f;
    FVector Center(0.,0.,111.4);
    if(T.Rain && !T.Check){
        const double A=Seconds*.78539816339;
        const double Swing=FMath::Sin(A);
        if(T.Rig==0){Turn=-4.+10.*Swing;}
        if(T.Rig==1){
            Turn=14.+12.*Swing;Radius=168.f;Pitch=-1.8f;
            Center=FVector(0.,7.*FMath::Max(0.,Swing),118.5-.6*Swing);
        }
        if(T.Rig==2){
            Turn=-47.+12.*Swing;Radius=218.f;Pitch=-4.8f;
            Center=FVector(0.,-7.,111.8+1.*Swing);
        }
        if(T.Rig==3){Turn=149.+13.*Swing;Radius=213.f;}
        if(T.Rig==4){Turn=-24.+14.*Swing;Radius=220.f;Center=FVector(0.,0.,111.);}
    }
    Aim(Center,float(Turn),Pitch,Radius,43.5f,true);
    auto* Cam=CastChecked<ACameraActor>(PC->GetViewTarget())->GetCameraComponent();
    Cam->bConstrainAspectRatio=false;
    Cam->PostProcessSettings.DepthOfFieldFocalDistance=Radius-4.f;
    Cam->PostProcessSettings.DepthOfFieldFstop=8.f;
    Mesh->GetOwner()->SetActorLocationAndRotation(Stage,FRotator(0.,-90.,0.));
    const float AnimTime=(T.Dry||T.Check)?.06f:float(FMath::Fmod(Seconds,6.));
    Mesh->SetPosition(AnimTime,false);Mesh->TickAnimation(0.f,false);Mesh->RefreshBoneTransforms();
    MeterHero(Delta>0.f?Delta:1.f/60.f);
    bool NewStep=Step!=T.LastStep;
    if(NewStep && T.Auto && T.Rain)
    {
        auto Cross=[&](int32 I){return T.LastStep<I && Step>=I;};
        if(Cross(36)){
            V->SplashUV({.445,.365},9.5f,1.f,22.f,10.f);
            V->SplashUV({.772,.158},8.0f,1.f,24.f,9.5f);
            V->SplashSkin(.90f,.75f,.95f);
        }
        if(Cross(52)){
            V->SplashUV({.560,.365},9.5f,1.f,22.f,10.f);
            V->SplashUV({.193,.145},8.0f,1.f,20.f,9.8f);
        }
        if(Cross(72)){
            V->SplashUV({.470,.435},9.5f,.95f,18.f,9.f);
            V->SplashUV({.260,.380},10.0f,1.f,20.f,9.f);
            V->SplashUV({.740,.380},10.0f,1.f,20.f,9.f);
            V->SplashSkin(.80f,.95f,.80f);
        }
        if(Cross(95)){
            V->SplashUV({.814,.159},6.5f,.95f,16.f,8.8f);
            V->SplashUV({.252,.157},7.0f,1.f,22.f,11.5f);
            V->SplashUV({.540,.390},8.5f,.95f,18.f,9.2f);
        }
        float RainSoak=0.f;
        if(Step>=35 && Step<190)RainSoak=.72f*FMath::SmoothStep(35.,78.,double(Step));
        else if(Step>=190)RainSoak=.72f*(1.-FMath::SmoothStep(190.,232.,double(Step)));
        V->Front=RainSoak;V->Back=RainSoak*.94f;
        V->LeftSleeve=RainSoak*.90f;V->RightSleeve=RainSoak*.90f;
        T.Pool=Step>=115 && Step<188;
        T.PoolLevel=float(77.+22.0*FMath::SmoothStep(115.,152.,double(Step))*(1.-FMath::SmoothStep(168.,188.,double(Step))));
        V->WaterSpeed=Step>=190?5.3f:1.f;
    }
    else if(NewStep && T.Auto)
    {
        if(T.LastStep<60 && Step>=60)V->SplashUV(FVector2D(.804,.155),6.85f,1.f,19.f,10.f);
        if(T.LastStep<150 && Step>=150)V->SplashUV(FVector2D(.196,.155),6.12f,.97f,17.f,12.f);
        T.Pool=Step>=210 && Step<300;
        T.PoolLevel=float(77.+21.*FMath::SmoothStep(210.,263.,double(Step))*(1.-FMath::SmoothStep(269.,300.,double(Step))));
        V->WaterSpeed=Step>=300?4.6f:1.f;
    }
    if(T.Check && NewStep)
    {
        if(Step==0)V->DebugVeil=2.f;
        if(Step==16)V->EnableUnderCapture=false;
        if(Step==32){V->EnableUnderCapture=true;V->DebugVeil=0.f;V->SetMode(EVeilMode::Single);}
        if(Step==48){V->LeftSleeve=1.f;V->DebugVeil=1.f;}
        if(Step==64){V->LeftSleeve=0.f;V->DebugVeil=0.f;V->SetMode(EVeilMode::DoubleLayer);V->SplashUV({.804,.155});}
        if(Step==80)V->SetMode(EVeilMode::Plain);
        if(Step==112){V->SetMode(EVeilMode::DoubleLayer);V->ClearWater();}
        if(Step==128){
            FVector Hit;
            const FVector Origin=Cam->GetComponentLocation();
            if(V->PickShirt(Origin,Stage+FVector(9.,-11.,100.)-Origin,Hit))
            {
                V->SplashAt(Hit,5.f,1.f,19.f,18.f);
                UE_LOG(LogTemp,Display,TEXT("VEIL_WORLD_HIT %s"),*(Hit-Stage).ToString());
            }
            else Fail(TEXT("World hit did not reach shirt"));
        }
    }
    T.LastStep=Step;
    V->WaterPlane(T.Pool,float(Stage.Z)+T.PoolLevel);
    V->UpdateVeil(Delta,Cam,Receivers[0].Light.PartSun.X);
    if(Live)
    {
        if(!T.Pause)T.Clock+=Delta;
        if(T.Auto && T.Clock>=(T.Rain?8.:12.)){T.Clock=0.;V->ClearWater();T.LastStep=-1;}
        ++T.Count;return;
    }
    static constexpr int32 SampleIndices[]={0,62,97,141,165,235,270,359};
    static constexpr int32 Tests[]={11,27,43,59,75,91,107,123,165};
    static constexpr int32 RainSamples[]={0,48,82,108,156,180,212,239};
    bool Snap=T.Dry?T.Count==Pre:(N>=0 && N%2==0 && (T.Film||(T.Check?Step==Tests[T.Shots]:Step==(T.Rain?RainSamples[T.Shots]:SampleIndices[T.Shots]))));
    if(Snap)
    {
        const auto Wet=V->ReadWetStats();
        const auto HP=Mesh->GetSocketLocation(Head)-Stage;
        const auto& S=Receivers[0].Light;
        T.Trace+=FString::Printf(TEXT("%d,%.5f,%s,%d,%.2f,%.3f,%.3f,%.3f,%.3f,%d,%d,%.4f,%.4f,%.4f,%.5f,%.5f\n"),
          Step,Seconds,FVeilRun::Plate(T.Rig),int(V->Mode),T.Pool?T.PoolLevel:0.f,Wet.X,Wet.Y,Wet.Z,Wet.W,V->Captures,V->Uploads,HP.X,HP.Y,HP.Z,S.PartSun.X,S.Current);
        if(T.Rain){
            auto UV=V->PreviewTip();T.Trace.RemoveFromEnd(TEXT("\n"));
            T.Trace+=FString::Printf(TEXT(",%.6f,%.6f,%.4f,%.4f,%.3f,%.3f\n"),UV.R,UV.G,UV.B,V->PreviewFace(),Turn,Radius);
        }
        if(T.Dry||T.Check||T.Probe||Step%60==0)
        {
            const FString Signal=(T.Dry||T.Check||Step==0)?V->ProbeLayer():TEXT("running");
            UE_LOG(LogTemp,Display,TEXT("VEIL_FRAME rig=%s n=%d mode=%d pos=%s sun=%.2f wet=%.1f/%.1f/%.1f/%.1f RT=%s"),FVeilRun::Plate(T.Rig),Step,int(V->Mode),*HP.ToString(),S.PartSun.X,Wet.X,Wet.Y,Wet.Z,Wet.W,*Signal);
        }
        FString Path=T.Folder/(T.Dry?FString(FVeilRun::Plate(T.Rig))+TEXT(".png"):FString::Printf(TEXT("%04d.png"),Step));
        T.Writer.Expected=Path;
        FScreenshotRequest::RequestScreenshot(Path,false,false);
        ++T.Shots;
        if(T.Dry && T.Shots<5 && !T.SingleShot){++T.Rig;T.Count=0;return;}
    }
    ++T.Count;
}
