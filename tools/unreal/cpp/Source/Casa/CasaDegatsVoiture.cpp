#include "CasaDegatsVoiture.h"
#include "CasaVoiture.h"
#include "Components/PoseableMeshComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/SkeletalMesh.h"
#include "Engine/StaticMesh.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Materials/MaterialInterface.h"
#include "PhysicsEngine/BodyInstance.h"
#include "ChaosWheeledVehicleMovementComponent.h"
#include "Engine/World.h"
#include "NiagaraFunctionLibrary.h"
#include "NiagaraSystem.h"
#if WITH_EDITOR
#include "Animation/Skeleton.h"
#include "AssetRegistry/AssetRegistryModule.h"
#include "Misc/PackageName.h"
#include "UObject/Package.h"
#endif

bool UCasaDegatsVoiture::PreparerSquelette(USkeletalMesh* Maillage,const FString& Chemin)
{
#if WITH_EDITOR
    if(!Maillage || !Chemin.StartsWith(TEXT("/Game/Casa/Destruction/")))return false;
    if(Maillage->GetSkeleton())return true;
    UPackage* Package=CreatePackage(*Chemin);
    USkeleton* S=NewObject<USkeleton>(Package,*FPackageName::GetLongPackageAssetName(Chemin),RF_Public|RF_Standalone);
    if(!S->MergeAllBonesToBoneTree(Maillage,false))return false;
    Maillage->SetSkeleton(S);FAssetRegistryModule::AssetCreated(S);S->MarkPackageDirty();Maillage->MarkPackageDirty();return true;
#else
    return false;
#endif
}

UCasaDegatsVoiture::UCasaDegatsVoiture()
{
    PrimaryComponentTick.bCanEverTick=true;
    PrimaryComponentTick.TickGroup=TG_PostPhysics;
}

