# Étape 3, tâche 1 : le combat

Demande d'Alexandre : barre d'endurance, roulade, blocage, deux ensembles d'armes échangés d'un clic. Ce document complète `etape-2.md` ; tout ce qu'il ne change pas reste valable. Les chiffres feront foi dans `src/game/rules.gd`.

**Idée** : chaque coup s'annonce, coûte de l'endurance et se punit. La hache casse les gardes, l'épée est polyvalente, la dague est trop rapide pour être lue, la lance tient à distance, le bouclier arrête les flèches.

**Hors de cette tâche** (le coup dans le dos est venu depuis, voir « Techniques ») : verrouillage de cible, sons, combat à cheval, soins et inventaire limité (tâches suivantes).

## 1. Règles

### Endurance

- Maximum 100, pleine au départ. Un geste exige son coût entier, payé au départ du geste, même s'il manque sa cible.
- Retour après 0,8 s sans dépense ni coup bloqué : 25/s. Aucun retour en courant, garde levée, pendant l'élan d'un coup ou une roulade.
- **Tenir la garde use** 4/s.
- **Courir coûte** 5/s (`RUN_DRAIN`), 20 s de course à plein ; sauter est gratuit. À zéro (course, garde brisée ou autre), on marche jusqu'à 25 (`RUN_REARM`), soit environ 2 s. La course n'est payée que si elle fait vraiment aller plus vite (pas en garde, en visant, en soin, à la nage, en roulade). Bêtes et habitants ne paient pas.
- Le serveur n'accorde la vitesse de course à un humain que si son message `move` porte `run` et qu'il a du souffle ; `snap.me.winded` le lui dit.
- **Bots** : en fuite et devant la brume ils courent jusqu'au bout ; au combat ils gardent 45 (de quoi rouler et frapper), en route 50, et ne recourent que 25 au-dessus.

### Blessures

Sous 75 PV (`HURT_BELOW`), la vitesse baisse régulièrement jusqu'à 85 % à 0 PV (`HURT_SLOWEST`) : marche, course et gestes, joueurs et bots. La roulade et la nage ne changent pas. Le serveur le vérifie (`Rules.move_speed(..., hp)`, `Rules.hurt_pace`).

### Armes

`cooldown` garde son sens : temps entre deux départs de coup. L'élan est compris dedans : dégâts, portées, angles et délais ne changent pas.

| Arme | Mains | Élan (s) | Coût | Poids sur la garde | Dégâts passant sa propre garde |
|---|---|---|---|---|---|
| Poings | 1 | 0,15 | 6 | 0,5 | 80 % |
| Dague | 1 | 0,15 | 8 | 0,6 | 65 % |
| Hache | 1 | 0,40 | 22 | 1,6 | 50 % |
| Épée | 1 | 0,25 | 14 | 1,0 | 40 % |
| Lance | 2 | 0,25 | 14 | 0,9 | 45 % |
| Arc | 2 | 0 (se bande) | 10 | 0,8 | garde impossible |
| Arbalète | 2 | 0 | 6 | 1,2 | garde impossible |
| Lame du seigneur | 1 | 0,30 | 16 | 1,5 | 45 % |

La Lame du seigneur (42 dégâts, 2,8 m, un coup toutes les 0,8 s) est la meilleure arme de mêlée : trois coups contre un combattant sans armure. Ajouter une arme = une entrée de `WEAPONS` (`rules.gd`), qui porte aussi sa valeur pour les bots, son rang de butin et la forme à porter au dos ; sa maille se dessine dans `loot_view.gd`.

