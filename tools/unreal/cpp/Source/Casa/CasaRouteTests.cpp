#include "CasaReglesRoute.h"
#if WITH_DEV_AUTOMATION_TESTS
#include "Misc/AutomationTest.h"
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FCasaFeuxTest, "Casa.Route.CycleFeux", EAutomationTestFlags::EditorContext | EAutomationTestFlags::EngineFilter)
bool FCasaFeuxTest::RunTest(const FString&)
{
    for (int32 I = -2400; I <= 4800; ++I)
    {
        const double T = I / 100.0;
        TestFalse(TEXT("axes croises jamais verts ensemble"), CasaRoute::Feu(true,T) == ECasaFeu::Vert && CasaRoute::Feu(false,T) == ECasaFeu::Vert);
        TestTrue(TEXT("cycle periodique"), CasaRoute::Feu(true,T) == CasaRoute::Feu(true,T + 48));
    }
    TestTrue(TEXT("orange a 10 secondes"), CasaRoute::Feu(true,10) == ECasaFeu::Orange);
    TestTrue(TEXT("rouge a 12 secondes"), CasaRoute::Feu(true,12) == ECasaFeu::Rouge);
    TestTrue(TEXT("axe oppose vert a 12 secondes"), CasaRoute::Feu(false,12) == ECasaFeu::Vert);
    TestTrue(TEXT("lentille rouge exportee"), CasaRoute::CouleurLampe(FLinearColor::FromSRGBColor(FColor(58,5,5))) == ECasaFeu::Rouge);
    TestTrue(TEXT("lentille orange exportee distincte du rouge"), CasaRoute::CouleurLampe(FLinearColor::FromSRGBColor(FColor(58,42,5))) == ECasaFeu::Orange);
    TestTrue(TEXT("lentille verte exportee"), CasaRoute::CouleurLampe(FLinearColor::FromSRGBColor(FColor(5,58,16))) == ECasaFeu::Vert);
    TestTrue(TEXT("Y groupe A"), CasaRoute::GroupeA(FVector2D(0,1)));
    TestFalse(TEXT("X groupe B"), CasaRoute::GroupeA(FVector2D(1,0)));
    return true;
}
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FCasaPrioritesTest, "Casa.Route.Priorites", EAutomationTestFlags::EditorContext | EAutomationTestFlags::EngineFilter)
bool FCasaPrioritesTest::RunTest(const FString&)
{
    TestTrue(TEXT("axe principal prioritaire"), CasaRoute::Prioritaire(true,2,2,false,0,1,3));
    TestTrue(TEXT("rue secondaire ne reste pas bloquee indefiniment"), CasaRoute::Prioritaire(false,0,1,true,2,2,9));
    TestTrue(TEXT("arrivee simultanee departagee par identifiant"), CasaRoute::Prioritaire(true,2,1,true,2,2,3));
    TestFalse(TEXT("ordre oppose coherent"), CasaRoute::Prioritaire(true,2,2,true,2,1,3));
    return true;
}
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FCasaGeometrieTest, "Casa.Route.Trajectoires", EAutomationTestFlags::EditorContext | EAutomationTestFlags::EngineFilter)
bool FCasaGeometrieTest::RunTest(const FString&)
{
    CasaRoute::FCourbe C; C.Construire(FVector2D(-8,2), FVector2D(1,0), FVector2D(2,8), FVector2D(0,1));
    FVector2D P,D; C.Point(0,P,D);
    TestTrue(TEXT("raccord debut sans saut"), P.Equals(FVector2D(-8,2), .001));
    TestTrue(TEXT("tangente debut"), D.Equals(FVector2D(1,0), .001));
    C.Point(C.Longueur,P,D);
    TestTrue(TEXT("raccord fin sans saut"), P.Equals(FVector2D(2,8), .001));
    TestTrue(TEXT("tangente fin"), D.Equals(FVector2D(0,1), .001));
    for (int32 I=1; I<=32; ++I) TestTrue(TEXT("distance arc croissante"), C.Cumul[I] > C.Cumul[I-1]);
    TArray<FVector2D> Points{FVector2D(0,0),FVector2D(20,0)}; TArray<float> S{0,20};
    TestEqual(TEXT("progression reelle sur trottoir decale"), CasaRoute::Projection(Points,S,FVector2D(7,5),5),7.f);
    TestEqual(TEXT("projection bornee fin"), CasaRoute::Projection(Points,S,FVector2D(30,5),5),20.f);
    TestTrue(TEXT("cases negatives distinctes"), CasaRoute::Case(-1,0) != CasaRoute::Case(0,-1));
    return true;
}
#endif
