#include "AsterLiquidComponent.h"

// Command-line opt-in. All props and camera changes live only in the play world.
void AAsterMode::StartLiquid()
{
    bLiquidFilm=FParse::Param(FCommandLine::Get(),TEXT("LiquidFilm"));
    bLiquidStills=!bLiquidFilm && FParse::Param(FCommandLine::Get(),TEXT("LiquidStills"));
    const bool Recording=bLiquidFilm||bLiquidStills;
    if(!Hero.IsValid() || !SkyMat || !Sun.IsValid() || !GetWorld()->GetFirstPlayerController())
    {
        UE_LOG(LogTemp,Error,TEXT("LiquidLab requires the Aster Terrace level"));
        FPlatformMisc::RequestExitWithStatus(false,3);return;
    }
    const bool Control=bLiquidFilm && FParse::Param(FCommandLine::Get(),TEXT("NoSlosh"));
    LiquidTotal=bLiquidFilm?(Control?150:450):8;
    LiquidPath=FPaths::ConvertRelativePathToFull(FPaths::ProjectSavedDir()/TEXT("Liquid")/(Control?TEXT("Control"):bLiquidFilm?TEXT("Motion"):TEXT("Stills")));
    if(Recording) IFileManager::Get().MakeDirectory(*LiquidPath,true);
    LiquidTrace=TEXT("frame,take,seconds,fill,damping,roll_deg,y_cm,nx,ny,nz,offset_cm,axis_dot,surface_deg\n");
    bChroma=true;
    SetView(2);
    Hero->GetOwner()->SetActorHiddenInGame(true);
    LiquidOrigin=Port+FVector(29.,-348.,154.);
    Stage=LiquidOrigin;
    auto* Model=LoadObject<UStaticMesh>(nullptr,TEXT("/Game/Liquid/SM_AsterFlask.SM_AsterFlask"));
    if(!Model || Model->GetMaterialIndex(TEXT("Glass"))==INDEX_NONE)
    {
        UE_LOG(LogTemp,Error,TEXT("Run 41-LiquidLab.cmd to install the flask mesh & material."));
        FPlatformMisc::RequestExitWithStatus(false,4);return;
    }
    auto* Vessel=GetWorld()->SpawnActor<AActor>();
    auto* Water=NewObject<UAsterLiquidComponent>(Vessel,TEXT("Elixir"));
    Vessel->SetRootComponent(Water);
    Water->SetStaticMesh(Model);
    Water->SetWorldLocation(LiquidOrigin);
    Water->RegisterComponent();
    Water->SetComponentTickEnabled(false); // fixed-step drive below, never tick twice
    Water->bInertia=!Control;
    Water->ResetWater();
    Flask=Water;
    // Layered enamel and brass stand, clear of the stopper in the inverted take.
    auto Disc=[&](const TCHAR* Material,double Radius,double Top,double Height)
    {
        auto* A=GetWorld()->SpawnActor<AStaticMeshActor>();
        auto* C=A->GetStaticMeshComponent();
        C->SetMobility(EComponentMobility::Movable);
        C->SetCollisionEnabled(ECollisionEnabled::NoCollision);
        C->SetStaticMesh(LoadObject<UStaticMesh>(nullptr,TEXT("/Engine/BasicShapes/Cylinder.Cylinder")));
        C->SetMaterial(0,LoadObject<UMaterialInterface>(nullptr,Material));
        A->SetActorLocation(LiquidOrigin+FVector(0,0,Top-Height*.5));
        A->SetActorScale3D(FVector(Radius*.02,Radius*.02,Height*.01));
    };
    Disc(TEXT("/Game/Coast11/MI_Ivory.MI_Ivory"),32.,-17.2,126.);
    Disc(TEXT("/Game/Liquid/MI_Gold.MI_Gold"),32.2,-17.,.27);
    Disc(TEXT("/Game/Coast11/MI_Ceramic.MI_Ceramic"),32.,-16.65,.35);
    Disc(TEXT("/Game/Liquid/MI_Enamel.MI_Enamel"),14.5,-16.31,.36);
    Disc(TEXT("/Game/Liquid/MI_Gold.MI_Gold"),14.3,-16.2,.12);
    Disc(TEXT("/Game/Liquid/MI_Enamel.MI_Enamel"),14.,-16.15,.1);
    LiquidCamera(0.f,-8.f,76.f);
    LiquidWarm=Recording?80:0;
    UE_LOG(LogTemp,Display,TEXT("LIQUID_READY mesh=%s film=%d stills=%d"),*GetNameSafe(Model),int(bLiquidFilm),int(bLiquidStills));
}

