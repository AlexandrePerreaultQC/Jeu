# Autels de brume et pouvoirs

Demande d'Alexandre (26 décembre) : Bond du renard, Dash, Boule de feu, Sprint. Ensuite, le bond
est devenu le saut de tous : il reste trois pouvoirs.

## Règles

- Neuf autels sur l'île (trois par pouvoir), à la couleur de leur pouvoir : une lueur et
  une note les annoncent. La boule de feu est près du château, le Dash et le Sprint
  vers les côtes.
- Prier : E près de l'autel, puis 3 s immobile. Bouger, frapper ou être touché interrompt.
  L'autel dort ensuite 45 s.
- Un seul pouvoir à la fois ; en prendre un autre remplace l'ancien. La mort le fait perdre.

| Pouvoir | Touche | Effet | Coût | Recharge |
|---|---|---|---|---|
| Dash | Ctrl (ou F) | remplace la roulade : 0,2 s au lieu de 0,45, on réattaque plus vite | 12,5 d'endurance (moitié) | aucune |
| Sprint | F | 6 s de course 35 % plus rapide, sans fatigue | rien | 20 s |
| Boule de feu | F | incantation 0,8 s (marche lente), explosion de 3 m, 40 dégâts ; un bouclier l'arrête en partie | 35 | 8 s |

À la manette : RB + LT.

## Les ailes de brume (dragon)

Demande d'Alexandre (2 janvier). Le dragon abattu laisse une paire d'ailes par membre d'équipe ;
un joueur les prend en passant dessus (pas les bots). Elles s'ajoutent au pouvoir d'un autel et se
perdent à la mort. En tombant de plus de 3 m, tenir Saut les ouvre : on descend à 3 m/s et on file
à 13 m/s, vers la direction tenue, sinon vers où l'on regarde. Un vol ne peut pas entrer à moins de
30 m des remparts : on glisse le long de la limite (le serveur refuse aussi). Réglages :
`src/powers/glide_rules.gd` ; dessin : `src/view/powers/wings.gd` ; essai : `tests/glide_test.gd`.

## Ce qu'on voit et ce qu'on entend

Chaque pouvoir a trois couleurs : la sienne (`color` dans `POWERS`), un cœur clair et un bord
sombre (`core`, `deep` dans `LOOKS`). Tout le reste en découle : lueurs, rubans, runes, icône.

| Moment | Dash | Sprint | Boule de feu |
|---|---|---|---|
| on le porte | deux feux follets rapides | deux feux aux chevilles | un feu lent et des braises |
| on s'en sert | rubans de vent et silhouettes du corps, un pied loin devant | traits d'or, ailes aux chevilles | flamme dans la main gauche, lancer, boule à traîne |
| à la fin | les pieds freinent | les ailes se replient | flash, flammes, fumée, sol noirci 6 s |

- **L'autel** : cinq pierres levées en demi-cercle, taillées selon la famille (vent, ailes,
  braises), un bassin de brume et un médaillon où flotte l'emblème. Des
  runes et un voile d'aurore l'éclairent ; tout s'éteint pendant ses 45 s de repos, puis se
  rallume d'un éclat. L'herbe ne pousse pas entre les dalles.
- **La prière** : un genou en terre, l'arme plantée devant soi. Les runes s'allument une pierre
  après l'autre, chacune avec sa note, des grains de lumière vont vers la poitrine, puis
  l'emblème y entre. Interrompue, tout retombe.
- **À l'écran** : une médaille ronde avec l'icône, l'anneau de recharge et la touche ; elle
  brille quand le pouvoir revient. Aucun message ne suit le joueur.

Rien ici ne change une règle : la vue ne lit que ce que le client sait déjà.

## Le grand saut (tout le monde)

La touche de saut fait l'ancien « bond du renard » : 2,5 m de haut, environ 9,5 m en mouvement
(sur place, on monte et retombe au même endroit). Il coûte 15 d'endurance ; sans ce souffle, on
ne fait qu'un petit saut. Un appui, un saut. Ni le rempart (11 m) ni la porte close ne se
franchissent. Les bots s'en servent pour fuir ou fondre sur un ennemi. Chiffres :
`Rules.JUMP` (`src/game/rules.gd`). Le client envoie l'intention « jump », le serveur paie et
accorde la hauteur.

