#include "CasaTram.h"
#include "Camera/CameraActor.h"
#include "Camera/CameraComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Components/BoxComponent.h"
#include "Components/TextRenderComponent.h"
#include "Components/HierarchicalInstancedStaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "GameFramework/PlayerController.h"
#include "Kismet/GameplayStatics.h"
#include "Misc/CommandLine.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
#include "Serialization/JsonReader.h"
#include "Serialization/JsonSerializer.h"
#include "UnrealClient.h"

namespace {
constexpr float Centres[7]={-1837.7f,-1132.8f,-567.7f,-8.9f,543.6f,1102.4f,1822.4f};
constexpr float Longueurs[7]={756.9f,652.8f,477.5f,640.1f,464.8f,652.8f,787.4f};
constexpr double DemiRame=2216.1;
void Cube(UHierarchicalInstancedStaticMeshComponent* C, const FVector& P, const FVector& Taille, float Yaw=0) {
    C->AddInstance(FTransform(FRotator(0,Yaw,0),P,Taille/100.),true);
}
void Barre(UHierarchicalInstancedStaticMeshComponent* C, const FVector& A, const FVector& B, float Largeur, float Hauteur) {
    FVector D=B-A; C->AddInstance(FTransform(D.Rotation(),(A+B)*.5,FVector(D.Size(),Largeur,Hauteur)/100.),true);
}
}

