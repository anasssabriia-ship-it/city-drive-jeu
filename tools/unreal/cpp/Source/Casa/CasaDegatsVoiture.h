#pragma once
#include "CoreMinimal.h"
#include "Components/ActorComponent.h"
#include "CasaDegatsVoiture.generated.h"

UCLASS(ClassGroup=(Casa))
class CASA_API UCasaDegatsVoiture : public UActorComponent
{
    GENERATED_BODY()
public:
    UCasaDegatsVoiture();
    virtual void BeginPlay() override;
    virtual void TickComponent(float Dt,ELevelTick Type,FActorComponentTickFunction* Fonction) override;
    virtual void EndPlay(const EEndPlayReason::Type Raison) override;
    void AppliquerImpact(const FVector& Position,const FVector& Normale,float DeltaVMetres,bool bCollisionReelle=false);
    void Peindre(const FLinearColor& Couleur);
    UFUNCTION(BlueprintCallable,Category="Casa|Preparation")
    static bool PreparerSquelette(class USkeletalMesh* Maillage,const FString& Chemin);
    bool EstPret() const { return bPret; }
    bool EstHorsService() const { return Integrite<=0.f; }
    float Sante() const { return Integrite; }
    float DeformationMax() const;
    int32 NombreCollisions() const { return Collisions; }
    int32 NombreVitres() const { return VitresBrisees; }
    int32 NombrePieces() const { return PiecesDetachees; }
    bool PhareCasse(int32 Cote) const { return Cote >= 0 && Cote < 2 ? bPhareCasse[Cote] : false; }
    class UPoseableMeshComponent* Maillage() const { return Visuel; }
private:
    UFUNCTION() void Choc(UPrimitiveComponent* Composant,AActor* Autre,UPrimitiveComponent* AutreComposant,FVector Impulsion,const FHitResult& Hit);
    UPROPERTY() TObjectPtr<class UPoseableMeshComponent> Visuel;
    UPROPERTY() TArray<TObjectPtr<class UStaticMeshComponent>> Panneaux;
    UPROPERTY() TArray<TObjectPtr<class UMaterialInstanceDynamic>> Verres;
    UPROPERTY() TArray<TObjectPtr<AActor>> Debris;
    TArray<FName> Os;
    TArray<FVector> Repos,Cibles,Actuels;
    TArray<FVector> CentresPanneaux;
    TArray<float> UsurePanneaux;
    TArray<bool> Detaches;
    TArray<int32> ZonesVerre;
    float UsureVerre[4]={0,0,0,0};
    bool bVerreBrise[4]={false,false,false,false};
    float UsurePhare[2]={0,0};
    bool bPhareCasse[2]={false,false};
    bool bPret=false;
    float Integrite=1.f;
    double DernierChoc=-100;
    FVector VitesseAvant=FVector::ZeroVector;
    int32 Collisions=0,VitresBrisees=0,PiecesDetachees=0;
    void CreerEclats(const FVector& Position,const FVector& Normale);
};
