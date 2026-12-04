#include "CasaProjectionHUD.h"
#include "CasaProjectionOSM.h"
#include "CasaControleur.h"
#include "CasaPietons.h"
#include "CasaVoiture.h"
#include "CasaSonsVoiture.h"
#include "CasaDegatsVoiture.h"
#include "CasaLumiere.h"
#include "CasaAmbiance.h"
#include "ChaosWheeledVehicleMovementComponent.h"
#include "Camera/PlayerCameraManager.h"
#include "Engine/Canvas.h"
#include "Engine/Engine.h"
#include "EngineUtils.h"

namespace
{
	struct FQuartierCasa { const TCHAR* Nom; const TCHAR* Code; float X; float Y; bool bRepere; };
	// Coordonnees exactes issues de tools/geo.py (metres jeu : +X est, -Y nord)
	const FQuartierCasa Quartiers[] = {
		{ TEXT("MOSQUEE HASSAN II"),    TEXT("H2"),    35.5f,  -410.0f, true  },
		{ TEXT("EL HANK / PHARE"),      TEXT("ELH"), -2038.1f, -524.8f, true  },
		{ TEXT("BOURGOGNE"),            TEXT("BRG"),  -463.4f,  674.5f, false },
		{ TEXT("CORNICHE AIN DIAB"),    TEXT("COR"), -3387.0f,  657.1f, true  },
		{ TEXT("ANFA"),                 TEXT("ANF"), -2489.7f, 1865.5f, false },
		{ TEXT("RACINE"),               TEXT("RAC"),  -636.6f, 1619.5f, false },
		{ TEXT("GAUTHIER"),             TEXT("GAU"),   431.3f, 1660.9f, false },
		{ TEXT("TWIN CENTER / MAARIF"), TEXT("TC"),     91.9f, 1964.8f, true  },
		{ TEXT("BD ZERKTOUNI"),         TEXT("ZRK"),    10.1f, 1389.2f, false },
		{ TEXT("PLACE MOHAMMED V"),     TEXT("MV"),   1311.6f, 1549.3f, true  },
		{ TEXT("ANCIENNE MEDINA"),      TEXT("MED"),  1435.1f,  372.1f, true  },
		{ TEXT("SOUR JDID"),            TEXT("SJ"),    641.7f,   27.8f, false }
	};

	// Clipping Liang-Barsky 2D rapide pour garder les rues strictement dans le cadre radar
	bool ClipSegment(float& X0, float& Y0, float& X1, float& Y1, float MinX, float MinY, float MaxX, float MaxY)
	{
		const float Dx = X1 - X0, Dy = Y1 - Y0;
		float T0 = 0.f, T1 = 1.f;
		auto Clip = [&](float P, float Q) -> bool
		{
			if (FMath::IsNearlyZero(P)) return Q >= 0.f;
			const float R = Q / P;
			if (P < 0.f) { if (R > T1) return false; if (R > T0) T0 = R; }
			else         { if (R < T0) return false; if (R < T1) T1 = R; }
			return true;
		};
		if (!Clip(-Dx, X0 - MinX) || !Clip(Dx, MaxX - X0) || !Clip(-Dy, Y0 - MinY) || !Clip(Dy, MaxY - Y0))
			return false;
		const float NX0 = X0 + T0 * Dx, NY0 = Y0 + T0 * Dy;
		const float NX1 = X0 + T1 * Dx, NY1 = Y0 + T1 * Dy;
		X0 = NX0; Y0 = NY0; X1 = NX1; Y1 = NY1;
		return true;
	}
}

