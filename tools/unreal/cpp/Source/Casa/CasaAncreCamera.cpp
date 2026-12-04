#include "CasaAncreCamera.h"
#include "CasaVoiture.h"

UCasaAncreCamera::UCasaAncreCamera()
{
    PrimaryComponentTick.bCanEverTick = true;
    PrimaryComponentTick.TickGroup = TG_PostPhysics;
}

UCasaCameraVoiture::UCasaCameraVoiture()
{
    PrimaryComponentTick.bCanEverTick = true;
    PrimaryComponentTick.TickGroup = TG_PostPhysics;
}

void UCasaCameraVoiture::TickComponent(float DeltaTime, ELevelTick TickType,
    FActorComponentTickFunction* ThisTickFunction)
{
    Super::TickComponent(DeltaTime, TickType, ThisTickFunction);
    if (ACasaVoiture* Voiture = Cast<ACasaVoiture>(GetOwner()))
        Voiture->DiagnostiquerCamera(DeltaTime);
}

void UCasaAncreCamera::TickComponent(float DeltaTime, ELevelTick TickType,
    FActorComponentTickFunction* ThisTickFunction)
{
    Super::TickComponent(DeltaTime, TickType, ThisTickFunction);
    if (ACasaVoiture* Voiture = Cast<ACasaVoiture>(GetOwner()))
        Voiture->StabiliserCamera(DeltaTime);
}
