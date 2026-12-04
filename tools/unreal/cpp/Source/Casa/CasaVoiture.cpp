#include "CasaVoiture.h"
#include "CasaSonsVoiture.h"
#include "CasaAncreCamera.h"
#include "CasaMoteurAudio.h"
#include "CasaDegatsVoiture.h"
#include "CasaPietons.h"
#include "Misc/CommandLine.h"
#include "CasaMouvementVoiture.h"

#include "ChaosWheeledVehicleMovementComponent.h"
#include "Camera/CameraComponent.h"
#include "Components/SceneComponent.h"
#include "GameFramework/SpringArmComponent.h"
#include "GameFramework/PlayerController.h"
#include "Components/SkeletalMeshComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Components/BoxComponent.h"
#include "Engine/SkeletalMesh.h"
#include "Engine/StaticMesh.h"
#include "PhysicsEngine/PhysicsAsset.h"
#include "UObject/ConstructorHelpers.h"
#include "PhysicsEngine/SkeletalBodySetup.h"
#include "PhysicsEngine/BoxElem.h"
#include "Components/AudioComponent.h"
#include "Sound/SoundWave.h"
#include "Sound/SoundBase.h"
#include "Engine/AssetManager.h"
#include "Kismet/GameplayStatics.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
#include "HAL/FileManager.h"
#include "Dom/JsonObject.h"
#include "Serialization/JsonReader.h"
#include "Serialization/JsonSerializer.h"
#include "Engine/World.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Curves/CurveFloat.h"

FString ACasaVoiture::ModeleSuivant = TEXT("s600");

namespace
{
	FVector Vec(const TSharedPtr<FJsonObject>& J, const TCHAR* Champ, const FVector& Defaut)
	{
		const TArray<TSharedPtr<FJsonValue>>* A = nullptr;
		if (!J->TryGetArrayField(Champ, A) || A->Num() < 3) return Defaut;
		return FVector((*A)[0]->AsNumber(), (*A)[1]->AsNumber(), (*A)[2]->AsNumber());
	}

	// (2026-11-21) sons de contact de toutes les fiches, pour un chargement async unique au demarrage.
	TArray<FSoftObjectPath> CheminsContact()
	{
		TArray<FSoftObjectPath> P;
		const TCHAR* Types[] = { TEXT("Sedan"), TEXT("SportsCar"), TEXT("Hatchback"), TEXT("SUV"), TEXT("MiniVan") };
		for (const TCHAR* Ty : Types)
		{
			const bool bSport = FCString::Strcmp(Ty, TEXT("SportsCar")) == 0;
			const FString Dossier = FString::Printf(TEXT("/Game/Audio/Vehicles/Metasounds/%s/%s/"), Ty, bSport ? TEXT("wavs") : TEXT("wav"));
			for (const TCHAR* Etat : { TEXT("On"), TEXT("Off") })
			{
				const FString Fichier = bSport ? FString::Printf(TEXT("sfx_veh_Sport_Ignition_%s_nl_01"), Etat)
					: FString::Printf(TEXT("sfx_Veh_%s_Ignition_%s_nl"), Ty, Etat);
				P.Add(FSoftObjectPath(Dossier + Fichier + TEXT(".") + Fichier));
			}
		}
		P.Add(FSoftObjectPath(TEXT("/Game/Audio/Vehicles/Metasounds/Sedan/wav/sfx_Veh_Sedan_Ignition_On_nl.sfx_Veh_Sedan_Ignition_On_nl")));
		P.Add(FSoftObjectPath(TEXT("/Game/Audio/Vehicles/Metasounds/Sedan/wav/sfx_Veh_Sedan_Ignition_Off_nl.sfx_Veh_Sedan_Ignition_Off_nl")));
		return P;
	}
}

void ACasaVoiture::PrechargerContact()
{
	UAssetManager::GetStreamableManager().RequestAsyncLoad(CheminsContact(), FStreamableDelegate::CreateUObject(this, &ACasaVoiture::ContactsCharges));
}

void ACasaVoiture::ContactsCharges()
{
	for (const FSoftObjectPath& Chemin : CheminsContact())
		if (UObject* O = Chemin.ResolveObject())
			if (USoundBase* S = Cast<USoundBase>(O)) CacheContact.Add(Chemin.ToString(), S);
	UE_LOG(LogTemp, Display, TEXT("[optimisation] contact : %d sons charges en arriere-plan"), CacheContact.Num());
}