On le voit et on l'entend sans cesse : il reste discret. Une courte queue de renard pendant la
montée (« lasts », en secondes), un peu de poussière au départ et à la retombée, un froissement
d'étoffe qui ne porte pas plus loin qu'un pas de course. Rien ne passe devant la visée à la
descente. Le petit saut de qui n'a plus de souffle ne montre rien, un saut au-delà de 70 m
(`NEAR`, `power_view.gd`) non plus. Réglages : `leap` dans `LOOKS`,
`leap` et `landing` dans `BURSTS` (`power_looks.gd`), `leap` dans `sound_catalog.gd`. Mes effets
partent avec mon geste. Ceux des autres : le bruit part à l'annonce du serveur,
`power_used(id, "leap")` ; ce qu'on voit attend le corps affiché, un peu en retard sur elle.

L'eau freine qui y marche, roule ou chevauche, d'autant plus qu'elle est profonde (moitié de la
vitesse au plus) : `Rules.WADE`.

## Où changer quoi

| Quoi | Où |
|---|---|
| chiffres d'un pouvoir, nombre et zone des autels, durée de prière | `src/powers/power_rules.gd` |
| effets (serveur) | `src/powers/powers.gd` |
| placement des autels | `src/world/altar_plan.gd` |
| usage par les bots | `src/bots/power_use.gd` |
| couleurs, lueurs, rubans, éclats, pierres d'un autel, boule de feu : que des données | `src/powers/power_looks.gd` |
| qui montre quoi, et quand | `src/view/power_view.gd` ; une vue par chose dans `src/view/powers/` |
| dessin d'une lueur, d'une fumée, d'une rune | `shaders/power_*.gdshader` |
| forme des pierres et des runes | `tools/blender/autels.py`, puis `graver.gd` (voir `modeles.md`) |
| gestes : élan, incantation, lancer, prière | `src/view/powers/power_gestures.gd` |
| panneau et médaille à l'écran | `src/ui/power_panel.gd`, `src/ui/power_medal.gd` ; icônes : `src/ui/icons.gd` |
| sons | `dash`, `sprint`, `leap`, `fire_*`, `prayer`, `power_gain`, `altar_hum` dans `src/audio/sound_catalog.gd` ; notes des pierres : `ALTAR`, même fichier |
| couper les autels | réglage de partie « Autels de brume » |

**Ajouter un pouvoir** : une entrée dans `POWERS` (règles), une dans `LOOKS` (apparence, avec
« aura » autour de qui le porte et « altar » pour ses pierres), son icône dans `icons.gd`, qui sert
aussi d'emblème sur l'autel, et son bruit dans `EVENTS` (`sound_catalog.gd`), à la même clé. Le
test « lueurs » dit ce qui manque. Un éclat nouveau est une entrée de `BURSTS`, faite des pièces
de `power_parts.gd`. Tout ce qui est dans ces tables est dessiné une fois derrière l'écran de
chargement (`power_samples.gd`), sans rien à ajouter.

## Voir et tester

```
xvfb-run -a -s "-screen 0 1280x720x24" godot --audio-driver Dummy --rendering-driver opengl3 \
    --resolution 960x540 --fixed-fps 30 --path . -s tools/capture_powers.gd -- --seed=1 \
    --out=captures/pouvoirs --only=autels,priere,dash,sprint,leap,fire
```

`--nuit`, `--sans-hud`, et `--film` pour garder toutes les images d'une scène.

Tests (`tools/test.sh`) : « pouvoirs » (`tests/powers_test.gd`) pour les règles et la place des
autels, « lueurs » (`tests/power_look_test.gd`) pour l'apparence : chaque réglage existe dans son
shader, tout effet disparaît après usage, aucun geste ne saute d'une image à l'autre.

Le serveur décide de tout ; il n'accepte la vitesse du Sprint que si le pouvoir a été accordé,
et la hauteur du grand saut que s'il l'a payé. Le numéro du protocole réseau est dans `src/net/net_rules.gd`.
