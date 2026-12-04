// Terrasse du café Aria (2026-12-01) : le mobilier et les clients qui étaient fondus dans le modèle du café (chaises,
// tables, parasols, clients assis, flous) sont retirés du maillage et remplacés aux mêmes places par de vrais objets :
// instances de maillages (tools/terrasse_aria/modeles.py, importés dans /Game/Casa/TerrasseAria) et clients City Sample
// (pièces de FCasaFoule) assis avec l'animation Bench_Loop. Données : Donnees/terrasse_aria.json
// (tools/terrasse_aria/donnees_unreal.py, depuis le relevé plan.json). Options : -CasaSansTerrasse, -CasaTerrasseSansClients.
#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "GameFramework/Character.h"
#include "CasaFoule.h"
#include "CasaTerrasse.generated.h"

class UInstancedStaticMeshComponent;

// client assis : pas de mouvement, pas de contrôleur, capsule qui bloque le joueur
UCLASS()
class CASA_API ACasaClientTerrasse : public ACharacter
{
	GENERATED_BODY()
public:
	ACasaClientTerrasse();
};

UCLASS()
class CASA_API ACasaTerrasse : public AActor
{
	GENERATED_BODY()
public:
	ACasaTerrasse();
	virtual void BeginPlay() override;
	virtual void Tick(float DeltaSeconds) override;
private:
	UPROPERTY() TArray<TObjectPtr<ACasaClientTerrasse>> Clients;
	UPROPERTY() TArray<TObjectPtr<UObject>> Gardes;
	UPROPERTY() TArray<TObjectPtr<UInstancedStaticMeshComponent>> Groupes;
	FCasaFoule Foule;
	FVector Centre = FVector::ZeroVector;
	float DistanceClients = 15000.f;   // clients cachés (et sans animation) au-delà, cm
	bool bClientsVisibles = true;
	void MontrerClients(bool bOui);
};
