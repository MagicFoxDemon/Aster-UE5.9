#pragma once
#include "CoreMinimal.h"
#include "Components/ActorComponent.h"
#include "AsterVeilComponent.generated.h"
class UCameraComponent;

UENUM(BlueprintType)
enum class EVeilMode:uint8 { Plain, Single, DoubleLayer };

UCLASS(ClassGroup=(Rendering),meta=(BlueprintSpawnableComponent))
class ASTER_API UAsterVeilComponent final : public UActorComponent
{
    GENERATED_BODY()
public:
    UAsterVeilComponent();
    UFUNCTION(BlueprintCallable,Category="Veil|Rain") void SetRainDetail(bool Enabled);
    UFUNCTION(BlueprintCallable,Category="Veil|Rain") void SplashSkin(float FaceAmount,float LeftHandAmount,float RightHandAmount);
    UPROPERTY(BlueprintReadOnly,Category="Veil|Rain") bool RainDetail=true;
    UPROPERTY(EditAnywhere,BlueprintReadWrite,Category="Veil|Rain") float ClothPull=.92f;
    UPROPERTY(EditAnywhere,BlueprintReadWrite,Category="Veil|Rain") float TensionFold=.92f;
    UPROPERTY(EditAnywhere,BlueprintReadWrite,Category="Veil|Rain") float DropSpark=.90f;
    UPROPERTY(EditAnywhere,BlueprintReadWrite,Category="Veil|Rain") float FaceWater=0.f;
    UPROPERTY(EditAnywhere,BlueprintReadWrite,Category="Veil|Rain") float LeftHandWater=0.f;
    UPROPERTY(EditAnywhere,BlueprintReadWrite,Category="Veil|Rain") float RightHandWater=0.f;
    UPROPERTY(EditAnywhere,BlueprintReadWrite,Category="Veil|Rain") float SkinGloss=.78f;
    UPROPERTY(EditAnywhere,BlueprintReadWrite,Category="Veil|Rain") float SkinDrops=.96f;
    UPROPERTY(EditAnywhere,BlueprintReadWrite,Category="Veil|Rain") float SkinDrying=.23f;
    UPROPERTY(EditAnywhere,BlueprintReadWrite,Category="Veil|Rain") float SkinDropSpeed=1.f;
    FLinearColor PreviewTip() const;
    float PreviewFace() const;
    UPROPERTY(EditAnywhere, BlueprintReadWrite,Category="Veil|Water") float Wetness=0.f;
    UPROPERTY(EditAnywhere, BlueprintReadWrite,Category="Veil|Water") float Front=0.f;
    UPROPERTY(EditAnywhere, BlueprintReadWrite,Category="Veil|Water") float Back=0.f;
    UPROPERTY(EditAnywhere, BlueprintReadWrite,Category="Veil|Water") float Collar=0.f;
    UPROPERTY(EditAnywhere, BlueprintReadWrite,Category="Veil|Water") float LeftSleeve=0.f;
    UPROPERTY(EditAnywhere, BlueprintReadWrite,Category="Veil|Water") float RightSleeve=0.f;
    UPROPERTY(EditAnywhere, BlueprintReadWrite,Category="Veil|Water") float ImmersionGain=1.f;
    UPROPERTY(EditAnywhere, BlueprintReadWrite,Category="Veil|Water") float SplashGain=1.f;
    UPROPERTY(EditAnywhere, BlueprintReadWrite,Category="Veil|Water") float TrailGain=1.f;
    UPROPERTY(EditAnywhere, BlueprintReadWrite,Category="Veil|Water") float FilmLevel=1.f;
    UPROPERTY(EditAnywhere, BlueprintReadWrite,Category="Veil|Water",meta=(ClampMin="0",ClampMax="4",Units="cm")) float WickHeight=1.65f;
    UPROPERTY(EditAnywhere, BlueprintReadWrite,Category="Veil|Drying") float ImmersionDecay=.16f;
    UPROPERTY(EditAnywhere, BlueprintReadWrite,Category="Veil|Drying") float SplashDecay=.105f;
    UPROPERTY(EditAnywhere, BlueprintReadWrite,Category="Veil|Drying") float TrailDecay=.16f;
    UPROPERTY(EditAnywhere, BlueprintReadWrite,Category="Veil|Drying") float FilmDecay=.57f;
    UPROPERTY(EditAnywhere, BlueprintReadWrite,Category="Veil|Look") float DryTransfer=.30f;
    UPROPERTY(EditAnywhere, BlueprintReadWrite,Category="Veil|Look") float ThroughLight=.96f;
    UPROPERTY(EditAnywhere, BlueprintReadWrite,Category="Veil|Look") float PanelContrast=1.f;
    UPROPERTY(EditAnywhere, BlueprintReadWrite,Category="Veil|Look") float WetTransfer=.76f;
    UPROPERTY(EditAnywhere, BlueprintReadWrite,Category="Veil|Look") float AbsorbTint=.38f;
    UPROPERTY(EditAnywhere, BlueprintReadWrite,Category="Veil|Look") float DyeFilter=.82f;
    UPROPERTY(EditAnywhere, BlueprintReadWrite,Category="Veil|Look") float Porosity=0.f;
    UPROPERTY(EditAnywhere, BlueprintReadWrite,Category="Veil|Look") float WetDeepen=.48f;
    UPROPERTY(EditAnywhere, BlueprintReadWrite,Category="Veil|Water") int32 WetMaskMode=0;
    UPROPERTY(EditAnywhere, BlueprintReadWrite,Category="Veil|Water") FLinearColor WetParams=FLinearColor(.52f,.72f,14.f,1.f);
    UPROPERTY(EditAnywhere, BlueprintReadWrite,Category="Veil|Water") TObjectPtr<class UTexture2D> WetMaskTex=nullptr;
    UPROPERTY(EditAnywhere, BlueprintReadWrite,Category="Veil|Look") float FilmGloss=.82f;
    UPROPERTY(EditAnywhere, BlueprintReadWrite,Category="Veil|Look") float Droplet=.52f;
    UPROPERTY(EditAnywhere, BlueprintReadWrite,Category="Veil|Look") float DepthRange=5.2f;
    UPROPERTY(EditAnywhere, BlueprintReadWrite,Category="Veil|Look") FLinearColor UnderTint=FLinearColor(.20f,.63f,.76f,1.f);
    UPROPERTY(EditAnywhere, BlueprintReadWrite,Category="Veil|Look") FLinearColor BorderTint=FLinearColor(.082f,.082f,.19f,1.f);
    UPROPERTY(BlueprintReadOnly,Category="Veil") EVeilMode Mode=EVeilMode::Plain;
    UPROPERTY(BlueprintReadOnly,Category="Veil") int32 Uploads=0;
    UPROPERTY(BlueprintReadOnly,Category="Veil") int32 Captures=0;
    UFUNCTION(BlueprintCallable,Category="Veil") bool AttachShirt(USkeletalMeshComponent* InMesh,FName MaterialSlot,USkeletalMesh* LiningOnly);
    UFUNCTION(BlueprintCallable,Category="Veil") bool SetMode(EVeilMode NewMode);
    UFUNCTION(BlueprintCallable,Category="Veil") void WaterPlane(bool Enabled,float WorldZ);
    UFUNCTION(BlueprintCallable,Category="Veil") void SplashAt(FVector Position,float RadiusCm=6.f,float Amount=1.f,float FlowCm=18.f,float Speed=10.f);
    UFUNCTION(BlueprintCallable,Category="Veil") bool PickShirt(FVector Origin,FVector Direction,FVector& SurfacePosition);
    UFUNCTION(BlueprintCallable,Category="Veil") void SplashUV(FVector2D UV,float RadiusCm=6.f,float Amount=1.f,float FlowCm=18.f,float Speed=10.f);
    UFUNCTION(BlueprintCallable,Category="Veil") void ClearWater();
    UFUNCTION(BlueprintCallable,Category="Veil") void UpdateVeil(float Dt,UCameraComponent* Camera,float VisibleSun=1.f);
    UPROPERTY(EditAnywhere,BlueprintReadWrite,Category="Veil") bool AutoUpdate=true;
    UPROPERTY(EditAnywhere,BlueprintReadWrite,Category="Veil") bool bArmGuard=true;
    UPROPERTY(EditAnywhere,BlueprintReadWrite,Category="Veil|Rain") bool bManageSkinMaterials=true;
    UFUNCTION(BlueprintCallable,Category="Veil") void SetProxySlotVisible(int32 SlotIdx,bool bVisible);
    class UTextureRenderTarget2D* GetInnerBuffer() const { return Inner.Get(); }
    FVector2f GetCapProj() const { return LastCapProj; }
    void SetSkinArmGuard(bool bEnable);
    void SetSkinFullBody(bool bFull);
    UPROPERTY(EditAnywhere,BlueprintReadWrite,Category="Veil") float DebugVeil=0.f;
    UPROPERTY(EditAnywhere,BlueprintReadWrite,Category="Veil") float WaterSpeed=1.f;
    UPROPERTY(EditAnywhere,BlueprintReadWrite,Category="Veil") float SunVisibility=1.f;
    UPROPERTY(EditAnywhere,BlueprintReadWrite,Category="Veil") bool EnableUnderCapture=true;
    virtual void TickComponent(float, ELevelTick,FActorComponentTickFunction*) override;
    virtual void EndPlay(const EEndPlayReason::Type Reason) override;
    FVector4f ReadWetStats() const;
    FString ProbeLayer() const;
private:
    UPROPERTY(Transient) TObjectPtr<USkeletalMeshComponent> Cloth;
    UPROPERTY(Transient) TObjectPtr<USkeletalMesh> Backing;
    UPROPERTY(Transient) TObjectPtr<UMaterialInterface> Base;
    UPROPERTY(Transient) TObjectPtr<UMaterialInstanceDynamic> Shirt;
    UPROPERTY(Transient) TObjectPtr<USkeletalMeshComponent> Proxy;
    UPROPERTY(Transient) TObjectPtr<class USceneCaptureComponent2D> Capture;
    UPROPERTY(Transient) TObjectPtr<class UTextureRenderTarget2D> Inner;
    UPROPERTY(Transient) TObjectPtr<class UTexture2D> WetMap;
    UPROPERTY(Transient) TObjectPtr<class UTexture2D> DefaultWhiteMask;
    TSharedPtr<struct FVeilWet> Field;
    int32 Slot=INDEX_NONE;
    bool Contact=false;
    void RestoreSkin();
    void UpdateRain(float Delta);
    UPROPERTY(Transient) TObjectPtr<UMaterialInterface> FaceBase;
    UPROPERTY(Transient) TObjectPtr<UMaterialInterface> HandsBase;
    UPROPERTY(Transient) TObjectPtr<UMaterialInstanceDynamic> WetFace;
    UPROPERTY(Transient) TObjectPtr<UMaterialInstanceDynamic> WetHands;
    int32 FaceSlot=INDEX_NONE,HandsSlot=INDEX_NONE;
    FVector3f Pulse=FVector3f::ZeroVector;
    float SkinClock=0.f,HandDownL=0.f,HandDownR=0.f;
    bool SkinInitFailed=false;
    bool bFullBodyCov=false;
    FVector2f LastCapProj=FVector2f(2.506f,4.010f);
    float Level=0.f,Elapsed=0.f;
    void RemoveProxy();
    bool CreateProxy();
    bool BeginWater();
    void Paint();
};
