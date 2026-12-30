// Aster Nocturne and local incident-light adaptation. No shot ID or
// review translation enters the controller. CPD12 = 0 means unmetered.
namespace NightStudy
{
struct FShot
{
    const TCHAR* Slug;
    int View, Lens;
    float Yaw, Pitch;
    float Azimuth=0.f, Altitude=0.f;
    bool DisableFringe=false;
};
// Identical Nocturne lighting in both takes. Only one face parameter changes.
static constexpr FShot FringeShots[]={
    {TEXT("Sun"),2,1,0,1.2f,2,35}, {TEXT("East"),2,1,-11,1.2f,66,26},
    {TEXT("West"),2,1,18,1.2f,-78,21}, {TEXT("Shade"),2,1,-3,1.2f,162,29},
    {TEXT("Profile"),2,1,34,1.2f,-132,24}, {TEXT("Dawn"),0,1,-11,1.2f},
    {TEXT("Night"),5,1,-7,1.2f}, {TEXT("Off"),2,1,-3,1.2f,162,29,true},
    {TEXT("Black"),9,1,0,1.2f}
};
static constexpr FShot Shots[]={
    {TEXT("Neon"),8,1,-8,0},{TEXT("NeonWide"),8,0,6,1},
    {TEXT("Night"),5,1,18,-2},{TEXT("NightWide"),5,0,8,2},
    {TEXT("Dawn"),0,1,24,0},{TEXT("Sunset"),4,1,36,-2},
    {TEXT("Window"),7,1,0,-2},{TEXT("Eaves"),6,1,6,-1},
    {TEXT("Noon"),2,1,11,-1},{TEXT("Black"),9,1,0,0},
    {TEXT("Torch"),10,1,0,0},{TEXT("TorchWide"),10,0,0,0}
};
}

void AAsterMode::EndPlay(const EEndPlayReason::Type Reason)
{
    if(bMeterStarted)StopDayMeter();
    Super::EndPlay(Reason);
}

void AAsterMode::RefreshMeter()
{
    MeterLights.Reset();
    for(TActorIterator<ALight> It(GetWorld());It;++It)
        if(auto* P=It->FindComponentByClass<UPointLightComponent>())MeterLights.Add(P);
    for(auto& P:Practicals)if(P.IsValid())MeterLights.AddUnique(P);
}

void AAsterMode::SelectNightMode(int32 Mode)
{
    NightMode=FMath::Clamp(Mode,0,2);
    Reading=FPortraitLight();
    ResetCrowd();
    RefreshMeter();
    UE_LOG(LogTemp,Display,TEXT("NOCTURNE MODE %d"),NightMode);
}

void AAsterMode::ApplyNocturne()
{
    auto* Cam=Cast<ACameraActor>(GetWorld()->GetFirstPlayerController()->GetViewTarget());
    if(!Cam || !Hero.IsValid())return;
    auto& Flags=Cam->GetCameraComponent()->PostProcessSettings.UserFlags;
    const bool Enabled=NightMode!=0 && bChroma && !bLegacy && SilkMode==2 && !(Flags&128);
    if(!(Flags&128))Flags=(Flags&~(1<<19))|(Enabled?(1<<19):0);
    Hero->SetCustomPrimitiveDataFloat(12,Enabled && NightMode==2?float(1+Reading.Step):0.f);
}

