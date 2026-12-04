// S'asseoir sur les bancs de la ville (2026-11-13, point 4 de la liste City Sample) : E près d'un banc (instances
// « bench » d'ACasaInstances, modèles SM_I_1wb9wup / SM_I_6ogevq) -> Bench_Enter_C / L / R selon le côté d'où l'on
// arrive, Bench_Loop en boucle, E ou une touche de déplacement -> Bench_Exit. Animations de City Sample retargetées
// sur morocco (city_sample_retarget.py), trajectoire dans CasaAnimsCS.h, ancrées sur l'assise du banc.
#include "CasaControleur.h"
#include "CasaAnimPersonnage.h"
#include "CasaAnimsCS.h"
#include "CasaInstances.h"
#include "EngineUtils.h"
#include "GameFramework/Character.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "Components/CapsuleComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Components/HierarchicalInstancedStaticMeshComponent.h"
#include "Animation/AnimSequence.h"
#include "Engine/Engine.h"
#include "Camera/CameraActor.h"
#include "Camera/CameraComponent.h"

namespace
{
	struct FEchB { float X, Y, Z, Lacet; };
	FEchB EchB(const float (*Table)[5], int32 N, float T)
	{
		const float F = FMath::Clamp(T * 30.f, 0.f, float(N - 1));
		const int32 I = FMath::Min(int32(F), N - 2); const float A = F - I;
		return { FMath::Lerp(Table[I][0], Table[I + 1][0], A), FMath::Lerp(Table[I][1], Table[I + 1][1], A), FMath::Lerp(Table[I][2], Table[I + 1][2], A),
			Table[I][3] + FMath::FindDeltaAngleDegrees(Table[I][3], Table[I + 1][3]) * A };
	}
	float DouxB(float T) { T = FMath::Clamp(T, 0.f, 1.f); return T * T * (3.f - 2.f * T); }
	// assise des bancs (SM_I_1wb9wup, repère du maillage, cm ; bancs_mesure.py) : planche de 45 à 55 cm, dossier en
	// y = -22 jusqu'à 95 cm -> on s'assoit face à +Y ; l'origine de l'animation est au bord avant de l'assise (y = +22),
	// les hanches finissent 25 cm en arrière ; hanches 8 cm au-dessus de l'assise d'Epic -> HauteurAssiseBanc 54
	constexpr float HauteurAssiseBanc = 54.f, HanchesAssisBanc = 46.1f;
	const FVector CentreAssiseBanc(0.f, 22.f, 0.f);
	const FVector AvantBanc(0.f, 1.f, 0.f);
	const TCHAR* CheminsBanc[5] = {
		TEXT("/Game/Casa/Personnage/AnimsCS/Bench_Enter_C_Morocco.Bench_Enter_C_Morocco"),
		TEXT("/Game/Casa/Personnage/AnimsCS/Bench_Enter_L_Morocco.Bench_Enter_L_Morocco"),
		TEXT("/Game/Casa/Personnage/AnimsCS/Bench_Enter_R_Morocco.Bench_Enter_R_Morocco"),
		TEXT("/Game/Casa/Personnage/AnimsCS/Bench_Loop_Morocco.Bench_Loop_Morocco"),
		TEXT("/Game/Casa/Personnage/AnimsCS/Bench_Exit_Morocco.Bench_Exit_Morocco") };
}

bool ACasaControleur::BancProche(FTransform& Ancre, float Rayon) const
{
	const APawn* P = GetPawn();
	if (!P) return false;
	const FVector Moi = P->GetActorLocation();
	float Meilleur = Rayon;
	bool bTrouve = false;
	for (TActorIterator<ACasaInstances> It(GetWorld()); It; ++It)
	{
		TArray<UHierarchicalInstancedStaticMeshComponent*> Hs; It->GetComponents(Hs);
		for (UHierarchicalInstancedStaticMeshComponent* H : Hs)
		{
			const UStaticMesh* M = H->GetStaticMesh();
			if (!M || !M->GetName().Contains(TEXT("1wb9wup"))) continue;   // assise + dossier (6ogevq = pieds, même place)
			for (int32 i = 0; i < H->GetInstanceCount(); ++i)
			{
				FTransform T; H->GetInstanceTransform(i, T, true);
				const FVector Assise = T.TransformPosition(CentreAssiseBanc);
				const float D = FVector::Dist2D(Assise, Moi);
				if (D >= Meilleur || FMath::Abs(Assise.Z - Moi.Z) > 200.f) continue;
				// repère de l'animation : origine sur l'assise au sol, +Y vers l'avant du banc
				const FVector Avant = T.TransformVectorNoScale(AvantBanc).GetSafeNormal2D();
				const FRotator R(0.f, Avant.Rotation().Yaw - 90.f, 0.f);   // +Y de l'animation = Avant
				Ancre = FTransform(R, Assise);   // origine du maillage au sol ; l'assise plus haute est rattrapée en s'asseyant (PasBanc)
				Meilleur = D; bTrouve = true;
			}
		}
	}
	return bTrouve;
}