const FCasaFicheVoiture& FCasaFicheVoiture::Charger(const FString& Nom)
{
	static TMap<FString, FCasaFicheVoiture> Cache;
	if (const FCasaFicheVoiture* F = Cache.Find(Nom)) return *F;
	FCasaFicheVoiture& F = Cache.Add(Nom);
	FString Texte; TSharedPtr<FJsonObject> J;
	const FString Chemin = FPaths::ProjectDir() / TEXT("Donnees/voitures") / (Nom + TEXT(".json"));
	if (!FFileHelper::LoadFileToString(Texte, *Chemin) || !FJsonSerializer::Deserialize(TJsonReaderFactory<>::Create(Texte), J) || !J.IsValid())
	{
		UE_LOG(LogTemp, Warning, TEXT("[voiture] fiche %s absente : S600"), *Chemin);
		return F;
	}
	F.Nom = Nom;
    J->TryGetStringField(TEXT("asset_courbe_couple"), F.AssetCourbeCouple);
    double OptionBoite;
    if (J->TryGetNumberField(TEXT("rapport_arriere"), OptionBoite) && OptionBoite > 0) F.RapportArriere = float(OptionBoite);
    if (J->TryGetNumberField(TEXT("temps_passage"), OptionBoite) && OptionBoite >= .05 && OptionBoite <= 2) F.TempsPassage = float(OptionBoite);
    if (J->TryGetNumberField(TEXT("rendement_boite"), OptionBoite) && OptionBoite > 0 && OptionBoite <= 1) F.RendementBoite = float(OptionBoite);
    const TArray<TSharedPtr<FJsonValue>>* PointsCouple = nullptr;
    if (J->TryGetArrayField(TEXT("courbe_couple"), PointsCouple))
    {
        double AvantRPM = -1; bool Valide = PointsCouple->Num() >= 2;
        for (const auto& Point : *PointsCouple)
        {
            const TArray<TSharedPtr<FJsonValue>>* XY = nullptr; double X = 0, Y = 0;
            if (!Point->TryGetArray(XY) || XY->Num() != 2 || !(*XY)[0]->TryGetNumber(X) || !(*XY)[1]->TryGetNumber(Y) || !FMath::IsFinite(X) || !FMath::IsFinite(Y) || X <= AvantRPM || X < 0 || Y < 0 || Y > 1) { Valide = false; break; }
            F.CourbeCouple.Add(FVector2D(X,Y)); AvantRPM = X;
        }
        if (!Valide) { F.CourbeCouple.Reset(); UE_LOG(LogTemp, Warning, TEXT("[boite] courbe invalide pour %s : repli sur la courbe standard"), *Nom); }
    }
	J->TryGetStringField(TEXT("titre"), F.Titre); J->TryGetStringField(TEXT("caisse"), F.Caisse); J->TryGetStringField(TEXT("physique"), F.Physique);
	J->TryGetStringField(TEXT("roue"), F.Roue); J->TryGetStringField(TEXT("porte"), F.Porte);
	F.Charniere = Vec(J, TEXT("charniere"), F.Charniere); F.Siege = Vec(J, TEXT("siege"), F.Siege);
    F.bPoigneeExterieure = J->HasField(TEXT("ik_poignee_exterieure"));
    F.bPoigneeInterieure = J->HasField(TEXT("ik_poignee_interieure"));
    F.bCentreVolant = J->HasField(TEXT("ik_centre_volant"));
    F.PoigneeExterieure = Vec(J, TEXT("ik_poignee_exterieure"), F.PoigneeExterieure);
    F.PoigneeInterieure = Vec(J, TEXT("ik_poignee_interieure"), F.PoigneeInterieure);
    F.CentreVolant = Vec(J, TEXT("ik_centre_volant"), F.CentreVolant);
    F.CorrectionEntreeInterieure = Vec(J, TEXT("ik_correction_entree_interieure"), FVector::ZeroVector);
    F.CorrectionEntreeExterieure = Vec(J, TEXT("ik_correction_entree_exterieure"), FVector::ZeroVector);
    double ValeurIK;
    if (J->TryGetNumberField(TEXT("ik_rayon_volant"), ValeurIK)) F.RayonVolant = FMath::Clamp(float(ValeurIK), 5.f, 35.f);
    if (J->TryGetNumberField(TEXT("ik_inclinaison_volant"), ValeurIK)) F.InclinaisonVolant = float(ValeurIK);
    if (J->TryGetNumberField(TEXT("ik_rotation_volant"), ValeurIK)) F.RotationVolant = float(ValeurIK);
    if (J->TryGetNumberField(TEXT("inclinaison_siege"), ValeurIK)) F.InclinaisonSiege = FMath::Clamp(float(ValeurIK), 0.f, 30.f);
    if (J->TryGetNumberField(TEXT("ik_recul_poignet_volant"), ValeurIK)) F.ReculPoignetVolant = FMath::Clamp(float(ValeurIK), 0.f, 15.f);
	const TArray<TSharedPtr<FJsonValue>>* A = nullptr;
	if (J->TryGetArrayField(TEXT("feux_arriere"), A) && A->Num() == 2)
		for (int32 i = 0; i < 2; ++i) { const auto& P = (*A)[i]->AsArray(); F.FeuxArriere[i] = FVector(P[0]->AsNumber(), P[1]->AsNumber(), P[2]->AsNumber()); }
	if (J->TryGetArrayField(TEXT("roues"), A) && A->Num() == 4)
		for (int32 i = 0; i < 4; ++i) { const auto& P = (*A)[i]->AsArray(); F.RouesPos[i] = FVector(P[0]->AsNumber(), P[1]->AsNumber(), P[2]->AsNumber()); }
	if (J->TryGetArrayField(TEXT("maillages_roues"), A) && A->Num() == 4)
	{
		F.bRouesSpecifiques = true;
		for (int32 i = 0; i < 4; ++i) F.RouesMaillages[i] = (*A)[i]->AsString();
	}
	auto Nb = [&J](const TCHAR* C, float& V) { double D; if (J->TryGetNumberField(C, D)) V = (float)D; };
	Nb(TEXT("rayon_roue"), F.RayonRoue);
	for (int32 i = 0; i < 4; ++i) F.RayonsRoues[i] = F.RayonRoue;
	if (J->TryGetArrayField(TEXT("rayons_roues"), A) && A->Num() == 4)
		for (int32 i = 0; i < 4; ++i) F.RayonsRoues[i] = float((*A)[i]->AsNumber());
	Nb(TEXT("W"), F.W); Nb(TEXT("L"), F.L); Nb(TEXT("toit"), F.Toit); Nb(TEXT("cx"), F.Cx); Nb(TEXT("sol"), F.Sol);
	Nb(TEXT("bras_camera"), F.BrasCamera); Nb(TEXT("masse"), F.Masse); Nb(TEXT("couple"), F.Couple); Nb(TEXT("regime_max"), F.RegimeMax);
	Nb(TEXT("ralenti"), F.Ralenti); Nb(TEXT("montee"), F.Montee); Nb(TEXT("descente"), F.Descente); Nb(TEXT("pont"), F.Pont); Nb(TEXT("vmax"), F.Vmax);
	Nb(TEXT("volume_moteur"), F.VolumeMoteur);
	// (2026-11-17, point 6) suspension par voiture
	Nb(TEXT("ressort_avant"), F.RessortAvant); Nb(TEXT("ressort_arriere"), F.RessortArriere);
	Nb(TEXT("amortissement"), F.Amortissement);
	Nb(TEXT("barre_avant"), F.BarreAvant); Nb(TEXT("barre_arriere"), F.BarreArriere);
	Nb(TEXT("charge_frottement"), F.ChargeFrottement);
	if (J->TryGetArrayField(TEXT("rapports"), A) && A->Num() > 0) { F.Rapports.Reset(); for (const auto& V : *A) F.Rapports.Add((float)V->AsNumber()); }
	if (J->TryGetArrayField(TEXT("couleurs"), A))
		for (const auto& V : *A) { const auto& C = V->AsArray(); if (C.Num() >= 3) F.Couleurs.Add(FLinearColor(C[0]->AsNumber(), C[1]->AsNumber(), C[2]->AsNumber())); }
	J->TryGetStringField(TEXT("traction"), F.Traction); J->TryGetStringField(TEXT("son"), F.Son); J->TryGetStringField(TEXT("contact"), F.Contact);
	J->TryGetStringField(TEXT("ouverture"), F.Ouverture);
	return F;
}

TArray<FString> FCasaFicheVoiture::Disponibles()
{
	static TArray<FString> Noms;   // (lu une fois)
	if (Noms.Num()) return Noms;
	TArray<FString> Fichiers;
	IFileManager::Get().FindFiles(Fichiers, *(FPaths::ProjectDir() / TEXT("Donnees/voitures/*.json")), true, false);
	for (const FString& F : Fichiers) Noms.Add(FPaths::GetBaseFilename(F));
	return Noms;
}

FLinearColor FCasaFicheVoiture::CouleurAuHasard(const FString& Modele, FRandomStream& Hasard)
{
	if (Disponibles().Contains(Modele))
	{
		const FCasaFicheVoiture& F = Charger(Modele);
		if (F.Couleurs.Num()) return F.Couleurs[Hasard.RandHelper(F.Couleurs.Num())];
	}
	// palette des rues de Casablanca : beaucoup de blanc, de gris et de noir
	static const FLinearColor Palette[] = {
		FLinearColor(0.75f, 0.75f, 0.74f), FLinearColor(0.75f, 0.75f, 0.74f), FLinearColor(0.70f, 0.71f, 0.72f),
		FLinearColor(0.42f, 0.43f, 0.45f), FLinearColor(0.42f, 0.43f, 0.45f), FLinearColor(0.30f, 0.31f, 0.33f),
		FLinearColor(0.12f, 0.12f, 0.13f), FLinearColor(0.12f, 0.12f, 0.13f),
		FLinearColor(0.015f, 0.015f, 0.017f), FLinearColor(0.015f, 0.015f, 0.017f), FLinearColor(0.015f, 0.015f, 0.017f),
		FLinearColor(0.015f, 0.03f, 0.09f), FLinearColor(0.35f, 0.01f, 0.01f), FLinearColor(0.40f, 0.33f, 0.22f) };
	return Palette[Hasard.RandHelper(UE_ARRAY_COUNT(Palette))];
}

ACasaVoiture* ACasaVoiture::Creer(UWorld* Monde, const FString& Modele, const FTransform& T, const FLinearColor* Couleur)
{
	if (!Monde) return nullptr;
	ModeleSuivant = Modele;
	ACasaVoiture* V = Monde->SpawnActorDeferred<ACasaVoiture>(ACasaVoiture::StaticClass(), T, nullptr, nullptr, ESpawnActorCollisionHandlingMethod::AdjustIfPossibleButAlwaysSpawn);
	if (V) { if (Couleur) V->Couleur = *Couleur; V->FinishSpawning(T); }
	ModeleSuivant = TEXT("s600");
	return V;
}

void ACasaVoiture::Peindre(const FLinearColor& C)
{
	Couleur = C;
	CasaPeindre(GetMesh(), C); CasaPeindre(Porte, C);
    if(DegatsVisuels)DegatsVisuels->Peindre(C);
}

