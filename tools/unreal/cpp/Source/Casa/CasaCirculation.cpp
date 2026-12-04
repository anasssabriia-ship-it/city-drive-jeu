#include "CasaCirculation.h"
#include "CasaTram.h"
#include "Components/StaticMeshComponent.h"
#include "Components/BoxComponent.h"
#include "Engine/StaticMesh.h"
#include "Kismet/GameplayStatics.h"
#include "Sound/SoundBase.h"
#include "GameFramework/PlayerController.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
#include "CasaLecture.h"
#include "CasaPietons.h"
#include "CasaVoiture.h"
#include "CasaLumiere.h"
#include "CasaInterfaces.h"
#include "EngineUtils.h"
#include "Engine/StaticMeshActor.h"
#include "Misc/CommandLine.h"
#include "Algo/BinarySearch.h"
#include "Dom/JsonObject.h"
#include "Serialization/JsonReader.h"
#include "Serialization/JsonSerializer.h"

namespace
{
	constexpr int32 NOMBRE = 35, GAREES = 14;   // (2026-11-28) densite fluide d'origine (60+ FPS stables)
	constexpr float APPARITION_MIN = 120.f, APPARITION_MAX = 300.f, DISPARITION = 380.f;   // m
	constexpr float GARE_MIN = 30.f, GARE_MAX = 180.f;
	constexpr float V_PRINCIPAL = 50.f / 3.6f, V_SECONDAIRE = 32.f / 3.6f;               // m/s
	constexpr float ACCEL = 2.2f, FREIN = 3.5f, ECART = 3.5f, TEMPS = 1.3f;              // IDM (traffic.js)
	constexpr float CASE = 100.f;
	// modèles (voitures_trafic.py) et poids du tirage (main.js : petit taxi 3,5, grand taxi 2, les autres 1)
	struct FModeleDef { const TCHAR* Nom; float Poids; float Lacet; };   // Lacet : avant du modèle (+Y -> -90°)
	const FModeleDef Defs[] = {
		{ TEXT("petit_taxi"), 3.5f, -90.f }, { TEXT("grand_taxi"), 2.f, -90.f }, { TEXT("s600"), 1.f, 90.f },
		{ TEXT("tesla_model_s"), 1.f, -90.f }, { TEXT("ferrari_ff"), 1.f, -90.f }, { TEXT("lamborghini_gallardo"), 1.f, -90.f },
		{ TEXT("aventador"), 1.f, -90.f }, { TEXT("car_lite"), 1.f, 0.f },
		// (2026-11-16) pack de Codex (tools/trafic_pack : avant vers +X)
		{ TEXT("bmw_m8"), 1.f, 0.f }, { TEXT("mercedes_a45"), 1.f, 0.f }, { TEXT("honda_civic"), 1.f, 0.f }, { TEXT("ford_fusion"), 1.f, 0.f },
		{ TEXT("mercedes_cls55"), 1.f, 0.f }, { TEXT("lada_jigouli"), 1.f, 0.f }, { TEXT("alfa_romeo_sz"), .7f, 0.f }, { TEXT("camaro_1970"), .7f, 0.f },
		{ TEXT("mercedes_190e_evo2"), 1.f, 0.f },
		// (2026-11-16, l'utilisateur : le pack City Sample d'Epic) « cs:<dossier> » : maillages statiques de /Game/Vehicle (avant +X)
		{ TEXT("cs:vehCar_vehicle02"), 1.f, 0.f }, { TEXT("cs:vehCar_vehicle03"), 1.f, 0.f }, { TEXT("cs:vehCar_vehicle05"), 1.f, 0.f },
		{ TEXT("cs:vehCar_vehicle06"), 1.f, 0.f }, { TEXT("cs:vehCar_vehicle07"), 1.f, 0.f }, { TEXT("cs:vehCar_vehicle12"), 1.f, 0.f },
		{ TEXT("cs:vehCar_vehicle13"), 1.f, 0.f }, { TEXT("cs:vehVan_vehicle01"), .6f, 0.f }, { TEXT("cs:vehVan_vehicle09"), .6f, 0.f },
		{ TEXT("cs:vehTruck_vehicle04"), .35f, 0.f }, { TEXT("cs:vehTruck_vehicle08"), .35f, 0.f }, { TEXT("cs:vehTruck_vehicle11"), .25f, 0.f },
		{ TEXT("cs:vehBus_vehicle10"), .3f, 0.f },
		// (2026-11-30) Casabus (tools/bus_casa, voitures_trafic.py : avant +X), seulement sur les grands axes (Apparaitre)
		{ TEXT("casabus"), 1.5f, 0.f } };
	bool EstBus(const TCHAR* Nom) { return FCString::Strstr(Nom, TEXT("bus")) != nullptr; }
	// City Sample : carrosserie sans roues (sinon le maillage complet, roues fixes) ; roues placées dans le repère de la voiture
	FString CheminCS(const TCHAR* Nom, const TCHAR* Piece)
	{
		const FString V = FString(Nom).Mid(3);
		return FString::Printf(TEXT("/Game/Casa/Trafic/CitySample/%s/%s%s.%s%s"), *V, Piece, *V, Piece, *V);
	}
}

ACasaCirculation::ACasaCirculation()
{
	PrimaryActorTick.bCanEverTick = true;
	RootComponent = CreateDefaultSubobject<USceneComponent>(TEXT("Racine"));
	Hasard.Initialize(99);
}

bool ACasaCirculation::Charger(const FString& Fichier)
{
	TArray<uint8> D;
	if (!FFileHelper::LoadFileToArray(D, *Fichier) || D.Num() < 12 || FMemory::Memcmp(D.GetData(), "CASR", 4) != 0) return false;
	FCasaLecture Lecture(D); Lecture.Position = 4;
	auto Lire = [&](void* Dest, int64 N) { Lecture.Lire(Dest, N); };
	uint32 NN, NT; Lire(&NN, 4); Lire(&NT, 4);
	if (!Lecture.Exiger(NN <= 1000000 && NT <= 1000000 && int64(NN) * 8 + int64(NT) * 16 <= Lecture.Reste())) return false;
	Noeuds.SetNum(NN);
	for (uint32 i = 0; i < NN; ++i) { float XZ[2]; Lire(XZ, 8); Noeuds[i].P = FVector2D(XZ[0], XZ[1]); }
	Troncons.Reserve(NT);
	for (uint32 i = 0; i < NT; ++i)
	{
		FTroncon T; uint32 A, B; float L; uint8 Pr, SU; uint16 N;
		Lire(&A, 4); Lire(&B, 4); Lire(&L, 4); Lire(&Pr, 1); Lire(&SU, 1); Lire(&N, 2);
		if (!Lecture.Exiger(A < NN && B < NN && int64(N) * 8 <= Lecture.Reste())) { Troncons.Reset(); Noeuds.Reset(); Grille.Reset(); return false; }
		T.A = A; T.B = B; T.Largeur = L; T.bPrincipal = Pr != 0; T.bSensUnique = SU != 0;
		T.Pts.SetNum(N); T.Cumul.SetNum(N);
		for (uint16 k = 0; k < N; ++k) { float XZ[2]; Lire(XZ, 8); T.Pts[k] = FVector2D(XZ[0], XZ[1]); }
		Lisser(T.Pts); T.Cumul.SetNum(T.Pts.Num()); N = uint16(T.Pts.Num());
		for (uint16 k = 1; k < N; ++k) T.Cumul[k] = T.Cumul[k - 1] + FVector2D::Distance(T.Pts[k], T.Pts[k - 1]);
		if (N) T.Cumul[0] = 0;
		T.Longueur = N ? T.Cumul.Last() : 0;
		const int32 Id = Troncons.Add(MoveTemp(T));
		const FTroncon& R = Troncons[Id];
		if (R.Pts.Num() < 2 || R.Longueur <= 1.f || R.Largeur <= 0.f) continue;
		Noeuds[R.A].Troncons.Add(Id); if (R.B != R.A) Noeuds[R.B].Troncons.Add(Id);
		TSet<int64> Vus;
		for (const FVector2D& Q : R.Pts) { const int64 K = Cle(FMath::FloorToInt(Q.X / CASE), FMath::FloorToInt(Q.Y / CASE)); if (!Vus.Contains(K)) { Vus.Add(K); Grille.FindOrAdd(K).Add(Id); } }
	}
	UE_LOG(LogTemp, Display, TEXT("[casa] circulation : %d noeuds, %d tronçons"), Noeuds.Num(), Troncons.Num());
	return true;
}

