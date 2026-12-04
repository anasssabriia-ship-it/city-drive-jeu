#pragma once
#include "CoreMinimal.h"

// Même horloge et même cycle que props.js, partagés entre lampes et circulation.
enum class ECasaFeu : uint8 { Vert, Orange, Rouge };
namespace CasaRoute
{
	inline ECasaFeu Feu(bool GroupeA, double Temps)
	{
		double Phase = FMath::Fmod(Temps + (GroupeA ? 0.0 : 12.0), 24.0);
		if (Phase < 0) Phase += 24.0;
		return Phase < 10 ? ECasaFeu::Vert : Phase < 12 ? ECasaFeu::Orange : ECasaFeu::Rouge;
	}
	inline ECasaFeu CouleurLampe(const FLinearColor& Teinte)
    {
        return Teinte.G > Teinte.R * 1.2f ? ECasaFeu::Vert : Teinte.R > Teinte.G * 4.f ? ECasaFeu::Rouge : ECasaFeu::Orange;
    }
    inline bool GroupeA(const FVector2D& Direction) { return FMath::Abs(Direction.Y) > 0.70710678; }
	inline int64 Case(int32 X, int32 Y) { return int64((uint64(uint32(X)) << 32) | uint32(Y)); }
	// Une attente de 8 s donne le même rang qu'un axe principal : pas de famine de la rue secondaire.
	inline bool Prioritaire(bool Principal, double Arrivee, int32 Id, bool AutrePrincipal, double AutreArrivee, int32 AutreId, double Temps)
	{
		const bool Rang = Principal || Temps - Arrivee >= 8.0;
		const bool AutreRang = AutrePrincipal || Temps - AutreArrivee >= 8.0;
		if (Rang != AutreRang) return Rang;
		return Arrivee != AutreArrivee ? Arrivee < AutreArrivee : Id < AutreId;
	}

	struct FCourbe
	{
		FVector2D A = FVector2D::ZeroVector, B = A, C = A, D = A;
		float Cumul[33] = {};
		float Longueur = 0;
		FVector2D Eval(float T) const { const float U = 1 - T; return A * (U*U*U) + B * (3*U*U*T) + C * (3*U*T*T) + D * (T*T*T); }
		void Construire(const FVector2D& Depart, const FVector2D& SensDepart, const FVector2D& Fin, const FVector2D& SensFin)
		{
			A = Depart; D = Fin;
			const float Bras = FMath::Clamp(float(FVector2D::Distance(A, D)) * .48f, .1f, 15.f);
			B = A + SensDepart.GetSafeNormal() * Bras; C = D - SensFin.GetSafeNormal() * Bras;
			Cumul[0] = 0;
			for (int32 i = 1; i <= 32; ++i) Cumul[i] = Cumul[i - 1] + FVector2D::Distance(Eval(float(i - 1) / 32), Eval(float(i) / 32));
			Longueur = Cumul[32];
		}
		void Point(float Distance, FVector2D& P, FVector2D& Sens) const
		{
			Distance = FMath::Clamp(Distance, 0.f, Longueur); int32 I = 1;
			while (I < 32 && Cumul[I] < Distance) ++I;
			const float T = (I - 1 + (Distance - Cumul[I - 1]) / FMath::Max(.0001f, Cumul[I] - Cumul[I - 1])) / 32.f, U = 1 - T;
			P = Eval(T); Sens = ((B - A) * (3*U*U) + (C - B) * (6*U*T) + (D - C) * (3*T*T)).GetSafeNormal();
		}
	};
	inline float Projection(const TArray<FVector2D>& Points, const TArray<float>& Cumul, const FVector2D& Ici, float Decalage)
	{
		double Meilleur = TNumericLimits<double>::Max(); float S = 0;
		for (int32 I = 1; I < Points.Num(); ++I)
		{
			const FVector2D Dir = (Points[I] - Points[I - 1]).GetSafeNormal(), Offset(-Dir.Y * Decalage, Dir.X * Decalage);
			const FVector2D A = Points[I - 1] + Offset, B = Points[I] + Offset, AB = B - A;
			const double T = FMath::Clamp(FVector2D::DotProduct(Ici - A, AB) / FMath::Max(.000001, AB.SizeSquared()), 0.0, 1.0);
			const double D = FVector2D::DistSquared(Ici, A + AB * T);
			if (D < Meilleur) { Meilleur = D; S = Cumul[I - 1] + float(T) * (Cumul[I] - Cumul[I - 1]); }
		}
		return S;
	}
}