void CasaPeindre(UMeshComponent* M, const FLinearColor& C)
{
	if (!M) return;
	// grand taxi : sa texture porte le damier et le logo, on la garde
	if (const UStaticMeshComponent* S = Cast<UStaticMeshComponent>(M)) { if (GetNameSafe(S->GetStaticMesh()).Contains(TEXT("grand_taxi"))) return; }
	else if (const USkeletalMeshComponent* K = Cast<USkeletalMeshComponent>(M)) { if (GetNameSafe(K->GetSkeletalMeshAsset()).Contains(TEXT("grand_taxi"))) return; }
	static UMaterialInterface* Peinture = LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/Casa/Materiaux/M_Casa_Peinture.M_Casa_Peinture"));
	if (!Peinture) return;
	for (int32 i = 0; i < M->GetNumMaterials(); ++i)
	{
		UMaterialInterface* Mat = M->GetMaterial(i);
		if (!Mat) continue;
		UMaterialInstanceDynamic* D = Cast<UMaterialInstanceDynamic>(Mat);
		if (D && D->Parent != Peinture) D = nullptr;
		if (!D)
		{
			// la body_paint importée (Material sans paramètre, texture tachée) ou déjà M_Casa_Peinture (peinture.py)
			if (!Mat->GetName().Contains(TEXT("body_paint")) && Mat != Peinture) continue;
			D = UMaterialInstanceDynamic::Create(Peinture, M);
			M->SetMaterial(i, D);
		}
		D->SetVectorParameterValue(TEXT("Couleur"), C);
	}
}

void ACasaVoiture::StencilModeP(bool bActif)
{
	// Seule la voiture conduite est marquee (une vingtaine de maillages au lieu de toute la ville).
	// La valeur 1 est celle que M_Casa_Ombres_P teste ; 0 = rien a relever.
	const auto Marquer = [bActif](UMeshComponent* M)
	{
		if (!M) return;
		M->SetRenderCustomDepth(bActif);
		M->SetCustomDepthStencilValue(bActif ? 1 : 0);
	};
	Marquer(GetMesh());
	Marquer(Porte);
	for (TObjectPtr<UStaticMeshComponent>& R : Roues) Marquer(R);
}

// Roues de la S600 (tools/unreal/voiture_squelette.py) : rayon 0,34 m, largeur 0,25 m
UCasaRoueAvant::UCasaRoueAvant()
{
    bABSEnabled = true;
    bTractionControlEnabled = true;
	WheelRadius = 34.f;
	WheelWidth = 25.f;
	bAffectedByHandbrake = false;
	bAffectedBySteering = true;
	bAffectedByEngine = false;
	MaxSteerAngle = 35.5f;            // car.js maxSteer 0,62 rad
	MaxBrakeTorque = 2600.f;          // car.js brakeFront
	SuspensionMaxRaise = 10.f;
	SuspensionMaxDrop = 10.f;
	SuspensionDampingRatio = 0.5f;
	SpringRate = 440.f;               // car.js springFront 44 000 N/m -> N/cm
	FrictionForceMultiplier = 3.0f;
	CorneringStiffness = 1000.f;
	// (2026-11-17) retour aux valeurs d'origine : la courbe de derive et la charge 0.35 faisaient
	// perdre l'adherence des que la voiture glissait ; les barres 0.35/0.28 raidissaient la caisse.
}

UCasaRoueArriere::UCasaRoueArriere()
{
    bABSEnabled = true;
    bTractionControlEnabled = true;
	WheelRadius = 34.f;
	WheelWidth = 25.f;
	bAffectedByHandbrake = true;
	bAffectedBySteering = false;
	bAffectedByEngine = true;
	MaxSteerAngle = 0.f;
	MaxBrakeTorque = 1500.f;          // car.js brakeRear
	MaxHandBrakeTorque = 3200.f;      // car.js handbrake 1600 (x2 : Chaos le répartit autrement)
	SuspensionMaxRaise = 10.f;
	SuspensionMaxDrop = 10.f;
	SuspensionDampingRatio = 0.5f;
	SpringRate = 400.f;               // car.js springRear
	FrictionForceMultiplier = 3.24f;  // car.js rearGrip 1,08
	CorneringStiffness = 1000.f;
	// (2026-11-17) retour aux valeurs d'origine (voir UCasaRoueAvant).
}

// (2026-11-17, point 6) SetupVehicle lit la config physique des roues sur leur objet par défaut (CDO) :
// on y reporte la fiche du modèle juste avant l'initialisation, pour une suspension par voiture sans
// créer une classe de roue par modèle. Les valeurs par défaut de la fiche = celles des constructeurs.
void ACasaVoiture::AppliquerSuspensionFiche() const
{
	if (UCasaRoueAvant* A = GetMutableDefault<UCasaRoueAvant>())
	{
		A->SpringRate = Fiche.RessortAvant;
		A->SuspensionDampingRatio = Fiche.Amortissement;
		A->RollbarScaling = Fiche.BarreAvant;
		A->WheelLoadRatio = Fiche.ChargeFrottement;
	}
	if (UCasaRoueArriere* R = GetMutableDefault<UCasaRoueArriere>())
	{
		R->SpringRate = Fiche.RessortArriere;
		R->SuspensionDampingRatio = Fiche.Amortissement;
		R->RollbarScaling = Fiche.BarreArriere;
		R->WheelLoadRatio = Fiche.ChargeFrottement;
	}
}

static const TCHAR* NomsRoues[4] = { TEXT("wheel_fl"), TEXT("wheel_fr"), TEXT("wheel_rl"), TEXT("wheel_rr") };

