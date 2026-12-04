#include "CasaReglages.h"
#include "CasaLumiere.h"
#include "CasaAmbiance.h"
#include "GameFramework/PlayerController.h"
#include "Engine/PostProcessVolume.h"
#include "Engine/Engine.h"
#include "EngineUtils.h"
#include "AudioDevice.h"
#include "Misc/ConfigCacheIni.h"
#include "Misc/CommandLine.h"
#include "HAL/IConsoleManager.h"

namespace
{
	struct FModeImage { const TCHAR* Nom; float Pourcent; };
	const FModeImage Modes[] = {
		{ TEXT("Image : native"), 100.f },
		{ TEXT("Image : super-échantillonnage 1.5× (plus net)"), 150.f },
		{ TEXT("Image : qualité (0.77)"), 77.f },
		{ TEXT("Image : performance (0.59)"), 59.f } };
	const FIntPoint Resolutions[] = { {0, 0}, {1280, 720}, {1366, 768}, {1600, 900}, {1920, 1080}, {2560, 1440} };
	// (2026-11-21, tutoriel Unreal University, point 5) : un vrai choix global de qualite au lieu du basculement
	// binaire qualite/performance. L'index 2 (High) reproduit exactement l'ancien profil « Haut=True ».
	struct FNiveauQualite
	{
		const TCHAR* Nom;
		int32 Vue, Feuillage, Texture, Effets, Post, Reflets, GI, Ombres, Cascades, ResOmbres;
		bool LumenGI, LumenSDF;
	};
	const FNiveauQualite Qualites[] = {
		{ TEXT("Low"),    1, 1, 1, 1, 1, 1, 0, 1, 2, 1024, false, false },
		{ TEXT("Medium"), 2, 2, 2, 2, 2, 1, 1, 2, 3, 1024, false, false },
		{ TEXT("High"),   3, 3, 3, 3, 3, 2, 1, 2, 4, 2048, true,  true  },
		{ TEXT("Epic"),   3, 3, 3, 3, 3, 3, 2, 3, 4, 2048, true,  true  } };
	const TCHAR* Section = TEXT("Casa");
	const TCHAR* Aide = TEXT(
		"Z/Q/S/D : marcher (Maj : courir)   souris : caméra   Espace : sauter\n"
		"F : monter / descendre   en voiture : Z/S, Q/D, Espace frein à main, X : phares\n"
		"U : couleurs d'avant / nouvelle lumière   T : heure du jour   R : pluie   J : mode image   K : GTA IV   L : couleurs\n"
		"G : qualité   O : résolution   P : mode P   N : son   H : aide / klaxon   V : compteur   F1/F3 : FPS/perf");
}

FString FCasaReglages::NomQualite() const
{
	return FString(Qualites[FMath::Clamp(Qualite, 0, (int32)UE_ARRAY_COUNT(Qualites) - 1)].Nom);
}

bool FCasaReglages::Appui(APlayerController* PC, const FKey& K)
{
	const bool Bas = PC->IsInputKeyDown(K);
	bool& A = Avant.FindOrAdd(K);
	const bool Nouveau = Bas && !A;
	A = Bas;
	return Nouveau;
}

void FCasaReglages::Annonce(const FString& Texte, float Duree)
{
	if (GEngine) GEngine->AddOnScreenDebugMessage(4242, Duree, FColor(255, 240, 200), Texte, true, FVector2D(1.4f, 1.4f));
}

void FCasaReglages::Sauver()
{
	GConfig->SetBool(Section, TEXT("Gta4"), bGta4, GGameUserSettingsIni);
	GConfig->SetBool(Section, TEXT("Lut"), bLut, GGameUserSettingsIni);
	GConfig->SetBool(Section, TEXT("ModeP"), bModeP, GGameUserSettingsIni);
	GConfig->SetInt(Section, TEXT("Qualite"), Qualite, GGameUserSettingsIni);
	GConfig->SetBool(Section, TEXT("Haut"), Qualite >= 2, GGameUserSettingsIni);   // compatibilité avec les anciennes configurations
	GConfig->SetInt(Section, TEXT("Image"), ModeImage, GGameUserSettingsIni);
	GConfig->SetInt(Section, TEXT("Resolution"), Resolution, GGameUserSettingsIni);
	GConfig->Flush(false, GGameUserSettingsIni);
}