// The single-view fallback and the indexed path share the same light rules.
void AAsterMode::ResolvePortrait(FPortraitLight& S,float Dt,uint32 Bits,const FVector& Point,
    const FQuat& R,const FQuat& Root,TConstArrayView<TWeakObjectPtr<UPointLightComponent>> Lights,
    TFunctionRef<float(const FVector&,const FVector&)> Visible,float Fraction)
{
    auto* Key=Sun->FindComponentByClass<UDirectionalLightComponent>();
    const FVector BeamDir=-Sun->GetActorForwardVector();
    auto Value=[](const FLinearColor& C){return C.R*.2126f+C.G*.7152f+C.B*.0722f;};
    S.Lamp=0.f;
    float BluePool=0.f, RosePool=0.f;
    // Select one form light before measuring the adaptation weight. A
    // strong nearby practical can drive the dark adaptation weight to zero.
    TWeakObjectPtr<ULightComponent> Winner;
    FVector ToWinner=FVector::ForwardVector, DirectionSum=FVector::ZeroVector;
    FLinearColor WinnerTint=FLinearColor::White, SumTint=FLinearColor::Black;
    float WinnerRank=0.f, WinnerPower=0.f, SumPower=0.f;
    for(const auto& Entry:Lights)
    {
        const auto* Lamp=Entry.Get();
        if(!Lamp || !Lamp->GetVisibleFlag() || Lamp->Intensity<=.00001f)continue;
        const FVector Delta=Lamp->GetComponentLocation()-Point;
        const double Dist2=Delta.SizeSquared();
        const double Range2=FMath::Square(double(Lamp->AttenuationRadius));
        if(Dist2>=Range2 || Dist2<.01)continue;
        float Angle=1.f;
        float FluxToIntensity=(Lamp->IntensityUnits==ELightUnits::Lumens?1.f/(4.f*PI):1.f);
        if(const auto* Spot=Cast<USpotLightComponent>(Lamp))
        {
            const float Outer=FMath::Cos(FMath::DegreesToRadians(Spot->OuterConeAngle));
            const float Inner=FMath::Cos(FMath::DegreesToRadians(Spot->InnerConeAngle));
            const float Cone=float(FVector::DotProduct(-Delta.GetSafeNormal(),Lamp->GetForwardVector()));
            Angle=FMath::SmoothStep(Outer,FMath::Max(Inner,Outer+.0001f),Cone);
            if(Lamp->IntensityUnits==ELightUnits::Lumens)FluxToIntensity=1.f/FMath::Max(.05f,2.f*PI*(1.f-Outer));
        }
        if(Angle<=0.f || !Visible(Point,Lamp->GetComponentLocation()))continue;
        const float Tail=float(FMath::Square(1.-FMath::Square(Dist2/Range2)));
        const float Incident=Lamp->Intensity*Value(Lamp->GetLightColor())*Angle*Tail*FluxToIntensity;
        const float Facing=float(FVector::DotProduct(R.RotateVector(FVector::ForwardVector),Delta.GetSafeNormal()));
        S.Lamp+=Incident*float(10000./FMath::Max(Dist2,1600.))*(.34f+.66f*FMath::Max(0.f,Facing));
        // Reuse the measured cone, range and visibility. A side light is
        // allowed to win, but reserve the back light for softer accents.
        if(Incident>0.f)
        {
            const float Energy=Incident*float(10000./FMath::Max(Dist2,1600.));
            const FLinearColor Colour=Lamp->GetLightColor();
            const float Peak=FMath::Max3(Colour.R,Colour.G,Colour.B);
            const FLinearColor Hue=Colour/FMath::Max(.00001f,Peak);
            const float Rank=Energy*(.36f+.64f*FMath::SmoothStep(-.60f,.80f,Facing))
                *(S.LocalOwner.Get()==Lamp?1.23f:1.f);
            // Classify complementary coloured practicals by visible irradiance.
            // Neutral/warm keys and a lone blue screen cannot trigger this pair.
            BluePool+=Energy*FMath::SmoothStep(.24f,.72f,Hue.B-Hue.R);
            // Leave a gap between the lobes so one violet emitter can never count twice.
            RosePool+=Energy*FMath::SmoothStep(.33f,.78f,Hue.R-Hue.G)
                *FMath::SmoothStep(.005f,.114f,Hue.B-Hue.G)*(1.f-FMath::SmoothStep(0.f,.23f,Hue.B-Hue.R));
            SumTint+=Hue*Energy;
            DirectionSum+=Delta.GetSafeNormal()*Energy;
            SumPower+=Energy;
            if(Rank>WinnerRank)
            {
                Winner=Entry;
                WinnerRank=Rank;
                WinnerPower=Energy;
                ToWinner=Delta.GetSafeNormal();
                WinnerTint=Hue;
            }
        }
    }
    // Use the directional beam directly for the daylight veto. A moonlit
    // night still admits a warm key; bright open daylight is unchanged.
    const float SunKey=S.Beam*FMath::SmoothStep(-4.9f,.5f,SunAlt);
    // A very weak harbour lamp must not supplant visible moonlight.
    // Never promote the moon through a roof or in the daytime.
    const float MoonRank=SunAlt< -4.9f ? S.Beam*.90f : 0.f;
    if(MoonRank>.01f)
    {
        const auto MoonHue=Key->GetLightColor();
        if(MoonRank*(S.LocalOwner.Get()==Key?1.20f:1.f)>WinnerRank)
        {
            Winner=Key;
            WinnerPower=MoonRank;
            WinnerTint=MoonHue;
            // Borrow night-form's three-quarter treatment only for
            // back-facing moonlight, keeping the actual key on all lamps.
            // Keep the bounced moon direction in the torso frame. Head yaw
            // changes the sampled SDF, never the side from which light comes.
            const FQuat Basis=bAzureEnabled?Root:R;
            const FVector Front=Basis.RotateVector(FVector::ForwardVector);
            const FVector Right=Basis.RotateVector(FVector::RightVector);
            const float Back=FMath::SmoothStep(.04f,.66f,float(-FVector::DotProduct(BeamDir,Front)));
            const float Side=float(FVector::DotProduct(BeamDir,Right));
            const float SideBias=FMath::Clamp(Side/.20f,-1.f,1.f);
            FVector Bounced=(Front*.47+Right*SideBias+FVector::UpVector*.29).GetSafeNormal();
            ToWinner=FMath::Lerp(BeamDir,Bounced,double(Back)).GetSafeNormal();
            WinnerPower+=.36f*S.Sky*FMath::SmoothStep(.015f,.61f,Fraction);
        }
        const float MoonPower=Winner.Get()==Key?WinnerPower:MoonRank;
        SumTint+=MoonHue*MoonPower;
        DirectionSum+=(Winner.Get()==Key?ToWinner:BeamDir)*MoonPower;
        SumPower+=MoonPower;
    }
    const bool Eligible=Winner.IsValid() && WinnerPower>.0001f && SunKey<1.25f
        && bLocalKey && bChroma && !bLegacy && SilkMode==2 && !(Bits&128u);
    if(!Eligible)
    {
        S.LocalOwner.Reset();
        S.LocalMix=S.LocalPower=S.FillPower=0.f;
        S.LocalTint=S.FillTint=FLinearColor::White;
        S.LocalDir=FVector::ForwardVector;
        S.LocalTarget=S.LocalDir;
        S.FillDir=FVector::ZeroVector;
    }
    else
    {
        const bool ContinueKey=S.LocalOwner.IsValid();
        const float Remaining=FMath::Max(0.f,SumPower-WinnerPower);
        const FLinearColor Fill=Remaining>.0001f
            ?(SumTint-WinnerTint*WinnerPower)/Remaining:FLinearColor::White;
        const float Share=SumPower/FMath::Max(.0001f,SumPower+S.Sky*.4f+SunKey*.90f);
        const float Strength=FMath::SmoothStep(.023f,.32f,WinnerPower)
            *FMath::SmoothStep(.18f,.70f,Share)*(1.f-FMath::SmoothStep(.22f,1.25f,SunKey));
        const float Ease=ContinueKey?1.f-FMath::Exp(-Dt/.085f):1.f;
        const float EaseMix=S.Ready?1.f-FMath::Exp(-Dt/.072f):1.f;
        // Geodesic interpolation keeps two opposite lamps from cancelling.
        // Two unit-vector filters with a turn-rate limit. A change of
        // emitter cannot swing a sharp cheek edge across the face in a tick.
        auto Follow=[&](const FVector& From,const FVector& To,double MaxRadians)
        {
            if(!ContinueKey)return To;
            const FQuat Arc=FQuat::FindBetweenNormals(From,To);
            const double Alpha=FMath::Min(double(Ease),MaxRadians/FMath::Max(double(Arc.GetAngle()),1.e-6));
            return FQuat::Slerp(FQuat::Identity,Arc,Alpha).RotateVector(From).GetSafeNormal();
        };
        S.LocalTarget=Follow(S.LocalTarget,ToWinner,12.*Dt);
        S.LocalDir=Follow(S.LocalDir,S.LocalTarget,5.55*Dt);
        S.LocalTint=FMath::Lerp(S.LocalTint,WinnerTint,Ease);
        S.FillTint=FMath::Lerp(S.FillTint,Fill,Ease);
        // The residual field is a colour direction, not a second terminator.
        // Cancellation fades opposite fills rather than inventing a new key.
        FVector Residual=(DirectionSum-ToWinner*WinnerPower)/FMath::Max(.0001f,Remaining);
        S.FillDir=FMath::Lerp(S.FillDir,Residual.GetClampedToMaxSize(1.),double(Ease));
        S.LocalTint.A=S.FillTint.A=1.f;
        S.LocalPower=FMath::Lerp(S.LocalPower,WinnerPower,Ease);
        S.FillPower=FMath::Lerp(S.FillPower,Remaining,Ease);
        S.LocalMix=FMath::Lerp(S.LocalMix,Strength,EaseMix);
        S.LocalOwner=Winner;
    }

    // Two continuous masks. The moon is the actual winning directional key,
    // not a blue lamp. Keep both at zero for daylight and zero radiance.
    const float Pair=FMath::Min(BluePool,RosePool);
    const float Mixed=FMath::SmoothStep(.025f,.21f,Pair)
        *FMath::SmoothStep(.024f,.155f,Pair/FMath::Max(.001f,SumPower));
    const bool IsMoon=Eligible && Winner.Get()==Key;
    const float WeakMoon=IsMoon?(1.f-FMath::SmoothStep(.78f,1.32f,WinnerPower)):0.f;
    const float Smooth=S.Ready?1.f-FMath::Exp(-Dt/.092f):1.f;
    S.NeonShare=Eligible?FMath::Lerp(S.NeonShare,IsMoon?0.f:Mixed,Smooth):0.f;
    S.MoonShare=Eligible?FMath::Lerp(S.MoonShare,WeakMoon,Smooth):0.f;
    S.Lead=Eligible?(IsMoon?-2:Practicals.IndexOfByPredicate([&](const auto& P){return P.Get()==Winner.Get();})):-1;
}

