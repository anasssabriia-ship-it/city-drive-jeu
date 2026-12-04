// Entrée / sortie de voiture avec les animations de City Sample (2026-11-13, vidéo « Animated Enter & Exit System »).
// Les animations d'Epic (Vehicle_HeroCar_Enter_C / Exit / Loop / Enter_C_Passenger), retargetées sur morocco par
// tools/unreal/city_sample_retarget.py, portent toute leur trajectoire dans les hanches, dans le repère de la voiture
// héros (x avant, y droite, sol à 0). On les ancre sur la S600 (siège du conducteur), on corrige la hauteur du siège
// à mesure qu'on s'assoit, on résorbe l'écart de départ en 0,6 s (comme le Motion Warping de la vidéo) et la portière
// suit l'animation de la portière de la voiture d'Epic (CasaAnimsCS.h, généré).
#include "CasaControleur.h"
#include "CasaVoiture.h"
#include "CasaAnimPersonnage.h"
#include "CasaAnimsCS.h"
#include "CasaSonsVoiture.h"
#include "GameFramework/Character.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "Components/CapsuleComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Animation/AnimSequence.h"
#include "Camera/CameraActor.h"
#include "Camera/CameraComponent.h"
#include "Misc/CommandLine.h"

namespace
{
	struct FEchCS { float X, Y, Z, Lacet, Porte; };
	FEchCS Ech(const float (*Table)[5], int32 N, float T)
	{
		const float F = FMath::Clamp(T * 30.f, 0.f, float(N - 1));
		const int32 I = FMath::Min(int32(F), N - 2); const float A = F - I;
		auto L = [&](int32 k) { return FMath::Lerp(Table[I][k], Table[I + 1][k], A); };
		return { L(0), L(1), L(2), Table[I][3] + FMath::FindDeltaAngleDegrees(Table[I][3], Table[I + 1][3]) * A, L(4) };
	}
	float DouxCS(float T) { T = FMath::Clamp(T, 0.f, 1.f); return T * T * (3.f - 2.f * T); }
	// siège du conducteur (repère de la caisse, cm) : fiche de la voiture (S600 : -36,6 / -45 / 29, hanches à 50 cm du
	// sol ; 61 cm sortait la tête par le toit) ; hanches assises dans l'animation (morocco)
	const FVector HanchesAssisCS(-2.6f, -43.3f, 55.f);
	constexpr float HauteurSiegeCS = 42.5f;
    void CiblesMainsCS(FCasaPoseEntree& P, const ACasaVoiture* V, bool bExterieure, bool bConduite)
    {
        P.bIKMains = true; P.bConduiteIK = bConduite; P.bPoigneeExterieure = bExterieure;
        P.PoigneeExterieure = V->CiblePoignee(true); P.PoigneeInterieure = V->CiblePoignee(false);
        P.VolantMains[0] = V->CibleVolant(0); P.VolantMains[1] = V->CibleVolant(1);
    }
	const TCHAR* CheminsCS[4] = {
		TEXT("/Game/Casa/Personnage/AnimsCS/Vehicle_HeroCar_Enter_C_Morocco.Vehicle_HeroCar_Enter_C_Morocco"),
		TEXT("/Game/Casa/Personnage/AnimsCS/Vehicle_HeroCar_Exit_Morocco.Vehicle_HeroCar_Exit_Morocco"),
		TEXT("/Game/Casa/Personnage/AnimsCS/Vehicle_HeroCar_Loop_Morocco.Vehicle_HeroCar_Loop_Morocco"),
		TEXT("/Game/Casa/Personnage/AnimsCS/Vehicle_HeroCar_Enter_C_Passenger_Morocco.Vehicle_HeroCar_Enter_C_Passenger_Morocco") };
}

bool ACasaControleur::AnimsCS()
{
	if (!bGasp || FParse::Param(FCommandLine::Get(), TEXT("CasaAncienneEntree"))) return false;   // morocco retargeté (GASP) seulement
	if (SeqCS.Num() == 4) return true;
	SeqCS.Reset();
	for (const TCHAR* C : CheminsCS)
	{
		UAnimSequence* S = LoadObject<UAnimSequence>(nullptr, C);
		if (!S) { SeqCS.Reset(); UE_LOG(LogTemp, Warning, TEXT("[casa] entrée City Sample : %s introuvable"), C); return false; }
		SeqCS.Add(S);
	}
	return true;
}