void ACasaProjectionHUD::DessinerMinimap(const ACasaControleur* PC, float W, float H, UFont* SmallFont)
{
	if (!PC || !PC->ReglagesActuels().EstMinimap()) return;
	const APawn* Pawn = PC->GetPawn();
	if (!Pawn) return;

	if (!Circulation.IsValid())
		for (TActorIterator<ACasaCirculation> It(GetWorld()); It; ++It) { Circulation = *It; break; }
	if (!Ambiance.IsValid())
		for (TActorIterator<ACasaAmbiance> It(GetWorld()); It; ++It) { Ambiance = *It; break; }

	const FVector Pos3 = Pawn->GetActorLocation();
	const FVector2D CentreM(Pos3.X / 100.f, Pos3.Y / 100.f);
	const float Kmh = Pawn->GetVelocity().Size2D() * 0.036f;
	const float RayonCible = Cast<ACasaVoiture>(Pawn) ? FMath::GetMappedRangeValueClamped(FVector2D(0.f, 140.f), FVector2D(200.f, 300.f), Kmh) : 165.f;
	RayonMinimap = FMath::Lerp(RayonMinimap, RayonCible, 0.08f);

	// Cap camera (heading-up GTA V : haut du radar = direction regardee)
	float YawDeg = Pawn->GetActorRotation().Yaw;
	if (PC->PlayerCameraManager) YawDeg = PC->PlayerCameraManager->GetCameraRotation().Yaw;
	const float YawRad = FMath::DegreesToRadians(YawDeg);
	const FVector2D Fwd(FMath::Cos(YawRad), FMath::Sin(YawRad));
	const FVector2D Right(-FMath::Sin(YawRad), FMath::Cos(YawRad));

	const float MW = 224.f, MH = 152.f;
	const float MX = 24.f, MY = H - MH - 48.f;
	const float CX = MX + MW * 0.5f, CY = MY + MH * 0.5f;
	const float Echelle = (MW * 0.5f) / RayonMinimap;

	// 1. Fond radar sombre + cadre dore Casablanca
	DrawRect(FLinearColor(0.03f, 0.04f, 0.06f, 0.82f), MX, MY, MW, MH);
	const FLinearColor Bord(0.95f, 0.72f, 0.25f, 0.90f);
	DrawRect(Bord, MX, MY, MW, 2.f);
	DrawRect(Bord, MX, MY + MH - 2.f, MW, 2.f);
	DrawRect(Bord, MX, MY, 2.f, MH);
	DrawRect(Bord, MX + MW - 2.f, MY, 2.f, MH);

	auto MondeVersRadar = [&](const FVector2D& P) -> FVector2D
	{
		const FVector2D D = P - CentreM;
		return FVector2D(CX + FVector2D::DotProduct(D, Right) * Echelle, CY - FVector2D::DotProduct(D, Fwd) * Echelle);
	};

	const float InMinX = MX + 3.f, InMinY = MY + 3.f, InMaxX = MX + MW - 3.f, InMaxY = MY + MH - 3.f;

	// 2. Rues reelles depuis routes.bin (O(1) via grille 100 m de ACasaCirculation)
	if (Circulation.IsValid())
	{
		Circulation->CollecterMinimap(CentreM, RayonMinimap * 1.35f, SegmentsCache, TraficCache);
		const FLinearColor ColSec(0.34f, 0.40f, 0.48f, 0.90f);
		const FLinearColor ColPrin(0.86f, 0.88f, 0.93f, 0.95f);
		// Passe 1 : rues secondaires
		for (const FCasaSegMinimap& S : SegmentsCache)
		{
			if (S.bPrincipal) continue;
			FVector2D A = MondeVersRadar(S.A), B = MondeVersRadar(S.B);
			float X0 = A.X, Y0 = A.Y, X1 = B.X, Y1 = B.Y;
			if (ClipSegment(X0, Y0, X1, Y1, InMinX, InMinY, InMaxX, InMaxY))
				Canvas->K2_DrawLine(FVector2D(X0, Y0), FVector2D(X1, Y1), 1.6f, ColSec);
		}
		// Passe 2 : grands boulevards par-dessus
		for (const FCasaSegMinimap& S : SegmentsCache)
		{
			if (!S.bPrincipal) continue;
			FVector2D A = MondeVersRadar(S.A), B = MondeVersRadar(S.B);
			float X0 = A.X, Y0 = A.Y, X1 = B.X, Y1 = B.Y;
			if (ClipSegment(X0, Y0, X1, Y1, InMinX, InMinY, InMaxX, InMaxY))
				Canvas->K2_DrawLine(FVector2D(X0, Y0), FVector2D(X1, Y1), 3.4f, ColPrin);
		}
		// Passe 3 : trafic proche (petits points discrets)
		const FLinearColor ColTraf(0.60f, 0.78f, 0.95f, 0.78f);
		for (const FVector2D& TP : TraficCache)
		{
			const FVector2D R = MondeVersRadar(TP);
			if (R.X > InMinX + 2.f && R.X < InMaxX - 2.f && R.Y > InMinY + 2.f && R.Y < InMaxY - 2.f)
				DrawRect(ColTraf, R.X - 1.5f, R.Y - 1.5f, 3.f, 3.f);
		}
	}

	// 3. Reperes cles de Casablanca (quand visibles dans le cadre) + quartier le plus proche
	const TCHAR* NomQuartier = TEXT("CASABLANCA");
	float MeilleureDist2 = 1e12f;
	for (const FQuartierCasa& Q : Quartiers)
	{
		const FVector2D QP(Q.X, Q.Y);
		const float D2 = FVector2D::DistSquared(QP, CentreM);
		if (D2 < MeilleureDist2) { MeilleureDist2 = D2; NomQuartier = Q.Nom; }
		if (Q.bRepere)
		{
			const FVector2D R = MondeVersRadar(QP);
			if (R.X > InMinX + 8.f && R.X < InMaxX - 16.f && R.Y > InMinY + 8.f && R.Y < InMaxY - 12.f)
			{
				DrawRect(FLinearColor(0.98f, 0.76f, 0.22f, 1.f), R.X - 3.f, R.Y - 3.f, 6.f, 6.f);
				DrawText(Q.Code, FLinearColor(1.f, 0.93f, 0.72f, 0.95f), R.X + 5.f, R.Y - 6.f, SmallFont, 0.70f, false);
			}
		}
	}

	// 4. Fleche du joueur au centre (pointe vers le haut = cap camera)
	const FLinearColor ColJoueur(1.f, 0.82f, 0.25f, 1.f);
	Canvas->K2_DrawLine(FVector2D(CX, CY - 7.f), FVector2D(CX - 5.f, CY + 5.f), 2.2f, ColJoueur);
	Canvas->K2_DrawLine(FVector2D(CX, CY - 7.f), FVector2D(CX + 5.f, CY + 5.f), 2.2f, ColJoueur);
	Canvas->K2_DrawLine(FVector2D(CX - 5.f, CY + 5.f), FVector2D(CX, CY + 2.f), 2.0f, ColJoueur);
	Canvas->K2_DrawLine(FVector2D(CX + 5.f, CY + 5.f), FVector2D(CX, CY + 2.f), 2.0f, ColJoueur);

	// 5. Indicateur Nord (N) qui tourne sur la bordure du radar (Nord reel = (0, -1) en jeu)
	const FVector2D DirNord(FVector2D::DotProduct(FVector2D(0.f, -1.f), Right), -FVector2D::DotProduct(FVector2D(0.f, -1.f), Fwd));
	const float MaxAbsX = FMath::Abs(DirNord.X) > 0.001f ? (MW * 0.5f - 9.f) / FMath::Abs(DirNord.X) : 1e6f;
	const float MaxAbsY = FMath::Abs(DirNord.Y) > 0.001f ? (MH * 0.5f - 9.f) / FMath::Abs(DirNord.Y) : 1e6f;
	const float Fact = FMath::Min(MaxAbsX, MaxAbsY);
	const float NX = CX + DirNord.X * Fact, NY = CY + DirNord.Y * Fact;
	DrawRect(FLinearColor(0.05f, 0.06f, 0.08f, 0.95f), NX - 8.f, NY - 8.f, 16.f, 16.f);
	DrawText(TEXT("N"), FLinearColor(1.f, 0.82f, 0.25f, 1.f), NX - 4.f, NY - 7.f, SmallFont, 0.78f, false);

	// 6. Bandeau quartier sous le radar (+ badge PLUIE si actif)
	const float BY = MY + MH + 4.f;
	DrawRect(FLinearColor(0.04f, 0.05f, 0.07f, 0.80f), MX, BY, MW, 22.f);
	DrawText(NomQuartier, FLinearColor(0.92f, 0.94f, 0.98f, 0.95f), MX + 8.f, BY + 4.f, SmallFont, 0.76f, false);
	if (Ambiance.IsValid() && Ambiance->EstPluieActive())
	{
		DrawRect(FLinearColor(0.22f, 0.68f, 0.98f, 0.92f), MX + MW - 48.f, BY + 3.f, 44.f, 16.f);
		DrawText(TEXT("PLUIE"), FLinearColor(0.03f, 0.05f, 0.08f, 1.f), MX + MW - 44.f, BY + 4.f, SmallFont, 0.68f, false);
	}
}

