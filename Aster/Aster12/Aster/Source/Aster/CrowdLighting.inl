// The receiver table is indexed by stable one-based IDs. Slot zero is not a row
// that can be borrowed by another actor. Never wrap on exhaustion.
void AAsterMode::ClearReceiver(UMeshComponent* Mesh)
{
    if(!IsValid(Mesh))return;
    for(int32 K:{3,12,13,14,15})Mesh->SetCustomPrimitiveDataFloat(K,0.f);
}
int32 AAsterMode::RegisterCrowdCharacter(USkeletalMeshComponent* Mesh)
{
    if(!IsValid(Mesh))return 0;
    if(const int32* Existing=SlotMap.Find(Mesh))return *Existing;
    if(!bCrowdEnabled || Mesh->GetBoneIndex(Head)==INDEX_NONE ||
       (FreeSlots.IsEmpty() && Receivers.Num()>=4095))
    {
        ClearReceiver(Mesh);
        return 0;
    }
    for(auto& R:Receivers)R.Parts.Remove(Mesh);
    const int32 I=FreeSlots.IsEmpty()?Receivers.AddDefaulted():FreeSlots.Pop();
    Receivers[I].Mesh=Mesh;
    SlotMap.Add(Mesh,I+1);
    if(BloomLook!=EBloomLook::Off && Mesh!=Hero.Get())ApplyBloom(Mesh);
    Mesh->SetCustomPrimitiveDataFloat(3,float(I+1));
    ++LiveCount;++RosterEpoch;
    return I+1;
}
bool AAsterMode::BindCrowdPart(USkeletalMeshComponent* Mesh,UMeshComponent* Part)
{
    if(!IsValid(Part)||!IsValid(Mesh)||Part==Mesh)return false;
    const auto* Slot=SlotMap.Find(Mesh);
    if(!Slot)return false;
    for(auto& R:Receivers)
        if(R.Mesh.Get()==Part)return false;
    for(auto& R:Receivers)R.Parts.Remove(Part);
    Receivers[*Slot-1].Parts.Add(Part);
    Part->SetCustomPrimitiveDataFloat(3,float(*Slot));
    return true;
}
void AAsterMode::UnregisterCrowdCharacter(USkeletalMeshComponent* Mesh)
{
    int32 Slot=0;
    if(!SlotMap.RemoveAndCopyValue(Mesh,Slot))return;
    auto& R=Receivers[Slot-1];
    ClearReceiver(Mesh);
    for(auto Part:R.Parts)ClearReceiver(Part.Get());
    R=FReceiver();
    FreeSlots.Add(Slot-1);
    --LiveCount;++RosterEpoch;
}
void AAsterMode::SetupCrowd()
{
    const auto* Fmt=IConsoleManager::Get().FindConsoleVariable(TEXT("r.GBufferFormat"));
    bCrowdEnabled=Fmt && Fmt->GetInt()==1 && !FParse::Param(FCommandLine::Get(),TEXT("CrowdOff"));
    bFull=FParse::Param(FCommandLine::Get(),TEXT("CrowdFull"));
    bOwners=FParse::Param(FCommandLine::Get(),TEXT("CrowdIDs"));
    if(bCrowdEnabled)
    {
        RegisterCrowdCharacter(Hero.Get());
        for(TActorIterator<ASkeletalMeshActor> It(GetWorld());It;++It)
            if(It->ActorHasTag(TEXT("AsterCrowd")))RegisterCrowdCharacter(It->GetSkeletalMeshComponent());
    }
    UE_LOG(LogTemp,Display,TEXT("ASTER_CROWD_DEFAULT enabled=%d format=%d live=%d"),
        int(bCrowdEnabled),Fmt?Fmt->GetInt():-1,LiveCount);
}
void AAsterMode::ResetCrowd()
{
    if(!bCrowdEnabled)return;
    for(auto& R:Receivers)R.Light=FPortraitLight();
    ++RosterEpoch;Cursor=0;
}
bool AAsterMode::MeterCrowd(float Dt)
{
    auto* Cam=Cast<ACameraActor>(GetWorld()->GetFirstPlayerController()->GetViewTarget());
    if(!Cam || !InkVolume.IsValid())return false;
    auto& Flags=Cam->GetCameraComponent()->PostProcessSettings.UserFlags;
    const bool WasCrowd=(uint32(Flags)&(1u<<31))!=0;
    Flags=int32(uint32(Flags)&~(1u<<31));
    auto Fallback=[&]()
    {
        if(WasCrowd)
        {
            for(auto& R:Receivers)
            {
                ClearReceiver(R.Mesh.Get());
                for(auto Part:R.Parts)ClearReceiver(Part.Get());
            }
            ResetCrowd();
        }
        return false;
    };
    auto& Stack=InkVolume->Settings.WeightedBlendables.Array;
    if(!bChroma || bLegacy || SilkMode!=2 || Stack.Num()!=1 ||
       (uint32(Flags)&((1u<<29)|64u|128u))!=(1u<<29))return Fallback();
    auto* Mid=Cast<UMaterialInstanceDynamic>(Stack[0].Object.Get());
    if(!Mid)
    {
        auto* Parent=Cast<UMaterialInterface>(Stack[0].Object.Get());
        if(!Parent || (Parent->GetName()!=TEXT("MI_SilkInk") && Parent->GetName()!=TEXT("MI_BloomInk")))return Fallback();
        Mid=UMaterialInstanceDynamic::Create(Parent,InkVolume.Get());
        Stack[0].Object=Mid;
    }
    if(CrowdInstance.Get()!=Mid && !Mid->K2_GetTextureParameterValue(TEXT("CrowdBank")))return Fallback();
    for(auto It=SlotMap.CreateIterator();It;++It)
    {
        if(It.Key().IsValid())continue;
        auto& R=Receivers[It.Value()-1];
        for(auto Part:R.Parts)ClearReceiver(Part.Get());
        R=FReceiver();
        FreeSlots.Add(It.Value()-1);
        It.RemoveCurrent();--LiveCount;++RosterEpoch;
    }
    if(!LiveCount)return false;
    Flags=int32((uint32(Flags)|(1u<<31))&~(1u<<18));
    if(NightMode)Flags|=1<<19;else Flags&=~(1<<19);
    const uint32 Bits=uint32(Flags);
    const bool MeterOn=NightMode==2;
    ++ProbeFrame;
    Dt=FMath::Clamp(Dt,.0001f,.1f);
    const int32 N=Receivers.Num();
    SetDayMeterRoster(N,RosterEpoch);
    TArray<float> HDR;
    ReadDayMeterRoster(HDR,RosterEpoch);
    VisibleReadbacks=0; TraceCount=0;
    // Keep Nocturne's previous night/twilight response as the artistic minimum.
    const float Original=FMath::Max(FMath::SmoothStep(.025f,.86f,float((Bits>>10)&255u)/255.f),
                                     .34f*FMath::SmoothStep(.56f,1.f,float(Bits&63u)/63.f));
    auto* Key=Sun->FindComponentByClass<UDirectionalLightComponent>();
    const FVector BeamDir=-Sun->GetActorForwardVector();
    FCollisionQueryParams Query(SCENE_QUERY_STAT(AsterPortraitMeter),false);
    const float StrengthD=FMath::Clamp(Mid->K2_GetScalarParameterValue(TEXT("LanternStrength")),0.f,1.f);
    const float ArcD=FMath::Clamp(Mid->K2_GetScalarParameterValue(TEXT("NeonArc")),0.f,1.f);
    if(MeterSkyShell.IsValid())Query.AddIgnoredActor(MeterSkyShell.Get());
    if(!CrowdBank || CrowdBank->GetSizeY()<N+1)
    {
        const int32 Height=FMath::RoundUpToPowerOfTwo(uint32(FMath::Max(16,N+1)));
        CrowdBank=UTexture2D::CreateTransient(6,Height,PF_A32B32G32R32F);
        check(CrowdBank);
        CrowdBank->NeverStream=true; CrowdBank->SRGB=false; CrowdBank->Filter=TF_Nearest;
        CrowdBank->AddressX=TA_Clamp; CrowdBank->AddressY=TA_Clamp;
        CrowdBank->UpdateResource();
        CrowdInstance.Reset();
    }
    if(CrowdInstance.Get()!=Mid)
    {
        Mid->SetTextureParameterValue(TEXT("CrowdBank"),CrowdBank);
        CrowdInstance=Mid;
    }
    Mid->SetScalarParameterValue(TEXT("CrowdSlots"),float(N));
    Mid->SetScalarParameterValue(TEXT("CrowdDebug"),bOwners?1.f:0.f);
    BankData.SetNumZeroed((N+1)*6);
    // Filter the shared light list only once. Receiver traces are then range/angle culled.
    TArray<UPointLightComponent*,TInlineAllocator<16>> Active;
    for(const auto& Ref:MeterLights)
        if(auto* L=Ref.Get(); L && L->GetVisibleFlag() && L->Intensity>.00001f)Active.Add(L);
    auto Visible=[&](const FVector& A,const FVector& B){
        ++TraceCount;
        return GetWorld()->LineTraceTestByChannel(A,B,ECC_Visibility,Query)?0.f:1.f;
    };
    auto Value=[](const FLinearColor& C){return C.R*.2126f+C.G*.7152f+C.B*.0722f;};
    const FVector Clusters[]={FVector(0,0,1),FVector(0,0,10),FVector(0,0,-12),
       FVector(0,0,-24),FVector(0,15,-18),FVector(0,-15,-18),FVector(0,9,-5),FVector(0,-9,-5)};
    // Full Laseta probes: 8 head + 3 body + 4 wing + 3 tail + 16 sky + up to 8 lights.
    // Coarse probes: 2 head + 1 body + 2 wings + 1 tail + 3 sky + up to 8 lights.
    // Timestamped screen samples, light filtering and GPU table publishing still run every frame.
    const double CameraZ=Cam->GetCameraComponent()->GetComponentLocation().Z;
    const bool Fine=bFull || LiveCount<=5;
    const int32 PerRecipient=Fine?42:17;
    const int32 MaxProbes=bFull?N:FMath::Max(1,224/PerRecipient);
    int32 Probed=0, Next=Cursor%N;
    for(int32 Scan=0;Scan<N;++Scan)
    {
        const int32 I=(Scan+Cursor)%N;
        auto& Rec=Receivers[I];
        auto* Mesh=Rec.Mesh.Get();
        FVector4f* Row=BankData.GetData()+6*(I+1);
        if(!Mesh){FMemory::Memzero(Row,6*sizeof(FVector4f));continue;}
        FPortraitLight& S=Rec.Light;
        const FQuat R=(Mesh->GetSocketQuaternion(Head)*StartHead.Inverse()).GetNormalized();
        const FVector Point=Mesh->GetSocketLocation(Head)+R.RotateVector(FVector(2.10,0.,11.70));
        Rec.Head=Point;
        if(HDR.IsValidIndex(I) && HDR[I]>=0.f)
        {
            S.GPU=HDR[I];S.GPUAge=0.f;++VisibleReadbacks;
        }
        else S.GPUAge+=Dt;
        bool Update=Probed<MaxProbes;
        if(!bFull && S.Probed && !Mesh->WasRecentlyRendered(.33f) && S.GPUAge>.33f &&
            ((ProbeFrame+I)%16)!=0) Update=false;
        if(Update)
        {
            ++Probed;
            Next=(I+1)%N;
            Query.ClearIgnoredSourceObjects();
            Query.ClearIgnoredComponents();
            for(auto Part:Rec.Parts)if(Part.IsValid())Query.AddIgnoredComponent(Part.Get());
            Query.AddIgnoredActor(Mesh->GetOwner());
            if(MeterSkyShell.IsValid())Query.AddIgnoredActor(MeterSkyShell.Get());
            float head=0.f,sky=0.f;
            FVector3f Groups=FVector3f::ZeroVector;
            if(Key->GetVisibleFlag() && Key->Intensity>.0001f)
            {
                const int32 Count=Fine?8:2;
                for(int32 k=0;k<Count;++k)
                {
                    const auto Offset=Clusters[Fine?k:(k?7:6)];
                    const FVector P=Point+R.RotateVector(Offset);
                    head+=Visible(P,P+BeamDir*18000.)/Count;
                }
                static const FName Body[]={TEXT("J_Bip_C_Chest"),TEXT("J_Bip_C_Spine"),TEXT("J_Bip_C_Hips")};
                static const FName Wings[]={TEXT("LD_Wing02_L"),TEXT("LD_Wing02_R"),TEXT("LD_Wing03_L"),TEXT("LD_Wing03_R")};
                static const FName Tail[]={TEXT("LD_Tail05"),TEXT("LD_Tail02"),TEXT("LD_Tail09")};
                auto Fraction=[&](const FName* Bones,int32 Num)
                {
                    int32 Valid=0;
                    float Sum=0.f;
                    for(int32 J=0;J<Num;++J)
                    {
                        if(Mesh->GetBoneIndex(Bones[J])==INDEX_NONE)continue;
                        const FVector P=Mesh->GetSocketLocation(Bones[J]);
                        Sum+=Visible(P,P+BeamDir*18000.);++Valid;
                    }
                    return Valid?Sum/Valid:head;
                };
                Groups=FVector3f(Fraction(Body,Fine?3:1),Fraction(Wings,Fine?4:2),Fraction(Tail,Fine?3:1));
            }
            if(Dome->GetVisibleFlag() && Dome->Intensity>0.f)
            {
                const int32 Hemi=Fine?16:3;
                for(int32 j=0;j<Hemi;++j)
                {
                    const double Z=FMath::Sqrt((j+.5)/Hemi), Radius=FMath::Sqrt(1.-Z*Z), Az=j*2.39996323;
                    sky+=Visible(Point,Point+FVector(Radius*FMath::Cos(Az),Radius*FMath::Sin(Az),Z)*6400.)/Hemi;
                }
            }
            float Response=S.Probed?1.f-FMath::Exp(-Dt*FMath::Max(1.f,float(LiveCount)/MaxProbes)/.057f):1.f;
            S.Cover=FMath::Lerp(S.Cover,head,Response);
            S.Visibility=FMath::Lerp(S.Visibility,Groups,Response);
            S.DomeOpen=FMath::Lerp(S.DomeOpen,sky,Response);
            if(S.Cover<.001f)S.Cover=0.f;
            for(int J=0;J<3;++J)if(S.Visibility[J]<.001f)S.Visibility[J]=0.f;
            if(S.DomeOpen<.001f)S.DomeOpen=0.f;
            S.Nearby.Reset();
            // Retain the most relevant candidates by incident power, not the light's creation index.
            TArray<TPair<float,UPointLightComponent*>,TInlineAllocator<16>> Ranks;
            for(auto* L:Active)
            {
                const FVector D=L->GetComponentLocation()-Point;
                const double Q=D.SizeSquared();
                const double R2=double(L->AttenuationRadius)*L->AttenuationRadius;
                if(Q>=R2 || Q<.01)continue;
                if(auto* Spot=Cast<USpotLightComponent>(L))
                    if(FVector::DotProduct(-D.GetSafeNormal(),Spot->GetForwardVector())<
                        FMath::Cos(FMath::DegreesToRadians(Spot->OuterConeAngle)))continue;
                float Rank=L->Intensity*Value(L->GetLightColor())*float(FMath::Square(1.-Q/R2)/FMath::Max(Q,1600.));
                Ranks.Emplace(Rank,L);
            }
            if(!bFull && Ranks.Num()>8)Ranks.Sort([](const auto& X,const auto& Y){return X.Key>Y.Key;});
            for(int32 k=0;k<Ranks.Num() && (bFull || k<8);++k)
            {
                auto* L=Ranks[k].Value;
                if(Visible(Point,L->GetComponentLocation()))S.Nearby.Add(L);
            }
            S.Probed=true;
        }
const float HeadVisibility=S.Cover;
        const bool ActiveSun=Key->GetVisibleFlag() && Key->Intensity>.0001f;
        S.Beam=ActiveSun?HeadVisibility*Key->Intensity*Value(Key->GetLightColor()):0.f;
        S.Sky=Dome->GetVisibleFlag()?S.DomeOpen*Dome->Intensity*Value(Dome->GetLightColor()):0.f;
        const FQuat Root=(Mesh->GetOwner()->GetActorQuat()*AzureRest.Inverse()).GetNormalized();
        ResolvePortrait(S,Dt,Bits,Point,R,Root,S.Nearby,[](const FVector&,const FVector&){return true;},HeadVisibility);
        ResolveExposure(S,Dt,Original);
        const float Day=ActiveSun?FMath::SmoothStep(-4.9f,.5f,SunAlt):0.f;
        const float EaseSun=S.SunReady?1.f-FMath::Exp(-Dt/.062f):1.f;
        S.HeadSun=FMath::Lerp(S.HeadSun,Day*HeadVisibility,EaseSun);
        S.PartSun=FMath::Lerp(S.PartSun,S.Visibility*Day,EaseSun);
        S.SunReady=true;
        const bool Closed=S.Probed && ActiveSun && S.Cover==0.f && S.DomeOpen==0.f &&
            S.Visibility.IsZero() && !(Bits&((1<<20)|(1<<21)));
        if(Closed)Flags|=1<<18;
        const float Neon=bAzureEnabled?S.NeonShare:0.f;
        const float Moon=bAzureEnabled?S.MoonShare:0.f;
        const float Form=S.LocalMix*StrengthD;
        auto Send=[&](UMeshComponent* Part)
        {
            Part->SetCustomPrimitiveDataVector3(0,Point);
            Part->SetCustomPrimitiveDataFloat(3,float(I+1));
            Part->SetCustomPrimitiveDataVector3(9,S.LocalDir);
            Part->SetCustomPrimitiveDataFloat(12,MeterOn?float(1+S.Step):0.f);
            Part->SetCustomPrimitiveDataFloat(13,Closed?1.f:0.f);
            Part->SetCustomPrimitiveDataFloat(14,Form);
            Part->SetCustomPrimitiveDataFloat(15,Form*Neon*ArcD);
            Part->SetCustomPrimitiveDataVector3(16,R.RotateVector(FVector::ForwardVector));
            Part->SetCustomPrimitiveDataVector3(20,R.RotateVector(-FVector::RightVector));
        };
        Send(Mesh);
        if(!Rec.Parts.IsEmpty())
        {
            Rec.Parts.RemoveAll([](const auto& Part){return !Part.IsValid();});
            for(auto Part:Rec.Parts)
            {
                Send(Part.Get());
                const auto& Data=Mesh->GetCustomPrimitiveData().Data;
                for(int K:{28,29,30,31})
                    if(Data.IsValidIndex(K))Part->SetCustomPrimitiveDataFloat(K,Data[K]);
            }
        }
        if(Mesh==Hero.Get())Reading=S;
        Row[0]=FVector4f(S.LocalTint.R,S.LocalTint.G,S.LocalTint.B,S.LocalPower);
        Row[1]=FVector4f(S.FillTint.R,S.FillTint.G,S.FillTint.B,S.FillPower);
        Row[2]=FVector4f(FVector3f(S.LocalDir),S.LocalMix);
        // Weave uses two spare scalars in the existing six-texel receiver record.
        // Relative height follows this actor through crouches and world-origin changes.
        const double BaseZ=Mesh->GetComponentLocation().Z;
        Row[3]=FVector4f(FVector3f(S.FillDir),float(Point.Z-BaseZ));
        Row[4]=FVector4f(Neon,Moon,float(BaseZ-CameraZ),
            MeterOn?float(S.Step)/39.f:-1.f);
        Row[5]=FVector4f(S.HeadSun,S.PartSun.X,S.PartSun.Y,S.PartSun.Z);
    }
    Cursor=Next;
    check(bFull || TraceCount<=224);
    const uint32 Pitch=6*sizeof(FVector4f);
    // One render-thread upload for the populated prefix. Keep the source alive until consumption.
    auto* Bytes=static_cast<uint8*>(FMemory::Malloc(BankData.Num()*sizeof(FVector4f)));
    FMemory::Memcpy(Bytes,BankData.GetData(),BankData.Num()*sizeof(FVector4f));
    auto* Region=new FUpdateTextureRegion2D(0,0,0,0,6,N+1);
    CrowdBank->UpdateTextureRegions(0,1,Region,Pitch,sizeof(FVector4f),Bytes,
        [](uint8* Ptr,const FUpdateTextureRegion2D* Rect){FMemory::Free(Ptr);delete Rect;});
    return true;
}
