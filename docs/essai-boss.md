# Essai des boss (outil à part)

`BossTest.exe` sert à essayer un combat de boss sans le chercher sur l'île. Le jeu des joueurs ne le contient pas : les boss restent à découvrir.

## Utiliser

Choisir l'arme, la seconde arme, l'armure et le bouclier, puis un boss. On arrive devant lui, armé, avec flèches, 3 bandages et 1 potion, sans brume ni adversaires.

- Recommencer : R (manette : la combinaison « Nouvelle partie », Menu avec la touche secondaire).
- Changer de boss : Retour arrière (manette : la combinaison « Entraînement : menu »).
- Les deux sont aussi en boutons (Échap libère la souris).

Aucun record ni défi, rien d'écrit dans les sauvegardes du jeu, pas de réseau ni de mise à jour. Pour une nouvelle version, on reconstruit l'outil.

## Construire

    godot --headless --path . --export-release "Essai boss Windows" build/essai-boss/BossTest.exe

Livraison comme le jeu : `BossTest.zip` (l'exe seul) coupé en `BossTest.zip.partaa` et `.partab`, avec `tools/Tester-boss.bat` à côté.

## Séparation d'avec le jeu

Tout est dans `boss_lab/`, hors de `src/` (qui est le jeu), exclu par le filtre de chaque préréglage de joueur ; la scène n'est lancée que par la fonctionnalité d'export `essai_boss`. Aucun drapeau ni fichier ne l'ouvre dans le jeu. Un nouveau préréglage de joueur doit exclure `boss_lab/*` : `tests/boss_lab_test.gd` le vérifie.

La liste des boss vient du catalogue (`boss: true` dans `creature_catalog.gd`), les armes de `rules.gd`. Réglages : `boss_lab/boss_lab_rules.gd`.
