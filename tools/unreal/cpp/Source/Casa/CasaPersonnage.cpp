// (2026-12-01, étape « personnage » du plan Sleeping Dogs, comparaisons/analyse_sleeping_dogs_claude_20261201/RAPPORT.md
// points 12-15) : allure GASP (Z = marche, Maj = course, Maj maintenu = sprint), mains posées au mur, caméra en retard
// pendant un demi-tour, essai -CasaTestPerso=<dossier> (captures visage / repos / marche / course / mur).
// -CasaPersoAvant : tout comme avant cette étape (maillage morocco_tissu, allure GASP par défaut, sans posture ni mains).
#include "CasaControleur.h"
#include "CasaAnimPersonnage.h"
#include "EngineUtils.h"
#include "Camera/CameraActor.h"
#include "Camera/CameraComponent.h"
#include "Components/CapsuleComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Engine/DirectionalLight.h"
#include "Components/DirectionalLightComponent.h"
#include "GameFramework/Character.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/SpringArmComponent.h"
#include "Misc/CommandLine.h"
#include "UnrealClient.h"
#include "UObject/UnrealType.h"

void ACasaControleur::AllureGasp(ACharacter* Ch, float Dt, int32 Force)
{
	if (!Ch) return;
	FStructProperty* SP = FindFProperty<FStructProperty>(Ch->GetClass(), TEXT("CharacterInputState"));
	if (!SP) return;
	void* Etat = SP->ContainerPtrToValuePtr<void>(Ch);
	auto Mettre = [&](const TCHAR* Debut, bool b)
	{
		for (TFieldIterator<FBoolProperty> It(SP->Struct); It; ++It)
			if (It->GetName().StartsWith(Debut)) It->SetPropertyValue_InContainer(Etat, b);
	};
	bool bMaj;
	if (Force >= 0) { bMaj = Force >= 2; TempsMaj = Force >= 3 ? 10.f : 0.f; }
	else
	{
		bMaj = IsInputKeyDown(EKeys::LeftShift) || IsInputKeyDown(EKeys::RightShift) || IsInputKeyDown(EKeys::Gamepad_LeftThumbstick);
		TempsMaj = bMaj ? TempsMaj + Dt : 0.f;
	}
	if (bPersoAvant)
	{
		// allure d'avant : GASP seul (course par défaut, Maj = sprint par son IA_Sprint) ; l'essai force les mêmes états
		if (Force >= 0) { Mettre(TEXT("WantsToWalk"), false); Mettre(TEXT("WantsToSprint"), Force >= 2); }
		return;
	}
	Mettre(TEXT("WantsToWalk"), !bMaj);
	Mettre(TEXT("WantsToSprint"), bMaj && TempsMaj > 1.5f);
}

