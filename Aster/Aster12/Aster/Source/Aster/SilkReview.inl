// Aster Silk. Identical clocks, poses and lenses for all three tracks.
// The extra views reuse an unchanged Chroma rig and move only the camera.
namespace SilkTest
{
static constexpr const TCHAR* Names[]={TEXT("Canopy"),TEXT("Veranda"),TEXT("Mint"),TEXT("Lapis"),TEXT("Halo"),TEXT("Noon"),TEXT("Window"),TEXT("Neon"),TEXT("Wide"),TEXT("High"),TEXT("Profile"),TEXT("Back"),TEXT("Black"),TEXT("Torch")};
static constexpr int32 Route[]={0,1,2,3,4,5,6,7,8,0,5,5,9,10};
static constexpr const TCHAR* Stages[]={TEXT("Before"),TEXT("Preset"),TEXT("After")};
static constexpr const TCHAR* Recipes[]={TEXT("Pearl"),TEXT("Amber"),TEXT("Violet")};
static constexpr int32 Count=UE_ARRAY_COUNT(Names);
}
void AAsterMode::SilkApply()
{
    const int Slot=Hero->GetMaterialIndex(TEXT("LH_Hair"));
    const FString Name=FString(SilkMode==1?TEXT("MI_Tune_"):TEXT("MI_Ribbon_"))+SilkTest::Recipes[SilkRecipe];
    const FString Path=SilkMode==0?TEXT("/Game/Drake07/MI_EmberHorn.MI_EmberHorn"):FString::Printf(TEXT("/Game/Silk/%s.%s"),*Name,*Name);
    auto* Mat=LoadObject<UMaterialInterface>(nullptr,*Path);
    if(!Mat||Slot==INDEX_NONE)
    {
        UE_LOG(LogTemp,Error,TEXT("SILK material missing %s"),*Path);
        if(bCapture)FPlatformMisc::RequestExitWithStatus(false,6);
        return;
    }
    auto* Screen=LoadObject<UMaterialInterface>(nullptr,SilkMode==2?
        TEXT("/Game/Silk/MI_SilkInk.MI_SilkInk"):TEXT("/Game/Ink09/MI_Ink.MI_Ink"));
    if(!Screen || !InkVolume.IsValid() || InkVolume->Settings.WeightedBlendables.Array.Num()!=1)
    {
        UE_LOG(LogTemp,Error,TEXT("SILK missing portrait post"));if(bCapture)FPlatformMisc::RequestExitWithStatus(false,7);
        return;
    }
    if(SilkMode!=2)
    {
        Hero->SetCustomPrimitiveDataFloat(13,0.f);
        Reading.SunReady=false;
        for(TActorIterator<ACameraActor> It(GetWorld());It;++It)
            if(It->ActorHasTag(TEXT("View1")))It->GetCameraComponent()->PostProcessSettings.UserFlags&=~(1<<18);
    }
    InkVolume->Settings.WeightedBlendables.Array[0].Object=Screen;
    Hero->SetMaterial(Slot,Mat);
    if(BloomLook!=EBloomLook::Off)
    {
        if(SilkMode==2)ApplyBloom(Hero.Get());
        else
        {
            // Restore the stock skirt with the archived surfaces. Leave custom outfits alone.
            const int32 Pleats=Hero->GetMaterialIndex(TEXT("LA_Pleats"));
            if(Pleats!=INDEX_NONE && GetNameSafe(Hero->GetMaterial(Pleats)).StartsWith(TEXT("MI_Weave_")))
                Hero->SetMaterial(Pleats,Hero->GetSkeletalMeshAsset()->GetMaterials()[Pleats].MaterialInterface);
            for(const FName SlotName:{FName(TEXT("LS_Skin")),FName(TEXT("LS_Face"))})
            {
                const int32 BodySlot=Hero->GetMaterialIndex(SlotName);
                if(BodySlot!=INDEX_NONE)Hero->SetMaterial(BodySlot,Hero->GetSkeletalMeshAsset()->GetMaterials()[BodySlot].MaterialInterface);
            }
        }
    }
    UE_LOG(LogTemp,Display,TEXT("SILK applied %s"),*GetNameSafe(Hero->GetMaterial(Slot)));
}

