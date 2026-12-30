#pragma once

#include "CoreMinimal.h"
#include <cmath>

// Closed volume of revolution. Each profile point is (inner radius, local Z).
// The end rings are planar caps. The liquid occupies Dot(Up, P) <= Height.
struct FAsterFill
{
    static double Height(const TArray<FVector2D>& RZ, const FVector& Up, double Fraction)
    {
        if (RZ.Num() < 2) return 0.0;
        const double Axial = Up.Z;
        const double Side = std::sqrt(Up.X * Up.X + Up.Y * Up.Y);
        double Low = Axial * RZ[0].Y - Side * RZ[0].X;
        double High = Axial * RZ[0].Y + Side * RZ[0].X;
        double Total = 0.0;
        for (int32 I = 1; I < RZ.Num(); ++I)
        {
            const FVector2D& A = RZ[I - 1];
            const FVector2D& B = RZ[I];
            Low = FMath::Min(Low, Axial * B.Y - Side * B.X);
            High = FMath::Max(High, Axial * B.Y + Side * B.X);
            Total += Frustum(A.X, B.X, B.Y - A.Y);
        }
        if (Fraction <= 0.0 || Total <= 0.0) return Low;
        if (Fraction >= 1.0) return High;

        // Exact upright/inverted solution. Rationalize the radius difference
        // to avoid cancellation for nearly cylindrical segments.
        if (Side < 1.e-10)
        {
            double Left = (Axial < 0.0 ? 1.0 - Fraction : Fraction) * Total;
            for (int32 I = 1; I < RZ.Num(); ++I)
            {
                const FVector2D& A = RZ[I - 1];
                const FVector2D& B = RZ[I];
                const double Capacity = Frustum(A.X, B.X, B.Y - A.Y);
                if (Left <= Capacity && Capacity > 0.0)
                {
                    const double Ratio = Left / Capacity;
                    const double R = std::cbrt((1.0 - Ratio) * A.X * A.X * A.X + Ratio * B.X * B.X * B.X);
                    const double Divisor = Frustum(A.X, R, 1.0);
                    return Axial * (A.Y + (Divisor > 0.0 ? Left / Divisor : 0.0));
                }
                Left -= Capacity;
            }
            return Axial * RZ.Last().Y;
        }

        const double Target = Total * Fraction;
        double H = Low + (High - Low) * Fraction;
        for (int32 Iteration = 0; Iteration < 34; ++Iteration)
        {
            double Volume = 0.0, Slope = 0.0;
            for (int32 I = 1; I < RZ.Num(); ++I)
            {
                const FVector2D& A = RZ[I - 1];
                const FVector2D& B = RZ[I];
                const double DZ = B.Y - A.Y;
                const double D0 = H - Axial * A.Y, D1 = H - Axial * B.Y;
                const double W0 = Side * A.X, W1 = Side * B.X;
                if (D0 <= -W0 && D1 <= -W1) continue;
                if (D0 >= W0 && D1 >= W1)
                {
                    Volume += Frustum(A.X, B.X, DZ);
                    continue;
                }

                // Split at both tangent planes. The full part is analytic,
                // only the interval containing cut circles needs quadrature.
                double Start = 0.0, End = 1.0;
                if (D0 > W0 || D1 > W1)
                {
                    const double T = (D0 - W0) / ((D0 - W0) - (D1 - W1));
                    const double R = A.X + T * (B.X - A.X);
                    if (D0 > W0)
                    {
                        Volume += Frustum(A.X, R, DZ * T);
                        Start = T;
                    }
                    else
                    {
                        Volume += Frustum(R, B.X, DZ * (1.0 - T));
                        End = T;
                    }
                }
                if (D0 < -W0 || D1 < -W1)
                {
                    const double T = (D0 + W0) / ((D0 + W0) - (D1 + W1));
                    if (D0 < -W0) Start = T;
                    else End = T;
                }
                if (End <= Start) continue;
                // 10-point Gauss-Legendre after t = u*u*(3-2*u), including
                // its Jacobian. Clustering near tangencies smooths sqrt terms.
                static constexpr double Rule[5][2] = {
                    {0.000506210379903018, 0.002575484380812633},
                    {0.013041693243924355, 0.028208796991502329},
                    {0.068846239801268500, 0.088467506729092593},
                    {0.195304788476226093, 0.164017446979026649},
                    {0.389169142427688741, 0.216730764919565833}
                };
                for (const auto& Node : Rule)
                {
                    const double Weight = DZ * (End - Start) * Node[1];
                    const double Offset = (End - Start) * Node[0];
                    for (int32 J = 0; J < 2; ++J)
                    {
                        const double T = J == 0 ? Start + Offset : End - Offset;
                        const double R = A.X + T * (B.X - A.X);
                        if (R <= 0.0) continue;
                        const double X = FMath::Clamp((D0 + T * (D1 - D0)) / (Side * R), -1.0, 1.0);
                        const double Chord = std::sqrt(1.0 - X * X);
                        Volume += Weight * R * R * (std::acos(-X) + X * Chord);
                        Slope += Weight * (2.0 * R / Side) * Chord;
                    }
                }
            }
            const double Error = Volume - Target;
            if (std::abs(Error) < Total * 1.e-9) return H;
            if (Error < 0.0) Low = H;
            else High = H;
            const double Mid = (Low + High) * 0.5;
            const double Next = Slope > 0.0 ? H - Error / Slope : Mid;
            H = Next > Low && Next < High && Iteration < 12 ? Next : Mid;
        }
        return H;
    }

private:
    static double Frustum(double A, double B, double DZ)
    {
        return 1.047197551196597746 * DZ * (A * A + A * B + B * B);
    }
};
