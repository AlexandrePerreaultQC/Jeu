# Défis

Étape 4 de la feuille de route : une simple liste à accomplir, hors ligne. Aucun classement, aucune récompense en jeu, aucun avantage au combat.

## En jeu

- Écran de départ et écran de fin : bouton « J · Défis » ou touche J ; J ou Échap pour fermer. Ouverte, la liste garde les touches pour elle (ni nouvelle partie ni choix de mode).
- Chaque défi montre son avancement : total cumulé, meilleure partie, meilleur rang, ou « Accompli ».
- L'écran de fin annonce « Défi accompli : … » (deux noms au plus, les autres sont comptés).
- Comme les records, une partie compte quand le sort de l'équipe est joué. Abandonnée avant (R de son vivant), elle ne compte pas, même si le but était atteint. Les parties en réseau comptent aussi.

## Succès des boss

Un par boss (chaque version compte), plus « Fléau des géants » quand tous sont tombés, d'une partie à l'autre. Le dernier coup vaut pour toute l'équipe. Contrairement aux autres défis, il est acquis dès que le boss tombe, en ligne comme hors ligne, et annoncé sur-le-champ.

Un nouveau boss (`boss: true` dans `creature_catalog.gd`) demande sa ligne dans `LIST` et le but de `all_bosses` augmenté d'un : `tests/challenges_test.gd` le vérifie.

## Départs à débloquer

On commence avec un seul objet, choisi sur l'écran des plages. La dague est offerte ; chaque autre départ s'ouvre par un défi « Départ : … ». « Coffre au hasard » tire l'un de tous les autres départs, débloqué ou non. Le déblocage est gardé chez le joueur : le serveur ne le vérifie pas.

Ajouter un départ : une ligne dans `LIST` (`src/game/departures.gd`) et son défi dans `challenges.gd`. « Les 10 premiers » demande aussi d'être dans la première moitié des équipes.

## Ajouter un défi

Une ligne dans `LIST` (`src/game/challenges.gd`), à la place voulue à l'écran :

| Champ | Sens |
| --- | --- |
| `title`, `text` | Textes ; `{goal}` est remplacé par le but |
| `of` | Statistique de `stats.gd`, ou `rank`, `won`, `crown_won` |
| `goal` | Valeur à atteindre |
| `at_most` | Il faut descendre jusqu'au but (rang) |
| `total` | Additionné d'une partie à l'autre ; sinon en une seule partie |
| `mode` | Seulement ce mode (`solo`, `duo`) |

Si rien ne compte encore la chose : une ligne dans `STATS` (`src/game/stats.gd`) avec `feat: true` et sans `label` (pour ne pas charger l'écran de fin). Un événement de la partie suffit souvent (`event`, `who`, `flag`, `melee`, `place`).

La clé d'un défi sert à la sauvegarde : la changer remet son avancement à zéro. Changer un but ne retire pas un défi déjà accompli ; un but baissé n'est validé qu'à la partie suivante.

## Sauvegarde

`user://challenges.json` : des clés de défis et des nombres, rien qui désigne le joueur. Fichier absent ou abîmé : on repart de rien. D'une autre version : on garde les défis que l'on reconnaît. Lecture et écriture passent par `src/game/local_file.gd`, partagé avec les records. Les tests et les outils n'écrivent rien.

## Le serveur

Il compte, et envoie au seul joueur concerné ses compteurs (`feats`) avec ses statistiques, à sa mort puis à la fin. L'avancement est gardé chez le joueur : sans classement ni récompense, un fichier modifié ne trompe que son propriétaire. Un serveur en ligne qui devrait s'y fier les garderait lui-même (étape 5).

## Tests et images

`tests/challenges_test.gd`. `tools/capture_challenges.gd` produit `captures/defis_*.png`.