// Point 14 : au contact d'un mur, les mains s'y posent (deux mains si on court / pousse vers le mur, une main si on
// reste arrêté tout près) ; cibles à hauteur d'épaule, ramenées sur le plan du mur (paume à 5 cm).
void ACasaControleur::MajMainsMur(ACharacter* Ch, float Dt)
{
	if (!Ch || !bGasp) return;
	USkeletalMeshComponent* C = Corps(Ch);
	UCasaAnimPersonnage* A = C ? Cast<UCasaAnimPersonnage>(C->GetAnimInstance()) : nullptr;
	if (!A) return;
	float Cible[2] = { 0.f, 0.f };
	FVector Pts[2] = { A->MainsMur.Cibles[0], A->MainsMur.Cibles[1] };
	const UCharacterMovementComponent* M = Ch->GetCharacterMovement();
	const bool bLibre = !bPersoAvant && !FParse::Param(FCommandLine::Get(), TEXT("CasaSansMainsMur")) && Entree == EEntree::Aucune && Banc == EBanc::Aucun
		&& !bVault && !ActionCourante && TempsCombat <= 0.f && M && M->IsMovingOnGround();
	if (bLibre)
	{
		FVector V = Ch->GetVelocity(); V.Z = 0.f; const float Vit = V.Size();
		const FVector In = Ch->GetLastMovementInputVector().GetSafeNormal2D();
		FVector Dir = Vit > 60.f ? V / Vit : (In.IsNearlyZero() ? Ch->GetActorForwardVector() : In);
		Dir.Z = 0.f; Dir.Normalize();
		const FVector O = Ch->GetActorLocation() + FVector(0.f, 0.f, 40.f);
		FHitResult Hit; FCollisionQueryParams Q(NAME_None, false, Ch);
		if (GetWorld()->LineTraceSingleByChannel(Hit, O, O + Dir * 110.f, ECC_Visibility, Q)
			&& FMath::Abs(Hit.ImpactNormal.Z) < .35f && FVector::DotProduct(Hit.ImpactNormal, Dir) < -.55f)
		{
			const FVector N = Hit.ImpactNormal.GetSafeNormal2D();
			const float Dist = Hit.Distance;
			const float VersMur = FVector::DotProduct(V, -N);
			const bool bPousse = FVector::DotProduct(In, -N) > .5f;
			if (Vit < 40.f && !bPousse) TempsArretMur += Dt; else TempsArretMur = 0.f;
			int32 Mains = 0;
			if ((VersMur > 200.f && Dist < 95.f) || (bPousse && Dist < 70.f)) Mains = 2;
			else if (TempsArretMur > .6f && Dist < 75.f) Mains = 1;
			for (int32 c = 0; c < 2 && Mains; ++c)
			{
				if (Mains == 1 && c == 0) continue;   // à l'arrêt : main droite seulement
				const FVector Epaule = C->GetBoneLocation(c == 0 ? TEXT("LeftArm") : TEXT("RightArm"));
				FVector P = Epaule - FVector(0.f, 0.f, Mains == 2 ? 6.f : 16.f);
				P -= N * FVector::DotProduct(P - Hit.ImpactPoint, N);
				P += N * 5.f;
				const float Portee = FVector::Distance(Epaule, P);
				Cible[c] = 1.f - FMath::SmoothStep(58.f, 72.f, Portee);
				Pts[c] = P;
			}
		}
		else TempsArretMur = 0.f;
	}
	for (int32 c = 0; c < 2; ++c)
	{
		MainsMurPoids[c] = FMath::FInterpTo(MainsMurPoids[c], Cible[c], Dt, Cible[c] > MainsMurPoids[c] ? 9.f : 5.f);
		A->MainsMur.Poids[c] = MainsMurPoids[c];
		if (Cible[c] > 0.f) A->MainsMur.Cibles[c] = Pts[c];
	}
}

// Point 15 : pendant un demi-tour (lacet du personnage qui tourne vite en mouvement), la caméra prend du retard puis
// rattrape (retard de position du bras de caméra plus fort, qui revient en 0,9 s).
void ACasaControleur::CameraPivot(ACharacter* Ch, USpringArmComponent* Bras, float Dt)
{
	if (!Ch || !Bras || bPersoAvant || FParse::Param(FCommandLine::Get(), TEXT("CasaSansCameraPivot"))) return;
	const float Lacet = Ch->GetActorRotation().Yaw;
	if (!bLacetCamInit) { LacetCamPrec = Lacet; bLacetCamInit = true; }
	const float VitLacet = FMath::Abs(FMath::FindDeltaAngleDegrees(LacetCamPrec, Lacet)) / FMath::Max(Dt, 1e-3f);
	LacetCamPrec = Lacet;
	const bool bPivot = VitLacet > 240.f && Ch->GetVelocity().Size2D() > 120.f;
	PivotCam = bPivot ? 1.f : FMath::Max(0.f, PivotCam - Dt / .9f);
	Bras->bEnableCameraLag = true;
	Bras->CameraLagSpeed = FMath::Lerp(18.f, 4.f, PivotCam);
	Bras->CameraLagMaxDistance = 80.f;
}

namespace
{
	FVector VersSoleil(UWorld* W)
	{
		float Meilleure = -1.f; FVector V(0.3f, 0.3f, .9f);
		for (TActorIterator<ADirectionalLight> It(W); It; ++It)
			if (UDirectionalLightComponent* L = Cast<UDirectionalLightComponent>(It->GetLightComponent()))
				if (L->IsVisible() && L->Intensity > Meilleure) { Meilleure = L->Intensity; V = -It->GetActorForwardVector(); }
		return V.GetSafeNormal();
	}
}

