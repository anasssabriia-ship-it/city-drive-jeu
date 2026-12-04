# (2026-12-02) lag de nuit : projecteurs / halos / joueur / fenêtres mis à jour seulement quand ils changent
import os
os.chdir(r'C:\dev\Casa\Source\Casa')
p = 'CasaNuit.h'
s = open(p, encoding='utf-8').read()
s = s.replace("""	UPROPERTY() TObjectPtr<UInstancedStaticMeshComponent> Halos;""", """	UPROPERTY() TObjectPtr<UInstancedStaticMeshComponent> Halos;   // (inutilisé depuis 2026-12-02 : cases ci-dessous)
	// (2026-12-02, lag de nuit) halos par cases de 200 m, construits une fois (avant : tout reconstruit tous les 25 m)
	UPROPERTY() TMap<int64, TObjectPtr<UInstancedStaticMeshComponent>> CasesHalos;
	// projecteur -> tête éclairée (-1 : libre) et derniers réglages envoyés (on ne touche un projecteur que s'il change)
	TArray<int32> TeteProjecteur;
	TArray<float> IntProjecteur, VolProjecteur;
	float DerniereIntContour = -1.f, DerniereIntAppoint = -1.f;
	bool bForceHaloPleine = false;
	FLinearColor DernierA = FLinearColor(-1, -1, -1, -1); float DernierSolZ = -1e9f;""")
open(p, 'w', encoding='utf-8').write(s)

