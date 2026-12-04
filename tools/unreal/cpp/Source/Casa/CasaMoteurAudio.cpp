#include "CasaMoteurAudio.h"
#include "CasaVoiture.h"
#include "Components/AudioComponent.h"
#include "Sound/SoundBase.h"
#include "Sound/SoundSubmix.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
#include "Dom/JsonObject.h"
#include "Serialization/JsonReader.h"
#include "Serialization/JsonSerializer.h"

UCasaMoteurAudio::UCasaMoteurAudio() { PrimaryComponentTick.bCanEverTick=false; }

UAudioComponent* UCasaMoteurAudio::AjouterVoix(const FString& Nom,USoundBase* Son)
{
    UAudioComponent* A=NewObject<UAudioComponent>(GetOwner(),*Nom);
    A->bAutoActivate=false;A->SetupAttachment(GetOwner()->GetRootComponent());
    A->bOverrideAttenuation=true;
    A->AttenuationOverrides.bAttenuate=true;A->AttenuationOverrides.bSpatialize=true;
    A->AttenuationOverrides.AttenuationShapeExtents=FVector(150.f);
    A->AttenuationOverrides.FalloffDistance=3000.f;
    A->SetSound(Son);A->SetVolumeMultiplier(0.f);A->RegisterComponent();GetOwner()->AddInstanceComponent(A);
    return A;
}

void UCasaMoteurAudio::BeginPlay()
{
    Super::BeginPlay();
    const ACasaVoiture* V=Cast<ACasaVoiture>(GetOwner());if(!V)return;
    FString Texte;TSharedPtr<FJsonObject> Racine;
    if(!FFileHelper::LoadFileToString(Texte,*(FPaths::ProjectDir()/TEXT("Donnees/audio/banks.json"))) ||
       !FJsonSerializer::Deserialize(TJsonReaderFactory<>::Create(Texte),Racine) || !Racine.IsValid())
    { UE_LOG(LogTemp,Warning,TEXT("[audio] banques absentes : secours deux boucles"));return; }
    const TSharedPtr<FJsonObject>* Modeles=nullptr;const TSharedPtr<FJsonObject>* Banque=nullptr;
    if(!Racine->TryGetObjectField(TEXT("models"),Modeles) || !(*Modeles)->TryGetObjectField(V->Fiche.Nom,Banque))return;
    (*Banque)->TryGetBoolField(TEXT("electric"),bElectrique);
    double D=.9;(*Banque)->TryGetNumberField(TEXT("startup_delay"),D);Delai=FMath::Clamp(float(D),0.f,5.f);
    double Cents=0.;(*Banque)->TryGetNumberField(TEXT("pitch_cents_per_rpm"),Cents);CentsParTour=FMath::Clamp(float(Cents),0.f,2.f);
    Mixage=LoadObject<USoundSubmix>(nullptr,TEXT("/Game/Casa/Audio/Moteurs/SM_Moteurs.SM_Moteurs"));
    const TArray<TSharedPtr<FJsonValue>>* Couches=nullptr;
    if(!(*Banque)->TryGetArrayField(TEXT("loops"),Couches))return;
    for(const auto& Valeur:*Couches)
    {
        const auto O=Valeur->AsObject();if(!O)continue;
        const float Ref=O->GetNumberField(TEXT("rpm"));const FString Chemin=O->GetStringField(TEXT("asset"));
        USoundBase* S=LoadObject<USoundBase>(nullptr,*Chemin);
        if(!S || Ref<=0.f) { UE_LOG(LogTemp,Error,TEXT("[audio] couche invalide %s"),*Chemin);continue; }
        Voix.Add(AjouterVoix(FString::Printf(TEXT("Moteur_%d"),Voix.Num()),S));
        References.Add(Ref);Modes.Add(O->GetStringField(TEXT("mode"))==TEXT("charge")?0:1);Gains.Add(0.f);
        double Vol=1.;O->TryGetNumberField(TEXT("volume"),Vol);VolumesCouche.Add(FMath::Clamp(float(Vol),0.f,4.f));
    }
    Demarrage=LoadObject<USoundBase>(nullptr,*(*Banque)->GetStringField(TEXT("contact_on")));
    Coupure=LoadObject<USoundBase>(nullptr,*(*Banque)->GetStringField(TEXT("contact_off")));
    Evenement=AjouterVoix(TEXT("ContactMoteur"),nullptr);
    Regime=V->Fiche.Ralenti;
    bPret=Voix.Num()>=4 && Demarrage && Coupure && Mixage;
    UE_LOG(LogTemp,Display,TEXT("[audio] banque=%s couches=%d electrique=%d pret=%d"),*V->Fiche.Nom,Voix.Num(),bElectrique,bPret);
}

