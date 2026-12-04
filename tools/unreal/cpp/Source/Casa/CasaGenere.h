// Bâtiments générés (2026-11-13, point 8 de la liste City Sample) : lit Donnees/genere_*.json (écrits par
// tools/generateur/generateur_casa.py + genere_import.py) et pose, pour chaque zone, le maillage généré (rez-de-chaussée
// marocains, volumes, toits) et les modules Art déco de City Sample (un HISM par maillage d'Epic).
#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "CasaGenere.generated.h"

UCLASS()
class CASA_API ACasaGenere : public AActor
{
	GENERATED_BODY()
public:
	ACasaGenere();
	virtual void BeginPlay() override;
};