p = 'CasaNuit.cpp'
s = open(p, encoding='utf-8').read()
a = s[s.index("void ACasaNuit::MajProjecteurs"):s.index("void ACasaNuit::MajHalos")]
b = r'''void ACasaNuit::MajProjecteurs(const FVector& Vue)
{
	if (Projecteurs.IsEmpty()) return;
	const int32 NbL = Projecteurs.Num();
	if (TeteProjecteur.Num() != NbL) { TeteProjecteur.Init(-1, NbL); IntProjecteur.Init(-1.f, NbL); VolProjecteur.Init(-1.f, NbL); }
	const float Rayon = Reglage(TEXT("RayonLumieres"), 120.f) * 100.f;
	struct FCand { int32 I; float D; };
	TArray<FCand> C;
	const int32 N = FMath::CeilToInt(Rayon / CASE_TETES);
	const int32 X0 = FMath::FloorToInt(Vue.X / CASE_TETES), Y0 = FMath::FloorToInt(Vue.Y / CASE_TETES);
	for (int32 dx = -N; dx <= N; ++dx)
		for (int32 dy = -N; dy <= N; ++dy)
			if (const TArray<int32>* L = CasesTetes.Find(Cle(X0 + dx, Y0 + dy)))
				for (int32 i : *L)
				{
					const float D = FVector::Dist2D(Tetes[i], Vue);
					if (D < Rayon) C.Add({ i, D });
				}
	C.Sort([](const FCand& A, const FCand& B) { return A.D < B.D; });
	if (C.Num() > NbL) C.SetNum(NbL);
	const float Limite = C.Num() == NbL ? C.Last().D : Rayon;
	// (2026-12-02, lag de nuit) affectation stable : un projecteur garde sa tête tant qu'elle reste retenue ; seules les
	// têtes nouvelles vont aux projecteurs libérés. Avant : les 24 étaient déplacés / réglés à chaque passage (0,2 s).
	TMap<int32, float> Retenues; for (const FCand& Ca : C) Retenues.Add(Ca.I, Ca.D);
	TSet<int32> Prises;
	for (int32 k = 0; k < NbL; ++k)
		if (TeteProjecteur[k] >= 0 && Retenues.Contains(TeteProjecteur[k])) Prises.Add(TeteProjecteur[k]);
		else TeteProjecteur[k] = -1;
	int32 Libre = 0;
	for (const FCand& Ca : C)
	{
		if (Prises.Contains(Ca.I)) continue;
		while (Libre < NbL && TeteProjecteur[Libre] >= 0) ++Libre;
		if (Libre >= NbL) break;
		TeteProjecteur[Libre] = Ca.I;
		IntProjecteur[Libre] = -1.f;
		Projecteurs[Libre]->SetWorldLocation(Tetes[Ca.I] - FVector(0.f, 0.f, 15.f));
	}
	const float Int = Reglage(TEXT("LumIntensite"), 1800.f) * Nuit;
	const int32 NbVol = int32(Reglage(TEXT("NbVolumetriques"), 6.f));
	const float Vol = Reglage(TEXT("LumVolumetrique"), 1.5f);
	const float DVol = (NbVol > 0 && C.Num() > 0) ? C[FMath::Min(NbVol, C.Num()) - 1].D : -1.f;
	const float Pas = FMath::Max(1.f, Int * 0.05f);
	for (int32 k = 0; k < NbL; ++k)
	{
		USpotLightComponent* L = Projecteurs[k];
		const int32 T = TeteProjecteur[k];
		float Cible = 0.f, VolCible = 0.f;
		if (T >= 0)
		{
			const float D = Retenues[T];
			Cible = Int * (1.f - FMath::SmoothStep(0.7f * Limite, Limite, D));
			VolCible = D <= DVol ? Vol : 0.f;   // les NbVol plus proches diffusent dans le brouillard
		}
		// paliers de 5 % : pas de mise à jour du rendu pour un écart invisible
		Cible = FMath::RoundToFloat(Cible / Pas) * Pas;
		if (!FMath::IsNearlyEqual(Cible, IntProjecteur[k], 0.5f)) { L->SetIntensity(Cible); IntProjecteur[k] = Cible; }
		if (VolCible != VolProjecteur[k]) { L->SetVolumetricScatteringIntensity(VolCible); VolProjecteur[k] = VolCible; }
		const bool bVis = Cible > 0.5f;
		if (L->IsVisible() != bVis) L->SetVisibility(bVis);
	}
}

'''
s = s.replace(a, b)
a = s[s.index("void ACasaNuit::MajHalos"):s.index("void ACasaNuit::MajJoueur")]
b = r'''void ACasaNuit::MajHalos(const FVector& Vue)
{
	if (!bHalos) return;
	// (2026-12-02, lag de nuit) une instance par tête dans des cases de 200 m construites une fois (au plus 2 par passage),
	// oubliées au-delà du rayon + 300 m ; la taille grandit avec la distance dans le matériau (WPO), plus en C++.
	constexpr float CASE_H = 20000.f;
	const float Rayon = Reglage(TEXT("HaloRayon"), 450.f) * 100.f;
	const float Taille = Reglage(TEXT("HaloTaille"), 1.2f);
	const int32 N = FMath::CeilToInt(Rayon / CASE_H);
	const int32 X0 = FMath::FloorToInt(Vue.X / CASE_H), Y0 = FMath::FloorToInt(Vue.Y / CASE_H);
	for (auto It = CasesHalos.CreateIterator(); It; ++It)
	{
		const int32 X = int32(It->Key >> 32), Y = int32(uint32(It->Key));
		if (FVector2D::Distance(FVector2D((X + 0.5f) * CASE_H, (Y + 0.5f) * CASE_H), FVector2D(Vue)) > Rayon + CASE_H * 1.5f)
		{
			if (It->Value) It->Value->DestroyComponent();
			It.RemoveCurrent();
		}
	}
	UStaticMesh* Sphere = LoadObject<UStaticMesh>(nullptr, TEXT("/Game/Casa/Lumiere/SM_Casa_HaloSphere.SM_Casa_HaloSphere"));
	int32 Budget = 2;
	for (int32 dx = -N; dx <= N && Budget > 0; ++dx)
		for (int32 dy = -N; dy <= N && Budget > 0; ++dy)
		{
			const int64 K = Cle(X0 + dx, Y0 + dy);
			if (CasesHalos.Contains(K)) continue;
			if (FVector2D::Distance(FVector2D((X0 + dx + 0.5f) * CASE_H, (Y0 + dy + 0.5f) * CASE_H), FVector2D(Vue)) > Rayon + CASE_H * 0.75f) continue;
			TArray<FTransform> T;
			const float MinX = (X0 + dx) * CASE_H, MinY = (Y0 + dy) * CASE_H;
			const int32 A0 = FMath::FloorToInt(MinX / CASE_TETES), B0 = FMath::FloorToInt(MinY / CASE_TETES);
			for (int32 a = A0; a < A0 + 4; ++a)
				for (int32 b = B0; b < B0 + 4; ++b)
					if (const TArray<int32>* L = CasesTetes.Find(Cle(a, b)))
						for (int32 i : *L) T.Add(FTransform(FQuat::Identity, Tetes[i] + FVector(0.f, 0.f, 10.f), FVector(Taille)));
			UInstancedStaticMeshComponent* H = nullptr;
			if (T.Num() && Sphere && HaloMat)
			{
				H = NewObject<UInstancedStaticMeshComponent>(this);
				H->SetStaticMesh(Sphere);
				H->SetMaterial(0, HaloMat);
				H->SetMobility(EComponentMobility::Movable);
				H->SetCollisionEnabled(ECollisionEnabled::NoCollision);
				H->SetCastShadow(false);
				H->bAffectDistanceFieldLighting = false;
				H->bAffectDynamicIndirectLighting = false;
				H->SetCullDistances(0, int32(Rayon));
				H->SetupAttachment(RootComponent);
				H->RegisterComponent();
				H->SetWorldTransform(FTransform::Identity);
				H->AddInstances(T, false, true);
			}
			CasesHalos.Add(K, H);
			--Budget;
		}
}

'''
s = s.replace(a, b)
def rep(a, b):
    global s
    assert s.count(a) == 1, a[:80]
    s = s.replace(a, b)
