# Mouvements du personnage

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
