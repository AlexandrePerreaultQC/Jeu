# Équipes de 3, 4, 6, 8 et résurrection

Demandes du joueur : « ajouter le mode 3, 4, 6 et 8 joueurs » ; des églises près des grandes villes où, contre 3 éliminations, on ramène un allié.

## Équipes

- Au menu : solo, duo, puis « Par 3, Par 4, Par 6, Par 8 » sur une ligne (touches 4 à 7, l'entraînement garde la 3). Même choix dans la salle.
- Les places sans ami sont prises par des bots alliés, comme en duo (`duo.md`). Les amis en réseau sont dans la même équipe (numéros qui se suivent).
- Toujours 50 combattants : 17, 13, 9 ou 7 équipes ; la dernière, faite de bots, est incomplète (2 membres).
- Tenue commune : l'équipe porte celle de son premier membre (l'hôte). Pas de tir ami. La dernière équipe gagne.

## Jetons d'âmes et résurrection (dès le duo)

- Chaque éliminé laisse un jeton d'âme, avec ceux qu'il portait. Les jetons des membres debout sont comptés ensemble. On les ramasse en passant à côté, sans touche ; une résurrection en dépense 3, le reste est gardé.
- Une église par ville moyenne ou grande (celles qui ont une enceinte), marquée d'une croix sur la carte. Sur son parvis, avec 3 jetons, la touche « Ramasser, ouvrir » (E) lance le rituel : 25 s sans bouger ni rien faire d'autre.
- Un coup reçu ou un pas l'interrompt ; les jetons restent. Colonne de lumière blanche et cloche pour les joueurs proches.
- L'allié revient à l'église à mi-vie, sans équipement. Un joueur à terre passe avant un bot.
- Les églises ferment quand la brume finale commence (ouverture du château). Une équipe entièrement tombée est éliminée.
- Bots : le meneur bot va ramener ses alliés (un joueur compris) ; les bots proches vont troubler un rituel adverse. Quand le meneur est un joueur, c'est lui qui décide.

## Où changer quoi

| Pour changer | Fichier |
| --- | --- |
| Modes, tailles, tenue commune | `MODES` dans `src/game/rules.gd` |
| Jetons, durée, vie rendue, portées, bots | `src/game/revive_rules.gd` |
| Règles du rituel | `src/game/revival.gd` |
| Emplacement des églises (niveaux de ville, taille) | `src/world/church_plan.gd` |
| Affichage | `src/ui/ritual_panel.gd`, `src/view/ritual_view.gd` |

Tests : `tests/revive_test.gd`. Images : `tools/capture_equipes.gd`.
