// Piétons (2026-11-12), d'après src/crowd.js du jeu : ~70 personnes autour du joueur (25 à 110 m, retirées au-delà
// de 140 m), qui marchent sur les trottoirs le long du réseau routier (Donnees/routes.bin : bord de la chaussée
// + 2 m), prennent une rue au hasard à chaque coin, s'arrêtent de temps en temps, s'écartent du joueur.
// Première version : mannequins du modèle Third Person (Manny, Quinn) avec leur AnimBP ; à remplacer par des
// habitants (les piétons du jeu sont faits de pièces et d'atlas, crowdAppearance.js).
#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "GameFramework/Character.h"
#include "CasaFoule.h"
#include "CasaInterfaces.h"
#include "CasaPietons.generated.h"

class ACasaCirculation;
class ACasaVoiture;

UCLASS()
class CASA_API ACasaPieton : public ACharacter, public ICasaCibleHeurt
{
	GENERATED_BODY()
public:
	ACasaPieton();
	int32 Troncon = -1, Sens = 1, Cote = 1;
	float S = 0, Pause = 0;
	int32 Prochain = -1, ProchainSens = 1, ProchainCote = 1;
	FVector DernierePosition = FVector::ZeroVector;
	FVector DernierProgres = FVector::ZeroVector;
	float SansProgres = 0.f, DetourRestant = 0.f;
	FVector Detour = FVector::ZeroVector;
	int32 Reprises = 0;
	// (2026-11-16, vidéo Gorka Games : les passants réagissent) peur : fuite en courant, puis reprise de la marche
	float Peur = 0.f, VitesseMarche = 140.f;
	FVector FuirDir = FVector::ZeroVector;
	// (2026-11-30, Sleeping Dogs V8 Lot P1) Bousculades directionnelles + parapluie pluie + smartphone nuit
	float Bouscule = 0.f, CooldownBouscule = 0.f;
	FVector DirBouscule = FVector::ZeroVector;
	bool bAParapluie = false, bATelephone = false;
	// (2026-11-30, Sleeping Dogs V10 Lot P3) Combat melee : sante, riposte par jeton et telegraphie rouge
	int32 SanteCombat = 3;
	bool bHostile = false;
	float TempsTelegraphie = 0.f, TempsFrappeEnnemi = 0.f, CooldownAttaque = 1.2f;
	void SubirCoup(AActor* Attaquant, const FVector& DirCoup, bool bLourd);
	bool EstEnTelegraphie() const { return bHostile && !bRagdoll && TempsTelegraphie > 0.f; }
	void EquiperProps(class UStaticMesh* Sphere, class UStaticMesh* Cylindre, class UStaticMesh* Cube,
		class UMaterialInterface* MatParapluie, class UMaterialInterface* MatManche, class UMaterialInterface* MatTel,
		const FLinearColor& TeinteParapluie, bool bPluie, bool bNuit);
	void MajProps(bool bPluie, bool bNuit);
	// (2026-12-01, rues et façades) accessoires : sac à la main (pend sous la main) ou sac à dos ; pleine qualité < 25 m
	void EquiperAccessoire(class UStaticMesh* Maillage, int32 Sorte);
	bool bPleineQualite = false;
	UPROPERTY() TObjectPtr<class UStaticMeshComponent> Accessoire = nullptr;
	// (2026-11-20, tutoriels CodeLikeMe « Characters Getting Hit by Vehicles » I et II) :
	// la boîte d'overlap de chaque voiture appelle ces fonctions AVANT le choc physique.
	virtual void OnVehicleHit(AActor* Source, const FVector& PositionVehicule, const FVector& VitesseVehicule) override;
	virtual void OnVehicleHitEnd(AActor* Source) override;
	virtual bool EstRagdoll() const override { return bRagdoll; }
	virtual void Tick(float DeltaSeconds) override;
	// (2026-11-21) prochaine passe d'echantillonnage des obstacles (5 Hz au lieu de 60 Hz).
	float ProchainEvitement = 0.f;

private:
	UPROPERTY() TObjectPtr<AActor> SourcePoussante = nullptr;
	FVector PositionPoussante = FVector::ZeroVector, VitessePoussante = FVector::ZeroVector;
	UPROPERTY() TObjectPtr<UClass> ClasseAnimAvantRagdoll = nullptr;
	UPROPERTY() TObjectPtr<class UStaticMeshComponent> ParapluieToile = nullptr;
	UPROPERTY() TObjectPtr<class UStaticMeshComponent> ParapluieManche = nullptr;
	UPROPERTY() TObjectPtr<class UStaticMeshComponent> TelephoneEcran = nullptr;
	bool bRagdoll = false;
	float RagdollRestant = 0.f;
	void TerminerRagdoll();
};