- **Déroulement** : départ (coût payé, événement `attack`), élan, impact, puis 0,2 s de reprise. La cible, la portée, l'angle et les murs sont jugés **à l'impact**, avec la visée de cet instant. Un coup lancé ne s'annule pas ; un coup reçu ne l'interrompt pas, un vacillement oui.
- Pendant l'élan, on marche sans courir. Pendant l'élan et la reprise : ni garde, ni roulade, ni échange.
- L'arbalète tire au clic ; l'arc se bande (voir « Bander l'arc »). Sans flèche, on frappe avec les poings, élan et coût des poings compris.

### Attaque chargée (mêlée)

- Tenir l'attaque : à 70 % de l'élan, si le bouton n'a pas été lâché, l'arme reste levée ; relâcher frappe (les 30 % restants). Un appui bref donne le coup d'avant, au même instant.
- Pleine charge en 1 s : dégâts × 1,5, coût × 1,8, puis 6/s d'endurance. Le coup part seul après 3 s ou à bout de souffle. Marche à 3 m/s au plus : après `lag` (0,5 s, le temps que le client l'apprenne), le serveur refuse les positions d'un humain plus rapides. Pas de charge à cheval : le clic tenu y reste un coup ordinaire.
- Roulade ou garde possibles (refusées faute de souffle, elles la laissent), vacillement ou coup reçu de 15 dégâts ou plus l'annulent, sans rendre le coût. Un coup lancé sans charge garde les règles d'avant. L'arc et l'arbalète ne changent pas.
- Le serveur mesure la durée d'après `move.attack` ; aucun message n'annonce une charge. Chiffres : `Rules.CHARGE`. Réseau : `charge` (secondes, -1 sinon) dans `snap.me` et `snap.fighters[]`, événements `release` et `charge_cancel` (protocole 12).
- Bots : 5 à 15 % des coups (le double contre une cible en garde ou sans défense), tenus 0,5 à 1,1 s ; Face à une charge visible, ils gardent, reculent ou frappent pour l'interrompre (`ANSWER_*`, selon leur adresse), ou rien ; hors garde tenue, ils rejugent leur défense au relâchement.
- Gestes de coup par arme : `strike` dans `WEAPONS`, poses dans `STRIKES` (`src/view/gestures.gd`, voir `docs/animations.md`), traînée calculée sur le chemin de la pointe.

### Bouclier et garde

- **Bouclier** : nouvel objet, un seul par combattant, niveau 1 (bois) ou 2 (fer). Il sert avec toute arme à une main, reste au dos avec une arme à deux mains, se ramasse seulement s'il est meilleur (l'ancien tombe) et tombe à la mort. L'ensemble typique est donc épée et bouclier d'un côté, arc de l'autre.
- **Garde** : clic droit (ou V) maintenu. Elle couvre 60° de chaque côté de la visée, à 3 m/s au plus, et annule un soin en cours sans consommer le bandage. Attaquer baisse la garde jusqu'à la fin de la reprise ; elle remonte seule si le bouton est encore tenu. Tombée à bout d'endurance ou brisée, elle exige en revanche un **nouvel appui** et 20 d'endurance. Avec un arc ou une arbalète, le même bouton **vise** (voir « Visée »).

| Garde | Dégâts qui passent | Endurance perdue par coup | Flèches |
|---|---|---|---|
| Arme seule | selon l'arme (réduits, jamais annulés) | dégâts × poids | non arrêtées |
| Bouclier de bois | 20 % | dégâts × poids × 0,7 | arrêtées |
| Bouclier de fer | 10 % | dégâts × poids × 0,5 | arrêtées |

- Les dégâts pris ici sont ceux de l'arme après `BOT_VS_HUMAN` et avant l'armure ; l'armure réduit ensuite ce qui passe.
- Une flèche ou un carreau arrêté par un bouclier ne coûte que 2 d'endurance.
- **Garde brisée** : si la perte atteint l'endurance restante, elle tombe à 0, le coup passe en entier et le défenseur vacille 1 s. Repère : garde tenue avec un bouclier de bois, la 3e attaque de hache ou la 5e d'épée brise une garde pleine. Après un bris, pas de nouveau vacillement pendant 1,5 s.
- **Parade** : l'impact arrive au plus 0,12 s après l'appui sur le bouton, garde levée et bouton relâché depuis au moins 0,5 s avant cet appui. Aucun dégât, aucune perte, +15 d'endurance, et l'attaquant de mêlée vacille 0,8 s. Une flèche se pare avec un bouclier, sans faire vaciller le tireur.
- **Vacillement** : ni attaque, ni garde, ni roulade, ni échange, ni début de soin ; 2 m/s au plus ; le soin en cours est perdu, pas le bandage.

### Roulade

- Coût 25, 0,45 s à 9 m/s, soit environ 4 m. **Intouchable les 0,3 premières secondes** (mêlée et flèches, pas la brume).
- Direction du déplacement voulu ; sans direction, en arrière de la visée. Elle annule un soin, s'arrête aux obstacles et ne traverse pas un combattant.
- Impossible dans la mer profonde ou en l'air. Demandée trop tôt, elle est gardée 0,25 s, puis oubliée.

### Techniques

Entre combattants seulement (ni bêtes, ni habitants, ni mini-boss). Chiffres dans `src/game/techniques.gd`. Les bonus ne s'additionnent ni entre eux ni avec l'attaque chargée ; le plus fort compte, puis la tête s'applique comme avant (le pire coup possible ne change donc pas). Le texte s'affiche pour celui qui frappe et pour la victime.