ACasaTram::ACasaTram() {
    PrimaryActorTick.bCanEverTick=true;
    RootComponent=CreateDefaultSubobject<USceneComponent>(TEXT("Racine"));
}
void ACasaTram::FChemin::Lire(const TArray<TSharedPtr<FJsonValue>>& V) {
    Points.Reset(); Distances.Reset(); double S=0;
    for(int32 I=0;I+2<V.Num();I+=3) {
        const FVector P(V[I]->AsNumber(),V[I+2]->AsNumber(),V[I+1]->AsNumber());
        if(!Points.IsEmpty()) { const double D=FVector::Dist2D(Points.Last(),P); if(D<.01) continue; S+=D; }
        Points.Add(P); Distances.Add(S);
    }
}
FVector ACasaTram::FChemin::Point(double S) const {
    if(Points.Num()<2) return Points.IsEmpty()?FVector::ZeroVector:Points[0];
    int32 A=0,B=Points.Num()-1;
    if(S<=0) B=1;
    else if(S>=Longueur()) A=B-1;
    else while(B-A>1) { int32 M=(A+B)/2; if(Distances[M]<=S) A=M; else B=M; }
    return FMath::Lerp(Points[A],Points[B],(S-Distances[A])/(Distances[B]-Distances[A]));
}
void ACasaTram::FChemin::Lisser(int32 Passes) {
    for(int32 K=0;K<Passes&&Points.Num()>2;++K) {
        TArray<FVector> Q; Q.Add(Points[0]);
        for(int32 I=0;I+1<Points.Num();++I) {
            const FVector A=Points[I],B=Points[I+1];
            if(FVector::Dist2D(A,B)<200.) { if(I+1==Points.Num()-1) Q.Add(B); continue; }   // segments courts : gardés tels quels
            if(I>0) Q.Add(FMath::Lerp(A,B,.25)); else Q.Add(FMath::Lerp(A,B,.25));
            if(I+1<Points.Num()-1) Q.Add(FMath::Lerp(A,B,.75)); else Q.Add(B);
        }
        Points=MoveTemp(Q);
    }
    Distances.Reset(); double S=0;
    for(int32 I=0;I<Points.Num();++I) { if(I) S+=FVector::Dist2D(Points[I-1],Points[I]); Distances.Add(S); }
}
double ACasaTram::FChemin::Projeter(const FVector& P) const {
    double Meilleur=1.e30,Res=0;
    for(int32 I=1;I<Points.Num();++I) {
        const FVector A=Points[I-1],B=Points[I]; const FVector2D AB(B-A),AP(P-A);
        const double L2=FMath::Max(AB.SizeSquared(),1e-6); const double T=FMath::Clamp(double(FVector2D::DotProduct(AP,AB))/L2,0.,1.);
        const double D=FVector2D::DistSquared(FVector2D(A)+AB*T,FVector2D(P));
        if(D<Meilleur) { Meilleur=D; Res=Distances[I-1]+T*(Distances[I]-Distances[I-1]); }
    }
    return Res;
}
UHierarchicalInstancedStaticMeshComponent* ACasaTram::Instances(const TCHAR* Nom,const TCHAR* Materiau,bool Collision,const TCHAR* Maillage) {
    auto* C=NewObject<UHierarchicalInstancedStaticMeshComponent>(this,Nom);
    C->SetupAttachment(RootComponent); C->SetStaticMesh(LoadObject<UStaticMesh>(nullptr,Maillage));
    C->SetMaterial(0,LoadObject<UMaterialInterface>(nullptr,*FString::Printf(TEXT("/Game/Casa/Tram/M_%s.M_%s"),Materiau,Materiau)));
    C->SetCollisionEnabled(Collision?ECollisionEnabled::QueryAndPhysics:ECollisionEnabled::NoCollision);
    C->SetCollisionObjectType(ECC_WorldStatic); C->SetCollisionResponseToAllChannels(ECR_Block);
    C->SetCullDistances(0,75000); C->SetCastShadow(Collision); C->bAutoRebuildTreeOnInstanceChanges=false; C->RegisterComponent(); Composants.Add(C); return C;
}
void ACasaTram::Infrastructure(const TSharedPtr<FJsonObject>& D) {
    auto* Rail=Instances(TEXT("Rails"),TEXT("rail")); auto* Fil=Instances(TEXT("Catenaires"),TEXT("tram_dark"));
    auto* Lit=Instances(TEXT("Assise"),TEXT("bed")); auto* Poteau=Instances(TEXT("Poteaux"),TEXT("rail"),true);
    TArray<FChemin> Voies; TArray<FBox2D> Boites;
    for(const auto& V:D->GetArrayField(TEXT("tracks"))) { FChemin P; P.Lire(V->AsArray()); P.Lisser(3); FBox2D B(ForceInit); for(const FVector& Q:P.Points) B+=FVector2D(Q); Voies.Add(MoveTemp(P)); Boites.Add(B.ExpandBy(1000)); }
    // (2026-11-20, src/tram.js) poteaux du côté opposé à l'autre voie : l'entre-voies reste libre
    auto DistanceAutre=[&](const FVector& Q,int32 Soi) {
        double Min=1e9;
        for(int32 K=0;K<Voies.Num();++K) {
            if(K==Soi||!Boites[K].IsInside(FVector2D(Q))) continue;
            const TArray<FVector>& Pts=Voies[K].Points;
            for(int32 I=1;I<Pts.Num();++I) Min=FMath::Min(Min,double(FMath::PointDistToSegment(FVector(Q.X,Q.Y,0),FVector(Pts[I-1].X,Pts[I-1].Y,0),FVector(Pts[I].X,Pts[I].Y,0))));
        }
        return Min;
    };
    for(int32 IV=0;IV<Voies.Num();++IV) {
        const FChemin& P=Voies[IV];
        for(int32 I=1;I<P.Points.Num();++I) {
            const FVector A=P.Points[I-1],B=P.Points[I],Dir=(B-A).GetSafeNormal2D(),N(-Dir.Y,Dir.X,0);
            Barre(Lit,A+FVector(0,0,2),B+FVector(0,0,2),290,4);
            for(float S:{-1.f,1.f}) { Barre(Rail,A+N*(S*71.75)+FVector(0,0,4.5),B+N*(S*71.75)+FVector(0,0,4.5),7,4); ++NbRails; }
            Barre(Fil,A+FVector(0,0,580),B+FVector(0,0,580),1.2f,1.2f);
        }
        for(double S=0;S<P.Longueur();S+=4000) {
            const FVector A=P.Point(S),Dir=(P.Point(S+50)-P.Point(S-50)).GetSafeNormal2D(),N0(-Dir.Y,Dir.X,0);
            const FVector N=DistanceAutre(A+N0*190,IV)>=DistanceAutre(A-N0*190,IV)?N0:-N0;
            Cube(Poteau,A+N*190+FVector(0,0,310),FVector(12,12,620));
            Barre(Fil,A+N*190+FVector(0,0,600),A-N*20+FVector(0,0,600),7,7);
        }
    }
    auto* Quai=Instances(TEXT("Quais"),TEXT("platform"),true); auto* Bord=Instances(TEXT("Bordures"),TEXT("edge"));
    auto* Abri=Instances(TEXT("Abris"),TEXT("tram_dark"),true); auto* Machine=Instances(TEXT("Bornes"),TEXT("orange"),false);
    // (2026-11-20) détails des quais de src/tram.js : panneau vert + pastilles des lignes, garde-corps, valideurs, distributeur gris, paroi perforée
    auto* Vert=Instances(TEXT("Panneaux"),TEXT("tram_vert")); auto* Gris=Instances(TEXT("Distributeurs"),TEXT("tram_gris"),true);
    auto* Acier=Instances(TEXT("GardeCorps"),TEXT("rail")); auto* AcierCol=Instances(TEXT("GardeCorpsCollision"),TEXT("rail"),true); AcierCol->SetVisibility(false);
    auto* Ecran=Instances(TEXT("Parois"),TEXT("tram_ecran"),false,TEXT("/Engine/BasicShapes/Plane.Plane"));   // plan : UV 0..1 sur toute la paroi
    TMap<FString,UHierarchicalInstancedStaticMeshComponent*> Pastilles;
    for(const TCHAR* Ref:{TEXT("T1"),TEXT("T2"),TEXT("T3"),TEXT("T4")}) Pastilles.Add(Ref,Instances(*FString::Printf(TEXT("Pastilles_%s"),Ref),*FString::Printf(TEXT("ligne_%s"),Ref)));
    auto Texte=[&](const FString& S,const FVector& Ou,const FVector& Vers,float Taille) {
        auto* T=NewObject<UTextRenderComponent>(this); T->SetupAttachment(RootComponent);
        T->SetText(FText::FromString(S)); T->SetWorldSize(Taille); T->SetHorizontalAlignment(EHTA_Center); T->SetVerticalAlignment(EVRTA_TextCenter);
        T->SetTextRenderColor(FColor::White); T->SetCollisionEnabled(ECollisionEnabled::NoCollision); T->SetCullDistance(15000);
        T->RegisterComponent(); T->SetWorldLocationAndRotation(Ou,Vers.Rotation()); Composants.Add(T);
    };
    for(const auto& V:D->GetArrayField(TEXT("platforms"))) {
        const auto O=V->AsObject(); const double Yaw=O->GetNumberField(TEXT("yaw")),Side=O->GetNumberField(TEXT("side"));
        const FVector F(FMath::Sin(Yaw),FMath::Cos(Yaw),0),N(F.Y*Side,-F.X*Side,0);
        const FVector P=FVector(O->GetNumberField(TEXT("x")),O->GetNumberField(TEXT("z")),O->GetNumberField(TEXT("y")))*100+N*320;
        const float Angle=F.Rotation().Yaw;
        Cube(Quai,P+FVector(0,0,10),FVector(4600,300,30),Angle); ++NbQuais;
        Cube(Bord,P-N*130+FVector(0,0,26),FVector(4600,25,1),Angle);
        Cube(Abri,P+FVector(0,0,325),FVector(1400,320,20),Angle);
        for(float S:{-650.f,0.f,650.f}) Cube(Abri,P+N*122+F*S+FVector(0,0,170),FVector(16,16,290),Angle);
        Ecran->AddInstance(FTransform(FRotator(0,Angle,90),P+N*140+FVector(0,0,165),FVector(12,2.1,1)),true);   // tôle perforée (plan debout)
        Cube(AcierCol,P+N*140+FVector(0,0,165),FVector(1200,2,210),Angle);              // sa collision
        Cube(Abri,P+FVector(0,0,75),FVector(300,45,45),Angle);
        Cube(Gris,P+F*900+N*97+FVector(0,0,110),FVector(70,50,170),Angle);              // distributeur gris, écran orange côté voie
        Cube(Machine,P+F*900+N*71+FVector(0,0,153),FVector(40,2,35),Angle);
        for(float Z:{1100.f,-950.f}) { Cube(Gris,P+F*Z+N*90+FVector(0,0,85),FVector(25,18,120),Angle); Cube(Machine,P+F*Z+N*80+FVector(0,0,125),FVector(16,2,16),Angle); }   // valideurs
        for(float S=-1900;S<=1900.01f;S+=250) Cube(Acier,P+N*150+F*S+FVector(0,0,75),FVector(6,6,100),Angle);   // garde-corps au fond du quai
        Cube(Acier,P+N*150+FVector(0,0,125),FVector(3800,6,5),Angle); Cube(AcierCol,P+N*150+FVector(0,0,77),FVector(3800,6,105),Angle);
        // panneau vert sous l'auvent, côté voie : pastilles des lignes à gauche, nom de la station
        const FVector Haut=P-N*150+FVector(0,0,290);
        Cube(Vert,Haut,FVector(1120,4,55),Angle);
        const FString Nom=O->GetStringField(TEXT("name")); const auto& Refs=O->GetArrayField(TEXT("lines"));
        for(int32 K=0;K<Refs.Num();++K) {
            const FString Ref=Refs[K]->AsString(); const FVector Q=Haut-F*(500-K*50);
            if(auto** H=Pastilles.Find(Ref)) Cube(*H,Q,FVector(40,8,40),Angle);
            Texte(Ref,Q-N*5,-N,20); Texte(Ref,Q+N*5,N,20);
        }
        Texte(Nom,Haut-N*3+F*(Refs.Num()*25),-N,30); Texte(Nom,Haut+N*3+F*(Refs.Num()*25),N,30);
    }
    for(auto& C:Composants) if(auto* H=Cast<UHierarchicalInstancedStaticMeshComponent>(C)) H->BuildTreeIfOutdated(true,true);
}
void ACasaTram::BeginPlay() {
    Super::BeginPlay(); FString Texte; TSharedPtr<FJsonObject> D;
    if(!FFileHelper::LoadFileToString(Texte,*(FPaths::ProjectDir()/TEXT("Donnees/tram.json"))) || !FJsonSerializer::Deserialize(TJsonReaderFactory<>::Create(Texte),D) || !D.IsValid()) {
        UE_LOG(LogTemp,Error,TEXT("[tram] Missing/invalid Donnees/tram.json")); SetActorTickEnabled(false); return;
    }
    for(int32 I=0;I<7;++I) {
        auto* M=LoadObject<UStaticMesh>(nullptr,*FString::Printf(TEXT("/Game/Casa/Tram/SM_module_%d.SM_module_%d"),I,I));
        if(!M) { UE_LOG(LogTemp,Error,TEXT("[tram] Missing original module %d"),I); SetActorTickEnabled(false); return; } Modeles.Add(M);
    }
    for(const auto& V:D->GetArrayField(TEXT("routes"))) {
        const auto O=V->AsObject(); FLigne L; L.Ref=O->GetStringField(TEXT("ref")); L.Chemin.Lire(O->GetArrayField(TEXT("path")));
        TArray<FVector> PointsArrets; for(const auto& Stop:O->GetArrayField(TEXT("stops"))) PointsArrets.Add(L.Chemin.Point(Stop->AsObject()->GetNumberField(TEXT("s"))*100.));
        L.Chemin.Lisser(3);   // même lissage que les voies ; les arrêts sont reprojetés sur le chemin lissé
        for(const FVector& A:PointsArrets) L.Arrets.Add(L.Chemin.Projeter(A));
        L.Arrets.Sort(); if(L.Chemin.Longueur()>DemiRame*2) Lignes.Add(MoveTemp(L));
    }
    for(int32 I=0;I<Lignes.Num();++I) {
        for(int32 J=0;J<Lignes.Num();++J) if(I!=J&&Lignes[I].Ref==Lignes[J].Ref) { Lignes[I].Retour=J; break; }
        const int32 N=FMath::Max(2,FMath::FloorToInt(Lignes[I].Chemin.Longueur()/160000));
        for(int32 K=0;K<N;++K) {
            FRame R; R.Ligne=I; R.S=Lignes[I].Chemin.Longueur()*(K+.5)/N;
            while(R.Prochain<Lignes[I].Arrets.Num()&&Lignes[I].Arrets[R.Prochain]<=R.S) ++R.Prochain;
            Rames.Add(R);
        }
    }
    Infrastructure(D);
    for(int32 V=0;V<14;++V) {
        FVue Vue;
        for(int32 I=0;I<7;++I) {
            auto* Mesh=NewObject<UStaticMeshComponent>(this); Mesh->SetupAttachment(RootComponent); Mesh->SetStaticMesh(Modeles[I]);
            Mesh->SetCollisionEnabled(ECollisionEnabled::NoCollision); Mesh->SetVisibility(false); Mesh->RegisterComponent(); Composants.Add(Mesh); Vue.Modules.Add(Mesh);
            auto* Box=NewObject<UBoxComponent>(this); Box->SetupAttachment(RootComponent); Box->SetBoxExtent(FVector(Longueurs[I]/2,133,165));
            Box->SetCollisionEnabled(ECollisionEnabled::NoCollision); Box->SetCollisionObjectType(ECC_WorldDynamic); Box->SetCollisionResponseToAllChannels(ECR_Block);
            Box->RegisterComponent(); Composants.Add(Box); Vue.Boites.Add(Box);
        } Vues.Add(MoveTemp(Vue));
    }
    bTest=FParse::Param(FCommandLine::Get(),TEXT("CasaTestTram"));
    SortieTest=FPaths::ProjectSavedDir()/TEXT("Tram"); FParse::Value(FCommandLine::Get(),TEXT("CasaTramSortie="),SortieTest);
    if((bTest||FParse::Param(FCommandLine::Get(),TEXT("CasaDepartTram")))&&!Lignes.IsEmpty()&&!Rames.IsEmpty()) {
        // Inspect T1 in the city centre, rather than its distant starting terminus.
        const auto& P=Lignes[0].Chemin; int32 Proche=0; double Meilleur=1.e30;
        for(int32 I=0;I<P.Points.Num();++I) { const double Dist=P.Points[I].SizeSquared2D(); if(Dist<Meilleur) { Meilleur=Dist; Proche=I; } }
        Rames[0].S=P.Distances[Proche]; Rames[0].Prochain=0;
        while(Rames[0].Prochain<Lignes[0].Arrets.Num()&&Lignes[0].Arrets[Rames[0].Prochain]<=Rames[0].S) ++Rames[0].Prochain;
        if(auto* PC=UGameplayStatics::GetPlayerController(this,0)) if(APawn* Pawn=PC->GetPawn()) Pawn->SetActorLocation(P.Point(Rames[0].S)+FVector(0,2000,300));
    }
    if(bTest) {
        // Same update routine, exercising an entire short line including station dwell and reversal.
        const int32 Index=Lignes.Num(); FLigne Courte; Courte.Ref=TEXT("TEST"); Courte.Chemin.Points={FVector::ZeroVector,FVector(20000,0,0)}; Courte.Chemin.Distances={0,20000}; Courte.Arrets={8000,14000}; Courte.Retour=Index;
        Lignes.Add(Courte); FRame R; R.Ligne=Index; R.S=DemiRame; const int32 A=ArretsEffectues,T=Retours;
        for(int32 I=0;I<10000;++I) Avancer(R,.05f,1.e12);
        bAutoTest=ArretsEffectues-A>=2&&Retours>T;
        R=FRame(); R.Ligne=Index; R.S=DemiRame; R.V=1250;
        const double Avant=R.S; for(int32 I=0;I<200;++I) Avancer(R,.05f,0);
        bFreinTest=R.S==Avant&&R.V==0;
        ArretsEffectues=A; Retours=T; Lignes.Pop();
        CameraTest=GetWorld()->SpawnActor<ACameraActor>(); CameraTest->GetCameraComponent()->SetFieldOfView(65);
        if(auto* PC=UGameplayStatics::GetPlayerController(this,0)) PC->SetViewTarget(CameraTest);
    }
    UE_LOG(LogTemp,Display,TEXT("[tram] RESTORED: %d lines, %d trains, 7 modules, %d rail segments, %d platforms"),Lignes.Num(),Rames.Num(),NbRails,NbQuais);
}
void ACasaTram::Avancer(FRame& R,float Dt,double Libre) {
    if(R.Attente>0) {
        R.Attente=FMath::Max(0.f,R.Attente-Dt);
        if(R.Attente==0&&R.DemiTour) {
            R.DemiTour=false; const int32 Retour=Lignes[R.Ligne].Retour;
            const FVector Centre=Lignes[R.Ligne].Chemin.Point(R.S);
            if(Retour!=INDEX_NONE) R.Ligne=Retour;
            // repart là où la rame se trouve sur le chemin retour (T1 à Lissasfa : les deux bouts sont à 95 m l'un de l'autre)
            R.S=FMath::Clamp(Lignes[R.Ligne].Chemin.Projeter(Centre),DemiRame,FMath::Max(DemiRame,Lignes[R.Ligne].Chemin.Longueur()-DemiRame)); R.Prochain=0; while(R.Prochain<Lignes[R.Ligne].Arrets.Num()&&Lignes[R.Ligne].Arrets[R.Prochain]<R.S) ++R.Prochain;
            ++Retours;
        } return;
    }
    const FLigne& L=Lignes[R.Ligne]; const bool Station=R.Prochain<L.Arrets.Num();
    const double Stop=Station?L.Arrets[R.Prochain]:L.Chemin.Longueur()-DemiRame;
    const double Espace=FMath::Max(0.,FMath::Min(Stop-R.S,Libre));
    const float Frein=Libre<Stop-R.S?300.f:130.f;
    const float Cible=FMath::Min(1250.f,float(FMath::Sqrt(2*Frein*Espace)));
    R.V=FMath::FInterpConstantTo(R.V,Cible,Dt,Cible>R.V?110.f:Frein*1.5f);
    R.S+=FMath::Min(double(R.V*Dt),Espace);
    if(Stop-R.S<25&&R.V<80) {
        R.S=Stop; R.V=0; R.Attente=Station?20.f:45.f;
        if(Station) { ++R.Prochain; ++ArretsEffectues; } else R.DemiTour=true;
    }
}
void ACasaTram::Placer(const FVector& Focus) {
    TArray<int32> Proches;
    for(int32 I=0;I<Rames.Num();++I) if(FVector::DistSquared2D(Lignes[Rames[I].Ligne].Chemin.Point(Rames[I].S),Focus)<FMath::Square(65000.)) Proches.Add(I);
    Proches.Sort([&](int32 A,int32 B){return FVector::DistSquared2D(Lignes[Rames[A].Ligne].Chemin.Point(Rames[A].S),Focus)<FVector::DistSquared2D(Lignes[Rames[B].Ligne].Chemin.Point(Rames[B].S),Focus);});
    if(Proches.Num()>Vues.Num()) Proches.SetNum(Vues.Num());
    for(auto& V:Vues) if(!Proches.Contains(V.Rame)) { V.Rame=INDEX_NONE; for(auto* M:V.Modules) M->SetVisibility(false); for(auto* B:V.Boites) B->SetCollisionEnabled(ECollisionEnabled::NoCollision); }
    for(int32 I:Proches) {
        FVue* Vue=Vues.FindByPredicate([&](const FVue& V){return V.Rame==I;});
        if(!Vue) { Vue=Vues.FindByPredicate([](const FVue& V){return V.Rame==INDEX_NONE;}); if(!Vue) continue; Vue->Rame=I; }
        const FRame& R=Rames[I]; const FChemin& P=Lignes[R.Ligne].Chemin;
        for(int32 M=0;M<7;++M) {
            const FVector A=P.Point(R.S+Centres[M]-Longueurs[M]/2),B=P.Point(R.S+Centres[M]+Longueurs[M]/2);
            const FVector Position=(A+B)*.5+FVector(0,0,4.5); const FRotator Rotation=(B-A).Rotation();
            Vue->Modules[M]->SetWorldLocationAndRotation(Position,Rotation); Vue->Modules[M]->SetVisibility(true);
            Vue->Boites[M]->SetWorldLocationAndRotation(Position+FVector(0,0,165),Rotation);
            Vue->Boites[M]->SetCollisionEnabled(ECollisionEnabled::QueryAndPhysics);
        }
    }
}
void ACasaTram::Obstacles(TArray<FObstacle>& Sortie) const {
    for(const FVue& V:Vues) if(V.Rame!=INDEX_NONE) for(int32 I=0;I<V.Modules.Num();++I) {
        auto* M=V.Modules[I]; Sortie.Add({M->GetComponentLocation(),M->GetForwardVector(),Longueurs[I]/2,Rames[V.Rame].V});
    }
}
void ACasaTram::Tick(float Dt) {
    Super::Tick(Dt); if(Rames.IsEmpty()) return; Dt=FMath::Min(Dt,.1f); TempsTest+=Dt;
    APlayerController* PC=UGameplayStatics::GetPlayerController(this,0); FVector Focus=PC&&PC->GetPawn()?PC->GetPawn()->GetActorLocation():FVector::ZeroVector;
    if(bTest) Focus=Lignes[Rames[0].Ligne].Chemin.Point(Rames[0].S);
    for(int32 I=0;I<Rames.Num();++I) {
        FRame& R=Rames[I]; const FChemin& P=Lignes[R.Ligne].Chemin; double Libre=1.e12;
        for(int32 J=0;J<Rames.Num();++J) if(J!=I&&Rames[J].Ligne==R.Ligne&&Rames[J].S>R.S) Libre=FMath::Min(Libre,Rames[J].S-R.S-DemiRame*2-1500);
        {   // (2026-11-20) autres lignes sur la même voie (T1/T2 en tronc commun...) : même sens, devant, sur notre chemin
            const FVector Tete=P.Point(R.S+DemiRame),Dir=(P.Point(R.S+DemiRame+300)-Tete).GetSafeNormal2D();
            for(int32 J=0;J<Rames.Num();++J) {
                if(J==I||Rames[J].Ligne==R.Ligne) continue;
                const FChemin& PJ=Lignes[Rames[J].Ligne].Chemin; const FVector CJ=PJ.Point(Rames[J].S);
                if(FVector::DistSquared2D(CJ,Tete)>FMath::Square(25000.)) continue;
                const FVector AJ=PJ.Point(Rames[J].S-DemiRame),BJ=PJ.Point(Rames[J].S+DemiRame);
                if(FVector::DotProduct((BJ-AJ).GetSafeNormal2D(),Dir)<.5f) continue;   // sens opposé : autre voie
                for(double S=0;S<20000;S+=400) {
                    const FVector Q=P.Point(R.S+DemiRame+S);
                    if(FMath::PointDistToSegment(FVector(Q.X,Q.Y,0),FVector(AJ.X,AJ.Y,0),FVector(BJ.X,BJ.Y,0))<250.) { Libre=FMath::Min(Libre,FMath::Max(0.,S-1500)); break; }
                }
            }
        }
        if(FVector::DistSquared2D(P.Point(R.S),Focus)<FMath::Square(30000.)) {
            // Dynamic cars, pedestrians and other trams; track furniture/static city excluded.
            FCollisionQueryParams Q; Q.AddIgnoredActor(this);
            FCollisionObjectQueryParams Types; Types.AddObjectTypesToQuery(ECC_Pawn); Types.AddObjectTypesToQuery(ECC_PhysicsBody); Types.AddObjectTypesToQuery(ECC_WorldDynamic);
            for(double S=0;S<=FMath::Max(4000.,R.V*R.V/600.+500.);S+=400) {
                const FVector Centre=P.Point(R.S+DemiRame+S)+FVector(0,0,140);
                if(GetWorld()->OverlapAnyTestByObjectType(Centre,FQuat::Identity,Types,FCollisionShape::MakeSphere(145),Q)) { Libre=FMath::Min(Libre,FMath::Max(0.,S-300)); break; }
            }
        }
        const double Avant=R.S; Avancer(R,Dt,Libre); if(I==0&&R.S>=Avant) DistanceTest+=R.S-Avant;
        VitesseMax=FMath::Max(VitesseMax,R.V);
    }
    Placer(Focus);
    if(bTest) Tester();
}
void ACasaTram::Tester() {
    const FRame& R=Rames[0]; const FChemin& P=Lignes[R.Ligne].Chemin; const FVector C=P.Point(R.S),Dir=(P.Point(R.S+200)-C).GetSafeNormal2D(),N(-Dir.Y,Dir.X,0);
    const FVector Vue=C-Dir*3300+N*3200+FVector(0,0,1700);
    CameraTest->SetActorLocationAndRotation(Vue,(C+FVector(0,0,120)-Vue).Rotation());
    if(auto* PC=UGameplayStatics::GetPlayerController(this,0)) PC->SetViewTarget(CameraTest);
    const float Seuils[]={8,30,65};
    if(Captures<3&&TempsTest>Seuils[Captures]) {
        bCollisionTest=true;
        const FVue* V=Vues.FindByPredicate([](const FVue& E){return E.Rame==0;});
        if(!V) bCollisionTest=false;
        else for(auto* B:V->Boites) {
            FHitResult Hit; const FVector Centre=B->GetComponentLocation(),Cote=B->GetRightVector()*500;
            bCollisionTest=bCollisionTest&&B->GetCollisionEnabled()==ECollisionEnabled::QueryAndPhysics&&B->GetCollisionResponseToChannel(ECC_Pawn)==ECR_Block&&B->LineTraceComponent(Hit,Centre+Cote,Centre-Cote,FCollisionQueryParams());
        }
        FScreenshotRequest::RequestScreenshot(SortieTest/FString::Printf(TEXT("tram_%d.png"),++Captures),false,false);
    }
    if(TempsTest>70&&!bTestEcrit) {
        bTestEcrit=true;
        const FString Json=FString::Printf(TEXT("{\"lignes_sens\":%d,\"rames\":%d,\"modules_par_rame\":7,\"rails\":%d,\"quais\":%d,\"distance_rame_0_m\":%.2f,\"vitesse_max_kmh\":%.2f,\"arrets_observes\":%d,\"retours_observes\":%d,\"test_arrets_et_retournement\":%s}"),Lignes.Num(),Rames.Num(),NbRails,NbQuais,DistanceTest/100,VitesseMax*.036,ArretsEffectues,Retours,bAutoTest?TEXT("true"):TEXT("false"));
        FString Rapport=Json.LeftChop(1)+FString::Printf(TEXT(",\"test_freinage_obstacle\":%s,\"collisions_7_modules\":%s}"),bFreinTest?TEXT("true"):TEXT("false"),bCollisionTest?TEXT("true"):TEXT("false"));
        FFileHelper::SaveStringToFile(Rapport,*(SortieTest/TEXT("validation.json"))); UE_LOG(LogTemp,Display,TEXT("[tram] TEST %s"),*Rapport);
        if(auto* PC=UGameplayStatics::GetPlayerController(this,0)) PC->ConsoleCommand(TEXT("quit"));
    }
}
void ACasaTram::EndPlay(const EEndPlayReason::Type Raison) {
    SetActorTickEnabled(false);
    for(auto& C:Composants) if(IsValid(C)) C->DestroyComponent();
    Composants.Reset(); Vues.Reset(); Rames.Reset(); Lignes.Reset(); Modeles.Reset();
    Super::EndPlay(Raison);
}
