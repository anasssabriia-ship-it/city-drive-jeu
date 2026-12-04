#include "CasaLumiere.h"
#include "CasaNuit.h"
#include "Components/StaticMeshComponent.h"
#include "Components/DirectionalLightComponent.h"
#include "Components/SkyLightComponent.h"
#include "Components/SkyAtmosphereComponent.h"
#include "Components/VolumetricCloudComponent.h"
#include "Components/ExponentialHeightFogComponent.h"
#include "Engine/DirectionalLight.h"
#include "Engine/SkyLight.h"
#include "Engine/TextureCube.h"
#include "Engine/PostProcessVolume.h"
#include "Engine/StaticMesh.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Materials/MaterialParameterCollection.h"
#include "Kismet/KismetMaterialLibrary.h"
#include "Kismet/GameplayStatics.h"
#include "Camera/PlayerCameraManager.h"
#include "EngineUtils.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
#include "Misc/ConfigCacheIni.h"
#include "Misc/CommandLine.h"
#include "Misc/Parse.h"

namespace
{
	float Lisse(float X, float A, float B) { const float T = FMath::Clamp((X - A) / (B - A), 0.f, 1.f); return T * T * (3.f - 2.f * T); }
	FLinearColor Lin(uint32 Hex) { return FLinearColor(FColor((Hex >> 16) & 255, (Hex >> 8) & 255, Hex & 255)); }
	const float HeuresPresets[] = { 16.0f, 9.5f, 12.5f, 18.25f, 21.5f };
	const TCHAR* NomsPresets[] = { TEXT("Golden Hour (16h00)"), TEXT("Matin clair (09h30)"), TEXT("Midi soleil (12h30)"), TEXT("Coucher Atlantique (18h15)"), TEXT("Nuit Casablanca (21h30)"), TEXT("Cycle Jour/Nuit auto") };
}

ACasaLumiere::ACasaLumiere()
{
	PrimaryActorTick.bCanEverTick = true;
	PrimaryActorTick.TickGroup = TG_PostUpdateWork;
	Ciel = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Ciel"));
	RootComponent = Ciel;
	Ciel->SetMobility(EComponentMobility::Movable);
	Ciel->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Ciel->SetCastShadow(false);
	Ciel->bAffectDistanceFieldLighting = false;
	Ciel->bAffectDynamicIndirectLighting = false;
	Ciel->SetWorldScale3D(FVector(200000.f));
}