| Technique | Condition | Dégâts |
|---|---|---|
| Riposte | coup dans les 1,6 s après une parade | × 1,4 |
| Dans le dos | le corps de la victime est tourné à plus de 120° de l'attaquant | × 1,3 |
| Enchaînement | 3e coup passé d'affilée sur la même victime (2 s entre deux) ; un coup gardé rompt la série | × 1,35 |
| Coup d'élan | coup lancé en courant ; coûte 25 % d'endurance de plus | × 1,2 |

Et un coup de mêlée qui passe fait tomber l'arc bandé (la flèche reste au carquois).

### Deux ensembles

- Un ensemble est une case d'arme, avec le bouclier si l'arme tient à une main. `weapons` et `active_slot` ne changent pas.
- Échange en un clic : 0,3 s sans attaque, garde ni roulade. Demandé pendant un autre geste, il attend sa fin.
- Chaque ensemble garde son délai d'attaque, qui s'écoule aussi rangé : on peut tirer à l'arbalète puis finir à l'épée. Exception : deux armes de tir partagent le plus long des deux délais, sinon deux arbalètes tueraient d'un coup.

### Butin

`LOOT_CHANCES` devient arme 36 %, armure 18 %, bouclier 12 %, soin 22 % (voir `soins.md`), flèches 12 %. Niveaux de bouclier : aucun près d'un départ, 1 aux villages 1 et 2, 1 ou 2 au village 3, 2 dans la cour. Comme pour l'armure, une zone sans bouclier donne une arme.

Trêve : ni dégâts, ni perte de garde, ni parade.

### Visée (arc et arbalète)

- Clic droit ou V tenu avec une arme de tir : caméra par-dessus l'épaule droite (recul 2,6 m, champ 48° au lieu de 70°, souris plus fine), réticule fin, marche à 2,6 m/s (`AIM_SPEED`), personnage et bras tournés vers la cible. Impossible en roulade ou en vacillant. Ce n'est pas une garde : rien n'est arrêté.
- La flèche part de 1,4 m au-dessus des pieds vers le point visé au centre de l'écran, puis tombe (voir « Chute des flèches ») (le rayon de la caméra s'arrête sur le décor et les combattants). Arme de tir en main, la flèche rejoint le réticule à la distance du combattant le plus proche de sa verticale (moins de 12 degrés, `AIM_CONVERGE_ANGLE`), sans tenir compte du décor derrière : un repère de chute posé sur la cible touche. Sans combattant dans cet angle, on garde le point touché par le rayon (au plus 90 m).
- Précision : un humain qui tire **en marchant sans viser** subit un écart de 2° au plus (`HIP_SPREAD`). À l'arrêt ou en visant, la flèche suit exactement la ligne de visée, réglage et chute compris. Les bots gardent leur propre erreur.
- Le serveur déduit la visée de `move.block` et de l'arme (`Fighter.aiming`) : aucun nouveau message.

### Bander l'arc

- Maintenir l'attaque bande l'arc, relâcher tire. L'arbalète ne se charge pas. Une arme se bande si elle porte la donnée `draw` dans `WEAPONS` (ses chiffres à puissance nulle) ; le code demande `Rules.can_draw`, jamais le nom de l'arme.
- Puissance nulle jusqu'à 0,2 s (`DRAW_MIN`), pleine à 1 s (`DRAW_FULL`), puis plafonnée.

| Puissance | Dégâts | Vitesse | Portée |
|---|---|---|---|
| nulle (simple clic) | 10 | 25 m/s | 35 m |
| pleine | 30 | 45 m/s | 70 m |

- À l'écran, la corde recule dès le clic (`Rules.draw_shown`) ; la jauge du réticule, elle, montre la puissance.
- Coût payé au début ; délai de 1,2 s compté depuis ce début ; reprise de 0,2 s après le tir. Aucun retour d'endurance arc bandé ; au-delà de la pleine puissance il use 6/s et retombe sans tirer à bout d'endurance.
- Roulade, échange, soin et vacillement abaissent l'arc sans perdre la flèche. Une roulade ou un échange reste permis arc bandé.
- Arc bandé, 3 m/s au plus (2,6 en visant), facteur de recul compris en plus.
- À l'écran : jauge en arc de cercle à gauche du réticule, dorée à pleine puissance. Sur le personnage : arc épaulé, main de la corde qui recule, flèche encochée (visible aussi sur les autres).

