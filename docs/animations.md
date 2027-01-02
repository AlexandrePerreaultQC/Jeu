# Mouvements du personnage, des animaux et des boss

Tous les corps à deux jambes (joueur, combattants, habitants, gobelins) bougent avec le même
système. Apparence seule : rien ici ne change une portée, une vitesse ni une zone touchée.

## Les quatre étages

| Fichier | Rôle |
| --- | --- |
| `src/view/body_pose.gd` | Une pose : bassin, buste, tête, où vont les mains et les pieds, comment l'arme est tournée. Que des données. |
| `src/view/body_motion.gd` | La marche : `advance()` puis `fill(pose)`. Repos, pas, course, virages, petit et grand saut, réception, accroupi, marche dans l'eau, nage, selle. |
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
| Position de garde, accroupi, petit saut, réception, nage, selle | `READY`, `CROUCH`, `AIR`, `LAND`, `SWIM`, `SADDLE` |
| Grand saut (élan, montée, sommet, chute), en courant et sur place | `LEAP` |
| Marche dans l'eau : genoux, buste, mains et arme au sec | `WADE` |
| Comment on porte une arme (repos, course, garde, parade) | `CARRY` (`gestures.gd`), une entrée par arme |
| Un coup | `STRIKES`, quatre clés : `armed`, `mid`, `hit`, `follow` |
| Viser à l'arc ou à l'arbalète | `AIM` |
| Roulade, vacillement | `ROLL`, `DAZE` |
| Comment on meurt (sur le dos, le ventre, le côté) | `WAYS` (`collapse.gd`) |
| Comment on se couche et dort, et à quelle vitesse on se relève | `DOWN`, `WAYS`, `HABITS`, `PACE` (`slumber.gd`) |
| Où va ce que l'on tenait, posé ou tombé | `BESIDE`, `STOUT`, `FALL` (`set_down.gd`) |
| Le seigneur sur son trône, et comment il s'en lève | `SEATED`, `PACE` (`enthroned.gd`) ; le siège : `SEAT` (`world/throne_hall.gd`) |
| Tourner sur place : quand un pied se lève, sa hauteur | `PIVOT` (`body_motion.gd`) |
| Pieds, bassin et buste sur une pente | `SLOPE` |
| Jupes, manteaux et capes qui traînent, puis reviennent | `CLOTH` |
| Le manche en biais dans la paume | `SLANT` (`body_rig.gd`) |
| L'allure propre à une personne | `GAITS` (`gaits.gd`), une entrée par modèle |
| Pas et appuis d'un coup, avance des hanches sur le bras | `FOOTWORK`, `LEAD` (`combat_anim.gd`) |
| Le chemin des coudes autour de la tête et de la poitrine, quand la main monte ou croise le corps | `ELBOW_ROOM` (`body_rig.gd`) |

Ajouter une arme : une entrée dans `Rules.WEAPONS` (son `strike` nomme un geste de
`STRIKES`) et une entrée dans `CARRY`. Deux gestes dans la liste d'un style s'enchaînent
quand les coups se suivent en moins de `COMBO` secondes.

Les positions sont dans le repère du buste : -Z devant, +X à droite, en mètres. Le poing
gauche vient seul sur le manche quand l'arme a un `grip`.

Une arme longue ou lourde a aussi, dans `CARRY` :

- `slide` : où la main droite tient le manche, au repos, en courant et en garde. Sans lui, une
  hampe de 2,8 m se tient par son milieu et son talon traverse le corps ;
- `side` : le buste se tourne en garde, pour que tout le manche passe devant lui ;
- `crouch` : sa tenue accroupi, sinon une arme plantée entre dans le sol ;
- `planted` : elle se porte debout, talon au sol : la main glisse dessus pour qu'il y reste, sur une
  pente comme en marche (`BodyMotion.plant`, `BUTT`). Un arc ou une épée n'en ont pas ;
- `edge` : le côté du tranchant dans la maille, pour qu'il aille devant à l'impact ;
- `strike` : le geste de `STRIKES` qui lui va, quand ce n'est pas celui des règles ;
- `hold` : `grip` et `slide` de ce geste, si son manche n'a pas la longueur prévue.

`tests/gestures_test.gd` mesure chaque arme dans chaque tenue et à chaque image de chaque coup :
main gauche sur le manche, rien dans le corps ni dans le sol, tranchant devant à l'impact. Pendant
les coups, il vérifie aussi que les coudes ne passent ni dans le cou ni derrière la tête et, à deux
mains, qu'ils ne sautent pas d'une image à l'autre.

