# Contrôles

- Écran « Contrôles » : bouton de l'écran de départ ou F2, aussi en partie (le jeu continue, le personnage s'arrête). Cliquer sur une case, appuyer sur une touche ou un bouton de souris ; Échap annule, Suppr vide. Une touche déjà prise est échangée. Gardé dans `user://controls.json`.
- La table des actions (nom, touches par défaut) est dans `src/player/controls.gd` : une commande de plus est une entrée de plus. Les textes d'aide écrivent `{action}` et passent par `Controls.fill`.
- Les touches sont des places physiques (ZQSD en AZERTY, WASD en QWERTY) ; carte, son, paroles, nouvelle partie et leçons suivent aussi la lettre.
- E par défaut ramasse, ouvre, monte et descend (`src/player/interaction.gd`) : en selle, descendre ; sinon prendre ou ouvrir ; sinon monter. Après avoir eu quelque chose à prendre, on attend `MOUNT_HOLD` avant de pouvoir monter. Donner deux touches différentes aux deux actions les sépare.
- X pose un repère d’équipe (équipes et duo, voir `duo.md`).
- Échap (ou Start à la manette) en partie : menu (reprendre, carte, contrôles, son, image, quitter en deux appuis). La partie continue. F1 affiche la liste des touches.
- Fixes : Échap, F2, F11 ou Alt+Entrée (plein écran, `src/view/fullscreen.gd`), la molette (caméra) et les raccourcis des menus (chiffres, H, N, P, J, O).
