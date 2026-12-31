#include "Engine/GameViewportClient.h"
#include "Async/Async.h"
#include "Misc/Compression.h"
#include "Misc/Crc.h"

// SDR screenshots from the same viewport/readback as the default UE writer.
// Each worker takes ownership of a pixel copy. No object or render state escapes
// the game thread. The viewport already forces alpha to 255 on this callback.
struct FAsterPngQueue
{
    FString Expected;
    FDelegateHandle Handle;
    TArray<TFuture<bool>> Jobs;
    bool Error=false;
    int32 Sent=0,Written=0;

    static bool Encode(const FString& File,int32 W,int32 H,const TArray<FColor>& FramePixels)
    {
        // 8-bit truecolour PNG with the lossless Sub filter and fast zlib.
        // Avoid the platform image wrapper lock and any gamma conversion.
        TArray<uint8> Filtered;
        Filtered.SetNumUninitialized(H*(1+3*W));
        uint8* D=Filtered.GetData();
        const FColor* S=FramePixels.GetData();
        for(int32 Row=0; Row<H; ++Row)
        {
            *D++=1;
            FColor Prior(0,0,0,255);
            for(int32 X=0; X<W; ++X,++S)
            {
                *D++=uint8(S->R-Prior.R);
                *D++=uint8(S->G-Prior.G);
                *D++=uint8(S->B-Prior.B);
                Prior=*S;
            }
        }
        int64 Bound=0;
        if(!FCompression::CompressMemoryBound(NAME_Zlib,Bound,int64(Filtered.Num())) || Bound<=0 || Bound>MAX_int32-128)return false;
        TArray<uint8> Out;
        Out.Reserve(int32(Bound)+128);
        auto Write32=[&](uint32 N)
        {
            Out.Add(uint8(N>>24));Out.Add(uint8(N>>16));Out.Add(uint8(N>>8));Out.Add(uint8(N));
        };
        auto WriteCRC=[&](int32 Size)
        {
            Write32(FCrc::MemCrc32(Out.GetData()+Out.Num()-Size,Size));
        };
        Write32(0x89504e47u);Write32(0x0d0a1a0au);
        Write32(13); Write32(0x49484452u); // IHDR
        Write32(uint32(W)); Write32(uint32(H)); Out.Add(8); Out.Add(2); Out.AddZeroed(3); WriteCRC(17);
        Write32(1); Write32(0x73524742u); Out.Add(0); WriteCRC(5); // sRGB
        const int32 Offset=Out.Num();
        Out.AddUninitialized(4); Write32(0x49444154u); // IDAT
        const int32 Pos=Out.AddUninitialized(int32(Bound));
        if(!FCompression::CompressMemory(NAME_Zlib,Out.GetData()+Pos,Bound,Filtered.GetData(),int64(Filtered.Num()),COMPRESS_BiasSpeed))return false;
        for(int32 I=0;I<4;++I)Out[Offset+I]=uint8(Bound>>(24-8*I));
        Out.SetNum(Pos+int32(Bound),EAllowShrinking::No); WriteCRC(int32(Bound)+4);
        Write32(0); Write32(0x49454e44u); WriteCRC(4); // IEND
        return FFileHelper::SaveArrayToFile(TArrayView64<const uint8>(Out.GetData(),Out.Num()),*File);
    }

    void Collect()
    {
        if(Jobs[0].Get())++Written;
        else Error=true;
        Jobs.RemoveAt(0,1,EAllowShrinking::No);
    }
    bool Drain()
    {
        while(!Jobs.IsEmpty())Collect();
        return !Error && Expected.IsEmpty() && Written==Sent;
    }
    void OnPixels(int32 W,int32 H,const TArray<FColor>& Data)
    {
        if(Expected.IsEmpty() || W!=1920 || H!=1080 || Data.Num()!=W*H){Error=true;return;}
        if(Jobs.Num()>=10)Collect();
        if(Error)return;
        Jobs.Add(Async(EAsyncExecution::ThreadPool,[W,H,Path=Expected,Pixels=TArray<FColor>(Data)]()
        {
            return Encode(Path,W,H,Pixels);
        }));
        Expected.Reset();
        ++Sent;
    }
    void Bind()
    {
        Handle=UGameViewportClient::OnScreenshotCaptured().AddRaw(this,&FAsterPngQueue::OnPixels);
    }
    ~FAsterPngQueue()
    {
        if(Handle.IsValid())UGameViewportClient::OnScreenshotCaptured().Remove(Handle);
        Drain();
    }
};

