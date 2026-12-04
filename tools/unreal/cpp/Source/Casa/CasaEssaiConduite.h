// Essai de conduite automatique (2026-11-12) : -CasaConduite=<fichier> (tools/unreal/parcours_conduite.py).
// La S600 suit les parcours (points tous les ~12 m sur le réseau routier du jeu) à ~45 km/h. Relevés dans le
// journal ([conduite]) : sol absent sous un point (trou), chute (vitesse verticale), blocage (> 4 s à l'arrêt),
// chaque incident avec une capture ; la voiture repart quelques points plus loin. Ferme le jeu à la fin.
#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "CasaEssaiConduite.generated.h"

class ACasaVoiture;

UCLASS()
class CASA_API ACasaEssaiConduite : public AActor
{
	GENERATED_BODY()
public:
	ACasaEssaiConduite();
	virtual void Tick(float DeltaSeconds) override;
	bool Charger(const FString& Fichier, const FString& Sortie);

private:
	struct FParcours { FString Nom; TArray<FVector> Points; };
	TArray<FParcours> Parcours;
	FString DossierSortie;
	int32 IParcours = -1, IPoint = 0, NIncidents = 0, NTrous = 0, NChutes = 0, NBlocages = 0;
	double Debut = 0, ArretDepuis = -1, DernierLog = 0, Distance = 0;
	double DebutParcours = 0;
	FVector Avant = FVector::ZeroVector;
	TSet<int32> SolsVerifies;
	UPROPERTY() TObjectPtr<ACasaVoiture> Voiture;
	void Placer(int32 Index);
	void Incident(const TCHAR* Quoi, const FVector& Ou);
	bool SolSous(const FVector& P, float& Z) const;
	TSet<FIntVector> ChocsVus; TMap<FString, int32> ChocsParObjet;
	UFUNCTION() void Choc(UPrimitiveComponent* Moi, AActor* Autre, UPrimitiveComponent* Comp, FVector Impulsion, const FHitResult& Hit);
	void Bilan();
};