void AAsterMode::LiquidCamera(float Yaw,float Pitch,float Distance)
{
    const double Centre=bLiquidFilm && LiquidSample/150==1 ? .1 : 2.25*FMath::Cos(FMath::DegreesToRadians(double(LiquidRoll)));
    Aim(FVector(0.,0.,Centre),Yaw,Pitch,Distance,39.f,false);
    for(TActorIterator<ACameraActor> It(GetWorld());It;++It)
    {
        if(!It->ActorHasTag(TEXT("View1"))) continue;
        auto& P=It->GetCameraComponent()->PostProcessSettings;
        P.DepthOfFieldFocalDistance=Distance-2.6f;
        P.DepthOfFieldFstop=3.5f;
        P.bOverride_DepthOfFieldSensorWidth=true;
        P.DepthOfFieldSensorWidth=24.f;
        break;
    }
}

void AAsterMode::UpdateLiquid(float Dt)
{
    auto* Water=Flask.Get();
    if(!Water)return;
    const bool Recording=bLiquidFilm||bLiquidStills;
    if(Recording && FScreenshotRequest::IsScreenshotRequested())return;
#if WITH_EDITOR
    if(Recording && FAssetCompilingManager::Get().GetNumRemainingAssets()>0 && Warm++<3000)return;
#endif
    if(Recording && LiquidSample>=LiquidTotal)
    {
        if(!FFileHelper::SaveStringToFile(LiquidTrace,*(LiquidPath/TEXT("state.csv")),FFileHelper::EEncodingOptions::ForceUTF8WithoutBOM))
        { FPlatformMisc::RequestExitWithStatus(false,5);return; }
        UE_LOG(LogTemp,Display,TEXT("LIQUID_COMPLETE frames=%d"),LiquidSample);
        EndTest();return;
    }
    const int32 Take=bLiquidFilm?LiquidSample/150:0;
    const int32 Id=bLiquidFilm?LiquidSample%150:0;
    const double Step=Recording?1./30.:FMath::Clamp(double(Dt),0.,.25);
    double T=Recording?Id/30.:LiquidTime;
    float Roll=0.f, Yaw=0.f, Pitch=-8.f, Distance=76.f;
    double Side=0.;
    auto Ease=[](double Time,double Start,double Duration)
    {
        return .5-.5*FMath::Cos(UE_DOUBLE_PI*FMath::Clamp((Time-Start)/Duration,0.,1.));
    };
    auto Jolt=[&](double Time)
    {
        // Accelerate, coast briefly, hit a stop. Return only after the ring-down.
        const double U=FMath::Clamp(Time/.225,0.,1.);
        return 12.0*(U<.25?U*U*2.:U-.125)-10.5*Ease(Time,2.12,1.27);
    };
    if(!Recording)
    {
        auto* PC=GetWorld()->GetFirstPlayerController();
        auto Tap=[&](FKey Key){return PC->WasInputKeyJustPressed(Key);};
        auto Held=[&](FKey Key){return PC->IsInputKeyDown(Key)?1.f:0.f;};
        if(Tap(EKeys::R))
        {
            LiquidImpulse=10.;LiquidTime=0.;LiquidRoll=LiquidYaw=0.f;LiquidPitch=-8.f;
            bLiquidManual=false;Water->Fill=.55f;Water->bInertia=true;Water->DampingRatio=.155f;
            Water->Dye=FLinearColor(.004f,.48f,.74f);SetMoment(2);Version(false);
            Water->SetWorldLocationAndRotation(LiquidOrigin,FQuat::Identity);Water->ResetWater();
        }
        // Preserve the lateral trajectory when switching to manual rotation.
        if(!bLiquidManual)LiquidImpulse=FMath::Fmod(LiquidTime,8.)-.55;
        if(Tap(EKeys::SpaceBar))
        {
            bLiquidManual=true;
            if(LiquidImpulse<=0. || LiquidImpulse>=3.39)LiquidImpulse=0.;
            else if(LiquidImpulse>.225 && LiquidImpulse<2.12)LiquidImpulse=2.12;
        }
        if(Tap(EKeys::I)){Water->bInertia=!Water->bInertia;Water->ResetWater();}
        if(Tap(EKeys::One)){Water->DampingRatio=.155f;Water->Dye=FLinearColor(.004f,.48f,.74f);}
        if(Tap(EKeys::Two)){Water->DampingRatio=.57f;Water->Dye=FLinearColor(.97f,.18f,.018f);}
        if(Tap(EKeys::Three)){Water->DampingRatio=.085f;Water->Dye=FLinearColor(.34f,.07f,.88f);}
        if(Tap(EKeys::L)){SetMoment(TimeIndex==2?4:2);Version(false);}
        if(Held(EKeys::A)+Held(EKeys::D)>0.f)bLiquidManual=true;
        LiquidRoll+=float(Step)*90.f*(Held(EKeys::D)-Held(EKeys::A));
        Water->Fill=FMath::Clamp(Water->Fill+float(Step)*.36f*(Held(EKeys::W)-Held(EKeys::S)),0.f,1.f);
        LiquidYaw+=float(Step)*40.f*(Held(EKeys::Right)-Held(EKeys::Left));
        LiquidPitch=FMath::Clamp(LiquidPitch+float(Step)*27.f*(Held(EKeys::Down)-Held(EKeys::Up)),-64.f,32.f);
        Yaw=LiquidYaw;Pitch=LiquidPitch;Distance=81.f;
        if(bLiquidManual){Side=Jolt(LiquidImpulse);Roll=LiquidRoll;LiquidImpulse+=Step;}
        else T=FMath::Fmod(LiquidTime,8.);
        LiquidTime+=Step;
    }
    if(bLiquidStills)
    {
        static const float Angles[]={0,42,90,148,180,-27,0,0};
        static const float Fills[]={.55f,.55f,.55f,.55f,.55f,.24f,.78f,.55f};
        static const float Pitches[]={-9,-12,-6,-6,-8,-20,-27,-5};
        const int32 J=LiquidSample;
        Roll=Angles[J];Pitch=Pitches[J];Water->Fill=Fills[J];
        Yaw=J==5?-23.f:J==6?25.f:0.f;
        if(J==7)Water->Dye=FLinearColor(.97f,.18f,.018f);
        if(LiquidWarm==(J==0?80:35)){SetMoment(J==7?4:2);Version(false);}
    }
    else if(bLiquidFilm)
    {
        if(Id==0 && LiquidWarm==(Take==0?80:35))
        {
            SetMoment(Take==2?4:2);Version(false);
            Water->Fill=Take==1?.68f:.55f;
            Water->DampingRatio=Take==2?.57f:.155f;
            Water->Dye=Take==2?FLinearColor(.97f,.18f,.018f):FLinearColor(.004f,.48f,.74f);
        }
        if(Take==1)
        {
            Roll=float(180.*(Ease(T,.23,1.5)-Ease(T,2.84,1.56)));
            Yaw=float(-17.+34.*Ease(T,0.,5.)); Pitch=-9.f; Distance=84.f;
        }
        else
        {
            Side=Jolt(T-.60)-5.25;
            Roll=float(-31.*Ease(T,2.59,.98));
            Pitch=Take==2?-6.f:-11.f;Distance=78.f;
        }
    }
    else if(!bLiquidManual)
    {
        Side=Jolt(T-.55);
        Roll=float(180.*(Ease(T,3.2,1.62)-Ease(T,5.73,1.65)));
    }
    LiquidRoll=Roll;
    LiquidCamera(Yaw,Pitch,Distance);
    Water->SetWorldLocationAndRotation(LiquidOrigin+FVector(0,Side,0),FRotator(0.,0.,Roll));
    if(LiquidWarm>0)
    {
        if(LiquidWarm>1)Water->ResetWater();
        Water->AdvanceWater(Step);
        --LiquidWarm;return;
    }
    Water->AdvanceWater(Step);
    if(!Recording)return;
    const FVector N=Water->WaterNormal;
    const double Slope=FMath::RadiansToDegrees(FMath::Atan2(N.Y,N.Z));
    LiquidTrace+=FString::Printf(TEXT("%d,%d,%.6f,%.5f,%.4f,%.4f,%.4f,%.9f,%.9f,%.9f,%.7f,%.8f,%.5f\n"),
       LiquidSample,Take,T,Water->Fill,Water->DampingRatio,Roll,Side,N.X,N.Y,N.Z,Water->LocalHeight,
       FVector::DotProduct(N,Water->GetUpVector()),Slope);
    const FString Name=LiquidPath/FString::Printf(TEXT("%04d.png"),LiquidSample);
    FScreenshotRequest::RequestScreenshot(Name,false,false);
    ++LiquidSample;
    if(bLiquidStills || LiquidSample%150==0)LiquidWarm=35;
}
