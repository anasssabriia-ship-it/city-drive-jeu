#pragma once
#include "CoreMinimal.h"

// Lecture bornée des fichiers générés : aucun compteur du fichier ne doit autoriser une copie hors limites.
struct FCasaLecture
{
	const TArray<uint8>& Donnees;
	int64 Position = 0;
	bool bValide = true;

	explicit FCasaLecture(const TArray<uint8>& D) : Donnees(D) {}
	int64 Reste() const { return bValide ? Donnees.Num() - Position : 0; }
	bool Exiger(bool Condition) { bValide &= Condition; return bValide; }
	void Lire(void* Dest, int64 N)
	{
		if (!Exiger(N >= 0 && N <= Reste())) { if (N > 0) FMemory::Memzero(Dest, N); return; }
		FMemory::Memcpy(Dest, Donnees.GetData() + Position, N); Position += N;
	}
	FString Chaine()
	{
		uint16 N = 0; Lire(&N, sizeof(N));
		if (!Exiger(N <= Reste())) return FString();
		FString Texte(FUTF8ToTCHAR(reinterpret_cast<const ANSICHAR*>(Donnees.GetData() + Position), N));
		Position += N; return Texte;
	}
};
