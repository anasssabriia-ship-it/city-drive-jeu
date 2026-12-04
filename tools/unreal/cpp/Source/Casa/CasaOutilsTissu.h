// (2026-11-30) T-shirt en vrai tissu : création du tissu Chaos (ancien système « Clothing Data » du maillage à
// squelette) sur une section, avec ses poids peints par la position des points, appelable depuis Python :
//   unreal.CasaOutilsTissu.creer_tissu(maillage, section, physics_asset, max_bas, max_manche, max_corps, hauteur_bas)
// (tools/tissu/unreal_tissu.py). Éditeur seulement : rien n'est compilé de cela dans le jeu.
#pragma once
#include "CoreMinimal.h"
#include "Kismet/BlueprintFunctionLibrary.h"
#include "CasaOutilsTissu.generated.h"

class USkeletalMesh;
class UPhysicsAsset;

UCLASS()
class CASA_API UCasaOutilsTissu : public UBlueprintFunctionLibrary
{
	GENERATED_BODY()
public:
	// max_bas : déplacement permis au bas du maillot (cm), max_manche : bouts des manches, max_corps : le reste (cm) ;
	// hauteur_bas : hauteur (cm) sur laquelle le bas se libère ; le haut (épaules, col, 14 cm) reste collé.
	UFUNCTION(BlueprintCallable, Category = "Casa|Tissu")
	static FString CreerTissu(USkeletalMesh* Maillage, int32 Section, UPhysicsAsset* Physique, float MaxBas = 5.f, float MaxManche = 3.f, float MaxCorps = 0.4f, float HauteurBas = 14.f);
};
