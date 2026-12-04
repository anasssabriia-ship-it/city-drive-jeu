// Objets répétés de la ville (2026-11-12) : arbres, palmiers, lampadaires, poubelles, bancs, panneaux, feux,
// abribus… (2,8 millions, export du jeu -> tools/unreal/instances_bin.py -> Donnees/instances.bin).
// Plutôt que de les mettre dans le niveau (l éditeur montait à 22 Go), ils sont posés à l exécution par cases
// de 500 m autour de la vue, chaque sorte jusqu'à sa distance, et retirés quand on s'éloigne (comme le jeu
// construit ses tuiles proches).
#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "CasaInstances.generated.h"

class UStaticMesh;
class UStaticMeshComponent;
class UMaterialInstanceDynamic;
class UHierarchicalInstancedStaticMeshComponent;

UCLASS()
class CASA_API ACasaInstances : public AActor
{
	GENERATED_BODY()
public:
	ACasaInstances();
	virtual void BeginPlay() override;
	virtual void Tick(float DeltaSeconds) override;
    virtual void EndPlay(const EEndPlayReason::Type Raison) override;
	// (2026-12-01, étape nuit) position monde (cm) de la tête de chaque lampadaire allumé la nuit (streetlight* / median_lamp),
	// pour les flaques de lumière et les halos d'ACasaNuit. Vide tant que instances.bin n'est pas lu.
	void TetesLampadaires(TArray<FVector>& Sortie) const;

private:
	struct FModele
	{
		FString Nom, Sorte;
		UStaticMesh* Mesh = nullptr;
		UMaterialInstanceDynamic* Lampe = nullptr;
		int32 Couleur = -1, EtatFeu = -1;
		bool GroupeA = true;
		bool bLampadaire = false;
		FLinearColor TeinteLampe = FLinearColor::White;
		float Rayon = 250.f;               // m
		bool bOmbre = true, bCollision = false;
		TArray<FTransform> Transforms;
		TMap<int64, TArray<int32>> Cases;  // case -> indices
		TMap<int64, UHierarchicalInstancedStaticMeshComponent*> Poses;
	};
	TArray<FModele> Modeles;
	TSet<UStaticMesh*> ModelesRemplaces;
	TSet<TWeakObjectPtr<UStaticMeshComponent>> AnciensDesactives;
	int32 DernierCompteAnciens = 0;
	int32 DernierNbActeurs = -1;
	float AttenteAnciens = 0.f;
	void DesactiverAnciens();
	UPROPERTY() TArray<TObjectPtr<UHierarchicalInstancedStaticMeshComponent>> Composants;
	UPROPERTY() TArray<TObjectPtr<UStaticMesh>> Maillages;   // (gardés en vie : le ramasse-miettes les libérait)
	UPROPERTY() TArray<TObjectPtr<UMaterialInstanceDynamic>> Lampes;
	TWeakObjectPtr<class ACasaLumiere> Lumiere;
	bool bNuitLampes = false;
	bool bNuitInit = false;
	float Attente = 0.f;
	static constexpr float Case = 50000.f;   // 500 m
	static int64 Cle(int32 X, int32 Y) { return (int64(X) << 32) ^ uint32(Y); }
	bool Charger(const FString& Fichier);
};