void ACasaLumiere::BeginPlay()
{
	Super::BeginPlay();
	TArray<FString> Lignes;
	if (FFileHelper::LoadFileToStringArray(Lignes, *(FPaths::ProjectDir() / TEXT("Donnees/lumiere.ini"))))
		for (const FString& L : Lignes)
		{
			FString C, V;
			if (!L.StartsWith(TEXT("#")) && L.Split(TEXT("="), &C, &V)) Reglages.Add(C.TrimStartAndEnd(), FCString::Atof(*V.TrimStartAndEnd()));
		}

	// Soleil classique du jeu (Donnees/lumiere.ini)
	HeureClassique = R(TEXT("Heure"), 12.5f);
	const float Jour = (HeureClassique - 6.f) / 12.f;
	const float Haut = 56.f * FMath::Sin(PI * Jour), Azimut = 90.f + 180.f * Jour;
	const float Phi = FMath::DegreesToRadians(90.f - Haut), Theta = PI - FMath::DegreesToRadians(Azimut);
	const FVector SoleilJeu(FMath::Sin(Phi) * FMath::Sin(Theta), FMath::Cos(Phi), FMath::Sin(Phi) * FMath::Cos(Theta));
	const FVector VersSoleil(SoleilJeu.X, SoleilJeu.Z, SoleilJeu.Y);
	const float Journe = Lisse(Haut, -6.f, 8.f), Bas = 1.f - Lisse(Haut, 5.f, 35.f);

	// Sauvegarde complète de la lumière d'origine du niveau (mode 0 : Couleurs d'avant — Unreal)
	for (TActorIterator<AActor> It(GetWorld()); It; ++It)
	{
		TInlineComponentArray<UActorComponent*> Comps(*It);
		for (UActorComponent* C : Comps)
			if (C->IsA<USkyAtmosphereComponent>() || C->IsA<UVolumetricCloudComponent>() || C->IsA<UExponentialHeightFogComponent>())
			{
				Avant.Ambiance.Add(C);
				if (UExponentialHeightFogComponent* F = Cast<UExponentialHeightFogComponent>(C))
				{
					Avant.FogDensity = F->FogDensity;
					Avant.FogFalloff = F->FogHeightFalloff;
					Avant.bVolumetricFog = F->bEnableVolumetricFog;
					Avant.FogColor = F->FogInscatteringLuminance;
					Avant.DirFogColor = F->DirectionalInscatteringLuminance;
					Avant.DirFogExponent = F->DirectionalInscatteringExponent;
				}
			}
	}
	for (TActorIterator<ADirectionalLight> It(GetWorld()); It; ++It) { DL = *It; break; }
	if (!DL) DL = GetWorld()->SpawnActor<ADirectionalLight>();
	if (DL)
	{
		DL->GetRootComponent()->SetMobility(EComponentMobility::Movable);
		if (UDirectionalLightComponent* S = Cast<UDirectionalLightComponent>(DL->GetLightComponent()))
		{
			Avant.Rotation = DL->GetActorRotation(); Avant.Intensite = S->Intensity; Avant.Couleur = S->LightColor;
			Avant.bTemperature = S->bUseTemperature; Avant.Angle = S->LightSourceAngle; Avant.bAtmosphere = S->IsUsedAsAtmosphereSunLight();
		}
	}
	for (TActorIterator<ASkyLight> It(GetWorld()); It; ++It) { SL = *It; break; }
	if (!SL) SL = GetWorld()->SpawnActor<ASkyLight>();
	if (SL)
		if (USkyLightComponent* K = SL->GetLightComponent())
		{
			K->SetMobility(EComponentMobility::Movable);
			Avant.bTempsReel = K->bRealTimeCapture; Avant.Source = K->SourceType; Avant.Cubemap = K->Cubemap;
			Avant.IntensiteCiel = K->Intensity; Avant.bBasNoir = K->bLowerHemisphereIsBlack; Avant.CouleurCiel = K->GetLightColor();
		}
	for (TActorIterator<APostProcessVolume> It(GetWorld()); It; ++It) if (It->bUnbound) { PPV = *It; break; }
	if (!PPV) { PPV = GetWorld()->SpawnActor<APostProcessVolume>(); if (PPV) PPV->bUnbound = true; }

	if (UStaticMesh* Sphere = LoadObject<UStaticMesh>(nullptr, TEXT("/Engine/BasicShapes/Sphere.Sphere"))) Ciel->SetStaticMesh(Sphere);
	if (UMaterialInterface* M = LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/Casa/Lumiere/M_Casa_Ciel.M_Casa_Ciel")))
	{
		CielMat = UMaterialInstanceDynamic::Create(M, this);
		CielMat->SetVectorParameterValue(TEXT("Soleil"), FLinearColor(SoleilJeu.X, SoleilJeu.Y, SoleilJeu.Z));
		CielMat->SetVectorParameterValue(TEXT("Reglages"), FLinearColor(R(TEXT("Nuages"), 0.3f), 0.45f, R(TEXT("Ciel"), 1.1f)));
		Ciel->SetMaterial(0, CielMat);
	}
	if (UMaterialInterface* M = LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/Casa/Lumiere/M_Casa_Rendu.M_Casa_Rendu")))
	{
		Rendu = UMaterialInstanceDynamic::Create(M, this);
		Rendu->SetVectorParameterValue(TEXT("ExpoBrume"), FLinearColor(R(TEXT("Exposition"), 1.06f), R(TEXT("BrumeProche"), 150.f), R(TEXT("BrumeLoin"), 1400.f)));
		Rendu->SetVectorParameterValue(TEXT("Brume"), Lin(0xa9c3dc));
	}
	if (UMaterialInterface* M = LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/Casa/Lumiere/M_Casa_Ombres_P.M_Casa_Ombres_P")))
	{
		OmbresP = UMaterialInstanceDynamic::Create(M, this);
		OmbresP->SetScalarParameterValue(TEXT("Force"), R(TEXT("ForceOmbresP"), 1.f));
	}
	MpcMeteo = LoadObject<UMaterialParameterCollection>(nullptr, TEXT("/Game/Casa/Effets/MPC_Casa_Meteo.MPC_Casa_Meteo"));
	SoleilRotJeu = (-VersSoleil).Rotation();
	SoleilIntensiteJeu = R(TEXT("Soleil"), 5.f) * Journe;
	SoleilCouleurJeu = FLinearColor(1.f, 0.92f - 0.12f * Bas, 0.85f - 0.26f * Bas);

	GConfig->GetBool(TEXT("Casa"), TEXT("Gta4"), bGta4, GGameUserSettingsIni);
	GConfig->GetBool(TEXT("Casa"), TEXT("Lut"), bLut, GGameUserSettingsIni);
	GConfig->GetBool(TEXT("Casa"), TEXT("ModeP"), bModeP, GGameUserSettingsIni);
	// Par défaut : toujours les couleurs d'avant (Mode 0 Unreal si LumiereJeu=False, Mode 2 Jeu si LumiereJeu=True).
	// La nouvelle lumière (Mode 1) est une option activée par la touche U.
	bool bJeuAvant = false;
	GConfig->GetBool(TEXT("Casa"), TEXT("LumiereJeu"), bJeuAvant, GGameUserSettingsIni);
	ModeLumiere = bJeuAvant ? 2 : 0;
	int32 ModeSauve = -1;
	if (GConfig->GetInt(TEXT("Casa"), TEXT("ModeLumiere"), ModeSauve, GGameUserSettingsIni) && ModeSauve >= 0 && ModeSauve <= 2)
		ModeLumiere = ModeSauve;
	// (2026-12-01) -CasaHeure=18.25 : Nouvelle lumière à cette heure dès le départ (captures de contrôle, rien n'est sauvé)
	float HeureDemandee = -1.f;
	if (FParse::Value(FCommandLine::Get(), TEXT("CasaHeure="), HeureDemandee) && HeureDemandee >= 0.f && HeureDemandee < 24.f)
	{
		ModeLumiere = 1; bCycleAuto = false; HeureActuelle = HeureDemandee;
		IndexHeure = 0;
		for (int32 i = 0; i < 5; ++i) if (FMath::IsNearlyEqual(HeuresPresets[i], HeureDemandee, 0.01f)) IndexHeure = i;
	}

	Appliquer();
	UE_LOG(LogTemp, Display, TEXT("[casa] lumiere : mode=%d (%s), heure=%.1fh, modeP=%d"),
		ModeLumiere, *NomModeLumiere(), HeureCourante(), bModeP ? 1 : 0);
}

FString ACasaLumiere::NomModeLumiere() const
{
	if (ModeLumiere == 1) return TEXT("Nouvelle lumière — Golden Hour (U / T pour l'heure)");
	if (ModeLumiere == 2) return TEXT("Couleurs d'avant — Jeu (U)");
	return TEXT("Couleurs d'avant — Unreal (U)");
}

FString ACasaLumiere::TexteHeure() const
{
	if (ModeLumiere != 1) return ModeLumiere == 2 ? TEXT("Classique") : TEXT("Unreal");
	const int32 H = FMath::FloorToInt(HeureActuelle) % 24;
	const int32 M = FMath::FloorToInt((HeureActuelle - FMath::FloorToFloat(HeureActuelle)) * 60.f);
	return FString::Printf(TEXT("%02d:%02d%s"), H, M, bCycleAuto ? TEXT(" (Auto)") : TEXT(""));
}

FString ACasaLumiere::ChangerHeure()
{
	if (ModeLumiere != 1)
	{
		// Passer en mode Nouvelle lumière si l'utilisateur appuie sur T
		ModeLumiere = 1;
		IndexHeure = 0;
		bCycleAuto = false;
		HeureActuelle = HeuresPresets[0];
		GConfig->SetInt(TEXT("Casa"), TEXT("ModeLumiere"), ModeLumiere, GGameUserSettingsIni);
		GConfig->Flush(false, GGameUserSettingsIni);
		Appliquer();
		return FString(NomsPresets[0]);
	}
	IndexHeure = (IndexHeure + 1) % 6;
	if (IndexHeure < 5)
	{
		bCycleAuto = false;
		HeureActuelle = HeuresPresets[IndexHeure];
	}
	else
	{
		bCycleAuto = true;
	}
	MettreAJourSoleilNouveau(HeureActuelle, true);
	if (MpcMeteo && GetWorld())
		UKismetMaterialLibrary::SetScalarParameterValue(GetWorld(), MpcMeteo, TEXT("Nuit"), EstNuit() ? 1.f : 0.f);
	return FString(NomsPresets[IndexHeure]);
}

void ACasaLumiere::Basculer()
{
	// Cycle touche U : 0 (Couleurs d'avant Unreal) -> 1 (Nouvelle lumière Golden Hour) -> 2 (Couleurs d'avant Jeu) -> 0
	ModeLumiere = (ModeLumiere + 1) % 3;
	GConfig->SetInt(TEXT("Casa"), TEXT("ModeLumiere"), ModeLumiere, GGameUserSettingsIni);
	GConfig->SetBool(TEXT("Casa"), TEXT("LumiereJeu"), ModeLumiere == 2, GGameUserSettingsIni);
	GConfig->Flush(false, GGameUserSettingsIni);
	Appliquer();
}

void ACasaLumiere::ModeP(bool bActif)
{
	if (bModeP == bActif) return;
	bModeP = bActif;
	GConfig->SetBool(TEXT("Casa"), TEXT("ModeP"), bModeP, GGameUserSettingsIni);
	GConfig->Flush(false, GGameUserSettingsIni);
	Appliquer();
}

void ACasaLumiere::MettreAJourSoleilNouveau(float Heure, bool bRecapturerCiel)
{
	const float Jour = (Heure - 6.f) / 12.f;
	const float Haut = 56.f * FMath::Sin(PI * FMath::Clamp(Jour, -0.25f, 1.25f));
	const float Azimut = 90.f + 180.f * Jour;
	const float Nuit = (Heure < 6.0f || Heure > 18.6f) ? 1.f : 0.f;
	const float HautEff = Nuit > 0.5f ? 32.f : FMath::Max(Haut, 3.5f);
	const float Phi = FMath::DegreesToRadians(90.f - HautEff);
	const float Theta = PI - FMath::DegreesToRadians(Nuit > 0.5f ? 220.f : Azimut);
	const FVector SoleilJeu(FMath::Sin(Phi) * FMath::Sin(Theta), FMath::Cos(Phi), FMath::Sin(Phi) * FMath::Cos(Theta));
	const FVector VersSoleil(SoleilJeu.X, SoleilJeu.Z, SoleilJeu.Y);

	const float Journe = Lisse(Haut, -3.f, 10.f);
	const float Bas = 1.f - Lisse(Haut, 6.f, 38.f);

	const FRotator Rot = (-VersSoleil).Rotation();
	// (2026-12-01, bugs nuit) crépuscule : le soleil rasant (HautEff 3,5°) traverse toute l'atmosphère et le ciel capturé
	// devient presque noir -> planchers de soleil et d'ambiance (Donnees/lumiere.ini : CrepSoleil, CrepAmbiance). Nul à midi.
	const float Crep = Crepuscule(Heure);
	// (2026-12-01, étape nuit) lune bien plus faible, moins bleue, ombres douces ; ciel légèrement violet ; brume chaude
	// (sodium de la ville) et volumétrique. Réglages Nuit* de Donnees/nuit.ini ; -CasaNuitAvant : valeurs d'avant.
	const bool bNuitN = Nuit > 0.5f && !ACasaNuit::NuitAvant();
	// (2026-12-02) dégradé de la nuit : 19 h (crépuscule bleu, valeurs « <clé>19 » de nuit.ini) -> 23 h 30 et après
	// (valeurs « <clé> ») ; le matin, l'inverse entre 4 h 30 et 6 h. Sans clé « 19 », la valeur est la même toute la nuit.
	const float Pn = ProgresNuit(Heure);
	auto RN = [Pn](const TCHAR* C, float D) { const float V = ACasaNuit::Reglage(C, D); return FMath::Lerp(ACasaNuit::Reglage(*(FString(C) + TEXT("19")), V), V, Pn); };
	const float Int = Nuit > 0.5f ? (bNuitN ? RN(TEXT("NuitLune"), 0.1f) : 0.45f) : FMath::Max(FMath::Max(0.35f, 7.2f * (0.25f + 0.75f * Journe)), Crep * R(TEXT("CrepSoleil"), 2.6f));
	const FLinearColor Coul = Nuit > 0.5f ? (bNuitN ? FLinearColor(RN(TEXT("NuitLuneR"), 0.8f), RN(TEXT("NuitLuneG"), 0.86f), RN(TEXT("NuitLuneB"), 1.0f)) : FLinearColor(0.55f, 0.72f, 1.0f))
		: FLinearColor(1.f, 0.93f - 0.24f * Bas, 0.86f - 0.46f * Bas);

	if (DL)
	{
		DL->SetActorRotation(Rot);
		if (UDirectionalLightComponent* S = Cast<UDirectionalLightComponent>(DL->GetLightComponent()))
		{
			S->SetIntensity(Int);
			S->bUseTemperature = false;
			S->SetLightColor(Coul, false);
			S->SetAtmosphereSunLight(true);
			S->SetCastShadows(true);
			S->SetLightSourceAngle(bNuitN ? RN(TEXT("NuitLuneAngle"), 2.0f) : 0.65f);
			S->MarkRenderStateDirty();
		}
	}

	if (SL)
		if (USkyLightComponent* K = SL->GetLightComponent())
		{
			const float Amb = Nuit > 0.5f ? (bNuitN ? RN(TEXT("NuitCiel"), 0.3f) : 0.28f) : FMath::Max(FMath::Lerp(0.65f, 1.45f, Journe), Crep * R(TEXT("CrepAmbiance"), 1.6f));
			// (2026-12-01) ombres de jour lilas : quand le soleil baisse, le ciel capturé (bleu au zénith, orangé vers le soleil)
			// éclaire les ombres en magenta (mesuré à 16h sur un trottoir à l'ombre : R:G:B linéaire 1,37:1:1,47). Teinte de la
			// lumière du ciel vers un bleu-gris neutre, ramenée à une luminance de 1 (n'assombrit pas). Poids nul quand le soleil
			// dépasse 52° (midi inchangé), plein vers 35° et en dessous, réduit au crépuscule (garder les couleurs du couchant).
			FLinearColor TeinteCiel = FLinearColor::White;
			if (Nuit < 0.5f)
			{
				const FLinearColor Neutre(R(TEXT("CielTeinteR"), 0.83f), R(TEXT("CielTeinteG"), 1.06f), R(TEXT("CielTeinteB"), 0.87f));
				const float Lum = FMath::Max(0.01f, 0.2126f * Neutre.R + 0.7152f * Neutre.G + 0.0722f * Neutre.B);
				const float Poids = (1.f - Lisse(Haut, R(TEXT("CielTeinteHautPlein"), 35.f), R(TEXT("CielTeinteHautNul"), 52.f)))
					* (1.f - R(TEXT("CielTeinteCrep"), 0.6f) * Crep);
				TeinteCiel = FMath::Lerp(FLinearColor::White, Neutre * (1.f / Lum), FMath::Clamp(Poids, 0.f, 1.f));
				TeinteCiel.A = 1.f;
			}
			if (bNuitN) TeinteCiel = FLinearColor(RN(TEXT("NuitCielR"), 0.95f), RN(TEXT("NuitCielG"), 0.88f), RN(TEXT("NuitCielB"), 1.0f));
			FLinearColor CouleurCiel = Avant.CouleurCiel * TeinteCiel; CouleurCiel.A = 1.f;   // midi / nuit : couleur du niveau, comme avant
			K->SetLightColor(CouleurCiel);
			K->SourceType = SLS_CapturedScene;
			// Pas de bRealTimeCapture=true à chaque image (évite les lags GPU sur RTX 3070) : recapture ponctuelle suffisante
			K->bRealTimeCapture = false;
			K->bLowerHemisphereIsBlack = false;
			K->SetLowerHemisphereColor(Nuit > 0.5f ? (bNuitN ? FLinearColor(RN(TEXT("NuitSolR"), 0.035f), RN(TEXT("NuitSolG"), 0.027f), RN(TEXT("NuitSolB"), 0.02f)) : FLinearColor(0.02f, 0.03f, 0.05f)) : FLinearColor(0.24f, 0.21f, 0.17f));
			K->SetIntensity(Amb);
			K->MarkRenderStateDirty();
			if (bRecapturerCiel) { K->RecaptureSky(); RecaptureDifferee = 0.5f; }
		}

	const FLinearColor CouleurBrume = Nuit > 0.5f ? (bNuitN ? FLinearColor(RN(TEXT("NuitBrumeR"), 0.10f), RN(TEXT("NuitBrumeG"), 0.07f), RN(TEXT("NuitBrumeB"), 0.05f)) * RN(TEXT("NuitBrumeForce"), 1.f) : FLinearColor(0.04f, 0.07f, 0.14f))
		: FMath::Lerp(FLinearColor(0.45f, 0.56f, 0.70f), FLinearColor(0.88f, 0.58f, 0.36f), Bas * 0.75f);
	for (TWeakObjectPtr<UActorComponent>& W : Avant.Ambiance)
		if (UExponentialHeightFogComponent* F = Cast<UExponentialHeightFogComponent>(W.Get()))
			if (F->IsRegistered())
			{
				F->SetFogInscatteringColor(CouleurBrume);
				F->SetDirectionalInscatteringColor(Coul);
				F->SetFogDensity(Nuit > 0.5f ? (bNuitN ? RN(TEXT("NuitBrumeDensite"), 0.003f) : 0.0022f) : 0.0012f);
				F->SetVolumetricFogScatteringDistribution(bNuitN ? RN(TEXT("NuitBrumeDiffusion"), 0.75f) : 0.55f);
			}
	BornesExposition(Heure);
}

float ACasaLumiere::ProgresNuit(float Heure)
{
	return Heure >= 12.f ? Lisse(Heure, 18.6f, 23.5f) : 1.f - Lisse(Heure, 4.5f, 6.0f);
}

float ACasaLumiere::Crepuscule(float Heure) const
{
	const float Jour = (Heure - 6.f) / 12.f;
	const float Haut = 56.f * FMath::Sin(PI * FMath::Clamp(Jour, -0.25f, 1.25f));
	if (Heure < 6.0f || Heure > 18.6f) return 0.f;   // nuit (même seuil que MettreAJourSoleilNouveau)
	return 1.f - Lisse(Haut, R(TEXT("CrepHautBas"), 1.f), R(TEXT("CrepHautHaut"), 12.f));
}

void ACasaLumiere::BornesExposition(float Heure)
{
	if (ModeLumiere != 1 || !PPV) return;
	FPostProcessSettings& S = PPV->Settings;
	const float Crep = Crepuscule(Heure);
	if ((Heure < 6.0f || Heure > 18.6f) && !ACasaNuit::NuitAvant())
	{
		// (2026-12-01, étape nuit) bornes de nuit (avant : celles de midi, 0,25 / 2,8 / 0,15)
		const float Pn = ProgresNuit(Heure);
		auto RN = [Pn](const TCHAR* C, float D) { const float V = ACasaNuit::Reglage(C, D); return FMath::Lerp(ACasaNuit::Reglage(*(FString(C) + TEXT("19")), V), V, Pn); };
		S.AutoExposureMinBrightness = RN(TEXT("NuitExpoMin"), -1.f);
		S.AutoExposureMaxBrightness = RN(TEXT("NuitExpoMax"), 1.5f);
		S.AutoExposureBias = RN(TEXT("NuitExpoBiais"), 0.f);
		return;
	}
	// midi (Crep = 0) : exactement les valeurs d'avant (0,25 / 2,8 / 0,15). Crépuscule : l'exposition peut monter plus haut.
	S.AutoExposureMinBrightness = FMath::Lerp(0.25f, R(TEXT("CrepExpoMin"), -1.5f), Crep);
	S.AutoExposureMaxBrightness = FMath::Lerp(2.8f, R(TEXT("CrepExpoMax"), 2.0f), Crep);
	S.AutoExposureBias = FMath::Lerp(0.15f, R(TEXT("CrepExpoBiais"), 0.35f), Crep);
}

void ACasaLumiere::Appliquer()
{
	const bool bModeJeu = (ModeLumiere == 2);
	const bool bModeNouveau = (ModeLumiere == 1);

	// 1. Ambiance (SkyAtmosphere, VolumetricCloud, ExponentialHeightFog)
	for (TWeakObjectPtr<UActorComponent>& W : Avant.Ambiance)
		if (UActorComponent* C = W.Get())
		{
			if (UExponentialHeightFogComponent* F = Cast<UExponentialHeightFogComponent>(C))
			{
				if (bModeJeu && R(TEXT("BrouillardVolumetrique"), 1.f) > 0.f)
				{
					if (!F->IsRegistered()) F->RegisterComponent();
					F->SetFogDensity(R(TEXT("DensiteBrouillard"), 0.0015f)); F->SetFogHeightFalloff(0.25f);
					F->SetVolumetricFog(true); F->SetVolumetricFogScatteringDistribution(0.55f); F->SetVolumetricFogExtinctionScale(0.6f);
					F->SetFogInscatteringColor(FLinearColor(0.42f, 0.5f, 0.6f)); F->SetDirectionalInscatteringExponent(8.f);
				}
				else if (bModeNouveau)
				{
					if (!F->IsRegistered()) F->RegisterComponent();
					F->SetFogDensity(0.0012f); F->SetFogHeightFalloff(0.22f);
					F->SetVolumetricFog(true); F->SetVolumetricFogScatteringDistribution(0.55f); F->SetVolumetricFogExtinctionScale(0.55f);
					F->SetDirectionalInscatteringExponent(8.f);
				}
				else
				{
					// Mode 0 : restauration exacte du brouillard Unreal d'avant
					if (!F->IsRegistered()) F->RegisterComponent();
					F->SetFogDensity(Avant.FogDensity); F->SetFogHeightFalloff(Avant.FogFalloff);
					F->SetVolumetricFog(Avant.bVolumetricFog);
					F->SetFogInscatteringColor(Avant.FogColor);
					F->SetDirectionalInscatteringColor(Avant.DirFogColor);
					F->SetDirectionalInscatteringExponent(Avant.DirFogExponent);
				}
				continue;
			}
			const bool bGarder = !bModeJeu;
			if (bGarder && !C->IsRegistered()) C->RegisterComponent();
			else if (!bGarder && C->IsRegistered()) C->UnregisterComponent();
		}
	Ciel->SetVisibility(bModeJeu);

	// 2. Soleil & SkyLight
	if (bModeNouveau)
	{
		MettreAJourSoleilNouveau(HeureActuelle, true);
	}
	else
	{
		if (DL)
		{
			DL->SetActorRotation(bModeJeu ? SoleilRotJeu : Avant.Rotation);
			if (UDirectionalLightComponent* S = Cast<UDirectionalLightComponent>(DL->GetLightComponent()))
			{
				S->SetIntensity(bModeJeu ? SoleilIntensiteJeu : Avant.Intensite);
				S->bUseTemperature = bModeJeu ? false : Avant.bTemperature;
				S->SetLightColor(bModeJeu ? SoleilCouleurJeu : FLinearColor(Avant.Couleur), false);
				S->SetAtmosphereSunLight(bModeJeu ? false : Avant.bAtmosphere);
				S->SetCastShadows(true);
				S->SetLightSourceAngle(bModeJeu ? R(TEXT("AngleSoleil"), 0.5f) : Avant.Angle);
				S->MarkRenderStateDirty();
			}
		}
		if (SL)
			if (USkyLightComponent* K = SL->GetLightComponent())
			{
				K->bRealTimeCapture = bModeJeu ? false : Avant.bTempsReel;
				K->SourceType = bModeJeu ? SLS_SpecifiedCubemap : Avant.Source.GetValue();
				K->SetCubemap(bModeJeu ? LoadObject<UTextureCube>(nullptr, TEXT("/Game/Casa/Lumiere/T_Casa_CielEnv.T_Casa_CielEnv")) : Avant.Cubemap.Get());
				K->bLowerHemisphereIsBlack = bModeJeu ? false : Avant.bBasNoir;
				K->SetIntensity(bModeJeu ? R(TEXT("Ambiance"), 1.f) : Avant.IntensiteCiel);
				K->SetLightColor(Avant.CouleurCiel);
				K->MarkRenderStateDirty();
				K->RecaptureSky();
			}
	}

	// 3. Post-Process (couleurs exactes d'avant en Modes 0 et 2, ACES Golden Hour en Mode 1)
	if (PPV)
	{
		FPostProcessSettings& S = PPV->Settings;
		S.bOverride_AutoExposureApplyPhysicalCameraExposure = true; S.AutoExposureApplyPhysicalCameraExposure = false;
		S.bOverride_AmbientOcclusionIntensity = bModeJeu || bModeNouveau; S.AmbientOcclusionIntensity = R(TEXT("Occlusion"), 0.85f);
		S.bOverride_AmbientOcclusionRadius = bModeJeu || bModeNouveau;    S.AmbientOcclusionRadius = 120.f;
		S.bOverride_AutoExposureMethod = true;
		S.bOverride_AutoExposureBias = true;
		S.bOverride_AutoExposureMinBrightness = true; S.bOverride_AutoExposureMaxBrightness = true;
		S.bOverride_AutoExposureSpeedUp = true;
		S.bOverride_AutoExposureSpeedDown = true;

		if (bModeNouveau)
		{
			S.AutoExposureMethod = AEM_Histogram;
			S.AutoExposureMinBrightness = 0.25f;
			S.AutoExposureMaxBrightness = 2.8f;
			S.AutoExposureBias = 0.15f;
			S.AutoExposureSpeedUp = 1.6f;
			S.AutoExposureSpeedDown = 0.8f;
			S.bOverride_LocalExposureHighlightContrastScale = true; S.LocalExposureHighlightContrastScale = 0.82f;
			S.bOverride_LocalExposureShadowContrastScale = true;    S.LocalExposureShadowContrastScale = 0.85f;
			S.bOverride_FilmSlope = true; S.FilmSlope = 0.88f;
			S.bOverride_FilmToe = true;   S.FilmToe = 0.55f;
			S.bOverride_ColorContrast = true;   S.ColorContrast = FVector4(1.0f, 1.0f, 1.0f, 1.f);
			S.bOverride_ColorSaturation = true; S.ColorSaturation = FVector4(1.08f, 1.08f, 1.08f, 1.f);
			S.bOverride_ColorGainHighlights = true; S.ColorGainHighlights = bLut ? FVector4(1.04f, 1.01f, 0.94f, 1.f) : FVector4(1.f, 1.f, 1.f, 1.f);
			S.bOverride_ColorGainShadows = true;    S.ColorGainShadows = bLut ? FVector4(0.96f, 0.99f, 1.04f, 1.f) : FVector4(1.f, 1.f, 1.f, 1.f);
			S.bOverride_VignetteIntensity = true;   S.VignetteIntensity = bGta4 ? 0.28f : 0.15f;
			S.bOverride_FilmGrainIntensity = true;  S.FilmGrainIntensity = bGta4 ? 0.06f : 0.f;
			S.bOverride_ColorGamma = false;
			S.bOverride_SceneColorTint = false;
			BornesExposition(HeureActuelle);
		}
		else
		{
			// Restauration stricte des réglages d'avant (Modes 0 Unreal & 2 Jeu)
			S.bOverride_LocalExposureHighlightContrastScale = false;
			S.bOverride_LocalExposureShadowContrastScale = false;
			S.bOverride_FilmSlope = false;
			S.bOverride_FilmToe = false;
			S.AutoExposureBias = 0.f;
			S.AutoExposureSpeedUp = 1.2f;
			S.AutoExposureSpeedDown = 0.6f;
			if (bModeJeu)
			{
				S.AutoExposureMethod = AEM_Basic; S.AutoExposureMinBrightness = -10.f; S.AutoExposureMaxBrightness = 20.f;
			}
			else
			{
				S.AutoExposureMethod = AEM_Histogram;
				S.AutoExposureMinBrightness = bGta4 ? 0.35f : 1.f; S.AutoExposureMaxBrightness = bGta4 ? 2.5f : 1.f;
			}
			S.bOverride_ColorContrast = true;
			S.ColorContrast = bModeJeu ? FVector4(R(TEXT("Contraste"), 1.f), R(TEXT("Contraste"), 1.f), R(TEXT("Contraste"), 1.f), 1.f)
			                           : FVector4(1.15f, 1.15f, 1.15f, 1.f);
			S.bOverride_ColorSaturation = true;
			S.ColorSaturation = bModeJeu ? FVector4(R(TEXT("Saturation"), 1.f), R(TEXT("Saturation"), 1.f), R(TEXT("Saturation"), 1.f), 1.f)
			                             : FVector4(1.18f, 1.18f, 1.18f, 1.f);
			S.bOverride_ColorGainHighlights = !bModeJeu; S.ColorGainHighlights = FVector4(1.08f, 1.0f, 0.88f, 1.f);
			S.bOverride_ColorGainShadows = !bModeJeu;    S.ColorGainShadows = FVector4(0.95f, 0.99f, 1.05f, 1.f);
			S.bOverride_VignetteIntensity = !bModeJeu;   S.VignetteIntensity = 0.4f;
			S.bOverride_FilmGrainIntensity = !bModeJeu;  S.FilmGrainIntensity = 0.12f;
			S.bOverride_ColorGamma = !bModeJeu;     S.ColorGamma = bLut ? FVector4(1.02f, 1.0f, 0.96f, 1.f) : FVector4(1.f, 1.f, 1.f, 1.f);
			S.bOverride_SceneColorTint = !bModeJeu; S.SceneColorTint = bLut ? FLinearColor(1.03f, 1.0f, 0.95f) : FLinearColor::White;
		}
		if (Rendu) PPV->AddOrUpdateBlendable(Rendu, (bModeJeu && !bModeP) ? 1.f : 0.f);
		if (OmbresP) PPV->AddOrUpdateBlendable(OmbresP, bModeP ? 1.f : 0.f);
	}
	if (MpcMeteo && GetWorld())
		UKismetMaterialLibrary::SetScalarParameterValue(GetWorld(), MpcMeteo, TEXT("Nuit"), EstNuit() ? 1.f : 0.f);
	Style(bGta4, bLut);
}

void ACasaLumiere::Style(bool bGta4In, bool bLutIn)
{
	const bool bChange = bGta4In != bGta4 || bLutIn != bLut;
	bGta4 = bGta4In; bLut = bLutIn;
	if (bChange && ModeLumiere != 2) { Appliquer(); return; }
	if (!Rendu) return;
	Rendu->SetVectorParameterValue(TEXT("Seuils"), bGta4 ? FLinearColor(0.75f, 0.97f, 4.0e6f) : FLinearColor(0.7f, 0.95f, 4.0e6f));
	Rendu->SetScalarParameterValue(TEXT("MelangeLut"), bLut ? 1.f : 0.f);
	Rendu->SetVectorParameterValue(TEXT("Oeil"), FLinearColor(bGta4 ? R(TEXT("ForceOeil"), 0.35f) : 0.f, R(TEXT("CleOeil"), 0.1f), R(TEXT("ControleOeil"), 0.f)));
}

void ACasaLumiere::Tick(float Dt)
{
	Super::Tick(Dt);
	if (RecaptureDifferee > 0.f)
	{
		RecaptureDifferee -= Dt;
		if (RecaptureDifferee <= 0.f && ModeLumiere == 1 && SL)
			if (USkyLightComponent* K = SL->GetLightComponent()) K->RecaptureSky();
	}
	if (ModeLumiere == 2)
		if (APlayerCameraManager* C = UGameplayStatics::GetPlayerCameraManager(this, 0)) Ciel->SetWorldLocation(C->GetCameraLocation());
	if (ModeLumiere == 1 && bCycleAuto && Dt > 0.f)
	{
		HeureActuelle = FMath::Fmod(HeureActuelle + Dt * (1.f / 45.f), 24.f);
		TempsRecapture += Dt;
		const bool bRecap = TempsRecapture >= 2.0f;
		if (bRecap) TempsRecapture = 0.f;
		MettreAJourSoleilNouveau(HeureActuelle, bRecap);
	}
}