FTransform ACasaControleur::AncreCS(const ACasaVoiture* V) const
{
	const FVector SiegeS600 = V->Fiche.Siege; const float SolCaisse = V->Fiche.SolCm();
	const FVector Decalage(SiegeS600.X - HanchesAssisCS.X, SiegeS600.Y - HanchesAssisCS.Y, SolCaisse);
	return FTransform(FQuat::Identity, Decalage) * V->GetMesh()->GetComponentTransform();
}

FVector ACasaControleur::DepartCS(const ACasaVoiture* V, bool bPassager)
{
	// on commence l'animation quand elle passe à ~1,5 m de l'axe (le personnage a déjà marché jusque-là avec GASP)
	const float (*Table)[5] = bPassager ? CS_Vehicle_HeroCar_Enter_C_Passenger : CS_Vehicle_HeroCar_Enter_C;
	const int32 N = bPassager ? CS_Vehicle_HeroCar_Enter_C_Passenger_N : CS_Vehicle_HeroCar_Enter_C_N;
	int32 I = 0;
	while (I < N - 1 && FMath::Abs(Table[I][1]) > 150.f) ++I;
	DebutCS = I / 30.f;
	bPassagerCS = bPassager;
	return AncreCS(V).TransformPosition(FVector(Table[I][0], Table[I][1], 0.f));
}

void ACasaControleur::CommencerEntreeCS(ACharacter* Ch, ACasaVoiture* V)
{
	USkeletalMeshComponent* C = Corps(Ch);
	UCasaAnimPersonnage* A = Cast<UCasaAnimPersonnage>(C->GetAnimInstance());
	if (!A) return;
	const float (*Table)[5] = bPassagerCS ? CS_Vehicle_HeroCar_Enter_C_Passenger : CS_Vehicle_HeroCar_Enter_C;
	const int32 N = bPassagerCS ? CS_Vehicle_HeroCar_Enter_C_Passenger_N : CS_Vehicle_HeroCar_Enter_C_N;
	const FEchCS S = Ech(Table, N, DebutCS);
	const FVector Pied = Ch->GetActorLocation() - FVector(0, 0, Ch->GetCapsuleComponent()->GetScaledCapsuleHalfHeight());
	DecalageCS = Pied - AncreCS(V).TransformPosition(FVector(S.X, S.Y, 0.f)); DecalageCS.Z = 0.f;
	LacetDecalageCS = FMath::FindDeltaAngleDegrees(AncreCS(V).Rotator().Yaw + S.Lacet + 90.f, Ch->GetActorRotation().Yaw);
	C->SetUsingAbsoluteLocation(true); C->SetUsingAbsoluteRotation(true);
	A->PoseEntree.bActif = false;
	A->PoseEntree.Sequence = SeqCS[bPassagerCS ? 3 : 0]; A->PoseEntree.bBoucle = false; A->PoseEntree.TempsSequence = DebutCS;
	Entree = EEntree::CSEntree; TempsEntree = DebutCS;
	CameraEntreeCS(V, 0.f, true);
}

void ACasaControleur::CommencerSortieCS(ACharacter* Ch, ACasaVoiture* V)
{
	USkeletalMeshComponent* C = Corps(Ch);
	UCasaAnimPersonnage* A = Cast<UCasaAnimPersonnage>(C->GetAnimInstance());
	if (!A) return;
	ConducteurCS(V, false, 0.f);
	DecalageCS = FVector::ZeroVector; DebutCS = 0.f; bPassagerCS = false; LacetDecalageCS = 0.f;
	C->SetUsingAbsoluteLocation(true); C->SetUsingAbsoluteRotation(true);
	A->PoseEntree.bActif = false;
	A->PoseEntree.Sequence = SeqCS[1]; A->PoseEntree.bBoucle = false; A->PoseEntree.TempsSequence = 0.f;
	Entree = EEntree::CSSortie; TempsEntree = 0.f;
	CameraEntreeCS(V, 0.f, true);
}