### Chute des flèches

- Flèches et carreaux suivent une parabole (`ARROW_GRAVITY` 9,8). La portée se compte le long du vol, et murs, relief, combattants et têtes sont jugés sur la courbe.
- Le tir est réglé à 10 m (`ARROW_ZERO`) : la ligne de départ est relevée d'au plus 2 degrés. Un arc peu bandé tombe donc plus court.
- Arme de tir visée ou arc bandé : repères de chute à 30 et 50 m sous le réticule, selon la puissance du moment.

### Reculer

- Vitesse multipliée selon l'angle entre la marche et la visée : 1 devant (jusqu'à 45 degrés), 0,85 de côté, 0,6 en arrière (dès 135 degrés). La roulade est exceptée.
- Le personnage qui recule reste tourné vers ce qu'il regarde ; pour fuir vite, on tourne le dos.
- Le serveur le vérifie pour les humains : un mètre à reculons ou de côté coûte davantage sur le budget de déplacement (direction jugée sur la position proposée et la visée reçue).

### Arme rangée

L'arme de l'autre ensemble est visible dans le dos, en travers ; un bouclier porté au dos passe par-dessus.

### Coup à la tête

- Tête : de 1,5 à 1,95 m au-dessus des pieds. Flèche : hauteur de la courbe au plus près de l'axe du corps, à 0,35 m au plus de celui-ci. Mêlée : hauteur donnée par la visée verticale à la distance de la cible.
- Dégâts × 1,75 (flèche) ou × 1,4 (mêlée), sur ce qui passe la garde : la perte d'endurance du défenseur ne change pas. Le serveur décide ; `hurt` gagne `head: true`, signal client `headshot(id, by)`, texte « Tête ! » et tintement.
- Bots : ils visent la tête 2 à 6 % du temps (selon leur niveau), et à la hauteur réelle de la cible, pour qu'un talus ne donne pas de coups à la tête.

## 2. Touches

| Geste | Touche |
|---|---|
| Attaquer | clic gauche (maintenu : répète) |
| Bloquer, parer ; viser (arc, arbalète) | clic droit maintenu, ou touche physique V |
| Rouler | Ctrl gauche, ou bouton latéral de la souris |
| Échanger d'ensemble | clic de molette, ou touche physique Q (A en AZERTY) |
| Prendre l'ensemble 1 ou 2 | 1 et 2, comme avant |

La molette tournée règle toujours la caméra, Espace saute, C reste libre pour s'accroupir plus tard. En vol libre, Ctrl et C descendent comme avant. Ces gestes n'agissent que souris capturée et `controls_enabled` vrai.

## 3. Interfaces

### `src/game/rules.gd` (développeur-jeu)

```gdscript
const MAX_STAMINA := 100.0
const STAMINA_DELAY := 0.8
const STAMINA_REGEN := 25.0
const RUN_DRAIN := 5.0
const RUN_REARM := 25.0
const HURT_BELOW := 75.0
const HURT_SLOWEST := 0.85
const RECOVERY := 0.2          ## après l'impact
const SWAP_SECONDS := 0.3
const ROLL_COST := 25.0
const ROLL_SECONDS := 0.45
const ROLL_SAFE := 0.3
const ROLL_SPEED := 9.0
const ROLL_BUFFER := 0.25
const GUARD_ANGLE := 60.0      ## demi-angle en degrés
const GUARD_SPEED := 3.0
const PARRY_WINDOW := 0.12
const PARRY_REST := 0.5
const PARRY_GAIN := 15.0
const PARRY_STAGGER := 0.8
const BREAK_STAGGER := 1.0
const STAGGER_SPEED := 2.0
const GUARD_UPKEEP := 4.0
const GUARD_REARM := 20.0
const STAGGER_REST := 1.5
const ARROW_SHIELD_DRAIN := 2.0
const ENGAGED_SECONDS := 3.0
const ENGAGE_RADIUS := 6.0
## Indice : niveau du bouclier ; 0 = arme seule (« leak » vient alors de l'arme).
const SHIELD_NAMES: Array[String] = ["", "Bouclier de bois", "Bouclier de fer"]
const SHIELD_LEAK: Array[float] = [1.0, 0.2, 0.1]
const SHIELD_DRAIN: Array[float] = [1.0, 0.7, 0.5]
```

`WEAPONS` gagne `hands` (int), `windup`, `cost`, `crush` (poids sur la garde) et `leak` (1.0 pour l'arc et l'arbalète). `LOOT` gagne `shield` (tableau de niveaux), `LOOT_CHANCES` gagne `shield`.