void FCasaReglages::Initialiser(APlayerController* PC)
{
	GConfig->GetBool(Section, TEXT("Gta4"), bGta4, GGameUserSettingsIni);
	GConfig->GetBool(Section, TEXT("Lut"), bLut, GGameUserSettingsIni);
	GConfig->GetBool(Section, TEXT("ModeP"), bModeP, GGameUserSettingsIni);
	bool bHautAncien = true;
	GConfig->GetBool(Section, TEXT("Haut"), bHautAncien, GGameUserSettingsIni);
	Qualite = -1;
	GConfig->GetInt(Section, TEXT("Qualite"), Qualite, GGameUserSettingsIni);
	if (Qualite < 0 || Qualite >= (int32)UE_ARRAY_COUNT(Qualites)) Qualite = bHautAncien ? 2 : 0;
	GConfig->GetInt(Section, TEXT("Image"), ModeImage, GGameUserSettingsIni);
	GConfig->GetInt(Section, TEXT("Resolution"), Resolution, GGameUserSettingsIni);
	if (FParse::Param(FCommandLine::Get(), TEXT("CasaPerformance"))) Qualite = 0;
	else if (FParse::Param(FCommandLine::Get(), TEXT("CasaQualite"))) Qualite = 2;
	ModeImage = FMath::Clamp(ModeImage, 0, (int32)UE_ARRAY_COUNT(Modes) - 1);
	Resolution = FMath::Clamp(Resolution, 0, (int32)UE_ARRAY_COUNT(Resolutions) - 1);
	AppliquerRendu(PC);
	AppliquerImage(PC, false);
	AppliquerQualite(PC, true);
}

void FCasaReglages::AppliquerQualite(APlayerController* PC, bool bInitialisation)
{
	const FNiveauQualite& Q = Qualites[Qualite];
	auto Cmd = [PC](const FString& Commande) { PC->ConsoleCommand(Commande); };
	// Comme avant : au demarrage du profil normal on respecte les reglages fins deja presents dans
	// l'ini ; les changements explicites (touche G) appliquent le preset complet.
	if (!bInitialisation || Qualite < 2)
	{
		Cmd(FString::Printf(TEXT("sg.ViewDistanceQuality %d"), Q.Vue));
		Cmd(FString::Printf(TEXT("sg.FoliageQuality %d"), Q.Feuillage));
		Cmd(FString::Printf(TEXT("sg.TextureQuality %d"), Q.Texture));
		Cmd(FString::Printf(TEXT("sg.EffectsQuality %d"), Q.Effets));
	}
	Cmd(FString::Printf(TEXT("sg.PostProcessQuality %d"), Q.Post));
	Cmd(FString::Printf(TEXT("sg.ReflectionQuality %d"), Q.Reflets));
	Cmd(FString::Printf(TEXT("sg.GlobalIlluminationQuality %d"), Q.GI));
	Cmd(FString::Printf(TEXT("sg.ShadowQuality %d"), Q.Ombres));
	// Une seule cascade geante faisait disparaitre les ombres de voiture et de palmier : deux cascades
	// proches en performance, quatre en qualite (granularite conserveE ici aussi).
	Cmd(FString::Printf(TEXT("r.Shadow.CSM.MaxCascades %d"), Q.Cascades));
	Cmd(FString::Printf(TEXT("r.Shadow.MaxCSMResolution %d"), Q.ResOmbres));
	// (2026-11-17) Lumen : traces SDF en qualite seulement.
	Cmd(FString::Printf(TEXT("r.Lumen.TraceMeshSDFs %d"), Q.LumenSDF ? 1 : 0));
	// Invariants du projet : ne jamais reactiver les ombres virtuelles (RTX 3070, DXGI_ERROR_DEVICE_HUNG)
	// et garder le depth custom pour le masque Custom Stencil du mode P.
	// (2026-11-21) seulement si la valeur differe : reecrire r.CustomDepth, meme a l'identique, relance
	// OnCustomDepthChanged -> re-enregistrement de TOUS les composants de la ville (ensure PSOPrecache, pic ~430 ms).
	auto Imposer = [PC](const TCHAR* Nom, int32 Valeur)
	{
		const IConsoleVariable* V = IConsoleManager::Get().FindConsoleVariable(Nom);
		if (!V || V->GetInt() != Valeur) PC->ConsoleCommand(FString::Printf(TEXT("%s %d"), Nom, Valeur));
	};
	Imposer(TEXT("r.ShadowQuality"), 5);
	Imposer(TEXT("r.Shadow.Virtual.Enable"), 0);
	Imposer(TEXT("r.CustomDepth"), 3);
	for (TActorIterator<APostProcessVolume> It(PC->GetWorld()); It; ++It)
	{
		if (!It->bUnbound) continue;
		auto& S = It->Settings;
		S.bOverride_DynamicGlobalIlluminationMethod = true;
		S.DynamicGlobalIlluminationMethod = Q.LumenGI ? EDynamicGlobalIlluminationMethod::Lumen : EDynamicGlobalIlluminationMethod::None;
		S.bOverride_ReflectionMethod = true;
		S.ReflectionMethod = Q.LumenGI ? EReflectionMethod::Lumen : EReflectionMethod::ScreenSpace;
		break;
	}
	auto CVar = [](const TCHAR* Nom) { const IConsoleVariable* V = IConsoleManager::Get().FindConsoleVariable(Nom); return V ? V->GetInt() : -1; };
	UE_LOG(LogTemp, Display, TEXT("[graphismes] mode=%s niveau=%d/%s vue=%d texture=%d effets=%d GI=%d reflets=%d LumenGI=%d LumenReflets=%d SSR=%d ombres=%d VSM=%d cascades=%d resolution_ombres=%d LumenSDF=%d customDepth=%d"),
		Qualite >= 2 ? TEXT("qualite") : TEXT("performance"), Qualite, Q.Nom,
		Q.Vue, Q.Texture, Q.Effets, Q.GI, Q.Reflets,
		CVar(TEXT("r.Lumen.DiffuseIndirect.Allow")), CVar(TEXT("r.Lumen.Reflections.Allow")), CVar(TEXT("r.SSR.Quality")),
		CVar(TEXT("sg.ShadowQuality")), CVar(TEXT("r.Shadow.Virtual.Enable")), CVar(TEXT("r.Shadow.CSM.MaxCascades")), CVar(TEXT("r.Shadow.MaxCSMResolution")),
		CVar(TEXT("r.Lumen.TraceMeshSDFs")), CVar(TEXT("r.CustomDepth")));
}