void AAsterMode::SilkView(int32 Index)
{
    SilkScene=(Index+SilkTest::Count)%SilkTest::Count;
    bChroma=true;bPigment=true;
    ChromaView(SilkTest::Route[SilkScene]);
    if(SilkScene>=9 && SilkScene<=11)
    {
        const bool High=SilkScene==9, Profile=SilkScene==10;
        if(High && Plants13.Num() && Plants13[0].IsValid())
        {
            Plants13[0]->SetActorScale3D(FVector(.015,13.,12.));
            for(int k=1;k<=6 && k<Plants13.Num();++k)
                if(Plants13[k].IsValid())Plants13[k]->AddActorWorldOffset(FVector(0.,0.,-48.));
        }
        Aim(FVector(2.,0.,141.7),High?26.f:(Profile?-61.f:137.f),High?-17.f:(Profile?2.f:-11.f),High?96.f:(Profile?102.f:109.f),39.f,true);
        if(High)
        {
            auto* Top=CastChecked<ACameraActor>(GetWorld()->GetFirstPlayerController()->GetViewTarget());
            Top->GetCameraComponent()->PostProcessSettings.DepthOfFieldFstop=2.65f;
            Top->GetCameraComponent()->PostProcessSettings.DepthOfFieldFocalDistance=88.f;
        }
        Hero->SetMorphTarget(TEXT("Blink_L"),0.f);
        Expression(0.f,.12f);
    }
    SilkApply();
    auto* A=CastChecked<ACameraActor>(GetWorld()->GetFirstPlayerController()->GetViewTarget());
    auto* Camera=A->GetCameraComponent();
    const auto& P=Camera->PostProcessSettings;
    UE_LOG(LogTemp,Display,TEXT("SILK lens %s xyz=%s aim=%s fov=%.2f key=%s aperture=%.3f focus=%.2f ev=%.4f bloom=%.3f flags=%d"),SilkTest::Names[SilkScene],
        *A->GetActorLocation().ToString(),*A->GetActorRotation().ToString(),Camera->FieldOfView,*Sun->GetActorRotation().ToString(),
        P.DepthOfFieldFstop,P.DepthOfFieldFocalDistance,P.AutoExposureBias,P.BloomIntensity,P.UserFlags);
}
void AAsterMode::SilkCapture()
{
    if(FScreenshotRequest::IsScreenshotRequested())return;
    static constexpr int32 Check[]={0,1,3,5,9,10,11};
    const int Length=bQuick?UE_ARRAY_COUNT(Check):SilkTest::Count;
    int First=bSilkOnly?2:0;
    int N=bSilkOnly?1:bSilkParams?2:3;
    const int Extra=(bQuick||bSilkOnly||bSilkParams)?0:6;
    const bool Alternate=Phase>=Length*N;
    if(Phase>=Length*N+Extra)
    {
        UE_LOG(LogTemp,Display,TEXT("SILK COMPLETE %d"),Phase);EndTest();return;
    }
    if(!Frame)
    {
        SilkMode=First+Phase/Length;
        SilkRecipe=0;
        if(Alternate){SilkMode=2;SilkRecipe=1+(Phase-Length*N)/3;}
        const int I=Phase%Length;
        static constexpr int Other[]={0,3,5};
        SilkView(Alternate?Other[(Phase-Length*N)%3]:(bQuick?Check[I]:I));
    }
    ++Frame;
    const int At=Preset>=9?355:((Phase%Length)==0?238:159);
    if(Frame==At)
    {
        const TCHAR* Track=Alternate?SilkTest::Recipes[SilkRecipe]:SilkTest::Stages[SilkMode];
        const FString Folder=FPaths::ProjectSavedDir()/TEXT("Silk")/Track;
        IFileManager::Get().MakeDirectory(*Folder,true);
        const FString Label=SilkTest::Names[SilkScene];
        FScreenshotRequest::RequestScreenshot(FPaths::ConvertRelativePathToFull(Folder/(Label+TEXT(".png"))),false,false);
        UE_LOG(LogTemp,Display,TEXT("SILK plate %s %s"),Track,*Label);
    }
    if(Frame>At+5){Frame=0;++Phase;}
}