bool ACasaControleur::AnimsBanc()
{
	if (!bGasp) return false;
	if (SeqBanc.Num() == 5) return true;
	SeqBanc.Reset();
	for (const TCHAR* C : CheminsBanc)
	{
		UAnimSequence* S = LoadObject<UAnimSequence>(nullptr, C);
		if (!S) { SeqBanc.Reset(); return false; }
		SeqBanc.Add(S);
	}
	return true;
}

// E : s'asseoir (banc à moins de 1,6 m) ou se lever
bool ACasaControleur::ToucheBanc()
{
	ACharacter* Ch = Cast<ACharacter>(GetPawn());
	if (!Ch || Entree != EEntree::Aucune || !AnimsBanc()) return false;
	if (Banc == EBanc::Assis) { Banc = EBanc::Leve; TempsBanc = 0.f; DebutBanc = 0.f; DecalageBanc = FVector::ZeroVector; return true; }
	if (Banc != EBanc::Aucun) return true;
	FTransform A;
	if (!BancProche(A, 200.f)) return false;
	AncreBanc = A;
	// côté d'arrivée dans le repère de l'animation (+Y = devant le banc)
	const FVector Pied = Ch->GetActorLocation() - FVector(0, 0, Ch->GetCapsuleComponent()->GetScaledCapsuleHalfHeight());
	const FVector L = A.InverseTransformPosition(Pied);
	VarianteBanc = L.Y >= FMath::Abs(L.X) ? 0 : (L.X < 0 ? 1 : 2);
	const float (*Table)[5] = VarianteBanc == 0 ? CS_Bench_Enter_C : VarianteBanc == 1 ? CS_Bench_Enter_L : CS_Bench_Enter_R;
	const int32 N = VarianteBanc == 0 ? CS_Bench_Enter_C_N : VarianteBanc == 1 ? CS_Bench_Enter_L_N : CS_Bench_Enter_R_N;
	// on commence l'animation là où elle passe à notre distance du banc
	const float Dist = FVector2D(L.X, L.Y).Size();
	int32 I = 0;
	while (I < N - 1 && FVector2D(Table[I][0], Table[I][1]).Size() > Dist) ++I;
	DebutBanc = I / 30.f; TempsBanc = DebutBanc;
	DecalageBanc = Pied - A.TransformPosition(FVector(Table[I][0], Table[I][1], 0.f)); DecalageBanc.Z = 0.f;
	Ch->GetCharacterMovement()->StopMovementImmediately();
	Ch->GetCharacterMovement()->DisableMovement();
	Ch->SetActorEnableCollision(false);
	SetIgnoreMoveInput(true);
	USkeletalMeshComponent* C = Corps(Ch);
	C->SetUsingAbsoluteLocation(true); C->SetUsingAbsoluteRotation(true);
	Banc = EBanc::Assoit;
	return true;
}

