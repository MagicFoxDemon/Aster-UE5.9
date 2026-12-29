#pragma once
#include "CoreMinimal.h"
#include "GameFramework/GameModeBase.h"
#include "Aster.generated.h"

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
    void SetupPhase();
    void SetLight(float Elev, float Az);
    void EndTest();
};