void UCasaDegatsVoiture::BeginPlay()
{
    Super::BeginPlay();
    ACasaVoiture* V=Cast<ACasaVoiture>(GetOwner());if(!V)return;
    const FString Base=TEXT("/Game/Casa/Destruction/")+V->Fiche.Nom+TEXT("/");
    const FString Nom=TEXT("SK_")+V->Fiche.Nom+TEXT("_deformable");
    USkeletalMesh* SK=LoadObject<USkeletalMesh>(nullptr,*(Base+Nom+TEXT(".")+Nom));
    if(!SK || !SK->GetSkeleton()){UE_LOG(LogTemp,Warning,TEXT("[degats] rig absent ou incomplet %s : carrosserie originale conservee"),*V->Fiche.Nom);return;}
    Visuel=NewObject<UPoseableMeshComponent>(V,TEXT("CarrosserieDeformable"));
    Visuel->SetupAttachment(V->GetMesh());Visuel->SetSkinnedAssetAndUpdate(SK,true);Visuel->SetCollisionEnabled(ECollisionEnabled::NoCollision);
    Visuel->RegisterComponent();V->AddInstanceComponent(Visuel);
    Visuel->SetBoundsScale(1.3f);
    const FString PorteNom=TEXT("SM_")+V->Fiche.Nom+TEXT("_porte");
    if(UStaticMesh* PorteAdaptee=LoadObject<UStaticMesh>(nullptr,*(Base+PorteNom+TEXT(".")+PorteNom)))V->Porte->SetStaticMesh(PorteAdaptee);
    for(int32 X=0;X<4;++X)for(int32 Y=0;Y<3;++Y)for(int32 Z=0;Z<2;++Z)
    {
        FName N(*FString::Printf(TEXT("dent_%d_%d_%d"),X,Y,Z));
        if(Visuel->GetBoneIndex(N)==INDEX_NONE)continue;
        Os.Add(N);
        const FReferenceSkeleton& Ref=SK->GetRefSkeleton();int32 Index=Ref.FindBoneIndex(N);FTransform Pose=Ref.GetRefBonePose()[Index];
        while((Index=Ref.GetParentIndex(Index))!=INDEX_NONE)Pose=Pose*Ref.GetRefBonePose()[Index];
        Repos.Add(Pose.GetLocation());Cibles.Add(FVector::ZeroVector);Actuels.Add(FVector::ZeroVector);
    }
    if(Os.Num()!=24){UE_LOG(LogTemp,Error,TEXT("[degats] rig incomplet %s : %d os"),*V->Fiche.Nom,Os.Num());Visuel->SetVisibility(false);return;}
    for(const TCHAR* Genre:{TEXT("avant"),TEXT("arriere"),TEXT("capot")})
    {
        const FString N=TEXT("SM_")+V->Fiche.Nom+TEXT("_")+Genre;
        UStaticMesh* SM=LoadObject<UStaticMesh>(nullptr,*(Base+N+TEXT(".")+N));if(!SM)continue;
        UStaticMeshComponent* C=NewObject<UStaticMeshComponent>(V);C->SetMobility(EComponentMobility::Movable);C->SetupAttachment(V->GetMesh());C->SetStaticMesh(SM);
        C->SetCollisionEnabled(ECollisionEnabled::NoCollision);C->RegisterComponent();V->AddInstanceComponent(C);
        Panneaux.Add(C);CentresPanneaux.Add(SM->GetBounds().Origin);UsurePanneaux.Add(0);Detaches.Add(false);
    }
    UMaterialInterface* Verre=LoadObject<UMaterialInterface>(nullptr,TEXT("/Game/Casa/Destruction/M_VerreDegats.M_VerreDegats"));
    for(int32 I=0;I<SK->GetMaterials().Num();++I)
    {
        const FString N=SK->GetMaterials()[I].MaterialSlotName.ToString();int32 Zone=INDEX_NONE;
        // The prepared glTF uses Blender Y: its negative-Y slot becomes positive Y in Unreal.
        if(N.Contains(TEXT("CasaGlass_front")))Zone=0;else if(N.Contains(TEXT("CasaGlass_rear")))Zone=1;else if(N.Contains(TEXT("CasaGlass_left")))Zone=3;else if(N.Contains(TEXT("CasaGlass_right")))Zone=2;
        if(Zone!=INDEX_NONE && Verre){UMaterialInstanceDynamic* D=UMaterialInstanceDynamic::Create(Verre,V);Visuel->SetMaterial(I,D);Verres.Add(D);ZonesVerre.Add(Zone);}
    }
    if(Verre && V->Porte)for(int32 I=0;I<V->Porte->GetNumMaterials();++I)
    {
        UMaterialInterface* M=V->Porte->GetMaterial(I);if(!M || !M->GetName().Contains(TEXT("Glass")))continue;
        UMaterialInstanceDynamic* D=UMaterialInstanceDynamic::Create(Verre,V);V->Porte->SetMaterial(I,D);Verres.Add(D);ZonesVerre.Add(2);
    }
    bPret=true;V->GetMesh()->SetVisibility(false,false);V->GetMesh()->SetCastShadow(false);V->GetMesh()->SetNotifyRigidBodyCollision(true);
    V->GetMesh()->OnComponentHit.AddDynamic(this,&UCasaDegatsVoiture::Choc);
    Peindre(V->Couleur.A>=0?V->Couleur:(V->Fiche.Couleurs.Num()?V->Fiche.Couleurs[0]:FLinearColor(.42f,.43f,.45f)));
    UStaticMesh* Cube=LoadObject<UStaticMesh>(nullptr,TEXT("/Engine/BasicShapes/Cube.Cube"));
    UMaterialInterface* Structure=LoadObject<UMaterialInterface>(nullptr,TEXT("/Game/Casa/Destruction/M_Mecanique.M_Mecanique"));
    if(Cube && Structure)
    {
        auto Barre=[&](const FVector& Position,const FVector& Taille)
        {
            auto C=NewObject<UStaticMeshComponent>(V);C->SetupAttachment(V->GetMesh());C->SetStaticMesh(Cube);C->SetMaterial(0,Structure);C->SetCollisionEnabled(ECollisionEnabled::NoCollision);C->SetRelativeLocation(Position);C->SetRelativeScale3D(Taille/100.f);C->RegisterComponent();V->AddInstanceComponent(C);
        };
        const auto& F=V->Fiche;const float Avant=(F.RouesPos[0].X+F.RouesPos[1].X)*.5f;
        for(float S:{-1.f,1.f})Barre(FVector(F.Cx*100,F.W*33*S,F.SolCm()+24),FVector(F.L*160,10,10));
        Barre(FVector(Avant,0,F.SolCm()+30),FVector(12,F.W*130,12));
        Barre(FVector(Avant+20,0,F.SolCm()+F.Toit*36),FVector(10,F.W*110,F.Toit*20));
    }
    UE_LOG(LogTemp,Display,TEXT("[degats] pret=%s os=%d panneaux=%d vitres=%d repos0=%s reposFin=%s pose0=%s"),*V->Fiche.Nom,Os.Num(),Panneaux.Num(),Verres.Num(),*Repos[0].ToString(),*Repos.Last().ToString(),*Visuel->GetBoneLocationByName(Os[0],EBoneSpaces::ComponentSpace).ToString());
}

