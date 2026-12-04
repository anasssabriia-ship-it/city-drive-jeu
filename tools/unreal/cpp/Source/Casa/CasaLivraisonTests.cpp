#include "CasaLivraison.h"
#if WITH_DEV_AUTOMATION_TESTS
#include "Misc/AutomationTest.h"
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FCasaLivraisonTest, "Casa.Livraison.RecompenseUnique", EAutomationTestFlags::EditorContext | EAutomationTestFlags::EngineFilter)
bool FCasaLivraisonTest::RunTest(const FString& Parametres)
{
	FCasaLivraisonEtat E; E.bActive = true;
	TestFalse(TEXT("pas de livraison a pied"), E.Essayer(false, 0, 0));
	TestFalse(TEXT("pas de livraison en roulant"), E.Essayer(true, 0, 101));
	TestFalse(TEXT("pas de livraison loin"), E.Essayer(true, 10, 0));
	TestTrue(TEXT("livraison garee"), E.Essayer(true, 5, 0));
	TestEqual(TEXT("recompense"), E.Argent, 50);
	TestFalse(TEXT("pas de paiement multiple"), E.Essayer(true, 0, 0));
	E.bActive = true; E.bActive = false;
	TestFalse(TEXT("annulation sans paiement"), E.Essayer(true, 0, 0));
	TestEqual(TEXT("argent conserve"), E.Argent, 50);
	return true;
}
#endif
