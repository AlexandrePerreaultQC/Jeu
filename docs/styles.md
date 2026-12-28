# Styles retenus

**Style A, « Brume nordique »**, choisi par Alexandre le 26 décembre 2026 pour le ciel, la météo et le monde. Le bleu givre du site et de l'affichage en jeu est confirmé aussi ; les zones d'attaque des boss restent rouges.

Couleurs froides et sobres, sauge et bleu ardoise, aurore boréale la nuit, annonces d'attaque en rouge (Alexandre, 26 déc.). Logo : la forêt dans la brume (vert sapin `#153c35`, sauge `#7fa39b`, neige `#e8efee`).

| Sujet | Réglages | Qui l'applique |
|---|---|---|
| Ciel, lumière, météo | `MOMENTS` dans `src/view/sky_settings.gd` | graphismes (Finition) |
| Sol | couleurs de `src/world/ground_style.gd` | graphismes (Finition) |
| Aurore la nuit | `shaders/sky.gdshader` | graphismes (Finition) |
| Annonces des boss | rouges (précision d'Alexandre) : `src/view/zone_marks.gd` | boss |
| Bandeau du boss (maquette) | fond nuit `#061824`, filet `#82ebf5`, nom `#e1faff` en Marcellus (OFL), barre `#6ee1f0` | affichage en jeu |
| Site | titres en Marcellus, mer `#0f2b3a`, fond `#e6eef0`, boutons ronds `#8fe3d6`, toit `#2f6f80` | site |

Les valeurs exactes du jeu sont dans le correctif de référence `battle-royale/styles/style-A.patch` (dossier partagé du projet). La nuit y est plus bleue que sur les premières planches, pour que la cour du château ne verdisse pas.

À vérifier à l'application : un adversaire reste visible de nuit, sous la pluie et dans la brume (`tools/capture_sky.gd`), et les annonces rouges restent visibles sur le sable et la neige.

## Villes et zones (maquettes du 27 décembre 2026)

Images : `battle-royale/designs/lot5-*.jpg` et `lot6-*.jpg` du dossier partagé ; scènes : `tools/concepts/places.py` et `zones.py`. Ce sont des maquettes simples : elles fixent le plan, les couleurs et l'ambiance, pas les modèles exacts.

| Lieu | Choix d'Alexandre |
|---|---|
| Bourg | 40.1, la place aux colombages |
| Haute ville | les trois (41.1 cité d'ardoise, 41.2 terrasses, 41.3 canaux), comme trois villages |
| Château | 42.2, la citadelle noire, avec plusieurs entrées |
| Plages | 43.2, la côte des épaves |
| Forêts | les trois (44.1 arbres géants, 44.2 marais aux lucioles, 44.3 pierres levées) |
| Fermes | maisons du 45.1, avec les enclos à moutons (45.3) et les vergers de pommiers (45.2) |
| Rivières et ponts | les trois (46) ; le nord de l'île gelé, avec le pont de la rivière gelée (46.3) |
| Grottes | les trois (48) |
| Repaires des boss | 49.1 carcasse du colosse et 49.2 arène des anciens |
| Lieux isolés | les trois (50) |

Pas encore de choix : village côtier (39), montagne (47).

## Boss (choix du 27 décembre 2026)

Planches : `battle-royale/designs/ia/NN-nom/` du dossier partagé, trois choix par boss. Les versions d'un même boss ont des attaques communes, quelques-unes à elles et un butin différent (demande d'Alexandre) ; détail dans `creatures.md`.

| Boss | Choix d'Alexandre |
|---|---|
| Troll | les trois (21) |
| Sorcier | 22.1 le porteur de menhirs, 22.3 le sorcier-corbeau |
| Chevalier maudit | les trois : 23.1 le Gisant, 23.2 le chevalier aux ronces, 23.3 l'armure aux neuf épées |
| Golem de la météorite | 24.2 l'idole d'obsidienne |
| Dragon de la montagne | les trois : 25.1 le Vieux Roi des glaces, 25.2 le Dragon des aurores, 25.3 le Dormeur sous la colline |

## Bêtes et montures (choix des 27 et 28 décembre 2026)

Planches : `battle-royale/designs/ia/NN-nom/` du dossier partagé, trois choix par bête. Les choix gardés sont dans le jeu ; où chaque race vit : `creatures.md`.

| Bête | Choix d'Alexandre |
|---|---|
| Lapin, renard, cerf, sanglier | 26.1, 27.1, 28.1, 29.1 |
| Loup | 30.1 et 30.2, jamais deux différents l'un à côté de l'autre |
| Ours | 31.1, le plus courant ; 31.3 si le sorcier aux mêmes runes est sur l'île, la lumière sur son dos et jamais sous lui |
| Chauve-souris | les trois (32), jamais plusieurs sortes au même endroit |
| Araignée, araignée mère | 33.1 et 33.2 ; les trois mères (34) |
| Poney, cheval | 35.1 et 35.2 ; 36.1 et 36.2 |
| Coursier, destrier | 37.1 et 37.3 ; 38.1 et 38.3 |

Tête des montures : à refaire, a-t-il dit le 28 décembre, d'après sa photo d'un cheval vu de côté. Trois têtes proposées (planche `36-cheval-tetes`) : 36.4 fidèle à la photo, 36.5 fine, 36.6 puissante. Choix attendu ; en attendant, la fine est aux coursiers, la puissante aux poneys, au cheval des labours et aux destriers, celle de la photo au cheval du raid.