void AAsterMode::ResolveExposure(FPortraitLight& S,float Dt,float Original)
{
    // Scene-relative illumination. A clipped surface estimate includes real GI,
    // normal response and shadows. Bound it to keep the lighting feedback stable.
    const float Probe=S.Beam+.92f*S.Sky+FMath::Min(5.f,S.Lamp);
    const float GPUBlend=S.GPU>=0.f?.54f*(1.f-FMath::SmoothStep(.05f,.31f,S.GPUAge)):0.f;
    const float Received=FMath::Lerp(Probe,FMath::Min(5.f,2.43f*FMath::Max(0.f,S.GPU)),GPUBlend);
    auto Decay=[&](float Seconds){return 1.f-FMath::Exp(-Dt/Seconds);};
    S.Irradiance=S.Ready?FMath::Lerp(S.Irradiance,Received,Decay(.072f)):Received;
    const float MeterGoal=FMath::Max(Original,1.f-FMath::SmoothStep(.50f,2.34f,S.Irradiance));
    if(!S.Ready || FMath::Abs(MeterGoal-S.Target)>.018f || MeterGoal==0.f || MeterGoal==1.f)S.Target=MeterGoal;
    const float Move=(S.Target-S.Current)*Decay(S.Target>S.Current?.188f:.139f);
    S.Current=S.Ready?S.Current+FMath::Clamp(Move,-2.40f*Dt,2.16f*Dt):S.Target;
    S.Ready=true;
    // A small Schmitt band prevents 1-code chatter while standing at a threshold.
    if(FMath::Abs(39.f*S.Current-S.Step)>.61f)
        S.Step=FMath::Clamp(FMath::RoundToInt(39.f*S.Current),0,39);
}

