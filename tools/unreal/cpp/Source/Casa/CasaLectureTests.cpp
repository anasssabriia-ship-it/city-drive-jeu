#include "CasaLecture.h"
#if WITH_DEV_AUTOMATION_TESTS
#include "Misc/AutomationTest.h"

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FCasaLectureTest, "Casa.Donnees.LectureBornee", EAutomationTestFlags::EditorContext | EAutomationTestFlags::EngineFilter)
bool FCasaLectureTest::RunTest(const FString& Parametres)
{
	TArray<uint8> D { 3, 0, 'a', 'b', 'c', 42 };
	FCasaLecture R(D);
	TestEqual(TEXT("chaine UTF8 complete"), R.Chaine(), FString(TEXT("abc")));
	uint8 Valeur = 0; R.Lire(&Valeur, 1);
	TestEqual(TEXT("octet apres chaine"), Valeur, uint8(42));
	R.Lire(&Valeur, 1);
	TestFalse(TEXT("fin de fichier rejetee"), R.bValide);
	TestEqual(TEXT("sortie initialisee apres echec"), Valeur, uint8(0));
	TArray<uint8> Tronque { 255, 255, 'a' }; FCasaLecture T(Tronque);
	TestTrue(TEXT("chaine tronquee non allouee"), T.Chaine().IsEmpty());
	TestFalse(TEXT("longueur tronquee rejetee"), T.bValide);
	TArray<uint8> Vide; FCasaLecture V(Vide); uint32 Compte = MAX_uint32;
	V.Lire(&Compte, sizeof(Compte));
	TestFalse(TEXT("entete absent rejete"), V.bValide);
	TestEqual(TEXT("compteur absent initialise"), Compte, uint32(0));
	return true;
}
#endif