void ACasaProjectionHUD::DrawHUD()
{
	Super::DrawHUD();
	if (!Projection) for (TActorIterator<ACasaProjectionOSM> It(GetWorld()); It; ++It) { Projection = *It; break; }
	if (Projection) Projection->Dessiner(Canvas, PlayerOwner);
	if (!Canvas) return;

	const ACasaControleur* PC = Cast<ACasaControleur>(PlayerOwner);
	if (PC && PC->EstEnTour()) return;   // Masque le HUD pendant les captures -CasaTour

	const float W = Canvas->ClipX;
	const float H = Canvas->ClipY;
	UFont* Font = GEngine ? GEngine->GetLargeFont() : nullptr;
	UFont* SmallFont = GEngine ? GEngine->GetMediumFont() : Font;
	if (!Font) return;

	// 0. Minimap radar GTA en bas a gauche (touche M)
	DessinerMinimap(PC, W, H, SmallFont);

	// 1. Badge discret en haut a droite : Mode lumiere/heure + Qualite
	if (!Lumiere.IsValid())
		for (TActorIterator<ACasaLumiere> It(GetWorld()); It; ++It) { Lumiere = *It; break; }
	const FString HeureTxt = Lumiere.IsValid() ? Lumiere->TexteHeure() : TEXT("Unreal");
	const FString QualTxt = PC ? PC->ReglagesActuels().NomQualite() : TEXT("High");
	const FString InfoHaut = FString::Printf(TEXT("CASABLANCA  |  %s  |  %s"), *HeureTxt, *QualTxt);
	const float PillW = 290.f, PillH = 30.f;
	const float PillX = W - PillW - 22.f, PillY = 18.f;
	DrawRect(FLinearColor(0.05f, 0.06f, 0.08f, 0.68f), PillX, PillY, PillW, PillH);
	DrawRect(FLinearColor(0.95f, 0.72f, 0.25f, 0.90f), PillX, PillY, 4.f, PillH);
	DrawText(InfoHaut, FLinearColor(0.95f, 0.96f, 0.98f, 0.95f), PillX + 14.f, PillY + 6.f, SmallFont, 0.95f, false);

	// 2. Prompt contextuel centre-bas ([F] Conduire / [E] S'asseoir) + HUD Combat Sleeping Dogs (V10 Lot P3)
	if (PC)
	{
		// Vignette rouge subtile aux bords quand le joueur encaisse un coup
		const float Vig = PC->VignetteDegatHUD();
		if (Vig > 0.f)
		{
			const float A = FMath::Clamp(Vig, 0.f, 1.f) * 0.42f;
			const FLinearColor RougeVig(0.85f, 0.06f, 0.06f, A);
			const float Ep = 34.f;
			DrawRect(RougeVig, 0.f, 0.f, W, Ep);
			DrawRect(RougeVig, 0.f, H - Ep, W, Ep);
			DrawRect(RougeVig, 0.f, Ep, Ep, H - 2.f * Ep);
			DrawRect(RougeVig, W - Ep, Ep, Ep, H - 2.f * Ep);
		}

		// Telegraphie rouge ennemi : losange rouge au-dessus de l'attaquant + alerte [E] CONTRER
		if (ACasaPieton* Att = ACasaPietons::AttaquantEnTelegraphie())
		{
			const FVector Proj = Project(Att->GetActorLocation() + FVector(0.f, 0.f, 108.f));
			if (Proj.Z > 0.f && Proj.X > 16.f && Proj.X < W - 16.f && Proj.Y > 16.f && Proj.Y < H - 16.f)
			{
				const float Pulse = 1.f + 0.25f * FMath::Sin(GetWorld()->GetTimeSeconds() * 26.f);
				const float R = 14.f * Pulse;
				const FLinearColor ColTel(1.f, 0.14f, 0.12f, 0.98f);
				Canvas->K2_DrawLine(FVector2D(Proj.X, Proj.Y - R), FVector2D(Proj.X + R, Proj.Y), 3.2f, ColTel);
				Canvas->K2_DrawLine(FVector2D(Proj.X + R, Proj.Y), FVector2D(Proj.X, Proj.Y + R), 3.2f, ColTel);
				Canvas->K2_DrawLine(FVector2D(Proj.X, Proj.Y + R), FVector2D(Proj.X - R, Proj.Y), 3.2f, ColTel);
				Canvas->K2_DrawLine(FVector2D(Proj.X - R, Proj.Y), FVector2D(Proj.X, Proj.Y - R), 3.2f, ColTel);
				DrawText(TEXT("E"), FLinearColor(1.f, 0.96f, 0.92f, 1.f), Proj.X - 5.f, Proj.Y - 9.f, SmallFont, 0.95f, false);
			}
			const float CW = 216.f, CH = 42.f;
			const float CX = (W - CW) * 0.5f, CY = H - 120.f;
			DrawRect(FLinearColor(0.55f, 0.04f, 0.04f, 0.90f), CX, CY, CW, CH);
			DrawRect(FLinearColor(1.f, 0.22f, 0.16f, 1.f), CX, CY, CW, 3.f);
			DrawRect(FLinearColor(1.f, 0.22f, 0.16f, 1.f), CX, CY + CH - 3.f, CW, 3.f);
			DrawText(TEXT("[E]  CONTRER !"), FLinearColor(1.f, 0.97f, 0.92f, 1.f), CX + 34.f, CY + 10.f, Font, 1.15f, false);
		}
		else if (!PC->PromptActuel().IsEmpty())
		{
			const FString Pr = PC->PromptActuel();
			const float PW = 190.f, PH = 38.f;
			const float PX = (W - PW) * 0.5f, PY = H - 105.f;
			DrawRect(FLinearColor(0.05f, 0.06f, 0.08f, 0.78f), PX, PY, PW, PH);
			DrawRect(FLinearColor(0.95f, 0.72f, 0.25f, 1.f), PX, PY + PH - 3.f, PW, 3.f);
			DrawText(Pr, FLinearColor(1.f, 0.97f, 0.90f, 1.f), PX + 26.f, PY + 9.f, Font, 1.05f, false);
		}

		// Compteur COMBO xN + flash CONTRE ! a droite
		if (PC->CompteurCombo() > 0 && PC->TempsComboHUD() > 0.f)
		{
			const float RatioC = FMath::Clamp(PC->TempsComboHUD() / 4.2f, 0.f, 1.f);
			const float BW = 176.f, BH = 52.f;
			const float BX = W - BW - 24.f, BY = H * 0.44f;
			DrawRect(FLinearColor(0.05f, 0.06f, 0.08f, 0.84f), BX, BY, BW, BH);
			DrawRect(FLinearColor(0.98f, 0.76f, 0.22f, 1.f), BX, BY, 4.f, BH);
			DrawText(FString::Printf(TEXT("COMBO  x%d"), PC->CompteurCombo()), FLinearColor(1.f, 0.92f, 0.55f, 1.f), BX + 16.f, BY + 8.f, Font, 1.15f, false);
			DrawRect(FLinearColor(0.18f, 0.20f, 0.24f, 0.9f), BX + 14.f, BY + 38.f, BW - 28.f, 6.f);
			DrawRect(FLinearColor(0.98f, 0.72f, 0.18f, 1.f), BX + 14.f, BY + 38.f, (BW - 28.f) * RatioC, 6.f);
		}
		if (PC->FlashContreHUD() > 0.f)
		{
			const float AlphaF = FMath::Clamp(PC->FlashContreHUD() / 0.5f, 0.f, 1.f);
			const float FW = 180.f, FH = 36.f;
			const float FX = (W - FW) * 0.5f, FY = H * 0.26f;
			DrawRect(FLinearColor(0.06f, 0.06f, 0.08f, 0.82f * AlphaF), FX, FY, FW, FH);
			DrawRect(FLinearColor(1.f, 0.78f, 0.20f, AlphaF), FX, FY + FH - 3.f, FW, 3.f);
			DrawText(TEXT("CONTRE !"), FLinearColor(1.f, 0.86f, 0.30f, AlphaF), FX + 38.f, FY + 7.f, Font, 1.15f, false);
		}
	}

	// 3. Bloc conduite moderne en bas a droite (vitesse, rapport, barre RPM, phares, sante)
	if (PC)
		if (const ACasaVoiture* V = Cast<ACasaVoiture>(PC->GetPawn()))
		{
			const UCasaSonsVoiture* Sons = V->FindComponentByClass<UCasaSonsVoiture>();
			// (2026-11-30, Sleeping Dogs V8 Lot P1) Vignette radio style H-KLUB en haut a gauche
			if (Sons && Sons->TempsAffichageRadio() > 0.f)
			{
				const float Alpha = FMath::Clamp(Sons->TempsAffichageRadio() / 0.8f, 0.f, 1.f);
				const float RX = 22.f;
				const float RY = PC->ReglagesActuels().EstAide() ? 248.f : 22.f;
				const float RW = 264.f, RH = 52.f;
				const int32 St = Sons->StationRadio();
				const FLinearColor ColBadge = St == 1 ? FLinearColor(0.92f, 0.48f, 0.14f, Alpha)
					: St == 2 ? FLinearColor(0.18f, 0.68f, 0.92f, Alpha)
					: St == 3 ? FLinearColor(0.86f, 0.22f, 0.62f, Alpha)
					: St == 4 ? FLinearColor(0.88f, 0.72f, 0.22f, Alpha)
					: FLinearColor(0.32f, 0.35f, 0.40f, Alpha);
				DrawRect(FLinearColor(0.04f, 0.05f, 0.07f, 0.84f * Alpha), RX, RY, RW, RH);
				DrawRect(ColBadge, RX + 6.f, RY + 6.f, 54.f, RH - 12.f);
				DrawText(Sons->SigleRadio(), FLinearColor(0.04f, 0.05f, 0.07f, Alpha), RX + 15.f, RY + 16.f, Font, 0.95f, false);
				DrawText(Sons->NomRadio(), FLinearColor(0.98f, 0.98f, 1.f, Alpha), RX + 70.f, RY + 8.f, SmallFont, 0.92f, false);
				DrawText(Sons->PisteRadio(), FLinearColor(0.96f, 0.80f, 0.38f, 0.95f * Alpha), RX + 70.f, RY + 28.f, SmallFont, 0.82f, false);
			}
			if (!Sons || Sons->CompteurVisible())
			{
				const UChaosWheeledVehicleMovementComponent* M = Cast<UChaosWheeledVehicleMovementComponent>(V->GetVehicleMovementComponent());
				const float Kmh = M ? FMath::Abs(M->GetForwardSpeed()) * 0.036f : 0.f;
				const float Rpm = M ? FMath::Max(0.f, M->GetEngineRotationSpeed()) : 0.f;
				const float RpmMax = FMath::Max(1000.f, V->Fiche.RegimeMax);
				const float Ratio = FMath::Clamp(Rpm / RpmMax, 0.f, 1.f);
				const int32 Rap = M ? M->GetCurrentGear() : 0;
				const FString RapTxt = Rap < 0 ? TEXT("R") : (Rap == 0 ? TEXT("N") : FString::FromInt(Rap));

				const float BW = 276.f, BH = 114.f;
				const float BX = W - BW - 24.f, BY = H - BH - 24.f;
				DrawRect(FLinearColor(0.04f, 0.05f, 0.07f, 0.78f), BX, BY, BW, BH);
				DrawRect(FLinearColor(0.95f, 0.72f, 0.25f, 0.95f), BX, BY, BW, 3.f);

				DrawText(V->Fiche.Titre.ToUpper(), FLinearColor(0.76f, 0.80f, 0.86f, 0.95f), BX + 14.f, BY + 10.f, SmallFont, 0.85f, false);
				if (Sons && Sons->PharesAllumes())
				{
					DrawRect(FLinearColor(0.18f, 0.65f, 1.f, 0.95f), BX + BW - 76.f, BY + 10.f, 62.f, 18.f);
					DrawText(TEXT("PHARES"), FLinearColor(0.03f, 0.05f, 0.08f, 1.f), BX + BW - 70.f, BY + 11.f, SmallFont, 0.72f, false);
				}

				DrawText(FString::Printf(TEXT("%3.0f"), Kmh), FLinearColor(1.f, 1.f, 1.f, 1.f), BX + 14.f, BY + 30.f, Font, 2.35f, false);
				DrawText(TEXT("KM/H"), FLinearColor(0.68f, 0.72f, 0.78f, 0.9f), BX + 110.f, BY + 54.f, SmallFont, 0.85f, false);

				DrawRect(FLinearColor(0.95f, 0.72f, 0.25f, 0.95f), BX + BW - 58.f, BY + 34.f, 44.f, 38.f);
				DrawText(RapTxt, FLinearColor(0.05f, 0.06f, 0.08f, 1.f), BX + BW - 43.f, BY + 40.f, Font, 1.45f, false);

				const float BarX = BX + 14.f, BarY = BY + 82.f, BarW = BW - 28.f, BarH = 9.f;
				DrawRect(FLinearColor(0.16f, 0.18f, 0.22f, 0.95f), BarX, BarY, BarW, BarH);
				const FLinearColor RpmCol = Ratio > 0.84f ? FLinearColor(0.96f, 0.20f, 0.18f, 1.f)
					: (Ratio > 0.62f ? FLinearColor(0.98f, 0.68f, 0.16f, 1.f) : FLinearColor(0.22f, 0.86f, 0.52f, 1.f));
				DrawRect(RpmCol, BarX, BarY, BarW * Ratio, BarH);

				FString Pied = TEXT("Phares [X]   Compteur [V]   Radar [M]");
				if (const UCasaDegatsVoiture* Deg = V->Degats())
					if (Deg->Sante() < 0.99f)
						Pied = FString::Printf(TEXT("Etat: %.0f%%   Phares [X]   Radar [M]"), Deg->Sante() * 100.f);
				DrawText(Pied, FLinearColor(0.68f, 0.72f, 0.78f, 0.9f), BX + 14.f, BY + 95.f, SmallFont, 0.76f, false);
			}
		}

	// 4. Panneau d'aide propre (touche H)
	if (PC && PC->ReglagesActuels().EstAide())
	{
		const float AX = 22.f, AY = 22.f, AW = 548.f, AH = 238.f;
		DrawRect(FLinearColor(0.04f, 0.05f, 0.07f, 0.84f), AX, AY, AW, AH);
		DrawRect(FLinearColor(0.95f, 0.72f, 0.25f, 1.f), AX, AY, 4.f, AH);
		DrawText(TEXT("COMMANDES — CASA"), FLinearColor(0.98f, 0.82f, 0.35f, 1.f), AX + 16.f, AY + 10.f, Font, 1.0f, false);
		const TCHAR* Lignes[] = {
			TEXT("Z/Q/S/D : Marcher (Maj : Courir, maintenu : Sprint)   |   Espace : Sauter / Frein a main"),
			TEXT("F : Monter / Descendre (en roulant : Sauter)   |   E : S'asseoir / Contrer"),
			TEXT("Clic G : Frapper (combo 3 coups)   |   Clic D : Esquiver"),
			TEXT("Maj+Q/D (voiture) : Percuter (Ram)   |   Maj+Espace (a pied) : Franchir"),
			TEXT("X : Phares   |   B : Radio   |   C : Vue arriere   |   V : Compteur   |   M : Radar"),
			TEXT("H : Klaxon / Aide   |   U : Lumiere   |   T : Heure   |   R : Pluie"),
			TEXT("G : Qualite   |   J : Echelle   |   K/L/P : Rendu   |   F1/F3 : FPS/Perf"),
			TEXT("Y : Livraison de quartier (prendre / annuler)")
		};
		for (int32 i = 0; i < UE_ARRAY_COUNT(Lignes); ++i)
			DrawText(Lignes[i], FLinearColor(0.92f, 0.94f, 0.97f, 0.95f), AX + 16.f, AY + 38.f + i * 24.f, SmallFont, 0.84f, false);
	}
}
