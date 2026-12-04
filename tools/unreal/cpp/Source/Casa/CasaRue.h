// Rues et façades (2026-12-01, étape P3 du plan Sleeping Dogs, comparaisons/analyse_sleeping_dogs_claude_20261201).
// Sans retexturer les bâtiments : les façades qui donnent sur la rue sont trouvées HORS du jeu (tools/rues_facades/facades.py,
// coupes de la vraie géométrie depuis les trottoirs : beaucoup de bâtiments n'ont pas de collision) ->
// Donnees/rue_facades.bin ; le jeu pose autour de la caméra (cases de 50 m) :
//  - usure : un décalque M_Casa_Usure par pan de façade (bande de saleté / humidité au pied du mur, coulures sous les
//    appuis et sous l'acrotère, légère patine), masqué par la normale (murs seulement : ni sol ni toits ; le verre
//    translucide et l'émissif des enseignes / vitrines ne sont pas salis) ;
//  - kit de rez-de-chaussée en instances (HISM par case) : appliques, climatiseurs, compteurs, boîtiers, affichettes,
//    plaques de numéro, câbles, tuyaux de descente ; posés seulement sur du mur plat (rayons de contrôle : ni portes
//    ni vitrines en retrait), au-dessus des ouvertures ou près des angles ;
//  - ouvertures en retrait (arcades, portes, entrées de boutiques qui donnaient sur du noir) : boîte de boutique
//    peu profonde (pack 99.Miles, CC BY 4.0) ou rideau métallique baissé ; coffre + glissières au-dessus des entrées.
// Réglages : Donnees/rue.ini ; -CasaSansRue (rien), -CasaSansUsure, -CasaSansKitRue, -CasaSansOuvertures.
#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "CasaRue.generated.h"

class UStaticMesh;
class UMaterialInterface;
class UDecalComponent;
class UHierarchicalInstancedStaticMeshComponent;
class UMaterialParameterCollection;

UCLASS()
class CASA_API ACasaRue : public AActor
{
	GENERATED_BODY()
public:
	ACasaRue();
	virtual void BeginPlay() override;
	virtual void Tick(float DeltaSeconds) override;
	// réglages (rue.ini) lus aussi par les piétons
	static bool LireIni(const TCHAR* Cle, float& Valeur);

private:
	struct FDecal { FVector C; float Lacet, DemiL, DemiH, Sol, Haut, Graine; };
	struct FObjet { int32 Type; FVector P; float Lacet; FVector Echelle; };
	TArray<FDecal> DecalsData; TArray<FObjet> ObjetsData;
	TMap<int64, TArray<int32>> GrilleD, GrilleO;
	bool Charger();
	struct FCase
	{
		int32 Etat = 0;          // 0 à faire, 2 fait
		int32 Essais = 0;
		double Reessai = 0.0;
		TArray<TObjectPtr<UDecalComponent>> Decals;
		TMap<int32, TObjectPtr<UHierarchicalInstancedStaticMeshComponent>> Kit;
		int32 Pans = 0, Objets = 0, Ouvertures = 0;
	};

	TMap<int64, TArray<int32>> Grille;      // cases de 50 m qui ont des données
	TMap<int64, FCase> Cases;
	UPROPERTY() TArray<TObjectPtr<UStaticMesh>> Maillages;     // indices : voir l'enum dans le .cpp
	UPROPERTY() TObjectPtr<UMaterialInterface> MatUsure;
	UPROPERTY() TObjectPtr<UMaterialParameterCollection> Collection;
	UPROPERTY() TArray<TObjectPtr<UObject>> Gardes;
	bool bUsure = true, bKit = true, bOuvertures = true;
	float Rayon = 170.f, RayonOubli = 260.f, ForceUsure = 1.f, VitrineLum = 1.f, VitrineLumNuit = 2.5f;
	bool bNuitApplique = false;
	int32 TotalPans = 0, TotalObjets = 0, TotalOuvertures = 0, TotalCases = 0;
	double DernierBilan = 0.0;

	static int64 Cle(int32 X, int32 Y) { return (int64(X) << 32) ^ uint32(Y); }
	void TraiterCase(int64 K, FCase& C);
	void OublierCase(FCase& C);
	void Poser(FCase& C, int32 Cellule, int32 Type, const FTransform& T);
};