// -CasaTestPerso=<dossier> [-CasaTestPersoOmbre] [-CasaHeure=h] : captures du personnage (visage de face et de 3/4,
// repos de face x3 et de profil, marche et course de profil, course contre un mur puis arrêt) + journal [perso].
void ACasaControleur::EssaiPerso(float Dt)
{
	ACharacter* Ch = Cast<ACharacter>(GetPawn());
	if (!Ch) return;
	UWorld* W = GetWorld();
	const float T = W->GetTimeSeconds();
	UCharacterMovementComponent* M = Ch->GetCharacterMovement();
	if (!CameraTour) CameraTour = W->SpawnActor<ACameraActor>();
	auto Capture = [&](const TCHAR* Nom)
	{
		const FString Chemin = FString::Printf(TEXT("%s/%02d_%s.png"), *DossierPerso, CapturesPerso++, Nom);
		FScreenshotRequest::RequestScreenshot(Chemin, false, false);
		USkeletalMeshComponent* C = Corps(Ch);
		const FVector L = Ch->GetActorLocation();
		UE_LOG(LogTemp, Display, TEXT("[perso] t=%.1f capture %s vitesse=%.2f m/s pos=(%.0f, %.0f, %.0f) maillage=%s mains_mur=%.2f/%.2f"), T - DebutPerso, Nom,
			Ch->GetVelocity().Size2D() / 100.f, L.X, L.Y, L.Z, C ? *GetNameSafe(C->GetSkeletalMeshAsset()) : TEXT("?"), MainsMurPoids[0], MainsMurPoids[1]);
	};
	auto Viser = [&](const FVector& Cam, const FVector& Cible, float Fov)
	{
		CameraTour->SetActorLocationAndRotation(Cam, (Cible - Cam).Rotation());
		CameraTour->GetCameraComponent()->SetFieldOfView(Fov);
		UCameraComponent* CC = CameraTour->GetCameraComponent();
		CC->bConstrainAspectRatio = false;
		// profondeur de champ du jeu : mise au point sur le personnage, quasi nette
		CC->PostProcessBlendWeight = 1.f;
		CC->PostProcessSettings.bOverride_DepthOfFieldFocalDistance = true; CC->PostProcessSettings.DepthOfFieldFocalDistance = (Cible - Cam).Size();
		CC->PostProcessSettings.bOverride_DepthOfFieldFstop = true; CC->PostProcessSettings.DepthOfFieldFstop = 22.f;
		if (GetViewTarget() != CameraTour) SetViewTarget(CameraTour);
	};
	const float t = T - DebutPerso;
	auto Instant = [&](float x) { return t >= x && t - Dt < x; };
	const FVector Haut = FVector::UpVector;
	switch (EtapePerso)
	{
	case 0:   // attente du sol
		if (T > 12.f && M && M->IsMovingOnGround())
		{
			const FVector S = VersSoleil(W);
			FVector Pos = Ch->GetActorLocation();
			const float Lacet = FRotator(S.Rotation()).Yaw + 35.f;   // le soleil éclaire le visage de 3/4
			const bool bOmbre = FParse::Param(FCommandLine::Get(), TEXT("CasaTestPersoOmbre")), bSoleil = FParse::Param(FCommandLine::Get(), TEXT("CasaTestPersoSoleil"));
			if (bOmbre || bSoleil)
			{
				// point au sol à l'ombre (soleil caché à 20 cm et à 1,6 m) ou au soleil (visible aux deux), dégagé autour,
				// le plus proche ; le joueur est posé 1,6 m avant (il y arrive en marchant pour s'orienter)
				bool bTrouve = false;
				for (float R = 300.f; R < 4500.f && !bTrouve; R += 300.f)
					for (int32 k = 0; k < 24 && !bTrouve; ++k)
					{
						const float Ang = 2.f * PI * k / 24.f;
						const FVector P = Pos + FVector(FMath::Cos(Ang), FMath::Sin(Ang), 0.f) * R;
						FHitResult G; FCollisionQueryParams Q(NAME_None, true, Ch);
						if (!W->LineTraceSingleByChannel(G, P + FVector(0, 0, 3000.f), P - FVector(0, 0, 3000.f), ECC_Visibility, Q) || G.ImpactNormal.Z < .9f) continue;
						const FVector Sol = G.ImpactPoint;
						FHitResult X;
						const bool bHaut = W->LineTraceSingleByChannel(X, Sol + Haut * 160.f, Sol + Haut * 160.f + S * 30000.f, ECC_Visibility, Q);
						const bool bBas = W->LineTraceSingleByChannel(X, Sol + Haut * 20.f, Sol + Haut * 20.f + S * 30000.f, ECC_Visibility, Q);
						if (bOmbre ? !(bHaut && bBas) : (bHaut || bBas)) continue;
						bool bDegage = true;
						for (int32 j = 0; j < 8 && bDegage; ++j)
						{
							const float A2 = 2.f * PI * j / 8.f;
							bDegage = !W->LineTraceSingleByChannel(X, Sol + Haut * 100.f, Sol + Haut * 100.f + FVector(FMath::Cos(A2), FMath::Sin(A2), 0.f) * 420.f, ECC_Visibility, Q);
						}
						if (!bDegage) continue;
						Pos = Sol - FRotator(0.f, Lacet, 0.f).Vector() * 160.f + Haut * (Ch->GetCapsuleComponent()->GetScaledCapsuleHalfHeight() + 2.f);
						Ch->SetActorLocation(Pos, false, nullptr, ETeleportType::TeleportPhysics);
						UE_LOG(LogTemp, Display, TEXT("[perso] %s trouvé à %.0f m : (%.0f, %.0f, %.0f)"), bOmbre ? TEXT("ombre") : TEXT("soleil"), R / 100.f, Pos.X, Pos.Y, Pos.Z);
						bTrouve = true;
					}
				if (!bTrouve) UE_LOG(LogTemp, Display, TEXT("[perso] pas de point trouvé (%s)"), bOmbre ? TEXT("ombre") : TEXT("soleil"));
			}
			Ch->SetActorRotation(FRotator(0.f, Lacet, 0.f)); SetControlRotation(FRotator(0.f, Lacet, 0.f));
			UE_LOG(LogTemp, Display, TEXT("[perso] départ : soleil (%.2f, %.2f, %.2f), lacet %.0f, avant=%d"), S.X, S.Y, S.Z, Lacet, bPersoAvant ? 1 : 0);
			LacetEssai = Lacet;
			DebutPerso = T; EtapePerso = 1; AllureTest = 1;
		}
		break;
	case 1:
	{
		// GASP garde l'orientation du corps (rotation sur place) : on fait 1,2 s de marche vers le lacet voulu, puis on
		// prend l'avant du corps visible (axe des épaules) pour placer les caméras
		if (t < .8f) { Ch->AddMovementInput(FRotator(0.f, LacetEssai, 0.f).Vector(), 1.f); break; }
		USkeletalMeshComponent* C = Corps(Ch);
		const FVector Tete = (C ? C->GetBoneLocation(TEXT("Head")) : Ch->GetActorLocation() + Haut * 70.f) + Haut * 8.f;
		FVector Av = Ch->GetActorForwardVector();
		if (C) { const FVector Ep = C->GetBoneLocation(TEXT("RightArm")) - C->GetBoneLocation(TEXT("LeftArm")); const FVector A2 = FVector::CrossProduct(Ep, Haut).GetSafeNormal2D(); if (!A2.IsNearlyZero()) Av = A2; }
		if (t < 3.f) AvantEssai = Av; else Av = AvantEssai;
		const FVector Dr = FVector::CrossProduct(Haut, Av).GetSafeNormal(), L = Ch->GetActorLocation();
		if (t < 5.f) Viser(Tete + Av * 95.f + Haut * 2.f, Tete, 30.f);
		else if (t < 7.f) Viser(Tete + (Av * .77f + Dr * .64f) * 95.f + Haut * 2.f, Tete, 30.f);
		else if (t < 14.f) Viser(L + Av * 420.f + Haut * 10.f, L - Haut * 5.f, 52.f);
		else if (t < 16.f) Viser(L + Dr * 420.f + Haut * 10.f, L - Haut * 5.f, 52.f);
		if (Instant(4.8f)) Capture(TEXT("visage_face"));
		if (Instant(6.8f)) Capture(TEXT("visage_34"));
		if (Instant(8.8f)) Capture(TEXT("repos_1"));
		if (Instant(11.3f)) Capture(TEXT("repos_2"));
		if (Instant(13.8f)) Capture(TEXT("repos_3"));
		if (Instant(15.8f)) { Capture(TEXT("repos_profil")); DroiteEssai = Dr; EtapePerso = FParse::Param(FCommandLine::Get(), TEXT("CasaTestMaillot")) ? 10 : 2; }
		break;
	}
	case 10:   // (2026-12-02, -CasaTestMaillot) gros plans des bords du maillot : face, dos, profil, bas, manche, bas du dos
	{
		USkeletalMeshComponent* C = Corps(Ch);
		const FVector Av = AvantEssai, Dr = DroiteEssai;
		const FVector Torse = C ? C->GetBoneLocation(TEXT("Chest")) : Ch->GetActorLocation() + Haut * 40.f;
		const FVector Bassin = C ? C->GetBoneLocation(TEXT("Hips")) : Ch->GetActorLocation();
		const FVector Epaule = C ? C->GetBoneLocation(TEXT("LeftArm")) : Torse;
		const float u = t - 16.f;
		const int32 Vue = FMath::Clamp(int32(u / 1.2f), 0, 6);
		switch (Vue)
		{
		case 0: Viser(Torse + Av * 95.f + Haut * 5.f, Torse - Haut * 5.f, 40.f); break;
		case 1: Viser(Torse - Av * 95.f + Haut * 5.f, Torse - Haut * 5.f, 40.f); break;
		case 2: Viser(Torse + Dr * 95.f, Torse - Haut * 5.f, 40.f); break;
		case 3: Viser(Bassin + Av * 75.f - Haut * 25.f, Bassin + Haut * 12.f, 40.f); break;
		case 4: Viser(Epaule - Dr * 55.f + Av * 25.f - Haut * 12.f, Epaule - Haut * 12.f, 40.f); break;
		default: Viser(Bassin - Av * 75.f - Haut * 25.f, Bassin + Haut * 12.f, 40.f); break;
		}
		const TCHAR* Noms[6] = { TEXT("maillot_face"), TEXT("maillot_dos"), TEXT("maillot_profil"), TEXT("maillot_bas"), TEXT("maillot_manche"), TEXT("maillot_bas_dos") };
		for (int32 k = 0; k < 6; ++k) if (Instant(16.f + 1.2f * k + 1.f)) Capture(Noms[k]);
		if (u > 7.4f) { DebutPerso += 7.5f; EtapePerso = 2; }
		break;
	}
	case 2:   // marche (16-21 s) puis arrêt, course (23-28 s) puis arrêt
	{
		const bool bMarche = t < 21.f, bCourse = t >= 23.f && t < 28.f;
		AllureTest = bCourse ? 2 : 1;
		if (bMarche || bCourse) Ch->AddMovementInput(Ch->GetActorForwardVector(), 1.f);
		const FVector L = Ch->GetActorLocation();
		if (FParse::Param(FCommandLine::Get(), TEXT("CasaTestMaillot"))) Viser(L + DroiteEssai * 230.f + Haut * 25.f, L + Haut * 15.f, 40.f);   // plus près : les bords du maillot
		else Viser(L + DroiteEssai * 450.f + Haut * 30.f, L - Haut * 10.f, 45.f);
		if (Instant(18.5f)) Capture(TEXT("marche_1"));
		if (Instant(19.3f)) Capture(TEXT("marche_2"));
		if (Instant(20.1f)) Capture(TEXT("marche_3"));
		if (Instant(25.5f)) Capture(TEXT("course_1"));
		if (Instant(26.3f)) Capture(TEXT("course_2"));
		if (Instant(27.1f)) Capture(TEXT("course_3"));
		if (t > 30.f) EtapePerso = 3;
		break;
	}
	case 3:   // mur : le plus proche (> 4 m), le joueur à 3,5 m face à lui
	{
		const FVector L = Ch->GetActorLocation();
		float Meilleur = 1e9f; FHitResult Choix; bool bMur = false;
		FCollisionQueryParams Q(NAME_None, true, Ch);
		for (int32 k = 0; k < 32; ++k)
		{
			const float Ang = 2.f * PI * k / 32.f;
			const FVector Dir(FMath::Cos(Ang), FMath::Sin(Ang), 0.f);
			FHitResult H;
			if (!W->LineTraceSingleByChannel(H, L + Haut * 40.f, L + Haut * 40.f + Dir * 2500.f, ECC_Visibility, Q)) continue;
			if (FMath::Abs(H.ImpactNormal.Z) > .2f || H.Distance < 400.f || H.Distance > Meilleur) continue;
			FHitResult H2;   // mur assez haut (1,8 m) et sol devant
			const FVector Pied = H.ImpactPoint + H.ImpactNormal.GetSafeNormal2D() * 350.f;
			if (!W->LineTraceSingleByChannel(H2, Pied + Haut * 300.f, Pied - Haut * 400.f, ECC_Visibility, Q) || H2.ImpactNormal.Z < .9f) continue;
			if (!W->LineTraceSingleByChannel(H2, Pied + Haut * 100.f, H.ImpactPoint + Haut * 60.f - H.ImpactNormal.GetSafeNormal2D() * 20.f, ECC_Visibility, Q)) continue;
			Meilleur = H.Distance; Choix = H; bMur = true;
		}
		if (!bMur) { UE_LOG(LogTemp, Display, TEXT("[perso] pas de mur trouvé")); EtapePerso = 5; DebutMur = t; break; }
		MurNormale = Choix.ImpactNormal.GetSafeNormal2D(); MurPoint = Choix.ImpactPoint;
		FHitResult G; const FVector Pied = MurPoint + MurNormale * 350.f;
		W->LineTraceSingleByChannel(G, Pied + Haut * 300.f, Pied - Haut * 400.f, ECC_Visibility, Q);
		Ch->SetActorLocation(FVector(Pied.X, Pied.Y, G.ImpactPoint.Z + Ch->GetCapsuleComponent()->GetScaledCapsuleHalfHeight() + 2.f), false, nullptr, ETeleportType::TeleportPhysics);
		const FRotator R(0.f, (-MurNormale).Rotation().Yaw, 0.f);
		Ch->SetActorRotation(R); SetControlRotation(R);
		UE_LOG(LogTemp, Display, TEXT("[perso] mur à (%.0f, %.0f, %.0f), normale (%.2f, %.2f), %s"), MurPoint.X, MurPoint.Y, MurPoint.Z, MurNormale.X, MurNormale.Y, *GetNameSafe(Choix.GetActor()));
		DebutMur = t; EtapePerso = 4;
		break;
	}
	case 4:
	{
		const float u = t - DebutMur;
		AllureTest = 2;
		if (u > 1.f && u < 4.5f) Ch->AddMovementInput(-MurNormale, 1.f);
		const FVector Lat = FVector::CrossProduct(Haut, MurNormale).GetSafeNormal();
		const FVector L = Ch->GetActorLocation();
		Viser(MurPoint + MurNormale * 230.f + Lat * 330.f + Haut * 40.f, FVector(L.X, L.Y, L.Z) - MurNormale * 30.f, 45.f);
		if (Instant(DebutMur + 3.6f)) Capture(TEXT("mur_course_1"));
		if (Instant(DebutMur + 4.3f)) Capture(TEXT("mur_course_2"));
		if (Instant(DebutMur + 6.5f)) Capture(TEXT("mur_arret"));
		// (-CasaTestMaillot) bras levés (mains au mur) vus de près, de côté et de dos
		if (FParse::Param(FCommandLine::Get(), TEXT("CasaTestMaillot")) && u > 6.7f)
		{
			USkeletalMeshComponent* C = Corps(Ch);
			const FVector Torse = C ? C->GetBoneLocation(TEXT("Chest")) : L;
			if (u < 7.6f) Viser(Torse + Lat * 120.f + MurNormale * 40.f, Torse, 45.f); else Viser(Torse + MurNormale * 110.f + Lat * 30.f, Torse, 45.f);
			if (Instant(DebutMur + 7.4f)) Capture(TEXT("bras_leves_cote"));
			if (Instant(DebutMur + 8.3f)) Capture(TEXT("bras_leves_dos"));
		}
		if (u > (FParse::Param(FCommandLine::Get(), TEXT("CasaTestMaillot")) ? 8.6f : 7.5f)) { EtapePerso = 5; DebutMur = t; }
		break;
	}
	case 5:
		if (t - DebutMur > 1.f) ConsoleCommand(TEXT("quit"));
		break;
	}
}
