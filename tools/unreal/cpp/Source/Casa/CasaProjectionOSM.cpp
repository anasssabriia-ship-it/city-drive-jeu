#include "CasaProjectionOSM.h"
#include "Components/LineBatchComponent.h"
#include "Camera/CameraActor.h"
#include "Camera/CameraComponent.h"
#include "GameFramework/PlayerController.h"
#include "GameFramework/Pawn.h"
#include "Kismet/GameplayStatics.h"
#include "Misc/CommandLine.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
#include "Serialization/JsonReader.h"
#include "Serialization/JsonSerializer.h"
#include "Engine/Engine.h"
#include "GameFramework/PlayerInput.h"
#include "InputKeyEventArgs.h"
#include "HAL/IConsoleManager.h"
#include "Debug/DebugDrawService.h"
#include "Engine/Canvas.h"
#include "Engine/LocalPlayer.h"
#include "Engine/GameViewportClient.h"
#include "SceneView.h"
#include "CanvasItem.h"
#include "Components/WorldPartitionStreamingSourceComponent.h"
#include "UnrealClient.h"

ACasaProjectionOSM::ACasaProjectionOSM()
{
    PrimaryActorTick.bCanEverTick=true;
    Traces=CreateDefaultSubobject<ULineBatchComponent>(TEXT("OpenStreetMap"));
    RootComponent=Traces;
    Traces->SetCollisionEnabled(ECollisionEnabled::NoCollision);
    Traces->SetVisibility(false);
    Traces->SetHiddenInGame(false);
    Traces->bCalculateAccurateBounds=false;
    Traces->bUseEditorCompositing=false;
    Traces->SetComponentTickEnabled(false);
    ChargementCarte=CreateDefaultSubobject<UWorldPartitionStreamingSourceComponent>(TEXT("ChargementCarte"));
    ChargementCarte->DisableStreamingSource();
    FStreamingSourceShape Sphere; Sphere.bUseGridLoadingRange=false; Sphere.Radius=180000;
    ChargementCarte->Shapes.Add(Sphere);
}
void ACasaProjectionOSM::BeginPlay()
{
    Super::BeginPlay();
    Villas=FParse::Param(FCommandLine::Get(),TEXT("CasaVillasOSM"));
    if(FParse::Param(FCommandLine::Get(),TEXT("CasaOSM")) || Villas) BasculerProjection();
    if(FParse::Param(FCommandLine::Get(),TEXT("CasaCarteOSM"))) BasculerCarte();
}
void ACasaProjectionOSM::BasculerProjection()
{
    if(!Charge)
    {
        FString Texte;
        TSharedPtr<FJsonObject> Json;
        const FString Chemin=FPaths::ProjectDir()/(Villas?TEXT("Donnees/projection_villas_osm.json"):TEXT("Donnees/projection_osm.json"));
        if(!FFileHelper::LoadFileToString(Texte,*Chemin) ||
           !FJsonSerializer::Deserialize(TJsonReaderFactory<>::Create(Texte),Json) || !Json.IsValid())
        {
            UE_LOG(LogTemp,Warning,TEXT("CasaOSM: projection_osm.json absent ou invalide"));
            if(GEngine) GEngine->AddOnScreenDebugMessage(809,-1,FColor::Red,TEXT("OSM : donnees indisponibles"));
            return;
        }
        const TArray<TSharedPtr<FJsonValue>>* Ways=nullptr;
        if(!Json->TryGetArrayField(TEXT("ways"),Ways)) return;
        TArray<FBatchedLine> Lignes;
        for(const auto& W:*Ways)
        {
            const TSharedPtr<FJsonObject> Way=W->AsObject();
            if(!Way.IsValid()) continue;
            FString Type; Way->TryGetStringField(TEXT("type"),Type);
            const bool Pied=Type==TEXT("footway") || Type==TEXT("path") || Type==TEXT("pedestrian") || Type==TEXT("steps");
            const bool Grand=Type==TEXT("primary") || Type==TEXT("secondary") || Type==TEXT("trunk") || Type==TEXT("motorway");
            const bool Incertain=Type==TEXT("batiment_a_verifier");
            const FLinearColor Couleur=Type==TEXT("maison_individuelle_declaree")?FLinearColor(.05f,1.f,.3f):Type==TEXT("villa_probable")?FLinearColor(.1f,.65f,1.f):Incertain?FLinearColor(1.f,.5f,.05f):Type==TEXT("coastline") ? FLinearColor(.2f,.4f,1.f) : Type==TEXT("cycleway") ? FLinearColor(.1f,1.f,.3f) : Pied ? FLinearColor(1.f,.5f,.12f) : Grand ? FLinearColor(1.f,.15f,.35f) : FLinearColor(.08f,.85f,1.f);
            const TArray<TSharedPtr<FJsonValue>>* Centre=nullptr; FString Id;
            if(Villas && Way->TryGetStringField(TEXT("label"),Id) && Way->TryGetArrayField(TEXT("center"),Centre) && Centre->Num()==2)
                Marques.Add({FVector((*Centre)[0]->AsNumber()*100,(*Centre)[1]->AsNumber()*100,80),Id,Incertain,Couleur});
            const TArray<TSharedPtr<FJsonValue>>* Points=nullptr;
            if(!Way->TryGetArrayField(TEXT("points"),Points)) continue;
            for(int32 I=1;I<Points->Num();++I)
            {
                const auto& A=(*Points)[I-1]->AsArray(); const auto& B=(*Points)[I]->AsArray();
                if(A.Num()!=2 || B.Num()!=2) continue;
                // Coordinates already projected with tools/geo.py: east / south, metres.
                Lignes.Emplace(FVector(A[0]->AsNumber()*100,A[1]->AsNumber()*100,80),FVector(B[0]->AsNumber()*100,B[1]->AsNumber()*100,80),Couleur,-1.f,Villas?2.f:Grand?2.f:1.f,SDPG_Foreground,Incertain?1:0);
            }
        }
        for(const FBatchedLine& L:Lignes)
        {
            const FVector M=(L.Start+L.End)*.5;
            Cellules.FindOrAdd(FIntPoint(FMath::FloorToInt(M.X/100000.),FMath::FloorToInt(M.Y/100000.))).Add(L);
        }
        Charge=true;
        UE_LOG(LogTemp,Display,TEXT("CasaOSM: %d routes, %d segments UTM29N charges"),Ways->Num(),Lignes.Num());
    }
    Visible=!Visible; Traces->SetVisibility(Visible);
    DerniereVue=FVector(1.e20);
    UE_LOG(LogTemp,Display,TEXT("CasaOSM: projection %s"),Visible?TEXT("active"):TEXT("masquee"));
}
void ACasaProjectionOSM::BasculerCarte()
{
    APlayerController* PC=UGameplayStatics::GetPlayerController(this,0); if(!PC) return;
    if(!Carte)
    {
        if(!Visible) BasculerProjection();
        VueAvant=PC->GetViewTarget();
        const bool NouvelleCamera=!Camera;
        if(!Camera) Camera=GetWorld()->SpawnActor<ACameraActor>();
        FVector P=PC->GetPawn()?PC->GetPawn()->GetActorLocation():FVector::ZeroVector;
        FString Centre;
        if(NouvelleCamera && FParse::Value(FCommandLine::Get(),TEXT("CasaOSMCentre="),Centre,false))
        {
            TArray<FString> XY;Centre.ParseIntoArray(XY,TEXT(","));double X,Y;
            if(XY.Num()==2 && LexTryParseString(X,*XY[0]) && LexTryParseString(Y,*XY[1]) && FMath::IsFinite(X) && FMath::IsFinite(Y)) P=FVector(X*100,Y*100,0);
        }
        Camera->SetActorLocation(FVector(P.X,P.Y,Hauteur)); Camera->SetActorRotation(FRotator(-90,-90,0));
        SetActorLocation(FVector(P.X,P.Y,0)); ChargementCarte->EnableStreamingSource();
        Camera->GetCameraComponent()->SetFieldOfView(65);
        PC->SetIgnoreMoveInput(true); PC->SetIgnoreLookInput(true);
        if(IConsoleVariable* Fog=IConsoleManager::Get().FindConsoleVariable(TEXT("r.Fog"))){BrouillardAvant=Fog->GetInt();Fog->SetWithCurrentPriority(0);}
        if(IConsoleVariable* C=IConsoleManager::Get().FindConsoleVariable(TEXT("r.SkyAtmosphere"))){AtmosphereAvant=C->GetInt();C->SetWithCurrentPriority(0);}
        if(IConsoleVariable* C=IConsoleManager::Get().FindConsoleVariable(TEXT("r.VolumetricFog"))){VolumeAvant=C->GetInt();C->SetWithCurrentPriority(0);}
        PC->SetViewTarget(Camera); Carte=true;
    }
    else
    {
        PC->SetViewTarget(VueAvant?VueAvant.Get():PC->GetPawn());
        PC->SetIgnoreMoveInput(false); PC->SetIgnoreLookInput(false); Carte=false;
        ChargementCarte->DisableStreamingSource();
        if(IConsoleVariable* Fog=IConsoleManager::Get().FindConsoleVariable(TEXT("r.Fog"))) Fog->SetWithCurrentPriority(BrouillardAvant);
        if(IConsoleVariable* C=IConsoleManager::Get().FindConsoleVariable(TEXT("r.SkyAtmosphere"))) C->SetWithCurrentPriority(AtmosphereAvant);
        if(IConsoleVariable* C=IConsoleManager::Get().FindConsoleVariable(TEXT("r.VolumetricFog"))) C->SetWithCurrentPriority(VolumeAvant);
    }
}
void ACasaProjectionOSM::Tick(float Dt)
{
    Super::Tick(Dt);
    APlayerController* PC=UGameplayStatics::GetPlayerController(this,0); if(!PC) return;
    if(PC->WasInputKeyJustPressed(EKeys::F5))
    {
        Villas=!Villas;Charge=false;Visible=false;Cellules.Empty();LignesVisibles.Empty();Marques.Empty();BasculerProjection();
    }
    if(PC->WasInputKeyJustPressed(EKeys::F6)) Identifiants=!Identifiants;
    if(PC->WasInputKeyJustPressed(EKeys::F7)) Candidats=!Candidats;
    if(PC->WasInputKeyJustPressed(EKeys::F8)) BasculerProjection();
    if(PC->WasInputKeyJustPressed(EKeys::F9)) BasculerCarte();
    if(Visible && (Attente-=Dt)<=0)
    {
        Attente=.5f; FVector Vue; FRotator Rotation; PC->GetPlayerViewPoint(Vue,Rotation);
        const float Rayon=FMath::Clamp(FMath::Abs(Vue.Z)*1.3f,120000.f,3000000.f);
        if(FVector::DistSquared2D(Vue,DerniereVue)>FMath::Square(15000.f) || FMath::Abs(Rayon-DernierRayon)>10000.f)
        {
            TArray<FBatchedLine> Lignes;
            for(const auto& Cell:Cellules)
            {
                const FVector Centre((Cell.Key.X+.5)*100000.,(Cell.Key.Y+.5)*100000.,Vue.Z);
                if(FVector::DistSquared2D(Vue,Centre)<FMath::Square(Rayon+75000.f)) Lignes.Append(Cell.Value);
            }
            LignesVisibles=MoveTemp(Lignes); DerniereVue=Vue; DernierRayon=Rayon;
            UE_LOG(LogTemp,Display,TEXT("CasaOSM: %d segments dans la vue"),LignesVisibles.Num());
        }
    }
    if(Carte && Camera)
    {
        FVector P=Camera->GetActorLocation(); const float V=Hauteur*Dt*.5f;
        P.Y-=(PC->IsInputKeyDown(EKeys::Up)?V:0)-(PC->IsInputKeyDown(EKeys::Down)?V:0);
        P.X+=(PC->IsInputKeyDown(EKeys::Right)?V:0)-(PC->IsInputKeyDown(EKeys::Left)?V:0);
        const float Zoom=PC->GetInputAnalogKeyState(EKeys::MouseWheelAxis)+(PC->IsInputKeyDown(EKeys::PageUp)?Dt*2:0)-(PC->IsInputKeyDown(EKeys::PageDown)?Dt*2:0);
        Hauteur=FMath::Clamp(Hauteur*FMath::Exp(-Zoom*.3f),15000.f,90000.f); P.Z=Hauteur; Camera->SetActorLocation(P);
        SetActorLocation(FVector(P.X,P.Y,0));
        ChargementCarte->Shapes[0].Radius=FMath::Clamp(Hauteur*.95f,100000.f,450000.f);
    }
    if(Visible && GEngine)
        GEngine->AddOnScreenDebugMessage(808,0.f,FColor::White,TEXT("OSM | F8 : traces | F9 : carte | Fleches : deplacer | Molette/Page haut-bas : zoom | (c) OpenStreetMap contributors - openstreetmap.org/copyright"));
    // Opt-in packaged integration test: actual keyboard events, map entry/exit and movement locks.
    if(FParse::Param(FCommandLine::Get(),TEXT("CasaTestVillas")))
    {
        TempsTest+=Dt;
        const FKey Touches[]={EKeys::F5,EKeys::F5,EKeys::F7,EKeys::F7,EKeys::F6,EKeys::F6,EKeys::F8,EKeys::F8,EKeys::F9,EKeys::F9};
        if(EtapeTest<20 && TempsTest>=8.f+(EtapeTest/2)*1.5f+(EtapeTest%2)*.3f && PC->PlayerInput)
        {
            const bool Presse=EtapeTest%2==0;
            PC->PlayerInput->InputKey(FInputKeyEventArgs::CreateSimulated(Touches[EtapeTest/2],Presse?IE_Pressed:IE_Released,Presse?1.f:0.f));++EtapeTest;
        }
        if(EtapeTest==20 && TempsTest>24)
        {
            const bool Ok=Villas && Charge && Visible && !Carte && !Candidats && Identifiants && Marques.Num()>0 && !ChargementCarte->IsStreamingSourceEnabled() && !PC->IsMoveInputIgnored() && !PC->IsLookInputIgnored();
            UE_LOG(LogTemp,Display,TEXT("CasaVillas TEST: %s (F5/F6/F7/F8/F9, %d identifiants)"),Ok?TEXT("PASS"):TEXT("FAIL"),Marques.Num());++EtapeTest;
        }
    }
    else if(FParse::Param(FCommandLine::Get(),TEXT("CasaTestOSM")))
    {
        TempsTest+=Dt;
        const float Instants[]={8,8.3f,10,10.3f,12,12.3f,14,14.3f};
        if(EtapeTest<8 && TempsTest>=Instants[EtapeTest] && PC->PlayerInput)
        {
            const FKey Touche=EtapeTest<4?EKeys::F8:EKeys::F9; const bool Presse=EtapeTest%2==0;
            PC->PlayerInput->InputKey(FInputKeyEventArgs::CreateSimulated(Touche,Presse?IE_Pressed:IE_Released,Presse?1.f:0.f)); ++EtapeTest;
        }
        if(EtapeTest==8 && TempsTest>16)
        {
            const bool Ok=Charge && Visible && !Carte && !ChargementCarte->IsStreamingSourceEnabled() && !PC->IsMoveInputIgnored() && !PC->IsLookInputIgnored();
            UE_LOG(LogTemp,Display,TEXT("CasaOSM TEST: %s (F8 masquer/afficher, F9 entrer/sortir, controles restitues)"),Ok?TEXT("PASS"):TEXT("FAIL")); ++EtapeTest;
        }
    }
}
void ACasaProjectionOSM::Dessiner(UCanvas* Canvas,APlayerController* PC)
{
    if(!Visible || !Canvas) return;
    static bool Premier=true; if(Premier){UE_LOG(LogTemp,Display,TEXT("CasaOSM: HUD canvas actif %f x %f"),Canvas->ClipX,Canvas->ClipY);Premier=false;}
    if(!PC) PC=UGameplayStatics::GetPlayerController(this,0);
    ULocalPlayer* Local=PC?PC->GetLocalPlayer():nullptr;
    if(!Local || !Local->ViewportClient || !Local->ViewportClient->Viewport) return;
    FSceneViewProjectionData Data;
    if(!Local->GetProjectionData(Local->ViewportClient->Viewport,Data)) return;
    const FMatrix Matrice=Data.ComputeViewProjectionMatrix(); const FIntRect Rect=Data.GetConstrainedViewRect();
    for(const FBatchedLine& L:LignesVisibles)
    {
        if(Villas && L.BatchID==1 && !Candidats) continue;
        FVector2D A,B;
        if(!FSceneView::ProjectWorldToScreen(L.Start,Rect,Matrice,A) || !FSceneView::ProjectWorldToScreen(L.End,Rect,Matrice,B)) continue;
        if(FMath::Max(A.X,B.X)<0 || FMath::Min(A.X,B.X)>Canvas->ClipX || FMath::Max(A.Y,B.Y)<0 || FMath::Min(A.Y,B.Y)>Canvas->ClipY) continue;
        Canvas->K2_DrawLine(A,B,L.Thickness,L.Color);
    }
    if(Villas && Identifiants)
    {
        TSet<FIntPoint> Occupe;
        for(const FMarqueVilla& M:Marques)
        {
            if(M.Incertain && !Candidats)continue;
            FVector2D P;
            if(!FSceneView::ProjectWorldToScreen(M.Centre,Rect,Matrice,P) || P.X<5 || P.X>Canvas->ClipX-100 || P.Y<20 || P.Y>Canvas->ClipY-40)continue;
            const FIntPoint Case(FMath::FloorToInt(P.X/115),FMath::FloorToInt(P.Y/22));if(Occupe.Contains(Case))continue;Occupe.Add(Case);
            FCanvasTextItem Id(P,FText::FromString(M.Id),GEngine->GetSmallFont(),M.Couleur);Id.EnableShadow(FLinearColor::Black);Canvas->DrawItem(Id);
        }
    }
    const FString Legende=Villas?TEXT("VILLAS OSM | Vert : maison individuelle declaree | Bleu : probable | F7 : non types a verifier | F6 : IDs | F5 : routes | F8 : couche | F9 : carte"):TEXT("OSM | F5 : villas | F8 : traces | F9 : carte");
    FCanvasTextItem Texte(FVector2D(18,Canvas->ClipY-48),FText::FromString(Legende),GEngine->GetSmallFont(),FLinearColor::White);Texte.EnableShadow(FLinearColor::Black);Canvas->DrawItem(Texte);
    FCanvasTextItem Credit(FVector2D(18,Canvas->ClipY-28),FText::FromString(TEXT("© OpenStreetMap contributors | openstreetmap.org/copyright")),GEngine->GetSmallFont(),FLinearColor::White);
    Credit.EnableShadow(FLinearColor::Black); Canvas->DrawItem(Credit);
}
