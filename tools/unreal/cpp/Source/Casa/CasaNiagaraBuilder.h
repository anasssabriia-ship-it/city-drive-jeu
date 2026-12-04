// Générateur éditeur des 6 systèmes Niagara GPU Stateless sur mesure pour Casa (2026-11-29).
// Appelable en Python éditeur via unreal.CasaNiagaraBuilder.creer_effets_niagara().
#pragma once

#include "CoreMinimal.h"
#include "Kismet/BlueprintFunctionLibrary.h"
#include "CasaNiagaraBuilder.generated.h"

UCLASS()
class CASA_API UCasaNiagaraBuilder : public UBlueprintFunctionLibrary
{
	GENERATED_BODY()
public:
	UFUNCTION(BlueprintCallable, Category = "Casa|Niagara")
	static bool CreerEffetsNiagara();
};
