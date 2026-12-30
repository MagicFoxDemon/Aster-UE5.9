// Independent, transient Terrace fixtures. Use -AzureAudit -UseFixedTimeStep
// -FPS=60 with either no extra option, -AzureMotion, or -AzureLive.
void AAsterMode::AuditAzure(float Dt)
{
    if(FScreenshotRequest::IsScreenshotRequested())return;
#if WITH_EDITOR
    if(FAssetCompilingManager::Get().GetNumRemainingAssets()>0 && Warm++<3200)return;
#endif
    const bool Live=FParse::Param(FCommandLine::Get(),TEXT("AzureLive"));
    const bool Motion=!Live && FParse::Param(FCommandLine::Get(),TEXT("AzureMotion"));
    const TCHAR* Track=bAzureEnabled?TEXT("After"):TEXT("Before");
    const bool Regression=FParse::Param(FCommandLine::Get(),TEXT("CrowdRegression"));
    const FString Folder=Regression?FPaths::ProjectSavedDir()/TEXT("Crowd/Single")/(bCrowdEnabled?TEXT("Indexed"):TEXT("Legacy"))
                                   :FPaths::ProjectSavedDir()/TEXT("Azure")/Track;
    const FString Out=FPaths::ConvertRelativePathToFull(Folder/(Motion?TEXT("Motion"):TEXT("Frames")));
    enum { NeonA,NightA,NeonLeftA,NeonRightA,NeonProfileA,NeonWideA,NeonReverseA,
           MoonLeftA,MoonRightA,MoonHighA,MoonWideA,MoonShadeA,NoonA,CanopyA,HaloA,BlackA,CountA };
    struct FAzureShot {const TCHAR* Name;int32 Rig;float Yaw,Pitch,Height,Radius,Fov;};
    static constexpr FAzureShot Shots[]={
        {TEXT("Neon"),7,0,0,0,0,0}, {TEXT("Night"),4,-12,-2,137,132,40},
        {TEXT("NeonLeft"),7,-39,1,138,115,40}, {TEXT("NeonRight"),7,36,-3,138,115,40},
        {TEXT("NeonProfile"),7,62,0,139,119,39}, {TEXT("NeonWide"),7,8,-2,111,237,46},
        {TEXT("NeonReverse"),7,-17,-3,135,125,39},
        {TEXT("MoonLeft"),4,-41,1,138,117,40}, {TEXT("MoonRight"),4,40,-2,138,117,40},
        {TEXT("MoonHigh"),4,23,-17,139,117,41}, {TEXT("MoonWide"),4,-11,-2,111,237,46},
        {TEXT("MoonShade"),4,-12,-2,137,132,40},
        {TEXT("Noon"),5,0,0,0,0,0}, {TEXT("Canopy"),0,0,0,0,0,0},
        {TEXT("Halo"),4,0,0,0,0,0}, {TEXT("Black"),12,0,0,0,0,0}
    };
    static_assert(UE_ARRAY_COUNT(Shots)==CountA);
    auto Fail=[](const TCHAR* Why)
    {
        UE_LOG(LogTemp,Error,TEXT("AZURE_FAILED %s"),Why);
        FPlatformMisc::RequestExitWithStatus(false,8);
    };
    if(!Frame && !Phase)
    {
        if(!bNightAvailable || !Hero.IsValid() || !Sun.IsValid() || !Dome.IsValid() ||
           !Posing.IsValid() || Posing->TurnIds[1]==INDEX_NONE || !InkVolume.IsValid() ||
           InkVolume->Settings.WeightedBlendables.Array.Num()!=1 || Practicals.Num()<5 ||
           !Practicals[1].IsValid() || !Practicals[2].IsValid())
        {Fail(TEXT("Run the standard Terrace game with -AzureAudit and no other studies"));return;}
        if(!Live && !IFileManager::Get().MakeDirectory(*Out,true)){Fail(TEXT("Output directory"));return;}
        Samples=TEXT("shot,sample,gpu,draws,tris,weight,beam,sky,lamp,readback,mix,key,fill,lx,ly,lz,yaw,pitch,roll,axis_x,axis_y,axis_z,cx,cy,cz,cam_yaw,cam_pitch,fov,ev,lamp1,lamp2,neon,moon\n");
    }
    // Drive real light components independently of the paired camera study.
    // The blue-violet sample used to be counted in both energy pools.
    if(!Live && FParse::Param(FCommandLine::Get(),TEXT("AzureChecks")))
    {
        static const FLinearColor Singles[]={
            FLinearColor(.54f,.018f,1.f), FLinearColor(1.f,.52f,.31f),
            FLinearColor(.10f,.54f,1.f), FLinearColor(1.f,.03f,.26f)
        };
        constexpr int32 SingleCount=UE_ARRAY_COUNT(Singles);
        if(!Frame)
        {
            bChromaStudio=true;bLegacy=false;SilkMode=2;SilkRecipe=0;SetInk(0);
            SilkView(7);
            if(Phase<SingleCount)
            {
                Practicals[2]->SetIntensity(0.f);
                Practicals[1]->SetLightColor(Singles[Phase]);
                Practicals[1]->SetIntensity(190.f);
            }
        }
        MeterHero(1.f/60.f);
        if(++Frame>=100)
        {
            const bool Pair=Phase==SingleCount;
            UE_LOG(LogTemp,Display,TEXT("AZURE_CHECK %d key=%.3f mix=%.3f neon=%.4f moon=%.4f"),Phase,
                Reading.LocalPower,Reading.LocalMix,Reading.NeonShare,Reading.MoonShare);
            if(Reading.LocalMix<.8f || Reading.MoonShare>.001f || FMath::Abs(Reading.NeonShare-float(Pair))>.001f)
            {Fail(TEXT("Unexpected light class"));return;}
            if(Pair)
            {
                UE_LOG(LogTemp,Display,TEXT("AZURE_CHECKS_OK"));
                FPlatformMisc::RequestExit(false);return;
            }
            Frame=0;++Phase;
        }
        return;
    }
    if(Live)
    {
        auto* PC=GetWorld()->GetFirstPlayerController();
        auto Tap=[&](FKey Key){return PC->WasInputKeyJustPressed(Key);};
        const int32 Step=int(Tap(EKeys::Right))-int(Tap(EKeys::Left));
        if(Step || Tap(EKeys::R))
        {
            LampChoice=Step?(LampChoice+Step+CountA)%CountA:0;
            LampTime=0.f;bLampCycle=false;Frame=0;
        }
        if(Tap(EKeys::J))bAzureEnabled=!bAzureEnabled;
        if(Tap(EKeys::SpaceBar))bLampCycle=!bLampCycle;
    }
    if(!Live && Phase>=(Motion?2:CountA))
    {
        if(!FFileHelper::SaveStringToFile(Samples,*(Out/TEXT("perf.csv")),FFileHelper::EEncodingOptions::ForceUTF8WithoutBOM))
        {Fail(TEXT("perf.csv"));return;}
        UE_LOG(LogTemp,Display,TEXT("AZURE_FINISHED %s frames=%d"),Track,Motion?90:int32(CountA));
        FPlatformMisc::RequestExit(false);return;
    }
    const int32 Index=Live?LampChoice:Phase;
    const FAzureShot& Shot=Shots[Index];
    const int32 Ready=(Motion || Index==BlackA || Index==NeonA || Index==HaloA)?215:170;
    if(!Frame)
    {
        bChromaStudio=true;bLegacy=false;
        SilkMode=2;SilkRecipe=0;Orbit=0.f;Elev=0.f;SetInk(0);
        SilkView(Shot.Rig); // Also destroys any old Filter13 shadow flag.
        if(Index==NightA || (Index>=MoonLeftA && Index<=MoonShadeA))SetView(5);
        if(Shot.Radius>0.f && Index!=NeonReverseA)Aim(FVector(2.,0.,Shot.Height),Shot.Yaw,Shot.Pitch,Shot.Radius,Shot.Fov,Shot.Height>120.f);
        if(Index==NeonReverseA)
        {
            // Same location, colour and optics as Neon, but the fuchsia lamp wins.
            Practicals[1]->SetIntensity(24.f);
            Practicals[2]->SetIntensity(145.f);
        }
        if(Index==MoonShadeA)
        {
            // An opaque header shades the upper head. Keep the harbour and
            // practicals visible. It affects both virtual shadows and traces.
            auto* Cube=LoadObject<UStaticMesh>(nullptr,TEXT("/Engine/BasicShapes/Cube.Cube"));
            if(!Cube){Fail(TEXT("Moon flag geometry"));return;}
            auto* Flag=GetWorld()->SpawnActor<AStaticMeshActor>();
            Filter13=Flag;
            auto* M=Flag->GetStaticMeshComponent();
            M->SetMobility(EComponentMobility::Movable);M->SetStaticMesh(Cube);
            M->SetCollisionEnabled(ECollisionEnabled::QueryOnly);
            M->SetCollisionResponseToAllChannels(ECR_Block);
            M->SetCastShadow(true);M->SetCastHiddenShadow(true);M->SetHiddenInGame(true);
            const FVector ToMoon=-Sun->GetActorForwardVector();
            const FRotator Facing=ToMoon.Rotation();
            const FVector Up=Facing.RotateVector(FVector::UpVector);
            Flag->SetActorLocationAndRotation(Stage+FVector(2.,0.,142.)+ToMoon*88.+Up*55.,Facing);
            Flag->SetActorScale3D(FVector(.045,1.12,1.10));
        }
    }
    // EyePose writes the animation proxy for the next skeletal update.
    // Motion covers two 45-frame fixed-camera takes with zero endpoint speed.
    const int32 Offset=Frame-Ready;
    float Turn=0.f;
    if(Motion)
    {
        const float U=FMath::Clamp(float(Offset+1)/88.f,0.f,1.f);
        Turn=(Index==NeonA?-32.f:32.f)*FMath::Cos(PI*U);
    }
    if(Live)
    {
        if(bLampCycle)LampTime+=Dt;
        Turn=32.f*FMath::Sin(LampTime*1.48f);
    }
    EyePose(Turn,0.f);
    MeterHero(Live?Dt:1.f/60.f);
    if(Live){Frame=1;return;}
    const bool Capture=Motion?(Offset>=0 && Offset<=88 && Offset%2==0):Offset==0;
    const int32 Sample=Motion?45*Phase+Offset/2:Offset+60;
    if(Motion?Capture:(Offset>=-60 && Offset<0))
    {
        const auto* Cam=CastChecked<ACameraActor>(GetWorld()->GetFirstPlayerController()->GetViewTarget());
        const auto* C=Cam->GetCameraComponent();
        const FVector P=Cam->GetActorLocation();
        const FRotator ViewAngles=Cam->GetActorRotation();
        const FQuat Q=(Hero->GetSocketQuaternion(Head)*StartHead.Inverse()).GetNormalized();
        const FRotator Angles=Q.Rotator();
        const FVector Axis=Q.RotateVector(FVector::ForwardVector);
        Samples+=FString::Printf(TEXT("%s,%d,%.6f,%d,%d,%.6f,%.6f,%.6f,%.6f,%.6f,%.6f,%.6f,%.6f,%.6f,%.6f,%.6f,%.5f,%.5f,%.5f,%.7f,%.7f,%.7f,%.4f,%.4f,%.4f,%.4f,%.4f,%.3f,%.4f,%.4f,%.4f,%.5f,%.5f\n"),
            Shot.Name,Sample,FPlatformTime::ToMilliseconds(RHIGetGPUFrameCycles()),GNumDrawCallsRHI[0],GNumPrimitivesDrawnRHI[0],
            Reading.Current,Reading.Beam,Reading.Sky,Reading.Lamp,Reading.GPU,Reading.LocalMix,Reading.LocalPower,Reading.FillPower,
            Reading.LocalDir.X,Reading.LocalDir.Y,Reading.LocalDir.Z,Angles.Yaw,Angles.Pitch,Angles.Roll,Axis.X,Axis.Y,Axis.Z,
            P.X,P.Y,P.Z,ViewAngles.Yaw,ViewAngles.Pitch,C->FieldOfView,C->PostProcessSettings.AutoExposureBias,
            Practicals[1]->Intensity,Practicals[2]->Intensity,Reading.NeonShare,Reading.MoonShare);
    }
    if(Offset==0)UE_LOG(LogTemp,Display,TEXT("AZURE_RIG %s %s mix=%.4f lamp=%.4f key=%.4f fill=%.4f beam=%.4f"),
        Shot.Name,Track,Reading.LocalMix,Reading.Lamp,Reading.LocalPower,Reading.FillPower,Reading.Beam);
    if(Capture)
    {
        const FString Name=Motion?FString::Printf(TEXT("%03d.png"),Sample):FString(Shot.Name)+TEXT(".png");
        FScreenshotRequest::RequestScreenshot(Out/Name,false,false);
    }
    if(Offset>=(Motion?92:4)){++Phase;Frame=0;return;}
    ++Frame;
}
