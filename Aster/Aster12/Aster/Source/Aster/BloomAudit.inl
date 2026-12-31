// Laseta uses the repainted control and pigment maps in Play and Crowd.
// Historical looks still use their original body, face and post combination.
void AAsterMode::ApplyBloom(USkeletalMeshComponent* Body)
{
    if(BloomLook==EBloomLook::Off || !Body || !Hero.IsValid() ||
       Body->GetSkeletalMeshAsset()!=Hero->GetSkeletalMeshAsset())return;
    const int32 Slot=Body->GetMaterialIndex(TEXT("LS_Skin"));
    const int32 FaceSlot=Body->GetMaterialIndex(TEXT("LS_Face"));
    auto* Petal=LoadObject<UMaterialInterface>(nullptr,TEXT("/Game/Bloom/MI_BloomPetal.MI_BloomPetal"));
    const bool Repaint=BloomLook==EBloomLook::Paint;
    const bool UseLayers=Repaint || BloomLook==EBloomLook::Layers;
    auto* Material=LoadObject<UMaterialInterface>(nullptr,Repaint?TEXT("/Game/Bloom/Paint/MI_BloomPaint.MI_BloomPaint"):
        UseLayers?TEXT("/Game/Bloom/Layers/MI_BloomLayers.MI_BloomLayers"):TEXT("/Game/Bloom/MI_BloomSkin.MI_BloomSkin"));
    // Historical comparisons keep their original post. Both variants share
    // the same painted skin, SDF face, Crowd layout and single blendable.
    const bool Balance=Repaint && !FParse::Param(FCommandLine::Get(),TEXT("BalanceOff"))
        && !FParse::Param(FCommandLine::Get(),TEXT("BloomPaint"));
    const bool Weave=Balance && !FParse::Param(FCommandLine::Get(),TEXT("WeaveOff"));
    // Optional indigo test. Use the same dye for both takes, including the control.
    const bool Indigo=Balance && FParse::Param(FCommandLine::Get(),TEXT("InkSkirt"));
    auto* BloomPost=LoadObject<UMaterialInterface>(nullptr,(Weave && bVeilLab)?
        TEXT("/Game/Veil/Post/MI_BloomInk.MI_BloomInk"):Weave?
        TEXT("/Game/Bloom/Weave/MI_BloomInk.MI_BloomInk"):Balance?
        TEXT("/Game/Bloom/Balance/MI_BloomInk.MI_BloomInk"):UseLayers?TEXT("/Game/Bloom/Layers/MI_BloomInk.MI_BloomInk"):TEXT("/Game/Bloom/MI_BloomInk.MI_BloomInk"));
    if(!Material || !BloomPost || !Petal || FaceSlot<0 || Slot<0 || !InkVolume.IsValid() || InkVolume->Settings.WeightedBlendables.Array.Num()!=1)
    {
        UE_LOG(LogTemp,Error,TEXT("BLOOM_FAILED missing materials or slot, rebuild Bloom first"));
        if(bBloomAudit)FPlatformMisc::RequestExitWithStatus(false,8);
        return;
    }
    UTexture* PaintMap=nullptr;
    UTexture* ContactMap=nullptr;
    if(Repaint)
    {
        Material->GetTextureParameterValue(FMaterialParameterInfo(TEXT("SkinControl")),PaintMap);
        Material->GetTextureParameterValue(FMaterialParameterInfo(TEXT("OutfitTouch")),ContactMap);
        if(!PaintMap || !ContactMap)
        {
            UE_LOG(LogTemp,Error,TEXT("BLOOM_FAILED repaint missing control or pigment"));
            if(bBloomAudit || bCrowdDemo)FPlatformMisc::RequestExitWithStatus(false,8);
            return;
        }
    }
    // Only replace Laseta's stock atlas. Respect user-supplied overrides on the same mesh.
    const int32 Pleat=Body->GetMaterialIndex(TEXT("LA_Pleats"));
    if((Weave || Indigo) && Pleat>=0)
    {
        auto* Existing=Body->GetMaterial(Pleat);
        const FString Name=GetNameSafe(Existing);
        if(Name==TEXT("MI_W06_LA_Pleats") || Name==TEXT("MI_Weave_Pleats") ||
           Name==TEXT("MI_Weave_Ink") || Name==TEXT("MI_Weave_InkBase"))
        {
            const TCHAR* Asset=Indigo?(Weave?
                TEXT("/Game/Bloom/Weave/MI_Weave_Ink.MI_Weave_Ink"):
                TEXT("/Game/Bloom/Weave/MI_Weave_InkBase.MI_Weave_InkBase")):
                TEXT("/Game/Bloom/Weave/MI_Weave_Pleats.MI_Weave_Pleats");
            auto* Skirt=LoadObject<UMaterialInterface>(nullptr,Asset);
            if(!Skirt)
            {
                UE_LOG(LogTemp,Error,TEXT("BLOOM_FAILED missing Weave skirt %s"),Asset);
                if(bMotionLab || bBloomAudit || bCrowdDemo)FPlatformMisc::RequestExitWithStatus(false,8);
                return;
            }
            Body->SetMaterial(Pleat,Skirt);
        }
    }
    UE_LOG(LogTemp,Display,TEXT("WEAVE_BIND hero=%d enabled=%d indigo=%d skirt=%s"),int(Body==Hero.Get()),
        int(Weave),int(Indigo),Pleat>=0?*GetNameSafe(Body->GetMaterial(Pleat)):TEXT("None"));
    Body->SetMaterial(Slot,Material);
    Body->SetMaterial(FaceSlot,Petal);
    if(Body==Hero.Get())InkVolume->Settings.WeightedBlendables.Array[0].Object=BloomPost;
    UE_LOG(LogTemp,Display,TEXT("BLOOM_BOUND hero=%d skin=%s face=%s control=%s paint=%s post=%s"),
        int(Body==Hero.Get()),*GetNameSafe(Body->GetMaterial(Slot)),*GetNameSafe(Body->GetMaterial(FaceSlot)),
        *GetNameSafe(PaintMap),*GetNameSafe(ContactMap),*BloomPost->GetPathName());
}
void AAsterMode::AuditBloom(float Dt)
{
    if(FScreenshotRequest::IsScreenshotRequested())return;
#if WITH_EDITOR
    if(FAssetCompilingManager::Get().GetNumRemainingAssets()>0 && Warm++<3200)return;
#endif
    struct FPlateBloom {const TCHAR* Name; int32 Rig; float Yaw,Pitch,Height,Range,Fov,Turn;};
    static constexpr FPlateBloom Shots[]={
        {TEXT("Wide"),8,-9,-2,116,207,39,0},
        {TEXT("Noon"),5,0,0,120,181,40,0},
        {TEXT("Side"),5,46,-3,119,182,41,19},
        {TEXT("Neck"),6,-22,0,136,110,40,-16},
        {TEXT("Halo"),4,26,1,118,192,40,4},
        {TEXT("Warm"),6,-12,-2,119,182,40,0},
        {TEXT("Neon"),7,0,0,120,185,40,0},
        {TEXT("NeonSide"),7,43,-4,125,158,40,9},
        {TEXT("Moon"),4,-28,-2,117,193,40,-5},
        {TEXT("Full"),4,8,1,90,281,53,0},
        {TEXT("Black"),12,0,0,120,185,40,0},
        {TEXT("Waist"),5,18,-4,99,109,43,4},
        {TEXT("Collar"),6,-29,-6,125,102,38,-12},
        {TEXT("Arm"),1,-37,1,113,123,39,-10},
        {TEXT("Legs"),5,27,-5,67,158,44,8},
        {TEXT("Breeze"),5,-19,-3,65,149,43,-7},
        {TEXT("LowSun"),5,-7,-1,118,180,39,-8}
    };
    const bool Live=FParse::Param(FCommandLine::Get(),TEXT("BloomLive"));
    const bool Repaint=BloomLook==EBloomLook::Paint;
    const bool ArchivePaint=Repaint && FParse::Param(FCommandLine::Get(),TEXT("BloomPaint"));
    const bool LayerPair=BloomLook==EBloomLook::Layers ||
        (BloomLook==EBloomLook::First && FParse::Param(FCommandLine::Get(),TEXT("BloomCompare")));
    const bool Before=BloomLook==EBloomLook::Off || (LayerPair && BloomLook==EBloomLook::First);
    const TCHAR* Track=Before?TEXT("Before"):TEXT("After");
    const TCHAR* SetName=Repaint?(ArchivePaint?TEXT("BloomPaint"):TEXT("BloomDefault")):
        (LayerPair?TEXT("BloomLayers"):TEXT("Bloom"));
    const FString Out=FPaths::ConvertRelativePathToFull(FPaths::ProjectSavedDir()/SetName/Track);
    const int32 Count=(Repaint || LayerPair)?UE_ARRAY_COUNT(Shots):11;
    if(!Phase && !Frame)
    {
        if(!bNightAvailable || !Hero.IsValid() || !Posing.IsValid() || !InkVolume.IsValid() ||
           Practicals.Num()<5 || (!Live && !IFileManager::Get().MakeDirectory(*Out,true)))
        { UE_LOG(LogTemp,Error,TEXT("BLOOM_FAILED fixture")); FPlatformMisc::RequestExitWithStatus(false,8);return; }
        Samples=TEXT("shot,sample,gpu_ms,draws,tris,exposure,fov,cx,cy,cz,yaw,pitch,head_yaw,night,local,beam,key,fill,neon,moon,crowd\n");
    }
    if(Live)
    {
        auto* PC=GetWorld()->GetFirstPlayerController();
        int32 Step=int32(PC->WasInputKeyJustPressed(EKeys::Right))-int32(PC->WasInputKeyJustPressed(EKeys::Left));
        if(Step){Phase=(Phase+Step+Count)%Count;Frame=0;}
        if(PC->WasInputKeyJustPressed(EKeys::SpaceBar))bLampCycle=!bLampCycle;
        if(bLampCycle)LampTime+=Dt;
    }
    if(Phase>=Count)
    {
        if(!FFileHelper::SaveStringToFile(Samples,*(Out/TEXT("perf.csv")),FFileHelper::EEncodingOptions::ForceUTF8WithoutBOM))
        {FPlatformMisc::RequestExitWithStatus(false,8);return;}
        UE_LOG(LogTemp,Display,TEXT("BLOOM_DONE %s %d"),Track,Count);
        FPlatformMisc::RequestExit(false);return;
    }
    const auto& S=Shots[Phase];
    // Reuse the live camera's orbit/elevation controls for a held-key sun sweep.
    if(!Frame)
    {
        bChromaStudio=true;bLegacy=false;SilkMode=2;SilkRecipe=0;Orbit=0;Elev=0;
        SetInk(0);SilkView(S.Rig);
        if(Phase==8||Phase==9)SetView(5);
        // Lower the directional key for two companion shots. Keep the same
        // lens/exposure policy and shadowing on the actor and the environment.
        if(Phase==15 || Phase==16)
        {
            // The Terrace roof blocks this grazing direction at street level.
            Stage.Z+=1620.;
            Hero->GetOwner()->SetActorLocation(Stage,false,nullptr,ETeleportType::TeleportPhysics);
            const FVector HorizonKey=FRotator(21.f,Phase==15?-29.f:32.f,0.f).Vector();
            Sun->SetActorRotation((-HorizonKey).Rotation());
            auto* Beam=Sun->FindComponentByClass<UDirectionalLightComponent>();
            Beam->SetIntensity(5.38f);
            Beam->SetLightColor(FLinearColor(1.f,.908f,.784f));
            if(SkyMat)SkyMat->SetVectorParameterValue(TEXT("SolarAxis"),FLinearColor(HorizonKey.X,HorizonKey.Y,HorizonKey.Z,1.f));
        }
        if(Phase==5)
        {
            Preset=0;SetMoment(5);Version(false);
            for(auto& L:Practicals)if(L.IsValid()){L->SetIntensity(0.f);L->SetVisibility(false);}
            auto* Key=Practicals[0].Get();
            Key->GetOwner()->SetActorLocation(Stage+FVector(69.,-57.,159.));
            Key->SetLightColor(FLinearColor(1.f,.54f,.32f)); Key->SetIntensity(109.f); Key->SetVisibility(true);
        }
        if(Phase!=0)Aim(FVector(2.,Phase==13?-12.:0.,S.Height),S.Yaw,S.Pitch,S.Range,S.Fov,S.Height>=130.f);
        if(Live)Orbit=Sun->GetActorRotation().Yaw;
        Expression(0.f,.13f);
        Hero->SetMorphTarget(TEXT("Blink_L"),0.f);
        // SilkView already restored the selected skin and post via SilkApply.
        UE_LOG(LogTemp,Display,TEXT("BLOOM_SET %s %s %s %s"),Track,S.Name,
            *GetNameSafe(Hero->GetMaterial(Hero->GetMaterialIndex(TEXT("LS_Skin")))),
            *GetNameSafe(InkVolume->Settings.WeightedBlendables.Array[0].Object.Get()));
    }
    if(Live && (Phase<5 || Phase>10))
    {
        auto* Controller=GetWorld()->GetFirstPlayerController();
        Elev=Controller->IsInputKeyDown(EKeys::L)?Elev+Dt:0.f;
        FRotator SkyDir=Sun->GetActorRotation();
        SkyDir.Yaw=Orbit+31.f*FMath::Sin(Elev*1.3f);
        Sun->SetActorRotation(SkyDir);
        const FVector Axis=-Sun->GetActorForwardVector();
        if(SkyMat)SkyMat->SetVectorParameterValue(TEXT("SolarAxis"),FLinearColor(Axis.X,Axis.Y,Axis.Z,1.f));
    }
    EyePose(S.Turn+(Live&&bLampCycle?24.f*FMath::Sin(LampTime*1.28f):0.f),0.f);
    MeterHero(Live?Dt:1.f/60.f);
    if(Live){Frame=1;return;}
    const int32 Ready=Phase==0 || Phase==10?206:156;
    if(Frame>=Ready-50 && Frame<Ready)
    {
        const auto* Cam=CastChecked<ACameraActor>(GetWorld()->GetFirstPlayerController()->GetViewTarget());
        const auto* C=Cam->GetCameraComponent();
        const auto& P=C->PostProcessSettings;
        const FVector V=Cam->GetActorLocation();
        const FRotator A=Cam->GetActorRotation();
        const FRotator H=(Hero->GetSocketQuaternion(Head)*StartHead.Inverse()).Rotator();
        Samples+=FString::Printf(TEXT("%s,%d,%.6f,%d,%d,%.4f,%.4f,%.4f,%.4f,%.4f,%.3f,%.3f,%.3f,%.5f,%.5f,%.5f,%.5f,%.5f,%.5f,%.5f,%d\n"),
            S.Name,Frame,FPlatformTime::ToMilliseconds(RHIGetGPUFrameCycles()),GNumDrawCallsRHI[0],GNumPrimitivesDrawnRHI[0],
            P.AutoExposureBias,C->FieldOfView,V.X,V.Y,V.Z,A.Yaw,A.Pitch,H.Yaw,Reading.Current,Reading.LocalMix,
            Reading.Beam,Reading.LocalPower,Reading.FillPower,Reading.NeonShare,Reading.MoonShare,int32((uint32(P.UserFlags)>>31)&1u));
    }
    if(Frame==Ready)FScreenshotRequest::RequestScreenshot(Out/(FString(S.Name)+TEXT(".png")),false,false);
    if(++Frame>Ready+4){++Phase;Frame=0;}
}