En selle, une arme à deux mains se tient d'une seule, l'autre aux rênes : son entrée `ride`
dans `CARRY` dit où (`rest`, `slide`) et nomme son geste (`strike` : `ride_blow`, la masse qui
s'abat au flanc, ou `ride_lance`, la hampe qui pique). `--scene=montees` les montre.

## Le grand saut et l'eau

Le grand saut passe par quatre poses choisies par la vitesse verticale, pas par le temps : un
saut depuis un toit ou vers un muret reste juste. En courant, un pied pousse et l'autre genou
monte, selon le pied qui était au sol ; sur place, les bras lancent le corps. La réception
fléchit selon la vitesse de la chute (`LAND`, [petit saut, grosse chute]). Pour les autres
joueurs, le drapeau `leap` du serveur avance avec leurs positions, sinon ils courraient dans le
vide au sommet. La profondeur de l'eau vient de `IslandData.water_depth`, par `footing.gd`.

## L'allure de chacun

Tout le monde partage la même démarche, et chaque modèle de `folk.gd` peut avoir la sienne par-dessus :
une entrée dans `GAITS` (`src/view/gaits.gd`) dit seulement ce qui change. Un gobelin est voûté
(`stoop`), genoux pliés (`bend`), à pas vifs (`quick`) ; un marin chaloupe (`roll`, `wide`) ; le vieux
garde boite (`limp`). Quand un dos est voûté, les bras pendent d'aplomb et le bassin recule tout seul.
Ce que tiennent les mains au repos est ailleurs : `BEARINGS` (`src/view/bearing.gd`). Quelqu'un qui
s'appuie sur ce qu'il porte (un bâton, une vieille lance) y a un `cane` : la pointe avance avec le pied
d'en face, se pose, et ne glisse plus tant qu'il s'y appuie. Un musicien ou un semeur a un `rock` : tout
son corps suit le geste, et un pied bat la mesure (`tap`).

La longueur des pas suit la taille du corps : un gobelin fait plus de pas qu'un humain pour le même
chemin, sinon ses pieds glisseraient.

## Tourner sur place et marcher en pente

Quand le corps tourne sans avancer, ses pieds restent où ils sont. Dès que l'un est trop de travers
(`PIVOT.slack`), il fait un petit pas, puis l'autre. En pente, chaque semelle se pose sur le relief
(`footing.gd`), le bassin descend vers le pied le plus bas et le buste se penche vers le haut de la
côte. Les deux se posent en dernier (`BodyMotion.stand`), après l'arme et les coups ; les mains suivent
le buste d'elles-mêmes. Sur un plancher ou un pont, plus haut que le relief (`RAISED`), le sol est plat.
Quelqu'un qui se tourne vers un autre fait les mêmes petits pas.

## La mort

`collapse.gd` part de la pose où le coup le prend : les genoux lâchent, le corps s'assoit, s'agenouille
ou tend un bras dans sa chute, puis chaque partie touche le sol à son tour et s'arrête. Le côté du
coup choisit la manière ; quelqu'un qui courait plonge dans son élan. `HIT` marque un instant où une
partie touche le sol : elle y arrive en tombant au lieu de ralentir. Un sac au dos ou un gros ventre
soulève le corps couché (`thickness`, mesurée au chargement), la tête retombe jusqu'au sol, et le tout
se couche sur la pente. Tué en plein saut, il finit de monter ou de tomber, tout mou, et ne s'effondre
qu'en touchant le sol (`DEAD` dans `fighter_view.gd`) ; un cavalier part de ses étriers et tombe de la
hauteur de sa selle ; un dormeur reste où il dort, et qui se couchait finit de s'étendre. Ce que tenait un
habitant (canne, balance, maillet) lui tombe des mains. Mon personnage passe le relais à un corps qui
reprend sa place, sa pose et son élan (`stand_in`).

## Se coucher, dormir, siéger

`slumber.gd` est écrit comme la mort, en poses données instant par instant (`keyed.gd`, commun aux trois) :
un genou au sol, assis appuyé sur les mains, puis étendu sur le dos, en chien de fusil sur le côté ou, avec
un éventaire au cou, assis en tailleur. Qui porte une charge au dos dort sur le côté. Se relever, c'est le
même chemin à l'envers, plus vite pour s'enfuir. Avant de se coucher, l'habitant se tourne du côté où il a
la place (`make_room` lance des rayons vers les points `reach` de sa pose, contre les murs et les meubles)
et pose à côté de lui ce qu'il tenait (`set_down.gd`). Une main ne passe pas sous le sol (`above`), un
coude non plus (`elbow_above`). `empty`, dans la pose, dit que la main droite ne tient plus rien.

`enthroned.gd` assoit le seigneur dans le siège dessiné : les pieds au sol, un bras sur l'accoudoir, son
épée dressée. Réveillé, il pousse sur l'accoudoir, se dresse et marche. Le serveur l'avance dès l'instant du
réveil : son corps part donc en retard (`lag`) et rattrape sa place à vrais pas.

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
    --out=captures --vue=profil --scene=repos,course,coups,suite,divers,etats,saut,eau,tourne,pente
```

`--scene=gens --armes=goblin:0,lord:0` montre les gens de `folk.gd` (sorte et rang) avec leur arme,
du repos à la mort.

Une planche par scène, une ligne par arme. `--scene=film` sort une image par trentième de
seconde, à assembler avec ffmpeg ; `--cadre=` (mètres) et `--tuile=` (pixels) approchent. Les pièces du corps (coude, taille, cheville) viennent de
`tools/blender/` : voir `docs/modeles.md`.

Les bêtes, les boss et les dragons se filment avec `tools/capture_motion.gd`, sur un sol à carreaux
qui montre si un pied glisse. Il joue ce que ferait la partie (une nouvelle tous les dixièmes de
seconde, annonces et bonds compris) :

```
xvfb-run -a godot --audio-driver Dummy --rendering-driver opengl3 --path . -s tools/capture_motion.gd -- \
    --out=captures --kind=troll --gestes=pas,tourne,troll_slam,mort --vue=trois
```

`tests/gestures_test.gd` mesure la même chose sans image : pieds plantés, rien sous le sol, gestes
qui finissent, morts couchés.

Loin de la caméra, les autres combattants ne refont leur pose qu'une image sur 2 (dès 12 m), 3 ou 4
(`POSE_RATES` dans `fighter_view.gd`).

## Les bêtes à quatre pattes

`src/view/beast_motion.gd` (aucun nœud) décide où va chaque pied et comment le corps suit ;
`beast_manners.gd` dit les manières de chacune ; `animal_view.gd` plie les pattes pour que
chaque pied arrive où il doit. Le tronc et la tête sont d'un seul bloc : `beast_flex.gd` et
`shaders/beast.gdshader` les plient (dos, encolure, queue, oreilles, côtes) et cousent les pattes
au tronc. Un pied posé reste où il est dans le monde, même quand la bête tourne ; sur place, elle
tourne à petits pas, assez courts pour que ses pattes ne se croisent pas (`TURN`). Un pied levé ne
flotte jamais : lente, elle fait des pas plus courts et le garde plus longtemps au sol (`swing` dans
`GAITS`). Au départ, à l'arrêt ou dans un changement d'allure, un pied resté trop loin de sa place ne
porte plus et s'y hâte (`FOOT` : `lost`, `haste`). Sur une pente, le corps la suit (`footing.gd`) :
elle raccourcit ses pas (`SLOPE`) et descend vers le pied qui va se poser (`TRUNK` : `ready`, `sag`,
`most`), pour qu'il touche le sol même loin en contrebas. Tuée, elle tombe de la pose où elle est et
se couche le long de la pente (`bed()`).

Chaque patte a trois pièces (haut, bas, pied) sculptées par `tools/concepts/ia/betes/` : les cotes
`LEG_PARTS` de `animal_view.gd` doivent rester égales à `LEG_SLACK` et `LEG_KNEE` de son `atelier.py`
(le test le vérifie). Près de la hanche, du genou et de la cheville, la peau suit en partie l'os
d'avant et en partie l'os d'après (`LEG` dans `beast_flex.gd`). Le pied reste d'un bloc et pivote à
sa cheville, en haut de sa pièce (`pastern` dans `SHAPES`). Quand la patte est trop tendue pour le poser
à plat, il bascule un peu, sur sa pointe derrière, sur son talon devant (`ROCK` dans `animal_view.gd`).
`breeds_test.gd` vérifie, pour chaque race, que rien ne s'ouvre au galop.

| Pour changer… | Où |
|---|---|
| le pas, le trot, le galop, les bonds du lapin | `GAITS` (`beast_manners.gd`) : ordre des pattes, temps au sol, hauteur du pied, rebond |
| comment une espèce porte la tête et la queue, ce qu'elle fait au repos | `MANNERS`, `ACTS` (brouter, s'asseoir, se dresser, s'ébrouer…) |
| la vitesse où l'on change d'allure | `RANK`, `SHIFT` |
| une attaque (morsure, coup de bois, de boutoir, de patte, ruade) | `ATTACKS` (`beast_motion.gd`) ; l'animal la choisit par `"attack"` dans `SHAPES` |
| le souffle, la queue, le sursaut, la chute | `BREATH`, `TAIL`, `FLINCH`, `DEATH` |
| où plie le corps d'une forme, ses pattes | `PARTS`, `LEG` (`beast_flex.gd`) ; `pastern` (`SHAPES`) |

Une nouvelle allure ou attaque est une entrée de plus.

**Grottes** (`cave_beast_view.gd`) : la chauve-souris abaisse l'aile ouverte et la remonte
repliée, plane et penche dans ses virages (`WING`) ; l'araignée pose ses huit pattes une à une et
son ventre suit avec du retard (`SPIDER`). Les pas viennent de `steps.gd`, qui sert à toute
créature à plusieurs pattes : on lui donne la place des pieds et un tableau (`duty`, `stride`,
`lift`, `restep`…).

## Les mini-boss et les trolls

| Fichier | Rôle |
|---|---|
| `boss_path.gd` | Où on le voit : d'une nouvelle à l'autre sans à-coup ; une charge part et un bond retombe à l'impact. |
| `boss_motion.gd` | Ses pas, qui ne glissent pas, même s'il tourne sur place ; souffle, regard, sursaut, robe et cape, chute. Une allure par silhouette : `STYLES`. |
| `boss_gestures.gd` | Ses attaques (`GESTURES` : l'élan, la frappe à l'instant des dégâts, la suite) et son réveil (`WAKE`). |
| `boss_posture.gd` | La pose qui en sort : bassin, buste, tête, genoux, pieds. |
| `boss_flex.gd`, `hinges.gd` | Où plient le buste (`PARTS`) et les membres (`JOINTS`). |
| `tether.gd` | L'arme qu'il lance au bout d'une corde (`flies` d'un geste) : vol, choc, retour dans sa main. |
| `dust.gd`, `wake_marks.gd` | La poussière qu'il soulève ; ce qu'on voit avant qu'il soit debout. |

Le buste, la tête et la robe sont une seule maille. Chaque sommet y garde de combien il suit la
poitrine, la tête et l'étoffe ; `shaders/boss.gdshader` la plie. Ces poids sont rangés par
`graver.gd`, ou après coup, sans rien refaire d'autre :
`godot --headless --path . -s tools/blender/assouplir.gd` (à relancer après un changement de
`PARTS`, ou si une branche a regravé un buste à l'ancienne).

Les trois trolls partagent la même allure (`TROLL`) : le poids d'un pied sur l'autre, la massue
traînée derrière eux.

Une attaque dont le geste « lance » (`throws`) doit nommer ce qui vole (`falls`, `rolls`, `shoots`
dans `boss_catalog.gd`), sinon ce qu'il tient disparaît en l'air. Le troll des épaves, lui, lance sa
proue au bout d'un cordage et la hale (`cast`) ; celui des clochers se redresse d'un coup pour
faire voler la cire de ses cierges (`shed`). Une longue annonce ne laisse pas un boss sur une
jambe : son pied ne se lève que dans la dernière seconde (`TEETER`). Voir une attaque avec sa zone,
sans quoi l'arme ne quitte pas sa main :
`tools/capture_attaques.gd -- --boss=troll_epaves --moves=wreck_anchor --instants=-0.25,-0.05,0.25,0.6`.

## Les dragons

Un dragon marche sur les poignets de ses ailes et sur ses pattes, vole, se pose et meurt.

| Fichier | Rôle |
|---|---|
| `dragon_gestures.gd` | Ses attitudes (`POSES`) et l'ordre où ses attaques les enchaînent (`GESTURES`). `OWN` : les attaques qui ont leur geste à elles. |
| `dragon_motion.gd` | Appuis, poids, battements d'ailes (`STROKE`), virages (`FLIGHT`), cou et queue (`NECK`, `TAIL`), tour complet (`SPIN`), mort (`DEATH`). |
| `dragon_limbs.gd` | Ses mesures (`SHAPE`), et comment plient l'aile et la patte pour atteindre un point. |
| `shaders/dragon.gdshader` | Les plis : coude, toile qui suit les doigts, éventail refermé, cou et queue arrondis, flancs. |
| `dragon_view.gd` | L'allure de chacun (`LOOKS`), et les pièces à leur place. |

## En selle

Le cavalier suit sa monture : `animal_view.gd` dit ce que fait la selle (`seat()` : hauteur,
tangage, roulis, tour de pattes, allure) et `body_motion.gd` (`_ride`) pose le bassin, le buste
et les mains dessus. Les réglages sont dans `RIDE`, une entrée par allure de `GAITS` : de
combien il se lève de la selle (`post`), se penche (`lean`), bascule (`rock`), suit l'encolure
des mains (`give`). Les pieds restent aux étriers : `body_rig.gd` (`_pose_rider_leg`) plie la
jambe selon la hauteur du bassin. Le lien se fait par `seat_of` (`creatures_view.gd` pour les
autres cavaliers, `match_view.gd` pour le joueur) ; sans lui, l'allure est devinée à la vitesse
(`RIDE_GUESS`). Planche : `--scene=cavalier`.
