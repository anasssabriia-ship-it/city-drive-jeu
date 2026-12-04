// La nuit à la Sleeping Dogs (2026-12-01, étape P1 de comparaisons/analyse_sleeping_dogs_claude_20261201/RAPPORT.md).
// Actif seulement la nuit du mode « Nouvelle lumière » (ACasaLumiere::EstNuit) :
//  - flaques de lumière : de vrais projecteurs sans ombre sous les têtes des lampadaires les plus proches de la caméra
//    (NbLumieres, recyclés), les plus proches diffusent aussi dans le brouillard volumétrique (halo en cône) ;
//  - halos : une sphère additive (M_Casa_HaloLampe) en instances autour de chaque tête de lampadaire allumée (< HaloRayon) ;
//  - fenêtres allumées : post-process M_Casa_FenetresNuit (texels sombres des façades au-dessus de 4 m, par cellules
//    tirées au sort, chaud / froid) ;
//  - joueur lisible : lumière de contour + appoint doux qui ne touchent que le joueur (canal d'éclairage 1) ;
//  - MPC_Casa_Nuit.Actif = 1 (caniveaux mouillés la nuit / sous la pluie, M_Casa_Caniveau).
// Réglages : Donnees/nuit.ini (relu au lancement). -CasaNuitAvant : nuit d'avant (rien de tout ça, lune / brume d'avant
// dans ACasaLumiere). Coûts séparés : -CasaNuitSansLumieres, -CasaNuitSansHalos, -CasaNuitSansFenetres, -CasaNuitSansJoueur.
#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "CasaNuit.generated.h"

class USpotLightComponent;
class UPointLightComponent;
class UInstancedStaticMeshComponent;
class UMaterialInstanceDynamic;
class UMaterialParameterCollection;

UCLASS()
class CASA_API ACasaNuit : public AActor
{
	GENERATED_BODY()
public:
	ACasaNuit();
	virtual void BeginPlay() override;
	virtual void Tick(float DeltaSeconds) override;
	// lu aussi par ACasaLumiere (lune, ciel, brume, exposition de nuit)
	static bool NuitAvant();
	static float Reglage(const TCHAR* Cle, float Defaut);

private:
	UPROPERTY() TArray<TObjectPtr<USpotLightComponent>> Projecteurs;
	UPROPERTY() TObjectPtr<UInstancedStaticMeshComponent> Halos;   // (inutilisé depuis 2026-12-02 : cases ci-dessous)
	// (2026-12-02, lag de nuit) halos par cases de 200 m, construits une fois (avant : tout reconstruit tous les 25 m)
	UPROPERTY() TMap<int64, TObjectPtr<UInstancedStaticMeshComponent>> CasesHalos;
	// projecteur -> tête éclairée (-1 : libre) et derniers réglages envoyés (on ne touche un projecteur que s'il change)
	TArray<int32> TeteProjecteur;
	TArray<float> IntProjecteur, VolProjecteur;
	float DerniereIntContour = -1.f, DerniereIntAppoint = -1.f;
	bool bForceHaloPleine = false;
	FLinearColor DernierA = FLinearColor(-1, -1, -1, -1); float DernierSolZ = -1e9f;
	UPROPERTY() TObjectPtr<UMaterialInstanceDynamic> HaloMat;
	UPROPERTY() TObjectPtr<UMaterialInstanceDynamic> FenetresMat;
	UPROPERTY() TObjectPtr<UPointLightComponent> Contour;
	UPROPERTY() TObjectPtr<UPointLightComponent> Appoint;
	UPROPERTY() TObjectPtr<UMaterialParameterCollection> MpcNuit;
	UPROPERTY() TObjectPtr<class APostProcessVolume> PPV;
	TWeakObjectPtr<class ACasaLumiere> Lumiere;
	TWeakObjectPtr<class APawn> PionCanal;   // pion dont les maillages sont passés sur le canal d'éclairage 1
	TArray<FVector> Tetes;                   // têtes de lampadaires (cm)
	TMap<int64, TArray<int32>> CasesTetes;   // cases de 50 m -> indices
	bool bTetesLues = false;
	bool bLumieres = true, bHalos = true, bFenetres = true, bJoueur = true;
	float Nuit = 0.f;                        // 0 -> 1 en ~1,5 s quand la nuit commence
	float Attente = 0.f, AttenteSol = 0.f;
	float SolZ = 0.f;
	FVector DernierCentreHalos = FVector(1e12);
	bool bNuitAppliquee = false;
	void LireTetes();
	void MajProjecteurs(const FVector& Vue);
	void MajHalos(const FVector& Vue);
	void MajJoueur(const FVector& Vue, const FRotator& Rot);
	void Eteindre();
	static int64 Cle(int32 X, int32 Y) { return (int64(X) << 32) ^ uint32(Y); }
};
