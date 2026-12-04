// Mode de jeu de la ville (2026-11-12) : contrôleur ACasaControleur, pion BP_Casa_Joueur (morocco), et la S600
// posée au départ de la voiture du jeu (main.js carSpawn -30,5 / -90, cap -2,91 rad), comme dans le jeu.
#pragma once

#include "CoreMinimal.h"
#include "GameFramework/GameModeBase.h"
#include "CasaModeJeu.generated.h"

UCLASS()
class CASA_API ACasaModeJeu : public AGameModeBase
{
	GENERATED_BODY()

public:
	ACasaModeJeu();
	virtual void StartPlay() override;
	virtual void InitGame(const FString& MapName, const FString& Options, FString& ErrorMessage) override;
};