ACasaVoiture::ACasaVoiture(const FObjectInitializer& ObjectInitializer)
    : Super(ObjectInitializer.SetDefaultSubobjectClass<UCasaMouvementVoiture>(VehicleMovementComponentName))
{
	PrimaryActorTick.bCanEverTick = true;

	// (2026-11-13) tout ce qui change d'une voiture à l'autre vient de sa fiche (Donnees/voitures/<nom>.json)
	Fiche = FCasaFicheVoiture::Charger(HasAnyFlags(RF_ClassDefaultObject) ? FString(TEXT("s600")) : ModeleSuivant);
	const FCasaFicheVoiture& F = Fiche;
	VitesseMaxKmh = F.Vmax;
	USkeletalMeshComponent* Corps = GetMesh();
	if (USkeletalMesh* Caisse = LoadObject<USkeletalMesh>(nullptr, *F.Caisse)) Corps->SetSkeletalMeshAsset(Caisse);
	if (UPhysicsAsset* Physique = LoadObject<UPhysicsAsset>(nullptr, *F.Physique)) Corps->SetPhysicsAsset(Physique);
	Corps->SetSimulatePhysics(true);
	Corps->SetCollisionProfileName(TEXT("Vehicle"));
	Corps->BodyInstance.bSimulatePhysics = true;
	// (2026-11-20, vidéos CodeLikeMe) zone d'overlap un peu plus grande que la caisse. Elle
	// prévient les piétons avant que leur capsule ne bloque la voiture (ragdoll/poussée).
	ZoneHeurtPietons = CreateDefaultSubobject<UBoxComponent>(TEXT("ZoneHeurtPietons"));
	ZoneHeurtPietons->SetupAttachment(Corps);
	ZoneHeurtPietons->SetBoxExtent(FVector(330.f, 125.f, 145.f));
	ZoneHeurtPietons->SetRelativeLocation(FVector(0.f, 0.f, 65.f));
	ZoneHeurtPietons->SetCollisionEnabled(ECollisionEnabled::QueryOnly);
	ZoneHeurtPietons->SetCollisionObjectType(ECC_GameTraceChannel4);   // (2026-11-21) canal « Heurt » (DefaultEngine.ini)
	ZoneHeurtPietons->SetCollisionResponseToAllChannels(ECR_Ignore);
	ZoneHeurtPietons->SetCollisionResponseToChannel(ECC_Pawn, ECR_Overlap);
	ZoneHeurtPietons->SetGenerateOverlapEvents(true);
	bAudioAncien=FParse::Param(FCommandLine::Get(),TEXT("CasaAudioAncien"));
    AudioMoteur=CreateDefaultSubobject<UCasaMoteurAudio>(TEXT("AudioMoteur"));
    DegatsVisuels=CreateDefaultSubobject<UCasaDegatsVoiture>(TEXT("DegatsVoiture"));
	MoteurRalenti = CreateDefaultSubobject<UAudioComponent>(TEXT("MoteurRalenti"));
	MoteurCharge = CreateDefaultSubobject<UAudioComponent>(TEXT("MoteurCharge"));
	// banque moteur de la fiche (essence : S600 ; sport : Ferrari, Lamborghini ; diesel : taxis) — tools/unreal/import_sons.py
	const FString Banque = F.Son==TEXT("electrique")?TEXT("Essence"):F.Son.Left(1).ToUpper()+F.Son.Mid(1);
	USoundWave* SonBas = LoadObject<USoundWave>(nullptr, *FString::Printf(TEXT("/Game/Casa/Audio/S_%s_0.S_%s_0"), *Banque, *Banque));
	USoundWave* SonHaut = LoadObject<USoundWave>(nullptr, *FString::Printf(TEXT("/Game/Casa/Audio/S_%s_1.S_%s_1"), *Banque, *Banque));
	if (!SonBas) SonBas = LoadObject<USoundWave>(nullptr, TEXT("/Game/Casa/Audio/S_Essence_0.S_Essence_0"));
	if (!SonHaut) SonHaut = LoadObject<USoundWave>(nullptr, TEXT("/Game/Casa/Audio/S_Essence_1.S_Essence_1"));
	MoteurRalenti->SetupAttachment(Corps); MoteurCharge->SetupAttachment(Corps);
	if (SonBas) MoteurRalenti->SetSound(SonBas);
	if (SonHaut) MoteurCharge->SetSound(SonHaut);
	MoteurRalenti->bAutoActivate = false; MoteurCharge->bAutoActivate = false;
	MoteurRalenti->SetVolumeMultiplier(0.f); MoteurCharge->SetVolumeMultiplier(0.f);

	UChaosWheeledVehicleMovementComponent* M = CastChecked<UChaosWheeledVehicleMovementComponent>(GetVehicleMovementComponent());
	M->Mass = F.Masse;
	M->CenterOfMassOverride = FVector(5.f, 0.f, -10.f);
	M->bEnableCenterOfMassOverride = true;
	M->ChassisHeight = 140.f;
	M->DragCoefficient = 0.30f;
	M->ChassisWidth = 190.f;

	M->WheelSetups.SetNum(4);
	for (int32 i = 0; i < 4; ++i)
	{
		M->WheelSetups[i].WheelClass = i < 2 ? UCasaRoueAvant::StaticClass() : UCasaRoueArriere::StaticClass();
		M->WheelSetups[i].BoneName = FName(NomsRoues[i]);
	}

	// Moteur et boîte (2026-11-13) : réglages de la vidéo « Chaos Vehicle Tuning » (Houman Creates, Mercedes 560 SEL) :
	// 1830 kg, couple 420 N m, 5200 tr/min au plus, ralenti 700, courbe de couple normalisée ci-dessous, montée à
	// 3800 tr/min, descente à 1700, rapports 3,87 / 2,25 / 1,44 / 1,0 / 0,82, marche arrière 2,86, 0,4 s par passage
	// (avant : car.js, 700 N m à 6200 tr/min, passages à 5800). Pont final (non montré) : 3,27.
	M->EngineSetup.MaxTorque = F.Couple;
	M->EngineSetup.MaxRPM = F.RegimeMax;
	M->EngineSetup.EngineIdleRPM = F.Ralenti;
	M->EngineSetup.EngineBrakeEffect = 0.2f;
	M->EngineSetup.EngineRevUpMOI = 5.f;
	M->EngineSetup.EngineRevDownRate = 600.f;
    M->EngineSetup.TorqueCurve.ExternalCurve = nullptr; // Never edit a curve inherited from the class default object.
	FRichCurve* Couple = M->EngineSetup.TorqueCurve.GetRichCurve();
	Couple->Reset();
	// courbe de la S600 (vidéo), étirée au régime maximal de la fiche
	const float Points[][2] = { {0, .15f}, {700, .35f}, {1000, .50f}, {2000, .80f}, {3000, .95f}, {3500, 1.f}, {4200, .85f}, {5000, .45f} };
	for (const auto& P : Points) Couple->AddKey(P[0] * F.RegimeMax / 5200.f, P[1]);
    if (F.CourbeCouple.Num() >= 2)
    {
        Couple->Reset();
        for (const FVector2D& P : F.CourbeCouple) Couple->AddKey(float(P.X), float(P.Y));
    }
    // Editable external curves, like the tutorial; JSON points remain a cook-safe fallback.
    if (!F.AssetCourbeCouple.IsEmpty())
        if (UCurveFloat* Externe = LoadObject<UCurveFloat>(nullptr, *F.AssetCourbeCouple)) M->EngineSetup.TorqueCurve.ExternalCurve = Externe;

	M->TransmissionSetup.bUseAutomaticGears = true;
	M->TransmissionSetup.bUseAutoReverse = true;
	M->TransmissionSetup.ForwardGearRatios = F.Rapports;
	M->TransmissionSetup.ReverseGearRatios = { F.RapportArriere };
	M->TransmissionSetup.FinalRatio = F.Pont;
	M->TransmissionSetup.ChangeUpRPM = F.Montee;
	M->TransmissionSetup.ChangeDownRPM = F.Descente;
	M->TransmissionSetup.GearChangeTime = F.TempsPassage;
	M->TransmissionSetup.TransmissionEfficiency = F.RendementBoite;

	M->DifferentialSetup.DifferentialType = F.Traction == TEXT("integrale") ? EVehicleDifferential::AllWheelDrive : F.Traction == TEXT("traction") ? EVehicleDifferential::FrontWheelDrive : EVehicleDifferential::RearWheelDrive;
	M->SteeringSetup.SteeringType = ESteeringType::AngleRatio;
	M->SteeringSetup.AngleRatio = 0.7f;
	FRichCurve* Dir = M->SteeringSetup.SteeringCurve.GetRichCurve();
	// Direction : la courbe SteeringCurve est en miles/heure. Reduction douce avec la vitesse
	// (2026-11-17 : la premiere version coupait trop le braquage des 60 km/h -> voiture qui sous-vire).
	Dir->Reset();
	Dir->AddKey(0.f, 1.f);      // 0 km/h
	Dir->AddKey(20.f, 0.96f);   // 32 km/h
	Dir->AddKey(37.f, 0.90f);   // 60 km/h
	Dir->AddKey(60.f, 0.82f);   // 96 km/h
	Dir->AddKey(93.f, 0.70f);   // 150 km/h
	Dir->AddKey(120.f, 0.60f);  // 193 km/h

	// Caméra de poursuite (ETUDE.md : caméra du « Petit Soleil »)
	// (2026-11-19) le bras est fixé à la caisse par un ancrage rigide : StabiliserCamera()
	// ne transmet que le cap (yaw), sans tangage ni roulis. Aucun lag, aucun filtre : toute
	// interpolation (native ou maison) donnait un retard variable avec la vitesse, visible
	// comme un va-et-vient de distance (« la caméra approche et s'éloigne »).
	AncreCamera = CreateDefaultSubobject<UCasaAncreCamera>(TEXT("AncreCamera"));
	AncreCamera->SetupAttachment(Corps);
	AncreCamera->SetUsingAbsoluteRotation(true);
	Bras = CreateDefaultSubobject<USpringArmComponent>(TEXT("Bras"));
	Bras->SetupAttachment(AncreCamera);
	Bras->PrimaryComponentTick.TickGroup = TG_PostPhysics;
	Bras->AddTickPrerequisiteComponent(AncreCamera);
	DistanceCameraCible = F.BrasCamera * 1.25f;
	Bras->TargetArmLength = DistanceCameraCible;
	Bras->SocketOffset = FVector(0.f, 0.f, 160.f);
	Bras->SetRelativeRotation(FRotator(-8.f, 0.f, 0.f));
	Bras->bEnableCameraLag = false;
	Bras->bEnableCameraRotationLag = false;
	Bras->bInheritPitch = false;
	Bras->bInheritRoll = false;
	// (2026-11-19) la sonde native du SpringArm raccourcit le bras d'un coup dès qu'une
	// bordure, un poteau ou la route elle-même (bras incliné vers le bas) effleure le
	// rayon ; la caméra « collait » à la caisse, puis se rapprochait encore à
	// l'accélération quand la caisse s'affaisse. Distance de poursuite fixe : plus de zoom.
	Bras->bDoCollisionTest = false;
	Camera = CreateDefaultSubobject<UCasaCameraVoiture>(TEXT("Camera"));
	Camera->SetupAttachment(Bras, USpringArmComponent::SocketName);
	Camera->AddTickPrerequisiteComponent(Bras);
	Camera->FieldOfView = 75.f;

	// Roues visibles
	UStaticMesh* Maillages[4] = {};
	for (int32 i = 0; i < 4; ++i)
	{
		const FString& CheminRoue = F.RouesMaillages[i].IsEmpty() ? F.Roue : F.RouesMaillages[i];
		Maillages[i] = LoadObject<UStaticMesh>(nullptr, *CheminRoue);
		if (!Maillages[i] && CheminRoue != F.Roue) Maillages[i] = LoadObject<UStaticMesh>(nullptr, *F.Roue);
	}
	// Chaque roue utilise maintenant son mesh et son rayon mesur? (export corrig? des meshes partag?s).
	for (int32 i = 0; i < 4; ++i)
	{
		UStaticMeshComponent* R = CreateDefaultSubobject<UStaticMeshComponent>(FName(*FString::Printf(TEXT("Roue_%s"), NomsRoues[i])));
		R->SetupAttachment(Corps);
		R->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		if (Maillages[i]) R->SetStaticMesh(Maillages[i]);
		Roues.Add(R);
	}
	// portière conducteur : charnière en (0,5687 ; 0,9733 ; 0,4995) m dans Blender = (x, -y, z) dans la caisse

	Porte = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Porte"));
	Porte->SetupAttachment(Corps);
	Porte->SetRelativeLocation(F.Charniere);   // charnière de la portière détectée (voiture_squelette.py --porte, 2026-11-13)
	Porte->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	if (UStaticMesh* MP = LoadObject<UStaticMesh>(nullptr, *F.Porte)) Porte->SetStaticMesh(MP);
}

