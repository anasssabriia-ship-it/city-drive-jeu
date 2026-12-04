# Casa : circulation et pietons ? 13 novembre 2026

Suite de la stabilisation, autorisee par ? ok vas-y ?. Sources de reference : tools/unreal/cpp/Source/Casa ; projet actif C:/dev/Casa ; copie de validation C:/dev/Casa-validation.

## Changements

- Feux visibles et voitures utilisent la meme horloge, avec cycle de 24 secondes (10 vert, 2 orange, 12 rouge), groupes A/B opposes. Les carrefours sont identifies a partir des vrais placements des poteaux. Le groupe de l'approche reste fixe dans les derniers metres d'une route courbe.
- Reservation exclusive des carrefours, verification de la place a la sortie, priorite des grands axes puis anciennete. Apres huit secondes une rue secondaire gagne le meme rang pour eviter une attente indefinie.
- Raccords de voies par courbes cubiques, suivies selon la distance parcourue ; freinage avant les virages, acceleration progressive et anticipation des vehicules/pietons/joueur presents physiquement devant la voiture.
- Apparition des voitures sans balayage depuis l'origine du monde. Hauteur corrigee selon le bas de chaque modele. Collision par boite de carrosserie au-dessus des roues : les coques importees ne doivent pas accrocher le sol. Les voitures bloquees par un obstacle statique peuvent etre remplacees apres 12 secondes, uniquement a plus de 30 m du joueur et hors champ ou masquees ; le troncon est alors evite pendant cette session.
- Progression des pietons mesuree par projection sur leur trottoir, sans recul artificiel du curseur dans les courbes ; anticipation a 3 m et detour conserve temporairement. Choix du trottoir suivant selon la continuite geometrique. Attente avant un raccord traversant une voie lorsque feux ou voitures ne permettent pas de passer.
- Desactivation en jeu des anciens composants de decor dont le modele est deja gere par ACasaInstances. Le niveau conserve ses acteurs pour l'editeur ; les objets charges par World Partition sont controles aussi. Cela retire les anciennes collisions du petit mobilier et les anciennes lentilles de feux superposees.
- Mesures exportees : circulation.json, pietons.json, franchissements.csv. Le scenario ? circulation ? exige une population et des deplacements effectifs, des passages a feux et des reservations valides.

## Verification

- Compilation native Windows et compilation du projet actif (journal final : compilation_circulation_active_reprise_20261113.log ; premier essai gene par la memoire puis une DLL temporairement utilisee, reprise reussie avec deux actions paralleles) ; cinq tests Unreal reussis (lecture bornee, recompense unique, cycle/couleurs des feux, priorites, trajectoires/projection). Journaux dans reports/tests_route_finaux_20261113.log.
- Executable final, 90 secondes : 49 voitures (35 roulantes, 14 garees), 70 pietons. 161 entrees aux carrefours, dont 35 a feux : aucun passage orange/rouge, aucune reservation manquante selon les evenements enregistres. 11372 m cumules par les voitures.
- Pietons : 6684 m cumules, 142 raccordements de rues, 3 reprises apres blocage, 0 alerte moteur de mouvement bloque. Ce sont des distances cumulees entre tous les personnages, pas le trajet du joueur.
- Les contacts existent encore : 18098 images-voitures avec contact (ce nombre compte les tentatives repetees, pas des accidents distincts), 15 remplacements hors vue. Plusieurs geometries routieres/tremies restent a corriger.
- Profil stationnaire natif, 1280x720, ombres classiques, GI/reflexions reduites, chauffe de 15 s exclue : 83.93 FPS moyens, p95 13.781 ms, p99 14.710 ms, 2304.6 Mio de RAM. Une seule image depasse 50 ms (152.755 ms, capture PNG pendant le test). Valeur locale a ce profil, sans garantie sur toute la carte.
- Scenario entree/sortie S600 avec vie urbaine : termine, code 0 et aucune erreur critique ; une alerte de mouvement d'un pieton figure dans cet essai.
- Trois vues du meme carrefour a 20 s d'intervalle ; les deux premieres ont ete inspectees et montrent le changement des feux et le deplacement des voitures/pietons. 123 anciens composants de decor remplaces dans cette zone. Voir carrefour_visuel/000_carrefour_0.png et 001_carrefour_1.png.
- Relancement apres installation dans C:/dev/Casa-builds/Windows : 20 secondes, code 0, aucune erreur critique ; une reprise et une alerte moteur de pieton restent presentes dans cet essai court.
- Donnees binaires et parametres lumiere.ini de la version Windows verifies contre le projet actif (verification_circulation_donnees.json).

Les premiers essais ont volontairement ete conserves dans comparaisons/unreal_circulation_20261113 : ils ont expose les defauts de projection, de hauteur, de composants anciens et de groupe de feux. executable_circulation est un essai intermediaire ayant echoue ; il ne constitue pas la version livree.

## Limites

Trafic encore cinematique, avec une seule voiture reservee par carrefour ; pas de simulation complete des voies multiples, clignotants ou depassements. Les mannequins des pietons restent temporaires. Certaines geometries de routes/tremies peuvent encore bloquer une voiture ; les contacts et remplacements sont comptabilises, pas masques par un faux bilan ? zero collision ?. Les mesures ne valident pas toute la ville ni une conduite manuelle prolongee.

## Sauvegarde et reprise

Avant cette intervention : D:/Casa-backups/avant-circulation-20261113, avec inventaire. Version livree : C:/dev/Casa-builds/Windows, avec Jouer.cmd et le raccourci Bureau existant. Ancienne version intacte : C:/dev/Casa-builds/Windows-stabilisation-20261113. Nouvelle sauvegarde du projet : D:/Casa-backups/circulation-20261113. Les reglages plus clairs de lumiere.ini ont ete repris du projet actif. Aucun ajout de police, aucun push.
