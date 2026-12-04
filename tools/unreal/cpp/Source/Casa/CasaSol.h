// Plancher de sécurité (2026-11-12) : boîtes de collision invisibles 40 cm sous le sol de la terre ferme
// (Donnees/sol.bin, tools/unreal/sol_bin.py ; sauf trémies et creux) : plus de chute dans une fente du sol.
#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "CasaSol.generated.h"

UCLASS()
class CASA_API ACasaSol : public AActor
{
	GENERATED_BODY()
public:
	ACasaSol();
	virtual void BeginPlay() override;
};