void ACasaCirculation::BeginPlay()
{
	Super::BeginPlay();
	FString Fichier = FPaths::ProjectDir() / TEXT("Donnees/routes.bin");
	Charger(Fichier);
	ChargerFeux();
	for (const FModeleDef& M : Defs)
	{
		UStaticMesh* SM = nullptr;
		if (FString(M.Nom).StartsWith(TEXT("cs:")))
		{
			const FString V = FString(M.Nom).Mid(3);
			SM = LoadObject<UStaticMesh>(nullptr, *FString::Printf(TEXT("/Game/Casa/Trafic/CitySample/%s/SM_%s_No_Wheel.SM_%s_No_Wheel"), *V, *V, *V));
			if (!SM) SM = LoadObject<UStaticMesh>(nullptr, *FString::Printf(TEXT("/Game/Casa/Trafic/CitySample/%s/SM_%s.SM_%s"), *V, *V, *V));
		}
		else SM = LoadObject<UStaticMesh>(nullptr, *FString::Printf(TEXT("/Game/Casa/Trafic/SM_%s.SM_%s"), M.Nom, M.Nom));
		Modeles.Add(SM); Poids.Add(SM ? M.Poids : 0.f);
	}
	// (2026-11-13) roues séparées (voitures_trafic.py) : centres dans le repère du Static Mesh, tournent avec la distance
	TSharedPtr<FJsonObject> InfosRoues; FString Texte;
	if (FFileHelper::LoadFileToString(Texte, *(FPaths::ProjectDir() / TEXT("Donnees/trafic_roues.json"))))
		FJsonSerializer::Deserialize(TJsonReaderFactory<>::Create(Texte), InfosRoues);
	static const TCHAR* NomsRoues[4] = { TEXT("wheelfl"), TEXT("wheelfr"), TEXT("wheelrl"), TEXT("wheelrr") };
	int32 AvecRoues = 0;
	for (const FModeleDef& M : Defs)
	{
		FRouesModele R;
		const FVector Avant = FRotator(0, -M.Lacet, 0).RotateVector(FVector::XAxisVector);
		R.Axe = FVector::CrossProduct(FVector::ZAxisVector, Avant);   // rouler vers l'avant : le haut de la roue avance
		const TSharedPtr<FJsonObject>* Info = nullptr;
		const bool bInfo = InfosRoues.IsValid() && InfosRoues->TryGetObjectField(M.Nom, Info);
		bool bToutes = bInfo;
		if (bInfo)
		{
			R.Rayon = FMath::Max(10.f, float((*Info)->GetNumberField(TEXT("rayon"))));
			const TArray<TSharedPtr<FJsonValue>>& C = (*Info)->GetArrayField(TEXT("roues"));
			for (int32 k = 0; k < 4; ++k)
				if (C.IsValidIndex(k)) { const TArray<TSharedPtr<FJsonValue>>& P = C[k]->AsArray(); if (P.Num() == 3) R.Centres[k] = FVector(P[0]->AsNumber(), P[1]->AsNumber(), P[2]->AsNumber()); }
		}
		const bool bCS = FString(M.Nom).StartsWith(TEXT("cs:"));
		if (bCS)
		{
			// roues séparées seulement avec la carrosserie sans roues ; centre et rayon d'après les bornes de chaque roue
			static const TCHAR* PiecesCS[4] = { TEXT("SM_Wheel_Front_L_"), TEXT("SM_Wheel_Front_R_"), TEXT("SM_Wheel_Rear_L_"), TEXT("SM_Wheel_Rear_R_") };
			const FString V = FString(M.Nom).Mid(3);
			const bool bSansRoues = LoadObject<UStaticMesh>(nullptr, *FString::Printf(TEXT("/Game/Casa/Trafic/CitySample/%s/SM_%s_No_Wheel.SM_%s_No_Wheel"), *V, *V, *V)) != nullptr;
			bToutes = bSansRoues;
			for (int32 k = 0; k < 4; ++k)
			{
				UStaticMesh* SM = bSansRoues ? LoadObject<UStaticMesh>(nullptr, *CheminCS(M.Nom, PiecesCS[k])) : nullptr;
				ModelesRoues.Add(SM); bToutes &= SM != nullptr;
				if (SM) { const FBox B = SM->GetBoundingBox(); R.Centres[k] = R.Decalage[k] = B.GetCenter(); R.Rayon = FMath::Max(10.f, float(B.GetExtent().Z)); }
			}
		}
		else for (int32 k = 0; k < 4; ++k)
		{
			UStaticMesh* SM = bInfo ? LoadObject<UStaticMesh>(nullptr, *FString::Printf(TEXT("/Game/Casa/Trafic/SM_%s_%s.SM_%s_%s"), M.Nom, NomsRoues[k], M.Nom, NomsRoues[k])) : nullptr;
			ModelesRoues.Add(SM); bToutes &= SM != nullptr;
		}
		if (!bToutes) for (int32 k = 0; k < 4; ++k) ModelesRoues[ModelesRoues.Num() - 4 + k] = nullptr;
		AvecRoues += bToutes;
		// (2026-11-14) la voiture est posée sur son point le plus bas : carrosserie seule, ses roues séparées descendent plus
		// bas (S600 : ~21 cm) -> avant, les voitures étaient enfoncées dans l'asphalte jusqu'aux passages de roue
		const int32 IM = RouesModeles.Num();
		R.Bas = Modeles.IsValidIndex(IM) && Modeles[IM] ? Modeles[IM]->GetBoundingBox().Min.Z : 0.f;
		if (bToutes)
			for (int32 k = 0; k < 4; ++k)
			{
				const UStaticMesh* RM = ModelesRoues[ModelesRoues.Num() - 4 + k];
				R.Bas = FMath::Min(R.Bas, R.Centres[k].Z + (RM ? float(RM->GetBoundingBox().Min.Z) : -R.Rayon));
			}
		RouesModeles.Add(R);
	}
	UE_LOG(LogTemp, Display, TEXT("[casa] circulation : %d modèles sur %d avec roues tournantes"), AvecRoues, Modeles.Num());
	Recenser(TEXT("début"));
	ChargerParking();
	SonKlaxonIA = LoadObject<USoundBase>(nullptr, TEXT("/Game/Audio/MetaSounds/NPC/sfx_NPC_VehHorn_Hatchback_Meta.sfx_NPC_VehHorn_Hatchback_Meta"));
	if (!SonKlaxonIA) SonKlaxonIA = LoadObject<USoundBase>(nullptr, TEXT("/Game/Audio/SoundWaves/Ambient/Horns/VEH_SEDAN_Horn_B_002.VEH_SEDAN_Horn_B_002"));
	// (2026-11-29) Feux emissifs nuit sur le trafic (0 lumiere dynamique : reflets dans les flaques + bloom ACES)
	MeshFeuCube = LoadObject<UStaticMesh>(nullptr, TEXT("/Engine/BasicShapes/Cube.Cube"));
	MatFeuAvant = LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/Casa/Effets/M_Casa_FeuAvant.M_Casa_FeuAvant"));
	MatFeuArriere = LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/Casa/Effets/M_Casa_FeuArriere.M_Casa_FeuArriere"));
}

float ACasaCirculation::Voie(const FTroncon& T) const
{
	// trafficLanes.js laneOffset (sans la correction des virages serrés)
	const float Chaussee = T.Largeur / (T.bSensUnique ? 1.f : 2.f);
	const int32 Voies = FMath::Max(1, FMath::FloorToInt((Chaussee + 0.15f) / 3.f));
	const float Large = Chaussee / Voies;
	return T.Largeur / 2.f - Large / 2.f - (Voies >= 3 ? Large : 0.f) - (T.bSensUnique ? T.Largeur / 2.f : 0.f) * 0.f;
}

void ACasaCirculation::Point(const FTroncon& T, float S, int32 Sens, float Decalage, FVector2D& P, FVector2D& Dir) const
{
	const float D = Sens > 0 ? S : T.Longueur - S;
	int32 k = FMath::Clamp(int32(Algo::LowerBound(T.Cumul, D)), 1, T.Pts.Num() - 1);   // premier Cumul >= D
	const float L = FMath::Max(T.Cumul[k] - T.Cumul[k - 1], 0.001f);
	const float a = FMath::Clamp((D - T.Cumul[k - 1]) / L, 0.f, 1.f);
	P = FMath::Lerp(T.Pts[k - 1], T.Pts[k], a);
	Dir = (T.Pts[k] - T.Pts[k - 1]).GetSafeNormal() * float(Sens);
	// à droite du sens de marche (repère du jeu x, z ; vu d'en haut dans Unreal, X, Y)
	const FVector2D Droite(-Dir.Y, Dir.X);
	P += Droite * Decalage;
}

// (2026-11-13) les tronçons sont des lignes brisées : les voitures prenaient chaque angle d'un coup (et le décalage de voie
// sautait à chaque sommet). Rééchantillonnage tous les 2 m puis lissage (extrémités fixes, raccord des carrefours intact).
void ACasaCirculation::Lisser(TArray<FVector2D>& Pts)
{
	if (Pts.Num() < 3) return;
	TArray<FVector2D> R; R.Add(Pts[0]);
	for (int32 k = 1; k < Pts.Num(); ++k)
	{
		const FVector2D A = Pts[k - 1], B = Pts[k]; const int32 n = FMath::Max(1, FMath::CeilToInt(FVector2D::Distance(A, B) / 2.f));
		for (int32 i = 1; i <= n; ++i) R.Add(FMath::Lerp(A, B, float(i) / n));
	}
	if (R.Num() > 4000) { Pts = MoveTemp(R); return; }
	for (int32 Passe = 0; Passe < 6; ++Passe)
	{
		TArray<FVector2D> S = R;
		for (int32 k = 1; k < R.Num() - 1; ++k) S[k] = R[k] * .5f + (R[k - 1] + R[k + 1]) * .25f;
		R = MoveTemp(S);
	}
	Pts = MoveTemp(R);
}

