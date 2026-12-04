#include "CasaVillasCotieres.h"
#include "Components/SceneComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Components/HierarchicalInstancedStaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Kismet/GameplayStatics.h"
#include "GameFramework/PlayerController.h"
#include "Misc/Paths.h"
#include "Misc/FileHelper.h"
#include "Serialization/JsonReader.h"
#include "Serialization/JsonSerializer.h"
#include "Misc/CommandLine.h"
#include "HAL/FileManager.h"
#include "Engine/World.h"

ACasaVillasCotieres::ACasaVillasCotieres()
{
    RootComponent=CreateDefaultSubobject<USceneComponent>(TEXT("VillasCotieres"));
    RootComponent->SetMobility(EComponentMobility::Static);
    PrimaryActorTick.bCanEverTick=true; PrimaryActorTick.TickInterval=.5f;
}
void ACasaVillasCotieres::BeginPlay()
{
    Super::BeginPlay(); FString Texte; TSharedPtr<FJsonObject> J;
    if(!FFileHelper::LoadFileToString(Texte,*(FPaths::ProjectDir()/TEXT("Donnees/villas_cotieres_implantation.json"))) || !FJsonSerializer::Deserialize(TJsonReaderFactory<>::Create(Texte),J) || !J.IsValid())
    {UE_LOG(LogTemp,Warning,TEXT("[villas cotieres] implantation absente ou invalide"));return;}
    const TArray<TSharedPtr<FJsonValue>>* Donnees=nullptr;if(!J->TryGetArrayField(TEXT("cells"),Donnees))return;
    int32 Nombre=0;
    for(const auto& V:*Donnees)
    {
        const TSharedPtr<FJsonObject> O=V->AsObject();if(!O.IsValid())continue;FCellule C;
        C.Cle=O->GetStringField(TEXT("key"));C.Sol=O->GetStringField(TEXT("garden_mesh"));
        const auto& A=O->GetArrayField(TEXT("origin_cm"));if(A.Num()!=3)continue;C.Origine=FVector(A[0]->AsNumber(),A[1]->AsNumber(),A[2]->AsNumber());
        for(const auto& X:O->GetArrayField(TEXT("houses")))
        {
            const auto& B=X->AsArray();if(B.Num()!=7 && B.Num()!=8)continue;
            C.Maisons.FindOrAdd(int32(B[0]->AsNumber())).Emplace(FRotator(0,B[4]->AsNumber(),0),FVector(B[1]->AsNumber(),B[2]->AsNumber(),B[3]->AsNumber()),FVector(B[5]->AsNumber(),B[6]->AsNumber(),B.Num()==8?B[7]->AsNumber():1));++Nombre;
        }
        for(const auto& X:O->GetArrayField(TEXT("gates")))
        {
            const auto& B=X->AsArray();if(B.Num()!=6)continue;
            C.Portails.FindOrAdd(int32(B[0]->AsNumber())).Emplace(FRotator(0,B[4]->AsNumber(),0),FVector(B[1]->AsNumber(),B[2]->AsNumber(),B[3]->AsNumber()),FVector(B[5]->AsNumber(),1,1));
        }
        const TArray<TSharedPtr<FJsonValue>>* Palmes=nullptr;
        if(O->TryGetArrayField(TEXT("palms"),Palmes))for(const auto& X:*Palmes)
        {
            const auto& B=X->AsArray();if(B.Num()==5)C.Palmiers.Emplace(FRotator(0,B[3]->AsNumber(),0),FVector(B[0]->AsNumber(),B[1]->AsNumber(),B[2]->AsNumber()),FVector(B[4]->AsNumber()));
        }
        Cellules.Add(MoveTemp(C));
    }
    UE_LOG(LogTemp,Display,TEXT("[villas cotieres] %d maisons, %d cellules; geometrie historique preservee hors masques generiques"),Nombre,Cellules.Num());
}
UStaticMesh* ACasaVillasCotieres::Modele(int32 Id,bool Portail)
{
    auto& Cache=Portail?ModelesPortails:ModelesMaisons;
    if(const auto* M=Cache.Find(Id))return M->Get();
    UStaticMesh* M=LoadObject<UStaticMesh>(nullptr,*FString::Printf(TEXT("/Game/Casa/VillasCotieresVille/Modeles/SM_%s_%02d"),Portail?TEXT("Portail"):TEXT("Maison"),Id));
    Cache.Add(Id,M);return M;
}
void ACasaVillasCotieres::Charger(int32 Index,float Distance)
{
    const FCellule& C=Cellules[Index];
    USceneComponent* Racine=NewObject<USceneComponent>(this);AddInstanceComponent(Racine);Racine->SetMobility(EComponentMobility::Static);Racine->SetupAttachment(RootComponent);Racine->SetRelativeLocation(C.Origine);Racine->RegisterComponent();Actives.Add(Index,Racine);
    if(UStaticMesh* M=LoadObject<UStaticMesh>(nullptr,*C.Sol))
    {
        UStaticMeshComponent* Sol=NewObject<UStaticMeshComponent>(this);AddInstanceComponent(Sol);Sol->SetMobility(EComponentMobility::Static);Sol->SetupAttachment(Racine);Sol->SetStaticMesh(M);Sol->SetCollisionProfileName(TEXT("BlockAll"));Sol->SetGenerateOverlapEvents(false);Sol->SetCanEverAffectNavigation(false);Sol->RegisterComponent();
    }
    auto Ajouter=[&](UStaticMesh* M,const TArray<FTransform>& Poses,bool Collision)
    {
        if(!M || Poses.IsEmpty())return;
        UHierarchicalInstancedStaticMeshComponent* H=NewObject<UHierarchicalInstancedStaticMeshComponent>(this);AddInstanceComponent(H);H->SetMobility(EComponentMobility::Static);H->SetupAttachment(Racine);H->SetStaticMesh(M);H->SetCollisionProfileName(Collision?TEXT("BlockAll"):TEXT("NoCollision"));H->SetGenerateOverlapEvents(false);H->SetCanEverAffectNavigation(false);H->SetCullDistances(0,int32(Distance));H->RegisterComponent();H->AddInstances(Poses,false,true);
    };
    for(const auto& P:C.Maisons)Ajouter(Modele(P.Key,false),P.Value,true);
    for(const auto& P:C.Portails)Ajouter(Modele(P.Key,true),P.Value,true);
    if(!C.Palmiers.IsEmpty())
    {
        if(!ModelePalmier)ModelePalmier=LoadObject<UStaticMesh>(nullptr,TEXT("/Game/Casa/VillasCotieresVille/Modeles/SM_Palmier"));
        Ajouter(ModelePalmier,C.Palmiers,false);
    }
}
void ACasaVillasCotieres::Retirer(int32 Index)
{
    if(auto* R=Actives.Find(Index))
    {
        TArray<USceneComponent*> Enfants;(*R)->GetChildrenComponents(true,Enfants);
        for(int32 I=Enfants.Num()-1;I>=0;--I)Enfants[I]->DestroyComponent();(*R)->DestroyComponent();Actives.Remove(Index);
    }
}
void ACasaVillasCotieres::Tick(float Dt)
{
    Super::Tick(Dt);APlayerController* PC=UGameplayStatics::GetPlayerController(this,0);if(!PC)return;
    FVector Vue;FRotator R;PC->GetPlayerViewPoint(Vue,R);
    const float Rayon=FMath::Clamp(50000.f+FMath::Abs(float(Vue.Z))*.9f,65000.f,200000.f);
    const float Distance=FMath::Max(100000.f,FMath::Abs(float(Vue.Z))*2.f);
    TArray<int32> Enlever;
    for(const auto& A:Actives)if(FVector::DistSquared2D(Vue,Cellules[A.Key].Origine)>FMath::Square(Rayon+55000.f))Enlever.Add(A.Key);
    for(int32 I:Enlever)Retirer(I);
    if(FMath::Abs(Distance-DerniereDistance)>10000.f)
    {
        for(const auto& A:Actives){TArray<USceneComponent*> Enfants;A.Value->GetChildrenComponents(true,Enfants);for(USceneComponent* E:Enfants)if(auto* H=Cast<UHierarchicalInstancedStaticMeshComponent>(E))H->SetCullDistances(0,int32(Distance));}DerniereDistance=Distance;
    }
    TArray<int32> Manquantes;
    for(int32 I=0;I<Cellules.Num();++I)if(!Actives.Contains(I) && FVector::DistSquared2D(Vue,Cellules[I].Origine)<FMath::Square(Rayon+36000.f))Manquantes.Add(I);
    Manquantes.Sort([&](int32 A,int32 B){return FVector::DistSquared2D(Vue,Cellules[A].Origine)<FVector::DistSquared2D(Vue,Cellules[B].Origine);});
    for(int32 I=0;I<FMath::Min(2,Manquantes.Num());++I)Charger(Manquantes[I],Distance);
    if(!ValidationFaite && GetWorld()->GetRealTimeSeconds()>30 && FParse::Param(FCommandLine::Get(),TEXT("CasaTestVillasCotieres")))
    {
        ValidationFaite=true;int32 Chargees=0,Testees=0,Toits=0;
        TArray<int32> Proches;Actives.GetKeys(Proches);Proches.Sort([&](int32 A,int32 B){return FVector::DistSquared2D(Vue,Cellules[A].Origine)<FVector::DistSquared2D(Vue,Cellules[B].Origine);});
        for(int32 Index:Proches)
        {
            TArray<USceneComponent*> Enfants;Actives[Index]->GetChildrenComponents(true,Enfants);
            for(USceneComponent* E:Enfants)if(auto* H=Cast<UHierarchicalInstancedStaticMeshComponent>(E);H && H->GetStaticMesh() && H->GetStaticMesh()->GetName().StartsWith(TEXT("SM_Maison_")))
            {
                Chargees+=H->GetInstanceCount();
                if(Testees>=5 || H->GetInstanceCount()==0)continue;
                FTransform T;H->GetInstanceTransform(0,T,true);const FBox B=H->GetStaticMesh()->GetBoundingBox();bool Touche=false;
                for(float X:{-.3f,0.f,.3f})for(float Y:{-.3f,0.f,.3f})
                {
                    const FVector P=T.TransformPosition(FVector(B.GetCenter().X+B.GetSize().X*X,B.GetCenter().Y+B.GetSize().Y*Y,0));FHitResult Hit;
                    if(GetWorld()->LineTraceSingleByChannel(Hit,FVector(P.X,P.Y,3000),FVector(P.X,P.Y,-500),ECC_Visibility,FCollisionQueryParams(SCENE_QUERY_STAT(CasaVillaRoof),true)) && Hit.GetComponent()==H)Touche=true;
                }
                ++Testees;if(Touche)++Toits;
            }
        }
        const bool Ok=Chargees>0 && Testees>0 && Toits==Testees;
        FString Dossier=FPaths::ProjectSavedDir()/TEXT("ValidationVillas");FParse::Value(FCommandLine::Get(),TEXT("CasaValidationSortie="),Dossier);IFileManager::Get().MakeDirectory(*Dossier,true);
        const FString Rapport=FString::Printf(TEXT("{\"passed\":%s,\"active_cells\":%d,\"loaded_houses\":%d,\"roof_tests\":%d,\"roof_hits\":%d}"),Ok?TEXT("true"):TEXT("false"),Actives.Num(),Chargees,Testees,Toits);
        FFileHelper::SaveStringToFile(Rapport,*(Dossier/TEXT("validation_villas_cotieres.json")));
        UE_LOG(LogTemp,Display,TEXT("[villas cotieres] TEST %s %s"),Ok?TEXT("PASS"):TEXT("FAIL"),*Rapport);
    }
}