| Méthode statique | Rôle |
|---|---|
| `usable_shield(weapon: String, shield: int) -> int` | `shield` si l'arme tient à une main, sinon 0 |
| `can_guard(weapon: String, shield: int) -> bool` | faux pour l'arc et l'arbalète |
| `move_speed(run, healing, guarding, swinging, staggered, aiming, drawing, crouched, hp) -> float` | la plus lente des vitesses applicables ; sert au serveur, aux bots et à `player.gd` |
| `wants(item, armor, bandages, arrows, shield := 0) -> bool` | cas `shield` : niveau supérieur |
| `nearest_pickup(pos, items, armor, bandages, arrows, shield := 0) -> Dictionary` | transmet `shield` |

### `src/game/fighter.gd` (développeur-jeu)

`Intent` gagne `block := false` (maintenu), `roll := false` (geste unique) et `roll_dir := Vector3.ZERO`.

```gdscript
var shield := 0
var stamina := 100.0
var stamina_wait := 0.0
var winded := false          ## à bout de souffle
var running := false         ## course payée à ce tic
var swing := ""              ## arme du coup en élan, "" sinon
var windup_left := 0.0
var recover_left := 0.0      ## reprise ou échange
var stagger_left := 0.0
var roll_left := 0.0
var roll_dir := Vector3.ZERO
var roll_wait := 0.0         ## roulade demandée, encore valable
var guard := false           ## garde réellement levée
var block_age := -1.0        ## depuis l'appui ; -1 bouton relâché
var block_rest := 1.0        ## durée du dernier relâchement
var parry_ready := false
var guard_lock := 0          ## 1 bouton à relâcher, 2 nouvel appui attendu
var steady_until := 0.0      ## pas de vacillement avant
var stowed_cooldown := 0.0   ## délai de l'ensemble rangé
var engaged_until := -1.0
```

`busy() -> bool` : élan, reprise, vacillement ou roulade. `rolling_safe() -> bool` : `roll_left > ROLL_SECONDS - ROLL_SAFE + 0.001`. Les bots lisent ces champs, mais n'écrivent toujours que `intent`.

### `src/game/match_sim.gd` (développeur-jeu)

Ordre du tour d'un combattant, `dt` étant sa durée :

1. `_act` : décompter toutes les minuteries, `cooldown` et `stowed_cooldown` compris ; mettre à jour `block_age`, `block_rest` et `parry_ready` à l'appui et au relâchement ; puis échange, roulade, ramassage, soin, et enfin `guard`. Une garde levée exige : bouton tenu, `can_guard`, endurance > 0 et pas `busy()`.
2. `_move` : une roulade impose `roll_dir * ROLL_SPEED` aux bots ; sinon `Rules.move_speed`. Garde ou élan : `heading` suit la visée.
3. `_separate`, inchangé.
4. Combat : si `swing` n'est pas vide et l'élan fini, impact, puis `recover_left = RECOVERY` ; sinon départ d'un coup si `attack`, `cooldown` nul, pas `busy()` et coût disponible. Élan nul : impact au même tic. Puis soin et retour d'endurance.
5. Flèches, brume, `_resolve`. **Les vacillements sont appliqués dans `_resolve`**, pour que l'ordre des numéros n'avantage personne au même tic.

- Une cible où `rolling_safe()` est vrai est ignorée : le coup peut toucher la suivante, la flèche continue.
- Angle de garde : entre la visée du défenseur et la direction de l'attaquant (mêlée), ou l'inverse de la direction de la flèche.
- **Bots endormis** : à pas de 0,2 s, une parade n'a pas de sens. `step_dt` rend donc aussi `TICK` tant que `time < engaged_until`. Un départ de mêlée engage (3 s) l'attaquant et les vivants à moins de `ENGAGE_RADIUS` ; un tir engage le tireur ; une flèche reçue, sa cible. `awake` garde son sens.
- **Humains** : pendant une roulade acceptée, le budget de déplacement suit `ROLL_SPEED * 1.15` ; garde levée, `GUARD_SPEED * 1.15`, la marge de 1 m et la réserve de 0,5 s restant. Les ralentis de l'élan et du vacillement sont appliqués chez le joueur ; leur contrôle strict est reporté à l'étape 5.

Événements, en plus des actuels :

