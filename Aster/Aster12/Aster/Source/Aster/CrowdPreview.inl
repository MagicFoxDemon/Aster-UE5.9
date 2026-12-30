// Shared Terrace cameras and lighting, live skeletal actors. The lighting code
// never uses a scene name, assigned row or the path of an actor to select its key.
namespace CrowdStage
{
    constexpr int32 Sizes[]={3,3,3,6,12,2};
    constexpr int32 Load[]={2,6,12,24};
    constexpr int32 Count=UE_ARRAY_COUNT(Sizes);
    constexpr int32 Frames=90;
    static const TCHAR* Names[]={TEXT("Library"),TEXT("Neon"),TEXT("Moon"),TEXT("Cross"),TEXT("Day"),TEXT("Portrait")};
}

void AAsterMode::BeginCrowdPreview()
{
    if(!bCrowdEnabled || !Hero.IsValid() || !Posing.IsValid() || !Sun.IsValid() || !Dome.IsValid() ||
       !SlotMap.Contains(Hero.Get()) || !InkVolume.IsValid() || Practicals.Num()<5)
    {
        UE_LOG(LogTemp,Error,TEXT("Crowd needs Terrace, Laseta, classic SM6 and r.GBufferFormat 1"));
        FPlatformMisc::RequestExitWithStatus(false,9);return;
    }
    bRunFilm=FParse::Param(FCommandLine::Get(),TEXT("CrowdFilm"));
    bRunBench=FParse::Param(FCommandLine::Get(),TEXT("CrowdBench"));
    bRunStills=FParse::Param(FCommandLine::Get(),TEXT("CrowdStills"));
    bCapture=bRunFilm||bRunBench||bRunStills;
    bSingleRig=FParse::Value(FCommandLine::Get(),TEXT("CrowdScene="),Scenario);
    Scenario=FMath::Clamp(Scenario,0,CrowdStage::Count-1);
    PreviewCount=CrowdStage::Sizes[Scenario];
    FParse::Value(FCommandLine::Get(),TEXT("CrowdCount="),PreviewCount);
    const bool VerifySkin=FParse::Param(FCommandLine::Get(),TEXT("BloomVerify"));
    CrowdFolder=FPaths::ConvertRelativePathToFull(FPaths::ProjectSavedDir()/(VerifySkin?TEXT("BloomDefault/Crowd"):TEXT("Crowd")));
    if(bCapture)IFileManager::Get().MakeDirectory(*CrowdFolder,true);
    if(bRunBench){Scenario=1;PreviewCount=CrowdStage::Load[0];bFull=false;}
    SetInk(0);SetAO(4);ShadowMode(0);
    bPaused=false;
    Walkers.Add(Hero);
    StageCrowd(Scenario,PreviewCount);
}

