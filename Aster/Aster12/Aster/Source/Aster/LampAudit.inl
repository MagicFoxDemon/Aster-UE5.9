// Terrace -game -LampLab -UseFixedTimeStep -FPS=60
// Add -LampMotion for 90 samples at 30 fps. Neither branch modifies level assets.
void AAsterMode::AuditLamps(float Dt)
{
    if(FScreenshotRequest::IsScreenshotRequested())return;
#if WITH_EDITOR
    if(FAssetCompilingManager::Get().GetNumRemainingAssets()>0 && Warm++<3000)return;
#endif
    static const bool Live=FParse::Param(FCommandLine::Get(),TEXT("LampLive"));
    static const bool Motion=FParse::Param(FCommandLine::Get(),TEXT("LampMotion"));
    const TCHAR* Track=Motion?TEXT("Motion"):TEXT("Frames");
    const FString Out=FPaths::ConvertRelativePathToFull(FPaths::ProjectSavedDir()/TEXT("LampLab")/(bLocalKey?TEXT("After"):TEXT("Before"))/Track);
    enum { HaloL,NoonL,NeonL,CanopyL,WindowL,NightL,DualL,WideL,ScreenL,TorchL,BlackL,SealedL,IndoorL,NumL };
    struct FStageL {const TCHAR* Name; int32 SilkRig; int32 Settle;};
    static constexpr FStageL Stages[]={
        {TEXT("Halo"),4,210},{TEXT("Noon"),5,170},{TEXT("Neon"),7,170},{TEXT("Canopy"),0,170},
        {TEXT("Window"),6,170},{TEXT("Night"),4,170},{TEXT("Dual"),6,170},{TEXT("Wide"),6,170},
        {TEXT("Screen"),6,170},{TEXT("Torch"),13,215},{TEXT("Black"),12,215},
        {TEXT("SealedNoon"),12,215},{TEXT("IndoorLamp"),12,215}
    };
    static_assert(UE_ARRAY_COUNT(Stages)==NumL);
    auto Fail=[](const TCHAR* Reason)
    {
        UE_LOG(LogTemp,Error,TEXT("LAMP_FAILED %s"),Reason);
        FPlatformMisc::RequestExitWithStatus(false,8);
    };
    if(!Phase && !Frame)
    {
        if(!bNightAvailable || !Hero.IsValid() || !Sun.IsValid() || !Dome.IsValid()
            || !InkVolume.IsValid() || InkVolume->Settings.WeightedBlendables.Array.Num()!=1 || Practicals.Num()<5)
        {Fail(TEXT("Run the ordinary Terrace portrait with -LampLab and no other study switches"));return;}
        for(const auto& Entry:Practicals)if(!Entry.IsValid()){Fail(TEXT("Missing practical"));return;}
        if(!Live && !IFileManager::Get().MakeDirectory(*Out,true)){Fail(TEXT("Capture directory"));return;}
        Samples=TEXT("shot,sample,gpu,draws,tris,weight,beam,sky,lamp,readback,warm_lm,cool_lm,mix,key,fill,lx,ly,lz\n");
    }
    if(Live)
    {
        auto* PC=GetWorld()->GetFirstPlayerController();
        auto Tap=[&](FKey Key){return PC->WasInputKeyJustPressed(Key);};
        const int32 Step=int(Tap(EKeys::Right)||Tap(EKeys::SpaceBar))-int(Tap(EKeys::Left)||Tap(EKeys::BackSpace));
        if(Step || Tap(EKeys::R))
        {
            LampChoice=Step?(LampChoice+Step+NumL)%NumL:0;
            bLampCycle=false;LampTime=0.f;Frame=0;
        }
        if(Tap(EKeys::J))bLocalKey=!bLocalKey;
        if(Tap(EKeys::H)){LampChoice=1;bLampCycle=!bLampCycle;LampTime=0.f;Frame=0;}
    }
    if(!Live && Phase>=(Motion?1:NumL))
    {
        if(!FFileHelper::SaveStringToFile(Samples,*(Out/TEXT("perf.csv")),FFileHelper::EEncodingOptions::ForceUTF8WithoutBOM))
        {Fail(TEXT("perf.csv"));return;}
        UE_LOG(LogTemp,Display,TEXT("LAMP_FINISHED %s %d"),Track,Motion?90:NumL);
        FPlatformMisc::RequestExit(false);
        return;
    }
    static constexpr int32 Order[]={IndoorL,DualL,NeonL,ScreenL,TorchL,WideL,NightL,WindowL,NoonL,CanopyL,HaloL,BlackL,SealedL};
    const int32 Index=Live?Order[LampChoice]:Motion?int(DualL):Phase;
    const auto& Shot=Stages[Index];
    const int32 Ready=Motion?210:Shot.Settle;
    const TCHAR* Label=Motion?TEXT("Handoff"):Shot.Name;
    auto Point=[&](int32 Slot,FVector Offset,FLinearColor Colour,float Flux)
    {
        auto* Lamp=Practicals[Slot].Get();
        Lamp->GetOwner()->SetActorLocation(Stage+Offset);
        Lamp->SetLightColor(Colour);
        Lamp->SetIntensity(Flux);
        Lamp->SetVisibility(true);
    };
    if(!Frame)
    {
        if(Live)
        {
            for(auto& Wall:LampWalls)if(Wall.IsValid())Wall->Destroy();
            LampWalls.Reset();
        }
        bChromaStudio=true;bLegacy=false;
        SilkMode=2;SilkRecipe=0;Orbit=0;Elev=0;
        SetInk(0);
        if(Live)Practicals[0]->SetAttenuationRadius(463.f);
        SilkView(Shot.SilkRig);
        if(Index==NightL)
        {
            SetView(5);
            Aim(FVector(2.,0.,137.),-12.f,-2.f,132.f,40.f,true);
        }
        if(Index==DualL || Index==WideL || Index==ScreenL)
        {
            // Use the night clock in the window set. Its daylight portrait preset forces a noon-strength key.
            Preset=0;SetMoment(5);Version(false);
            // SetView has disabled unused practicals. Replace its warm window lamp.
            if(Index==ScreenL)
            {
                Point(0,FVector(-48.,86.,163.),FLinearColor(1.f,.316f,.133f),13.f);
                Point(1,FVector(52.,-23.,115.),FLinearColor(.148f,.525f,1.f),24.f);
                Aim(FVector(2.,0.,137.),-8.f,2.f,118.f,39.f,true);
            }
            else
            {
                Point(0,FVector(46.,-70.,163.),FLinearColor(1.f,.451f,.194f),61.f);
                Point(1,FVector(22.,77.,140.),FLinearColor(.115f,.443f,1.f),38.f);
                if(Index==WideL)Aim(FVector(1.,0.,112.),-9.f,-1.f,230.f,47.f,false);
                else Aim(FVector(2.,0.,136.),4.f,-2.f,125.f,40.f,true);
            }
        }
        if(Index==SealedL || Index==IndoorL)
        {
            // Reproduce the exact six-wall Noon + IndoorLamp fixtures from Audit15.
            SetMoment(2);
            auto* Solar=Sun->FindComponentByClass<UDirectionalLightComponent>();
            Solar->SetVisibility(true);Solar->SetIntensity(5.25f);
            Sun->SetActorRotation(FRotator(-61.,12.,0.));
            Dome->SetIntensity(0.f);Dome->SetVisibility(false);
            if(Index==SealedL || Live)
            {
                auto* Cube=LoadObject<UStaticMesh>(nullptr,TEXT("/Engine/BasicShapes/Cube.Cube"));
                auto* Rubber=LoadObject<UMaterialInterface>(nullptr,TEXT("/Game/Coast11/MI_Rubber.MI_Rubber"));
                if(!Cube || !Rubber){Fail(TEXT("Missing sealed-room fixture"));return;}
                auto Wall=[&](FVector Offset,FVector Scale)
                {
                    auto* A=GetWorld()->SpawnActor<AStaticMeshActor>();
                    auto* C=A->GetStaticMeshComponent();
                    C->SetMobility(EComponentMobility::Movable);
                    C->SetStaticMesh(Cube);
                    C->SetCollisionEnabled(ECollisionEnabled::QueryOnly);
                    C->SetCollisionResponseToAllChannels(ECR_Block);
                    C->SetCastShadow(true);
                    C->SetMaterial(0,Rubber);
                    A->SetActorLocation(Stage+Offset);
                    if(Live)LampWalls.Add(A);
                    A->SetActorScale3D(Scale);
                };
                for(double Sign:{1.,-1.})
                {
                    Wall(FVector(Sign*285.,0.,150.),FVector(.48,7.,4.));
                    Wall(FVector(0.,Sign*285.,150.),FVector(7.,.48,4.));
                    Wall(FVector(0.,0.,150.+Sign*182.),FVector(7.,7.,.47));
                }
            }
            if(Index==IndoorL)
            {
                Practicals[0]->SetAttenuationRadius(220.f);
                Point(0,FVector(38.,-46.,153.),FLinearColor(1.f,.52f,.31f),45.f);
            }
        }
    }
    if(Motion || (Live && bLampCycle))
    {
        // Same stationary actor, camera, total flux and light positions throughout.
        // The light ratio crosses twice. The second handoff reverses the first.
        const float T=Live?FMath::Fmod(LampTime/3.f,1.f):FMath::Clamp(float(Frame-Ready)/178.f,0.f,1.f);
        const float Blend=.5f-.5f*FMath::Cos(2.f*PI*T);
        Practicals[0]->SetIntensity(75.f-64.f*Blend);
        Practicals[1]->SetIntensity(11.f+64.f*Blend);
    }
    if(Live)
    {
        MeterHero(Dt);LampTime+=Dt;Frame=1;
        return;
    }
    MeterHero(1.f/60.f);
    const int32 Offset=Frame-Ready;
    const bool Record=Motion?(Offset>=0 && Offset<180 && Offset%2==0):(Offset>=-60 && Offset<0);
    if(Record)
        Samples+=FString::Printf(TEXT("%s,%d,%.6f,%d,%d,%.6f,%.6f,%.6f,%.6f,%.6f,%.6f,%.6f,%.6f,%.6f,%.6f,%.6f,%.6f,%.6f\n"),
            Label,Motion?(Offset/2):(Offset+60),FPlatformTime::ToMilliseconds(RHIGetGPUFrameCycles()),
            GNumDrawCallsRHI[0],GNumPrimitivesDrawnRHI[0],Reading.Current,Reading.Beam,Reading.Sky,
            Reading.Lamp,Reading.GPU,Practicals[0]->Intensity,Practicals[1]->Intensity,Reading.LocalMix,Reading.LocalPower,Reading.FillPower,Reading.LocalDir.X,Reading.LocalDir.Y,Reading.LocalDir.Z);
    if(Offset==0)
    {
        auto* Cam=CastChecked<ACameraActor>(GetWorld()->GetFirstPlayerController()->GetViewTarget());
        auto* C=Cam->GetCameraComponent();
        UE_LOG(LogTemp,Display,TEXT("LAMP_RIG %s pos=%s facing=%s sun=%s fov=%.3f ev=%.4f flags=%u meter=%.4f beam=%.4f lamp=%.4f gpu=%.5f"),
            Label,*Cam->GetActorLocation().ToString(),*Cam->GetActorRotation().ToString(),*Sun->GetActorRotation().ToString(),
            C->FieldOfView,C->PostProcessSettings.AutoExposureBias,uint32(C->PostProcessSettings.UserFlags),
            Reading.Current,Reading.Beam,Reading.Lamp,Reading.GPU);
    }
    if(Motion?Record:Offset==0)
    {
        const FString Filename=Motion?FString::Printf(TEXT("%03d.png"),Offset/2):FString(Label)+TEXT(".png");
        FScreenshotRequest::RequestScreenshot(Out/Filename,false,false);
    }
    if(Offset>=(Motion?182:4)){++Phase;Frame=0;return;}
    ++Frame;
}