void FCasaReglages::AppliquerRendu(APlayerController* PC)
{
	APostProcessVolume* V = nullptr;
	for (TActorIterator<APostProcessVolume> It(PC->GetWorld()); It; ++It) if (It->bUnbound) { V = *It; break; }
	if (!V) { V = PC->GetWorld()->SpawnActor<APostProcessVolume>(); if (!V) return; V->bUnbound = true; }
	FPostProcessSettings& S = V->Settings;
	// couleurs, brume, tons, vignette, grain, table L : rendu du jeu (ACasaLumiere, M_Casa_Rendu)
	// P remplace ce rendu par les couleurs Unreal + M_Casa_Ombres_P (releve masque du personnage
	// et de la voiture du joueur) : c'est ACasaLumiere qui arbitre les deux blendables du volume.
	for (TActorIterator<ACasaLumiere> It(PC->GetWorld()); It; ++It)
	{
		It->Style(bGta4, bLut);
		It->ModeP(bModeP);
	}
	// K : effets GTA IV (graphics.js LOOK_GTA4)
	S.bOverride_DepthOfFieldFocalDistance = true; S.DepthOfFieldFocalDistance = bGta4 ? 13000.f : 0.f;   // net jusqu'à 130 m
	S.bOverride_DepthOfFieldFstop = true;         S.DepthOfFieldFstop = bGta4 ? 2.f : 32.f;
	S.bOverride_DepthOfFieldFarTransitionRegion = true; S.DepthOfFieldFarTransitionRegion = 57000.f;      // flou complet vers 700 m
	S.bOverride_DepthOfFieldFarBlurSize = true;   S.DepthOfFieldFarBlurSize = bGta4 ? 4.f : 0.f;
	S.bOverride_BloomIntensity = true;            S.BloomIntensity = bGta4 ? 0.35f : 0.3f;   // (halo ajouté par M_Casa_Rendu)
	S.bOverride_BloomThreshold = true;            S.BloomThreshold = bGta4 ? 1.4f : 1.6f;
	S.bOverride_MotionBlurAmount = true;          S.MotionBlurAmount = 0.f;   // (2026-11-16, l'utilisateur : roues floues en roulant ; était 0,6 en GTA IV)
}

void FCasaReglages::AppliquerImage(APlayerController* PC, bool bAnnonce)
{
	PC->ConsoleCommand(FString::Printf(TEXT("r.ScreenPercentage %.0f"), Modes[ModeImage].Pourcent));
	const FIntPoint R = Resolutions[Resolution];
	if (R.X > 0) PC->ConsoleCommand(FString::Printf(TEXT("r.SetRes %dx%dw"), R.X, R.Y));
	if (bAnnonce) Annonce(FString(Modes[ModeImage].Nom) + TEXT(" (J)"));
}

