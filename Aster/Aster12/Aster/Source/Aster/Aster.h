#pragma once
#include "CoreMinimal.h"
#include "GameFramework/GameModeBase.h"
#include "Animation/AnimInstance.h"
#include "Aster.generated.h"

class UMaterialInterface;
class ADirectionalLight;
class APostProcessVolume;
class ACameraActor;
class USkeletalMeshComponent;

UCLASS(Transient)
class UTailPreviewAnim : public UAnimInstance
{
    GENERATED_BODY()
public:
    float Curl=0.f;
    bool bTailValid=false;
    TArray<TPair<int32,FTransform>> WalkBones;
    int32 MeshIds[12]{};
    FQuat Steps[12];
    int32 TurnIds[2]={INDEX_NONE,INDEX_NONE};
    FQuat TurnBasis[2]={FQuat::Identity,FQuat::Identity};
    FQuat Turn[2]={FQuat::Identity,FQuat::Identity};
    virtual FAnimInstanceProxy* CreateAnimInstanceProxy() override;
    virtual void DestroyAnimInstanceProxy(FAnimInstanceProxy* Proxy) override;
};

UCLASS()
class AAsterMode : public AGameModeBase
{
    GENERATED_BODY()
public:
    AAsterMode();
    virtual void BeginPlay() override;
    virtual void EndPlay(const EEndPlayReason::Type Reason) override;
    virtual void Tick(float DeltaSeconds) override;
    // Laseta uses one receiver across all slots. Child meshes can share that receiver.
    int32 RegisterCrowdCharacter(USkeletalMeshComponent* Mesh);
    bool BindCrowdPart(USkeletalMeshComponent* Mesh,class UMeshComponent* Part);
    void UnregisterCrowdCharacter(USkeletalMeshComponent* Mesh);
    void RefreshMeter();
private:
    TWeakObjectPtr<ADirectionalLight> Sun;
    TWeakObjectPtr<USkeletalMeshComponent> Hero;
    FRotator Morning;
    FQuat StartHead;
    int32 Phase=0, Frame=0, Warm=0;
    bool bNoSDF=false;
    bool bCapture=false, bBench=false, bBypass=false, bQuick=false;
    FString Samples;
    void Shot(int32 Index);
    void Shade(bool bOff);
    int32 AOMode=4, LastAO=4;
    int32 Preset=0;
    bool bLegacy=false,bNoDiffuse=false;
    int32 Study=4,Lens=0;
    float Travel=0.f;
    FVector Stage=FVector::ZeroVector;
    float Orbit=0.f, Elev=0.f;
    FString ShotName;
    TArray<TWeakObjectPtr<class UPointLightComponent>> Practicals;
    void Compose();
    void Version(bool Old);
    void Relight();
    void InstallLights();
    bool bPlainSkin=false, bBangsOff=false, bEyeOff=false, bReel=false;
    int32 ReelFrame=0, Repeats=0;
    void Reel();
    bool bEyeMovie=false,bEyeStill=false,bEyePilot=false;
    float TestYaw=0.f, TestPitch=0.f, TestDistance=0.f;
    void UseEye(bool Legacy);
    void EyeSequence();
    bool bChromaStudio=false, bChroma=false, bPigment=true, bPure=false;
    int32 CMode=0, CScene=0;
    TWeakObjectPtr<class AStaticMeshActor> Filter13;
    TArray<TWeakObjectPtr<class AStaticMeshActor>> Plants13;
    bool bSilk=false,bSilkParams=false,bSilkOnly=false;
    int32 SilkScene=0,SilkMode=2,SilkRecipe=0;
    void SilkView(int32 Index);
    void SilkCapture();
    void AuditBacklight();
    void RestoreLocalLighting();
    void AuditLamps(float Dt);
    void AuditAzure(float Dt);
    enum class EBloomLook : uint8 { Off, First, Layers, Paint };
    EBloomLook BloomLook=EBloomLook::Off;
    bool bBloomAudit=false;
    void ApplyBloom(USkeletalMeshComponent* Body);
    void AuditBloom(float Dt);
    bool bMotionLab=false;
    TSharedPtr<struct FAsterMotionClip> MotionClip;
    void TickMotion(float Dt);
    bool bAzureAudit=false,bAzureEnabled=true;
    FQuat AzureRest=FQuat::Identity;
    int32 LampChoice=0;
    bool bLampCycle=false;
    float LampTime=0.f;
    TArray<TWeakObjectPtr<AActor>> LampWalls;
    bool bLampLab=false,bLocalKey=true;
    void UpdateRimSun(float Dt,float HeadCoverage,float OpenSky,const FVector& BeamDir,const struct FCollisionQueryParams& Query);
    void SilkApply();
    void ChromaView(int32 Index);
    void ChromaToggle();
    void ChromaCapture();
    bool bChromaFilm=false;
    FVector ScreenOrigin13=FVector::ZeroVector;
    void ChromaSweep();
    void EyePose(float Yaw,float Pitch);
    void EyeLog(int32 Index);
    UPROPERTY() TObjectPtr<UMaterialInterface> ModernEye;
    UPROPERTY() TObjectPtr<UMaterialInterface> OriginalEye;
    bool bDry=false, bPlain=false;
    int32 InkIndex=INDEX_NONE;
    UPROPERTY() TObjectPtr<UMaterialInterface> Ink;
    void Veil(bool Value);
    TWeakObjectPtr<APostProcessVolume> InkVolume;
    int32 InkMode=0;
    int32 InkWidth=8;
    void SetInk(int32 Mode);
    void InitTailPose();
    void CurlTo(float Amount);
    float Goal=1.f;
    TWeakObjectPtr<UTailPreviewAnim> Posing;
    void SetAO(int32 Mode);
    void SetView(int32 Look);
    void Bangs(bool Value);
    void Expression(float Blink,float Smile);
    int32 MergeMode=0;
    void ShadowMode(int32 Mode);
    void SetupPhase();
    UPROPERTY() TObjectPtr<class UMaterialInstanceDynamic> SkyMat;
    UPROPERTY() TArray<TObjectPtr<class UMaterialInstanceDynamic>> CityMats;
    TWeakObjectPtr<class UExponentialHeightFogComponent> Haze;
    TWeakObjectPtr<class USkyLightComponent> Dome;
    UPROPERTY() TArray<TObjectPtr<class UMaterialInstanceDynamic>> CoastMats;
    TArray<TWeakObjectPtr<class UPointLightComponent>> PierLights;
    bool bDryStreet=false,bUncoupled=false;
    float Pulse=0.f;
    float Hour=15.50f,Wind=0.f,SunAlt=0.f,SunAz=0.f,Drift=0.f;
    float Rate=.25f;
    int32 TimeIndex=3;
    bool bClock=false,bWind=true;
    TArray<uint8> CloudFilter;
    void FindSky();
    void ApplyTime(bool Report=false);
    void SetMoment(int32 Index);
    void Aim(FVector Target,float Yaw,float Pitch,float Radius,float Fov,bool IsPortrait);
    void Interactive(float DT);
    void EndTest();
    TWeakObjectPtr<class UAsterLiquidComponent> Flask;
    bool bLiquidLab=false, bLiquidFilm=false, bLiquidStills=false, bLiquidManual=false;
    float LiquidRoll=0.f, LiquidYaw=0.f, LiquidPitch=-8.f;
    double LiquidTime=0., LiquidImpulse=10.;
    int32 LiquidSample=0, LiquidTotal=0, LiquidWarm=0;
    FVector LiquidOrigin=FVector::ZeroVector;
    FString LiquidPath, LiquidTrace;
    void StartLiquid();
    void UpdateLiquid(float Dt);
    void LiquidCamera(float Yaw,float Pitch,float Distance);