void UCasaDegatsVoiture::Peindre(const FLinearColor& Couleur)
{
    if(const auto V=Cast<ACasaVoiture>(GetOwner()))if(V->Fiche.Nom==TEXT("grand_taxi"))return;
    CasaPeindre(Visuel,Couleur);for(auto P:Panneaux)CasaPeindre(P,Couleur);
}

float UCasaDegatsVoiture::DeformationMax() const
{
    float Max=0;for(const FVector& D:Actuels)Max=FMath::Max(Max,float(D.Size()));return Max;
}

void UCasaDegatsVoiture::Choc(UPrimitiveComponent*,AActor* Autre,UPrimitiveComponent*,FVector Impulsion,const FHitResult& Hit)
{
    ACasaVoiture* V=Cast<ACasaVoiture>(GetOwner());if(!bPret || !V || Autre==V || FMath::Abs(Hit.ImpactNormal.Z)>.65f)return;
    const double Temps=GetWorld()->GetTimeSeconds();if(Temps-DernierChoc<.18)return;
    const FVector Variation=VitesseAvant-V->GetMesh()->GetPhysicsLinearVelocity();
    const float DeltaV=FMath::Max(float(Impulsion.Size()/FMath::Max(500.f,V->Fiche.Masse)),float(FMath::Abs(FVector::DotProduct(Variation,Hit.ImpactNormal))))*.01f;
    if(DeltaV<2.5f)return;DernierChoc=Temps;AppliquerImpact(Hit.ImpactPoint,Hit.ImpactNormal,DeltaV,true);
}