void ACasaVoiture::OuvrirPorte(float A)
{
	// l'arrière de la portière part vers l'extérieur (-Y) quand le lacet augmente
	A = FMath::Clamp(A, 0.f, 1.f);
	if (!Porte) return;
	// (2026-11-13) portière en ciseaux (Aventador) : elle pivote vers le haut autour d'un axe transversal à l'avant
	// (tangage négatif : l'arrière monte), un peu ouverte vers l'extérieur
	if (Fiche.Ouverture == TEXT("ciseaux")) Porte->SetRelativeRotation(FRotator(-72.f * A, 10.f * A, 0.f));
	else Porte->SetRelativeRotation(FRotator(0.f, 64.f * A, 0.f));
}

// Le Physics Asset fait par l'import glTF a une boîte fausse (2,5 m de haut, la caisse repose dessus, roues en l'air) :
// au chargement, le corps de l'os racine devient une boîte calée sur la caisse, 30 cm au-dessus du bas (garde au sol),
// les autres corps (roues) sont vidés. Modifie l'asset en mémoire, une fois.
void ACasaVoiture::PreRegisterAllComponents()
{
	Super::PreRegisterAllComponents();
	USkeletalMeshComponent* Sk = GetMesh();
	USkeletalMesh* Asset = Sk ? Sk->GetSkeletalMeshAsset() : nullptr;
	UPhysicsAsset* PA = Sk ? Sk->GetPhysicsAsset() : nullptr;
	if (!Asset || !PA || PA->SkeletalBodySetups.Num() == 0) return;
	static TSet<UPhysicsAsset*> Faits;
	if (Faits.Contains(PA)) return;
	Faits.Add(PA);
	const FReferenceSkeleton& Ref = Asset->GetRefSkeleton();
	const FName Racine = Ref.GetBoneName(0);
	const FTransform RT = Ref.GetRefBonePose()[0];
	const FBox B = Asset->GetImportedBounds().GetBox();
	const float Bas = B.Min.Z + 30.f;
	const FVector Centre((B.Min.X + B.Max.X) * 0.5f, (B.Min.Y + B.Max.Y) * 0.5f, (Bas + B.Max.Z) * 0.5f);
	const FVector Taille((B.Max.X - B.Min.X) * 0.97f, (B.Max.Y - B.Min.Y) * 0.95f, B.Max.Z - Bas);
	const float Ech = FMath::Max(RT.GetScale3D().GetAbsMax(), KINDA_SMALL_NUMBER);
	for (USkeletalBodySetup* Bs : PA->SkeletalBodySetups)
	{
		if (!Bs) continue;
		Bs->AggGeom.EmptyElements();
		if (Bs->BoneName != Racine) continue;
		FKBoxElem Boite(Taille.X / Ech, Taille.Y / Ech, Taille.Z / Ech);
		Boite.Center = RT.InverseTransformPosition(Centre);
		Boite.Rotation = RT.GetRotation().Inverse().Rotator();
		Bs->AggGeom.BoxElems.Add(Boite);
		Bs->InvalidatePhysicsData();
		Bs->CreatePhysicsMeshes();
	}
	PA->UpdateBodySetupIndexMap();
	PA->UpdateBoundsBodiesArray();
	UE_LOG(LogTemp, Display, TEXT("[casa] voiture : corps refait, racine %s, bornes %s, boîte %s centre %s (échelle os %.2f)"),
		*Racine.ToString(), *B.ToString(), *Taille.ToString(), *Centre.ToString(), Ech);
}

void ACasaVoiture::BeginPlay()
{
	Super::BeginPlay();
	PrechargerContact();
	if (ZoneHeurtPietons)
	{
		ZoneHeurtPietons->OnComponentBeginOverlap.AddDynamic(this, &ACasaVoiture::DebutHeurtPieton);
		ZoneHeurtPietons->OnComponentEndOverlap.AddDynamic(this, &ACasaVoiture::FinHeurtPieton);
	}
	if (UChaosWheeledVehicleMovementComponent* M = Cast<UChaosWheeledVehicleMovementComponent>(GetVehicleMovementComponent()))
		for (int32 i = 0; i < M->Wheels.Num() && i < 4; ++i) M->SetWheelRadius(i, Fiche.RayonsRoues[i]);
	Peindre(Couleur.A >= 0.f ? Couleur : (Fiche.Couleurs.Num() ? Fiche.Couleurs[0] : FLinearColor(0.42f, 0.43f, 0.45f)));
	UE_LOG(LogTemp, Display, TEXT("[voiture] %s (%s) : rayon des roues %.1f cm, siège %s, couleur %s"), *Fiche.Titre, *Fiche.Nom, Fiche.RayonRoue, *Fiche.Siege.ToString(), *Couleur.ToString());
	PositionsRoues.SetNum(4);
	for (int32 i = 0; i < 4; ++i)
	{
		const int32 Os = GetMesh()->GetBoneIndex(FName(NomsRoues[i]));
		if (FBodyInstance* Corps = GetMesh()->GetBodyInstance(FName(NomsRoues[i]))) Corps->SetCollisionEnabled(ECollisionEnabled::NoCollision);  // Chaos fait ses roues par lancer de rayons
		PositionsRoues[i] = Os != INDEX_NONE ? GetMesh()->GetSocketTransform(FName(NomsRoues[i]), RTS_Component).GetLocation() : FVector::ZeroVector;
		UE_LOG(LogTemp, Display, TEXT("[casa] voiture : roue %s en %s (composant), maillage %s, bornes %s, visible %d"), NomsRoues[i], *PositionsRoues[i].ToString(),
			Roues.IsValidIndex(i) && Roues[i] ? *GetNameSafe(Roues[i]->GetStaticMesh()) : TEXT("-"),
			Roues.IsValidIndex(i) && Roues[i] && Roues[i]->GetStaticMesh() ? *Roues[i]->GetStaticMesh()->GetBounds().BoxExtent.ToString() : TEXT("-"),
			Roues.IsValidIndex(i) && Roues[i] ? Roues[i]->IsVisible() : -1);
	}
	// ancrage rigide : la caméra garde une distance exactement constante de la caisse,
	// y compris pendant les accélérations (aucun filtre, aucun retard).
	if (AncreCamera) AncreCamera->SetWorldLocationAndRotation(GetActorLocation(), FRotator(0.f, GetActorRotation().Yaw, 0.f));
}

