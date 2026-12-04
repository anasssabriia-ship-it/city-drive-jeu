# (2026-12-01) patch de CasaAnimPersonnage.cpp : posture de repos + mains au mur (étape personnage)
import sys
p = r'C:\dev\Casa\Source\Casa\CasaAnimPersonnage.cpp'
s = open(p, encoding='utf8').read()
assert 'AppliquerPosture' not in s, 'déjà patché'
def rep(a, b):
    global s
    assert a in s, a[:80]
    s = s.replace(a, b, 1)
rep("""		P.Seq[i] = *Champs[i];
	}
}""", """		P.Seq[i] = *Champs[i];
	}
	// (2026-12-01) posture : Donnees/personnage.ini ; -CasaPersoAvant (rendu d'avant l'étape personnage), -CasaSansPosture,
	// -CasaSansMainsMur
	ReglagesPosture.Charger();
	if (FParse::Param(FCommandLine::Get(), TEXT("CasaPersoAvant")) || FParse::Param(FCommandLine::Get(), TEXT("CasaSansPosture"))) ReglagesPosture.bPosture = false;
	if (FParse::Param(FCommandLine::Get(), TEXT("CasaPersoAvant")) || FParse::Param(FCommandLine::Get(), TEXT("CasaSansMainsMur"))) ReglagesPosture.bMainsMur = false;
	P.Reg = ReglagesPosture;
}

void FCasaReglagesPosture::Charger()
{
	TArray<FString> Lignes;
	if (!FFileHelper::LoadFileToStringArray(Lignes, *(FPaths::ProjectDir() / TEXT("Donnees/personnage.ini")))) return;
	TMap<FString, float> R;
	for (const FString& L : Lignes)
	{
		FString C, V;
		if (!L.StartsWith(TEXT("#")) && L.Split(TEXT("="), &C, &V)) R.Add(C.TrimStartAndEnd(), FCString::Atof(*V.TrimStartAndEnd()));
	}
	auto Lire = [&](const TCHAR* N, float& X) { if (const float* V = R.Find(N)) X = *V; };
	float Po = bPosture ? 1.f : 0.f, Mm = bMainsMur ? 1.f : 0.f;
	Lire(TEXT("Posture"), Po); Lire(TEXT("MainsMur"), Mm); bPosture = Po > .5f; bMainsMur = Mm > .5f;
	Lire(TEXT("Repos"), Repos); Lire(TEXT("PeriodeAppui"), PeriodeAppui); Lire(TEXT("DecalHanche"), DecalHanche);
	Lire(TEXT("BaisseHanche"), BaisseHanche); Lire(TEXT("BascBassin"), BascBassin); Lire(TEXT("ContreBuste"), ContreBuste);
	Lire(TEXT("DemiLargeurPieds"), DemiLargeurPieds); Lire(TEXT("ResserrerPieds"), ResserrerPieds); Lire(TEXT("AvancePiedLibre"), AvancePiedLibre);
	Lire(TEXT("PiedLibreDehors"), PiedLibreDehors); Lire(TEXT("BrasRepos"), BrasRepos); Lire(TEXT("BrasMarche"), BrasMarche);
	Lire(TEXT("BrasEcart"), BrasEcart); Lire(TEXT("BrasAvant"), BrasAvant); Lire(TEXT("Coude"), Coude); Lire(TEXT("Detendre"), Detendre);
	Lire(TEXT("LacetBuste"), LacetBuste); Lire(TEXT("Respiration"), Respiration); Lire(TEXT("TeteLacet"), TeteLacet);
}""")
rep("""#include "CasaControleur.h"
""", """#include "CasaControleur.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
""")
rep("""		Entree = A->PoseEntree;
""", """		Entree = A->PoseEntree;
		Mur = A->MainsMur;
		Reg = A->ReglagesPosture;
		bMesurePosture = FParse::Param(FCommandLine::Get(), TEXT("CasaTestPerso")) || FParse::Param(FCommandLine::Get(), TEXT("CasaMesurePosture"));
""")
rep("""	if (bRetarget) { TempsIdle += Dt; Retarget.Update_AnyThread(FAnimationUpdateContext(this, Dt)); return; }""", """	if (bRetarget)
	{
		TempsIdle += Dt;
		// (2026-12-01) poids de la posture de repos (à l'arrêt, au sol, sans action) et du correctif des bras en marche
		const float Dc = FMath::Clamp(Dt, 0.f, .1f);
		const bool bLibre = !bEnAir && !Entree.bActif && !Entree.Sequence && Action.Poids < .05f;
		const float CibleRepos = bLibre ? 1.f - FMath::SmoothStep(.12f, .7f, Vitesse) : 0.f;
		const float CibleMarche = bLibre ? FMath::SmoothStep(.12f, .7f, Vitesse) : 0.f;
		PoidsRepos += (CibleRepos - PoidsRepos) * (1.f - FMath::Exp(-(CibleRepos > PoidsRepos ? 2.5f : 9.f) * Dc));
		PoidsMarche += (CibleMarche - PoidsMarche) * (1.f - FMath::Exp(-8.f * Dc));
		TempsPosture += Dc;
		Retarget.Update_AnyThread(FAnimationUpdateContext(this, Dt));
		return;
	}""")
rep("""		Retarget.Evaluate_AnyThread(Output);
		if (Entree.bActif) PoseEntree(Output);
		else { AppliquerRegard(Output); AppliquerAction(Output); }
		return true;""", """		Retarget.Evaluate_AnyThread(Output);
		if (Entree.bActif) PoseEntree(Output);
		else { AppliquerPosture(Output); AppliquerMainsMur(Output); AppliquerRegard(Output); AppliquerAction(Output); }
		return true;""")
s += open(r'C:\dev\game\tools\personnage\posture.cpp.txt', encoding='utf8').read()
open(p, 'w', encoding='utf8').write(s)
print('ok')