void ACasaCirculation::PointSur(const FVoiture& V, float Delta, FVector2D& P) const
{
	FVector2D D; const FTroncon& T = Troncons[V.Troncon];
	auto Suite = [&](float Reste)
	{
		const FTroncon& U = Troncons[V.Suivant];
		Point(U, FMath::Min(U.Longueur, V.FinVirage + Reste), V.SensSuivant, Voie(U), P, D);
	};
	if (V.bVirage)
	{
		const float d = V.DistanceVirage + Delta;
		if (d < 0) Point(T, FMath::Max(0.f, V.DebutVirage + d), V.Sens, Voie(T), P, D);
		else if (d <= V.Courbe.Longueur) V.Courbe.Point(d, P, D);
		else Suite(d - V.Courbe.Longueur);
		return;
	}
	const float s = V.S + Delta;
	if (V.Suivant >= 0 && s > V.DebutVirage)
	{
		const float d = s - V.DebutVirage;
		if (d <= V.Courbe.Longueur) V.Courbe.Point(d, P, D); else Suite(d - V.Courbe.Longueur);
		return;
	}
	Point(T, FMath::Clamp(s, 0.f, T.Longueur), V.Sens, Voie(T), P, D);
}

float ACasaCirculation::SolEn(const FVector2D& P, float Defaut) const
{
	FHitResult H; FCollisionQueryParams Q(NAME_None, true);
	Q.AddIgnoredActor(this);
	const FVector X(P.X * 100.f, P.Y * 100.f, 0.f);
	if (GetWorld()->LineTraceSingleByChannel(H, X + FVector(0, 0, 1500.f), X - FVector(0, 0, 1500.f), ECC_Visibility, Q)) return H.ImpactPoint.Z;
	Q.bTraceComplex = false;
    if (GetWorld()->LineTraceSingleByChannel(H, X + FVector(0, 0, 1500.f), X - FVector(0, 0, 1500.f), ECC_Visibility, Q)) return H.ImpactPoint.Z;
	return Defaut;
}

bool ACasaCirculation::Apparaitre(const FVector2D& Joueur, bool bGaree, int32 Fixe)
{
	const float Rmin = bGaree ? GARE_MIN : APPARITION_MIN, Rmax = bGaree ? GARE_MAX : APPARITION_MAX;
	const bool bFixe = PlacesFixes.IsValidIndex(Fixe) && Troncons.Num() > 0;   // (2026-11-30) place fixe (parking Megarama)
	for (int32 essai = 0; essai < (bFixe ? 1 : 12); ++essai)
	{
		int32 Id = 0;
		if (!bFixe)
		{
			const float Ang = Hasard.FRand() * 2.f * PI, R = Hasard.FRandRange(Rmin, Rmax);
			const FVector2D C = Joueur + FVector2D(FMath::Cos(Ang), FMath::Sin(Ang)) * R;
			const TArray<int32>* Liste = Grille.Find(Cle(FMath::FloorToInt(C.X / CASE), FMath::FloorToInt(C.Y / CASE)));
			if (!Liste || Liste->Num() == 0) continue;
			Id = (*Liste)[Hasard.RandRange(0, Liste->Num() - 1)];
		}
		const FTroncon& T = Troncons[Id];
		if (!bFixe && (T.Longueur < 25.f || TronconsObstrues.Contains(Id))) continue;
		if (!bFixe && bGaree && (T.Largeur < 8.f || T.bPrincipal)) continue;
		FVoiture V; V.Id = ProchainId++; V.Troncon = Id; V.bGaree = bGaree;
		V.Sens = T.bSensUnique ? 1 : (Hasard.FRand() < 0.5f ? 1 : -1);
		V.S = Hasard.FRandRange(5.f, FMath::Max(5.f, T.Longueur - 5.f));
		// trop près d'une autre voiture ?
		FVector2D P, Dir; Point(T, V.S, V.Sens, bGaree ? T.Largeur / 2.f - 1.1f : Voie(T), P, Dir);
		if (bFixe) { P = V.PFixe = PlacesFixes[Fixe].P; Dir = V.DFixe = PlacesFixes[Fixe].D; V.PlaceFixe = Fixe; }
		bool Libre = true;
		for (const FVoiture& O : Voitures) if (O.Corps && FVector2D::Distance(FVector2D(O.Corps->GetComponentLocation()) / 100.f, P) < (bFixe ? 2.f : 10.f)) { Libre = false; break; }
		if (!Libre) continue;
		// modèle, tiré selon les poids
		float Total = 0; for (float w : Poids) Total += w;
		int32 m = 0;
		for (int32 tirage = 0; tirage < 4; ++tirage)   // (2026-11-30) bus : grands axes seulement, sinon on retire
		{
			float t = Hasard.FRand() * Total; m = 0;
			for (; m < Poids.Num() - 1; ++m) { if (t < Poids[m]) break; t -= Poids[m]; }
			if (!EstBus(Defs[m].Nom) || (!bGaree && T.bPrincipal)) break;
		}
		if (bFixe) m = PlacesFixes[Fixe].IndexModele;
		else if (EstBus(Defs[m].Nom) && (bGaree || !T.bPrincipal)) continue;
		if (!Modeles.IsValidIndex(m) || !Modeles[m]) continue;
		V.Modele = m;
		const FBox BornesModele = Modeles[m]->GetBoundingBox();
		const FVector Demi = BornesModele.GetExtent();
		const bool AxeLongEnY = FMath::Abs(Defs[m].Lacet) > 45.f; // les imports orient?s +Y sont corrig?s par le lacet du mod?le
		V.DemiLongueur = FMath::Max(60.f, AxeLongEnY ? Demi.Y : Demi.X);
		V.DemiLargeur = FMath::Max(45.f, AxeLongEnY ? Demi.X : Demi.Y);
		V.DemiHauteur = FMath::Max(40.f, Demi.Z);
		V.CentreCollisionZ = BornesModele.GetCenter().Z;
		V.Z = SolEn(P, -10000.f);
        if (V.Z < -1500.f || V.Z > 250.f) continue;
        V.Z += 2.f - RouesModeles[m].Bas;
        V.ZAttente = V.Z;
        const FRotator Rotation(0, FMath::RadiansToDegrees(FMath::Atan2(Dir.Y, Dir.X)), 0);
        FCollisionQueryParams Placement;
        if (!bFixe && GetWorld()->OverlapAnyTestByObjectType(FVector(P.X * 100, P.Y * 100, V.Z + V.CentreCollisionZ), Rotation.Quaternion(), FCollisionObjectQueryParams(ECC_WorldStatic), FCollisionShape::MakeBox(FVector(V.DemiLongueur, V.DemiLargeur, V.DemiHauteur)), Placement)) continue;
		V.Vitesse = bGaree ? 0.f : (T.bPrincipal ? V_PRINCIPAL : V_SECONDAIRE) * 0.6f;
		UStaticMeshComponent* SMC = NewObject<UStaticMeshComponent>(this);
		SMC->SetStaticMesh(Modeles[m]);
		SMC->SetMobility(EComponentMobility::Movable);
		SMC->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		V.Couleur = FCasaFicheVoiture::CouleurAuHasard(FString(Defs[m].Nom), Hasard);
		SMC->SetupAttachment(RootComponent);
		// Le premier placement ne doit pas balayer 300 m depuis l'origine (0,0,0).
        SMC->SetWorldLocationAndRotation(FVector(P.X * 100, P.Y * 100, V.Z), FRotator(0, Rotation.Yaw + Defs[m].Lacet, 0));
        SMC->RegisterComponent();
        CasaPeindre(SMC, V.Couleur);
		V.Corps = SMC; Composants.Add(SMC);
		for (int32 k = 0; k < 4; ++k)
			if (UStaticMesh* RM = ModelesRoues.IsValidIndex(m * 4 + k) ? ModelesRoues[m * 4 + k].Get() : nullptr)
			{
				UStaticMeshComponent* Roue = NewObject<UStaticMeshComponent>(this);
				Roue->SetStaticMesh(RM);
				Roue->SetMobility(EComponentMobility::Movable);
				Roue->SetCollisionEnabled(ECollisionEnabled::NoCollision);
				Roue->SetupAttachment(SMC);
				Roue->SetRelativeLocation(RouesModeles[m].Centres[k] - RouesModeles[m].Decalage[k]);   // (City Sample : maillage déjà placé)
				Roue->RegisterComponent();
				V.Roues[k] = Roue; Composants.Add(Roue);
			}
        UBoxComponent* Boite = NewObject<UBoxComponent>(this);
        Boite->SetBoxExtent(FVector(V.DemiLongueur, V.DemiLargeur, V.DemiHauteur));
        Boite->SetCollisionProfileName(TEXT("BlockAll"));
        // (2026-11-21) Un pieton ragdollise est un PhysicsBody (profile Ragdoll). La boite
        // BlockAll est un WorldStatic : sans cette ligne, le sweep de la voiture heurte le
        // maillage ragdollise sur le canal WorldStatic et la circulation s'arrete dessus
        // (les surcharges de profile sur WorldDynamic n'y changent rien). Ignorer seulement
        // PhysicsBody laisse le decor, les autres vehicules et le joueur bloquants.
        Boite->SetCollisionResponseToChannel(ECC_PhysicsBody, ECR_Ignore);
        Boite->SetMobility(EComponentMobility::Movable);
        Boite->SetupAttachment(RootComponent);
        Boite->SetWorldLocationAndRotation(FVector(P.X * 100, P.Y * 100, V.Z + V.CentreCollisionZ), Rotation);
        Boite->RegisterComponent(); V.Collision = Boite; CollisionsVoitures.Add(Boite);
		// (2026-11-29) Phares avant & feux arriere emissifs attaches a la boite orientee +X (allumes automatiquement la nuit)
		if (!bGaree && MeshFeuCube && MatFeuAvant && MatFeuArriere)
		{
			const float XAv = V.DemiLongueur - 4.f, XAr = -V.DemiLongueur + 4.f;
			const float YLat = V.DemiLargeur * 0.68f, ZFeu = -V.DemiHauteur * 0.15f;
			const FVector PosF[4] = { {XAv, -YLat, ZFeu}, {XAv, YLat, ZFeu}, {XAr, -YLat, ZFeu + 6.f}, {XAr, YLat, ZFeu + 6.f} };
			for (int32 f = 0; f < 4; ++f)
			{
				UStaticMeshComponent* F = NewObject<UStaticMeshComponent>(this);
				F->SetStaticMesh(MeshFeuCube);
				F->SetMaterial(0, f < 2 ? MatFeuAvant.Get() : MatFeuArriere.Get());
				F->SetMobility(EComponentMobility::Movable);
				F->SetCollisionEnabled(ECollisionEnabled::NoCollision);
				F->SetCastShadow(false);
				F->SetCachedMaxDrawDistance(22000.f);
				F->SetupAttachment(Boite);
				F->SetRelativeLocation(PosF[f]);
				F->SetRelativeScale3D(FVector(0.08f, 0.24f, 0.11f));
				F->SetVisibility(bNuitTrafic);
				F->RegisterComponent();
				V.Feux[f] = F; Composants.Add(F);
			}
		}
		// (2026-11-20, vidéos CodeLikeMe) zone un peu plus grande que la caisse : le piéton
		// réagit avant que la boîte BlockAll ne l'écarte / ne freine la voiture.
		UBoxComponent* Zone = NewObject<UBoxComponent>(this);
		Zone->SetBoxExtent(FVector(V.DemiLongueur + 55.f, V.DemiLargeur + 40.f, V.DemiHauteur + 35.f));
		Zone->SetMobility(EComponentMobility::Movable);
		Zone->SetupAttachment(RootComponent);
		Zone->SetCollisionEnabled(ECollisionEnabled::QueryOnly);
		Zone->SetCollisionObjectType(ECC_GameTraceChannel4);   // (2026-11-21) canal « Heurt » (DefaultEngine.ini)
		Zone->SetCollisionResponseToAllChannels(ECR_Ignore);
		Zone->SetCollisionResponseToChannel(ECC_Pawn, ECR_Overlap);
		Zone->SetGenerateOverlapEvents(true);
		Zone->SetWorldLocationAndRotation(Boite->GetComponentLocation(), Rotation);
		Zone->RegisterComponent();
		Zone->OnComponentBeginOverlap.AddDynamic(this, &ACasaCirculation::DebutHeurtPieton);
		Zone->OnComponentEndOverlap.AddDynamic(this, &ACasaCirculation::FinHeurtPieton);
		V.Heurt = Zone; ZonesHeurt.Add(Zone);
		Voitures.Add(V);
		return true;
	}
	return false;
}