// Laseta motion review, loaded only by -MotionLab. No changes to the render path.
struct FAsterMotionClip
{
    struct FJoint
    {
        int32 Id;
        FTransform Rest;
        FQuat Parent;
        FVector InvScale;
    };
    TArray<FJoint> Joints;
    TArray<float> Values;
    int32 Stride=0;
    int32 Rig=0;
    int32 Seek=0;
    bool Single=false, Probe=false, Film=false, Playing=true;
    double Cursor=0.;
    FString Directory,OutputGroup;
    FAsterPngQueue Png;
    static constexpr int32 Ticks=1320,Rate=60;
    static constexpr int32 Samples[]={0,38,86,108,142,179,202,221,239,265,289,322,343,367,401,438,452,481,505,526,558,587,609,623,640,658};
    static const TCHAR* Label(int32 N)
    {
        static const TCHAR* Names[]={TEXT("Noon"),TEXT("Canopy"),TEXT("Sunset"),TEXT("Warm"),TEXT("Neon")};
        return Names[N];
    }
    bool Load(USkeletalMeshComponent* Mesh)
    {
        const FString Path=FPaths::ConvertRelativePathToFull(FPaths::ProjectDir()/TEXT("../Pipeline/Motion/Laseta.mot"));
        TArray<uint8> File;
        if(!FFileHelper::LoadFileToArray(File,*Path) || File.Num()<16)return false;
        uint32 Data[4];
        FMemory::Memcpy(Data,File.GetData(),16);
        if(Data[0]!=0x31545341u || Data[1]!=Rate || Data[2]!=Ticks+1 || Data[3]<20 || Data[3]>256)return false;
        int32 Count=int32(Data[3]);
        Stride=8+Count*4;
        if(File.Num()!=16+48*Count+Stride*(Ticks+1)*4)return false;
        const auto& Ref=Mesh->GetSkeletalMeshAsset()->GetRefSkeleton();
        const auto& Rest=Ref.GetRefBonePose();
        const FQuat Base=FRotator(0.,-90.,0.).Quaternion();
        TSet<int32> Used;
        for(int32 I=0;I<Count;++I)
        {
            ANSICHAR Name[49]{};
            FMemory::Memcpy(Name,File.GetData()+16+48*I,48);
            FString Key=ANSI_TO_TCHAR(Name);
            Key.ReplaceInline(TEXT("."),TEXT("_"));
            FJoint J;
            J.Id=Mesh->GetBoneIndex(FName(*Key));
            if(J.Id==INDEX_NONE || Used.Contains(J.Id))
            {
                UE_LOG(LogTemp,Error,TEXT("MOTION_MISSING %s"),*Key);
                return false;
            }
            Used.Add(J.Id);
            if(I==0 && Key!=TEXT("J_Bip_C_Hips"))return false;
            J.Rest=Rest[J.Id];
            FTransform Basis=FTransform::Identity;
            for(int32 P=Ref.GetParentIndex(J.Id);P!=INDEX_NONE;P=Ref.GetParentIndex(P))Basis=Basis*Rest[P];
            J.Parent=(Base*Basis.GetRotation()).GetNormalized();
            J.InvScale=FTransform::GetSafeScaleReciprocal(Basis.GetScale3D()*Mesh->GetComponentScale());
            Joints.Add(J);
        }
        Values.SetNumUninitialized(Stride*(Ticks+1));
        FMemory::Memcpy(Values.GetData(),File.GetData()+16+48*Count,Values.Num()*4);
        for(float V:Values)if(!FMath::IsFinite(V))return false;
        return true;
    }
    void Read(double T,FVector& Travel,float& Yaw,float& Blink,float& Smile,UTailPreviewAnim* Pose) const
    {
        const double Key=FMath::Clamp(T,0.,double(Ticks));
        const int32 Idx=FMath::Min(Ticks-1,FMath::FloorToInt(Key));
        const double R=Key-Idx;
        const float* A=Values.GetData()+Stride*Idx;
        const float* B=A+Stride;
        auto Blend=[&](int32 I){return FMath::Lerp(A[I],B[I],float(R));};
        Travel=FVector(Blend(0),Blend(1),0.);
        Yaw=Blend(2);Blink=Blend(6);Smile=Blend(7);
        if(!Pose)return;
        auto& Output=Pose->WalkBones;
        Output.Reset(Joints.Num());
        for(int32 I=0;I<Joints.Num();++I)
        {
            const auto& J=Joints[I];
            const int32 K=8+I*4;
            const FQuat A0(A[K],A[K+1],A[K+2],A[K+3]),B0(B[K],B[K+1],B[K+2],B[K+3]);
            const FQuat D=FQuat::Slerp(A0,B0,R).GetNormalized();
            FTransform Local=J.Rest;
            Local.SetRotation((J.Parent.Inverse()*D*J.Parent*J.Rest.GetRotation()).GetNormalized());
            if(I==0)Local.AddToTranslation(J.Parent.UnrotateVector(FVector(Blend(3),Blend(4),Blend(5)))*J.InvScale);
            Output.Emplace(J.Id,Local);
        }
    }
};

