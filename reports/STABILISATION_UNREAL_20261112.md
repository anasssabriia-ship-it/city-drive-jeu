# Stabilisation de Casa — 12 novembre 2026

## Périmètre et sauvegardes

Projet actif : `C:\dev\Casa`. Sources C++ versionnées : `tools/unreal/cpp/Source/Casa`.
Compilation et essais réalisés dans une copie indépendante `C:\dev\Casa-validation`, pour conserver le travail de mer/boulevards en cours dans le projet principal.

- État initial complet hors caches : `D:\Casa-backups\avant-stabilisation-20261112` (6 708 fichiers, environ 2,7 Go ; robocopy sans échec).
- État corrigé : `D:\Casa-backups\stabilisation-20261112`, avec inventaire CSV.
- Contrôle des empreintes du projet, de la configuration, des sources critiques et des données : `reports/verification_sauvegarde.json`. Tous les fichiers comparés sont identiques.
- Configuration et fichier projet également conservés sous `tools/unreal/projet` ; le jeton généré du serveur Android n'est pas recopié dans cette configuration versionnable.
- Aucun envoi GitHub ni suppression des sources Three.js/Godot. Les modifications du travail de mer ont été conservées.

## Corrections effectuées

### Sol et conduite

Le contrôle de route a révélé un support absent près de (-41,29 ; -114,63) m. Le générateur du plancher excluait les grandes bornes rectangulaires d'une trémie ; cette exclusion englobait une rue voisine sans rapport avec l'ouverture souterraine.

`sol_bin.py` utilise maintenant les polygones `cut` des fichiers de trémie avec une marge de 2 m. Les autres creux conservent leur exclusion. Le fichier généré contient 656 bandes, contre 634 dans l'ancien journal. Le test vérifie que la rue problématique est couverte **et qu'aucune bande n'intersecte les ouvertures souterraines**.

Le diagnostic de conduite teste aussi les collisions simples si une recherche complexe échoue, et le signale explicitement. Les alertes initiales n'ont pas été simplement supprimées : le support réel a été corrigé, puis le trajet a été refait.

Le trafic utilise désormais un déplacement avec sweep. En cas d'obstacle latéral, son curseur sur le réseau routier n'avance pas artificiellement derrière l'obstacle. L'approche de la S600 s'annule si le joueur n'a pas atteint la porte après le délai, au lieu de démarrer l'animation à distance.

### Piétons

- Demi-tour corrigé : conserver le côté physique du trottoir, sans le changer en inversant le sens du tronçon.
- Choix du trottoir le plus proche au raccordement entre rues.
- Apparition refusée sur les pentes trop fortes et dans les endroits fermés dans les deux directions ; le moteur ne déplace plus automatiquement le point de spawn vers une jardinière ou un muret.
- Anticipation du mobilier/murs par sondes, avec demi-tour possible ; éviter les autres personnages par RVO.
- Reprise après manque de progrès sans téléportation. Un personnage durablement piégé peut être remplacé seulement loin et hors vue.
- Arrêt anticipé des sondes lorsque la direction tout droit est libre : le score est déjà maximal, les sept sondes supplémentaires seraient inutiles.

Le test long intermédiaire a montré que l'absence de messages « stuck » ne suffisait pas : certaines reprises bouclaient. Les contrôles de spawn, le RVO et l'élargissement des directions sondées ont été ajoutés après ce constat. La circulation piétonne reste un premier système de suivi de rues, pas une navigation complète dans toute la ville.

### Fichiers et exécutable

- Lecteur borné partagé pour les fichiers binaires, contrôles des tailles, compteurs et indices de routes.
- Dépendances runtime explicites pour `instances.bin`, `routes.bin`, `sol.bin`, `lumiere.ini`.
- Dossiers d'assets chargés dynamiquement déclarés pour le cook ; références normales de la carte conservées.
- Cible Windows de cette build : DirectX 12 / Shader Model 6. Les ombres virtuelles sont désactivées par défaut, conformément au lancement stable existant.
- Le script de lancement n'arrête plus tous les éditeurs Unreal et préfère l'exécutable autonome lorsqu'il existe.

### Première mission et son

- Deux boucles essence existantes importées dans `/Game/Casa/Audio`, en boucle ; mélange et hauteur suivent le régime du moteur de la S600. N reste le bouton de coupure du son.
- T : commencer/annuler une livraison de quartier. Rejoindre la balise en S600 et s'arrêter rapporte 50 DH, sauvegardés localement.
- Pas de paiement à pied, à distance, en roulant ou plusieurs fois pour la même livraison : test automatisé dédié.
- Pas de police ajoutée. Crédit audio issu du fichier de crédits existant du projet : Joseph SARDIN / LaSonotheque.org / BigSoundBank.com (CC0 selon ce fichier).

## Validation enregistrée

