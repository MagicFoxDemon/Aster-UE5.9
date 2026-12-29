#pragma once
#include "CoreMinimal.h"
#include "GameFramework/GameModeBase.h"
#include "Aster.generated.h"

class UMaterialInterface;
class ADirectionalLight;
class ACameraActor;
class USkeletalMeshComponent;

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
    UPROPERTY() TArray<TObjectPtr<UMaterialInterface>> PrevDrake;
    UPROPERTY() TArray<TObjectPtr<UMaterialInterface>> NewDrake;
    TArray<int32> DrakeSlots;
    int32 DrakeMode=0;
    void SetDrake(int32 Mode);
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
