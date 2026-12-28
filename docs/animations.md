# Mouvements du personnage, des animaux et des boss

Tous les corps à deux jambes (joueur, combattants, habitants, gobelins) bougent avec le même
système. Apparence seule : rien ici ne change une portée, une vitesse ni une zone touchée.

## Les quatre étages

| Fichier | Rôle |
| --- | --- |
| `src/view/body_pose.gd` | Une pose : bassin, buste, tête, où vont les mains et les pieds, comment l'arme est tournée. Que des données. |
| `src/view/body_motion.gd` | La marche : `advance()` puis `fill(pose)`. Repos, pas, course, virages, saut, réception, accroupi, nage, selle. |
| `src/view/combat_anim.gd` | Le combat par-dessus : `advance()` puis `apply(pose, motion)`. Tenue de l'arme, coups, garde, visée, roulade, vacillement. |
| `src/view/body_rig.gd` | Le corps articulé : `pose(pose)` place les os. Bras et jambes se plient seuls (`limbs.gd`) pour que mains et pieds arrivent où la pose le dit. |

Les réglages sont des tableaux nommés : ceux de la marche en tête de `body_motion.gd`, ceux
des armes et des coups dans `src/view/gestures.gd`.

## Changer quelque chose

| Pour changer | Où |
| --- | --- |
| Longueur, hauteur, cadence des pas | `STEP` (`body_motion.gd`) |
| Buste penché, bassin, rebond, épaules qui croisent | `TRUNK` |
| Balancement des bras | `HAND` |
| Respiration, poids d'une jambe à l'autre, regard | `IDLE` |
| Position de garde, accroupi, saut, réception, nage, selle | `READY`, `CROUCH`, `AIR`, `LAND`, `SWIM`, `SADDLE` |
| Comment on porte une arme (repos, course, garde, parade) | `CARRY` (`gestures.gd`), une entrée par arme |
| Un coup | `STRIKES`, quatre clés : `armed`, `mid`, `hit`, `follow` |
| Viser à l'arc ou à l'arbalète | `AIM` |
| Roulade, vacillement, chute du mort | `ROLL`, `DAZE`, `DEATH` |
| Pas et appuis d'un coup, avance des hanches sur le bras | `FOOTWORK`, `LEAD` (`combat_anim.gd`) |

Ajouter une arme : une entrée dans `Rules.WEAPONS` (son `strike` nomme un geste de
`STRIKES`) et une entrée dans `CARRY`. Deux gestes dans la liste d'un style s'enchaînent
quand les coups se suivent en moins de `COMBO` secondes.

Les positions sont dans le repère du buste : -Z devant, +X à droite, en mètres. Le poing
gauche vient seul sur le manche quand l'arme a un `grip`.

## Les gestes des pouvoirs

`src/view/powers/power_gestures.gd` les pose en dernier, par-dessus la marche et la tenue de
l'arme : l'élan du Dash (`DASH`), l'incantation et le lancer (`CAST`, `THROW`), la prière
(`PRAY`). Chacun a son fondu à l'entrée et à la sortie (`enter`, `leave`). L'arme reste dans la
main droite ; la gauche porte la flamme. `tests/power_look_test.gd` essaie chaque geste avec
chaque arme et refuse une main ou un pied qui saute d'une image à l'autre.

## Principes suivis

- Les pieds posés ne glissent pas : au sol, un pied recule exactement à la vitesse du corps.
- Le corps part avant l'arme : hanches, puis épaules, puis bras (`LEAD`) ; après l'impact,
  le geste continue de l'autre côté (`follow`) avant de revenir.
- En course, le bassin suit la jambe qui avance et les épaules tournent à l'inverse ; la
  tête reste droite.
- À l'arrêt, le personnage respire, change d'appui et regarde autour de lui ; après un
  coup donné ou reçu, il reste quelques secondes sur ses gardes.

