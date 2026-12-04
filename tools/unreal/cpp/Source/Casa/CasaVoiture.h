// Voiture du joueur (Mercedes S600 du jeu) sur Chaos Vehicles, 2026-11-12.
// Réglages repris de src/car.js (SPEC) : 1830 kg, couple 700 N m, boîte 5 rapports, propulsion, 150 km/h maximum.
// Commandes lues directement au clavier / à la manette (pas d'assets d'entrée) : Z/W ou Haut accélère, S ou Bas
// freine puis recule, Q/A et D tournent, Espace frein à main ; caméra de poursuite qui traîne.
// Les roues sont des maillages à part, posés et tournés ici d'après l'état des roues de Chaos.
#pragma once

#include "CoreMinimal.h"
#include "WheeledVehiclePawn.h"
#include "ChaosVehicleWheel.h"
#include "CasaInterfaces.h"
#include "CasaVoiture.generated.h"

class USpringArmComponent;
class UCameraComponent;
class USceneComponent;
class UStaticMeshComponent;
class UBoxComponent;
class UPrimitiveComponent;
class USoundBase;
struct FHitResult;

UCLASS()
class CASA_API UCasaRoueAvant : public UChaosVehicleWheel
{
	GENERATED_BODY()
public:
	UCasaRoueAvant();
};

UCLASS()
class CASA_API UCasaRoueArriere : public UChaosVehicleWheel
{
	GENERATED_BODY()
public:
	UCasaRoueArriere();
};

// Fiche d'une voiture (2026-11-13, base modulaire comme la vidéo « Modular Vehicle System », Houman Creates partie 11) :
// une seule classe de voiture (ACasaVoiture = « BP_Base_Chaos_Vehicle ») et, par modèle, une fiche
// Donnees/voitures/<nom>.json (tools/unreal/voitures_fiches.py) : maillages, portière, siège, roues, moteur, sons.
// Repère de la caisse : cm, x avant, -y = côté conducteur (gauche). Valeurs par défaut : la S600.
struct CASA_API FCasaFicheVoiture
{
	FString Nom = TEXT("s600"), Titre = TEXT("Mercedes S600");
	FString Caisse = TEXT("/Game/Casa/Voitures/S600/SK_S600.SK_S600"), Physique = TEXT("/Game/Casa/Voitures/S600/PA_S600.PA_S600");
	FString Roue = TEXT("/Game/Casa/Voitures/S600/SM_S600_wheel_fl.SM_S600_wheel_fl"), Porte = TEXT("/Game/Casa/Voitures/S600/SM_S600_porte.SM_S600_porte");
	FVector Charniere = FVector(87.31f, -90.68f, 56.27f);
	FVector PoigneeExterieure = FVector::ZeroVector, PoigneeInterieure = FVector::ZeroVector, CentreVolant = FVector::ZeroVector;
	bool bPoigneeExterieure = false, bPoigneeInterieure = false, bCentreVolant = false;
	float RayonVolant = 16.f, InclinaisonVolant = 25.f, RotationVolant = 90.f;
    float ReculPoignetVolant = 8.f;
    FVector CorrectionEntreeInterieure = FVector::ZeroVector;
    FVector CorrectionEntreeExterieure = FVector::ZeroVector;
	FVector Siege = FVector(-36.6f, -45.f, 29.f);        // hanches du conducteur assis
	float InclinaisonSiege = 0.f;   // dossier incliné vers l'arrière (degrés, voitures de sport : la tête reste sous le toit)
	FVector FeuxArriere[2] = { FVector(-268.f, -70.f, 80.f), FVector(-268.f, 70.f, 80.f) };
	FVector RouesPos[4] = { FVector(150.f, -76.5f, 13.f), FVector(150.f, 76.5f, 13.f), FVector(-155.f, -76.5f, 13.f), FVector(-155.f, 76.5f, 13.f) };
	FString RouesMaillages[4];
	float RayonsRoues[4] = { 34.f, 34.f, 34.f, 34.f };
	bool bRouesSpecifiques = false;
	float RayonRoue = 34.f;
	float W = 1.047f, L = 2.525f, Toit = 1.51f, Cx = -0.164f, Sol = -0.21f;   // m (repère du jeu, FCasaRepereVoiture)
	float BrasCamera = 650.f;
	float Masse = 1830.f, Couple = 420.f, RegimeMax = 5200.f, Ralenti = 700.f, Montee = 3800.f, Descente = 1700.f, Pont = 3.27f, Vmax = 150.f;
	TArray<float> Rapports = { 3.87f, 2.25f, 1.44f, 1.0f, 0.82f };
    TArray<FVector2D> CourbeCouple;
    FString AssetCourbeCouple;
    float RapportArriere = 2.86f, TempsPassage = .4f, RendementBoite = .88f;
	FString Traction = TEXT("propulsion"), Son = TEXT("essence"), Contact = TEXT("Sedan");
	FString Ouverture = TEXT("battante");   // « ciseaux » : la portière monte (Aventador)
	float VolumeMoteur = 1.f;
	// (2026-11-17, point 6) suspension par voiture, lue par UCasaMouvementVoiture::SetupVehicle :
	float RessortAvant = 440.f, RessortArriere = 400.f;   // N/cm (car.js springFront / springRear)
	float Amortissement = 0.5f;                           // ratio d'amortissement avant / arriere
	float BarreAvant = 0.15f, BarreArriere = 0.15f;       // barre anti-roulis (defauts Chaos)
	float ChargeFrottement = 0.5f;                        // WheelLoadRatio (charge -> frottement)
	// (2026-11-13) couleurs de carrosserie possibles (linéaires) ; vide : palette des voitures de Casablanca
	TArray<FLinearColor> Couleurs;
	// couleur tirée pour une voiture de ce modèle (circulation, voiture de départ) ; M_Casa_Peinture la lit dans les
	// données de primitive 0..2 du composant (tools/unreal/peinture.py)
	static FLinearColor CouleurAuHasard(const FString& Modele, FRandomStream& Hasard);
	float SolCm() const { return Sol * 100.f; }
	// fiche par nom (lue une fois) ; la S600 par défaut si le fichier manque
	static const FCasaFicheVoiture& Charger(const FString& Nom);
	static TArray<FString> Disponibles();
};