// La boîte d'overlap prévient le piéton avant le contact physique : c'est le point clé des deux
// tutoriels CodeLikeMe. Vitesse en unités/s, seuil de ragdoll = 500 dans ACasaPieton.
void ACasaVoiture::DebutHeurtPieton(UPrimitiveComponent*, AActor* Autre, UPrimitiveComponent*, int32, bool, const FHitResult&)
{
	// (2026-11-21) interface au lieu d'un cast vers ACasaPieton : la voiture ne depend plus de la classe du pieton.
	if (ICasaCibleHeurt* Pieton = Cast<ICasaCibleHeurt>(Autre))
	{
		const float Vitesse = GetVelocity().Size();
		UE_LOG(LogTemp, Display, TEXT("[heurt-pieton] overlap %s par %s vitesse=%.0fcm/s"), *GetNameSafe(Autre), *GetName(), Vitesse);
		Pieton->OnVehicleHit(this, GetActorLocation(), GetVelocity());
	}
}

void ACasaVoiture::FinHeurtPieton(UPrimitiveComponent*, AActor* Autre, UPrimitiveComponent*, int32)
{
	if (ICasaCibleHeurt* Pieton = Cast<ICasaCibleHeurt>(Autre)) Pieton->OnVehicleHitEnd(this);
}

void ACasaVoiture::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	// sur le toit ou sur le flanc plus de 2 s, presque à l'arrêt : remise sur ses roues
	if (GetActorUpVector().Z < 0.3f && GetVelocity().Size() < 300.f) Retournee += DeltaSeconds; else Retournee = 0.f;
	if (Retournee > 2.f)
	{
		Retournee = 0.f;
		GetMesh()->SetPhysicsLinearVelocity(FVector::ZeroVector); GetMesh()->SetPhysicsAngularVelocityInDegrees(FVector::ZeroVector);
		SetActorLocationAndRotation(GetActorLocation() + FVector(0, 0, 120.f), FRotator(0.f, GetActorRotation().Yaw, 0.f), false, nullptr, ETeleportType::TeleportPhysics);
	}
	Commandes(DeltaSeconds);
	PoserRoues();
	// (2026-11-23) -CasaDiagRoues : 10 s après l'apparition, rayon vertical sous chaque roue -> ce qu'il touche (voiture qui flottait)
	if (!bDiagRouesFait && GetWorld() && GetWorld()->GetTimeSeconds() > 10.0 && FParse::Param(FCommandLine::Get(), TEXT("CasaDiagRoues")))
	{
		bDiagRouesFait = true;
		UChaosWheeledVehicleMovementComponent* MD = Cast<UChaosWheeledVehicleMovementComponent>(GetVehicleMovementComponent());
		FCollisionQueryParams Q(TEXT("DiagRoues"), true, this);
		for (int32 i = 0; i < 4 && MD && i < MD->Wheels.Num(); ++i)
		{
			const FVector Centre = GetMesh()->GetComponentTransform().TransformPosition(PositionsRoues.IsValidIndex(i) ? PositionsRoues[i] : FVector::ZeroVector);
			FHitResult H;
			const bool bTouche = GetWorld()->LineTraceSingleByChannel(H, Centre + FVector(0, 0, 60.f), Centre - FVector(0, 0, 200.f), ECC_WorldStatic, Q);
			UE_LOG(LogTemp, Display, TEXT("[diag roues] %s centre Z=%.1f, sol touché Z=%.1f par %s / %s, offset suspension %.1f, en l'air %d, rayon %.1f"),
				NomsRoues[i], Centre.Z, bTouche ? H.ImpactPoint.Z : -9999.f, bTouche ? *GetNameSafe(H.GetActor()) : TEXT("-"), bTouche ? *GetNameSafe(H.GetComponent()) : TEXT("-"),
				MD->Wheels[i]->GetSuspensionOffset(), MD->Wheels[i]->IsInAir() ? 1 : 0, MD->Wheels[i]->GetWheelRadius());
		}
		UE_LOG(LogTemp, Display, TEXT("[diag roues] acteur Z=%.1f"), GetActorLocation().Z);
	}
	if (UChaosWheeledVehicleMovementComponent* M = Cast<UChaosWheeledVehicleMovementComponent>(GetVehicleMovementComponent()))
	{
		const bool Conduit = GetController() != nullptr && !(DegatsVisuels && DegatsVisuels->EstHorsService());
		if (Conduit != bContact) Contact(Conduit);
		// le moteur prend ~0,9 s après le démarreur, s'éteint en 0,6 s à la coupure
		if (AttenteDemarrage > 0.f) AttenteDemarrage -= DeltaSeconds;
		const float Cible = bContact && AttenteDemarrage <= 0.f ? 1.f : 0.f;
		Allume = FMath::FInterpConstantTo(Allume, Cible, DeltaSeconds, Cible > Allume ? 2.5f : 1.7f);
        if(!bAudioAncien && AudioMoteur && AudioMoteur->EstPret())
            AudioMoteur->Actualiser(DeltaSeconds,M->GetEngineRotationSpeed(),FMath::Abs(M->GetThrottleInput()),Allume);
        else
        {
		const float RPM = FMath::Max(800.f, M->GetEngineRotationSpeed());
		// comme la vidéo : fondu enchaîné ralenti -> charge selon le régime (Map Range 900..3200 tr/min), hauteur selon le régime
		const float K = Fiche.RegimeMax / 5200.f;   // banques réglées sur la S600 (5200 tr/min) : régime ramené à son échelle
		const float Charge = FMath::SmoothStep(900.f * K, 3200.f * K, RPM);
		const float Volume = Allume * Fiche.VolumeMoteur * (.22f + .10f * FMath::Abs(M->GetThrottleInput()));
		if (Allume <= 0.f) { if (MoteurRalenti->IsPlaying()) MoteurRalenti->Stop(); if (MoteurCharge->IsPlaying()) MoteurCharge->Stop(); }
		else { if (!MoteurRalenti->IsPlaying()) MoteurRalenti->Play(); if (!MoteurCharge->IsPlaying()) MoteurCharge->Play(); }
		MoteurRalenti->SetPitchMultiplier(FMath::Clamp(RPM / (850.f * K), .85f, 1.8f));
		MoteurCharge->SetPitchMultiplier(FMath::Clamp(RPM / (2300.f * K), .7f, 1.8f));
		MoteurRalenti->SetVolumeMultiplier(Volume * FMath::Sqrt(1.f - Charge));
		MoteurCharge->SetVolumeMultiplier(Volume * FMath::Sqrt(Charge));
        }
	}
}

void ACasaVoiture::Contact(bool bOn)
{
	bContact = bOn;
    if(!bAudioAncien && AudioMoteur && AudioMoteur->Contact(bOn))
    {
        AttenteDemarrage=bOn?AudioMoteur->DelaiDemarrage():0.f;
        return;
    }
	// sons de démarrage / coupure de City Sample selon la fiche (Sedan, SportsCar, Hatchback, SUV, MiniVan)
	const FString& Ty = Fiche.Contact;
	const FString Pref = Ty == TEXT("SportsCar") ? TEXT("Sport") : Ty;
	const FString Dossier = FString::Printf(TEXT("/Game/Audio/Vehicles/Metasounds/%s/%s/"), *Ty, Ty == TEXT("SportsCar") ? TEXT("wavs") : TEXT("wav"));
	const FString Fichier = Ty == TEXT("SportsCar") ? FString::Printf(TEXT("sfx_veh_Sport_Ignition_%s_nl_01"), bOn ? TEXT("On") : TEXT("Off"))
		: FString::Printf(TEXT("sfx_Veh_%s_Ignition_%s_nl"), *Pref, bOn ? TEXT("On") : TEXT("Off"));
	// (2026-11-21) cache async : aucun chargement synchrone au moment de monter/descendre de voiture.
	USoundBase* S = nullptr;
	const FString Cle = Dossier + Fichier + TEXT(".") + Fichier;
	if (TObjectPtr<USoundBase>* Trouve = CacheContact.Find(Cle)) S = *Trouve;
	if (!S)
	{
		const FString Repli = FString::Printf(TEXT("/Game/Audio/Vehicles/Metasounds/Sedan/wav/sfx_Veh_Sedan_Ignition_%s_nl.sfx_Veh_Sedan_Ignition_%s_nl"), bOn ? TEXT("On") : TEXT("Off"), bOn ? TEXT("On") : TEXT("Off"));
		if (TObjectPtr<USoundBase>* Trouve = CacheContact.Find(Repli)) S = *Trouve;
	}
	if (S) UGameplayStatics::PlaySoundAtLocation(this, S, GetActorLocation(), bOn ? .8f : .6f);
	AttenteDemarrage = bOn ? .9f : 0.f;
	UE_LOG(LogTemp, Display, TEXT("[moteur] contact %s"), bOn ? TEXT("mis") : TEXT("coupé"));
}

