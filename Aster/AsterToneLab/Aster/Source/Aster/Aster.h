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
    int32 MeshIds[12]{};
    FQuat Steps[12];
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
    virtual void Tick(float DeltaSeconds) override;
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
    bool bPlainSkin=false, bBangsOff=false, bEyeOff=false, bReel=false;
    int32 ReelFrame=0, Repeats=0;
    void Reel();
    bool bDry=false, bPlain=false;
    int32 InkIndex=INDEX_NONE;
    UPROPERTY() TObjectPtr<UMaterialInterface> Ink;
    void Veil(bool Value);
    TWeakObjectPtr<APostProcessVolume> InkVolume;
    int32 ToneMode=3;
    void SetTone(int32 Mode);
    void CacheWorld();
    TArray<TWeakObjectPtr<class UStaticMeshComponent>> Batches;
    UPROPERTY() TArray<TObjectPtr<UMaterialInterface>> Plain;
    UPROPERTY() TArray<TObjectPtr<UMaterialInterface>> Clear;
    TWeakObjectPtr<class UExponentialHeightFogComponent> Haze;
    TWeakObjectPtr<class USkyLightComponent> Dome;
    FLinearColor FogOriginal, SunFogOriginal;
    float OriginalDensity=0.f, OriginalStart=0.f, OriginalCut=0.f, OriginalMax=0.f, OriginalSky=.61f;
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
    void SetLight(float Elev, float Az);
    void EndTest();
};
