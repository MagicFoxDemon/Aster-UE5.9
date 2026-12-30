#pragma once

#include "CoreMinimal.h"

// One instance per vessel. Sample its rigid transform at the cavity centre once per
// simulation step, after movement. Units: centimetres, seconds, Hz, damping ratio.
// The plane normal is in world space. Solve the volume offset separately.
struct FAsterSlosh
{
    void Reset(const FVector& PositionCm, const FQuat& Rotation)
    {
        bHasPose = !PositionCm.ContainsNaN() && !Rotation.ContainsNaN();
        LastPosition = bHasPose ? PositionCm : FVector::ZeroVector;
        LastRotation = bHasPose ? Rotation.GetNormalized() : FQuat::Identity;
        LastDt = 0.0;
        LastVelocity = LastSpin = Slope = SlopeRate = FVector::ZeroVector;
    }

    FVector Step(const FVector& PositionCm, const FQuat& Rotation, double Dt,
                 double FrequencyHz, double DampingRatio)
    {
        if (!bHasPose || !FMath::IsFinite(Dt) || Dt > 0.25 || Dt < 0.0 ||
            PositionCm.ContainsNaN() || Rotation.ContainsNaN() ||
            !FMath::IsFinite(FrequencyHz) || !FMath::IsFinite(DampingRatio))
        {
            Reset(PositionCm, Rotation);
            return FVector::UpVector;
        }
        if (Dt < 1.e-6)
        {
            return Normal();
        }

        const FVector Travel = PositionCm - LastPosition;
        const FQuat Orientation = Rotation.GetNormalized();
        FQuat Turn = Orientation * LastRotation.Inverse();
        Turn.EnforceShortestArcWith(FQuat::Identity);
        // Discontinuous transforms are not impulses. Also call Reset on explicit teleports.
        const double TravelLimit = FMath::Clamp(3000.0 * Dt, 5.0, 150.0);
        if (Travel.SizeSquared() > TravelLimit * TravelLimit || Turn.W < 0.70710678)
        {
            Reset(PositionCm, Orientation);
            return FVector::UpVector;
        }

        const FVector Velocity = Travel / Dt;
        const FVector Spin = Turn.ToRotationVector() / Dt;
        const double Omega = 6.283185307179586 * FMath::Clamp(FrequencyHz, 0.25, 8.0);
        const double Damping = FMath::Clamp(DampingRatio, 0.0, 3.0);
        if (LastDt > 0.0)
        {
            // Piecewise linear input: the velocity jump is an impulse at the joint.
            // Accelerating in +X raises the liquid on the -X side, hence normal.X > 0.
            const FVector DV = Velocity - LastVelocity;
            const double Az = 2.0 * DV.Z / (Dt + LastDt);
            const double G = FMath::Clamp(980.665 + Az, 490.3325, 2941.995);
            SlopeRate += FVector(DV.X, DV.Y, 0.0) * (Omega * Omega / G);
            // A fraction of the wall's tilt impulse couples to the first slosh mode.
            // Pure yaw around gravity leaves the surface level.
            SlopeRate += FVector::CrossProduct(Spin - LastSpin, FVector::UpVector) * 0.24;
            Advance(Dt, Omega, Damping);
        }

        LastDt = Dt;
        LastPosition = PositionCm;
        LastRotation = Orientation;
        LastSpin = Spin;
        LastVelocity = Velocity;
        return Normal();
    }

private:
    bool bHasPose = false;
    double LastDt = 0.0;
    FVector LastPosition = FVector::ZeroVector;
    FQuat LastRotation = FQuat::Identity;
    FVector LastVelocity = FVector::ZeroVector;
    FVector LastSpin = FVector::ZeroVector;
    FVector Slope = FVector::ZeroVector;
    FVector SlopeRate = FVector::ZeroVector;

    // Exact free response, including critical and overdamped motion. No frame-rate
    // dependent Euler damping or fixed substep count.
    void Advance(double Dt, double Omega, double Damping)
    {
        const double Decay = Damping * Omega;
        const double Disc = Omega * Omega - Decay * Decay;
        double C, S;
        if (Disc > 1.e-8)
        {
            const double W = FMath::Sqrt(Disc);
            const double E = FMath::Exp(-Decay * Dt);
            C = E * FMath::Cos(W * Dt);
            S = E * FMath::Sin(W * Dt) / W;
        }
        else if (Disc < -1.e-8)
        {
            const double W = FMath::Sqrt(-Disc);
            const double A = FMath::Exp((-Decay + W) * Dt);
            const double B = FMath::Exp((-Decay - W) * Dt);
            C = (A + B) * 0.5;
            S = (A - B) * (0.5 / W);
        }
        else
        {
            C = FMath::Exp(-Decay * Dt);
            S = Dt * C;
        }
        const FVector OldSlope = Slope;
        Slope = OldSlope * (C + Decay * S) + SlopeRate * S;
        SlopeRate = SlopeRate * (C - Decay * S) - OldSlope * (Omega * Omega * S);
    }

    FVector Normal() const
    {
        // Smoothly limit extreme impulses to a ~58 degree plane without clipping
        // the internal mode, so it can still cross through horizontal naturally.
        return FVector(Slope.X, Slope.Y, FMath::Sqrt(1.0 + Slope.SizeSquared() / 2.56)).GetSafeNormal();
    }
};
