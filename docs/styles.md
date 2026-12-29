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

Choix du 28 décembre 2026 : villages côtiers 39.1 « Les Coques renversées » et 39.3 « La Grande Baleine » (dans le jeu, `docs/monde.md`) ; montagnes 47.1 « L'Escalier des géants », 47.2 « Le Glacier aux ossements » et 47.3 « Les Orgues de l'aurore », une par dragon : 25.3, 25.1 et 25.2 (dans le jeu, `docs/dragon.md`).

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

Tête des montures : refaite le 28 décembre d'après sa photo d'un cheval vu de côté. Sur trois têtes proposées (planche `36-cheval-tetes`), il a choisi la 36.4, fidèle à la photo, pour les huit montures (`selle` dans `visages.py`). La fine (36.5) et la puissante (36.6) restent en réserve.

## Gardes, hors-la-loi et gobelins (choix des 27 et 28 décembre 2026)

Planches : `battle-royale/designs/ia/NN-nom/` du dossier partagé, trois choix par personne. Les choix gardés sont dans le jeu ; qui porte quoi : `creatures.md`.

| Personne | Choix d'Alexandre |
|---|---|
| Pauvre | les trois (1) : le pêcheur ruiné, la ramasseuse de fagots, le vétéran oublié |
| Musicien | les trois (2), un par ville : vielle à roue, harpe, luth ; la musique suit l'instrument |
| Habitué de la taverne | les trois (3) : le bûcheron, la tricheuse aux dés, le vieux à la pipe |
| Fermier | 4.1 (le semeur) |
| Artisan | 5.2 (le tailleur de pierre) et 5.3 (le cordonnier) |
| Bourgeois | les trois (6) : le notaire, l'armatrice, le jeune élégant |
| Colporteur | 7.1 (l'oiseleur) et 7.3 (l'herboriste) |
| Riche marchand | les trois (8) : épices, fourrures, soies |
| Milicien | 9.1 (le sergent du guet, lance seulement) et 9.2 (la recrue au casque trop grand, lance ou arc) |
| Soldat | 10.1 (la sentinelle, épée et écu) et 10.3 (l'arbalétrier du rempart) |
| Garde du château, garde du convoi | 11.1 (gardien des braises), 12.1 (vieux routier) |
| Seigneur | 13.1, avec la couronne de fer noir « les lames » (13.1a), sans pierres, au lieu de la citadelle |
| Bandit | 14.1 (l'embusqué) et 14.3 (l'échappé du gibet) |
| Chef de bandits | 15.1 (Dame Ronce) et 15.2 (le baron Suaire) |
| Naufrageur | les trois (16) |
| Maître naufrageur | 17.2 (la baudroie) et 17.3 (le baleinier) |
| Gobelin | 18.1 sans sa passoire, avec ses deux nouvelles têtes : nue (18.1a) et à calotte de couteaux (18.1b) ; 18.2 (les champignons) |
| Gobelin archer | 19.1 (les fourchettes), l'arc tenu comme le joueur |
| Chef gobelin | 20.1 (le roi Casserole) et 20.2 (la vieille Amanite) |

Les bras doivent paraître d'un seul tenant avec le corps (Alexandre, 27 décembre) : voir « Les gens » dans `modeles.md`.
