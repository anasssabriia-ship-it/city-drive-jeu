#pragma once
#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "CasaTram.generated.h"

class UStaticMesh;
class UStaticMeshComponent;
class UBoxComponent;
class UHierarchicalInstancedStaticMeshComponent;
class ACameraActor;

// Restored from assets/tram.glb and src/tram.js. Distances below are centimetres.
UCLASS()
class CASA_API ACasaTram : public AActor
{
    GENERATED_BODY()
public:
    ACasaTram();
    virtual void BeginPlay() override;
    virtual void Tick(float DeltaSeconds) override;
    virtual void EndPlay(const EEndPlayReason::Type Raison) override;
    struct FObstacle { FVector Position, Direction; float Longueur, Vitesse; };
    void Obstacles(TArray<FObstacle>& Sortie) const;
private:
    struct FChemin {
        TArray<FVector> Points; TArray<double> Distances;
        void Lire(const TArray<TSharedPtr<class FJsonValue>>& Valeurs);
        FVector Point(double S) const;
        double Longueur() const { return Distances.IsEmpty() ? 0 : Distances.Last(); }
        void Lisser(int32 Passes);                 // (2026-11-20) Chaikin : rails sans cassure dans les courbes
        double Projeter(const FVector& P) const;  // abscisse du point du chemin le plus proche
    };
    struct FLigne { FString Ref; FChemin Chemin; TArray<double> Arrets; int32 Retour=INDEX_NONE; };
    struct FRame { int32 Ligne=0, Prochain=0; double S=0; float V=0, Attente=0; bool DemiTour=false; };
    struct FVue { int32 Rame=INDEX_NONE; TArray<UStaticMeshComponent*> Modules; TArray<UBoxComponent*> Boites; };
    TArray<FLigne> Lignes;
    TArray<FRame> Rames;
    TArray<FVue> Vues;
    UPROPERTY() TArray<TObjectPtr<UStaticMesh>> Modeles;
    UPROPERTY() TArray<TObjectPtr<UActorComponent>> Composants;
    UPROPERTY() TObjectPtr<ACameraActor> CameraTest;
    UHierarchicalInstancedStaticMeshComponent* Instances(const TCHAR* Nom, const TCHAR* Materiau, bool Collision=false, const TCHAR* Maillage=TEXT("/Engine/BasicShapes/Cube.Cube"));
    void Infrastructure(const TSharedPtr<class FJsonObject>& Donnees);
    void Avancer(FRame& Rame, float Dt, double Libre);
    void Placer(const FVector& Focus);
    void Tester();
    float TempsTest=0; int32 Captures=0, ArretsEffectues=0, Retours=0;
    int32 NbRails=0, NbQuais=0; double DistanceTest=0; float VitesseMax=0;
    bool bTest=false, bTestEcrit=false, bAutoTest=false, bFreinTest=false, bCollisionTest=false;
    FString SortieTest;
};