rep("""		if (Sphere && M)
		{
			Halos = NewObject<UInstancedStaticMeshComponent>(this);
			Halos->SetStaticMesh(Sphere);
			HaloMat = UMaterialInstanceDynamic::Create(M, this);""", """		if (Sphere && M)
		{
			HaloMat = UMaterialInstanceDynamic::Create(M, this);""")
rep("""			HaloMat->SetScalarParameterValue(TEXT("Exposant"), Reglage(TEXT("HaloExposant"), 2.5f));
			Halos->SetMaterial(0, HaloMat);
			Halos->SetMobility(EComponentMobility::Movable);
			Halos->SetCollisionEnabled(ECollisionEnabled::NoCollision);
			Halos->SetCastShadow(false);
			Halos->bAffectDistanceFieldLighting = false;
			Halos->bAffectDynamicIndirectLighting = false;
			Halos->SetVisibility(false);
			Halos->SetupAttachment(RootComponent);
			Halos->RegisterComponent();
			Halos->SetWorldTransform(FTransform::Identity);
		}""", """			HaloMat->SetScalarParameterValue(TEXT("Exposant"), Reglage(TEXT("HaloExposant"), 2.5f));
			HaloMat->SetScalarParameterValue(TEXT("Croissance"), Reglage(TEXT("HaloCroissance"), 250.f) * 100.f);
		}""")
rep("""	if (Halos) Halos->SetVisibility(false);""", """	for (auto& P : CasesHalos) if (P.Value) P.Value->DestroyComponent();
	CasesHalos.Reset();
	TeteProjecteur.Reset(); IntProjecteur.Reset(); VolProjecteur.Reset();
	DerniereIntContour = DerniereIntAppoint = -1.f; DernierA = FLinearColor(-1, -1, -1, -1); bForceHaloPleine = false;""")
rep("""	Contour->SetIntensity(Reglage(TEXT("ContourIntensite"), 60.f) * Nuit);
	Appoint->SetIntensity(Reglage(TEXT("AppointIntensite"), 12.f) * Nuit);
	Contour->SetVisibility(true); Appoint->SetVisibility(true);""", """	const float IC = Reglage(TEXT("ContourIntensite"), 60.f) * Nuit, IA = Reglage(TEXT("AppointIntensite"), 12.f) * Nuit;
	if (IC != DerniereIntContour) { Contour->SetIntensity(IC); DerniereIntContour = IC; }
	if (IA != DerniereIntAppoint) { Appoint->SetIntensity(IA); DerniereIntAppoint = IA; }
	if (!Contour->IsVisible()) Contour->SetVisibility(true);
	if (!Appoint->IsVisible()) Appoint->SetVisibility(true);""")
rep("""		Contour->SetVisibility(false); Appoint->SetVisibility(false);
		return;""", """		if (Contour->IsVisible()) Contour->SetVisibility(false);
		if (Appoint->IsVisible()) Appoint->SetVisibility(false);
		return;""")
rep("""		if (HaloMat) HaloMat->SetScalarParameterValue(TEXT("Force"), Reglage(TEXT("HaloForce"), 6.f) * Nuit);""", """		if (HaloMat && bFondu) { HaloMat->SetScalarParameterValue(TEXT("Force"), Reglage(TEXT("HaloForce"), 6.f) * Nuit); bForceHaloPleine = false; }
		else if (HaloMat && !bForceHaloPleine) { HaloMat->SetScalarParameterValue(TEXT("Force"), Reglage(TEXT("HaloForce"), 6.f)); bForceHaloPleine = true; }""")
rep("""		FenetresMat->SetVectorParameterValue(TEXT("A"),""", """		const FLinearColor ValA(Reglage(TEXT("FenetresForce"), 3.f) * Nuit, Reglage(TEXT("FenetresPart"), 0.4f), Reglage(TEXT("FenetresSeuil"), 0.07f), 0.f);
		if (ValA != DernierA || FMath::Abs(SolZ - DernierSolZ) > 20.f)
		{
		DernierA = ValA; DernierSolZ = SolZ;
		FenetresMat->SetVectorParameterValue(TEXT("A"),""")
rep("""		FenetresMat->SetScalarParameterValue(TEXT("Att"), Reglage(TEXT("FenetresAttenuation"), 450.f) * 100.f);""", """		FenetresMat->SetScalarParameterValue(TEXT("Att"), Reglage(TEXT("FenetresAttenuation"), 450.f) * 100.f);
		}""")
s = s.replace("	DernierCentreHalos = FVector(1e12);\n", "")
open(p, 'w', encoding='utf-8').write(s)
print('ok')