void ACasaControleur::LibererCorpsCS(ACharacter* Ch)
{
	if (!Ch) return;
	USkeletalMeshComponent* C = Corps(Ch);
	if (!C || C == Ch->GetMesh()) return;
	C->SetUsingAbsoluteLocation(false); C->SetUsingAbsoluteRotation(false);
	C->SetRelativeTransform(FTransform::Identity);
	if (UCasaAnimPersonnage* A = Cast<UCasaAnimPersonnage>(C->GetAnimInstance())) { A->PoseEntree.Sequence = nullptr; A->PoseEntree.bIKMains = false; A->PoseEntree.bConduiteIK = false; }
}

// conducteur assis visible pendant qu'on roule (Vehicle_HeroCar_Loop), attaché à la caisse
void ACasaControleur::ConducteurCS(ACasaVoiture* V, bool bVisible, float Dt)
{
	if (!V || SeqCS.Num() != 4) return;
	if (FParse::Param(FCommandLine::Get(), TEXT("CasaSansConducteur"))) bVisible = false;
	USkeletalMeshComponent* C = V->FindComponentByTag<USkeletalMeshComponent>(TEXT("casa_conducteur"));
	if (!C && bVisible)
	{
		C = NewObject<USkeletalMeshComponent>(V, TEXT("CasaConducteur"));
		C->ComponentTags.Add(TEXT("casa_conducteur"));
		C->SetSkeletalMeshAsset(LoadObject<USkeletalMesh>(nullptr, TEXT("/Game/Casa/Personnage/Morocco/morocco/SkeletalMeshes/morocco.morocco")));
		C->SetupAttachment(V->GetMesh());
		C->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		// (mode P) conducteur assis : même stencil que la caisse, ses ombres sont relevees aussi
		C->SetRenderCustomDepth(true);
		C->SetCustomDepthStencilValue(1);
		// sans ça Unreal le croyait hors de vue (bornes de la pose de repos) et ne calculait jamais sa pose : il restait
		// debout, penché, la tête hors du toit (« assis de côté, il dépasse la voiture »)
		C->VisibilityBasedAnimTickOption = EVisibilityBasedAnimTickOption::AlwaysTickPoseAndRefreshBones;
		C->RegisterComponent();
		V->AddInstanceComponent(C);
		C->SetAnimInstanceClass(UCasaAnimPersonnage::StaticClass());
		const FVector SiegeS600 = V->Fiche.Siege; const float SolCaisse = V->Fiche.SolCm();
		C->SetRelativeLocation(FVector(SiegeS600.X - HanchesAssisCS.X, SiegeS600.Y - HanchesAssisCS.Y, SolCaisse + (SiegeS600.Z - SolCaisse) - HanchesAssisCS.Z + 0.f));
	}
	if (C)
	{
		// (2026-11-20) voitures de sport : dossier incliné autour des hanches (la tête restait au-dessus du toit)
		const FQuat Incl(FRotator(V->Fiche.InclinaisonSiege, 0.f, 0.f));
		C->SetRelativeLocationAndRotation(V->Fiche.Siege - Incl.RotateVector(HanchesAssisCS), Incl);
	}
	if (!C) return;
	if (UCasaAnimPersonnage* A = Cast<UCasaAnimPersonnage>(C->GetAnimInstance()))
	{
		// (2026-11-13) dernière image de l'entrée (la pose vue juste avant, correcte) et non la boucle « Loop » : retargetée,
		// celle-ci le tournait de 90° (face à la portière passager) et lui sortait la tête par le toit
		A->PoseEntree.Sequence = SeqCS[0]; A->PoseEntree.bBoucle = false;
		A->PoseEntree.TempsSequence = (float)SeqCS[0]->GetPlayLength();
		CiblesMainsCS(A->PoseEntree, V, false, bVisible);
		if (!bVisible) A->PoseEntree.bIKMains = false;
	}
	C->SetVisibility(bVisible);
	(void)Dt;
}