void AAsterMode::StageCrowd(int32 Scene,int32 Count)
{
    Scenario=Scene;ShotWarm=0;FrameInClip=0;CrowdTime=0.;
    Count=FMath::Clamp(Count,1,4095);
    if(CrowdFlag.IsValid())
    {
        auto* Wall=CrowdFlag->GetStaticMeshComponent();
        Wall->SetCollisionEnabled(ECollisionEnabled::NoCollision);
        Wall->SetCastShadow(false);CrowdFlag->Destroy();CrowdFlag.Reset();
    }
    while(Walkers.Num()>Count)
    {
        auto Item=Walkers.Pop();
        if(auto* M=Item.Get()){UnregisterCrowdCharacter(M);M->GetOwner()->Destroy();}
    }
    while(Walkers.Num()<Count)
    {
        auto* M=LasetaWalk::Spawn(GetWorld(),Hero.Get());
        if(!M || !RegisterCrowdCharacter(M))
        {
            UE_LOG(LogTemp,Error,TEXT("Crowd spawn or registration failed"));
            FPlatformMisc::RequestExitWithStatus(false,10);return;
        }
        Walkers.Add(M);
    }
    for(int I=0;I<5;++I)Practicals[I]->SetAttenuationRadius(I==3?845.f:463.f);
    const int32 Setup[]={5,8,5,8,2,8};
    Lens=1;
    SetView(Setup[Scene]);
    auto Point=[&](int32 Id,FVector Delta,const FLinearColor& Tint,float Power,float Range)
    {
        auto* Light=Practicals[Id].Get();
        Light->GetOwner()->SetActorLocation(Stage+Delta);
        Light->SetLightColor(Tint);Light->SetAttenuationRadius(Range);
        Light->SetIntensity(Power);Light->SetVisibility(true);
    };
    if(Scene==0)
    {
        if(!bCrowdRoom){BuildDayroom(Threshold);bCrowdRoom=true;}
        Stage=Threshold+FVector(0.,-370.,0.);
        auto* Key=Sun->FindComponentByClass<UDirectionalLightComponent>();
        Key->SetVisibility(false);Key->SetIntensity(0.f);
        Dome->SetIntensity(.21f);
        Point(0,FVector(98.,103.,167.),FLinearColor(1.f,.52f,.31f),85.f,338.f);
        Point(1,FVector(19.,-169.,179.),FLinearColor(1.f,.37f,.16f),46.f,238.f);
        Point(2,FVector(-84.,-22.,180.),FLinearColor(1.f,.42f,.19f),15.f,210.f);
    }
    else if(Scene==1 || Scene==3 || Scene==5)
    {
        Point(1,FVector(51.,185.,165.),FLinearColor(.067f,.568f,1.f),129.f,440.f);
        Point(2,FVector(58.,-172.,154.),FLinearColor(1.f,.055f,.194f),204.f,440.f);
    }
    else if(Scene==2)
    {
        for(auto& P:PierLights)if(P.IsValid())P->SetIntensity(0.f);
        auto* A=GetWorld()->SpawnActor<AStaticMeshActor>();
        CrowdFlag=A;
        auto* M=A->GetStaticMeshComponent();
        M->SetMobility(EComponentMobility::Movable);
        M->SetStaticMesh(LoadObject<UStaticMesh>(nullptr,TEXT("/Engine/BasicShapes/Cube.Cube")));
        M->SetCollisionEnabled(ECollisionEnabled::QueryOnly);
        M->SetCollisionResponseToAllChannels(ECR_Ignore);
        M->SetCollisionResponseToChannel(ECC_Visibility,ECR_Block);
        M->SetCastShadow(true);M->SetCastHiddenShadow(true);M->SetHiddenInGame(true);
        const FVector Light=-Sun->GetActorForwardVector();
        A->SetActorLocationAndRotation(Stage+FVector(-9.,1.,141.)+Light*134.,Light.Rotation());
        A->SetActorScale3D(FVector(.045,.81,.45));
    }
    RefreshMeter();ResetCrowd();
    CrowdTrace=bRunBench?TEXT("count,mode,frame,gpu_ms,game_ms,meter_ms,draws,tris,rays,rows\n"):
        TEXT("frame,slot,x,y,z,lead,key,fill,sky,beam,neon,moon,weight,hdr,mix,rays,readbacks,body,wing,tail\n");
    UE_LOG(LogTemp,Display,TEXT("CROWD_STAGE %s live=%d epoch=%u"),CrowdStage::Names[Scene],LiveCount,RosterEpoch);
}