void AAsterMode::MeterHero(float Dt)
{
    if(!Sun.IsValid() || !Dome.IsValid())return;
    if(bCrowdEnabled && MeterCrowd(Dt))return;
    if(!Hero.IsValid())return;
    const FQuat R=(Hero->GetSocketQuaternion(Head)*StartHead.Inverse()).GetNormalized();
    const FVector Center=Hero->GetSocketLocation(Head)+R.RotateVector(FVector(2.10,0,11.70));
    if(bMeterStarted)SetDayMeterRoster(1,0);
    Dt=FMath::Clamp(Dt,.0001f,.1f);
    TArray<float> Values;
    const float HDR=bMeterStarted && ReadDayMeterRoster(Values,0) && Values.Num()==1?Values[0]:-1.f;
    const auto* MeterCam=Cast<ACameraActor>(GetWorld()->GetFirstPlayerController()->GetViewTarget());
    if(!MeterCam)return;
    const uint32 Bits=uint32(MeterCam->GetCameraComponent()->PostProcessSettings.UserFlags);
    const float Original=FMath::Max(FMath::SmoothStep(.025f,.86f,float((Bits>>10)&255u)/255.f),
                                     .34f*FMath::SmoothStep(.56f,1.f,float(Bits&63u)/63.f));
    auto* Key=Sun->FindComponentByClass<UDirectionalLightComponent>();
    const FVector BeamDir=-Sun->GetActorForwardVector();
    FCollisionQueryParams Query(SCENE_QUERY_STAT(AsterPortraitMeter),false);
    Query.AddIgnoredActor(Hero->GetOwner());
    if(MeterSkyShell.IsValid())Query.AddIgnoredActor(MeterSkyShell.Get());
    auto Visible=[&](const FVector& A,const FVector& B){
        return GetWorld()->LineTraceTestByChannel(A,B,ECC_Visibility,Query)?0.f:1.f;
    };
    auto Value=[](const FLinearColor& C){return C.R*.2126f+C.G*.7152f+C.B*.0722f;};
    const FVector Clusters[]={FVector(0,0,1),FVector(0,0,10),FVector(0,0,-12),
       FVector(0,0,-24),FVector(0,15,-18),FVector(0,-15,-18),FVector(0,9,-5),FVector(0,-9,-5)};
    {
        FPortraitLight& S=Reading;
        const FVector Point=Center;
        if(HDR>=0.f){S.GPU=HDR;S.GPUAge=0.f;}else S.GPUAge+=Dt;
        S.Beam=0.f;
        float HeadCoverage=0.f;
        if(Key->GetVisibleFlag() && Key->Intensity>.0001f)
        {
            float coverage=0.f;
            for(const auto& Offset:Clusters)
            {
                const FVector P=Point+R.RotateVector(Offset);
                coverage+=Visible(P,P+BeamDir*18000.);
            }
            HeadCoverage=coverage/float(UE_ARRAY_COUNT(Clusters));
            S.Beam=HeadCoverage*Key->Intensity*Value(Key->GetLightColor());
        }
        S.Sky=0.f;
        {
            // Cosine-weighted upper hemisphere. The sequence stays fixed in world space.
            for(int j=0;j<16;j++)
            {
                const double Z=FMath::Sqrt((j+.5)/16.);
                const double Radius=FMath::Sqrt(1.-Z*Z),A=j*2.39996323;
                const FVector Dir(Radius*FMath::Cos(A),Radius*FMath::Sin(A),Z);
                S.Sky+=Visible(Point,Point+Dir*6400.);
            }
            UpdateRimSun(Dt,HeadCoverage,S.Sky/16.f,BeamDir,Query);
            if(!bNightAvailable)return;
            S.Sky*=Dome->GetVisibleFlag()?Dome->Intensity*Value(Dome->GetLightColor())/16.f:0.f;
        }
        ResolvePortrait(S,Dt,Bits,Point,R,Hero->GetOwner()->GetActorQuat()*AzureRest.Inverse(),MeterLights,Visible,1.f);
        // Store a single, visible form direction on this mesh. Keep the light
        // classifier independent of the low-light compensation on CPD12.
        Hero->SetCustomPrimitiveDataVector3(9,S.LocalDir);
        float FormWeight=0.f, ArcWeight=0.f;
        if(InkVolume.IsValid() && InkVolume->Settings.WeightedBlendables.Array.Num()==1)
        {
            auto* Mid=Cast<UMaterialInstanceDynamic>(InkVolume->Settings.WeightedBlendables.Array[0].Object.Get());
            if(Mid)
            {
                if(S.LocalMix>0.f)
                    FormWeight=S.LocalMix*FMath::Clamp(Mid->K2_GetScalarParameterValue(TEXT("LanternStrength")),0.f,1.f);
                const float Neon=bAzureEnabled?S.NeonShare:0.f;
                const float Moon=bAzureEnabled?S.MoonShare:0.f;
                Mid->SetVectorParameterValue(TEXT("AzureMasks"),FLinearColor(Neon,Moon,0.f));
                if(Neon>.0001f && FormWeight>.0001f)
                    ArcWeight=FormWeight*Neon*FMath::Clamp(Mid->K2_GetScalarParameterValue(TEXT("NeonArc")),0.f,1.f);
                Mid->SetScalarParameterValue(TEXT("LocalShare"),S.LocalMix);
                Mid->SetScalarParameterValue(TEXT("KeyLux"),S.LocalPower);
                Mid->SetScalarParameterValue(TEXT("FillLux"),S.FillPower);
                Mid->SetVectorParameterValue(TEXT("KeyRGB"),S.LocalTint);
                Mid->SetVectorParameterValue(TEXT("FillRGB"),S.FillTint);
                Mid->SetVectorParameterValue(TEXT("FillAxis"),FLinearColor(S.FillDir.X,S.FillDir.Y,S.FillDir.Z));
                Mid->SetVectorParameterValue(TEXT("FormAxis"),FLinearColor(S.LocalDir.X,S.LocalDir.Y,S.LocalDir.Z));
            }
        }
        Hero->SetCustomPrimitiveDataFloat(14,FormWeight);
        Hero->SetCustomPrimitiveDataFloat(15,ArcWeight);
        ResolveExposure(S,Dt,Original);
    }
    ApplyNocturne();
}

