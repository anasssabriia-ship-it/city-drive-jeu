#pragma once
#include "CoreMinimal.h"
#include "ChaosWheeledVehicleMovementComponent.h"
#include "CasaMouvementVoiture.generated.h"

// Let engine RPM settle after engaging a gear before the next automatic decision.
UCLASS()
class CASA_API UCasaMouvementVoiture : public UChaosWheeledVehicleMovementComponent
{
    GENERATED_BODY()
public:
    virtual TUniquePtr<Chaos::FSimpleWheeledVehicle> CreatePhysicsVehicle() override;
    // (2026-11-17, point 6) applique la suspension de la fiche avant l'init physique des roues
    virtual void SetupVehicle(TUniquePtr<Chaos::FSimpleWheeledVehicle>& PVehicle) override;
};
