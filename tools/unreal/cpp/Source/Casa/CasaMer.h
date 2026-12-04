// Mer (2026-11-12) : le maillage de la mer du jeu (tools/unreal/mer_maillage.py, d'après assets/map/shore.png, cases
// de 10 m, prolongé au large) avec le matériau d'eau du plugin Water d'Unreal (MI_Casa_Mer < Water_Material_CustomMesh).
// Retire l'ancien plan de mer de ambiance.py (tag casa_mer, 400 m seulement).
#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "CasaMer.generated.h"

UCLASS()
class CASA_API ACasaMer : public AActor
{
	GENERATED_BODY()
public:
	ACasaMer();
	virtual void BeginPlay() override;
private:
	UPROPERTY() TObjectPtr<UStaticMeshComponent> Eau;
};