void AAsterMode::CaptureNight()
{
    if(FScreenshotRequest::IsScreenshotRequested())return;
    const int32 ShotCount=bFringeStudy?UE_ARRAY_COUNT(NightStudy::FringeShots):UE_ARRAY_COUNT(NightStudy::Shots);
    if(NightFrame==ShotCount)
    {
        if(NightTrack)
        {
            UE_LOG(LogTemp,Display,TEXT("%s STILLS COMPLETE"),bFringeStudy?TEXT("FRINGE"):TEXT("NOCTURNE"));
            FPlatformMisc::RequestExit(false);
            return;
        }
        NightFrame=0;
        ++NightTrack;
        SelectNightMode(2);
    }
    const auto& S=bFringeStudy?NightStudy::FringeShots[NightFrame]:NightStudy::Shots[NightFrame];
    if(NightHeld==0)
    {
        Lens=S.Lens;
        Orbit=S.Yaw;
        Elev=S.Pitch;
        SetView(S.View);
        if(bFringeStudy)
        {
            Bangs(S.DisableFringe);
            if(S.Altitude>0.f)
            {
                // Keep the directed light tests out of the promenade's shadow.
                Stage.Z+=1620.;
                Hero->GetOwner()->SetActorLocation(Stage,false,nullptr,ETeleportType::TeleportPhysics);
                const FVector L=FRotator(S.Altitude,S.Azimuth,0.f).Vector();
                Sun->SetActorRotation((-L).Rotation());
                SkyMat->SetVectorParameterValue(TEXT("SolarAxis"),FLinearColor(L.X,L.Y,L.Z,1.f));
            }
            Aim(FVector(2.,0.,140.4),S.Yaw,S.Pitch,81.f,35.5f,true);
            const int32 Slot=Hero->GetMaterialIndex(TEXT("LS_Face"));
            auto* Face=Slot==INDEX_NONE?nullptr:Hero->CreateDynamicMaterialInstance(Slot);
            if(!Face)
            {
                UE_LOG(LogTemp,Error,TEXT("Missing LS_Face for fringe study"));
                FPlatformMisc::RequestExitWithStatus(false,3);
                return;
            }
            const FName DepthName(TEXT("FringeShadowDepth"));
            if(NightTrack==0) Face->SetScalarParameterValue(DepthName,1.f);
            else Face->ClearParameterValues(); // Read the serialized instance.
            UE_LOG(LogTemp,Display,TEXT("FRINGE VIEW %s %d depth=%.4f disable=%d"),
                S.Slug,NightTrack,Face->K2_GetScalarParameterValue(DepthName),int(S.DisableFringe));
        }
        Expression(0.f,.23f);
        EyePose(0.f,0.f);
    }
    MeterHero(1.f/60.f);
    if(++NightHeld<(Preset>=9?360:NightFrame==0?230:171))return;
    auto* Cam=CastChecked<ACameraActor>(GetWorld()->GetFirstPlayerController()->GetViewTarget());
    const auto& P=Cam->GetCameraComponent()->PostProcessSettings;
    const auto* Key=Sun->FindComponentByClass<UDirectionalLightComponent>();
    const TCHAR* Track=NightTrack?TEXT("After"):TEXT("Before");
    // Capture records identify the serialized material, not a transient MID name.
    const auto* Post=InkVolume->Settings.WeightedBlendables.Array[0].Object.Get();
    if(const auto* Runtime=Cast<UMaterialInstanceDynamic>(Post))Post=Runtime->Parent.Get();
    UE_LOG(LogTemp,Display,TEXT("NOCTURNE RIG %s %s camera=%s rotation=%s lens=%.3f focus=%.2f sun=%s lux=%.4f ev=%.4f bloom=%.4f hair=%s eye=%s post=%s"),
        Track,S.Slug,*Cam->GetActorLocation().ToString(),*Cam->GetActorRotation().ToString(),Cam->GetCameraComponent()->FieldOfView,
        P.DepthOfFieldFocalDistance,*Sun->GetActorRotation().ToString(),Key->Intensity,P.AutoExposureBias,P.BloomIntensity,
        *GetNameSafe(Hero->GetMaterial(Hero->GetMaterialIndex(TEXT("LH_Hair")))),*GetNameSafe(Hero->GetMaterial(InkIndex)),
        *GetNameSafe(Post));
    UE_LOG(LogTemp,Display,TEXT("NOCTURNE PLATE %s %s flags=%u weight=%.6f light=%.6f gpu=%.6f"),
        Track,S.Slug,uint32(P.UserFlags),(bFringeStudy || NightTrack)?float(Reading.Step)/39.f:0.f,Reading.Irradiance,Reading.GPU);
    FScreenshotRequest::RequestScreenshot(NightFolder/Track/(FString(S.Slug)+TEXT(".png")),false,false);
    NightHeld=0;
    ++NightFrame;
}

