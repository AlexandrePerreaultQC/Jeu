# Modes Solo et Duo

Demande d'Alexandre : « ajouter le mode groupe de 2 avoir un alier ça pourrait être bien. L'alier bot doit être un minimunement intéligent et travailler en équipe avec nous. »

## Règles

- Au lancement hors ligne, on choisit « Solo » ou « Duo avec un allié » (souris, ou touches 1 et 2). R relance dans le même mode ; l'écran de fin permet d'en changer.
- En duo, la partie se joue en 25 duos. Le dernier duo debout gagne, même si l'un des deux est tombé.
- Les coéquipiers partent côte à côte sur la même plage.
- Aucun dégât entre alliés : coups, flèches et charge traversent l'allié et sa monture. La brume, elle, blesse toujours.
- Le rang compte les équipes (1 à 25). Il tombe quand le dernier de l'équipe tombe.
- Les portes s'ouvrent comme en solo : à 10 combattants vivants ou à 20 minutes.
- Mort avec un allié debout : la caméra le suit (« Votre allié se bat encore ») jusqu'à la fin de l'équipe ou de la partie. R permet de repartir tout de suite. Ensuite, on peut regarder les autres (`apres-mort.md`).
- À l'écran : barre de l'allié (vie, distance, arme, « à terre »), triangle sur la boussole, anneau sur la carte, signe rose au-dessus de sa tête (sa tenue reste celle qu'il a choisie), compteur « Duos restants ».

## Ce que fait l'allié

Le meneur est l'humain de l'équipe, sinon le plus petit numéro encore vivant. Les duos de bots jouent avec le même code.

- Il suit à 5 m environ, court pour rattraper, s'écarte s'il est collé. En équipe de plus de deux, chacun tient sa place autour du meneur (`FORMATION` dans `teamwork.gd`) et garde ses distances avec les autres. Il entre avec le meneur dans les maisons, ou attend à côté de la porte s'il n'y a pas de place. Le joueur le traverse : il ne bloque jamais un passage.
- Il prend pour ennemi celui qui frappe son équipe ou celui que le meneur frappe (combattant, garde, bête dangereuse), sans s'éloigner de plus de 25 m du meneur. Il ne tire pas quand le meneur est sur la ligne.
- Il fouille autour du meneur : ramasse armes et armures, ouvre les coffres. Avec un meneur humain il va jusqu'à 20 m à l'arrêt, 16 m au pas, 10 m en course, lui laisse ce qui lui sert à moins de 6 m, et laisse un objet à un allié plus près qui en a besoin.
- Il vole parfois (environ un allié sur trois selon le village), avec les conséquences habituelles : témoins, gardes, avis de recherche.
- Meneur sous 50 PV et sans soin : il dépose un bandage ou de la nourriture à ses pieds (30 s entre deux dons).
- Il se soigne et fuit comme les autres bots, vers le meneur si possible.
- Il ne reste pas mourir dans la brume pour un meneur qui s'y attarde.
- Meneur sur un rempart, une tour ou à l'étage : il monte le rejoindre (à 3 m), ne fouille que ce qui est au même niveau, et redescend avec lui.
- Meneur à cheval : il prend un cheval proche, sinon il court. Meneur mort : il joue comme un bot ordinaire.
- Meneur bot seulement : il ralentit ou attend son coéquipier, et ne prend pas le seul cheval.

## Repère d'équipe

X (reconfigurable ; manette : RB + RT) pose un repère là où l'on vise, à 300 m au plus. Seule l'équipe le voit (monde, carte, boussole) et l'entend, 12 s, un par joueur, au plus un toutes les 1,5 s. L'hôte valide la portée et la fréquence et ne le met que dans les instantanés de l'équipe. Les alliés bots s'y rendent quand ils n'ont ni ennemi, ni brume, ni soin à faire. Réglages : `src/game/ping_rules.gd`.

## Où changer quoi

| Pour changer | Fichier |
| --- | --- |
| Modes (nom, taille d'équipe, textes) | `MODES` dans `src/game/rules.gd` |
| Couleur de l'allié | `ALLY_COLOR`, même fichier |
| Écart des coéquipiers au départ | `MATE_GAP` dans `src/game/match_sim.gd` |
| Distances, délais, soins donnés, créatures combattues | constantes en tête de `src/bots/teamwork.gd` |
| Qui est allié de qui | `Fighter.allied` (la seule règle) et `Fighter.team` |
| Écran de choix du mode | `src/ui/mode_menu.gd` |

Les équipes de 3, 4, 6 et 8 et la résurrection (dès le duo) : voir `equipes.md`.

## Ligne de commande

`--mode=duo` pour le jeu et pour le serveur (`src/net/server_main.gd`). Avec `--seed`, `--mode`, `--promenade` ou `--connect`, et quand un outil charge la scène lui-même, l'écran de départ ne s'affiche pas.

## Un humain à la place de l'allié

Sur le serveur, les équipes suivent les numéros : les joueurs 1 et 2 sont ensemble, 3 et 4 aussi. Lancer le serveur avec `--mode=duo` et connecter deux joueurs avant le départ suffit : aucun bot ne prend alors la place de l'allié. Un joueur qui part est remplacé par un bot, qui suit son coéquipier humain. Depuis le jeu, la salle d'attente fait de même (`reseau.md`). Ce qui manque encore : rejoindre une partie commencée, choisir son coéquipier.

## Limites connues

- L'allié ne court pas plus vite que le joueur : distancé, il ne revient qu'à l'arrêt ou au pas.
- Il ne traverse pas l'eau profonde à la nage.
- Il ne réagit qu'aux coups qui touchent ou qu'on bloque, pas à une flèche qui manque.
- Le seul ordre possible est le repère d'équipe (ci-dessous).

## Tests et mesures

`tests/team_test.gd` pour les règles, l'allié et le réseau. `tests/match_batch.gd -- --mode=duo` joue des parties entières et imprime le temps de calcul, la part de blocage et la distance entre coéquipiers bots. `tools/capture_duo.gd` produit les images `captures/duo_*.png`.