| Événement | Quand |
|---|---|
| `attack {id, weapon}` | désormais au **départ** du coup |
| `roll {id, dir}` | roulade acceptée |
| `blocked {id, by, amount, parry, broken}` | `id` a gardé ; `amount` : endurance perdue ; `hurt` suit si des dégâts passent |
| `tired {id}` | geste refusé faute d'endurance, au plus toutes les 0,5 s ; envoyé à `id` seul |

### Réseau (développeur-jeu)

- `move` gagne `block: bool`, **facultatif**, faux par défaut ; un autre type rend le message invalide.
- `act` gagne `roll` (`n` : numéro de la roulade, répété avec les positions dans `rolls` et `roll_way`, pour qu'un message perdu ne fasse pas refuser le déplacement ; `v` : angle entier de 0 à 359 degrés, même convention que `heading` : 0 vers -Z) et `swap` (`v` ignoré). Le serveur calcule l'échange depuis l'ensemble actif ou déjà demandé, pour qu'un double clic revienne au point de départ.
- `snap.me` gagne `shield`, `stamina`, `winded`, `windup` (restant), `recover`, `stagger`, `roll_left`, `guard`, `guard_lock` (bool), `stowed_cooldown`.
- `snap.fighters[]` gagne `shield` (niveau porté), `guard: bool`, `stagger: bool`.
- `match_client.gd` : mêmes champs, valeurs neutres au départ (`stamina` 100) ; signaux `fighter_blocked(id: int, by: int, parry: bool, broken: bool)`, `fighter_rolled(id: int, dir: Vector3)`, `too_tired`  ; `send_move(dir, run, aim, attack, pos, block := false)`.

### Joueur (développeur-jeu)

`src/player/player.gd` :
- `wants_block: bool`, `combat: Dictionary` (copie de `client.me` donnée par `main.gd` à chaque pas physique ; vide en promenade, sans effet sur la marche).
- `action_requested` émet aussi `"roll"` et `"swap"`.
- La roulade part tout de suite chez le joueur s'il est au sol, hors de l'eau et si `combat` montre assez d'endurance et aucun geste en cours. Si le serveur la refuse, sa position reste dans le budget : aucune correction visible.
- `body() -> Node3D` (modèle entier) et `shield_anchor() -> Node3D` (avant-bras gauche), à côté de `hand_anchor()`. `player.gd` garde la marche et `body().rotation.y` ; `match_view.gd` impose les poses de combat et remet le reste à zéro.

## 4. Animations (artiste-technique)

Toujours en code, sur les silhouettes actuelles, pour le joueur comme pour les autres. La durée vient de `Rules`, jamais d'une constante à part : **la pose d'impact tombe exactement à la fin de `windup`**.

| Animation | Exigence |
|---|---|
| Élan | bras armé qui monte (hache et épée au-dessus de la tête, lance et poings tirés en arrière) ; se distingue à 10 m |
| Impact et reprise | traînée à l'impact seulement, retour en 0,2 s |
| Garde | bouclier devant le buste ; sans bouclier, arme en travers |
| Coup bloqué | recul du bras et étincelles ; plus vives pour une parade |
| Garde brisée, vacillement | buste en arrière, bras ouverts, tant que `stagger` est vrai |
| Roulade | un tour en 0,45 s autour des hanches (0,9 m), dans la vraie direction, puis transformations remises à zéro |
| Échange | arme qui descend puis nouvelle arme qui monte, 0,3 s |

- `fighter_view.gd` : `play_block(parry: bool, broken: bool)`, `play_roll(dir: Vector3)` ; `apply` lit `shield`, `guard`, `stagger` avec `get` et une valeur par défaut. Bouclier au bras avec une arme à une main, au dos sinon.
- `loot_view.gd` : forme `shield`, bois ou fer.
- `hud.gd` : barre d'endurance jaune sous la vie, qui clignote sur `too_tired` ; bouclier et délai de l'ensemble rangé dans les panneaux d'armes ; « Parade ! », « Garde brisée ! » ; rappel des touches ; « E : prendre Bouclier de fer ». Passer `me.shield` à `nearest_pickup`.
- La caméra ne tourne jamais avec la roulade.

## 5. Bots (développeur-créatures)

**Ruses** (`src/bots/tactics.gd`, tempéraments dans `tempers.gd` : `bold`, `sly`, `careful`) : un bot fuit vers une cachette ou derrière un mur, s'y soigne et s'y fait oublier ; rompt à un contre plusieurs ou sous les flèches ; guette parfois dans un buisson puis bondit ; prend par le dos ou en zigzag ; en équipe, encercle, vient aider et attend les siens. Frappé deux fois en fuyant, il fait face. Au plus une recherche d'abri par tic. Comparer avec et sans : `godot --headless --path . -s tools/bench_bots.gd -- --matches=6`.

Chaque bot reçoit à sa création, avec `sim.rng`, un niveau `_skill` entre 0 et 1, qui place ses chances dans les fourchettes ci-dessous. Il est sans rapport avec les habitants de l'île.

| Situation | Comportement |
|---|---|
| Un ennemi à portée commence un coup vers lui | une seule décision par coup, 0,12 à 0,25 s après le départ : garde 30 à 55 %, roulade de côté ou en arrière 10 à 25 %, parade 4 à 10 %, sinon rien. La dague passe donc presque toujours, la hache rarement |
| Flèche tirée vers lui de plus de 15 m (événement `arrow` du tic précédent) | roulade de côté 15 à 30 %, ou bouclier levé 40 % |
| Endurance | n'attaque que s'il lui reste ensuite de quoi rouler (25), sauf si l'ennemi a moins de 25 PV ; sous 25, recule garde baissée jusqu'à 50 |
| Rythme | après 2 à 4 coups, se dégage 0,6 à 1,2 s |
| Ennemi qui vacille | attaque aussitôt |
| Ennemi en garde | hache : attaque ; autre arme : attaque une fois sur deux, sinon tourne autour |
| Ensembles | garde le choix actuel (tir au loin, mêlée de près) et change après un tir d'arbalète si l'ennemi est à moins de 9 m |
| Butin | bouclier meilleur : intérêt 3 par niveau gagné s'il a une arme à une main, 1 sinon |

`HUMAN_GRACE`, `BOT_VS_HUMAN`, l'erreur de visée et les priorités de `etape-2.md` ne changent pas. Une garde se tient au plus 1,2 s. Une fuite peut commencer par une roulade. `intent.block` est réécrit à chaque `steer`. Éviter que des bots tournent en rond : au-delà de 20 s de duel sans dégât, garde et recul sont interdits 5 s.

**Arc et chute (bots)** : un bot bande selon la distance (35 à 100 %), lâche quand la puissance voulue est atteinte, abaisse l'arc s'il perd sa cible ou ne peut plus tirer. Il compense la chute avec une erreur d'appréciation de la distance (écart type de 12 à 30 % selon son niveau). En fuite il tourne le dos ; au combat, reculer le ralentit comme un humain.

**Réseau** : `snap.me.draw` et `snap.fighters[].draw` (secondes d'arc bandé, -1 sinon), `snap.fighters[].stowed` (arme rangée). `move` est inchangé : le relâchement de `attack` tire. `attack {weapon: "bow"}` est émis au relâchement.

## 6. Partage des fichiers

Personne ne modifie un fichier d'un autre, ni `src/world/`.

| Agent | Fichiers |
|---|---|
| développeur-jeu | `src/game/*`, `src/net/*`, `src/player/player.gd`, `src/main.gd`, `tests/combat_test.gd` (nouveau), `tests/rules_test.gd`, `tests/net_test.gd`, `tests/match_batch.gd`, `.github/workflows/tests.yml` |
| développeur-créatures | `src/bots/bot_brain.gd`, `src/bots/bot_director.gd`, `tests/bots_test.gd` |
| artiste-technique | `src/view/*`, `src/ui/hud.gd`, `tests/view_test.gd`, `tools/capture_match.gd` |

1. **Socle, développeur-jeu seul** : constantes, champs, signaux, paramètres facultatifs et accesseurs du § 3, sans changer le comportement. Les tests actuels passent sans modification. Les deux autres commencent ensuite.
2. **En parallèle** : le jeu fait la simulation puis le joueur ; les créatures écrivent les décisions et les éprouvent dès que la simulation est là ; l'artiste travaille avec un `MatchClient` rempli à la main.
3. Le développeur-jeu lance le lot ; chaque défaut revient à l'auteur du fichier. Puis testeur et relecteur.

## 7. Tests exigés

Mêmes conventions que l'étape 2. **Adaptations permises des tests actuels, et aucune autre.** Les portées, angles et délais des armes restent.

| Test | Adaptation |
|---|---|
| `rules_test.gd`, `combat_test.gd` | attendre l'élan avant de mesurer les dégâts (`_strike`, `_swing`, `_duel`, `_test_human_respite`) ; passer les nouveaux champs |
| arc bandé : `_strike`, `_swing`, `_upkeep`, `_shot_dir`, `_test_roll` | bander à fond puis relâcher ; l'usure de garde attendue compte ce temps ; `_test_roll` relance la roulade au relâchement |
| chute : `_test_weapons` | les armes de tir visent assez haut pour toucher la poitrine à la portée mesurée |
| chute : `_test_aim` | la direction attendue est la visée réglée (`Rules.zeroed`), non plus la visée brute |
| cadence : `_test_weapons` | l'arc est relâché une fois bandé ; son délai attendu est le plus long entre `cooldown` et bander puis reprendre |
| recul : `_test_claims` | le coureur regarde où il court |
| `match_batch.gd` | l'humain fictif relâche l'arc bandé et applique les ralentis de l'arc et du recul |

`bots_test.gd`, `net_test.gd` et `view_test.gd` n'ont reçu que des ajouts. `aim_test.gd` (nouveau) passe par la vraie `aim_direction()` à 15, 30, 40 et 50 m, corps et tête.

| Test (auteur) | Vérifie |
|---|---|
| `combat_test.gd` (jeu) | coût, attente et retour d'endurance dans chaque état ; geste refusé sans endurance ; impact au tic exact de chaque arme, et cible sortie de portée pendant l'élan épargnée |
| | garde : chaque arme et bouclier, 59° et 61°, flèche avec et sans bouclier, armure, bris au 3e coup de hache et au 5e d'épée ; garde tenue sous la hache répétée : un seul vacillement |
| | parade : 0,10 s et 0,15 s après l'appui, bouton relâché trop peu, flèche ; deux coups au même tic, même résultat en inversant les numéros |
| | roulade : distance, 0,25 s intouchable et 0,35 s touché, brume, mur, demande gardée 0,25 s, soin annulé |
| | échange : 0,3 s, délais séparés, deux arbalètes, demande pendant un élan ; bouclier ramassé, remplacé et lâché ; bot endormi engagé à 20 tics/s |
| `rules_test.gd` (jeu) | tout l'existant ; rejeu identique ; humain : roulade acceptée sans correction, course garde levée corrigée |
| `net_test.gd` (jeu) | `block`, `roll` et `swap` par ENet ; angle hors bornes et `block` non booléen ignorés ; `tired` reçu par l'intéressé seul |
| `bots_test.gd` (créatures) | l'existant, dont la cible immobile tuée sous 60 s ; contre un attaquant fictif qui répète ses coups, 40 duels par arme : gardes, roulades et parades dans les fourchettes, dague moins souvent arrêtée que hache ; aucun duel de bots de plus de 90 s |
| `view_test.gd` (artiste) | l'existant ; nouveaux signaux et états pour 50 combattants ; mort pendant une roulade ou une garde ; modèle du joueur remis à zéro ; aucun nœud restant |
| `walk_test.gd` | passe sans modification |

**Lot de 20 parties**, critères actuels conservés, plus :
- l'humain fictif garde, roule et échange, avec au plus 5 % de positions refusées ;
- afficher par partie : coups gardés, parades, gardes brisées, roulades, échanges ;
- sur le lot, 10 à 50 % des impacts de mêlée gardés ou parés, et chaque geste utilisé dans chaque partie ;
- `server.tick()` : 4 ms en moyenne et 12 ms au pire.

Repère mesuré avant la tâche (parties 1 à 5, 4 cœurs) : 10 min 24 à 12 min 40 par partie, 243 morts par arme sur 245, 9 à 12 s réelles, 0,60 ms par tic en moyenne et 5,5 ms au pire. Une durée moyenne au-delà de 16 min est à signaler au directeur.

**Images** de `capture_match.gd`, regardées par l'artiste et le relecteur : élan de hache, garde au bouclier, garde à l'épée, parade, vacillement, milieu de roulade, bouclier au dos avec un arc, barre d'endurance basse, visée lointaine, arc bandé en visée.

## 8. Fin de la tâche

Réussie quand tous les tests et le lot passent, que le relecteur accepte le code et les images, et qu'une partie hors ligne permet de garder, parer, rouler et échanger sans correction de position. Le ressenti (coût de la roulade, fenêtre de parade, touches) se règle ensuite avec les retours d'Alexandre, sans bloquer la suite du plan : un seul fichier de chiffres, `rules.gd`.

## Instruments

Une arme `"instrument": true` (le luth) ne frappe, ne bloque et ne pare pas ; `Rules.is_instrument()` la distingue partout où « armé » compte. Voir `musique.md`.
