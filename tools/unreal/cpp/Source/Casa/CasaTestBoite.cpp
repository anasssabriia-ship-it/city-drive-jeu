#include "CasaTestBoite.h"
#include "CasaVoiture.h"
#include "CasaMoteurAudio.h"
#include "AudioMixerBlueprintLibrary.h"
#include "AudioMixerDevice.h"
#include "AudioMixerPlatformNonRealtime.h"
#include "AudioDevice.h"
#include "AudioDeviceManager.h"
#include "AudioThread.h"
#include "Misc/App.h"
#include "Sound/SoundBase.h"
#include "UObject/UObjectIterator.h"
#include "Sound/SoundSubmix.h"
#include "HAL/PlatformTime.h"
#include "ChaosWheeledVehicleMovementComponent.h"
#include "Components/BoxComponent.h"
#include "Components/AudioComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "EngineUtils.h"
#include "GameFramework/PlayerController.h"
#include "Kismet/GameplayStatics.h"
#include "Misc/CommandLine.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
#include "HAL/FileManager.h"

ACasaTestBoite::ACasaTestBoite()
{
    PrimaryActorTick.bCanEverTick = true;
    Piste = CreateDefaultSubobject<UBoxComponent>(TEXT("PisteDiagnostic"));
    RootComponent = Piste;
    Piste->SetBoxExtent(FVector(1000000,1000000,10));
    Piste->SetCollisionProfileName(TEXT("BlockAll"));
    Piste->SetMobility(EComponentMobility::Movable);
}
void ACasaTestBoite::BeginPlay()
{
    Super::BeginPlay();
    bAudioTest=FParse::Param(FCommandLine::Get(),TEXT("CasaTestSons"));
    if(bAudioTest)FApp::SetUnfocusedVolumeMultiplier(1.f);
    SetActorLocation(FVector(0,0,49990));
    FParse::Value(FCommandLine::Get(), TEXT("CasaBoiteSortie="), Dossier);
    if (Dossier.IsEmpty()) Dossier = FPaths::ProjectSavedDir() / TEXT("TestBoite");
    IFileManager::Get().MakeDirectory(*Dossier,true);
    Csv = TEXT("t_s,phase,vitesse_kmh,rapport,rpm,gaz,frein,roues_sol,z_cm,target_gt,target_pt,local,audio_rpm,audio_gain,audio_voices,audio_ready,audio_electric,contact\n");
}
void ACasaTestBoite::Tick(float Dt)
{
    Super::Tick(Dt);
    if(bAudioTest)
    {
        // Non-realtime devices need an explicit pump, just like Movie Render Pipeline.
        if(Audio::FMixerDevice* Mixer=FAudioDeviceManager::GetAudioMixerDeviceFromWorldContext(this))
            {
                auto* Platform=Mixer->GetAudioMixerPlatform();
                if(Platform && Platform->IsNonRealtime())
                {
                    if(Voiture)
                    {
                        FTransform Oreille=Voiture->GetActorTransform();
                        Oreille.SetTranslation(Oreille.TransformPosition(FVector(-500,0,150)));
                        Mixer->SetListener(GetWorld(),0,Oreille,Dt);
                    }
                    Mixer->Update(true);
                    static_cast<Audio::FMixerPlatformNonRealtime*>(Platform)->RenderAudio(Dt);
                }
            }
    }
    const double Maintenant = GetWorld()->GetTimeSeconds();
    APlayerController* PC = UGameplayStatics::GetPlayerController(this,0);
    if (Debut < 0)
    {
        if (Maintenant < 8 || !PC) return;
        for (TActorIterator<ACasaVoiture> It(GetWorld());It;++It) { Voiture=*It;break; }
        if (!Voiture) return;
        if(bAudioTest)
        {
            if(UCasaMoteurAudio* A=Voiture->FindComponentByClass<UCasaMoteurAudio>())SousMixage=A->SousMixage();
            if(FParse::Param(FCommandLine::Get(),TEXT("CasaAudioAncien")))
            {
                TInlineComponentArray<UAudioComponent*> Sons(Voiture);
                for(UAudioComponent* C:Sons)if(C->GetFName()==TEXT("MoteurRalenti") || C->GetFName()==TEXT("MoteurCharge"))C->SetSubmixSend(SousMixage,1.f);
                if(Voiture->Fiche.Nom==TEXT("tesla_model_s"))Voiture->Fiche.VolumeMoteur=.12f;
            }
            if(FParse::Param(FCommandLine::Get(),TEXT("CasaAudioMaster")))SousMixage=nullptr;
            UAudioMixerBlueprintLibrary::StartRecordingOutput(this,50.f,SousMixage);
            UE_LOG(LogTemp,Display,TEXT("[audio-test] debut enregistrement sous-mixage=%s"),SousMixage?*SousMixage->GetPathName():TEXT("master"));
        }
        PC->Possess(Voiture);
        Voiture->GetMesh()->SetPhysicsLinearVelocity(FVector::ZeroVector);
        Voiture->GetMesh()->SetPhysicsAngularVelocityInDegrees(FVector::ZeroVector);
        Voiture->SetActorLocationAndRotation(FVector(-250000,0,50000-Voiture->Fiche.SolCm()+20),FRotator::ZeroRotator,false,nullptr,ETeleportType::TeleportPhysics);
        if(bAudioTest)PC->SetAudioListenerOverride(Voiture->GetRootComponent(),FVector(-500,0,150),FRotator::ZeroRotator);
        Debut=Maintenant;
        UE_LOG(LogTemp,Display,TEXT("[boite] debut %s, masse=%.0f couple=%.0f rpm_max=%.0f montee=%.0f descente=%.0f rapports=%d externe=%s"),*Voiture->Fiche.Nom,Voiture->Fiche.Masse,Voiture->Fiche.Couple,Voiture->Fiche.RegimeMax,Voiture->Fiche.Montee,Voiture->Fiche.Descente,Voiture->Fiche.Rapports.Num(),*Voiture->Fiche.AssetCourbeCouple);
    }
    const double T=Maintenant-Debut;
    if(bAudioTest && T>=5 && T-Dt<5)
    {
        UE_LOG(LogTemp,Display,TEXT("[audio-diag] app_volume=%.3f unfocused=%.3f audio_allowed=%d"),FApp::GetVolumeMultiplier(),FApp::GetUnfocusedVolumeMultiplier(),GetWorld()->bAllowAudioPlayback);
        if(FAudioDevice* Device=GetWorld()->GetAudioDeviceRaw())
            FAudioThread::RunCommandOnAudioThread([Device]() { UE_LOG(LogTemp,Display,TEXT("[audio-diag] active_sounds=%d sources=%d primary=%.4f transient=%.4f"),Device->GetActiveSounds().Num(),Device->GetNumActiveSources(),Device->GetPrimaryVolume(),Device->GetTransientPrimaryVolume()); });
        TInlineComponentArray<UAudioComponent*> Sons(Voiture);
        for(UAudioComponent* C:Sons)if(C->IsPlaying())UE_LOG(LogTemp,Display,TEXT("[audio-diag] voice=%s playing=1 volume=%.4f pitch=%.4f"),*C->GetName(),C->VolumeMultiplier,C->PitchMultiplier);
    }
    if(bAudioTest && FParse::Param(FCommandLine::Get(),TEXT("CasaAudioMaster")))
    {
        for(int32 Cas=0;Cas<5;++Cas)
        {
            const double Instant=5.+7.*Cas;
            if(T>=Instant && T-Dt<Instant)
            {
                for(TObjectIterator<UAudioComponent> It;It;++It)if(It->GetWorld()==GetWorld() && It->ComponentHasTag(TEXT("casa_audio_reference")))It->Stop();
                if(Cas<4)
                {
                    USoundBase* Reference=LoadObject<USoundBase>(nullptr,Cas==0 || Cas==3?TEXT("/Game/Casa/Audio/S_Essence_0.S_Essence_0"):TEXT("/Game/Casa/Audio/Moteurs/S_s600_charge_1700.S_s600_charge_1700"));
                    UCasaMoteurAudio* A=Voiture->FindComponentByClass<UCasaMoteurAudio>();
                    Reference->SoundSubmixObject=Cas>=2?A->SousMixage():nullptr;
                    UAudioComponent* Probe=UGameplayStatics::SpawnSound2D(this,Reference,.5f);
                    if(Probe)Probe->ComponentTags.Add(TEXT("casa_audio_reference"));
                    UE_LOG(LogTemp,Display,TEXT("[audio-diag] cas=%d source=%s bus=%s"),Cas,*Reference->GetPathName(),Reference->GetSoundSubmix()?*Reference->GetSoundSubmix()->GetPathName():TEXT("master"));
                }
            }
        }
    }
    UChaosWheeledVehicleMovementComponent* M=CastChecked<UChaosWheeledVehicleMovementComponent>(Voiture->GetVehicleMovementComponent());
    const int32 Phase=bAudioTest?(T<3?0:T<24?1:T<32?2:T<36?4:T<44?3:5):(T<3?0:T<63?1:T<95?2:T<110?4:3);
    if(Phase==5 && !bContactCoupe) { bContactCoupe=true;PC->UnPossess(); }
    if (Phase==3 && FMath::Abs(M->GetForwardSpeed())<100.f) bStop=true;
    Voiture->bArret=Phase==0 || Phase==5 || bStop;
    Voiture->TestGaz=Phase==1?1.f:Phase==4?.45f:0.f;
    Voiture->TestVolant=0.f;
    Voiture->TestFrein=Phase==3?1.f:0.f;
    if (T-DerniereMesure>=.095)
    {
        DerniereMesure=T; int32 AuSol=0;
        UCasaMoteurAudio* Audio=Voiture->FindComponentByClass<UCasaMoteurAudio>();
        for (UChaosVehicleWheel* R : M->Wheels) if (R && !R->IsInAir()) ++AuSol;
        Csv+=FString::Printf(TEXT("%.4f,%d,%.4f,%d,%.4f,%.4f,%.4f,%d,%.3f,%d,%d,%d,%.3f,%.5f,%d,%d,%d,%d\n"),T,Phase,M->GetForwardSpeed()*.036f,M->GetCurrentGear(),M->GetEngineRotationSpeed(),M->GetThrottleInput(),M->GetBrakeInput(),AuSol,Voiture->GetActorLocation().Z,M->GetTargetGear(),M->PhysicsVehicleOutput()?M->PhysicsVehicleOutput()->TargetGear:0,Voiture->IsLocallyControlled()?1:0,Audio?Audio->RpmLisse():0.f,Audio?Audio->Energie():0.f,Audio?Audio->VoixActives():0,Audio&&Audio->EstPret()?1:0,Audio&&Audio->EstElectrique()?1:0,Voiture->GetController()?1:0);
    }
    if(bAudioTest && T>=48 && !bFinAudio)
    {
        bFinAudio=true;FinAudioWall=FPlatformTime::Seconds();Ecrire();
        UAudioMixerBlueprintLibrary::StopRecordingOutput(this,EAudioRecordingExportType::WavFile,TEXT("moteur_jeu"),Dossier,SousMixage);
        UE_LOG(LogTemp,Display,TEXT("[audio-test] fin enregistrement"));
    }
    if(bAudioTest && bFinAudio && ((IFileManager::Get().FileSize(*(Dossier/TEXT("moteur_jeu.wav")))>44 && FPlatformTime::Seconds()-FinAudioWall>.3) || FPlatformTime::Seconds()-FinAudioWall>15))PC->ConsoleCommand(TEXT("quit"));
    else if(!bAudioTest && T>=130) { Ecrire();if(PC)PC->ConsoleCommand(TEXT("quit")); }
}
void ACasaTestBoite::Ecrire()
{
    if (bEcrit) return; bEcrit=true;
    FFileHelper::SaveStringToFile(Csv,*(Dossier/TEXT("transmission.csv")));
    UE_LOG(LogTemp,Display,TEXT("[boite] termine : %s"),*Dossier);
}
void ACasaTestBoite::EndPlay(const EEndPlayReason::Type Raison)
{
    Ecrire(); Csv.Empty(); Super::EndPlay(Raison);
}