void ACasaControleur::PasBanc(float Dt)
{
	ACharacter* Ch = Cast<ACharacter>(GetPawn());
	if (Banc == EBanc::Aucun || !Ch || SeqBanc.Num() != 5) { Banc = EBanc::Aucun; return; }
	Dt = FMath::Clamp(Dt, 0.f, 0.05f);
	TempsBanc += Dt;
	UCasaAnimPersonnage* An = Cast<UCasaAnimPersonnage>(Corps(Ch)->GetAnimInstance());
	if (!An) return;
	// se lever en bougeant
	if (Banc == EBanc::Assis && (IsInputKeyDown(EKeys::Z) || IsInputKeyDown(EKeys::W) || IsInputKeyDown(EKeys::S) || IsInputKeyDown(EKeys::Q) || IsInputKeyDown(EKeys::A) || IsInputKeyDown(EKeys::D)))
	{ Banc = EBanc::Leve; TempsBanc = 0.f; DebutBanc = 0.f; DecalageBanc = FVector::ZeroVector; }
	const float (*Table)[5]; int32 N; UAnimSequence* Seq;
	switch (Banc)
	{
	case EBanc::Assoit:
		Table = VarianteBanc == 0 ? CS_Bench_Enter_C : VarianteBanc == 1 ? CS_Bench_Enter_L : CS_Bench_Enter_R;
		N = VarianteBanc == 0 ? CS_Bench_Enter_C_N : VarianteBanc == 1 ? CS_Bench_Enter_L_N : CS_Bench_Enter_R_N;
		Seq = SeqBanc[VarianteBanc]; break;
	case EBanc::Assis: Table = CS_Bench_Loop; N = CS_Bench_Loop_N; Seq = SeqBanc[3]; break;
	default: Table = CS_Bench_Exit; N = CS_Bench_Exit_N; Seq = SeqBanc[4]; break;
	}
	const float Duree = (float)Seq->GetPlayLength();
	const float T = Banc == EBanc::Assis ? FMath::Fmod(TempsBanc, Duree) : FMath::Min(TempsBanc, Duree);
	const FEchB S = EchB(Table, N, T);
	const FVector Ecart = DecalageBanc * (1.f - DouxB((T - DebutBanc) / .6f));
	// assise plus haute que celle d'Epic : on monte le corps à mesure qu'on s'assoit (fin de l'entrée), on le redescend en se levant
	const float Assis = Banc == EBanc::Assis ? 1.f : Banc == EBanc::Assoit ? DouxB((T - (Duree - 1.6f)) / 1.2f) : 1.f - DouxB((T - .6f) / 1.2f);
	const FVector Haut(0, 0, (HauteurAssiseBanc - HanchesAssisBanc) * Assis);
	Corps(Ch)->SetWorldLocationAndRotation(AncreBanc.GetLocation() + Ecart + Haut, AncreBanc.GetRotation());
	An->PoseEntree.bActif = false; An->PoseEntree.Sequence = Seq; An->PoseEntree.bBoucle = false; An->PoseEntree.TempsSequence = T;
	const float Demi = Ch->GetCapsuleComponent()->GetScaledCapsuleHalfHeight();
	const FVector Racine = AncreBanc.TransformPosition(FVector(S.X, S.Y, 0.f)) + Ecart;
	const FVector Sol = Racine;
	const float Lacet = AncreBanc.Rotator().Yaw + S.Lacet + 90.f;
	Ch->SetActorLocationAndRotation(Sol + FVector(0, 0, Demi), FRotator(0.f, Lacet, 0.f));
	if (Banc == EBanc::Assoit && TempsBanc >= Duree) { Banc = EBanc::Assis; TempsBanc = 0.f; }
	else if (Banc == EBanc::Leve && TempsBanc >= Duree)
	{
		USkeletalMeshComponent* C = Corps(Ch);
		C->SetUsingAbsoluteLocation(false); C->SetUsingAbsoluteRotation(false); C->SetRelativeTransform(FTransform::Identity);
		An->PoseEntree.Sequence = nullptr;
		Ch->SetActorEnableCollision(true);
		Ch->GetCharacterMovement()->SetMovementMode(MOVE_Walking);
		SetIgnoreMoveInput(false);
		Banc = EBanc::Aucun;
	}
}