void AAsterMode::TickMotion(float Dt)
{
    if(FScreenshotRequest::IsScreenshotRequested())return;
#if WITH_EDITOR
    if(FAssetCompilingManager::Get().GetNumRemainingAssets()>0 && Warm++<3600)return;
#endif
    auto Fatal=[](const TCHAR* Why)
    {
        UE_LOG(LogTemp,Error,TEXT("MOTION_FAILED %s"),Why);
        FPlatformMisc::RequestExitWithStatus(false,7);
    };
    if(!MotionClip)
    {
        if(!Hero.IsValid() || !Posing.IsValid() || !Sun.IsValid() || !Dome.IsValid() ||
           !bNightAvailable || Practicals.Num()<5 || !bCrowdEnabled || BloomLook!=EBloomLook::Paint)
        {Fatal(TEXT("Expected ordinary SM6 Laseta scene"));return;}
        MotionClip=MakeShared<FAsterMotionClip>();
        if(!MotionClip->Load(Hero.Get())){Fatal(TEXT("track load"));return;}
        const TCHAR* Args=FCommandLine::Get();
        MotionClip->Probe=FParse::Param(Args,TEXT("MotionProbe"));
        MotionClip->Film=FParse::Param(Args,TEXT("MotionFilm"));
        MotionClip->Single=FParse::Value(Args,TEXT("MotionScene="),MotionClip->Rig);
        MotionClip->Rig=FMath::Clamp(MotionClip->Rig,0,4);
        FString Take;
        if(FParse::Value(Args,TEXT("MotionTake="),Take) && Take!=TEXT("Before") && Take!=TEXT("After")
            && Take!=TEXT("WeaveOld") && Take!=TEXT("WeaveNew"))
        { Fatal(TEXT("Invalid MotionTake")); return; }
        MotionClip->OutputGroup=Take.IsEmpty()?FString(MotionClip->Probe?TEXT("Probe"):TEXT("Frames")):
            Take+(MotionClip->Probe?TEXT("Probe"):TEXT(""));
        if((MotionClip->Probe || MotionClip->Film) && FParse::Param(Args,TEXT("MotionFast")))
            MotionClip->Png.Bind();
        Hero->VisibilityBasedAnimTickOption=EVisibilityBasedAnimTickOption::AlwaysTickPoseAndRefreshBones;
        Hero->SetForcedLOD(1);
        UE_LOG(LogTemp,Display,TEXT("MOTION_READY bones=%d"),MotionClip->Joints.Num());
    }
    auto& Clip=*MotionClip;
    if(!Clip.Png.Expected.IsEmpty() || Clip.Png.Error)
    { Fatal(TEXT("Missing SDR delegate or failed frame write")); return; }
    const bool Live=!Clip.Probe && !Clip.Film;
    const int32 Total=Clip.Probe?int32(UE_ARRAY_COUNT(FAsterMotionClip::Samples)):660;
    const float Fixed=1.f/60.f;
    if(Live)
    {
        auto* PC=GetWorld()->GetFirstPlayerController();
        auto Key=[&](FKey K){return PC->WasInputKeyJustPressed(K);};
        int32 Dir=int32(Key(EKeys::Right))-int32(Key(EKeys::Left));
        if(Dir){Clip.Rig=(Clip.Rig+Dir+5)%5;Frame=0;}
        if(Key(EKeys::SpaceBar))Clip.Playing=!Clip.Playing;
        if(Key(EKeys::R))Clip.Cursor=0.;
        if(Key(EKeys::Comma)||Key(EKeys::Period))
        {
            Clip.Playing=false;Clip.Cursor=FMath::Clamp(Clip.Cursor+(Key(EKeys::Comma)?-2.:2.),0.,1318.);
        }
    }
    const int32 Id=Clip.Rig;
    const bool InkTake=Id==2 && Clip.Single && FParse::Param(FCommandLine::Get(),TEXT("InkSkirt"));
    const TCHAR* Title=InkTake?TEXT("Ink"):FAsterMotionClip::Label(Id);
    if(!Frame)
    {
        bChromaStudio=true;bLegacy=false;SilkMode=2;SilkRecipe=0;Orbit=0;Elev=0;
        SetInk(0);SetAO(4);ShadowMode(0);
        const int32 Choice[]={5,5,4,6,7};
        SilkView(Choice[Id]);
        for(auto& Entry:Practicals)if(Entry.IsValid())Entry->SetAttenuationRadius(465.f);
        auto Lamp=[&](int32 K,FVector P,FLinearColor Swatch,float Energy)
        {
            auto* Item=Practicals[K].Get();
            Item->GetOwner()->SetActorLocation(Stage+P);
            Item->SetLightColor(Swatch);
            Item->SetIntensity(Energy);Item->SetVisibility(true);
        };
        if(Id<=2)Stage+=FVector(61.,-155.,0.);
        if(Id==1)
        {
            SunAlt=58.f;SunAz=239.f;
            const FVector ToSun=FRotator(SunAlt,SunAz+180.f,0.f).Vector();
            Sun->SetActorRotation((-ToSun).Rotation());
            auto* Solar=Sun->FindComponentByClass<UDirectionalLightComponent>();
            Solar->SetLightSourceAngle(.58f);
            Solar->SetIntensity(6.2f);
            Solar->SetLightColor(FLinearColor(1.f,.853f,.681f));
            if(SkyMat)SkyMat->SetVectorParameterValue(TEXT("SolarAxis"),FLinearColor(ToSun.X,ToSun.Y,ToSun.Z,1.f));
            auto* Trunk=LoadObject<UStaticMesh>(nullptr,TEXT("/Game/Coast11/SM_GroveTree.SM_GroveTree"));
            auto* Leaves=LoadObject<UMaterialInterface>(nullptr,TEXT("/Game/Coast11/MI_GroveTree.MI_GroveTree"));
            if(!Trunk || !Leaves){Fatal(TEXT("Grove"));return;}
            // The foreground crowns use the same branch and leaf geometry.
            // Show only their dynamic shadows to keep the tracking shot clear.
            for(FVector Base:{FVector(-158.,-197.,0.),FVector(-158.,167.,0.),FVector(-158.,510.,0.),
                FVector(252.,173.,0.),FVector(291.,621.,0.)})
            {
                auto* Tree=GetWorld()->SpawnActor<AStaticMeshActor>();
                const bool Fore=Base.X>0.;
                if(Base.X==252.)Filter13=Tree;
                else Plants13.Add(Tree);
                auto* Grove=Tree->GetStaticMeshComponent();
                Grove->SetMobility(EComponentMobility::Movable);
                Grove->SetCollisionEnabled(ECollisionEnabled::NoCollision);
                Grove->SetStaticMesh(Trunk);
                Grove->SetMaterial(0,Leaves);
                Tree->SetActorLocationAndRotation(Stage+Base,FRotator(0.,Base.Y,0.));
                Tree->SetActorScale3D(FVector(Fore?.81:.61));
                if(Fore){Grove->SetCastShadow(true);Grove->SetCastHiddenShadow(true);Grove->SetHiddenInGame(true);}
            }
        }
        if(Id==3)
        {
            if(!bCrowdRoom){BuildDayroom(Threshold);bCrowdRoom=true;}
            Stage=Threshold+FVector(-31.,-513.,0.);
            auto* Solar=Sun->FindComponentByClass<UDirectionalLightComponent>();
            Solar->SetIntensity(0.f);Solar->SetVisibility(false);
            Preset=0;SetMoment(5);Version(false);
            Solar->SetIntensity(0.f);Solar->SetVisibility(false);
            Dome->SetIntensity(.216f);
            Lamp(0,FVector(92.,-76.,159.),FLinearColor(1.f,.548f,.335f),106.f);
            Lamp(1,FVector(108.,164.,171.),FLinearColor(1.f,.681f,.43f),97.f);
            Lamp(2,FVector(162.,318.,164.),FLinearColor(1.f,.58f,.33f),136.f);
        }
        if(Id==4)
        {
            // Leave room for both the 3.84 m move and the tracking camera
            // before reaching the row of light posts at +345 cm.
            Stage+=FVector(0.,-98.,0.);
            Lamp(1,FVector(45.,154.,160.),FLinearColor(.067f,.568f,1.f),149.f);
            Lamp(2,FVector(51.,-137.,154.),FLinearColor(1.f,.055f,.194f),110.f);
            Lamp(0,FVector(185.,385.,172.),FLinearColor(1.f,.046f,.24f),110.f);
        }
        RefreshMeter();ResetCrowd();
        Hero->SetMorphTarget(TEXT("Blink_L"),0.f);
        Hero->SetMorphTarget(TEXT("Blink_R"),0.f);
        Clip.Directory=FPaths::ConvertRelativePathToFull(FPaths::ProjectSavedDir()/TEXT("MotionLab")/Clip.OutputGroup/Title);
        if(!Live && !IFileManager::Get().MakeDirectory(*Clip.Directory,true)){Fatal(TEXT("Output folder"));return;}
        Samples=TEXT("frame,time,cx,cy,cz,yaw,pitch,fov,exposure,hx,hy,hz,head_yaw,head_pitch,hand_l_z,hand_r_z,ankle_l_z,ankle_r_z,hip_z,root_x,root_y,mix,beam,key,fill,night,neon,owner\n");
        if(!Live){Clip.Cursor=0.;Clip.Seek=0;}
        UE_LOG(LogTemp,Display,TEXT("MOTION_SCENE %s"),Title);
    }
    // The animation proxy snapshots bone transforms at the next PreUpdate.
    // Submit the next skeletal sample now, render and measure the current one.
    const int32 Warmup=Clip.Probe?78:170;
    const int32 Offset=Frame-Warmup;
    if(Clip.Seek>=Total && !Live)
    {
        if(!Clip.Png.Drain()){Fatal(TEXT("Incomplete PNG output"));return;}
        if(Clip.Png.Handle.IsValid())
        {
            if(Clip.Png.Written!=Total){Fatal(TEXT("Wrong PNG count"));return;}
            UE_LOG(LogTemp,Display,TEXT("MOTION_SAVED %s %d"),Title,Clip.Png.Written);
            Clip.Png.Sent=Clip.Png.Written=0;
        }
        if(Clip.Single || ++Clip.Rig>=5)
        {
            UE_LOG(LogTemp,Display,TEXT("MOTION_DONE"));
            FPlatformMisc::RequestExit(false);return;
        }
        Frame=0;return;
    }
    const double Tick=Live?Clip.Cursor:Clip.Probe?double(2*FAsterMotionClip::Samples[Clip.Seek]):double(FMath::Max(0,Offset));
    const double Next=Live?(Clip.Playing?FMath::Fmod(Tick+Dt*60.,1320.):Tick):Clip.Probe?Tick:double(FMath::Max(0,Offset+1));
    const double T=Tick/60.;
    FVector P;float Yaw,Close,Happy;
    Clip.Read(Next,P,Yaw,Close,Happy,Posing.Get());
    Clip.Read(Tick,P,Yaw,Close,Happy,nullptr);
    Hero->GetOwner()->SetActorLocationAndRotation(Stage+P,FRotator(0.,Yaw,0.).Quaternion()*AzureRest);
    Expression(Close,Happy);
    Hero->SetCustomPrimitiveDataFloat(30,Close);
    Hero->SetCustomPrimitiveDataFloat(31,Close);
    auto Ease=[&](double A,double B){return FMath::SmoothStep(A,B,T);};
    const double Reach=Ease(7.08,8.15)*(1.-Ease(12.26,13.44));
    const double Hello=Ease(.48,1.95)*(1.-Ease(3.33,4.49));
    const double Pan=-8.+19.*Ease(.01,4.)-24.*Ease(4.12,7.22)+36.*Ease(7.40,10.6)-41.*Ease(10.83,13.56)+29.*Ease(14.83,16.82);
    const double Lean=Ease(13.36,14.41)*(1.-Ease(14.89,15.85));
    const double Push=FMath::Max(Reach,Hello*.68);
    const double H=86.+32.*Push-12.65*Lean-4.5*Ease(16.3,17.1);
    const double Fov=76.-28.*Push-3.*Lean;
    Aim(P+FVector(2.2+4.*Lean,-15.5*Ease(1.82,2.86)*(1.-Ease(3.94,4.84)),H),Pan,-2.-3.2*Lean,228.,Fov,Push>.5);
    auto* Camera=CastChecked<ACameraActor>(GetWorld()->GetFirstPlayerController()->GetViewTarget())->GetCameraComponent();
    auto& Post=Camera->PostProcessSettings;
    Post.DepthOfFieldFocalDistance=225.f;
    Post.DepthOfFieldFstop=6.4f;
    if(Id==1 && Filter13.IsValid())
    {
        Filter13->SetActorRotation(FRotator(2.12*FMath::Sin(T*.89),173.,1.85*FMath::Cos(T*1.31)));
    }
    MeterHero(Live?Dt:Fixed);
    if(Live){Clip.Cursor=Next;Frame=1;return;}
    const bool Snap=Offset>=0 && (Clip.Probe || Offset%2==0);
    if(Snap)
    {
        const int32 I=FMath::RoundToInt(Tick*.5);
        const FVector Loc=Camera->GetComponentLocation()-Stage;
        const auto Ang=Camera->GetComponentRotation();
        const FVector HeadPos=Hero->GetSocketLocation(Head)-Stage;
        const auto Face=(Hero->GetSocketQuaternion(Head)*StartHead.Inverse()).Rotator();
        auto Height=[&](const TCHAR* Name){return Hero->GetSocketLocation(FName(Name)).Z-Stage.Z;};
        Samples+=FString::Printf(TEXT("%d,%.6f,%.3f,%.3f,%.3f,%.3f,%.3f,%.4f,%.3f,%.3f,%.3f,%.3f,%.3f,%.3f,%.3f,%.3f,%.3f,%.3f,%.3f,%.3f,%.3f,%.6f,%.4f,%.4f,%.4f,%.5f,%.5f,%d\n"),
          I,T,Loc.X,Loc.Y,Loc.Z,Ang.Yaw,Ang.Pitch,Camera->FieldOfView,Post.AutoExposureBias,HeadPos.X,HeadPos.Y,HeadPos.Z,Face.Yaw,Face.Pitch,
          Height(TEXT("J_Bip_L_Hand")),Height(TEXT("J_Bip_R_Hand")),Height(TEXT("J_Bip_L_Foot")),Height(TEXT("J_Bip_R_Foot")),Height(TEXT("J_Bip_C_Hips")),P.X,P.Y,
          Reading.LocalMix,Reading.Beam,Reading.LocalPower,Reading.FillPower,Reading.Current,Reading.NeonShare,int32((uint32(Post.UserFlags)>>31)&1u));
        const FString TargetPNG=Clip.Directory/FString::Printf(TEXT("%04d.png"),I);
        if(Clip.Png.Handle.IsValid())Clip.Png.Expected=TargetPNG;
        FScreenshotRequest::RequestScreenshot(TargetPNG,false,false);
        if(I%60==0 || Clip.Probe)UE_LOG(LogTemp,Display,TEXT("MOTION_FRAME %s %d"),Title,I);
        ++Clip.Seek;
        if(Clip.Seek==Total)
        {
            if(!FFileHelper::SaveStringToFile(Samples,*(Clip.Directory/TEXT("track.csv")),FFileHelper::EEncodingOptions::ForceUTF8WithoutBOM))
            { Fatal(TEXT("Trace"));return; }
        }
        if(Clip.Probe && Clip.Seek<Total){Frame=Warmup-13;return;}
    }
    ++Frame;
}
