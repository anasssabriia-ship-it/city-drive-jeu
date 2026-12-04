# (2026-12-01) patch de CasaControleur.h/.cpp et CasaProjectionHUD.cpp : allure, mains au mur, caméra pivot, essai perso
S = r'C:\dev\Casa\Source\Casa' + '\\'
def patch(f, paires):
    s = open(S + f, encoding='utf8').read()
    for a, b in paires:
        assert s.count(a) == 1, (f, a[:90], s.count(a))
        s = s.replace(a, b)
    open(S + f, 'w', encoding='utf8').write(s)
patch('CasaControleur.h', [
("""	bool EstEnTour() const { return Tour.Num() > 0; }""",
 """	bool EstEnTour() const { return Tour.Num() > 0 || bEssaiPerso; }   // (2026-12-01) HUD masqué aussi pendant -CasaTestPerso"""),
("""	void PrechargerAudioJoueur();
	void AudioJoueurCharge();
};""",
 """	void PrechargerAudioJoueur();
	void AudioJoueurCharge();
	// (2026-12-01, étape personnage du plan Sleeping Dogs, CasaPersonnage.cpp) allure GASP (Z marche, Maj course, Maj
	// maintenu sprint), mains au mur, caméra en retard au demi-tour, essai -CasaTestPerso ; -CasaPersoAvant = comme avant
	bool bPersoAvant = false;
	float TempsMaj = 0.f;
	void AllureGasp(class ACharacter* Ch, float Dt, int32 Force = -1);
	float MainsMurPoids[2] = { 0.f, 0.f }; float TempsArretMur = 0.f;
	void MajMainsMur(class ACharacter* Ch, float Dt);
	float LacetCamPrec = 0.f, PivotCam = 0.f; bool bLacetCamInit = false;
	void CameraPivot(class ACharacter* Ch, class USpringArmComponent* Bras, float Dt);
	bool bEssaiPerso = false; int32 EtapePerso = 0; float DebutPerso = 0.f, DebutMur = 0.f; int32 AllureTest = -1, CapturesPerso = 0;
	FString DossierPerso; FVector MurPoint = FVector::ZeroVector, MurNormale = FVector::ZeroVector, DroiteEssai = FVector::RightVector;
	void EssaiPerso(float Dt);
};"""),
])
patch('CasaControleur.cpp', [
("""	FParse::Value(FCommandLine::Get(), TEXT("CasaDepart="), DepartTxt, false);
	SetInputMode(FInputModeGameOnly());""",
 """	FParse::Value(FCommandLine::Get(), TEXT("CasaDepart="), DepartTxt, false);
	// (2026-12-01) étape personnage : -CasaPersoAvant (rendu / allure d'avant), -CasaTestPerso=<dossier> (captures)
	bPersoAvant = FParse::Param(FCommandLine::Get(), TEXT("CasaPersoAvant"));
	if (FParse::Value(FCommandLine::Get(), TEXT("CasaTestPerso="), DossierPerso, false) && !DossierPerso.IsEmpty())
	{
		bEssaiPerso = true; bTest = false;
		IFileManager::Get().MakeDirectory(*DossierPerso, true);
		UE_LOG(LogTemp, Display, TEXT("[perso] essai, captures dans %s"), *DossierPerso);
	}
	SetInputMode(FInputModeGameOnly());"""),
("""			USkeletalMesh* Maillage = FParse::Param(FCommandLine::Get(), TEXT("CasaSansTissu")) ? nullptr
				: LoadObject<USkeletalMesh>(nullptr, TEXT("/Game/Casa/Personnage/MoroccoTissu/morocco_tissu.morocco_tissu"));""",
 """			// (2026-12-01) morocco_peau : morocco_tissu avec peau / cheveux lissés et matériau de peau M_Casa_PeauJoueur
			// (tools/personnage) ; -CasaPersoAvant : morocco_tissu d'avant
			const bool bSansTissu = FParse::Param(FCommandLine::Get(), TEXT("CasaSansTissu"));
			USkeletalMesh* Maillage = (bSansTissu || bPersoAvant) ? nullptr
				: LoadObject<USkeletalMesh>(nullptr, TEXT("/Game/Casa/Personnage/MoroccoPeau/morocco_peau.morocco_peau"));
			if (!Maillage && !bSansTissu) Maillage = LoadObject<USkeletalMesh>(nullptr, TEXT("/Game/Casa/Personnage/MoroccoTissu/morocco_tissu.morocco_tissu"));"""),
("""			if (!bGasp)
			{
				const float VitesseCible = (IsInputKeyDown(EKeys::LeftShift) || IsInputKeyDown(EKeys::Gamepad_LeftThumbstick)) ? 750.f : 300.f;
				Ch->GetCharacterMovement()->MaxWalkSpeed = FMath::FInterpTo(Ch->GetCharacterMovement()->MaxWalkSpeed, VitesseCible, DeltaTime, 7.f);
			}""",
 """			if (!bGasp)
			{
				const float VitesseCible = (IsInputKeyDown(EKeys::LeftShift) || IsInputKeyDown(EKeys::Gamepad_LeftThumbstick)) ? 750.f : 300.f;
				Ch->GetCharacterMovement()->MaxWalkSpeed = FMath::FInterpTo(Ch->GetCharacterMovement()->MaxWalkSpeed, VitesseCible, DeltaTime, 7.f);
			}
			// (2026-12-01) GASP : Z = marche, Maj = course, Maj maintenu 1,5 s = sprint (CasaPersonnage.cpp)
			else AllureGasp(Ch, DeltaTime, bEssaiPerso ? AllureTest : -1);"""),
("""        else if (ACharacter* ChCam = Cast<ACharacter>(GetPawn())) MajCameraPied(ChCam, DeltaTime);
    }""",
 """        else if (ACharacter* ChCam = Cast<ACharacter>(GetPawn())) { MajCameraPied(ChCam, DeltaTime); MajMainsMur(ChCam, DeltaTime); }
    }
	if (bEssaiPerso) EssaiPerso(DeltaTime);"""),
("""	BrasPied->TargetArmLength = FMath::FInterpTo(BrasPied->TargetArmLength, CibleLong, Dt, 4.0f);
	BrasPied->SocketOffset.Y = FMath::FInterpTo(BrasPied->SocketOffset.Y, CibleOffY, Dt, 4.0f);""",
 """	BrasPied->TargetArmLength = FMath::FInterpTo(BrasPied->TargetArmLength, CibleLong, Dt, 4.0f);
	BrasPied->SocketOffset.Y = FMath::FInterpTo(BrasPied->SocketOffset.Y, CibleOffY, Dt, 4.0f);
	CameraPivot(Ch, BrasPied, Dt);   // (2026-12-01) retard de caméra au demi-tour"""),
])
patch('CasaProjectionHUD.cpp', [
("""TEXT("Z/Q/S/D : Deplacer (Maj : Courir)   |   Espace : Sauter / Frein a main"),""",
 """TEXT("Z/Q/S/D : Marcher (Maj : Courir, maintenu : Sprint)   |   Espace : Sauter / Frein a main"),"""),
])
print('ok')
