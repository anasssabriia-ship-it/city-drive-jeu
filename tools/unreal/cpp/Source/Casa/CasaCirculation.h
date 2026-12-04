// Circulation (2026-11-12), d'après src/traffic.js du jeu (lui-même d'après l'IA civile de REDRIVER2) : voitures
// autour du joueur sur le réseau routier (Donnees/routes.bin, tools/unreal/routes_bin.py), voie de droite
// (trafficLanes.js laneOffset), 50 km/h sur les grands axes et 32 ailleurs, ralentissent dans les virages, gardent
// leurs distances (modèle IDM), choisissent une route à chaque carrefour, freinent devant le joueur ; voitures
// garées le long des trottoirs. Cinématiques (posées sur leur voie), avec collision.
// Feux et reservations des carrefours ; clignotants encore a ajouter.
#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "CasaReglesRoute.h"
#include "CasaCirculation.generated.h"

class UStaticMesh;
class UBoxComponent;
class UStaticMeshComponent;
class UPrimitiveComponent;
struct FHitResult;

// Segment de route leger pour la minimap radar GTA (coordonnees en metres jeu)
struct FCasaSegMinimap
{
	FVector2D A, B;
	bool bPrincipal = false;
};

UCLASS()
class CASA_API ACasaCirculation : public AActor
{
	GENERATED_BODY()
public:
	ACasaCirculation();
	virtual void BeginPlay() override;
	virtual void Tick(float DeltaSeconds) override;
	virtual void EndPlay(const EEndPlayReason::Type Raison) override;
	bool PassageLibre(const FVector2D& Depart, const FVector2D& Arrivee) const;
	// (2026-11-13, base modulaire) le joueur prend la voiture de la circulation la plus proche (à moins de Rayon cm) dont
	// le modèle a une fiche (Donnees/voitures) : elle est retirée de la circulation ; Modele, T (avant en +X, au sol) et
	// SolZ (sol sous la voiture) pour la remplacer par une ACasaVoiture conduisible
	// (2026-11-30) Rayon : distance au bord de la voiture (bus de 12 m : on le prend depuis sa porte, pas depuis son
	// centre) ; Seulement : un seul modèle (nom de fiche) accepté (-CasaTestModele)
	bool Prendre(const FVector& Pres, float Rayon, FString& Modele, FTransform& T, float& SolZ, FLinearColor& Couleur, const FString& Seulement = FString());
	// (2026-11-30) nom de la fiche (Donnees/voitures/<nom>.json) d'un modèle de la circulation (« cs:vehX » -> « cs_vehX »)
	static FString FicheDe(const FString& NomModele) { return NomModele.Replace(TEXT("cs:"), TEXT("cs_")); }
	// (2026-11-30) journal : chaque modèle de la circulation, chargé ou non, avec ou sans fiche (conduisible), nombre en jeu
	void Recenser(const TCHAR* Quand) const;
	// (2026-11-16) voitures du trafic à moins de Rayon (cm) d'un point : fond sonore de circulation
	int32 Proches(const FVector& P, float Rayon) const;
	// (2026-11-29) Collecte ultra-rapide O(1) via la grille 100m des rues et voitures proches pour la minimap
	void CollecterMinimap(const FVector2D& CentreM, float RayonM, TArray<FCasaSegMinimap>& Routes, TArray<FVector2D>& Trafic) const;
	// (2026-11-20, vidéos CodeLikeMe) les voitures du trafic préviennent aussi les piétons
	// avant le contact : mêmes interface et seuil que pour la voiture du joueur.
	UFUNCTION() void DebutHeurtPieton(UPrimitiveComponent* Composant, AActor* Autre, UPrimitiveComponent* AutreComposant, int32 IndexAutre, bool bSweep, const FHitResult& Contact);
	UFUNCTION() void FinHeurtPieton(UPrimitiveComponent* Composant, AActor* Autre, UPrimitiveComponent* AutreComposant, int32 IndexAutre);

private:
	struct FTroncon { int32 A, B; float Largeur; bool bPrincipal, bSensUnique; TArray<FVector2D> Pts; TArray<float> Cumul; float Longueur = 0; };
	struct FNoeud { FVector2D P; TArray<int32> Troncons; bool bFeux = false; };
	struct FVoiture
	{
		int32 Troncon = -1; int32 Sens = 1; float S = 0, Vitesse = 0, Z = 0, ZAttente = 0;
		bool bGaree = false; int32 Modele = 0; double ProchainSol = 0;
		double ProchainVerif = 0;   // (2026-11-21) verification « bloquee et hors champ » a 2 Hz, pas a 60 Hz
		UStaticMeshComponent* Corps = nullptr;
		UStaticMeshComponent* Roues[4] = { nullptr, nullptr, nullptr, nullptr };   // (2026-11-13) roues qui tournent
		UStaticMeshComponent* Feux[4] = { nullptr, nullptr, nullptr, nullptr };    // (2026-11-29) 2 phares avant + 2 feux arriere emissifs la nuit
		float AngleRoue = 0;   // rad
		FLinearColor Couleur = FLinearColor::White;   // carrosserie (M_Casa_Peinture, données de primitive 0..2)
		UBoxComponent* Collision = nullptr;
		UBoxComponent* Heurt = nullptr;   // zone d'overlap piéton (codeLikeMe), QueryOnly
		float DemiLongueur = 225.f, DemiLargeur = 95.f, DemiHauteur = 55.f, CentreCollisionZ = 90.f; // cm, mesur?s par voiture
		int32 Id = 0, Suivant = -1, SensSuivant = 1, Carrefour = -1;
		float DebutVirage = 0, FinVirage = 0, DistanceVirage = 0, Acceleration = 0, Attente = 0;
		float LacetVu = 1e9f;   // lacet affiché, lissé (le chemin est une ligne brisée : sans lissage la voiture pivotait d'un coup)
		double ArriveeCarrefour = -1;
		bool bContactSignale = false;
		double BloqueDepuis = -1;
		double ProchainKlaxon = 0;   // (2026-11-28) klaxon IA quand le joueur bloque la voie
		bool bVirage = false;
		float VitesseVirage = 5.f;   // (2026-11-13) selon le rayon du virage (m/s)
		CasaRoute::FCourbe Courbe;
		int32 PlaceFixe = -1;   // (2026-11-30) voiture garée à une place fixe (parking Megarama, parking_fixe.json)
		FVector2D PFixe = FVector2D::ZeroVector, DFixe = FVector2D(1.f, 0.f);
	};
	TArray<FNoeud> Noeuds;
	TArray<int32> NoeudsFeux;
	TSet<int32> TronconsObstrues;
	TArray<FTroncon> Troncons;
	TMap<int64, TArray<int32>> Grille;   // case de 100 m -> tronçons
	TArray<FVoiture> Voitures;
	UPROPERTY() TArray<TObjectPtr<UStaticMesh>> Modeles;
	UPROPERTY() TArray<TObjectPtr<UStaticMesh>> ModelesRoues;   // 4 par modèle (fl, fr, rl, rr), nullptr si absentes
	struct FRouesModele { FVector Centres[4]; FVector Decalage[4] = { FVector::ZeroVector, FVector::ZeroVector, FVector::ZeroVector, FVector::ZeroVector }; float Rayon = 33.f; FVector Axe = FVector::YAxisVector; float Bas = 0.f; };   // Bas : point le plus bas carrosserie + roues (cm, repère du mesh)
	TArray<FRouesModele> RouesModeles;
	UPROPERTY() TArray<TObjectPtr<UStaticMeshComponent>> Composants;
	UPROPERTY() TArray<TObjectPtr<UBoxComponent>> CollisionsVoitures;
	UPROPERTY() TArray<TObjectPtr<UBoxComponent>> ZonesHeurt;
	UPROPERTY() TObjectPtr<class USoundBase> SonKlaxonIA;
	UPROPERTY() TObjectPtr<UStaticMesh> MeshFeuCube;
	UPROPERTY() TObjectPtr<class UMaterialInterface> MatFeuAvant;
	UPROPERTY() TObjectPtr<class UMaterialInterface> MatFeuArriere;
	TWeakObjectPtr<class ACasaLumiere> LumiereRef;
	bool bNuitTrafic = false;
	double DernierKlaxonGlobal = -10.0;
	TArray<float> Poids;
	FRandomStream Hasard;
	struct FReservation { int32 Voiture = -1; double Fin = 0; };
	TMap<int32, FReservation> Reservations;
	int32 ProchainId = 1, Passages = 0, ArretsFeu = 0, ArretsPriorite = 0, Collisions = 0, PassagesCarrefour = 0, Remplacements = 0;
	double DistanceRoulee = 0;
	TArray<FString> Franchissements;
	double ProchainBilan = 0;
	double ProchainSpawn = 0;
	bool Charger(const FString& Fichier);
	static int64 Cle(int32 X, int32 Y) { return (int64(X) << 32) ^ uint32(Y); }
	float Voie(const FTroncon& T) const;
	void Point(const FTroncon& T, float S, int32 Sens, float Decalage, FVector2D& P, FVector2D& Dir) const;
	bool Apparaitre(const FVector2D& Joueur, bool bGaree, int32 Fixe = -1);
	// (2026-11-30) parking Megarama : les voitures figées dans un seul maillage (SM_parking_megarama_voitures) sont masquées
	// et remplacées, place par place, par des voitures garées qu'on peut prendre ; les 4 bâches restent (SM_bachee)
	struct FPlaceFixe { FVector2D P, D; FString Modele; int32 IndexModele = -1; };
	TArray<FPlaceFixe> PlacesFixes;
	TSet<int32> PlacesPrises;
	FString MaillageFige;
	TWeakObjectPtr<AActor> ActeurFige;
	double ProchainParking = 0;
	bool bParkingSignale = false;
	void ChargerParking();
	void MajParking(const FVector2D& PJ, double Temps);
	void Retirer(int32 i);
	bool Planifier(FVoiture& V);
	bool Autoriser(FVoiture& V, const FVector2D& Direction, double Temps);
	void Avancer(FVoiture& V, float Distance, double Temps);
	void ChargerFeux();
	float SolEn(const FVector2D& P, float Defaut) const;
	void PointSur(const FVoiture& V, float Delta, FVector2D& P) const;   // point du trajet à Delta m devant (ou derrière)
	static void Lisser(TArray<FVector2D>& Pts);
};