void AAsterMode::BeginCrossing()
{
    Lens=1;
    SetView(2);
    BuildDayroom(Threshold);
    const FVector ToSun=FRotator(50.,38.,0.).Vector();
    Sun->SetActorRotation((-ToSun).Rotation());
    auto* Key=Sun->FindComponentByClass<UDirectionalLightComponent>();
    Key->SetIntensity(5.25f);
    Key->SetLightColor(FLinearColor(1.f,.925f,.811f));
    Key->SetLightSourceAngle(1.35f);
    SkyMat->SetVectorParameterValue(TEXT("SolarAxis"),FLinearColor(ToSun.X,ToSun.Y,ToSun.Z,1.f));
    FVector Positions[]={FVector(-78.,-150.,167.),FVector(-78.,-353.,169.),FVector(-78.,-567.,174.),
                         FVector(149.,-468.,188.),FVector(123.,-398.,161.)};
    float Flux[]={8.f,12.f,13.f,1.2f,0.f};
    for(int i=0;i<5;i++)
    {
        auto* L=Practicals[i].Get();
        L->GetOwner()->SetActorLocation(Threshold+Positions[i]);
        if(i==3)L->GetOwner()->SetActorRotation((FVector(0.,-419.,119.)-Positions[i]).Rotation());
        L->SetAttenuationRadius(i<3?213.f:300.f);
        L->SetSourceRadius(8.f);
        L->SetLightColor(i<3?FLinearColor(1.f,.423f,.177f):FLinearColor(.34f,.579f,1.f));
        L->SetIntensity(Flux[i]);
        L->SetVisibility(true);
    }

    MoveCrossing(0.f);
    UE_LOG(LogTemp,Display,TEXT("NOCTURNE CROSS day=%.2f lux=%.3f fps=24"),Hour,Key->Intensity);
}

