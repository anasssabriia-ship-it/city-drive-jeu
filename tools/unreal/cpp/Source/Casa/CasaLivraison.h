#pragma once
#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "CasaLivraison.generated.h"

struct FCasaLivraisonEtat
{
	bool bActive = false;
	int32 Argent = 0;
	bool Essayer(bool bEnS600, float DistanceMetres, float VitesseCmSeconde)
	{
		if (!bActive || !bEnS600 || !FMath::IsFinite(DistanceMetres) || !FMath::IsFinite(VitesseCmSeconde) || DistanceMetres < 0 || VitesseCmSeconde < 0 || DistanceMetres >= 10.f || VitesseCmSeconde >= 100.f) return false;
		bActive = false; Argent = FMath::Min(Argent, MAX_int32 - 50) + 50; return true;
	}
};

// Première mission locale : prendre la S600 et livrer un colis dans le quartier, à l'arrêt.
UCLASS()
class CASA_API ACasaLivraison : public AActor
{
	GENERATED_BODY()
public:
	ACasaLivraison();
	virtual void BeginPlay() override;
	virtual void Tick(float Dt) override;
private:
	FCasaLivraisonEtat Etat;
	bool bAppuye = false;
	FVector Destination = FVector(-5709.f, -16400.f, 0.f);
};