| Vérification | Résultat constaté |
|---|---|
| Compilation C++ de la copie de validation | Réussie. |
| Tests Unreal `Casa.Donnees.LectureBornee` et `Casa.Livraison.RecompenseUnique` | 2 succès, 0 échec, 0 avertissement de test. Rapport `reports/tests_unreal/index.json`. |
| Tests Python du plancher réel et des ouvertures | 3 succès. |
| Entrée/conduite/sortie, avec les piétons corrigés | Entrée et sortie terminées ; processus sorti avec 0 ; aucune erreur critique ni alerte « stuck ». `comparaisons/unreal_stabilisation_20261112/entree_finale`. |
| Parcours départ, corniche Aïn Diab, Megarama, chacun aller/retour | 6 parcours, 1 092 m effectivement roulés ; 0 trou, 0 chute, 0 blocage. `conduite_sol_corrige/resultat.json`. |
| Test prolongé avec vie urbaine | 75 s, dont 15 s initiales exclues des statistiques ; pas d'erreur critique ni d'alerte « stuck ». `fluidite_pietons_corriges`. |
| Scripts PowerShell de construction, lancement, sauvegarde, validation | Aucune erreur de syntaxe détectée. |

Les six parcours sont des tronçons locaux représentatifs, avec déplacements du véhicule entre zones. Ce n'est pas un trajet continu entre les trois quartiers ni une validation de l'intégralité de Casablanca. Le test de conduite est fait sans trafic pour isoler sol/physique ; les piétons et le trafic sont présents dans les essais stationnaire et entrée/sortie.

## Mesures et limites

La mesure stationnaire `fluidite_pietons_corriges` a enregistré 2 584 images après la chauffe : 43,04 FPS moyens, p95 24,343 ms, p99 25,856 ms ; environ 4 553 Mio de mémoire physique de processus. Résolution demandée : 1280×720, rendu natif, ombres classiques, GI/reflets réduits. Cette mesure précède l'optimisation d'arrêt anticipé des sondes.

Une image dépasse 100 ms (maximum 666,7 ms). La séance demande une capture PNG à 25 s : les mesures brutes incluent cette opération ; ne pas présenter cette valeur comme un gel de conduite reproduit. Les métriques des essais d'entrée/sortie, qui prennent de nombreuses captures, ne servent pas de référence de fluidité.

Les compilations, imports et rapports se trouvent dans `reports/`. Les captures et temps d'image bruts sont sous `comparaisons/unreal_stabilisation_20261112/`.

## Livraison finale — 13 novembre 2026

**Construction Windows réussie**, code de sortie 0, en 9 min 6 s pour la dernière construction. Journal : `reports/build_windows_final.log`. La préparation initiale et les tentatives interrompues ne sont pas incluses dans cette durée.

- Jeu : `C:\dev\Casa-builds\Windows\Casa.exe` ; lancement avec les réglages validés : `Jouer.cmd` dans le même dossier.
- Raccourci Bureau : **Jouer Casa - Unreal**.
- Environ **2,82 Gio** pour le dossier livré. Il faut conserver les sous-dossiers Casa et Engine avec l'exécutable ; l'exe seul n'est pas portable.
- Les quatre fichiers de Donnees sont présents dans l'archive. Les crédits et licences existants du jeu sont copiés dans Licences.
- Le projet actif a également été recompilé avec succès ; les sources de stabilisation ne sont donc pas seulement présentes dans la copie de validation.

### Tests dans le vrai exécutable Windows

| Essai | Résultat |
|---|---|
| `executable_entree` | Montée au volant et sortie terminées, code 0, aucune erreur critique ni alerte « stuck ». |
| `executable_conduite` | Six parcours terminés, zéro trou, zéro chute, zéro blocage ; chargement des quartiers départ/corniche/Megarama validé sur ces tronçons. |
| `executable_fluidite` | 75 s avec vie urbaine, code 0, aucune erreur critique ni alerte « stuck ». |

Le journal confirme le chargement des 93 modèles, de 2 822 465 placements disponibles, des 656 bandes de plancher et du réseau de 51 721 nœuds / 71 330 tronçons. Aucun message d'erreur ni modèle runtime manquant n'a été trouvé dans les trois journaux de l'exécutable.

**Mesure finale hors éditeur**, après 15 s de chauffe, au point de départ, rendu natif 1280×720 avec les mêmes réglages réduits que les autres essais :

- 3 866 images enregistrées ; **64,42 FPS moyens**.
- p50 **15,467 ms** ; p95 **16,527 ms** ; p99 **17,796 ms**.
- Maximum **149,695 ms** ; une seule image au-delà de 50 ms et de 100 ms. La séance inclut une demande de capture PNG.
- Mémoire physique du processus au relevé : environ **2 397 Mio**.

Ces valeurs décrivent une scène stationnaire et les réglages testés ; elles ne garantissent pas 64 FPS partout dans Casablanca. La différence avec les mesures intermédiaires inclut à la fois le passage au binaire autonome et l'optimisation des sondes : on ne peut pas attribuer le gain à une seule modification.

La livraison a un test unitaire de paiement/annulation/non-duplication ; une livraison complète n'a pas été jouée manuellement pendant cette validation. Les piétons ont encore des reprises de direction et restent à affiner ; aucun système complet de navigation, de priorités aux feux ou de police n'est annoncé comme terminé.