void UCasaDegatsVoiture::AppliquerImpact(const FVector& Position,const FVector& Normale,float DeltaVMetres,bool bCollisionReelle)
{
    ACasaVoiture* V=Cast<ACasaVoiture>(GetOwner());if(!bPret || !V || !FMath::IsFinite(DeltaVMetres) || DeltaVMetres<2.5f)return;
    const float Force=FMath::Clamp((DeltaVMetres-2.5f)/18.f,0.f,1.5f);
    const FTransform T=V->GetMesh()->GetComponentTransform();const FVector P=T.InverseTransformPosition(Position);
    FVector Direction=T.InverseTransformVectorNoScale(Normale).GetSafeNormal();if(Direction.IsNearlyZero())return;
    const float Rayon=80.f+Force*25.f;
    for(int32 I=0;I<Os.Num();++I)
    {
        const float Poids=FMath::Exp(-FVector::DistSquared(Repos[I],P)/(2.f*Rayon*Rayon));
        const int32 Station=I/6;const bool Haut=(I%2)==1;
        const float Rigidite=(Station==1 || Station==2)?(Haut?.25f:.5f):(Haut?.55f:1.f);
        Cibles[I]=(Cibles[I]+Direction*(Force*18.f*Poids*Rigidite)).GetClampedToMaxSize(28.f*Rigidite);
    }
    const bool Avant=P.X>V->Fiche.Cx*100.f+V->Fiche.L*25.f;
    Integrite=FMath::Max(0.f,Integrite-Force*(Avant?.32f:.1f));
    // (2026-11-30, Sleeping Dogs V7) Extinction individuelle des phares avant (0=gauche, 1=droite) sur choc frontal
    if(Avant)
    {
        const float SeuilCentre=V->Fiche.W*25.f;
        const bool ToucheG=P.Y<=SeuilCentre;
        const bool ToucheD=P.Y>=-SeuilCentre;
        for(int32 k=0;k<2;++k)
        {
            if((k==0 && !ToucheG) || (k==1 && !ToucheD) || bPhareCasse[k])continue;
            UsurePhare[k]=FMath::Clamp(UsurePhare[k]+Force*.85f,0.f,1.f);
            if(UsurePhare[k]>.42f)
            {
                bPhareCasse[k]=true;
                CreerEclats(Position,Normale);
                UE_LOG(LogTemp,Display,TEXT("[degats] phare %s casse modele=%s dv=%.2f"),k==0?TEXT("gauche"):TEXT("droit"),*V->Fiche.Nom,DeltaVMetres);
            }
        }
    }
    const int32 Zone=FMath::Abs(P.Y)>V->Fiche.W*65.f?(P.Y<0?2:3):(P.X>V->Fiche.Cx*100.f?0:1);
    UsureVerre[Zone]=FMath::Clamp(UsureVerre[Zone]+Force*.7f,0.f,1.f);
    if(UsureVerre[Zone]>.58f && !bVerreBrise[Zone]){bVerreBrise[Zone]=true;++VitresBrisees;CreerEclats(Position,Normale);}
    for(int32 I=0;I<Verres.Num();++I)
    {
        const int32 Z=ZonesVerre[I];Verres[I]->SetScalarParameterValue(TEXT("Fissures"),UsureVerre[Z]);Verres[I]->SetScalarParameterValue(TEXT("Visible"),bVerreBrise[Z]?0.f:1.f);
    }
    for(int32 I=0;I<Panneaux.Num();++I)
    {
        if(Detaches[I])continue;
        const float Distance=FVector::Dist(CentresPanneaux[I],P);
        const float Proche=Distance<200.f?FMath::Exp(-Distance*Distance/(2.f*110.f*110.f)):0.f;
        UsurePanneaux[I]+=Force*Proche;
        const FRotator Rotation(FMath::Min(UsurePanneaux[I]*10.f,20.f),0,0);
        // Prepared vertices use car coordinates: rotate around the panel centre,
        // rather than swinging a bumper around the origin of the whole car.
        Panneaux[I]->SetRelativeLocation(CentresPanneaux[I]-Rotation.RotateVector(CentresPanneaux[I])+Direction*FMath::Min(UsurePanneaux[I]*13.f,22.f));
        Panneaux[I]->SetRelativeRotation(Rotation);
        if(UsurePanneaux[I]>.95f)
        {
            auto C=Panneaux[I];const FVector Vitesse=V->GetMesh()->GetPhysicsLinearVelocityAtPoint(C->Bounds.Origin);
            C->DetachFromComponent(FDetachmentTransformRules::KeepWorldTransform);C->SetCollisionProfileName(TEXT("PhysicsActor"));C->SetCollisionResponseToChannel(ECC_Vehicle,ECR_Ignore);C->SetCollisionResponseToChannel(ECC_Pawn,ECR_Ignore);
            C->SetSimulatePhysics(true);C->SetMassOverrideInKg(NAME_None,12.f,true);C->SetPhysicsLinearVelocity(Vitesse+Normale*100.f);C->SetPhysicsAngularVelocityInDegrees(FVector(0,90,60));
            Detaches[I]=true;if(C->IsSimulatingPhysics())++PiecesDetachees;else UE_LOG(LogTemp,Error,TEXT("[degats] panneau sans physique %s"),*GetNameSafe(C->GetStaticMesh()));
        }
    }
    if(bCollisionReelle)++Collisions;
    UE_LOG(LogTemp,Display,TEXT("[degats] impact modele=%s reel=%d dv=%.2f sante=%.3f vitres=%d pieces=%d point=%s"),*V->Fiche.Nom,bCollisionReelle,DeltaVMetres,Integrite,VitresBrisees,PiecesDetachees,*P.ToString());
}

