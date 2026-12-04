#include "CasaMouvementVoiture.h"
#include "CasaVoiture.h"
#include "SimpleVehicle.h"

class FCasaSimulationVoiture : public UChaosWheeledVehicleSimulation
{
    int32 DernierRapport = 0;
    float Stabilisation = 0.f;
public:
    virtual void ProcessMechanicalSimulation(float DeltaTime) override
    {
        if (!PVehicle || !PVehicle->HasTransmission())
        {
            UChaosWheeledVehicleSimulation::ProcessMechanicalSimulation(DeltaTime);
            return;
        }
        auto& Boite = PVehicle->GetTransmission();
        const int32 Rapport = Boite.GetCurrentGear();
        if (Rapport > 0 && Rapport != DernierRapport) Stabilisation = .35f;
        DernierRapport = Rapport;
        // SetupPtr is the public configuration pointer; the inherited template
        // accessors are not exported by the installed editor DLL on Windows.
        auto& Configuration = *const_cast<Chaos::FSimpleTransmissionConfig*>(Boite.SetupPtr);
        const Chaos::ETransmissionType Type = Configuration.TransmissionType;
        // Chaos filters the coupled engine RPM at 4 Hz. Without this dwell, the
        // first frame after re-engagement can still be below ChangeDownRPM and
        // immediately start another shift, cascading to first at road speed.
        // Only suspend automatic decisions; Chaos still advances its shift timer.
        if (Stabilisation > 0.f && Type == Chaos::ETransmissionType::Automatic)
            Configuration.TransmissionType = Chaos::ETransmissionType::Manual;
        UChaosWheeledVehicleSimulation::ProcessMechanicalSimulation(DeltaTime);
        Configuration.TransmissionType = Type;
        Stabilisation = FMath::Max(0.f, Stabilisation - DeltaTime);
    }
};

TUniquePtr<Chaos::FSimpleWheeledVehicle> UCasaMouvementVoiture::CreatePhysicsVehicle()
{
    VehicleSimulationPT = MakeUnique<FCasaSimulationVoiture>();
    return UChaosVehicleMovementComponent::CreatePhysicsVehicle();
}

// (2026-11-17, point 6) la config physique des roues est lue sur leur CDO dans SetupVehicle :
// on y reporte la suspension de la fiche du modèle avant l'initialisation.
void UCasaMouvementVoiture::SetupVehicle(TUniquePtr<Chaos::FSimpleWheeledVehicle>& PVehicle)
{
    if (ACasaVoiture* V = Cast<ACasaVoiture>(GetOwner())) V->AppliquerSuspensionFiche();
    Super::SetupVehicle(PVehicle);
}