void AAsterMode::MoveCrossing(float Seconds)
{
    const float TravelIn=FMath::SmoothStep(.52f,4.84f,Seconds);
    const float TravelOut=FMath::SmoothStep(7.16f,11.48f,Seconds);
    const float Arc=TravelIn-TravelOut;
    DoorY=FMath::Lerp(332.f,-446.f,Arc);
    Stage=Threshold+FVector(0.,DoorY,0.);
    Hero->GetOwner()->SetActorLocation(Stage,false,nullptr,ETeleportType::TeleportPhysics);
    const float ReadingPulse=FMath::SmoothStep(5.f,5.66f,Seconds)*(1.f-FMath::SmoothStep(6.34f,7.f,Seconds));
    Practicals[4]->SetIntensity((bExtraLamp?1.f:ReadingPulse)*74.f);
    // Live head and eyelid animation over the same dolly track in both renders.
    EyePose(-6.f+12.f*Arc,1.9f*FMath::Sin(PI*Seconds/6.f));
    const float BlinkCycle=FMath::Fmod(Seconds+.81f,4.f);
    const float Close=FMath::SmoothStep(2.44f,2.526f,BlinkCycle)*(1.f-FMath::SmoothStep(2.558f,2.687f,BlinkCycle));
    Expression(Close,.21f);
    Aim(FVector(2.,0.,131.5),-11.f+15.f*Arc,1.f,163.f,43.5f,true);
    auto* Cam=CastChecked<ACameraActor>(GetWorld()->GetFirstPlayerController()->GetViewTarget());
    Cam->GetCameraComponent()->PostProcessSettings.DepthOfFieldFstop=4.25f;
}