bool UCasaMoteurAudio::Contact(bool bOn)
{
    if(!bPret)return false;
    Evenement->Stop();Evenement->SetSound(bOn?Demarrage:Coupure);
    Evenement->SetVolumeMultiplier(.7f);Evenement->Play();
    UE_LOG(LogTemp,Display,TEXT("[audio] contact=%s electrique=%d"),bOn?TEXT("on"):TEXT("off"),bElectrique);
    return true;
}

void UCasaMoteurAudio::Actualiser(float Dt,float Rpm,float Gaz,float Enveloppe)
{
    const ACasaVoiture* V=Cast<ACasaVoiture>(GetOwner());if(!bPret||!V||Dt<=0)return;
    const float Minimum=bElectrique?0.f:V->Fiche.Ralenti;
    Regime=FMath::FInterpTo(Regime,FMath::Clamp(Rpm,Minimum,V->Fiche.RegimeMax),Dt,12.f);
    Charge=FMath::FInterpTo(Charge,FMath::Clamp(Gaz,0.f,1.f),Dt,9.f);
    float Volume=Enveloppe*V->Fiche.VolumeMoteur*(.35f+.3f*Charge);
    if(bElectrique)Volume*=FMath::SmoothStep(25.f,250.f,Regime)*.6f;
    TArray<float,TInlineAllocator<40>> Cibles;Cibles.Init(0.f,Voix.Num());
    for(int32 Mode=0;Mode<2;++Mode)
    {
        int32 Bas=INDEX_NONE,Haut=INDEX_NONE;
        for(int32 I=0;I<Voix.Num();++I)if(Modes[I]==Mode)
        {
            if(References[I]<=Regime && (Bas==INDEX_NONE || References[I]>References[Bas]))Bas=I;
            if(References[I]>=Regime && (Haut==INDEX_NONE || References[I]<References[Haut]))Haut=I;
        }
        if(Bas==INDEX_NONE)Bas=Haut;if(Haut==INDEX_NONE)Haut=Bas;if(Bas==INDEX_NONE)continue;
        const float Melange=Mode==0?FMath::Sin(Charge*HALF_PI):FMath::Cos(Charge*HALF_PI);
        if(Bas==Haut)Cibles[Bas]=Volume*Melange;
        else
        {
            const float A=FMath::Clamp((Regime-References[Bas])/(References[Haut]-References[Bas]),0.f,1.f);
            Cibles[Bas]=Volume*Melange*FMath::Cos(A*HALF_PI);
            Cibles[Haut]=Volume*Melange*FMath::Sin(A*HALF_PI);
        }
    }
    Actives=0;Niveau=0;
    for(int32 I=0;I<Voix.Num();++I)
    {
        // Exponential time-based slew, independent of frame rate, including at gear changes.
        Gains[I]=FMath::Lerp(Gains[I],Cibles[I],1.f-FMath::Exp(-18.f*Dt));
        UAudioComponent* A=Voix[I];
        const float Hauteur=CentsParTour>0.f?FMath::Pow(2.f,(Regime-References[I])*CentsParTour/1200.f):Regime/References[I];
        A->SetPitchMultiplier(FMath::Clamp(Hauteur,.4f,2.5f));
        if(Gains[I]>.0003f)
        {
            A->SetVolumeMultiplier(Gains[I]*VolumesCouche[I]);if(!A->IsPlaying())A->Play();
            if(Gains[I]>.005f)++Actives;
        }
        else { A->SetVolumeMultiplier(0.f);if(A->IsPlaying())A->Stop(); }
        Niveau+=FMath::Square(Gains[I]);
    }
    Niveau=FMath::Sqrt(Niveau);
}

void UCasaMoteurAudio::EndPlay(const EEndPlayReason::Type Reason)
{
    for(UAudioComponent* A:Voix)if(A)A->Stop();
    if(Evenement)Evenement->Stop();Voix.Empty();References.Empty();VolumesCouche.Empty();Modes.Empty();Gains.Empty();
    Super::EndPlay(Reason);
}