void FCasaReglages::Touches(APlayerController* PC)
{
	// (2026-11-28) L'aide H est desormais affichee proprement par ACasaProjectionHUD
	if (Appui(PC, EKeys::T))
		for (TActorIterator<ACasaLumiere> It(PC->GetWorld()); It; ++It)
		{
			Annonce(TEXT("Heure : ") + It->ChangerHeure() + TEXT(" (T)"), 3.f);
			break;
		}
	if (Appui(PC, EKeys::J)) { ModeImage = (ModeImage + 1) % UE_ARRAY_COUNT(Modes); AppliquerImage(PC, true); Sauver(); }
	if (Appui(PC, EKeys::K)) { bGta4 = !bGta4; AppliquerRendu(PC); Sauver(); Annonce(bGta4 ? TEXT("Rendu : GTA IV (K)") : TEXT("Rendu : classique (K)")); }
	if (Appui(PC, EKeys::L)) { bLut = !bLut; AppliquerRendu(PC); Sauver(); Annonce(bLut ? TEXT("Couleurs retouchées : oui (L)") : TEXT("Couleurs retouchées : non (L)")); }
	if (Appui(PC, EKeys::P))
	{
		bModeP = !bModeP;
		AppliquerRendu(PC); Sauver();
		Annonce(bModeP ? TEXT("Mode P : couleurs Unreal, ombres voiture/personnage relevées (P)")
		               : TEXT("Mode P : rendu GTA 6 (P)"));
	}
	if (Appui(PC, EKeys::G))
	{
		// (2026-11-21) menu de qualite : la touche G parcourt les quatre niveaux et affiche le choix courant.
		Qualite = (Qualite + 1) % UE_ARRAY_COUNT(Qualites);
		Sauver();
		AppliquerQualite(PC);
		FString Menu = TEXT("Qualité graphique (G) : ");
		for (int32 i = (int32)UE_ARRAY_COUNT(Qualites) - 1; i >= 0; --i)
			Menu += FString::Printf(TEXT("%s%s%s  "), i == Qualite ? TEXT("[") : TEXT(""), Qualites[i].Nom, i == Qualite ? TEXT("]") : TEXT(""));
		Annonce(Menu, 4.f);
	}
	if (Appui(PC, EKeys::O))
	{
		Resolution = (Resolution + 1) % UE_ARRAY_COUNT(Resolutions); Sauver();
		const FIntPoint R = Resolutions[Resolution];
		if (R.X > 0) PC->ConsoleCommand(FString::Printf(TEXT("r.SetRes %dx%dw"), R.X, R.Y));
		Annonce(R.X > 0 ? FString::Printf(TEXT("Résolution : %d × %d (O)"), R.X, R.Y) : FString(TEXT("Résolution : celle de la fenêtre (O)")));
	}
	if (Appui(PC, EKeys::N))
	{
		bMuet = !bMuet;
		if (FAudioDeviceHandle A = PC->GetWorld()->GetAudioDevice()) A->SetTransientPrimaryVolume(bMuet ? 0.f : 1.f);
		Annonce(bMuet ? TEXT("Son coupé (N)") : TEXT("Son activé (N)"));
	}
	if (Appui(PC, EKeys::U))
		for (TActorIterator<ACasaLumiere> It(PC->GetWorld()); It; ++It)
		{
			It->Basculer();
			Annonce(TEXT("Lumière : ") + It->NomModeLumiere(), 3.f);
		}
	if (Appui(PC, EKeys::R))
		for (TActorIterator<ACasaAmbiance> It(PC->GetWorld()); It; ++It)
		{
			const bool bActif = It->BasculerPluie();
			Annonce(bActif ? TEXT("Météo : Pluie (R)") : TEXT("Météo : Temps sec (R)"), 2.5f);
			break;
		}
	if (Appui(PC, EKeys::M))
	{
		bMinimap = !bMinimap;
		Annonce(bMinimap ? TEXT("Radar : affiché (M)") : TEXT("Radar : masqué (M)"), 2.f);
	}
	if (Appui(PC, EKeys::H)) bAide = !bAide;
	if (Appui(PC, EKeys::F1)) { bFps = !bFps; PC->ConsoleCommand(TEXT("stat fps")); }
	if (Appui(PC, EKeys::F3)) { bPerf = !bPerf; PC->ConsoleCommand(TEXT("stat unit")); Annonce(bPerf ? TEXT("Journal de performance : oui (F3)") : TEXT("Journal de performance : non (F3)")); }
}
