#pragma once
#include "CoreMinimal.h"
#include "GameFramework/HUD.h"
#include "CasaCirculation.h"
#include "CasaProjectionHUD.generated.h"

class ACasaAmbiance;
class ACasaLumiere;

UCLASS()
class CASA_API ACasaProjectionHUD : public AHUD
{
	GENERATED_BODY()
public:
	virtual void DrawHUD() override;
private:
	UPROPERTY() TObjectPtr<class ACasaProjectionOSM> Projection;
	TWeakObjectPtr<ACasaCirculation> Circulation;
	TWeakObjectPtr<ACasaAmbiance> Ambiance;
	TWeakObjectPtr<ACasaLumiere> Lumiere;
	TArray<FCasaSegMinimap> SegmentsCache;
	TArray<FVector2D> TraficCache;
	float RayonMinimap = 175.f;
	void DessinerMinimap(const class ACasaControleur* PC, float W, float H, UFont* SmallFont);
};