int32 ACasaCirculation::Proches(const FVector& P, float Rayon) const
{
	int32 N = 0;
	for (const FVoiture& V : Voitures) if (V.Collision && FVector::DistSquared2D(V.Collision->GetComponentLocation(), P) < Rayon * Rayon) ++N;
	return N;
}

void ACasaCirculation::CollecterMinimap(const FVector2D& CentreM, float RayonM, TArray<FCasaSegMinimap>& Routes, TArray<FVector2D>& Trafic) const
{
	Routes.Reset();
	Trafic.Reset();
	if (Troncons.IsEmpty()) return;
	const int32 CX0 = FMath::FloorToInt((CentreM.X - RayonM) / CASE);
	const int32 CX1 = FMath::FloorToInt((CentreM.X + RayonM) / CASE);
	const int32 CY0 = FMath::FloorToInt((CentreM.Y - RayonM) / CASE);
	const int32 CY1 = FMath::FloorToInt((CentreM.Y + RayonM) / CASE);
	TSet<int32> Vus;
	const float R2 = FMath::Square(RayonM + 40.f);
	for (int32 CX = CX0; CX <= CX1; ++CX)
		for (int32 CY = CY0; CY <= CY1; ++CY)
			if (const TArray<int32>* Liste = Grille.Find(Cle(CX, CY)))
				for (int32 Id : *Liste)
				{
					if (Vus.Contains(Id) || !Troncons.IsValidIndex(Id)) continue;
					Vus.Add(Id);
					const FTroncon& T = Troncons[Id];
					const int32 N = T.Pts.Num();
					if (N < 2) continue;
					// Pas de 3 sommets (~6 m) : courbes nettes avec 3x moins de traits Canvas
					int32 Prev = 0;
					for (int32 k = 3; k < N; k += 3)
					{
						if (FVector2D::DistSquared(T.Pts[Prev], CentreM) <= R2 || FVector2D::DistSquared(T.Pts[k], CentreM) <= R2)
							Routes.Add({ T.Pts[Prev], T.Pts[k], T.bPrincipal });
						Prev = k;
					}
					if (Prev < N - 1)
						if (FVector2D::DistSquared(T.Pts[Prev], CentreM) <= R2 || FVector2D::DistSquared(T.Pts[N - 1], CentreM) <= R2)
							Routes.Add({ T.Pts[Prev], T.Pts[N - 1], T.bPrincipal });
				}
	const float TR2 = FMath::Square(RayonM);
	for (const FVoiture& V : Voitures)
	{
		if (!V.Corps) continue;
		const FVector2D P = FVector2D(V.Corps->GetComponentLocation()) / 100.f;
		if (FVector2D::DistSquared(P, CentreM) <= TR2) Trafic.Add(P);
	}
}

// (2026-11-20, vidéos CodeLikeMe) même interface que pour la voiture du joueur. La circulation
// stocke la vitesse en m/s et la direction dans l'orientation de la boîte : on convertit en cm/s.
void ACasaCirculation::DebutHeurtPieton(UPrimitiveComponent* Composant, AActor* Autre, UPrimitiveComponent*, int32, bool, const FHitResult&)
{
	ICasaCibleHeurt* Pieton = Cast<ICasaCibleHeurt>(Autre);
	if (!Pieton) return;
	for (const FVoiture& V : Voitures)
		if (V.Heurt == Composant)
		{
			const FVector Position = V.Heurt->GetComponentLocation();
			const FVector Vitesse = V.Heurt->GetForwardVector() * (V.Vitesse * 100.f);
			UE_LOG(LogTemp, Display, TEXT("[heurt-pieton] trafic id=%d %s vitesse=%.0fcm/s"), V.Id, *GetNameSafe(Autre), Vitesse.Size());
			Pieton->OnVehicleHit(this, Position, Vitesse);
			return;
		}
}

void ACasaCirculation::FinHeurtPieton(UPrimitiveComponent* Composant, AActor* Autre, UPrimitiveComponent*, int32)
{
	ICasaCibleHeurt* Pieton = Cast<ICasaCibleHeurt>(Autre);
	if (!Pieton) return;
	for (const FVoiture& V : Voitures)
		if (V.Heurt == Composant) { Pieton->OnVehicleHitEnd(this); return; }
}

bool ACasaCirculation::Prendre(const FVector& Pres, float Rayon, FString& Modele, FTransform& T, float& SolZ, FLinearColor& Couleur, const FString& Seulement)
{
	const TArray<FString> Fiches = FCasaFicheVoiture::Disponibles();
	// (2026-11-30) distance au bord de la boîte de la voiture (avant : à son centre, un bus de 12 m ne se prenait que
	// depuis son milieu) ; Rayon est ramené à l'ancien équivalent pour une voiture (centre à 5 m ~ bord à 3 m)
	int32 Meilleure = -1; float D = Rayon < 1e6f ? FMath::Max(150.f, Rayon - 200.f) : Rayon;
	for (int32 i = 0; i < Voitures.Num(); ++i)
	{
		const FVoiture& V = Voitures[i];
		const FString Fiche = FicheDe(Defs[V.Modele].Nom);
		if (!V.Corps || !V.Collision || !Fiches.Contains(Fiche) || (!Seulement.IsEmpty() && Fiche != Seulement)) continue;
		const FVector L = V.Collision->GetComponentTransform().InverseTransformPositionNoScale(Pres);
		const FVector E = V.Collision->GetUnscaledBoxExtent();
		const float d = FVector2D(FMath::Max(0.f, FMath::Abs(float(L.X)) - float(E.X)), FMath::Max(0.f, FMath::Abs(float(L.Y)) - float(E.Y))).Size();
		if (d < D) { D = d; Meilleure = i; }
	}
	if (Meilleure < 0) return false;
	const FVoiture& V = Voitures[Meilleure];
	Modele = FicheDe(Defs[V.Modele].Nom); Couleur = V.Couleur;
	if (V.PlaceFixe >= 0) PlacesPrises.Add(V.PlaceFixe);   // ne revient pas (la voiture prise reste où le joueur la laisse)
	SolZ = V.Z + RouesModeles[V.Modele].Bas - 2.f;
	const FVector Pos = V.Collision->GetComponentLocation();
	T = FTransform(FRotator(0.f, V.Collision->GetComponentRotation().Yaw, 0.f), FVector(Pos.X, Pos.Y, SolZ));
	UE_LOG(LogTemp, Display, TEXT("[voiture] prise dans la circulation : %s à %.1f m (bord)"), *Modele, D / 100.f);
	Retirer(Meilleure);
	return true;
}

