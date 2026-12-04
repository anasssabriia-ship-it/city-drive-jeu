// Contrôleur du joueur (2026-11-12) : touche F (ou E, ou Y à la manette) pour monter dans la voiture et en descendre.
// Entrée / sortie animées (2026-11-12, d'après l'entrée du jeu three.js vehicleEntry.js et la vidéo « Petit Soleil »
// de l'étude : « F : conduire » affiché près de la voiture, on y court, entrée courte) :
//   (2026-11-12, refait à la demande de l'utilisateur : « c'était mieux avant ») : l'entrée / sortie du jeu three.js
//   recopiée (vehicleEntry.js, vehicleEntryPose.js) : on marche jusqu'à la portière, main sur la poignée, ouverture,
//   on se baisse, une jambe puis l'autre passe le seuil, assis, main au volant, fermeture (1,50 + 1,50 + 0,65 s) ;
//   sortie 0,80 + 1,55 + 0,65 s ; pose du personnage par IK (UCasaAnimPersonnage, FCasaPoseEntree).
#pragma once

#include "CoreMinimal.h"
#include "GameFramework/PlayerController.h"
#include "CasaReglages.h"
#include "CasaControleur.generated.h"

class ACasaVoiture;
class UInputMappingContext;

UCLASS()
class CASA_API ACasaControleur : public APlayerController
{
	GENERATED_BODY()

public:
	ACasaControleur();
	virtual void PlayerTick(float DeltaTime) override;
	virtual void BeginPlay() override;
	virtual void OnPossess(APawn* InPawn) override;
	bool AutoriseRegardLocomotion() const;
	// (2026-11-28) Accesseurs propres pour ACasaProjectionHUD
	bool EstEnTour() const { return Tour.Num() > 0 || bEssaiPerso; }   // (2026-12-01) HUD masqué aussi pendant -CasaTestPerso
	FString PromptActuel() const { return PromptHUD; }
	const FCasaReglages& ReglagesActuels() const { return Reglages; }
	// (2026-11-30, Sleeping Dogs V10 Lot P3) Combat melee (HUD + reception coup ennemi)
	int32 CompteurCombo() const { return ComboCombat; }
	float TempsComboHUD() const { return TempsCombo; }
	float FlashContreHUD() const { return FlashContre; }
	float VignetteDegatHUD() const { return VignetteDegat; }
	bool EstEnCombat() const { return TempsCombat > 0.f; }
	void NotifierCoupRecu(const FVector& PosAttaquant);

private:
	UPROPERTY()
	TObjectPtr<APawn> Pieton;
	UPROPERTY()
	TArray<TObjectPtr<UInputMappingContext>> Contextes;
	bool bAppuye = false;
	FCasaReglages Reglages;   // J, K, L, G, O, P, N, H, F1, F3 (comme le jeu)
	// (2026-11-18, mode P) voiture actuellement marquee dans le stencil : demarquee des qu'on
	// reprend le controle du personnage, pour ne pas relever les ombres de toute la ville.
	UPROPERTY() TObjectPtr<ACasaVoiture> VoitureModeP;
	// essai automatique (-CasaTest) : marche, monte dans la S600, roule, captures et positions dans le journal
	bool bTest = false; int32 EtapeTest = 0; int32 VueVitreTest = 0; float DebutVueVitre = -1.f;   // (2026-11-30) -CasaTestVueVitre
	FString DepartTxt; float DepartT = 0.f;   // -CasaDepart=x,y[,lacet] (cm) : point de départ du joueur (2026-11-19)
	bool bGasp = false;   // personnage GASP (motion matching) : vitesses gérées par GASP, corps visible = morocco retargeté
	bool bAliasAvantAzerty = true, bAliasGaucheAzerty = true;
	static USkeletalMeshComponent* Corps(class ACharacter* Ch);   // maillage visible (morocco)
	void Essai();
	// tour des bâtiments (-CasaTour=fichier) : une capture par point de vue (nom;cam xyz;cible xyz en cm)
	struct FPointTour { FString Nom; FVector Cam, Cible; };
	TArray<FPointTour> Tour; int32 IndexTour = -1; double DebutPoint = 0; FString DossierTour; double AttenteTour = 3.0;
	UPROPERTY() TObjectPtr<class ACameraActor> CameraTour;
	void PasTour();
	void Basculer();
	// entrée / sortie de voiture
	enum class EEntree : uint8 { Aucune, Approche, Ouverture, Montee, Fermeture, Arret, SortieOuverture, Sortie, SortieFermeture, CSEntree, CSSortie };
	EEntree Entree = EEntree::Aucune;
	float TempsEntree = 0.f;
	int32 CoteSortie = 1;
	FVector DepartEntree; float LacetDepart = 0.f;
	bool bCameraFixe = false;   // essai : la caméra d'essai reste en place
	UPROPERTY() TObjectPtr<ACasaVoiture> VoitureEntree;
	void CommencerEntree(ACasaVoiture* V);
	void CommencerSortie();
	// (2026-11-30, Sleeping Dogs V9 Lot P2) Saut de vehicule en marche (bail-out) + parkour vault leger
	void ExecuterSautVehicule(ACasaVoiture* V);
	bool DetecterVault(class ACharacter* Ch, FVector& OutSommet, FVector& OutArrivee) const;
	void DemarrerVault(class ACharacter* Ch, const FVector& Sommet, const FVector& Arrivee);
	bool PasVault(float Dt);
	TWeakObjectPtr<ACasaVoiture> VoitureSautee;
	float TempsPorteSaut = 0.f, TempsRouladeSaut = 0.f;
	bool bAttenteRouladeSaut = false;
	bool bVault = false, bToucheVault = false, bVaultHaut = false;
	float TempsVault = 0.f, DureeVault = 0.54f, TempsEnAir = 0.f;
	FVector VaultDepart = FVector::ZeroVector, VaultSommet = FVector::ZeroVector, VaultArrivee = FVector::ZeroVector, VaultDir = FVector::ForwardVector;
	// (2026-11-30, Sleeping Dogs V10.1) Combat melee mocap au sol (combo 3 coups + contre [E] + esquive/roulade) + camera contextuelle
	void DemarrerAction(class UAnimSequence* Seq, float Debut, float Fin, float Vitesse, bool bGarderHipsZ, bool bBloquerDeplacement);
	void ArreterAction(class ACharacter* Ch);
	void MajAction(class ACharacter* Ch, float Dt);
	bool PasCombat(float Dt);
	void MajCameraPied(class ACharacter* Ch, float Dt);
	UPROPERTY() TObjectPtr<class UAnimSequence> AnimAttaque[3];
	UPROPERTY() TObjectPtr<class UAnimSequence> AnimContre;
	UPROPERTY() TObjectPtr<class UAnimSequence> AnimEsquive;
	UPROPERTY() TObjectPtr<class UAnimSequence> AnimDegat;
	UPROPERTY() TObjectPtr<class UAnimSequence> AnimVault;
	UPROPERTY() TObjectPtr<class UAnimSequence> AnimHurdle;
	UPROPERTY() TObjectPtr<class UAnimSequence> AnimRoulade;
	UPROPERTY() TObjectPtr<class UAnimSequence> ActionCourante;
	float ActionDebut = 0.f, ActionFin = 0.f, ActionTemps = 0.f, ActionVitesse = 1.f;
	float ActionEcoule = 0.f, ActionDuree = 0.f;
	bool bActionHipsZ = false, bBlocageMoveCombat = false;
	bool bToucheFrappe = false, bToucheEsquive = false;
	int32 EtapeCombo = 0, ComboCombat = 0;
	float CooldownFrappe = 0.f, FenetreCombo = 0.f, CooldownEsquive = 0.f;
	float TempsEsquive = 0.f, DureeEsquive = 0.42f;
	FVector DirEsquive = FVector::ZeroVector;
	TWeakObjectPtr<class ACasaPieton> CibleAttaque;
	FVector DirAttaque = FVector::ForwardVector;
	float TempsImpactRestant = 0.f, TempsAvanceAttaque = 0.f;
	bool bAttaqueLourde = false, bAttaqueContre = false, bImpactEnAttente = false;
	float TempsReculDegat = 0.f;
	FVector DirReculDegat = FVector::ZeroVector;
	float TempsHitStop = 0.f;
	float TempsCombat = 0.f, TempsCombo = 0.f, FlashContre = 0.f, VignetteDegat = 0.f;
	float ArmLengthBasePied = 0.f, SocketYBasePied = 0.f;
	bool bCamPiedInit = false;
	void PasEntree(float Dt);
	void PoseSortie(float T, float Fermeture);
	void FinEntree(bool bDansVoiture);
	TArray<FVector> Chemin; int32 IndexChemin = 0; float Lacet_ = 0.f;
	struct FOuvre { FVector Depart = FVector::ZeroVector, Mains[2], Pieds[2], MainEntree = FVector::ZeroVector, Sortie = FVector::ZeroVector; float BaseZ = 0.f, Hanches = .97f, Baisse = 0.f, LacetEntree = 0.f, Ecoule = 0.f; } Ouvre;
	ACasaVoiture* VoitureProche(float Rayon) const;
	// City Sample (2026-11-13, vidéo « Animated Enter & Exit ») : animations d'Epic (CasaEntreeCS.cpp)
	UPROPERTY() TArray<TObjectPtr<class UAnimSequence>> SeqCS;   // entrée, sortie, assis, entrée côté passager
	bool bPassagerCS = false;      // entrée par la droite (on glisse jusqu'au volant)
	float DebutCS = 0.f;           // temps de l'animation où l'on commence (le personnage est déjà près de la portière)
	FVector DecalageCS = FVector::ZeroVector;   // écart de départ, résorbé en 0,6 s
	float PorteCSAvant = 0.f;                   // pour les sons de portière
	float LacetDecalageCS = 0.f;                // écart d'orientation au départ, résorbé en 0,5 s
	UPROPERTY() TObjectPtr<class ACameraActor> CameraCS;   // caméra de l'entrée / sortie (à côté de la voiture)
	void CameraEntreeCS(ACasaVoiture* V, float Dt, bool bDebut);
	bool AnimsCS();
	FTransform AncreCS(const ACasaVoiture* V) const;
	FVector DepartCS(const ACasaVoiture* V, bool bPassager);
	void CommencerEntreeCS(class ACharacter* Ch, ACasaVoiture* V);
	void CommencerSortieCS(class ACharacter* Ch, ACasaVoiture* V);
	bool PasEntreeCS(float Dt);
	void ConducteurCS(ACasaVoiture* V, bool bVisible, float Dt);
	void LibererCorpsCS(class ACharacter* Ch);
	// bancs (CasaBanc.cpp) : Bench_Enter_C / L / R, Bench_Loop, Bench_Exit de City Sample
	enum class EBanc : uint8 { Aucun, Assoit, Assis, Leve };
	EBanc Banc = EBanc::Aucun;
	UPROPERTY() TArray<TObjectPtr<class UAnimSequence>> SeqBanc;
	FTransform AncreBanc; FVector DecalageBanc = FVector::ZeroVector;
	float TempsBanc = 0.f, DebutBanc = 0.f; int32 VarianteBanc = 0;
	bool AnimsBanc();
	bool BancProche(FTransform& Ancre, float Rayon) const;
	bool ToucheBanc();
	void PasBanc(float Dt);
	void EssaiBanc(float Dt);
	void EssaiPietons(float Dt);
	void EssaiCombat(float Dt);   // (2026-11-30) -CasaTestCombat : combo devant un piéton, captures de côté, hauteur des pieds
	bool bFrappeTest = false;
	UPROPERTY() TObjectPtr<class UAudioComponent> Klaxon;   // (2026-11-16) klaxon, touche H
	// (2026-11-28) Prechargement async klaxon + bruitages de pas (Foley) + prompt HUD propre
	UPROPERTY() TObjectPtr<class USoundBase> SonKlaxon;
	UPROPERTY() TObjectPtr<class USoundBase> SonPasMarche;
	UPROPERTY() TObjectPtr<class USoundBase> SonPasCourse;
	UPROPERTY() TObjectPtr<class USoundBase> SonAtterrissage;
	UPROPERTY() TObjectPtr<class USoundBase> SonPasFlaque;     // (2026-11-30, Lot P1) clapotis flaque sous la pluie
	UPROPERTY() TObjectPtr<class USoundBase> SonPasMetal;      // (2026-11-30, Lot P1) metal / rails tram / grilles
	UPROPERTY() TObjectPtr<class USoundBase> SonCoupPoing;     // (2026-11-30, Lot P3) impact melee leger
	UPROPERTY() TObjectPtr<class USoundBase> SonCoupPied;      // (2026-11-30, Lot P3) impact melee lourd / contre
	UPROPERTY() TObjectPtr<class USoundBase> SonEsquive;       // (2026-11-30, Lot P3) pas chasses esquive
	TWeakObjectPtr<class ACasaAmbiance> AmbiancePas;
	FString PromptHUD;
	float DistancePas = 0.f;
	bool bEtaitEnAir = false;
	FVector DernierPosPas = FVector::ZeroVector;
	void PrechargerAudioJoueur();
	void AudioJoueurCharge();
	// (2026-12-01, étape personnage du plan Sleeping Dogs, CasaPersonnage.cpp) allure GASP (Z marche, Maj course, Maj
	// maintenu sprint), mains au mur, caméra en retard au demi-tour, essai -CasaTestPerso ; -CasaPersoAvant = comme avant
	bool bPersoAvant = false;
	float TempsMaj = 0.f;
	void AllureGasp(class ACharacter* Ch, float Dt, int32 Force = -1);
	float MainsMurPoids[2] = { 0.f, 0.f }; float TempsArretMur = 0.f;
	void MajMainsMur(class ACharacter* Ch, float Dt);
	float LacetCamPrec = 0.f, PivotCam = 0.f; bool bLacetCamInit = false;
	void CameraPivot(class ACharacter* Ch, class USpringArmComponent* Bras, float Dt);
	bool bEssaiPerso = false; int32 EtapePerso = 0; float DebutPerso = 0.f, DebutMur = 0.f; int32 AllureTest = -1, CapturesPerso = 0;
	FString DossierPerso; FVector MurPoint = FVector::ZeroVector, MurNormale = FVector::ZeroVector, DroiteEssai = FVector::RightVector, AvantEssai = FVector::ForwardVector; float LacetEssai = 0.f;
	void EssaiPerso(float Dt);
};