void AAsterMode::TickCrossing(float Dt)
{
    if(!bCapture)
    {
        auto* PC=GetWorld()->GetFirstPlayerController();
        if(PC->WasInputKeyJustPressed(EKeys::N))SelectNightMode((NightMode+1)%3);
        if(PC->WasInputKeyJustPressed(EKeys::SpaceBar))bDoorFreeze=!bDoorFreeze;
        if(PC->WasInputKeyJustPressed(EKeys::H))bExtraLamp=!bExtraLamp;
        if(PC->WasInputKeyJustPressed(EKeys::R)){DoorTime=0.f;bDoorFreeze=false;bExtraLamp=false;SelectNightMode(2);}
        float Pan=float(PC->IsInputKeyDown(EKeys::Right))-float(PC->IsInputKeyDown(EKeys::Left));
        if(Pan!=0.f){bDoorFreeze=true;DoorTime=FMath::Clamp(DoorTime+Dt*Pan,0.f,11.99f);}
        if(!bDoorFreeze)DoorTime=FMath::Fmod(DoorTime+Dt,12.f);
        MoveCrossing(DoorTime);
        MeterHero(Dt);
        return;
    }
    if(FScreenshotRequest::IsScreenshotRequested())return;
    if(NightFrame>=288)
    {
        const FString Csv=NightFolder/(NightTrack?TEXT("After.csv"):TEXT("Before.csv"));
        if(!FFileHelper::SaveStringToFile(TraceCsv,*Csv,FFileHelper::EEncodingOptions::ForceUTF8WithoutBOM))
        {UE_LOG(LogTemp,Error,TEXT("Nocturne CSV write failed"));FPlatformMisc::RequestExitWithStatus(false,4);return;}
        if(NightTrack){UE_LOG(LogTemp,Display,TEXT("NOCTURNE MOTION COMPLETE"));FPlatformMisc::RequestExit(false);return;}
        NightFrame=0;
        ++NightTrack;
        SelectNightMode(2);
    }
    if(!NightHeld)
    {
        DoorTime=NightFrame/24.f;
        MoveCrossing(DoorTime);
        if(!NightFrame)TraceCsv=TEXT("frame,time,position,light,weight,gpu,beam,sky,lamp,readingLamp\n");
    }
    MeterHero(1.f/48.f);
    if(++NightHeld<(NightFrame?2:210))return;
    const float W=NightTrack?float(Reading.Step)/39.f:0.f;
    TraceCsv+=FString::Printf(TEXT("%d,%.6f,%.4f,%.5f,%.6f,%.5f,%.5f,%.5f,%.5f,%.3f\n"),NightFrame,DoorTime,DoorY,
        Reading.Irradiance,W,Reading.GPU,Reading.Beam,Reading.Sky,Reading.Lamp,Practicals[4]->Intensity);
    if(NightFrame%12==0)UE_LOG(LogTemp,Display,TEXT("NOCTURNE CROSS %d #%d y=%.2f light=%.3f weight=%.3f GPU=%.4f"),NightTrack,NightFrame,DoorY,Reading.Irradiance,W,Reading.GPU);
    const FString File=NightFolder/(NightTrack?TEXT("After"):TEXT("Before"))/FString::Printf(TEXT("%04d.png"),NightFrame);
    FScreenshotRequest::RequestScreenshot(File,false,false);
    NightHeld=0;
    ++NightFrame;
}
