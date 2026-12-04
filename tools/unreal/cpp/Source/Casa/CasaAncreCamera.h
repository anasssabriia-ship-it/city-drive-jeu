#pragma once

#include "CoreMinimal.h"
#include "Components/SceneComponent.h"
#include "Camera/CameraComponent.h"
#include "CasaAncreCamera.generated.h"

// Suit le chassis apres la physique, avant le calcul du bras de camera.
UCLASS()
class CASA_API UCasaAncreCamera : public USceneComponent
{
    GENERATED_BODY()
public:
    UCasaAncreCamera();
    virtual void TickComponent(float DeltaTime, ELevelTick TickType,
        FActorComponentTickFunction* ThisTickFunction) override;
};

UCLASS()
class CASA_API UCasaCameraVoiture : public UCameraComponent
{
    GENERATED_BODY()
public:
    UCasaCameraVoiture();
    virtual void TickComponent(float DeltaTime, ELevelTick TickType,
        FActorComponentTickFunction* ThisTickFunction) override;
};