UCLASS()
class CASA_API ACasaPietons : public AActor
{
	GENERATED_BODY()
public:
	ACasaPietons();
	// klaxon du joueur (ACasaControleur, touche H) : position et heure, lus par les piétons proches
	static FVector KlaxonPos; static double KlaxonTemps;
	// (2026-11-30, Sleeping Dogs V10 Lot P3) Acces combat melee & systeme de jeton d'attaque unique
	static ACasaPieton* TrouverCibleCombat(UWorld* Monde, const FVector& Pos, const FVector& Dir, float Rayon);
	static ACasaPieton* AttaquantEnTelegraphie();
	virtual void BeginPlay() override;
	virtual void Tick(float DeltaSeconds) override;
	virtual void EndPlay(const EEndPlayReason::Type Raison) override;

private:
	struct FTroncon { int32 A, B; float Largeur; TArray<FVector2D> Pts; TArray<float> Cumul; float Longueur = 0; };
	TArray<TArray<int32>> ParNoeud;
	TArray<FTroncon> Troncons;
	TMap<int64, TArray<int32>> Grille;
	// (2026-11-20) réseau des trottoirs (Donnees/pietons_reseau.bin, tools/pietons/reseau_pietons.py) : chaque tronçon est
	// la ligne de marche au milieu d'un trottoir ; Liens[trottoir*2+bout] = (trottoir*2+bout, traversée de chaussée)
	bool bReseau = false;
	TMap<int32, TArray<TPair<int32, bool>>> Liens;
	bool ChargerReseau();
	UPROPERTY() TArray<TObjectPtr<ACasaPieton>> Gens;
	UPROPERTY() TArray<TObjectPtr<USkeletalMesh>> Corps;
	UPROPERTY() TObjectPtr<UClass> Anim;
	FRandomStream Hasard;
	bool bAnciens = false;
	FCasaFoule Foule;   // piétons MetaHuman de City Sample (CasaFoule.cpp)
	UPROPERTY() TArray<TObjectPtr<UObject>> Gardes;   // assets des piétons préchargés (gardés en mémoire)
	UPROPERTY() TObjectPtr<ACasaCirculation> Circulation;
	TWeakObjectPtr<class ACasaAmbiance> Ambiance;
	TWeakObjectPtr<class ACasaLumiere> Lumiere;
	bool bPluiePietons = false, bNuitPietons = false;
	UPROPERTY() TObjectPtr<class UStaticMesh> MeshSphere;
	UPROPERTY() TObjectPtr<class UStaticMesh> MeshCylindre;
	UPROPERTY() TObjectPtr<class UStaticMesh> MeshCube;
	UPROPERTY() TObjectPtr<class UMaterialInterface> MatParapluie;
	UPROPERTY() TObjectPtr<class UMaterialInterface> MatManche;
	UPROPERTY() TObjectPtr<class UMaterialInterface> MatTel;
	UPROPERTY() TObjectPtr<class USoundBase> SonBousculade;
	TWeakObjectPtr<ACasaPieton> AttaquantActif; // Jeton d'attaque unique (style Arkham/Sleeping Dogs)
	static TWeakObjectPtr<ACasaPieton> TelegraphieCourante;
	double DistanceMarchee = 0;
	int32 TotalReprises = 0, AttentesTraversee = 0, Raccords = 0;
	int32 NbVariantesPrechargees = 16;
	// (2026-12-01, rues et façades) foule plus dense dans les zones commerçantes (Donnees/rue.ini, ZoneDense=x0,y0,x1,y1,N
	// en m Unreal), flâneurs arrêtés, accessoires, regard vers le joueur, pleine qualité jusqu'à 25 m ; -CasaSansRue : avant
	bool bRue = true;
	TArray<FVector4> ZonesDenses; TArray<int32> NombresZones;
	int32 NombreCible = 30;
	bool bZoneDense = false;
	double ProchaineQualite = 0.0;
	UPROPERTY() TArray<TObjectPtr<class UStaticMesh>> Sacs;   // sac_plastique, sac_noir, cabas, sac_dos
	double ProchainSpawn = 0.0;
	static int64 Cle(int32 X, int32 Y) { return (int64(X) << 32) ^ uint32(Y); }
	void Point(const FTroncon& T, float S, int32 Sens, int32 Cote, FVector2D& P, FVector2D& Dir) const;
	void Apparaitre(const FVector2D& Joueur);
	bool Suivant(ACasaPieton* G);
};