Lectures qui ont guidé ces choix (rien n'en est copié) :
[séparation et compensation dans les frappes](https://cascadeur.com/blog/general/separation-and-compensation-principle-in-strikes-animation),
[animer un cycle de course](https://www.gamedeveloper.com/art/animating-the-run-cycle),
[tenir une épée](https://swordfight.uk/gripping-the-sword/).

## Voir le résultat

```
xvfb-run -a godot --audio-driver Dummy --rendering-driver opengl3 --path . -s tools/capture_gestes.gd -- \
    --out=captures --vue=profil --scene=repos,course,coups,suite,divers,etats
```

Une planche par scène, une ligne par arme. `--scene=film` sort une image par trentième de
seconde, à assembler avec ffmpeg. Les pièces du corps (coude, taille, cheville) viennent de
`tools/blender/` : voir `docs/modeles.md`.

Loin de la caméra, les autres combattants ne refont leur pose qu'une image sur 2 (dès 12 m), 3 ou 4
(`POSE_RATES` dans `fighter_view.gd`).

## Les animaux

`src/view/beast_motion.gd` (aucun nœud) décide où va chaque pied ; `animal_view.gd` plie les
pattes pour l'atteindre. Chaque patte a trois pièces (haut, bas, pied) sculptées par
`tools/concepts/ia/betes/` : les cotes `LEG_PARTS` de `animal_view.gd` doivent rester égales à
`LEG_SLACK` et `LEG_KNEE` de son `atelier.py` (le test le vérifie). Un pied qui se lève pivote sur sa
semelle, ou au paturon (`pastern` dans `SHAPES`) quand il se détacherait de la patte : `breeds_test.gd`
cherche ce jour au galop, pour chaque race.

| Pour changer… | Table (en tête de `beast_motion.gd`) |
|---|---|
| le pas, le trot, le galop, les bonds du lapin | `GAITS` (ordre des pattes, temps au sol, hauteur du pied, rebond) |
| la vitesse où l'on change d'allure | `PACES`, `STRIDE` |
| le souffle, la tête qui broute ou regarde | `IDLE`, `HEAD` |
| une attaque (morsure, coup de bois, de boutoir, de patte, ruade) | `ATTACKS` ; l'animal la choisit par `"attack"` dans `SHAPES` |
| le sursaut, la chute | `FLINCH`, `DEATH` |

Une nouvelle allure ou attaque est une entrée de plus ; un animal la prend par `"pace"` ou
`"attack"` dans `SHAPES`. Chauve-souris et araignées (`cave_beast_view.gd`) gardent leurs gestes.

## Les mini-boss

Leurs attaques restent dans `boss_gestures.gd`. Tout le reste est dans `src/view/boss_motion.gd`
(aucun nœud), une entrée de `STYLES` par silhouette : longueur du pas, roulis sur la jambe
d'appui, balancement des bras, souffle, regard, sursaut, et la chute (`death` : à genoux, un
temps, puis face contre terre ou sur le dos). Leurs jambes sont d'une pièce : `boss_view.gd`
(`_stand`) laisse les pieds où `boss_motion.gd` les pose et descend le bassin d'autant ; le
buste plie à la taille (`WAIST`). Un geste qui se tasse (`dip`) devient une fente. Le dragon a
sa propre vue.

Planches : `--scene=betes` (`--armes=wolf,bear` pour choisir) et `--scene=boss`.

## En selle

Le cavalier suit sa monture : `animal_view.gd` dit ce que fait la selle (`seat()` : hauteur,
tangage, roulis, tour de pattes, allure) et `body_motion.gd` (`_ride`) pose le bassin, le buste
et les mains dessus. Les réglages sont dans `RIDE`, une entrée par allure de `GAITS` : de
combien il se lève de la selle (`post`), se penche (`lean`), bascule (`rock`), suit l'encolure
des mains (`give`). Les pieds restent aux étriers : `body_rig.gd` (`_pose_rider_leg`) plie la
jambe selon la hauteur du bassin. Le lien se fait par `seat_of` (`creatures_view.gd` pour les
autres cavaliers, `match_view.gd` pour le joueur) ; sans lui, l'allure est devinée à la vitesse
(`RIDE_GUESS`). Planche : `--scene=cavalier`.