// (2026-11-30) « toutes les voitures conduisibles » : la liste des modèles de la circulation et leur état, dans le journal
void ACasaCirculation::Recenser(const TCHAR* Quand) const
{
	const TArray<FString> Fiches = FCasaFicheVoiture::Disponibles();
	int32 Conduisibles = 0, Charges = 0;
	for (int32 m = 0; m < int32(UE_ARRAY_COUNT(Defs)); ++m)
	{
		int32 EnJeu = 0, Garees = 0;
		for (const FVoiture& V : Voitures) if (V.Modele == m && V.Corps) { ++EnJeu; Garees += V.bGaree; }
		const bool bCharge = Modeles.IsValidIndex(m) && Modeles[m] != nullptr, bFiche = Fiches.Contains(FicheDe(Defs[m].Nom));
		Charges += bCharge; Conduisibles += bCharge && bFiche;
		UE_LOG(LogTemp, Display, TEXT("[voitures] %s : %s maillage=%s fiche=%s conduisible=%s en_jeu=%d (garées %d)"), Quand, Defs[m].Nom,
			bCharge ? TEXT("oui") : TEXT("non"), bFiche ? TEXT("oui") : TEXT("non"), bCharge && bFiche ? TEXT("OUI") : TEXT("NON"), EnJeu, Garees);
	}
	UE_LOG(LogTemp, Display, TEXT("[voitures] %s : %d modèles chargés, %d conduisibles, %d voitures en jeu"), Quand, Charges, Conduisibles, Voitures.Num());
}

// (2026-11-30) parking Megarama (tools/voitures_toutes/parking_megarama.py -> Donnees/parking_fixe.json)
void ACasaCirculation::ChargerParking()
{
	FString Texte; TSharedPtr<FJsonObject> J;
	if (!FFileHelper::LoadFileToString(Texte, *(FPaths::ProjectDir() / TEXT("Donnees/parking_fixe.json"))) ||
		!FJsonSerializer::Deserialize(TJsonReaderFactory<>::Create(Texte), J) || !J.IsValid()) return;
	UStaticMesh* Bache = LoadObject<UStaticMesh>(nullptr, TEXT("/Game/Casa/Trafic/SM_bachee.SM_bachee"));
	if (!Bache) { UE_LOG(LogTemp, Warning, TEXT("[parking] SM_bachee absente : parking Megarama laissé tel quel")); return; }
	J->TryGetStringField(TEXT("masquer"), MaillageFige);
	const TArray<FString> Fiches = FCasaFicheVoiture::Disponibles();
	auto Vec = [](const TSharedPtr<FJsonObject>& O) { const TArray<TSharedPtr<FJsonValue>>& A = O->GetArrayField(TEXT("pos")); return FVector(A[0]->AsNumber(), A[1]->AsNumber(), A[2]->AsNumber()); };
	// modèle de secours (conduisible et chargé) si celui de la place ne l'est pas
	int32 Secours = -1;
	for (int32 m = 0; m < int32(UE_ARRAY_COUNT(Defs)) && Secours < 0; ++m)
		if (Modeles.IsValidIndex(m) && Modeles[m] && Fiches.Contains(FicheDe(Defs[m].Nom)) && !EstBus(Defs[m].Nom)) Secours = m;
	for (const TSharedPtr<FJsonValue>& E : J->GetArrayField(TEXT("voitures")))
	{
		const TSharedPtr<FJsonObject> O = E->AsObject();
		FPlaceFixe F; const FVector Pos = Vec(O); const float Lacet = FMath::DegreesToRadians(float(O->GetNumberField(TEXT("lacet"))));
		F.P = FVector2D(Pos.X, Pos.Y) / 100.f; F.D = FVector2D(FMath::Cos(Lacet), FMath::Sin(Lacet)); F.Modele = O->GetStringField(TEXT("modele"));
		for (int32 m = 0; m < int32(UE_ARRAY_COUNT(Defs)); ++m)
			if (FicheDe(Defs[m].Nom) == F.Modele && Modeles.IsValidIndex(m) && Modeles[m] && Fiches.Contains(F.Modele)) F.IndexModele = m;
		if (F.IndexModele < 0) F.IndexModele = Secours;
		if (F.IndexModele >= 0) PlacesFixes.Add(F);
	}
	for (const TSharedPtr<FJsonValue>& E : J->GetArrayField(TEXT("bachees")))
	{
		const TSharedPtr<FJsonObject> O = E->AsObject();
		UStaticMeshComponent* B = NewObject<UStaticMeshComponent>(this);
		B->SetStaticMesh(Bache);
		B->SetMobility(EComponentMobility::Movable);
		B->SetCollisionProfileName(TEXT("BlockAll"));
		B->SetupAttachment(RootComponent);
		B->SetWorldLocationAndRotation(Vec(O), FRotator(0.f, float(O->GetNumberField(TEXT("lacet"))), 0.f));
		B->RegisterComponent(); Composants.Add(B);
	}
	UE_LOG(LogTemp, Display, TEXT("[parking] Megarama : %d places de voitures conduisibles, bâches posées, maillage figé à masquer : %s"), PlacesFixes.Num(), *MaillageFige);
}

void ACasaCirculation::MajParking(const FVector2D& PJ, double Temps)
{
	if (PlacesFixes.Num() == 0 || Temps < ProchainParking) return;
	ProchainParking = Temps + 1.0;
	float DMin = 1e9f;
	for (const FPlaceFixe& F : PlacesFixes) DMin = FMath::Min(DMin, float(FVector2D::Distance(F.P, PJ)));
	if (DMin > 600.f) return;
	// le maillage figé (World Partition : chargé avec sa cellule) est masqué, sans collision, avant de poser les voitures
	if (!ActeurFige.IsValid())
	{
		for (TActorIterator<AStaticMeshActor> It(GetWorld()); It; ++It)
		{
			const UStaticMeshComponent* C = It->GetStaticMeshComponent();
			if (C && C->GetStaticMesh() && C->GetStaticMesh()->GetName() == MaillageFige) { ActeurFige = *It; break; }
		}
		if (!ActeurFige.IsValid())
		{
			if (!bParkingSignale) { UE_LOG(LogTemp, Display, TEXT("[parking] %s pas (encore) chargé : voitures du parking en attente"), *MaillageFige); bParkingSignale = true; }
			return;
		}
	}
	if (!ActeurFige->IsHidden())
	{
		ActeurFige->SetActorHiddenInGame(true);
		ActeurFige->SetActorEnableCollision(false);
		UE_LOG(LogTemp, Display, TEXT("[parking] %s masqué (%s)"), *MaillageFige, *ActeurFige->GetName());
	}
	if (DMin > 250.f) return;
	TSet<int32> Posees;
	for (const FVoiture& V : Voitures) if (V.PlaceFixe >= 0) Posees.Add(V.PlaceFixe);
	int32 N = 0;
	for (int32 i = 0; i < PlacesFixes.Num() && N < 6; ++i)   // quelques-unes par seconde (pas d'accroc)
		if (!Posees.Contains(i) && !PlacesPrises.Contains(i) && FVector2D::Distance(PlacesFixes[i].P, PJ) < 250.f && Apparaitre(PJ, true, i)) ++N;
}

void ACasaCirculation::Retirer(int32 i)
{
    const int32 Id = Voitures[i].Id;
    for (auto It = Reservations.CreateIterator(); It; ++It) if (It->Value.Voiture == Id) It.RemoveCurrent();
	if (Voitures[i].Collision) { CollisionsVoitures.Remove(Voitures[i].Collision); Voitures[i].Collision->DestroyComponent(); }
	if (Voitures[i].Heurt) { ZonesHeurt.Remove(Voitures[i].Heurt); Voitures[i].Heurt->DestroyComponent(); }
	for (UStaticMeshComponent* Roue : Voitures[i].Roues) if (Roue) { Composants.Remove(Roue); Roue->DestroyComponent(); }
	for (UStaticMeshComponent* Feu : Voitures[i].Feux) if (Feu) { Composants.Remove(Feu); Feu->DestroyComponent(); }
	if (Voitures[i].Corps) { Composants.Remove(Voitures[i].Corps); Voitures[i].Corps->DestroyComponent(); }
	Voitures.RemoveAtSwap(i);
}


void ACasaCirculation::ChargerFeux()
{
    TArray<uint8> D;
    if (!FFileHelper::LoadFileToArray(D, *(FPaths::ProjectDir() / TEXT("Donnees/instances.bin"))) || D.Num() < 12 || FMemory::Memcmp(D.GetData(), "CASI", 4)) return;
    FCasaLecture L(D); L.Position = 4; uint32 Version = 0, N = 0; L.Lire(&Version, 4); L.Lire(&N, 4);
    if (Version != 1 || N > 10000) return;
    TMap<int64, TArray<int32>> GrilleJonctions;
    for (int32 I = 0; I < Noeuds.Num(); ++I) if (Noeuds[I].Troncons.Num() >= 3)
        GrilleJonctions.FindOrAdd(CasaRoute::Case(FMath::FloorToInt(Noeuds[I].P.X / 100), FMath::FloorToInt(Noeuds[I].P.Y / 100))).Add(I);
    for (uint32 I = 0; I < N; ++I)
    {
        const FString Nom = L.Chaine(), Sorte = L.Chaine(); uint32 Nb = 0; L.Lire(&Nb, 4);
        if (!L.Exiger(int64(Nb) * 48 <= L.Reste())) return;
        if (Sorte != TEXT("trafficlight")) { L.Position += int64(Nb) * 48; continue; }
        for (uint32 J = 0; J < Nb; ++J)
        {
            float M[12]; L.Lire(M, sizeof(M)); const FVector2D P(M[9] / 100.f, M[10] / 100.f);
            const int32 X = FMath::FloorToInt(P.X / 100), Y = FMath::FloorToInt(P.Y / 100);
            double Distance = 28 * 28; int32 Meilleur = -1;
            for (int32 Dx = -1; Dx <= 1; ++Dx) for (int32 Dy = -1; Dy <= 1; ++Dy)
                if (const TArray<int32>* Liste = GrilleJonctions.Find(CasaRoute::Case(X + Dx, Y + Dy)))
                    for (int32 K : *Liste) { const double Ecart = FVector2D::DistSquared(P, Noeuds[K].P); if (Ecart < Distance) { Distance = Ecart; Meilleur = K; } }
            if (Meilleur >= 0) Noeuds[Meilleur].bFeux = true;
        }
        break; // poteau et boîtier ont les mêmes placements ; ne pas les compter deux fois
    }
    int32 Compte = 0; for (int32 I = 0; I < Noeuds.Num(); ++I) if (Noeuds[I].bFeux) { ++Compte; NoeudsFeux.Add(I); }
    UE_LOG(LogTemp, Display, TEXT("[circulation] %d carrefours avec feux reperes dans les vrais placements"), Compte);
}

