// Directional-light studies. Only the test fixtures are created here.
// The character shader is unaware of the location, shot and stage objects.
namespace Chroma13
{
struct FPlate { const TCHAR* Label; int Rig; float Yaw,Pitch,Range,Height,Roll; int Filter; };
static constexpr FPlate Plates[]={
    {TEXT("Canopy"), 1,-14,2,116,138.5,-7,1},
    {TEXT("Veranda"),3, 9,-3,83,138,4,2},
    {TEXT("Mint"), 1, 21,2,125,135,8,3},
    {TEXT("Lapis"),5, -18,-4,106,136,-5,4},
    {TEXT("Halo"),4, 24,-2,132,134,0,0},
    {TEXT("Noon"),2, -25,0,102,139.5,0,0},
    {TEXT("Window"),7, 12,2,120,134,0,0},
    {TEXT("Neon"),8, -17,-3,125,135,0,0},
    {TEXT("Wide"),1,-9,-2,207,116,-3,1},
    {TEXT("Black"),9,0,0,109,138,0,0},
    {TEXT("Torch"),10,0,0,109,138,0,0}
};
static constexpr int32 N=UE_ARRAY_COUNT(Plates);
}
void AAsterMode::ChromaToggle()
{
    Version(bLegacy);
    if(bChromaStudio && Chroma13::Plates[CScene].Filter==1)
    {
        auto* A=CastChecked<ACameraActor>(GetWorld()->GetFirstPlayerController()->GetViewTarget());
        auto& P=A->GetCameraComponent()->PostProcessSettings;
        P.BloomIntensity=1.26f;
        P.BloomThreshold=1.32f;
    }
    if(bChromaStudio && Chroma13::Plates[CScene].Filter==4)
    {
        auto* A=CastChecked<ACameraActor>(GetWorld()->GetFirstPlayerController()->GetViewTarget());
        A->GetCameraComponent()->PostProcessSettings.AutoExposureBias=.07f;
    }
    UE_LOG(LogTemp,Display,TEXT("CHROMA enabled=%d edge=%d"),int(bChroma),int(bPigment));
}
void AAsterMode::ChromaView(int32 Index)
{
    CScene=(Index+Chroma13::N)%Chroma13::N;
    const auto& Plate=Chroma13::Plates[CScene];
    if(Filter13.IsValid())Filter13->Destroy();
    for(auto& Item:Plants13)if(Item.IsValid())Item->Destroy();
    Plants13.Reset();
    Lens=1;
    SetView(Plate.Rig);
    const int Rig13=Plate.Filter;
    const bool Garden=Rig13==1 || Rig13==3 || Rig13==4;
    auto* Key=Sun->FindComponentByClass<UDirectionalLightComponent>();
    if(Rig13)
    {
        // Keep test lights clear of the upper decks at the original promenade.
        Stage.Z+=1620.;
        Hero->GetOwner()->SetActorLocation(Stage,false,nullptr,ETeleportType::TeleportPhysics);
        if(Rig13==1){SunAz=202.f;SunAlt=39.f;}
        if(Rig13==2){SunAz=147.f;SunAlt=25.f;}
        if(Rig13==3){SunAz=224.f;SunAlt=36.f;}
        if(Rig13==4){SunAz=151.f;SunAlt=22.f;}
        const FVector ToSun=FRotator(SunAlt,SunAz+180.f,0).Vector();
        Sun->SetActorRotation((-ToSun).Rotation());
        Key->SetLightSourceAngle(Rig13==1?.76f:.49f);
        Key->SetIntensity(Rig13==1?9.1f:Rig13==2?5.27f:Rig13==3?6.11f:3.58f);
        Key->SetLightColor(Rig13==1?FLinearColor(1.f,.84f,.588f):
            Rig13==2?FLinearColor(1.f,.704f,.527f):Rig13==3?FLinearColor(.77f,1.f,.933f):FLinearColor(.725f,.774f,1.f));
        if(SkyMat)SkyMat->SetVectorParameterValue(TEXT("SolarAxis"),FLinearColor(ToSun.X,ToSun.Y,ToSun.Z,1.f));
        if(Rig13==3||Rig13==4)
        {
            Dome->SetLightColor(Rig13==3?FLinearColor(.286f,.795f,1.f):FLinearColor(.34f,.445f,1.f));
            Dome->SetIntensity(Rig13==3?.69f:.215f);
        }
        // A real, shadow-only perforated flag between the light and actor.
        // The pattern lives in world space on the flag, never on character UVs.
        const FVector Origin=Stage+FVector(6,0,139)+ToSun*(34./ToSun.X);
        AStaticMeshActor* Screen=GetWorld()->SpawnActor<AStaticMeshActor>();
        Filter13=Screen;
        auto* C=Screen->GetStaticMeshComponent();
        C->SetMobility(EComponentMobility::Movable);
        C->SetCollisionEnabled(ECollisionEnabled::NoCollision);
        C->SetStaticMesh(LoadObject<UStaticMesh>(nullptr,TEXT("/Engine/BasicShapes/Cube.Cube")));
        auto* Mask=LoadObject<UMaterialInterface>(nullptr,TEXT("/Game/Chroma/M_Gobo.M_Gobo"));
        if(!Mask){UE_LOG(LogTemp,Error,TEXT("Chroma gobo not built"));return;}
        C->SetMaterial(0,Mask);
        Screen->SetActorLocation(Origin);
        Screen->SetActorScale3D(FVector(.0005,1.85,2.25));
        C->SetCustomPrimitiveDataVector3(0,Origin);
        C->SetCustomPrimitiveDataFloat(4,float(Rig13));
        C->SetCastShadow(!FParse::Param(FCommandLine::Get(),TEXT("ChromaClear")));
        C->SetCastHiddenShadow(true);
        C->SetHiddenInGame(true);
    }
    if(Garden)
    {
        auto* Plant=LoadObject<UStaticMesh>(nullptr,TEXT("/Game/Coast11/SM_GroveBush.SM_GroveBush"));
        auto* Material=LoadObject<UMaterialInterface>(nullptr,TEXT("/Game/Coast11/MI_GroveBush.MI_GroveBush"));
        // A separate bounce card and the original 0.11 leaves provide
        // a studio surround for comparing warm, green and blue spill.
        auto* Wall=GetWorld()->SpawnActor<AStaticMeshActor>();
        auto* Quad=Wall->GetStaticMeshComponent();
        Quad->SetMobility(EComponentMobility::Movable);
        Quad->SetCollisionEnabled(ECollisionEnabled::NoCollision);
        Quad->SetStaticMesh(LoadObject<UStaticMesh>(nullptr,TEXT("/Engine/BasicShapes/Cube.Cube")));
        Quad->SetCastShadow(false);
        auto* Paint=LoadObject<UMaterialInterface>(nullptr,TEXT("/Game/Light111/MI_Study_Paper.MI_Study_Paper"));
        auto* Bounce=UMaterialInstanceDynamic::Create(Paint,Quad);
        Bounce->SetVectorParameterValue(TEXT("Swatch"),Rig13==1?FLinearColor(1.f,.818f,.503f):Rig13==3?FLinearColor(.107f,.547f,.451f):FLinearColor(.016f,.028f,.094f));
        Bounce->SetScalarParameterValue(TEXT("Light"),Rig13==1?3.0f:Rig13==3?1.23f:.58f);
        Quad->SetMaterial(0,Bounce);
        Wall->SetActorLocation(Stage+FVector(-398.,0.,147.));
        Wall->SetActorScale3D(FVector(.015,9.,6.3));
        Plants13.Add(Wall);
        auto* Foliage=UMaterialInstanceDynamic::Create(Material,Quad);
        Foliage->SetVectorParameterValue(TEXT("Shade"),Rig13==1?FLinearColor(.047f,.135f,.064f):Rig13==3?FLinearColor(.012f,.103f,.106f):FLinearColor(.012f,.021f,.072f));
        Foliage->SetVectorParameterValue(TEXT("Midtone"),Rig13==1?FLinearColor(.246f,.448f,.085f):Rig13==3?FLinearColor(.051f,.53f,.365f):FLinearColor(.044f,.115f,.17f));
        Foliage->SetVectorParameterValue(TEXT("Spring"),Rig13==1?FLinearColor(.986f,.788f,.113f):Rig13==3?FLinearColor(.267f,.839f,.466f):FLinearColor(.323f,.641f,1.f));
        Foliage->SetVectorParameterValue(TEXT("SolarAxis"),FLinearColor(.63f,.49f,.59f));
        FRandomStream Dice(1743);
        for(int i=0;i<12 && Plant && Material;++i)
        {
            AStaticMeshActor* A=GetWorld()->SpawnActor<AStaticMeshActor>();
            auto* Leaf=A->GetStaticMeshComponent();
            Leaf->SetMobility(EComponentMobility::Movable);
            Leaf->SetCollisionEnabled(ECollisionEnabled::NoCollision);
            Leaf->SetStaticMesh(Plant);
            Leaf->SetMaterial(0,Foliage);
            float Size13=Dice.FRandRange(.59f,1.01f);
            double H=i<6?Dice.FRandRange(53.f,87.f):Dice.FRandRange(209.f,244.f);
            double Side=(i%6-2.5)*74.;
            A->SetActorLocationAndRotation(Stage+FVector(-Dice.FRandRange(125.f,236.f),Side,H),FRotator(i<6?0:180,Dice.FRandRange(-180.f,180.f),0));
            A->SetActorScale3D(FVector(Size13));
            Plants13.Add(A);
        }
    }
    if(Rig13==4)
    {
        auto* Lamp=Practicals[1].Get();
        Lamp->GetOwner()->SetActorLocation(Stage+FVector(51,64,109));
        Lamp->SetLightColor(FLinearColor(.084f,.50f,1.f));
        Lamp->SetIntensity(5.7f);Lamp->SetVisibility(true);
    }
    Aim(FVector(3.,0.,Plate.Height),Plate.Yaw,Plate.Pitch,Plate.Range,39.f,true);
    auto* A=CastChecked<ACameraActor>(GetWorld()->GetFirstPlayerController()->GetViewTarget());
    A->SetActorRotation(FRotator(Plate.Pitch,180.f+Plate.Yaw,Plate.Roll));
    auto& P=A->GetCameraComponent()->PostProcessSettings;
    P.DepthOfFieldFstop=Garden?1.88f:5.4f;
    P.DepthOfFieldFocalDistance=Plate.Range-4.5f;
    Expression(0.f,CScene==0?.81f:CScene==2?.16f:0.f);
    if(CScene==0)Hero->SetMorphTarget(TEXT("Blink_L"),1.f);
    else Hero->SetMorphTarget(TEXT("Blink_L"),0.f);
    ChromaToggle();
    UE_LOG(LogTemp,Display,TEXT("CHROMA rig=%s loc=%s view=%s sun=%s lux=%.3f fstop=%.2f"),Plate.Label,*A->GetActorLocation().ToString(),*A->GetActorRotation().ToString(),*Sun->GetActorRotation().ToString(),Key->Intensity,P.DepthOfFieldFstop);
}
void AAsterMode::ChromaCapture()
{
    if(FScreenshotRequest::IsScreenshotRequested())return;
    // Light-only, full response and a matched pigment ablation.
    const int Full=bQuick?3:Chroma13::N;
    const int End=bPure?Full:Full*2+(bQuick?2:3);
    if(Phase>=End){ UE_LOG(LogTemp,Display,TEXT("CHROMA COMPLETE %d"),Phase);EndTest();return; }
    const int Pass=bPure?1:Phase/Full;
    const int I=Phase%Full;
    const int Plate=Pass==2 && I==2?5:I;
    if(Frame==0)
    {
        bChroma=Pass!=0;
        bPigment=Pass!=2;
        ChromaView(Plate);
    }
    ++Frame;
    const int Stop=Preset>=9?355:(Phase==0?238:159);
    if(Frame==Stop)
    {
        const FString Kind=Pass==0?TEXT("Before"):Pass==1?TEXT("After"):TEXT("NoEdge");
        const FString Name=Chroma13::Plates[Plate].Label;
        const FString Dest=FPaths::ConvertRelativePathToFull(FPaths::ProjectSavedDir()/TEXT("Croma")/Kind/(Name+TEXT(".png")));
        FScreenshotRequest::RequestScreenshot(Dest,false,false);
        UE_LOG(LogTemp,Display,TEXT("CHROMA PLATE %s %s"),*Kind,*Name);
    }
    if(Frame>Stop+5){Frame=0;++Phase;}
}
// Animate the physical shadow caster. No change to the atlas or the screen-space tint.
void AAsterMode::ChromaSweep()
{
    if(FScreenshotRequest::IsScreenshotRequested())return;
    const FString Folder=FPaths::ProjectSavedDir()/(bSilk?TEXT("SilkMotion"):TEXT("ChromaMotion"));
    if(ReelFrame==216)
    {
        FFileHelper::SaveStringToFile(Samples,*(Folder/TEXT("frames.csv")),FFileHelper::EEncodingOptions::ForceUTF8WithoutBOM);
        UE_LOG(LogTemp,Display,TEXT("CHROMA FILM COMPLETE %d"),ReelFrame);
        EndTest();
        return;
    }
    const int Clip=ReelFrame/72;
    const int J=ReelFrame%72;
    const float T=float(J)/71.f;
    const float Blend=.5f-.5f*FMath::Cos(PI*T);
    const float Swing=Blend*2.f-1.f;
    if(Repeats==0)
    {
        if(!J)
        {
            if(!ReelFrame)
            {
                IFileManager::Get().MakeDirectory(*Folder,true);
                Samples=TEXT("frame,scene,offset_y_cm,offset_z_cm,head_yaw,head_pitch,blink,wink\n");
            }
            bChroma=true;bPigment=true;
            ChromaView(Clip==0?0:Clip==1?1:3);
            if(bSilk)SilkApply();
            if(!Filter13.IsValid()){UE_LOG(LogTemp,Error,TEXT("Missing shadow filter"));FPlatformMisc::RequestExitWithStatus(false,4);return;}
            ScreenOrigin13=Filter13->GetActorLocation();
        }
        const FVector Drift13=Clip==0?FVector(0.,2.2*Swing,1.25*Swing):Clip==1?FVector(0.,0.,6.85*Swing):FVector(0.,0.,-5.75*Swing);
        const auto Point=ScreenOrigin13+Drift13;
        Filter13->SetActorLocation(Point);
        Filter13->GetStaticMeshComponent()->SetCustomPrimitiveDataVector3(0,Point);
        const float Wink=Clip==0?FMath::SmoothStep(.258f,.358f,T)*(1.f-FMath::SmoothStep(.641f,.745f,T)):0.f;
        const float Lid=Clip==1?FMath::SmoothStep(.365f,.411f,T)*(1.f-FMath::SmoothStep(.434f,.504f,T)):0.f;
        const float Smile=Clip==0?.22f+.53f*Wink:(Clip==2?.076f:0.f);
        Expression(Lid,Smile);
        Hero->SetMorphTarget(TEXT("Blink_L"),Wink);
        EyePose((Clip==0?4.f:Clip==1?-13.f:9.f)*Swing,1.96f*FMath::Sin(PI*T));
    }
    ++Repeats;
    if(Repeats<(J?3:(ReelFrame?161:241)))return;
    const auto Rotation=(Hero->GetSocketQuaternion(Head)*StartHead.Inverse()).Rotator();
    const FVector Shift=Filter13->GetActorLocation()-ScreenOrigin13;
    Samples+=FString::Printf(TEXT("%d,%s,%.5f,%.5f,%.4f,%.4f,%.4f,%.4f\n"),ReelFrame,Chroma13::Plates[CScene].Label,Shift.Y,Shift.Z,Rotation.Yaw,Rotation.Pitch,Hero->GetMorphTarget(TEXT("Blink")),Hero->GetMorphTarget(TEXT("Blink_L")));
    const FString Out=FPaths::ConvertRelativePathToFull(Folder/FString::Printf(TEXT("%04d.png"),ReelFrame));
    FScreenshotRequest::RequestScreenshot(Out,false,false);
    if(J%24==0)UE_LOG(LogTemp,Display,TEXT("CHROMA SWEEP %d"),ReelFrame);
    ++ReelFrame;
    Repeats=0;
}
