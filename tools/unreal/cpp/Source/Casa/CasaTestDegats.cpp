#include "CasaTestDegats.h"
#include "CasaVoiture.h"
#include "CasaDegatsVoiture.h"
#include "Components/BoxComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "ChaosWheeledVehicleMovementComponent.h"
#include "Camera/CameraActor.h"
#include "Camera/CameraComponent.h"
#include "GameFramework/PlayerController.h"
#include "EngineUtils.h"
#include "Engine/World.h"
#include "HighResScreenshot.h"
#include "Misc/CommandLine.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
#include "HAL/FileManager.h"

ACasaTestDegats::ACasaTestDegats()
{
    PrimaryActorTick.bCanEverTick=true;
    Piste=CreateDefaultSubobject<UBoxComponent>(TEXT("PisteDegats"));SetRootComponent(Piste);Piste->SetBoxExtent(FVector(6000,3000,20));Piste->SetCollisionProfileName(TEXT("BlockAll"));
    auto Sol=CreateDefaultSubobject<UStaticMeshComponent>(TEXT("SolVisibleDegats"));Sol->SetupAttachment(Piste);Sol->SetStaticMesh(LoadObject<UStaticMesh>(nullptr,TEXT("/Engine/BasicShapes/Cube.Cube")));Sol->SetRelativeScale3D(FVector(120,60,.4f));Sol->SetCollisionEnabled(ECollisionEnabled::NoCollision);
    Mur=CreateDefaultSubobject<UBoxComponent>(TEXT("MurDegats"));Mur->SetupAttachment(Piste);Mur->SetBoxExtent(FVector(30,500,200));Mur->SetRelativeLocation(FVector(600,0,180));Mur->SetCollisionProfileName(TEXT("BlockAll"));
}
void ACasaTestDegats::BeginPlay()
{
    Super::BeginPlay();SetActorLocation(FVector(0,0,49980));Modele=TEXT("s600");FParse::Value(FCommandLine::Get(),TEXT("CasaVoiture="),Modele);
    if(!FParse::Value(FCommandLine::Get(),TEXT("CasaDegatsSortie="),Dossier))Dossier=FPaths::ProjectSavedDir()/TEXT("TestDegats")/Modele;
    IFileManager::Get().MakeDirectory(*Dossier,true);Csv=TEXT("t_s,reels,deformation_cm,sante,vitres,pieces,vitesse_kmh,acceleration\n");
}
void ACasaTestDegats::Photo(const FString& Nom)
{
    FScreenshotRequest::RequestScreenshot(Dossier/(Nom+TEXT(".png")),false,false);
}
void ACasaTestDegats::Tick(float Dt)
{
    Super::Tick(Dt);const double Now=GetWorld()->GetTimeSeconds();
    if(Debut<0)
    {
        if(Now<8)return;
        for(TActorIterator<ACasaVoiture> It(GetWorld());It;++It)if(It->Fiche.Nom==Modele){Voiture=*It;break;}
        if(!Voiture)return;
        Voiture->SetActorLocationAndRotation(FVector(-1800,0,50000-Voiture->Fiche.SolCm()+20),FRotator::ZeroRotator,false,nullptr,ETeleportType::TeleportPhysics);
        Voiture->GetMesh()->SetPhysicsLinearVelocity(FVector::ZeroVector);Voiture->GetMesh()->SetPhysicsAngularVelocityInDegrees(FVector::ZeroVector);
        auto PC=GetWorld()->GetFirstPlayerController();PC->Possess(Voiture);Voiture->bArret=false;Voiture->TestGaz=0;Voiture->TestFrein=0;
        Camera=GetWorld()->SpawnActor<ACameraActor>();Camera->GetCameraComponent()->SetFieldOfView(52.f);PC->SetViewTarget(Camera);Debut=Now;
    }
    auto D=Voiture->Degats();if(!D)return;const float T=Now-Debut;
    const FVector C=Voiture->GetActorLocation();Camera->SetActorLocation(C+FVector(620,-720,310));Camera->SetActorRotation((C+FVector(0,0,65)-Camera->GetActorLocation()).Rotation());
    auto M=Cast<UChaosWheeledVehicleMovementComponent>(Voiture->GetVehicleMovementComponent());
    if(Etape==0 && T>1)
    {
        const float Sante=D->Sante();D->AppliquerImpact(C,FVector(-1,0,0),.8f);bPetitChoc=FMath::IsNearlyEqual(Sante,D->Sante())&&D->DeformationMax()<.01f;
        Photo(TEXT("avant"));Voiture->TestGaz=1;Voiture->GetMesh()->SetPhysicsLinearVelocity(FVector(2000,0,0));Etape=1;
    }
    if(T>4.5 && !bPhotoImpact){Photo(TEXT("collision_reelle"));bPhotoImpact=true;}
    if(Etape>=1 && Etape<=4 && T>4+Etape*2)
    {
        const FVector P=Voiture->GetMesh()->GetComponentTransform().TransformPosition(FVector((Voiture->Fiche.Cx+Voiture->Fiche.L*.85f)*100.f,0,Voiture->Fiche.SolCm()+65));
        D->AppliquerImpact(P,Voiture->GetActorForwardVector()*-1,25.f);++Etape;
    }
    if(Etape==5 && T>13)
    {
        const FVector P=Voiture->GetMesh()->GetComponentTransform().TransformPosition(FVector(Voiture->Fiche.Cx*100.f,-Voiture->Fiche.W*95.f,Voiture->Fiche.SolCm()+Voiture->Fiche.Toit*70.f));
        D->AppliquerImpact(P,Voiture->GetActorRightVector(),25.f);Etape=6;
    }
    if(T>15.5 && !bPhotoFin){Photo(TEXT("apres"));bPhotoFin=true;}
    if(T-DerniereLigne>.099)
    {
        DerniereLigne=T;Csv+=FString::Printf(TEXT("%.3f,%d,%.3f,%.4f,%d,%d,%.3f,%.3f\n"),T,D->NombreCollisions(),D->DeformationMax(),D->Sante(),D->NombreVitres(),D->NombrePieces(),M->GetForwardSpeed()*.036f,M->GetThrottleInput());
    }
    if(T>18 && !bEcrit)
    {
        bEcrit=true;const bool Passe=D->EstPret()&&D->NombreCollisions()>0&&D->DeformationMax()>5&&D->NombreVitres()>=2&&D->NombrePieces()>0&&D->EstHorsService()&&bPetitChoc&&M->GetThrottleInput()<.001f;
        const FString Json=FString::Printf(TEXT("{\"model\":\"%s\",\"passed\":%s,\"ready\":%s,\"real_collisions\":%d,\"deformation_cm\":%.3f,\"health\":%.4f,\"broken_glass_zones\":%d,\"detached_parts\":%d,\"small_impact_ignored\":%s,\"throttle_at_end\":%.4f,\"protocol\":\"real wall collision followed by calibrated scripted impacts\"}"),*Modele,Passe?TEXT("true"):TEXT("false"),D->EstPret()?TEXT("true"):TEXT("false"),D->NombreCollisions(),D->DeformationMax(),D->Sante(),D->NombreVitres(),D->NombrePieces(),bPetitChoc?TEXT("true"):TEXT("false"),M->GetThrottleInput());
        FFileHelper::SaveStringToFile(Json,*(Dossier/TEXT("resultat_moteur.json")),FFileHelper::EEncodingOptions::ForceUTF8WithoutBOM);FFileHelper::SaveStringToFile(Csv,*(Dossier/TEXT("degats.csv")),FFileHelper::EEncodingOptions::ForceUTF8WithoutBOM);
        UE_LOG(LogTemp,Display,TEXT("[test-degats] fin %s passed=%d"),*Modele,Passe);
    }
    if(T>19 && bEcrit)GetWorld()->GetFirstPlayerController()->ConsoleCommand(TEXT("quit"));
}
