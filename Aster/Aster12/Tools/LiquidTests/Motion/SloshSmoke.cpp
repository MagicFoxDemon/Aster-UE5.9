// Standalone smoke test. Build outside the game module with the UE Core include,
// preprocessor and link settings. Returns nonzero if a condition fails.
#include "../../../Aster/Source/Aster/AsterSlosh.h"
#include <cstdio>

namespace
{
    int Errors = 0;
    void Require(bool Ok, const char* Name)
    {
        if (!Ok)
        {
            std::printf("FAIL %s\n", Name);
            ++Errors;
        }
    }

    void CheckNormal(const FVector& N)
    {
        Require(!N.ContainsNaN() && N.Z > 0.52 && FMath::Abs(1.0 - N.SizeSquared()) < 1.e-6, "unit normal");
    }

    double Sweep(int Hz)
    {
        const double Dt = 1.0 / Hz;
        FAsterSlosh Water;
        double Peak = 0.0;
        FVector N = FVector::UpVector;
        Water.Reset(FVector::ZeroVector, FQuat::Identity);
        for (int I = 0; I <= 5 * Hz; ++I)
        {
            const double T = I * Dt;
            const double X = T < 0.5 ? 5.0 * (1.0 - FMath::Cos(4.0 * UE_DOUBLE_PI * T)) : 0.0;
            N = Water.Step(FVector(X, 0.0, 0.0), FQuat::Identity, Dt, 1.8, 0.18);
            CheckNormal(N);
            if (I == 1)
            {
                Require(N.X > 0.0, "acceleration sign");
            }
            if (T >= 0.5)
            {
                Peak = FMath::Max(Peak, FMath::Abs(FMath::Atan2(N.X, N.Z)));
            }
        }
        Require(FMath::Abs(N.X) < 0.001, "settles");
        Require(Peak > 0.4 && Peak < 1.05, "sloshes after stop");
        std::printf("%d Hz peak %.4f deg, residual %.6f deg\n", Hz,
                    FMath::RadiansToDegrees(Peak), FMath::RadiansToDegrees(FMath::Atan2(N.X, N.Z)));
        return Peak;
    }
}

#ifdef ASTER_SLOSH_TEST_DLL
extern "C" __declspec(dllexport) int SloshSmoke()
#else
int main()
#endif
{
    const double Reference = Sweep(480);
    for (int Hz : { 24, 30, 60, 90, 120, 240 })
    {
        Require(FMath::Abs(Sweep(Hz) - Reference) < 0.035, "frequency drift");
    }
    FAsterSlosh Water;
    const FVector Origin(0.0, 0.0, 0.0);
    const FQuat Identity = FQuat::Identity;
    const double Dt = 1.0 / 120.0;
    Water.Reset(Origin, Identity);
    for (int I = 1; I <= 400; ++I)
    {
        const FVector N = Water.Step(FVector(150.0 * I * Dt, 0.0, 0.0),
            FQuat(FVector::UpVector, 5.0 * I * Dt), Dt, 1.8, 0.18);
        Require(N.Equals(FVector::UpVector, 1.e-6), "constant velocity + yaw");
    }
    const FVector Stop(500.0, 0.0, 0.0);
    const FQuat LastYaw(FVector::UpVector, 5.0 * 400.0 * Dt);
    Require(Water.Step(Stop, LastYaw, Dt, 1.8, 0.18).X < 0.0, "stop sign");
    Require(Water.Step(Origin, Identity, Dt, 1.8, 0.18).Equals(FVector::UpVector), "teleport");
    Water.Step(Origin, Identity, Dt, 1.8, 0.18);
    const FQuat Rot(FVector::RightVector, 0.1);
    const FVector Tilt = Water.Step(Origin, Rot, Dt, 1.8, 0.18);
    Require(Tilt.X > 0.001, "rotation coupling");
    Require(Water.Step(Origin, Rot, 0.0, 1.8, 0.18).Equals(Tilt), "pause");
    for (double D : { 0.0, 0.18, 1.0, 1.5, 3.0 })
    {
        Water.Reset(Origin, Rot);
        double Time = 0;
        for (int I = 0; I < 2400; ++I)
        {
            const double Frame = (I % 3 == 0) ? 0.001 : (I % 3 == 1 ? 0.025 : 0.064);
            Time += Frame;
            CheckNormal(Water.Step(FVector(15.0 * FMath::Sin(6.0 * Time), 2.0 * FMath::Cos(Time), 0.0),
                                   Rot, Frame, 8.0, D));
        }
        for (int I = 0; I < 1000; ++I)
        {
            const FVector N = Water.Step(Origin, Rot, Dt, 8.0, D);
            CheckNormal(N);
            if (D > 0.0 && I == 999)
            {
                Require(N.Equals(FVector::UpVector), "tilted rest");
            }
        }
    }
    std::printf("Errors %d\n", Errors);
    return Errors != 0;
}
