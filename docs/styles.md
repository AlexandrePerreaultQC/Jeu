# Styles retenus

**Style A, « Brume nordique »**, choisi le 26 décembre 2026 pour le ciel, la météo et le monde. Le bleu givre du site et de l'affichage en jeu est confirmé aussi ; les zones d'attaque des boss restent rouges.

Couleurs froides et sobres, sauge et bleu ardoise, aurore boréale la nuit, annonces d'attaque en rouge (Alexandre, 26 déc.). Logo : la forêt dans la brume (vert sapin `#153c35`, sauge `#7fa39b`, neige `#e8efee`).

| Sujet | Réglages | Qui l'applique |
|---|---|---|
| Ciel, lumière, météo | `MOMENTS` dans `src/view/sky_settings.gd` | graphismes (Finition) |
| Sol | couleurs de `src/world/ground_style.gd` | graphismes (Finition) |
| Aurore la nuit | `shaders/sky.gdshader` | graphismes (Finition) |
| Annonces des boss | `WARN`, `FILL`, `FLASH` de `src/view/zone_marks.gd` (communes à tous les boss) | boss |
| Bandeau du boss (maquette) | fond nuit `#061824`, filet `#82ebf5`, nom `#e1faff` en Marcellus (OFL), barre `#6ee1f0` | affichage en jeu |
| Site | titres en Marcellus, mer `#0f2b3a`, fond `#e6eef0`, boutons ronds `#8fe3d6`, toit `#2f6f80` | site |

Les valeurs exactes du jeu sont dans le correctif de référence `battle-royale/styles/style-A.patch` (dossier partagé du projet). La nuit y est plus bleue que sur les premières planches, pour que la cour du château ne verdisse pas.

À vérifier à l'application : un adversaire reste visible de nuit, sous la pluie et dans la brume (`tools/capture_sky.gd`), et les annonces rouges restent visibles sur le sable et la neige.
