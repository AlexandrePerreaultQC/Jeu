# Le dragon de la montagne (boss caché)

Demandé par Alexandre le 26 décembre 2026. Rien ne l'annonce sur la carte : il faut le trouver.

Trois dragons depuis le 28 décembre (choix 25.1 à 25.3 d'Alexandre), un seul par île, tiré de son numéro : le Vieux Roi des glaces, le Dragon des aurores et le Dormeur sous la colline. Ils ont 22 attaques communes, cinq ou six à eux et chacun son butin (tableau dans `creatures.md`). La montagne, l'énigme et l'œuf sont les mêmes.

## Ce que vit le joueur

1. **La placette.** Au pied de la plus haute montagne, trois statues (renard, corbeau, loup), une stèle et une porte de glace qui barre le sentier. La stèle montre les trois bêtes dans un ordre, marqué d'un, deux et trois points ; cet ordre change à chaque partie.
2. **L'énigme des trois échos.** On frappe les statues au corps à corps, dans l'ordre de la stèle. Un écho juste allume un cristal et chante une note. Une erreur remet tout à zéro et réveille trois gobelins. Le bon ordre fend la glace.
3. **La montée.** Une corniche fait presque le tour de la montagne, le vide d'un côté, avec des replats. Des plaques de verglas emportent vers le bas qui s'y tient debout : les petites se contournent, les deux grandes barrent tout le sentier et se passent accroupi.
4. **Le nid.** Au sommet, un grand plateau, six rochers et un œuf. Le dragon n'est pas là.
5. **L'œuf.** Trois coups le brisent. Le dragon paraît alors loin dans le ciel en criant (toute l'île l'entend et lit l'annonce), descend en spirale en dix secondes et se pose au milieu du plateau.
6. **Le combat.** Il mord, fouette de la queue, bondit, et souffle une brume glacée qui blesse et gèle (on avance presque deux fois moins vite pendant quelques secondes) ; les rochers arrêtent le souffle. À deux tiers puis un tiers de sa vie, il s'envole, tourne au-dessus du plateau en faisant pleuvoir le givre, puis se repose lourdement : il reste alors planté un long moment, c'est l'heure de frapper. On ne le touche qu'au sol, au corps à corps (ou à l'arc). Une tourmente couronne le sommet pendant tout le combat : on la voit de loin, et ses rugissements portent à 900 m.
7. **La récompense.** Selon le dragon, la lame de givre (ses coups gèlent), la lance des aurores ou le pavois de la colline, avec deux potions et une armure de niveau 3.

S'il perd de vue tout le monde, il reprend sa vie et le combat recommence du début.

## Où changer quoi

| Pour changer | Fichier |
| --- | --- |
| Taille du plateau, pente et largeur du sentier, replats, rochers, verglas, statues, coups de l'œuf, arrivée et envols | `src/world/dragon_catalog.gd` |
| Quels dragons peuvent venir | `KINDS` dans `src/world/dragon_catalog.gd` |
| Vie, armure, attaques et butin de chacun | `mist_dragon`, `aurora_dragon`, `hill_dragon` dans `KINDS`, `src/creatures/creature_catalog.gd` |
| Les attaques (portée, élan, repos, cadence) | communes : `dragon_…` ; propres : `king_…`, `aurora_…`, `hill_…` dans `MOVES`, `src/creatures/boss_catalog.gd` |
| Dégâts et gel de ses attaques, lame de givre, force du gel | `ATTACKS`, `WEAPONS`, `CHILL_PACE` dans `src/game/rules.gd` |
| Allure et lumières de chacun ; articulations, attitudes et gestes communs | `LOOKS` ; `SHAPE`, `POSES`, `GESTURES` dans `src/view/dragon_view.gd` |
| Statues, stèle, porte, verglas, tourmente | constantes de `src/view/dragon_site_view.gd` |
| Sons | `dragon_cry`, `dragon_roar`, `echo_…`, `ice_crack`, `egg_crack` et `DRAGON_SOUNDS` dans `src/audio/sound_catalog.gd` |
| Annonces | `DRAGON_NEWS` dans `src/ui/hud.gd` |
| Modèles | `tools/concepts/ia/dragon/` (les dragons, voir `modeles.md`), `tools/blender/sommet.py` (le lieu, la lame) |

## Comment c'est fait

- `src/world/dragon_plan.gd` pose la montagne à la fin de la génération : il choisit le plus haut sommet où tout tient, le coiffe d'un plateau, taille la corniche, vérifie que la placette est accessible et le sommet fermé, sinon il défait et essaie ailleurs. Une petite île sans relief n'a pas de dragon (`IslandData.dragon` vide).
- `src/game/dragon_quest.gd` tient l'état de la partie (`SEALED`, `OPEN`, `AWAKE`, `DONE`) : énigme, porte, œuf, arrivée, envols. Le combat au sol est celui des autres boss (`boss_brain.gd`, `boss_moves.gd`).
- Les joueurs bougent chez eux : le serveur refuse de traverser la porte close et de remonter le verglas debout (`claim_ok`).
- Le serveur n'envoie l'ordre des statues qu'aux joueurs proches de la stèle ; le dragon, lui, est envoyé à tout le monde.

## Essais

- `tests/dragon_test.gd` : montagne, énigme, porte, verglas, œuf, arrivée, envols, gel, butin, vues.
- `godot --headless --path . -s tools/bench_bosses.gd -- hill_dragon --combats=10` : combats d'un joueur simulé (épée, armure 3, bouclier 2) qui esquive comme un bot moyen, sur l'île 1. Le 28 décembre : 7, 10 et 8 victoires sur 10 contre le Vieux Roi, le Dragon des aurores et le Dormeur, en un peu plus de deux minutes. La difficulté réelle reste à juger par Alexandre.
- Images : `tools/capture_dragon.gd`.

## Limites connues

- Des bots tentent aussi la quête (`src/bots/dragon_hunt.gd`) : au plus trois, dans certaines parties, près de la montagne et en état. Ils lisent la stèle, frappent les statues, montent, réveillent le dragon, se mettent derrière un rocher pour se soigner et redescendent. En parties de bots, le dragon s'éveille environ une fois sur six ; un humain ne l'a pas encore vu.
- Tard dans la partie, la brume peut recouvrir la montagne.
- Le dragon n'a pas de collision chez le joueur : on peut entrer dans son corps à l'écran (le serveur, lui, compte bien sa carrure pour les coups).

## Où la montagne se pose

`dragon_plan.gd` bâtit la montagne sur le plus haut sommet où elle tient, puis vérifie que le sol n'a bougé ni sous un bâtiment, ni devant une porte, ni sur une route, et qu'on vient à pied jusqu'à la placette ; sinon il défait et essaie une autre corniche ou un autre sommet (`BUILDS`, `PER_SUMMIT`). Sur 40 îles d'essai, 39 ont leur dragon ; une île sans place n'a ni montagne ni quête (`IslandData.dragon` vide), et tout le reste marche.

## Au sol, il reste sur son plateau

Un élan ou un bond pouvait le faire tomber sur la corniche, d'où il ne remontait jamais (trouvé par la chasse aux bogues du 26 décembre). `dragon_quest.hold`, après les déplacements et les attaques, le ramène à `HOLD_RADIUS` du milieu.

## Règles ajoutées à la relecture

- Debout sur le verglas, rien ne remonte : ni bottes, ni monture (`DragonPlan.no_climb`, chez le client ; le serveur ne croit que l'accroupissement qu'il a lui-même constaté).
- Les gobelins de l'énigme : au plus `WAKE_MAX` réveils par partie, et aucun tant que les précédents vivent.
- Une montagne dont le sommet se rejoindrait porte close est défaite (vérifié à la génération).