bool ACasaCirculation::Planifier(FVoiture& V)
{
    if (V.Suivant >= 0) return true;
    const FTroncon& T = Troncons[V.Troncon]; const int32 Noeud = V.Sens > 0 ? T.B : T.A;
    FVector2D A, Direction; Point(T, T.Longueur, V.Sens, Voie(T), A, Direction);
    TArray<TPair<int32, float>> Choix, Serres;
    for (int32 Id : Noeuds[Noeud].Troncons)
    {
        if (Id == V.Troncon || TronconsObstrues.Contains(Id)) continue;
        const FTroncon& U = Troncons[Id]; const int32 Sens = U.A == Noeud ? 1 : -1;
        if (U.bSensUnique && Sens < 0) continue;
        FVector2D B, D; Point(U, 0, Sens, Voie(U), B, D);
        const float Cos = FVector2D::DotProduct(Direction, D);
        if (Cos >= -.6f) Choix.Add({ Id * 2 + (Sens > 0 ? 1 : 0), (U.bPrincipal ? 3.f : 1.f) * (1.2f + Cos) });
        else Serres.Add({ Id * 2 + (Sens > 0 ? 1 : 0), 1.f });
    }
    if (Choix.IsEmpty()) Choix = Serres;   // seul un virage serré est permis : on le prend plutôt que de rester planté / faire demi-tour
    if (Choix.IsEmpty())
    {
        if (T.bSensUnique) return false;   // impasse en sens unique (rare : routes_bin.py rend ces pièges à double sens)
        V.Suivant = V.Troncon; V.SensSuivant = -V.Sens;
    }
    else
    {
        float Total = 0; for (const auto& C : Choix) Total += C.Value;
        float Tirage = Hasard.FRand() * Total; int32 K = 0;
        for (; K < Choix.Num() - 1; ++K) { if (Tirage < Choix[K].Value) break; Tirage -= Choix[K].Value; }
        V.Suivant = Choix[K].Key / 2; V.SensSuivant = (Choix[K].Key & 1) ? 1 : -1;
    }
    const FTroncon& U = Troncons[V.Suivant];
    V.Carrefour = Noeud;
    V.DebutVirage = FMath::Max(V.S, T.Longueur - FMath::Min(8.f, T.Longueur * .3f));
    V.FinVirage = FMath::Min(8.f, U.Longueur * .3f);
    FVector2D P, D, Q, E;
    Point(T, V.DebutVirage, V.Sens, Voie(T), P, D); Point(U, V.FinVirage, V.SensSuivant, Voie(U), Q, E);
    V.Courbe.Construire(P, D, Q, E);
    {   // vitesse de virage : accélération latérale ~2,8 m/s² (tout droit : pas de ralentissement)
        const float Angle = FMath::Acos(FMath::Clamp(float(FVector2D::DotProduct(D, E)), -1.f, 1.f));
        const float Rayon = V.Courbe.Longueur / FMath::Max(Angle, .01f);
        V.VitesseVirage = FMath::Clamp(FMath::Sqrt(2.8f * Rayon), 4.f, 15.f);
    }
    return true;
}

bool ACasaCirculation::Autoriser(FVoiture& V, const FVector2D& Direction, double Temps)
{
    const FTroncon& T = Troncons[V.Troncon]; const FNoeud& N = Noeuds[V.Carrefour];
    if (N.Troncons.Num() < 3) return true;
    // Le groupe reste celui de l'approche au noeud, meme si la courbe commence 8 m avant.
    FVector2D PositionFeu, DirectionFeu; Point(T, T.Longueur, V.Sens, Voie(T), PositionFeu, DirectionFeu);
    if (N.bFeux && CasaRoute::Feu(CasaRoute::GroupeA(DirectionFeu), Temps) != ECasaFeu::Vert) { ++ArretsFeu; return false; }
    // Pas d'entrée dans un carrefour dont la voie de sortie est encombrée.
    for (const FVoiture& O : Voitures)
        if (O.Id != V.Id && O.Troncon == V.Suivant && O.Sens == V.SensSuivant && O.S < V.FinVirage + 7.f && !O.bVirage) return false;
    if (FReservation* R = Reservations.Find(V.Carrefour))
    {
        if (R->Voiture == V.Id) { R->Fin = Temps + 3; return true; }
        if (R->Fin > Temps) { ++ArretsPriorite; return false; }
    }
    for (const FVoiture& O : Voitures)
    {
        if (O.Id == V.Id || O.bGaree || O.bVirage || O.ArriveeCarrefour < 0 || (O.BloqueDepuis >= 0 && Temps - O.BloqueDepuis > 3) || O.Carrefour != V.Carrefour) continue;
        const FTroncon& U = Troncons[O.Troncon];
        if (U.Longueur - O.S > FMath::Min(8.f, U.Longueur * .3f) + 10.f) continue;
        FVector2D Q, D; Point(U, U.Longueur, O.Sens, Voie(U), Q, D);
        if (N.bFeux && CasaRoute::Feu(CasaRoute::GroupeA(D), Temps) != ECasaFeu::Vert) continue;
        if (CasaRoute::Prioritaire(U.bPrincipal, O.ArriveeCarrefour, O.Id, T.bPrincipal, V.ArriveeCarrefour, V.Id, Temps)) { ++ArretsPriorite; return false; }
    }
    if (V.DebutVirage - V.S < 6.f) Reservations.Add(V.Carrefour, { V.Id, Temps + 3 });
    return true;
}

void ACasaCirculation::Avancer(FVoiture& V, float Distance, double Temps)
{
    for (int32 Pas = 0; Pas < 4 && Distance > .0001f; ++Pas)
    {
        if (V.bVirage)
        {
            const float Prise = FMath::Min(Distance, V.Courbe.Longueur - V.DistanceVirage);
            V.DistanceVirage += Prise; Distance -= Prise;
            if (FReservation* R = Reservations.Find(V.Carrefour)) if (R->Voiture == V.Id) R->Fin = Temps + 2;
            if (V.DistanceVirage + .001f < V.Courbe.Longueur) return;
            if (FReservation* R = Reservations.Find(V.Carrefour)) if (R->Voiture == V.Id) R->Fin = Temps + 1.2;
            V.Troncon = V.Suivant; V.Sens = V.SensSuivant; V.S = V.FinVirage;
            V.Suivant = -1; V.Carrefour = -1; V.bVirage = false; V.ArriveeCarrefour = -1;
        }
        else
        {
            if (!Planifier(V)) { V.Vitesse = 0; if (V.BloqueDepuis < 0) V.BloqueDepuis = Temps; return; }   // remplacée hors champ après 12 s
            const FTroncon& T = Troncons[V.Troncon];
            const float Prise = FMath::Min(Distance, FMath::Max(0.f, V.DebutVirage - V.S));
            V.S += Prise; Distance -= Prise;
            if (V.S + .001f < V.DebutVirage) return;
            FVector2D P, D; Point(T, V.S, V.Sens, Voie(T), P, D);
            if (!Autoriser(V, D, Temps)) { V.Vitesse = 0; return; }
            V.bVirage = true; V.DistanceVirage = 0;
        }
    }
}

bool ACasaCirculation::PassageLibre(const FVector2D& Depart, const FVector2D& Arrivee) const
{
    const FVector2D AB = Arrivee - Depart; if (AB.Size() < 3.f) return true;
    const double Temps = GetWorld()->GetTimeSeconds();
    for (int32 I : NoeudsFeux)
        if (FVector2D::DistSquared(Noeuds[I].P, (Depart + Arrivee) * .5) < 20 * 20)
            if (CasaRoute::Feu(!CasaRoute::GroupeA(AB.GetSafeNormal()), Temps) != ECasaFeu::Rouge) return false;
    for (const FVoiture& V : Voitures)
    {
        if (V.bGaree || !V.Corps) continue;
        const FVector2D P = FVector2D(V.Corps->GetComponentLocation()) / 100.f;
        const double T = FMath::Clamp(FVector2D::DotProduct(P - Depart, AB) / AB.SizeSquared(), 0.0, 1.0);
        const FVector2D Vers = Depart + AB * T - P;
        if (Vers.Size() < 5.f) return false;
        if (V.Vitesse > .5f && Vers.Size() < V.Vitesse * 3.f + 5.f)
        {
            FVector2D Q, D; if (V.bVirage) V.Courbe.Point(V.DistanceVirage, Q, D); else Point(Troncons[V.Troncon], V.S, V.Sens, Voie(Troncons[V.Troncon]), Q, D);
            if (FVector2D::DotProduct(Vers.GetSafeNormal(), D) > .5) return false;
        }
    }
    return true;
}