// essai automatique des bancs (-CasaTestBanc) : à côté du banc le plus proche, on s'assoit, on reste, on se lève
void ACasaControleur::EssaiBanc(float Dt)
{
	static float T = 0.f; static int32 Etape = 0; static float Prochaine = 0.f;
	T += Dt;
	ACharacter* Ch = Cast<ACharacter>(GetPawn());
	if (!Ch) return;
	if (Etape == 0 && T > 8.f)
	{
		FTransform A;
		if (!BancProche(A, 20000.f)) { if (T > 20.f) { UE_LOG(LogTemp, Display, TEXT("[banc] aucun banc")); ConsoleCommand(TEXT("quit")); } return; }
		const FVector P = A.TransformPosition(FVector(40.f, 120.f, 0.f));
		Ch->SetActorLocation(P + FVector(0, 0, Ch->GetCapsuleComponent()->GetScaledCapsuleHalfHeight() + 5.f));
		Ch->SetActorRotation(FRotator(0.f, (A.GetLocation() - P).Rotation().Yaw, 0.f));
		ACameraActor* C = GetWorld()->SpawnActor<ACameraActor>();
		const FVector Cam = A.TransformPosition(FVector(330.f, 330.f, 160.f));
		C->SetActorLocationAndRotation(Cam, (A.GetLocation() + FVector(0, 0, 70.f) - Cam).Rotation());
		SetViewTarget(C);
		UE_LOG(LogTemp, Display, TEXT("[banc] banc en %s"), *A.GetLocation().ToString());
		Etape = 1; T = 0.f;
	}
	if (Etape == 1 && T > 2.f) { const bool b = ToucheBanc(); UE_LOG(LogTemp, Display, TEXT("[banc] s'asseoir : %d (variante %d, début %.2f s)"), b, VarianteBanc, DebutBanc); Etape = 2; T = 0.f; }
	if (Etape >= 2 && T >= Prochaine) { ConsoleCommand(TEXT("Shot")); Prochaine = T + 0.6f; }
	if (Etape == 2 && Banc == EBanc::Assis && T > 1.f) { Etape = 3; T = 0.f; Prochaine = 0.f; }
	if (Etape == 3 && T > 3.f) { ToucheBanc(); Etape = 4; T = 0.f; Prochaine = 0.f; }
	if (Etape == 4 && Banc == EBanc::Aucun) { Etape = 5; T = 0.f; }
	if (Etape == 5 && T > 1.5f) ConsoleCommand(TEXT("quit"));
	if (T > 30.f) ConsoleCommand(TEXT("quit"));
}

// essai des piétons (-CasaTestPietons) : la caméra cadre tour à tour les piétons les plus proches (3 vues chacun)
void ACasaControleur::EssaiPietons(float Dt)
{
	static float T = 0.f; static int32 N = 0; static float Prochaine = 15.f;
	static TWeakObjectPtr<ACameraActor> Cam;
	T += Dt;
	if (T < Prochaine) return;
	TArray<AActor*> Tous;
	for (TActorIterator<AActor> It(GetWorld()); It; ++It) if (It->GetClass()->GetName() == TEXT("CasaPieton")) Tous.Add(*It);
	const FVector Moi = GetPawn() ? GetPawn()->GetActorLocation() : FVector::ZeroVector;
	Tous.Sort([&](const AActor& A, const AActor& B) { return FVector::DistSquared(A.GetActorLocation(), Moi) < FVector::DistSquared(B.GetActorLocation(), Moi); });
	const int32 Qui = N / 3;
	if (Qui >= 6 || Tous.Num() == 0) { if (T > 60.f || Qui >= 6) ConsoleCommand(TEXT("quit")); Prochaine = T + 1.f; return; }
	AActor* P = Tous[FMath::Min(Qui * 3, Tous.Num() - 1)];
	if (!Cam.IsValid()) { Cam = GetWorld()->SpawnActor<ACameraActor>(); Cam->GetCameraComponent()->SetConstraintAspectRatio(false); }
	const FVector Av = P->GetActorForwardVector();
	const FVector Pos = P->GetActorLocation() + Av * (N % 3 == 0 ? 400.f : 250.f) + P->GetActorRightVector() * (N % 3 == 1 ? 150.f : 0.f) + FVector(0, 0, N % 3 == 2 ? 20.f : 60.f);
	Cam->SetActorLocationAndRotation(Pos, (P->GetActorLocation() + FVector(0, 0, N % 3 == 2 ? 60.f : 20.f) - Pos).Rotation());
	SetViewTarget(Cam.Get());
	if (N > 0) ConsoleCommand(TEXT("Shot"));
	++N; Prochaine = T + 0.6f;
}