void AAsterMode::MoveCrowd(float Seconds)
{
    const int32 N=Walkers.Num();
    const bool Cross=Scenario==3 && N<=6;
    const bool Wide=!Cross && (N>4 || Scenario==4);
    const int32 Cols=Wide?FMath::CeilToInt(FMath::Sqrt(2.12f*N)):(Cross?3:N);
    const int32 Lines=FMath::DivideAndRoundUp(N,Cols);
    const float Speed=Scenario==0?37.f:Scenario==2?61.f:Scenario==4?54.f:Scenario==5?44.f:69.f;
    const float Track=(Seconds-1.5f)*Speed;
    const bool Close=Scenario==5 && N==2;
    const float Gap=Cross?149.f:Wide?127.f:Close?89.f:117.f;
    const float Fov=Scenario==0?80.f:Wide?55.f:Close?41.f:48.f;
    const float Radius=Cross?645.f:Close?199.f:FMath::Max(138.f,(Cols*Gap+41.f)*.5f/FMath::Tan(.5f*FMath::DegreesToRadians(Fov)));
    const float Pad=(Wide && Scenario==1)?(Lines-1)*87.f+23.f:0.f;
    for(int I=0;I<N;++I)
    {
        USkeletalMeshComponent* Mesh=Walkers[I].Get();
        if(!Mesh)continue;
        const int Row=I/Cols,Col=I%Cols;
        const float PhaseC=.7f+2.54f*I;
        const float Pace=1.f+.06f*FMath::Cos(1.8f*I);
        float X=Track*Pace+8.f*FMath::Sin(PhaseC)-Row*87.f+Pad;
        float Y=((Cols-1)*.5f-Col)*Gap+3.2f*FMath::Sin(Seconds*1.2f+PhaseC)+(Row%2?.38f*Gap:0.f);
        float Yaw=4.8f*FMath::Cos(Seconds+PhaseC);
        // Stagger the drakes in depth to leave clearance between adjacent wings.
        if(!Wide && !Cross && I%2)X-=Close?43.f:29.f;
        if(Cross)
        {
            const float Sign=Row?-1.f:1.f;
            X=29.f*(Seconds-1.5f)-(Row?146.f:0.f);
            Y=(1-Col)*Gap+Sign*58.f*(Seconds-1.5f);
            Yaw=Sign*63.435f;
        }
        // Keep both rows in front of the illuminated signs. The harbour
        // pavement starts beyond the planters and the seaward railing.
        if(Cross)X+=124.f;
        if(Scenario==4){X+=124.f;Y-=161.f;}
        Mesh->GetOwner()->SetActorLocationAndRotation(Stage+FVector(X,Y,0.),FRotator(0.,Yaw,0.).Quaternion()*AzureRest);
        LasetaWalk::Step(Mesh,Seconds,PhaseC,Cross?64.85f:Speed*Pace);
    }
    const float XPos=Cross?124.f+29.f*(Seconds-1.5f):Track+Pad+(Scenario==4?124.f:0.f);
    const float Angle=Scenario==0?0.f:Close?(-9.f+5.f*Seconds):4.8f*FMath::Sin(.85f*Seconds-.63f);
    Aim(FVector(XPos,Scenario==4?-161.:0.,Wide?93.:Cross?107.:Close?136.:120.),Angle,Wide?-12.f:-2.f,Radius,Fov,true);
    auto* Cam=CastChecked<ACameraActor>(GetWorld()->GetFirstPlayerController()->GetViewTarget());
    Cam->GetCameraComponent()->PostProcessSettings.DepthOfFieldFstop=Wide?18.f:9.f;
    Cam->GetCameraComponent()->PostProcessSettings.DepthOfFieldFocalDistance=Radius+32.f*(Lines-1);
}