void UCasaDegatsVoiture::CreerEclats(const FVector& Position,const FVector& Normale)
{
    // (2026-11-28) Utilise le systeme GPU Niagara NS_Squib_Glass precharge en async (zero FlushAsyncLoading au choc)
    if (UNiagaraSystem* NS = FindObject<UNiagaraSystem>(nullptr, TEXT("/Game/Effect/Niagara/Squibs/NS_Squib_Glass.NS_Squib_Glass")))
    {
        UNiagaraFunctionLibrary::SpawnSystemAtLocation(GetWorld(), NS, Position + Normale * 10.f, Normale.Rotation(), FVector(1.2f), true, true);
        return;
    }
    UStaticMesh* SM=LoadObject<UStaticMesh>(nullptr,TEXT("/Game/Casa/Destruction/SM_EclatVerre.SM_EclatVerre"));if(!SM)return;
    UMaterialInterface* Mat=LoadObject<UMaterialInterface>(nullptr,TEXT("/Game/Casa/Destruction/M_EclatVerre.M_EclatVerre"));
    FActorSpawnParameters SP;SP.SpawnCollisionHandlingOverride=ESpawnActorCollisionHandlingMethod::AlwaysSpawn;SP.Owner=GetOwner();
    for(int32 I=0;I<12;++I)
    {
        AActor* A=GetWorld()->SpawnActor<AActor>(AActor::StaticClass(),Position+Normale*8.f,FRotator::ZeroRotator,SP);if(!A)continue;
        auto C=NewObject<UStaticMeshComponent>(A);A->SetRootComponent(C);A->AddInstanceComponent(C);C->SetMobility(EComponentMobility::Movable);C->SetStaticMesh(SM);if(Mat)C->SetMaterial(0,Mat);
        C->SetCollisionProfileName(TEXT("PhysicsActor"));C->SetCollisionResponseToChannel(ECC_Vehicle,ECR_Ignore);C->SetCollisionResponseToChannel(ECC_Pawn,ECR_Ignore);C->RegisterComponent();
        C->SetWorldLocation(Position+Normale*8.f);C->SetWorldScale3D(FVector(FMath::FRandRange(.5f,1.4f)));C->SetSimulatePhysics(true);C->SetMassOverrideInKg(NAME_None,.02f,true);
        C->SetPhysicsLinearVelocity(GetOwner()->GetVelocity()+Normale*FMath::FRandRange(80.f,260.f)+FMath::VRand()*120.f);C->SetPhysicsAngularVelocityInDegrees(FMath::VRand()*400.f);
        A->SetLifeSpan(7.f);Debris.Add(A);
    }
}

void UCasaDegatsVoiture::TickComponent(float Dt,ELevelTick Type,FActorComponentTickFunction* Fonction)
{
    Super::TickComponent(Dt,Type,Fonction);if(!bPret)return;
    for(int32 I=0;I<Os.Num();++I){if(Actuels[I].Equals(Cibles[I],.003f))continue;Actuels[I]=FMath::VInterpTo(Actuels[I],Cibles[I],Dt,14.f);Visuel->SetBoneLocationByName(Os[I],Repos[I]+Actuels[I],EBoneSpaces::ComponentSpace);}
    if(auto V=Cast<ACasaVoiture>(GetOwner()))
    {
        FVector D=FVector::ZeroVector;float Total=0;
        for(int32 I=0;I<Os.Num();++I){const float W=1.f/FMath::Max(float(FVector::DistSquared(Repos[I],V->Fiche.Charniere)),100.f);D+=Actuels[I]*W;Total+=W;}
        if(Total>0)V->Porte->SetRelativeLocation(V->Fiche.Charniere+D/Total);
    }
    VitesseAvant=GetOwner()->GetVelocity();
}

void UCasaDegatsVoiture::EndPlay(const EEndPlayReason::Type Raison)
{
    for(auto A:Debris)if(IsValid(A))A->Destroy();Debris.Empty();
    if(auto V=Cast<ACasaVoiture>(GetOwner()))V->GetMesh()->OnComponentHit.RemoveDynamic(this,&UCasaDegatsVoiture::Choc);
    Super::EndPlay(Raison);
}