void ACasaVoiture::Commandes(float DeltaSeconds)
{
	APlayerController* PC = Cast<APlayerController>(GetController());
	UChaosWheeledVehicleMovementComponent* M = CastChecked<UChaosWheeledVehicleMovementComponent>(GetVehicleMovementComponent());
	if (bArret || (DegatsVisuels && DegatsVisuels->EstHorsService())) { M->SetThrottleInput(0.f); M->SetBrakeInput(1.f); M->SetSteeringInput(0.f); M->SetHandbrakeInput(true); return; }
	if (!PC) { M->SetThrottleInput(0.f); M->SetBrakeInput(0.3f); return; }
	auto Bas = [PC](const FKey& K) { return PC->IsInputKeyDown(K) ? 1.f : 0.f; };
	float Gaz = FMath::Max3(Bas(EKeys::W), Bas(EKeys::Z), Bas(EKeys::Up));
	Gaz = FMath::Max(Gaz, PC->GetInputAnalogKeyState(EKeys::Gamepad_RightTriggerAxis));
	float Frein = FMath::Max(Bas(EKeys::S), Bas(EKeys::Down));
	Frein = FMath::Max(Frein, PC->GetInputAnalogKeyState(EKeys::Gamepad_LeftTriggerAxis));
	float Volant = Bas(EKeys::D) + Bas(EKeys::Right) - Bas(EKeys::A) - Bas(EKeys::Q) - Bas(EKeys::Left);
	Volant += PC->GetInputAnalogKeyState(EKeys::Gamepad_LeftX);
	if (TestGaz >= 0.f) { Gaz = TestGaz; Volant = TestVolant; }
    if (TestFrein >= 0.f) Frein = FMath::Clamp(TestFrein, 0.f, 1.f);
	const float Kmh = FMath::Abs(M->GetForwardSpeed()) * 0.036f;
	// Le couple baisse sur les derniers km/h avant la vitesse maximale, au lieu de couper net.
	if (VitesseMaxKmh > 0.f) Gaz *= FMath::Clamp((VitesseMaxKmh + 2.f - Kmh) / 2.f, 0.f, 1.f);
	M->SetThrottleInput(Gaz*(DegatsVisuels?FMath::Clamp(DegatsVisuels->Sante()*1.3f,.25f,1.f):1.f));
	M->SetBrakeInput(Frein);
	const float CibleVolant = FMath::Clamp(Volant, -1.f, 1.f);
	const float ReponseVolant = FMath::Abs(CibleVolant) > FMath::Abs(VolantApplique) ? 5.5f : 8.f;
	VolantApplique = FMath::FInterpTo(VolantApplique, CibleVolant, DeltaSeconds, ReponseVolant);
	M->SetSteeringInput(VolantApplique);
	const bool bFreinMain = PC->IsInputKeyDown(EKeys::SpaceBar) || PC->IsInputKeyDown(EKeys::Gamepad_FaceButton_Right);
	M->SetHandbrakeInput(bFreinMain);
	// (2026-11-30, Sleeping Dogs V10 Lot P3) Aide arcade au contre-braquage en drift (evite le tete-a-queue brutal)
	if (bFreinMain && Kmh > 25.f && GetMesh() && GetMesh()->IsSimulatingPhysics())
	{
		FVector Ang = GetMesh()->GetPhysicsAngularVelocityInDegrees();
		const float MaxLacet = 108.f;
		if (FMath::Abs(Ang.Z) > MaxLacet) Ang.Z = FMath::FInterpTo(Ang.Z, FMath::Clamp(Ang.Z, -MaxLacet, MaxLacet), DeltaSeconds, 9.f);
		if (CibleVolant * Ang.Z < -12.f) Ang.Z = FMath::FInterpTo(Ang.Z, 0.f, DeltaSeconds, 5.5f);
		GetMesh()->SetPhysicsAngularVelocityInDegrees(Ang, false);
	}

	// (2026-11-30, Sleeping Dogs V9 Lot P2) Action Ram (Maj Gauche + Q/D pour coup lateral, ou coup frontal)
	if (CooldownRam > 0.f) CooldownRam = FMath::Max(0.f, CooldownRam - DeltaSeconds);
	if (SecousseRam > 0.f) SecousseRam = FMath::Max(0.f, SecousseRam - DeltaSeconds);
	const bool bRam = PC->IsInputKeyDown(EKeys::LeftShift) || PC->IsInputKeyDown(EKeys::Gamepad_LeftThumbstick);
	if (bRam && !bToucheRam && CooldownRam <= 0.f && Kmh > 18.f && GetMesh() && GetMesh()->IsSimulatingPhysics())
	{
		CooldownRam = 1.6f;
		SecousseRam = 0.30f;
		DirectionRam = FMath::Abs(CibleVolant) > 0.15f ? FMath::Sign(CibleVolant) : 0.f;
		const FVector Impulsion = DirectionRam != 0.f
			? (GetActorRightVector() * (DirectionRam * 720.f) + GetActorForwardVector() * 220.f)
			: (GetActorForwardVector() * 640.f);
		GetMesh()->AddImpulse(Impulsion, NAME_None, true);
		if (UCasaSonsVoiture* SV = FindComponentByClass<UCasaSonsVoiture>()) SV->DeclencherRam(DirectionRam);
		UE_LOG(LogTemp, Display, TEXT("[conduite] action ram dir=%.0f kmh=%.1f"), DirectionRam, Kmh);
	}
	bToucheRam = bRam;

	// caméra : la souris tourne le bras autour de la voiture, il revient derrière tout seul
	float Dx = 0, Dy = 0; PC->GetInputMouseDelta(Dx, Dy);
	Dx += PC->GetInputAnalogKeyState(EKeys::Gamepad_RightX) * DeltaSeconds * 65.f;
	Dy += PC->GetInputAnalogKeyState(EKeys::Gamepad_RightY) * DeltaSeconds * 45.f;
	FRotator R = Bras->GetRelativeRotation();
	// (2026-11-23, l'utilisateur : « l'angle revient rapidement ») la vue choisie à la souris reste 2,5 s, puis revient
	// doucement derrière, et seulement si la voiture roule (plus de 10 km/h)
	if (FMath::Abs(Dx) > 0.01f || FMath::Abs(Dy) > 0.01f) TempsSansSouris = 0.f; else TempsSansSouris += DeltaSeconds;
	const float Retour = (TempsSansSouris > 2.5f && Kmh > 10.f) ? 0.45f * FMath::Clamp((TempsSansSouris - 2.5f) / 1.5f, 0.f, 1.f) : 0.f;
	// (2026-11-30, Sleeping Dogs V7) Vue arriere instantanee (C / clic molette / stick droit) + FOV dynamique vitesse
	const bool bArriere = PC->IsInputKeyDown(EKeys::C) || PC->IsInputKeyDown(EKeys::MiddleMouseButton) || PC->IsInputKeyDown(EKeys::Gamepad_RightThumbstick);
	if (bArriere && !bRegardArriere) { LacetAvantArriere = R.Yaw; bRegardArriere = true; }
	else if (!bArriere && bRegardArriere) { R.Yaw = LacetAvantArriere; bRegardArriere = false; TempsSansSouris = 0.f; }
	if (bRegardArriere)
	{
		R.Yaw = 180.f;
		R.Pitch = -6.f;
	}
	else
	{
		R.Yaw = FMath::Abs(Dx) > 0.01f ? FRotator::NormalizeAxis(R.Yaw + Dx * 2.f) : (Retour > 0.f ? FMath::FInterpTo(R.Yaw, 0.f, DeltaSeconds, Retour) : R.Yaw);
		R.Pitch = FMath::Clamp(R.Pitch + Dy * 2.f, -40.f, 5.f);
	}
	Bras->SetRelativeRotation(R);
	if (Camera)
	{
		const float KickRam = SecousseRam > 0.f ? FMath::Sin((SecousseRam / 0.30f) * PI) * 4.5f : 0.f;
		const float FovCible = FMath::GetMappedRangeValueClamped(FVector2D(25.f, 160.f), FVector2D(75.f, 86.f), Kmh) + KickRam;
		Camera->FieldOfView = FMath::FInterpTo(Camera->FieldOfView, FovCible, DeltaSeconds, SecousseRam > 0.f ? 14.f : 3.5f);
	}
	// Seule une demande du joueur change la distance, jamais la vitesse ou les obstacles.
	const float Molette = PC->GetInputAnalogKeyState(EKeys::MouseWheelAxis);
	const float Clavier = (Bas(EKeys::PageUp) - Bas(EKeys::PageDown)) * 400.f * DeltaSeconds;
	DistanceCameraCible = FMath::Clamp(DistanceCameraCible - Molette * 100.f + Clavier,
		Fiche.BrasCamera * .9f, Fiche.BrasCamera * 2.4f);
	Bras->TargetArmLength = FMath::Lerp(Bras->TargetArmLength, DistanceCameraCible,
		1.f - FMath::Exp(-8.f * DeltaSeconds));
}

