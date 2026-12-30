// Aster Terrace has one featured character. Do not infer a sun mask from a
// bright window or from the Nocturne adaptation weight. Both can be misleading.
void AAsterMode::UpdateRimSun(float Dt,float HeadCoverage,float OpenSky,const FVector& BeamDir,
    const FCollisionQueryParams& Query)
{
    auto* Cam=Cast<ACameraActor>(GetWorld()->GetFirstPlayerController()->GetViewTarget());
    if(!Cam || !Hero.IsValid())return;
    auto& Flags=Cam->GetCameraComponent()->PostProcessSettings.UserFlags;
    Flags&=~(1<<18);
    auto ClearAccess=[&](){Hero->SetCustomPrimitiveDataFloat(13,0.f);Reading.SunReady=false;};
    if(!InkVolume.IsValid() || InkVolume->Settings.WeightedBlendables.Array.Num()!=1 || SilkMode!=2){ClearAccess();return;}
    auto& Bound=InkVolume->Settings.WeightedBlendables.Array[0].Object;
    UMaterialInstanceDynamic* Instance=Cast<UMaterialInstanceDynamic>(Bound.Get());
    if(!Instance)
    {
        auto* ParentMaterial=Cast<UMaterialInterface>(Bound.Get());
        if(!ParentMaterial || (ParentMaterial->GetName()!=TEXT("MI_SilkInk") && ParentMaterial->GetName()!=TEXT("MI_BloomInk"))){ClearAccess();return;}
        Instance=UMaterialInstanceDynamic::Create(ParentMaterial,InkVolume.Get());
        Bound=Instance;
    }
    auto& S=Reading;
    auto Coverage=[&](const FName* Bones,int32 Num)
    {
        float Sum=0.f;
        int32 Valid=0;
        for(int32 I=0;I<Num;++I)
        {
            if(Hero->GetBoneIndex(Bones[I])==INDEX_NONE)continue;
            const FVector P=Hero->GetSocketLocation(Bones[I]);
            Sum+=GetWorld()->LineTraceTestByChannel(P,P+BeamDir*18000.,ECC_Visibility,Query)?0.f:1.f;
            ++Valid;
        }
        return Valid?Sum/Valid:HeadCoverage;
    };
    static const FName Body[]={TEXT("J_Bip_C_Chest"),TEXT("J_Bip_C_Spine"),TEXT("J_Bip_C_Hips")};
    static const FName Wings[]={TEXT("LD_Wing02_L"),TEXT("LD_Wing02_R"),TEXT("LD_Wing03_L"),TEXT("LD_Wing03_R")};
    static const FName Tail[]={TEXT("LD_Tail02"),TEXT("LD_Tail05"),TEXT("LD_Tail09")};
    FVector3f Other=FVector3f::ZeroVector;
    const auto* Solar=Sun->FindComponentByClass<UDirectionalLightComponent>();
    const bool Active=Solar && Solar->GetVisibleFlag() && Solar->Intensity>.0001f;
    if(Active)
    {
        Other.X=Coverage(Body,UE_ARRAY_COUNT(Body));
        Other.Y=Coverage(Wings,UE_ARRAY_COUNT(Wings));
        Other.Z=Coverage(Tail,UE_ARRAY_COUNT(Tail));
    }
    // Only deny the artificial shadow reserve when every test is occluded.
    const bool Enclosed=Active && HeadCoverage==0.f && OpenSky==0.f && Other.IsZero();
    const bool Closed=Enclosed && !bLegacy && bChroma && !(Flags&((1<<7)|(1<<20)|(1<<21)));
    // Bit 18 enables decoding. CPD13 identifies only this receiver, so other
    // actors in the view keep their own main light and valid projected shadows.
    if(Closed)Flags|=1<<18;
    Hero->SetCustomPrimitiveDataFloat(13,Closed?1.f:0.f);
    const float Day=Active?FMath::SmoothStep(-4.9f,.5f,SunAlt):0.f;
    const float A=1.f-FMath::Exp(-Dt/.062f);
    auto Filter=[&](float Old,float Value)
    {
        const float Next=S.SunReady?FMath::Lerp(Old,Value,A):Value;
        return FMath::Abs(Next-Value)<.001f?Value:Next;
    };
    S.HeadSun=Filter(S.HeadSun,HeadCoverage*Day);
    for(int32 I=0;I<3;++I)S.PartSun[I]=Filter(S.PartSun[I],Other[I]*Day);
    S.SunReady=true;
    Instance->SetScalarParameterValue(TEXT("SunAccess"),S.HeadSun);
    Instance->SetVectorParameterValue(TEXT("PartAccess"),FLinearColor(S.PartSun.X,S.PartSun.Y,S.PartSun.Z));
}
