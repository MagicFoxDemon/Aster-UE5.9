// Run the ordinary Terrace game with -Audit15 -UseFixedTimeStep -FPS=60.
// Only the test world changes. The same Pearl assets drive every track.
void AAsterMode::AuditBacklight()
{
    if(FScreenshotRequest::IsScreenshotRequested())return;
#if WITH_EDITOR
    if(FAssetCompilingManager::Get().GetNumRemainingAssets()>0 && Warm++<3000)return;
#endif
    static const bool Perf=FParse::Param(FCommandLine::Get(),TEXT("TestPerf"));
    static const bool Parts=FParse::Param(FCommandLine::Get(),TEXT("PartTest"));
    static const bool Sweep=FParse::Param(FCommandLine::Get(),TEXT("SunCurve"));
    static const bool Off=FParse::Param(FCommandLine::Get(),TEXT("BackOff"));
    static const bool SkipOrbit=Off || FParse::Param(FCommandLine::Get(),TEXT("NoOrbit"));
    static const TCHAR* Track=Perf?TEXT("Perf"):Parts?TEXT("Parts"):Off?TEXT("BackOff"):Sweep?TEXT("SunCurve"):TEXT("Default");
    static const FString Out=FPaths::ConvertRelativePathToFull(FPaths::ProjectSavedDir()/TEXT("Audit15")/Track);
    enum { Halo15,Noon15,Neon15,Canopy15,Lapis15,Side15,Wide15,InkOff15,Bypass15,Black15,
           Exposed15,Shade15,Orbit15,Sealed15,All15 };
    struct FShot15 { const TCHAR* Label; int32 Rig; };
    static constexpr FShot15 Shots[]={
        {TEXT("Halo"),4},{TEXT("Noon"),5},{TEXT("Neon"),7},{TEXT("Canopy"),0},
        {TEXT("Lapis"),3},{TEXT("Side"),4},{TEXT("Wide"),4},{TEXT("InkOff"),4},
        {TEXT("Bypass"),4},{TEXT("Black"),12},{TEXT("ExposedNoon"),12},
        {TEXT("Shade"),4},{TEXT("Orbit"),4},{TEXT("SealedNoon"),12}
    };
    static_assert(UE_ARRAY_COUNT(Shots)==All15);
    const auto Abort=[](const TCHAR* Why)
    {
        UE_LOG(LogTemp,Error,TEXT("AUDIT15 failed: %s"),Why);
        FPlatformMisc::RequestExitWithStatus(false,8);
    };
    if(Phase==0 && Frame==0)
    {
        if(int(Perf)+int(Parts)+int(Off)+int(Sweep)>1 || !bNightAvailable || !Hero.IsValid() || !Sun.IsValid() ||
           !Dome.IsValid() || !InkVolume.IsValid() || InkVolume->Settings.WeightedBlendables.Array.Num()!=1)
        {
            Abort(TEXT("Choose one audit track in the default metered Terrace world"));return;
        }
        if(!IFileManager::Get().MakeDirectory(*Out,true)){Abort(TEXT("Output folder"));return;}
        Samples=TEXT("shot,sample,gpu,draws,tris\n");
    }
    const int32 Count=Sweep?4:Perf?3:Parts?2:All15-(SkipOrbit?1:0);
    if(Phase>=Count)
    {
        if(!FFileHelper::SaveStringToFile(Samples,*(Out/TEXT("perf.csv")),FFileHelper::EEncodingOptions::ForceUTF8WithoutBOM))
        {
            Abort(TEXT("perf.csv"));return;
        }
        UE_LOG(LogTemp,Display,TEXT("AUDIT_FINISHED %d track=%s"),Phase,Track);
        FPlatformMisc::RequestExit(false);
        return;
    }
    const int32 Index=Sweep?(Phase<3?Shade15:Sealed15):Parts?(Phase==0?Halo15:Wide15):((SkipOrbit && Phase==Orbit15)?Sealed15:Phase);
    const auto& Shot=Shots[Index];
    const TCHAR* Output=Shot.Label;
    if(Sweep)
    {
        static constexpr const TCHAR* CurveLabels[]={TEXT("Sun0"),TEXT("Sun50"),TEXT("Sun100"),TEXT("IndoorLamp")};
        Output=CurveLabels[Phase];
    }
    const bool IsOrbit=Index==Orbit15;
    const int32 Ready=Index==Halo15?210:(Index>=Black15?215:125);
    if(Frame==0)
    {
        bChromaStudio=true;bLegacy=Index==Bypass15;
        SilkMode=2;SilkRecipe=0;Orbit=0;Elev=0;
        SetInk(Index==InkOff15?1:0);
        // ChromaView releases the previous flag (Filter13) when changing shots.
        SilkView(Shot.Rig);
        if(Index==Side15)Aim(FVector(2,0,138),-15,-2,124,43,true);
        if(Index==Wide15)Aim(FVector(2,0,100),24,-2,277,47,false);
        if(Index==Exposed15 || Index==Sealed15)
        {
            // Identical noon key and no sky fill. Only the final shot has six opaque walls.
            SetMoment(2);
            auto* Solar=Sun->FindComponentByClass<UDirectionalLightComponent>();
            Solar->SetVisibility(true);Solar->SetIntensity(5.25f);
            Sun->SetActorRotation(FRotator(-61.,12.,0.));
            Dome->SetIntensity(0.f);Dome->SetVisibility(false);
        }
        if(Index==Shade15 || Index==Sealed15)
        {
            auto* Cube=LoadObject<UStaticMesh>(nullptr,TEXT("/Engine/BasicShapes/Cube.Cube"));
            auto* Rubber=LoadObject<UMaterialInterface>(nullptr,TEXT("/Game/Coast11/MI_Rubber.MI_Rubber"));
            if(!Cube || !Rubber){Abort(TEXT("Missing shadow fixture mesh or wall material"));return;}
            const auto Box=[&](FVector Location,FVector Scale,bool Hidden=false)
            {
                auto* A=GetWorld()->SpawnActor<AStaticMeshActor>();
                auto* C=A->GetStaticMeshComponent();
                C->SetMobility(EComponentMobility::Movable);
                C->SetStaticMesh(Cube);
                C->SetCollisionEnabled(ECollisionEnabled::QueryOnly);
                C->SetCollisionResponseToAllChannels(ECR_Block);
                C->SetCastShadow(true);
                if(Hidden)
                {
                    Filter13=A;
                    C->SetCastHiddenShadow(true);
                    C->SetHiddenInGame(true);
                    A->SetActorRotation((-Sun->GetActorForwardVector()).Rotation());
                }
                else C->SetMaterial(0,Rubber);
                A->SetActorLocation(Stage+Location);
                A->SetActorScale3D(Scale);
            };
            if(Index==Shade15)
            {
                // Block direct sunlight while keeping the distant sky in the shot.
                Box(FVector(0.,0.,138.)-Sun->GetActorForwardVector()*96.,FVector(.14,2.6,3.5),true);
            }
            else for(double Sign:{1.,-1.})
            {
                Box(FVector(Sign*285,0.,150.),FVector(.48,7.,4.));
                Box(FVector(0.,Sign*285,150.),FVector(7.,.48,4.));
                Box(FVector(0.,0.,150.+Sign*182.),FVector(7.,7.,.47));
            }
        }
        if(Sweep && Index==Sealed15)
        {
            auto* Lamp=Practicals[0].Get();
            Lamp->GetOwner()->SetActorLocation(Stage+FVector(38.,-46.,153.));
            Lamp->SetLightColor(FLinearColor(1.f,.52f,.31f));
            Lamp->SetAttenuationRadius(220.f);
            Lamp->SetIntensity(45.f);
            Lamp->SetVisibility(true);
        }
        if(Off || Parts || Sweep)
        {
            auto& Obj=InkVolume->Settings.WeightedBlendables.Array[0].Object;
            auto* ParentMaterial=Cast<UMaterialInterface>(Obj.Get());
            if(!ParentMaterial){Abort(TEXT("Missing post material"));return;}
            auto* MI=UMaterialInstanceDynamic::Create(ParentMaterial,InkVolume.Get());
            Obj=MI;
            MI->SetScalarParameterValue(TEXT("BackRim"),Off?0.f:1.f);
            if(Sweep)MI->SetScalarParameterValue(TEXT("RimSunResponse"),FMath::Min(1.f,Phase*.5f));
            if(Parts)
            {
                MI->SetScalarParameterValue(TEXT("RimHair"),0.f);
                MI->SetScalarParameterValue(TEXT("RimHorn"),1.f);
                MI->SetScalarParameterValue(TEXT("RimSkin"),0.f);
                MI->SetScalarParameterValue(TEXT("RimWing"),0.f);
                MI->SetScalarParameterValue(TEXT("RimTail"),0.f);
                MI->SetVectorParameterValue(TEXT("TintHorn"),FLinearColor(0.f,.8f,1.f));
            }
        }
        if(IsOrbit && !IFileManager::Get().MakeDirectory(*(Out/TEXT("Orbit")),true))
        {
            Abort(TEXT("Orbit folder"));return;
        }
    }
    if(IsOrbit)
    {
        const float Yaw=-22.f+62.f*FMath::Clamp(float(Frame-Ready)/89.f,0.f,1.f);
        Aim(FVector(2,0,136),Yaw,-2.f,133,43,true);
    }
    MeterHero(1.f/60.f);
    if(Frame>=Ready)
    {
        const int32 I=Frame-Ready;
        if(I==0)
        {
            auto* Camera=CastChecked<ACameraActor>(GetWorld()->GetFirstPlayerController()->GetViewTarget());
            UE_LOG(LogTemp,Display,TEXT("AUDIT15 %s pos=%s facing=%s key=%s flags=%u meter=%.3f beam=%.3f headSun=%.4f bodySun=%.4f wingSun=%.4f tailSun=%.4f gpu=%.5f track=%s"),
                Output,*Camera->GetActorLocation().ToString(),*Camera->GetActorRotation().ToString(),
                *Sun->GetActorRotation().ToString(),uint32(Camera->GetCameraComponent()->PostProcessSettings.UserFlags),
                Reading.Current,Reading.Beam,Reading.HeadSun,Reading.PartSun.X,Reading.PartSun.Y,Reading.PartSun.Z,Reading.GPU,Track);
        }
        if(Index<=Neon15 && I<180)
        {
            Samples+=FString::Printf(TEXT("%s,%d,%.6f,%d,%d\n"),Shot.Label,I,
                FPlatformTime::ToMilliseconds(RHIGetGPUFrameCycles()),GNumDrawCallsRHI[0],GNumPrimitivesDrawnRHI[0]);
        }
        // Match the capture frame even when the post material is overridden.
        if(!Perf && (IsOrbit ? I<90 : I==(Index<=Neon15?181:0)))
        {
            const FString File=IsOrbit ? Out/TEXT("Orbit")/FString::Printf(TEXT("%03d.png"),I):Out/(FString(Output)+TEXT(".png"));
            FScreenshotRequest::RequestScreenshot(File,false,false);
        }
        const int32 End=IsOrbit?91:(Index<=Neon15?185:4);
        if(I>=End){Frame=0;++Phase;return;}
    }
    ++Frame;
}