void AAsterMode::TickCrowdPreview(float Dt)
{
    if(!bCrowdEnabled || Walkers.IsEmpty() || FScreenshotRequest::IsScreenshotRequested())return;
#if WITH_EDITOR
    if(bCapture && FAssetCompilingManager::Get().GetNumRemainingAssets()>0 && Warm++<8400)return;
#endif
    if(!bCapture)
    {
        auto* PC=GetWorld()->GetFirstPlayerController();
        auto Tap=[&](FKey K){return PC && PC->WasInputKeyJustPressed(K);};
        if(Tap(EKeys::J))bLocalKey=!bLocalKey;
        if(Tap(EKeys::I))bOwners=!bOwners;
        if(Tap(EKeys::B))bFull=!bFull;
        if(Tap(EKeys::SpaceBar))bPaused=!bPaused;
        int32 Delta=int(Tap(EKeys::Right))-int(Tap(EKeys::Left));
        if(Delta||Tap(EKeys::R))
        {
            const int32 Choice=Delta?(Scenario+Delta+CrowdStage::Count)%CrowdStage::Count:0;
            StageCrowd(Choice,CrowdStage::Sizes[Choice]);
        }
        const int32 Amount=int(Tap(EKeys::Equals))-int(Tap(EKeys::Hyphen));
        if(Amount)StageCrowd(Scenario,Walkers.Num()+Amount);
        if(!bPaused)CrowdTime+=Dt;
        if(CrowdTime>=3.)StageCrowd(Scenario,Walkers.Num());
    }
    const int32 Wait=bRunBench?85:130;
    const int32 Index=FMath::Max(0,ShotWarm-Wait);
    const float Seconds=!bCapture?float(CrowdTime):bRunStills?1.44f:float(Index)/60.f;
    const double Begin=FPlatformTime::Seconds();
    MoveCrowd(Seconds);
    const double Moved=FPlatformTime::Seconds();
    MeterHero(bCapture?1.f/60.f:Dt);
    const double End=FPlatformTime::Seconds();
    if(!bCapture || ++ShotWarm<=Wait)return;
    auto Save=[&](const FString& Path)
    {
        if(!FFileHelper::SaveStringToFile(CrowdTrace,*Path,FFileHelper::EEncodingOptions::ForceUTF8WithoutBOM))
        {
            UE_LOG(LogTemp,Error,TEXT("CROWD_TRACE_FAILED"));
            FPlatformMisc::RequestExitWithStatus(false,8);
        }
    };
    if(bRunBench)
    {
        CrowdTrace+=FString::Printf(TEXT("%d,%s,%d,%.6f,%.6f,%.6f,%d,%d,%d,%d\n"),LiveCount,bFull?TEXT("Full"):TEXT("Budget"),Index,
            FPlatformTime::ToMilliseconds(RHIGetGPUFrameCycles()),(End-Begin)*1000.,(End-Moved)*1000.,
            GNumDrawCallsRHI[0],GNumPrimitivesDrawnRHI[0],TraceCount,Receivers.Num());
        if(Index>=149)
        {
            Save(CrowdFolder/FString::Printf(TEXT("Bench_%03d_%s.csv"),LiveCount,bFull?TEXT("Full"):TEXT("Budget")));
            if(++RigIndex>=int32(UE_ARRAY_COUNT(CrowdStage::Load))*2)
            {
                UE_LOG(LogTemp,Display,TEXT("CROWD_BENCH_DONE"));
                FPlatformMisc::RequestExit(false);return;
            }
            bFull=(RigIndex%2)==1;
            StageCrowd(1,CrowdStage::Load[RigIndex/2]);
        }
        return;
    }
    const int32 ClipTarget=bRunFilm?CrowdStage::Frames:1;
    const FString Name=FString(CrowdStage::Names[Scenario])+(bOwners?TEXT("_id"):TEXT(""));
    const FString Base=bRunFilm?CrowdFolder/TEXT("Film"):CrowdFolder;
    if(FrameInClip<ClipTarget && Index%2==0)
    {
        for(int32 I=0;I<Receivers.Num();++I)
        {
            const auto& Item=Receivers[I];if(!Item.Mesh.IsValid())continue;
            const auto& S=Item.Light;
            CrowdTrace+=FString::Printf(TEXT("%d,%d,%.3f,%.3f,%.3f,%d,%.6f,%.6f,%.6f,%.6f,%.6f,%.6f,%.6f,%.6f,%.6f,%d,%d,%.6f,%.6f,%.6f\n"),
                FrameInClip,I+1,Item.Head.X,Item.Head.Y,Item.Head.Z,S.Lead,S.LocalPower,S.FillPower,S.Sky,S.Beam,S.NeonShare,S.MoonShare,
                S.Current,S.GPU,S.LocalMix,TraceCount,VisibleReadbacks,S.PartSun.X,S.PartSun.Y,S.PartSun.Z);
        }
        FString Path=Base/Name;
        if(bRunFilm)
        {
            if(!FrameInClip)IFileManager::Get().MakeDirectory(*Path,true);
            Path/=FString::Printf(TEXT("%03d.png"),FrameInClip);
        }
        else Path+=TEXT(".png");
        FScreenshotRequest::RequestScreenshot(Path,false,false);
        if(FrameInClip%30==0)
            UE_LOG(LogTemp,Display,TEXT("CROWD_SHOT %s %d N=%d rays=%d readbacks=%d"),*Name,FrameInClip,LiveCount,TraceCount,VisibleReadbacks);
        ++FrameInClip;
    }
    if(Index>=2*ClipTarget+3)
    {
        Save(Base/(Name+TEXT(".csv")));
        if(Scenario+1>=CrowdStage::Count || bSingleRig)
        {
            UE_LOG(LogTemp,Display,TEXT("CROWD_DONE"));
            FPlatformMisc::RequestExit(false);return;
        }
        const int32 Next=Scenario+1;
        StageCrowd(Next,CrowdStage::Sizes[Next]);
    }
}
