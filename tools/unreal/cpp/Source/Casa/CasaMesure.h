// Mesure fine de la fluidité (2026-12-02, « le jeu lague un peu la nuit ») : -CasaMesure=<fichier.txt>
// Relève chaque image : durée, thread de jeu, thread de rendu, GPU. Écrit toutes les 10 s et à la fin un bilan
// (moyenne, médiane, centiles 95 / 99 / 99,9, max, images > 25 / 33 / 50 ms, les 15 pires avec leur instant).
// Trajet à pied : -CasaMesureMarche=<parcours.txt> (format de tools/unreal/parcours_conduite.py, 1er parcours :
// le joueur marche de point en point). En voiture : -CasaConduite=<parcours> (ACasaEssaiConduite).
// -CasaMesureDuree=<s> : quitte le jeu après ce temps de mesure (défaut 120 s). La mesure commence quand le monde est chargé.
#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "CasaMesure.generated.h"

UCLASS()
class CASA_API ACasaMesure : public AActor
{
	GENERATED_BODY()
public:
	ACasaMesure();
	virtual void BeginPlay() override;
	virtual void Tick(float DeltaSeconds) override;
	virtual void EndPlay(const EEndPlayReason::Type Raison) override;
private:
	struct FImage { float T, Dt, Jeu, Rendu, Gpu; };
	TArray<FImage> Images;
	FString Fichier;
	float Duree = 120.f;
	double Debut = -1.0, DernierBilan = 0.0;
	bool bFini = false;
	// marche
	TArray<FVector> Points;
	int32 IPoint = 0;
	FVector Depuis = FVector::ZeroVector; double DepuisT = 0.0;
	void Bilan(const TCHAR* Quand);
	void Marcher(float Dt);
};