void ACasaCirculation::Tick(float Dt)
{
    Super::Tick(Dt); if (Troncons.IsEmpty()) return; Dt = FMath::Min(Dt, .1f);
    if (!LumiereRef.IsValid())
        for (TActorIterator<ACasaLumiere> It(GetWorld()); It; ++It) { LumiereRef = *It; break; }
    const bool bNuit = LumiereRef.IsValid() && LumiereRef->EstNuit();
    if (bNuit != bNuitTrafic)
    {
        bNuitTrafic = bNuit;
        for (FVoiture& V : Voitures)
            for (UStaticMeshComponent* F : V.Feux) if (F) F->SetVisibility(bNuitTrafic);
    }
    APlayerController* PC = UGameplayStatics::GetPlayerController(this, 0); APawn* Joueur = PC ? PC->GetPawn() : nullptr; if (!Joueur) return;
    const FVector PJ3 = Joueur->GetActorLocation(); const FVector2D PJ(PJ3.X / 100.f, PJ3.Y / 100.f); const double Temps = GetWorld()->GetTimeSeconds();
    for (auto It = Reservations.CreateIterator(); It; ++It) if (It->Value.Fin < Temps) It.RemoveCurrent();
    for (int32 I = Voitures.Num() - 1; I >= 0; --I)
        {
        FVoiture& V = Voitures[I];
        bool Remplacer = false;
        // (2026-11-21) ce test declenche un LineTrace par voiture : 2 Hz suffisent, pas une image sur deux.
        if (Temps >= V.ProchainVerif && V.Corps && V.BloqueDepuis >= 0 && Temps - V.BloqueDepuis > 12 && FVector2D::Distance(FVector2D(V.Corps->GetComponentLocation()) / 100.f, PJ) > 30)
        {
            V.ProchainVerif = Temps + 0.5;
            FVector Vue; FRotator Cap; PC->GetPlayerViewPoint(Vue, Cap);
            const FVector Vers = V.Corps->GetComponentLocation() - Vue;
            const bool HorsChamp = FVector::DotProduct(Vers.GetSafeNormal(), Cap.Vector()) < .15f;
            FHitResult Cache; FCollisionQueryParams Q(NAME_None, true); Q.AddIgnoredActor(this); Q.AddIgnoredActor(Joueur);
            const bool Occulte = GetWorld()->LineTraceSingleByChannel(Cache, Vue, V.Corps->GetComponentLocation() + FVector(0,0,100), ECC_Visibility,Q) && Cache.Time < .95f;
            Remplacer = HorsChamp || Occulte;
            if (Remplacer) { TronconsObstrues.Add(V.Troncon); ++Remplacements; }
        }
        if (!V.Corps || FVector2D::Distance(FVector2D(V.Corps->GetComponentLocation()) / 100.f, PJ) > DISPARITION || Remplacer) Retirer(I);
    }
    int32 Roulent = 0, Garees = 0; for (const FVoiture& V : Voitures) if (V.PlaceFixe < 0) (V.bGaree ? Garees : Roulent)++;   // (places fixes à part)
    MajParking(PJ, Temps);
    if (Temps >= ProchainSpawn)
    {
        if (Roulent < NOMBRE) { Apparaitre(PJ, false); ProchainSpawn = Temps + 0.15; }
        else if (Garees < GAREES) { Apparaitre(PJ, true); ProchainSpawn = Temps + 0.15; }
    }
    struct FObstacle { int32 Id; FVector2D P, D; float Z, Vitesse, Longueur, Largeur; };
    TArray<FObstacle> Obstacles;
    for (const FVoiture& V : Voitures)
    {
        FVector2D P, D; if (V.PlaceFixe >= 0) { P = V.PFixe; D = V.DFixe; } else if (V.bVirage) V.Courbe.Point(V.DistanceVirage, P, D); else Point(Troncons[V.Troncon], V.S, V.Sens, V.bGaree ? Troncons[V.Troncon].Largeur / 2 - 1.1f : Voie(Troncons[V.Troncon]), P, D);
        Obstacles.Add({V.Id, FVector2D(V.Corps->GetComponentLocation()) / 100, D, V.Z / 100, V.Vitesse, V.DemiLongueur / 100.f, V.DemiLargeur / 100.f});
    }
    for (TActorIterator<ACasaTram> It(GetWorld()); It; ++It)
    {
        TArray<ACasaTram::FObstacle> Trams; It->Obstacles(Trams);
        for (const auto& Tram : Trams)
            Obstacles.Add({-3, FVector2D(Tram.Position)/100.f, FVector2D(Tram.Direction), float(Tram.Position.Z/100.f), Tram.Vitesse/100.f, Tram.Longueur/100.f, 1.33f});
    }
    const FVector VJ = Joueur->GetVelocity(); const ACasaVoiture* VoitureJ = Cast<ACasaVoiture>(Joueur);
    Obstacles.Add({-1, PJ, FVector2D(VJ).GetSafeNormal(), float(PJ3.Z / 100), float(VJ.Size2D() / 100), VoitureJ ? VoitureJ->Fiche.L : .4f, VoitureJ ? VoitureJ->Fiche.W : .4f});
    for (TActorIterator<ACasaPieton> It(GetWorld()); It; ++It)
        Obstacles.Add({-2, FVector2D(It->GetActorLocation()) / 100, FVector2D(It->GetVelocity()).GetSafeNormal(), float(It->GetActorLocation().Z / 100), float(It->GetVelocity().Size2D() / 100), .4f, .4f});
    for (FVoiture& V : Voitures)
    {
        if (V.bGaree) continue;
        const FVoiture Avant = V; const FTroncon& T = Troncons[V.Troncon];
        FVector2D P, Dir; if (V.bVirage) V.Courbe.Point(V.DistanceVirage, P, Dir); else Point(T, V.S, V.Sens, V.bGaree ? T.Largeur / 2 - 1.1f : Voie(T), P, Dir);
        if (!V.bGaree)
        {
            Planifier(V);
            float Limite = T.bPrincipal ? V_PRINCIPAL : V_SECONDAIRE;
            FVector2D Q, D; Point(T, FMath::Min(T.Longueur, V.S + 15.f), V.Sens, Voie(T), Q, D);
            if (V.bVirage) Limite = FMath::Min(Limite, V.VitesseVirage);
            else
            {
                const float Virage = FMath::Acos(FMath::Clamp(float(FVector2D::DotProduct(Dir, D)), -1.f, 1.f));
                Limite = FMath::Min(Limite, FMath::Max(4.f, FMath::Sqrt(2.8f * 15.f / FMath::Max(Virage, .01f))));   // courbe de la rue, 15 m devant
                if (V.Suivant >= 0) Limite = FMath::Min(Limite, FMath::Sqrt(FMath::Square(V.VitesseVirage) + 2 * FREIN * .6f * FMath::Max(0.f, V.DebutVirage - V.S)));
            }
            float Devant = 1e9f, VDevant = 0;
            bool bBloqueParJoueur = false;
            for (const FObstacle& O : Obstacles)
            {
                if (O.Id == V.Id || FMath::Abs(O.Z - V.Z / 100) > 2.f) continue;
                const FVector2D Ecart = O.P - P; const float Long = FVector2D::DotProduct(Ecart, Dir), Lat = FMath::Abs(Dir.X * Ecart.Y - Dir.Y * Ecart.X);
                const float Cos = FMath::Abs(FVector2D::DotProduct(Dir, O.D)), Sin = FMath::Abs(Dir.X * O.D.Y - Dir.Y * O.D.X);
                if (Long <= 0 || Long > 50.f || Lat > V.DemiLargeur / 100.f + O.Largeur * Cos + O.Longueur * Sin + .15f) continue;
                const float Espace = Long - V.DemiLongueur / 100.f - O.Longueur * Cos - O.Largeur * Sin;
                if (Espace < Devant) { Devant = Espace; VDevant = O.Vitesse * FMath::Max(0.f, float(FVector2D::DotProduct(Dir, O.D))); }
                if (O.Id == -1 && Espace < 11.f) bBloqueParJoueur = true;
            }
            if (bBloqueParJoueur && V.Attente > 1.2f && SonKlaxonIA && V.Corps && Temps > V.ProchainKlaxon && Temps > DernierKlaxonGlobal + 2.5)
            {
                UGameplayStatics::PlaySoundAtLocation(this, SonKlaxonIA, V.Corps->GetComponentLocation(), 0.75f, FMath::FRandRange(0.88f, 1.14f));
                V.ProchainKlaxon = Temps + 5.5;
                DernierKlaxonGlobal = Temps;
            }
            if (!V.bVirage && V.Suivant >= 0 && T.Longueur - V.S < 30.f)
            {
                if (V.ArriveeCarrefour < 0) V.ArriveeCarrefour = Temps;
                const float Ligne = FMath::Max(0.f, V.DebutVirage - V.S - 2.f);
                if (!Autoriser(V, Dir, Temps)) { Devant = FMath::Min(Devant, Ligne); VDevant = 0; }
            }
            const float Desire = ECART + V.Vitesse * TEMPS + V.Vitesse * (V.Vitesse - VDevant) / (2 * FMath::Sqrt(ACCEL * FREIN));
            float CibleAcc = ACCEL * (1 - FMath::Pow(V.Vitesse / FMath::Max(Limite, .1f), 4.f));
            if (Devant < 1e8f) CibleAcc -= ACCEL * FMath::Square(FMath::Max(Desire, 0.f) / FMath::Max(Devant, .3f));
            CibleAcc = FMath::Clamp(CibleAcc, -8.f, ACCEL);
            const bool Urgence = Devant < FMath::Max(1.f, V.Vitesse * V.Vitesse / 12.f);
            V.Acceleration = Urgence ? CibleAcc : FMath::Clamp(CibleAcc, V.Acceleration - 5 * Dt, V.Acceleration + 3 * Dt);
            V.Vitesse = FMath::Clamp(V.Vitesse + V.Acceleration * Dt, 0.f, Limite * 1.1f);
            if (Devant < .3f) V.Vitesse = 0; // ne jamais franchir la ligne d'arrêt par intégration numérique
            V.Attente = V.Vitesse < .3f ? V.Attente + Dt : 0;
            Avancer(V, V.Vitesse * Dt, Temps);
            if (V.bVirage) V.Courbe.Point(V.DistanceVirage, P, Dir); else Point(Troncons[V.Troncon], V.S, V.Sens, Voie(Troncons[V.Troncon]), P, Dir);
        }
        if (Temps >= V.ProchainSol) { V.ZAttente = SolEn(P, V.Z - (2.f - RouesModeles[V.Modele].Bas)) + 2.f - RouesModeles[V.Modele].Bas; V.ProchainSol = Temps + .3; }
        V.Z = FMath::FInterpTo(V.Z, V.ZAttente, Dt, 8.f);
        FHitResult H;
        const FVector AnciennePosition = V.Corps->GetComponentLocation();
        const FVector AncienneCollision = V.Collision->GetComponentLocation();
        const FRotator Rotation(0, FMath::RadiansToDegrees(FMath::Atan2(Dir.Y, Dir.X)), 0);
        V.Collision->SetWorldLocationAndRotation(FVector(P.X * 100, P.Y * 100, V.Z + V.CentreCollisionZ), Rotation, true, &H);
        // (2026-11-13) le décor fixe (bordures, terre-pleins, poteaux) n'arrête plus les voitures : elles suivent leur voie ;
        // seuls les autres véhicules, le joueur et les piétons (mobiles) les arrêtent — avant, 12 000 contacts les figeaient
        if (H.bBlockingHit && H.GetComponent() && H.GetComponent()->Mobility == EComponentMobility::Static)
        {
            V.Collision->SetWorldLocationAndRotation(FVector(P.X * 100, P.Y * 100, V.Z + V.CentreCollisionZ), Rotation, false);
            H = FHitResult();
        }
        if (H.bBlockingHit && H.ImpactNormal.Z < .7f)
        {
            V = Avant; V.Vitesse = 0; ++Collisions;
            if (H.GetComponent() && H.GetComponent()->Mobility == EComponentMobility::Static && V.BloqueDepuis < 0) V.BloqueDepuis = Temps;
            if (!V.bVirage)
                if (FReservation* R = Reservations.Find(V.Carrefour)) if (R->Voiture == V.Id) Reservations.Remove(V.Carrefour);
            V.Collision->SetWorldLocation(AncienneCollision);
            if (!V.bContactSignale)
            {
                V.bContactSignale = true;
                UE_LOG(LogTemp, Display, TEXT("[circulation-contact] id=%d modele=%d acteur=%s composant=%s normal=%s penetration=%d profondeur=%.1f position=%s"), V.Id, V.Modele, *GetNameSafe(H.GetActor()), *GetNameSafe(Cast<UStaticMeshComponent>(H.GetComponent()) ? Cast<UStaticMeshComponent>(H.GetComponent())->GetStaticMesh() : nullptr), *H.ImpactNormal.ToString(), H.bStartPenetrating, H.PenetrationDepth, *AnciennePosition.ToString());
            }
        }
        else
        {
            // lacet lissé (virage progressif), plus rapide à l'arrêt pour ne pas « tourner sur place » longtemps
            // lacet = direction essieu arrière -> essieu avant sur le trajet (la voiture suit la courbe sans pivoter sur place)
            float Lacet = Rotation.Yaw;
            if (!V.bGaree)
            {
                FVector2D Av, Ar; PointSur(V, 1.4f, Av); PointSur(V, -1.4f, Ar);
                if (FVector2D::DistSquared(Av, Ar) > .25f) Lacet = FMath::RadiansToDegrees(FMath::Atan2(Av.Y - Ar.Y, Av.X - Ar.X));
            }
            if (V.LacetVu > 1e8f) V.LacetVu = Lacet;
            V.LacetVu = FMath::FixedTurn(V.LacetVu, Lacet, FMath::Max(90.f, V.Vitesse * 45.f) * Dt);
            V.Corps->SetWorldLocationAndRotation(FVector(P.X * 100, P.Y * 100, V.Z), FRotator(0, V.LacetVu + Defs[V.Modele].Lacet, 0));
            const double Avance = FVector::Dist2D(AnciennePosition, V.Corps->GetComponentLocation()) / 100;
            DistanceRoulee += Avance;
            // Roulement continu et braquage visuel : les roues avant suivent la courbure de la trajectoire.
            // Le calcul reste proche du joueur pour limiter le travail des composants visibles.
            if (V.Roues[0])
            {
                const FRouesModele& R = RouesModeles[V.Modele];
                if (Avance > .001) V.AngleRoue = FMath::Fmod(V.AngleRoue + float(Avance * 100.0 / R.Rayon), 2 * PI);
                if (FVector2D::Distance(FVector2D(V.Corps->GetComponentLocation()) / 100.f, PJ) < 150.f)
                {
                    float Braquage = 0.f;
                    if (!V.bGaree && V.Vitesse > .5f)
                    {
                        FVector2D Devant, Derriere;
                        PointSur(V, 1.4f, Devant); PointSur(V, -1.4f, Derriere);
                        const float LacetTrajet = FMath::RadiansToDegrees(FMath::Atan2(Devant.Y - Derriere.Y, Devant.X - Derriere.X));
                        const float Ecart = FMath::FindDeltaAngleDegrees(V.LacetVu, LacetTrajet);
                        Braquage = FMath::Clamp(Ecart * (2.6f / 2.8f), -30.f, 30.f);
                    }
                    for (int32 k = 0; k < 4; ++k) if (V.Roues[k])
                    {
                        const FQuat QSpin(R.Axe, V.AngleRoue);
                        const FQuat QBraquage(FVector::UpVector, k < 2 ? FMath::DegreesToRadians(Braquage) : 0.f);
                        const FQuat Q = QBraquage * QSpin;   // (rotation autour du centre de la roue, même si son maillage n'y est pas centré)
                        V.Roues[k]->SetRelativeLocationAndRotation(R.Centres[k] - Q.RotateVector(R.Decalage[k]), Q);
                    }
                }
            }
            if (Avance > .01) V.BloqueDepuis = -1;
            if (!Avant.bVirage && V.bVirage)
            {
                ++Passages;
                if (Noeuds[V.Carrefour].Troncons.Num() >= 3)
                {
                    ++PassagesCarrefour;
                    FVector2D Q, Entree; Point(Troncons[Avant.Troncon], Troncons[Avant.Troncon].Longueur, Avant.Sens, Voie(Troncons[Avant.Troncon]), Q, Entree);
                    const FReservation* Reservation = Reservations.Find(V.Carrefour);
                    const int32 Feu = Noeuds[V.Carrefour].bFeux ? int32(CasaRoute::Feu(CasaRoute::GroupeA(Entree), Temps)) : -1;
                    Franchissements.Add(FString::Printf(TEXT("%.3f,%d,%d,%d,%d"), Temps, V.Id, V.Carrefour, Feu, Reservation ? Reservation->Voiture : -1));
                }
            }
        }
        // la zone d'overlap suit exactement la boîte de collision (même position, même cap).
        if (V.Heurt && V.Collision)
            V.Heurt->SetWorldLocationAndRotation(V.Collision->GetComponentLocation(), V.Collision->GetComponentRotation());
    }
    if (Temps >= ProchainBilan)
    {
        ProchainBilan = Temps + 15;
        UE_LOG(LogTemp, Display, TEXT("[circulation] roulantes=%d garees=%d passages=%d arrets_feu=%d attentes_priorite=%d reservations=%d contacts=%d"), Roulent, Garees, Passages, ArretsFeu, ArretsPriorite, Reservations.Num(), Collisions);
    }
}

void ACasaCirculation::EndPlay(const EEndPlayReason::Type Raison)
{
    FString Dossier; if (FParse::Value(FCommandLine::Get(), TEXT("CasaValidationSortie="), Dossier))
    {
        const FString Json = FString::Printf(TEXT("{\"passages\":%d,\"carrefours_franchis\":%d,\"distance_roulee_m\":%.2f,\"attentes_feu\":%d,\"attentes_priorite\":%d,\"images_contact\":%d,\"remplacements_hors_vue\":%d,\"vehicules\":%d}"), Passages, PassagesCarrefour, DistanceRoulee, ArretsFeu, ArretsPriorite, Collisions, Remplacements, Voitures.Num());
        FFileHelper::SaveStringToFile(Json, *(Dossier / TEXT("circulation.json")));
        Franchissements.Insert(TEXT("temps_s,voiture,carrefour,feu_0_vert_1_orange_2_rouge,reservation_voiture"), 0);
        FFileHelper::SaveStringArrayToFile(Franchissements, *(Dossier / TEXT("franchissements.csv")));
    }
    Super::EndPlay(Raison);
}