// (2026-11-13) peint la carrosserie d'un composant : chaque emplacement en M_Casa_Peinture reçoit une instance
// dynamique avec ce paramètre « Couleur » (tools/unreal/peinture.py)
CASA_API void CasaPeindre(class UMeshComponent* M, const FLinearColor& C);

UCLASS()
class CASA_API ACasaVoiture : public AWheeledVehiclePawn, public ICasaVehicule
{
	GENERATED_BODY()

public:
	ACasaVoiture(const FObjectInitializer& ObjectInitializer = FObjectInitializer::Get());
	// (2026-11-21) interface : les autres systemes demandent la vitesse sans casts vers ACasaVoiture.
	virtual float VitesseCM() const override { return GetVelocity().Size2D(); }
	// modèle de la prochaine voiture créée (lu par le constructeur) : ACasaVoiture::Creer le règle
	static FString ModeleSuivant;
	static ACasaVoiture* Creer(UWorld* Monde, const FString& Modele, const FTransform& T, const FLinearColor* Couleur = nullptr);
	FCasaFicheVoiture Fiche;
	// couleur de carrosserie (A < 0 : la première de la fiche)
	FLinearColor Couleur = FLinearColor(0.f, 0.f, 0.f, -1.f);
	void Peindre(const FLinearColor& C);
	// (2026-11-18, mode P) marque ou demarque la caisse, la portiere et les roues dans le Custom
	// Stencil (valeur 1) pour que M_Casa_Ombres_P ne releve que les ombres de cette voiture.
	void StencilModeP(bool bActif);
	// (2026-11-17, point 6) reporte la suspension de la fiche sur les roues, juste avant l'init physique
	void AppliquerSuspensionFiche() const;
    class UCasaDegatsVoiture* Degats() const { return DegatsVisuels; }
	virtual void Tick(float DeltaSeconds) override;
	virtual void BeginPlay() override;
	// Ancrage rigide de la caméra sur la caisse : distance constante, seul le cap (yaw) est transmis.
	void StabiliserCamera(float DeltaSeconds);
	void DiagnostiquerCamera(float DeltaSeconds);
	virtual void PreRegisterAllComponents() override;
	// (2026-11-20, tutoriels CodeLikeMe « Characters Getting Hit by Vehicles » I et II) :
	// boîte légèrement plus grande que la caisse : le piéton est averti AVANT le choc physique.
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Casa")
	TObjectPtr<UBoxComponent> ZoneHeurtPietons;
	UFUNCTION() void DebutHeurtPieton(UPrimitiveComponent* Composant, AActor* Autre, UPrimitiveComponent* AutreComposant, int32 IndexAutre, bool bSweep, const FHitResult& Contact);
	UFUNCTION() void FinHeurtPieton(UPrimitiveComponent* Composant, AActor* Autre, UPrimitiveComponent* AutreComposant, int32 IndexAutre);

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Casa")
	TObjectPtr<USpringArmComponent> Bras;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Casa")
	TObjectPtr<UCameraComponent> Camera;
	// (2026-11-19) ancrage de la caméra : le bras n'est plus fixé directement sur la caisse
	// physique, afin de ne transmettre que le cap (yaw), sans tangage ni roulis.
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Casa")
	TObjectPtr<USceneComponent> AncreCamera;
	float DistanceCameraCible = 0.f;
	bool bCapCameraInitialise = false;
	FVector DernierePositionCamera = FVector::ZeroVector;

