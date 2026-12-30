# Réglages de partie

Depuis l'écran de départ, bouton « Réglages de partie ». En réseau, l'hôte a le même bouton
dans la salle ; ses réglages valent pour tous. Ils s'appliquent à la partie suivante, et
« Par défaut » remet le jeu d'origine. L'entraînement ignore les réglages.

## Niveaux des bots

« Niveau des bots » propose Facile, Normal, Difficile, « Selon ma cote » (le défaut) et
« Partie classée ». Les rangs, la cote et la force des bots qui en découle sont dans
`src/game/rank.gd` : les bots suivent la moyenne des cotes des joueurs, et hors classement
80 % de celle-ci. Seule une partie classée change la cote (gardée dans `user://cote.json`) ;
elle reprend tous les réglages d'origine. Choisir Facile, Normal ou Difficile
règle aussi « Habileté » et « Dégâts des bots » (20 et 40 %, 50 et 60 %, 100 et 100 %), que
l'on peut ensuite retoucher. Les gestes de chaque niveau (réaction, visée, garde, roulade,
parade, coups chargés) sont dans `src/bots/bot_levels.gd`. Mesures :
`tools/bench_duel.gd` (un contre un) et `tools/bench_levels.gd` (parties entières). Dans les
parties rapides en ligne, le serveur garde ses dégâts à 100 %.

Chaque niveau a aussi une « discipline » : la chance qu'un bot suive chacune des règles de
survie de `src/bots/survival.gd` (éviter les bagarres sans protection au début, rompre un duel
perdu, se soigner tôt, ne pas défier les gardes). Facile 25 %, Normal 70 %, Difficile 100 %.

## Fichier

Chaque changement est écrit dans `reglages.json` :

- à côté de l'exécutable, si un fichier `reglages.json` valable s'y trouve (il a priorité) ;
- sinon dans le dossier de l'utilisateur (`user://`, sous Windows
  `%APPDATA%\Godot\app_userdata\<nom du jeu>\`).

La page affiche le chemin exact. Exemple à modifier à la main, sans accents ni commentaires :

```json
{"players": 20, "map_size": 90, "weather": 1}
```

Les clés absentes prennent leur défaut, les clés inconnues sont ignorées, une valeur hors
bornes est ramenée dans les bornes, un fichier abîmé est ignoré.

## Ajouter un réglage

Une entrée dans `SETTINGS` (`src/game/match_settings.gd`) : la page, le fichier, les bornes et
l'envoi aux invités suivent. Puis lire la valeur là où elle agit, avec
`MatchSettings.value(data.settings, "cle")` ou `factor` pour un pourcentage. La liste des clés,
bornes et défauts est dans ce même fichier.

## Limites

- Taille de la carte : 90 à 100 %. La grille du terrain est fixe (2 km au plus) ; sous 90 %,
  des villages ou des repaires ne trouvent plus leur place. Sur une île réduite, une maison
  sans accès n'est pas bâtie, et quelques lieux isolés peuvent manquer.
- Joueurs : 2 à 50 (50 départs sur les plages), et au moins deux équipes.