bool ACasaControleur::PasEntreeCS(float Dt)
{
	if (Entree != EEntree::CSEntree && Entree != EEntree::CSSortie) return false;
	ACasaVoiture* V = VoitureEntree;
	ACharacter* Ch = Cast<ACharacter>(Pieton);
	if (!V || !Ch || !AnimsCS()) { LibererCorpsCS(Ch); FinEntree(false); return true; }
	Dt = FMath::Clamp(Dt, 0.f, 0.05f);
	TempsEntree += Dt;
	const bool bEntree = Entree == EEntree::CSEntree;
	const float (*Table)[5] = bEntree ? (bPassagerCS ? CS_Vehicle_HeroCar_Enter_C_Passenger : CS_Vehicle_HeroCar_Enter_C) : CS_Vehicle_HeroCar_Exit;
	const int32 N = bEntree ? (bPassagerCS ? CS_Vehicle_HeroCar_Enter_C_Passenger_N : CS_Vehicle_HeroCar_Enter_C_N) : CS_Vehicle_HeroCar_Exit_N;
	UAnimSequence* Seq = SeqCS[bEntree ? (bPassagerCS ? 3 : 0) : 1];
	const float Duree = (float)Seq->GetPlayLength();
	const float T = FMath::Min(TempsEntree, Duree);
	const FEchCS S = Ech(Table, N, T);
	const FTransform A = AncreCS(V);
	// écart de départ résorbé en 0,6 s ; siège de la S600 plus haut que celui de la voiture d'Epic, à mesure qu'on s'assoit
	const FVector Ecart = DecalageCS * (1.f - DouxCS((T - DebutCS) / .6f));
	const float Assis = FMath::Clamp(S.Z / HauteurSiegeCS, 0.f, 1.f);
	const FVector SiegeS600 = V->Fiche.Siege; const float SolCaisse = V->Fiche.SolCm();
	const FVector Haut = A.GetRotation().GetUpVector() * ((SiegeS600.Z - SolCaisse) - HanchesAssisCS.Z) * Assis;
	USkeletalMeshComponent* C = Corps(Ch);
	// orientation de départ résorbée en 0,5 s : on tourne tout le corps autour de la racine de l'animation
	const float Tourne = LacetDecalageCS * (1.f - DouxCS((T - DebutCS) / .5f));
	const FQuat Rot(FVector::UpVector, FMath::DegreesToRadians(Tourne));
	const FVector RacineSol = A.TransformPosition(FVector(S.X, S.Y, 0.f)) + Ecart;
	C->SetWorldLocationAndRotation(RacineSol + Rot.RotateVector(A.GetLocation() + Ecart + Haut - RacineSol), Rot * A.GetRotation());
	if (V->Fiche.InclinaisonSiege > 0.f)   // dossier incliné à mesure qu'on s'assoit (même pivot que ConducteurCS : les hanches)
	{
		const FQuat Q0 = C->GetComponentQuat(); const FVector Hanches = C->GetComponentLocation() + Q0.RotateVector(HanchesAssisCS);
		const FQuat Q1 = Q0 * FQuat(FRotator(V->Fiche.InclinaisonSiege * Assis, 0.f, 0.f));
		C->SetWorldLocationAndRotation(Hanches - Q1.RotateVector(HanchesAssisCS), Q1);
	}
    // Adapt the source trajectory to each door, only while its contact curve is active.
    // The offset is zero at either end and does not alter the final seat or exit trajectory.
    if (bEntree && !bPassagerCS && !FParse::Param(FCommandLine::Get(), TEXT("CasaSansIKMains")))
    {
        const float Contact = FMath::Clamp(Seq->EvaluateCurveData(FName(TEXT("CarDriverDoorLeftHand")), FAnimExtractContext((double)T, false)), 0.f, 1.f);
        const FVector Correction = T < 1.9f ? V->Fiche.CorrectionEntreeExterieure : V->Fiche.CorrectionEntreeInterieure;
        C->AddWorldOffset(V->GetMesh()->GetComponentTransform().TransformVectorNoScale(Correction) * Contact);
    }
	if (UCasaAnimPersonnage* An = Cast<UCasaAnimPersonnage>(C->GetAnimInstance())) { An->PoseEntree.Sequence = Seq; An->PoseEntree.TempsSequence = T; An->PoseEntree.bActif = false; }
	// le pion (caméra) suit la racine de l'animation
	const float Demi = Ch->GetCapsuleComponent()->GetScaledCapsuleHalfHeight();
	const FVector Racine = A.TransformPosition(FVector(S.X, S.Y, 0.f)) + Ecart;
	const float Lacet = A.Rotator().Yaw + S.Lacet + 90.f + Tourne;
	Ch->SetActorLocationAndRotation(Racine + FVector(0, 0, Demi), FRotator(0.f, Lacet, 0.f));
	if (!bPassagerCS)
	{
		V->OuvrirPorte(S.Porte / 64.f);   // portière d'Epic : 44° au plus ; OuvrirPorte(1) = 64°
		if (UCasaSonsVoiture* Sons = V->FindComponentByClass<UCasaSonsVoiture>())
		{
			if (S.Porte > 2.f && PorteCSAvant <= 2.f && S.Porte > PorteCSAvant) Sons->Portiere(V, true);
			if (S.Porte <= 2.f && PorteCSAvant > 2.f) Sons->Portiere(V, false);
		}
		PorteCSAvant = S.Porte;
	}
    // Source contact windows: entry outer .5-1.4 s, inner 2.4-3.5 s.
    // The transition occurs while the curve is zero, so targets never snap under load.
    if (UCasaAnimPersonnage* An = Cast<UCasaAnimPersonnage>(C->GetAnimInstance()))
    {
        CiblesMainsCS(An->PoseEntree, V, bEntree ? T < 1.9f : T > 2.3f, false);
        if (bPassagerCS) An->PoseEntree.bIKMains = false;
    }
	CameraEntreeCS(V, Dt, false);
	if (TempsEntree < Duree) return true;
	if (bEntree)
	{
		V->OuvrirPorte(0.f);
		LibererCorpsCS(Ch);
		Ch->SetActorHiddenInGame(true);
		Corps(Ch)->SetVisibility(false);
		ConducteurCS(V, true, 0.f);
		AActor* Avant = GetViewTarget();
		Possess(V);
		if (bCameraFixe && CameraTour) SetViewTarget(CameraTour.Get());
		else { SetViewTarget(Avant); SetViewTargetWithBlend(V, 0.6f, VTBlend_EaseInOut, 2.f); }
		Entree = EEntree::Aucune; SetIgnoreMoveInput(false);
	}
	else
	{
		V->OuvrirPorte(0.f);
		LibererCorpsCS(Ch);
		Ch->SetActorLocationAndRotation(Racine + FVector(0, 0, Demi + 2.f), FRotator(0.f, Lacet, 0.f));
		SetControlRotation(FRotator(-10.f, Lacet, 0.f));
		if (!bCameraFixe) SetViewTargetWithBlend(Ch, 0.7f, VTBlend_EaseInOut, 2.f);
		FinEntree(false);
	}
	return true;
}