void ACasaVoiture::StabiliserCamera(float DeltaSeconds)
{
	if (!AncreCamera) return;
	// Position rigide sans retard a l'acceleration ; seul le cap suit progressivement
	// le virage, pour montrer les flancs sans reintroduire de pompage longitudinal.
	const FVector PositionCaisse = GetActorLocation();
	const float CapCaisse = GetActorRotation().Yaw;
	float CapVue = AncreCamera->GetComponentRotation().Yaw;
	if (!bCapCameraInitialise || FVector::DistSquared(PositionCaisse, DernierePositionCamera) > FMath::Square(3000.f))
	{
		CapVue = CapCaisse;
		bCapCameraInitialise = true;
	}
	else
	{
		const float Ecart = FMath::FindDeltaAngleDegrees(CapVue, CapCaisse);
		CapVue += Ecart * (1.f - FMath::Exp(-3.f * DeltaSeconds));
		CapVue = CapCaisse + FMath::Clamp(FMath::FindDeltaAngleDegrees(CapCaisse, CapVue), -60.f, 60.f);
	}
	DernierePositionCamera = PositionCaisse;
	const FRotator Cap(0.f, CapVue, 0.f);
	AncreCamera->SetWorldLocationAndRotation(PositionCaisse, Cap);
}

void ACasaVoiture::DiagnostiquerCamera(float DeltaSeconds)
{
	// Mesure apres le calcul du bras, jamais avec la position camera de l'image precedente.
	// Diagnostic ponctuel (-CasaLogCam) : la distance caméra <-> caisse doit rester
	// rigoureusement constante (615 cm = sqrt(594^2 + 160^2)), même à grande vitesse.
	if (FParse::Param(FCommandLine::Get(), TEXT("CasaLogCam")))
	{
		static float DepuisLog = 0.f;
		DepuisLog += DeltaSeconds;
		if (DepuisLog >= 0.1f)
		{
			DepuisLog = 0.f;
			const FVector Caisse = GetMesh()->GetComponentLocation();
			const FVector Cam = Camera ? Camera->GetComponentLocation() : FVector::ZeroVector;
			const FVector Ancre = AncreCamera->GetComponentLocation();
			const float KmhDiag = Cast<UChaosWheeledVehicleMovementComponent>(GetVehicleMovementComponent())
				? Cast<UChaosWheeledVehicleMovementComponent>(GetVehicleMovementComponent())->GetForwardSpeed() * 0.036f : 0.f;
			UE_LOG(LogTemp, Display, TEXT("[camdiag] t=%.2f kmh=%.1f caisseZ=%.2f ancreZ=%.2f camZ=%.2f distCaisseCam=%.2f distCaisseAncre=%.2f bras=%.2f capRetard=%.2f distanceCible=%.2f"),
				GetWorld()->GetTimeSeconds(), KmhDiag, Caisse.Z, Ancre.Z, Cam.Z,
				FVector::Distance(Caisse, Cam), FVector::Distance(Caisse, Ancre),
				Bras ? Bras->TargetArmLength : -1.f,
				FMath::FindDeltaAngleDegrees(AncreCamera->GetComponentRotation().Yaw, GetActorRotation().Yaw), DistanceCameraCible);
		}
	}
}

void ACasaVoiture::PoserRoues()
{
	UChaosWheeledVehicleMovementComponent* M = CastChecked<UChaosWheeledVehicleMovementComponent>(GetVehicleMovementComponent());
	if (PositionsRoues.Num() != 4) return;
	for (int32 i = 0; i < 4 && i < M->Wheels.Num(); ++i)
	{
		const UChaosVehicleWheel* W = M->Wheels[i];
		if (!W || !Roues[i]) continue;
		const FVector P = PositionsRoues[i] + FVector(0.f, 0.f, W->GetSuspensionOffset());
		Roues[i]->SetRelativeLocation(P);
		const bool Droite = (i % 2) == 1;   // wheel_fr, wheel_rr
		const bool RetournerMesh = Droite && !Fiche.bRouesSpecifiques;
		const float SensRotation = Droite ? W->GetRotationAngle() : -W->GetRotationAngle();
		Roues[i]->SetRelativeRotation(FRotator(SensRotation, W->GetSteerAngle() + (RetournerMesh ? 180.f : 0.f), 0.f));
	}
}

FVector ACasaVoiture::CiblePoignee(bool bExterieure) const
{
    const FCasaFicheVoiture& F = Fiche;
    // Defaults match the existing entry-system anchors. Overrides are in closed-body cm.
    const FVector Exterieur((F.Cx - F.L * .09f) * 100.f, -F.W * .99f * 100.f, (F.Sol + F.Toit * .72f) * 100.f);
    const FVector Interieur((F.Cx + F.L * .045f + .15f) * 100.f, -F.W * .77f * 100.f, (F.Sol + F.Toit * .51f + .0325f) * 100.f);
    const FVector Fermee = bExterieure ? (F.bPoigneeExterieure ? F.PoigneeExterieure : Exterieur) : (F.bPoigneeInterieure ? F.PoigneeInterieure : Interieur);
    return Porte ? Porte->GetComponentTransform().TransformPosition(Fermee - F.Charniere) : GetMesh()->GetComponentTransform().TransformPosition(Fermee);
}

FVector ACasaVoiture::CibleVolant(int32 Main) const
{
    const FCasaFicheVoiture& F = Fiche;
    const FVector Centre = F.bCentreVolant ? F.CentreVolant : F.Siege + FVector(35.f, 0.f, 40.f);
    const FVector Axe = FRotator(-F.InclinaisonVolant, 0.f, 0.f).Vector();
    const FQuat Rotation(Axe, FMath::DegreesToRadians(VolantApplique * F.RotationVolant));
    return GetMesh()->GetComponentTransform().TransformPosition(Centre - Axe * F.ReculPoignetVolant + Rotation.RotateVector(FVector(0.f, Main == 0 ? -F.RayonVolant : F.RayonVolant, 0.f)));
}
// declencheur F9

// patch LC7
// patch LC7b