    // 0 = original Pearl, 1 = time of day only, 2 = adaptive.
    int32 NightMode=2, NightFrame=0, NightHeld=0, NightTrack=0;
    bool bFringeStudy=false,bAudit15=false;
    bool bNightReview=false,bCrossing=false,bNightAvailable=false,bMeterStarted=false;
    bool bDoorFreeze=false,bExtraLamp=false;
    float DoorTime=0.f, DoorY=0.f;
    const FVector Threshold=FVector(53000.,-41500.,2600.);
    TWeakObjectPtr<AActor> MeterSkyShell;
    TArray<TWeakObjectPtr<class UPointLightComponent>> MeterLights;
    struct FPortraitLight {
        float Irradiance=0.f, Current=0.f, Target=0.f, Sky=0.f, Beam=0.f, Lamp=0.f, GPU=-1.f, GPUAge=1.f;
        float NeonShare=0.f, MoonShare=0.f;
        float HeadSun=0.f;
        FVector3f PartSun=FVector3f::ZeroVector;
        bool SunReady=false;
        int32 Lead=-1;
        float Cover=0.f,DomeOpen=0.f;
        FVector3f Visibility=FVector3f::ZeroVector;
        bool Probed=false;
        TArray<TWeakObjectPtr<class UPointLightComponent>,TInlineAllocator<8>> Nearby;
        // Tracked incident key. KeyPos is the real emitter; LocalDir is the
        // filtered head-centred direction, stable across a change of emitter.
        TWeakObjectPtr<class ULightComponent> LocalOwner;
        FVector LocalDir=FVector::ForwardVector, LocalTarget=FVector::ForwardVector, FillDir=FVector::ZeroVector;
        FLinearColor LocalTint=FLinearColor::White, FillTint=FLinearColor::White;
        float LocalMix=0.f, LocalPower=0.f, FillPower=0.f;
        int32 Step=0;
        bool Ready=false;
    };
    FPortraitLight Reading;
    void ResolvePortrait(FPortraitLight& S,float Dt,uint32 Bits,const FVector& Point,
        const FQuat& R,const FQuat& Root,TConstArrayView<TWeakObjectPtr<UPointLightComponent>> Lights,
        TFunctionRef<float(const FVector&,const FVector&)> Visible,float Fraction);
    static void ResolveExposure(FPortraitLight& S,float Dt,float Original);
    struct FReceiver
    {
        TWeakObjectPtr<USkeletalMeshComponent> Mesh;
        TArray<TWeakObjectPtr<UMeshComponent>> Parts;
        FPortraitLight Light;
        FVector Head=FVector::ZeroVector;
    };
    TArray<FReceiver> Receivers;
    TMap<TWeakObjectPtr<USkeletalMeshComponent>,int32> SlotMap;
    TArray<int32> FreeSlots;
    TArray<FVector4f> BankData;
    UPROPERTY(Transient) TObjectPtr<class UTexture2D> CrowdBank;
    TWeakObjectPtr<class UMaterialInstanceDynamic> CrowdInstance;
    int32 Cursor=0, LiveCount=0, TraceCount=0, VisibleReadbacks=0, ProbeFrame=0;
    uint32 RosterEpoch=1;
    bool bCrowdEnabled=false,bCrowdDemo=false,bOwners=false,bFull=false;
    void SetupCrowd();
    void ResetCrowd();
    bool MeterCrowd(float Dt);
    void ClearReceiver(class UMeshComponent* Mesh);
    TArray<TWeakObjectPtr<USkeletalMeshComponent>> Walkers;
    TWeakObjectPtr<class AStaticMeshActor> CrowdFlag;
    int32 Scenario=0,ShotWarm=0,FrameInClip=0,PreviewCount=3,RigIndex=0;
    bool bCrowdRoom=false,bRunFilm=false,bRunBench=false,bRunStills=false,bPaused=false,bSingleRig=false;
    double CrowdTime=0.;
    FString CrowdFolder,CrowdTrace;
    void BeginCrowdPreview();
    void StageCrowd(int32 Scene,int32 Count);
    void MoveCrowd(float Seconds);
    void TickCrowdPreview(float Dt);
    FString NightFolder,TraceCsv;
    void BuildDayroom(const FVector& Base);
    void BeginCrossing();
    void MoveCrossing(float Time);
    void TickCrossing(float Dt);
    void CaptureNight();
    TSharedPtr<struct FVeilRun> VeilRun;
    bool bVeilLab=false;
    void TickVeil(float Dt);
    void ApplyNocturne();
    void MeterHero(float Dt);
    void SelectNightMode(int32 Mode);
};