// caméra de l'entrée / sortie (comme GTA) : derrière le personnage, côté portière, à 4 m environ et à hauteur d'homme ;
// elle ne suit pas le pion (qui passe dans la voiture et collait la caméra au toit), elle glisse doucement.
void ACasaControleur::CameraEntreeCS(ACasaVoiture* V, float Dt, bool bDebut)
{
	if (!V || bCameraFixe) return;
	const float Cote = bPassagerCS ? -1.f : 1.f;   // y de la caisse : -1 = gauche (conducteur)
	const FTransform C = V->GetMesh()->GetComponentTransform();
	const FVector Cible = C.TransformPosition(FVector(-30.f, -95.f * Cote, 95.f));
	FVector Pos = C.TransformPosition(FVector(-360.f, -330.f * Cote, 175.f));
	// pas à travers un mur : on rapproche la caméra si quelque chose est entre elle et la portière
	FHitResult H; FCollisionQueryParams Q(NAME_None, false, V); if (Pieton) Q.AddIgnoredActor(Pieton);
	if (GetWorld()->LineTraceSingleByChannel(H, Cible, Pos, ECC_Camera, Q)) Pos = H.Location + (Cible - Pos).GetSafeNormal() * 20.f;
	if (!CameraCS)
	{
		CameraCS = GetWorld()->SpawnActor<ACameraActor>();
		// sans ça la caméra garde son format 16/9 et ajoute des bandes noires sur les côtés (« bandes qui apparaissent »)
		CameraCS->GetCameraComponent()->SetConstraintAspectRatio(false);
		CameraCS->GetCameraComponent()->SetFieldOfView(80.f);
	}
	if (bDebut)
	{
		CameraCS->SetActorLocationAndRotation(Pos, (Cible - Pos).Rotation());
		SetViewTargetWithBlend(CameraCS, 0.6f, VTBlend_EaseInOut, 2.f);
		return;
	}
	const FVector P = FMath::VInterpTo(CameraCS->GetActorLocation(), Pos, Dt, 4.f);
	CameraCS->SetActorLocationAndRotation(P, FMath::RInterpTo(CameraCS->GetActorRotation(), (Cible - P).Rotation(), Dt, 6.f));
}