	// Roues visibles (avant gauche, avant droite, arrière gauche, arrière droite), dans l'ordre des WheelSetups
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Casa")
	TArray<TObjectPtr<UStaticMeshComponent>> Roues;

	// Vitesse maximale (km/h) : au-delà, plus d'accélérateur (car.js vmax)
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Casa")
	float VitesseMaxKmh = 150.f;
	// essai automatique (-CasaTest) : >= 0 remplace les touches
	float TestGaz = -1.f, TestVolant = 0.f;
    float TestFrein = -1.f;
	float Retournee = 0.f;
	// portière conducteur (SM_S600_porte, découpée par voiture_squelette.py --porte), sur sa charnière
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Casa")
	TObjectPtr<UStaticMeshComponent> Porte;
	// ouverture 0 (fermée) .. 1 (64°, comme le jeu)
	void OuvrirPorte(float A);
    // Targets may be overridden per model in Donnees/voitures/<nom>.json.
    FVector CiblePoignee(bool bExterieure) const;
    FVector CibleVolant(int32 Main) const;
	// arrêt demandé (sortie du conducteur) : freins serrés, commandes ignorées
	bool bArret = false;
	// points de l'entrée / sortie (repère de la caisse, cm ; Cote 1 = conducteur, à gauche, -1 = passager)
	static FVector PointDebout(int32 Cote) { return FVector(-59.f, -151.f * Cote, -21.f); }
	static FVector PointSiege(int32 Cote) { return FVector(-37.f, -45.f * Cote, 39.f); }

private:
    UPROPERTY() TObjectPtr<class UCasaDegatsVoiture> DegatsVisuels;
    UPROPERTY() TObjectPtr<class UCasaMoteurAudio> AudioMoteur;
    bool bAudioAncien=false;
	UPROPERTY() TObjectPtr<class UAudioComponent> MoteurRalenti;
	UPROPERTY() TObjectPtr<class UAudioComponent> MoteurCharge;
	// contact (2026-11-13, vidéo « Vehicle Sound System », Houman Creates partie 9) : démarreur quand on prend le volant,
	// coupure à la sortie ; Allume monte de 0 à 1 après le démarreur (le moteur « prend »), redescend à la coupure
	bool bContact = false;
	float Allume = 0.f, AttenteDemarrage = 0.f;
	void Contact(bool bOn);
	// (2026-11-21, tutoriel Unreal University, point 3) : les sons de contact sont charges en arriere-plan
	// au demarrage au lieu d'etre LoadObject au moment ou le joueur monte/descend de voiture.
	void PrechargerContact();
	void ContactsCharges();
	UPROPERTY() TMap<FString, TObjectPtr<USoundBase>> CacheContact;
	TArray<FVector> PositionsRoues;
	float AngleRoues[4] = {0, 0, 0, 0};
	float VolantApplique = 0.f; // filtre de braquage pour lisser clavier et manette
	bool bDiagRouesFait = false; // (2026-11-23) -CasaDiagRoues
	float TempsSansSouris = 99.f; // (2026-11-23) secondes depuis le dernier mouvement de caméra du joueur
	bool bRegardArriere = false;  // (2026-11-30, Sleeping Dogs V7) vue arriere maintenue (C / clic molette)
	float LacetAvantArriere = 0.f;
	// (2026-11-30, Sleeping Dogs V9 Lot P2) Action Ram lateral/frontal (Maj Gauche)
	bool bToucheRam = false;
	float CooldownRam = 0.f, SecousseRam = 0.f, DirectionRam = 0.f;
	void Commandes(float DeltaSeconds);
	void PoserRoues();
};
