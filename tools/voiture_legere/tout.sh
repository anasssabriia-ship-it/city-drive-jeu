#!/bin/bash
# Passe toutes les voitures listées dans l'outil (journal par voiture dans comparaisons/voiture_legere/<nom>/journal.txt)
cd "$(dirname "$0")"
for n in "$@"; do
  mkdir -p ../../comparaisons/voiture_legere/$n
  python3 voiture_legere.py voitures/$n.json --vues > ../../comparaisons/voiture_legere/$n/journal.txt 2>&1
  echo "$n: $(grep -E '^OK|failed|too big' ../../comparaisons/voiture_legere/$n/journal.txt | tail -1)"
done
