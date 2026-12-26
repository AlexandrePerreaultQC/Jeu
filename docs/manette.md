# Manette

Le jeu passe à la manette dès qu'on la branche, ou qu'on touche un de ses boutons, et revient au
clavier dès qu'on touche une touche ou la souris. Les textes d'aide suivent.

| Où | Quoi |
|---|---|
| `src/player/pad_rules.gd` | Boutons, sensibilité, noms Xbox / PlayStation / Nintendo. **Changer une commande = changer une entrée de `BUTTONS`.** |
| `src/player/gamepad.gd` | Détection, gâchettes changées en boutons, passage d'un mode à l'autre |
| `src/player/controls.gd` | `hit`, `held`, `label` : les mêmes pour le clavier et la manette |
| `src/ui/pad_menu.gd` | Cadre doré qui se promène sur n'importe quel écran (rien à ajouter dans un nouvel écran) |
| `src/ui/pad_keyboard.gd` | Clavier à l'écran pour les noms et les codes |

En partie (noms Xbox) : stick gauche marcher, stick droit regarder, RT attaquer, LT bloquer ou viser,
A sauter, B rouler, X ramasser ou monter à cheval, Y changer d'arme, LB se soigner, L3 courir,
R3 s'accroupir, touches fléchées pour les soins (haut, gauche, droite) et l'étal (bas), Affichage
pour la carte, Menu pour toutes les commandes. RB + RT pose un repère d'équipe. RB tenu change le rôle des autres boutons : avec LB,
Y ou une touche fléchée, on jette ; avec le stick droit, on règle la distance de la caméra.

Dans les menus : A valide, B revient, le stick droit fait défiler.

Pas encore fait : changer les boutons dans le jeu, vibrations, aide à la visée.

Essais : `tests/pad_test.gd` ; images : `tools/capture_pad.gd`. Les deux fabriquent des appuis.
