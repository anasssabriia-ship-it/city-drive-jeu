// (2026-11-21, tutoriel Unreal University « 5 Ways To Optimise Your Game In Unreal Engine », point 4)
// Contrats minimaux pour eviter les dependances de classes concrete : traffic, ambiance et pietons
// ne castent plus vers ACasaVoiture / ACasaPieton, ils demandent seulement le comportement dont ils ont besoin.
#pragma once

#include "CoreMinimal.h"
#include "UObject/Interface.h"
#include "CasaInterfaces.generated.h"

UINTERFACE(BlueprintType, MinimalAPI)
class UCasaVehicule : public UInterface
{
	GENERATED_BODY()
};

// Ce qu'un systeme externe peut demander a un vehicule sans connaitre sa classe.
class CASA_API ICasaVehicule
{
	GENERATED_BODY()
public:
	virtual float VitesseCM() const { return 0.f; }
};

UINTERFACE(BlueprintType, MinimalAPI)
class UCasaCibleHeurt : public UInterface
{
	GENERATED_BODY()
};

// Contrat de reaction d'un pieton percute, deja implemente par ACasaPieton (videos CodeLikeMe).
class CASA_API ICasaCibleHeurt
{
	GENERATED_BODY()
public:
	virtual void OnVehicleHit(AActor* Source, const FVector& PositionVehicule, const FVector& VitesseVehicule) {}
	virtual void OnVehicleHitEnd(AActor* Source) {}
	virtual bool EstRagdoll() const { return false; }
};
