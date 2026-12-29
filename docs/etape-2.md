# Étape 2 : partie complète, version brute

Réussie quand 20 parties de suite se terminent sans plantage. Reporté : animaux et pillage (étape 3), modèles, animations et sons soignés (étape 4), hébergement, reconnexion et protection sérieuse contre la triche (étape 5).

## 1. Règles

Les chiffres font foi dans `src/game/rules.gd` (texte exact au § 4).

- **Partie** : 50 combattants, un par plage de départ. Trêve de 15 s sans dégâts entre combattants. Le dernier vivant gagne.
- **Vie** : 100 PV, sans régénération. Un bandage rend 40 PV après 3 s ; pendant ce temps, on marche sans courir, et attaquer annule le soin sans consommer le bandage. Maximum : 5 bandages.
- **Armure** : niveaux 0 à 3, dégâts des armes réduits de 0, 20, 35 ou 50 %. Elle ne protège pas de la brume.
- **Inventaire** : 2 armes, 1 armure, bandages, 40 flèches. Les poings servent si la case active est vide. Une arme ramassée remplit une case vide, sinon remplace l'arme active, qui tombe au sol. Une armure est prise seulement si elle est meilleure.
- **Corps à corps** : deux vivants restent à 0,8 m au moins (`MIN_SEPARATION`). Le serveur pousse les bots, jamais un humain (sa position serait refusée) ; le client écarte lui-même le joueur.
- **Répit du joueur** : un bot n'inflige à un humain que 0,6 fois les dégâts (`BOT_VS_HUMAN`) et attend au moins 1 s après l'avoir à portée avant le premier coup (`HUMAN_GRACE`). La réaction des bots commence au plus tôt à la fin de la trêve.
- **Tourelles du donjon** : pleines pour la simulation et les bots (déplacement, vue, flèches), sans butin.
- **Mort** : armes, armure, bandages et flèches tombent en objets séparés autour du corps.

| Arme | Dégâts | Portée (m) | Délai (s) | Demi-angle |
|---|---|---|---|---|
| Poings | 8 | 1,6 | 0,6 | 50° |
| Dague | 18 | 1,8 | 0,5 | 50° |
| Hache | 34 | 2,2 | 1,0 | 50° |
| Épée | 28 | 2,4 | 0,75 | 50° |
| Lance | 26 | 3,2 | 0,9 | 25° |
| Arc | 30 | 70 | 1,2 | flèche à 45 m/s |
| Arbalète | 55 | 90 | 2,6 | carreau à 60 m/s |

- **Mêlée** : frappe instantanée du combattant le plus proche dans le secteur, avec moins de 2 m d'écart de hauteur et aucun mur entre les deux.
- **Tir** : départ à 1,4 m du sol, ligne droite, arrêt au relief, aux bâtiments ou au premier combattant à moins de 0,6 m de la trajectoire. Arc et arbalète partagent les flèches ; l'arme trouvée au sol en apporte 12, un paquet 10. Sans flèche, on frappe avec les poings.

**Butin**, tiré avec le `rng` de la partie, seulement sur des cases où `walk_field() >= 0` (cour du château : cases non bloquées, entre 20 et 45 m du centre) :

| Lieu | Objets | Armes proposées | Armure |
|---|---|---|---|
| Près de chaque départ (15 à 40 m) | 1 | dague, hache | aucune |
| Village niveau 1 (7) | 8 | dague, hache, lance, arc | 1 |
| Village niveau 2 (5) | 12 | hache, épée, lance, arc | 1 ou 2 |
| Village niveau 3 (3) | 16 | épée, lance, arc, arbalète | 2 ou 3 |
| Cour du château | 16 | épée, arbalète | 3 |

Départ : toujours une arme. Ailleurs : arme 40 %, armure 20 %, bandage 25 %, flèches 15 %.

**Brume**, disque sûr centré sur le château :

| Temps | Rayon sûr | Dégâts hors du disque |
|---|---|---|
| 0 à 3 min | 1000 m | 1 PV/s |
| 3 à 6 | 1000 vers 800 | 1 |
| 6 à 8 | 800 | 2 |
| 8 à 11 | 800 vers 550 | 2 |
| 11 à 13 | 550 | 3 |
| 13 à 16 | 550 vers 320 | 4 |
| 16 à 17 min 30 | 320 | 5 |
| 17 min 30 à 20 | 320 vers 150 | 6 |
| Finale, 0 à 3 min après l'ouverture | rayon courant vers 60 | 8 |
| Finale, 3 à 4 | 60 | 10 |
| Finale, 4 à 6 | 60 vers 0 | 12 |

**Portes** : les quatre s'ouvrent dès qu'il reste 10 vivants ou à 20 min, selon le premier des deux, et la finale commence aussitôt. À rayon nul, tout le monde subit la brume : la partie finit donc avant environ 27 min.

**Égalité** : si les derniers vivants meurent au même tic, gagne celui qui avait le plus de PV avant ce tic, puis le plus d'éliminations, puis le plus petit numéro. Il y a toujours un gagnant, et un seul.

## 2. Architecture

```
clavier -> Player -> MatchClient -> lien (local ou ENet) -> MatchServer -> MatchSim
                                                               ^ BotDirector écrit fighter.intent
écran <- MatchView, Hud <- MatchClient <- instantanés et événements <-+
```

- `src/game/`, `src/net/` et `src/bots/` n'utilisent que des `RefCounted` : aucun nœud, aucune physique de scène, aucune horloge réelle. Seul `server_main.gd` est un `SceneTree`.
- Hors ligne, le client possède un `MatchServer` et un `LocalLink`. En réseau, seul le lien change. L'interface ne lit que `MatchClient`, jamais la simulation.
- Simulation à 20 tics/s, instantanés à 10/s. Chaque client reçoit les combattants à moins de 250 m et le butin à moins de 120 m.
- **Mouvement des bots** : la simulation déplace le point le long de `intent.move_dir`, à la hauteur de `SimGround.ground_y`, et glisse sur un axe devant un obstacle. Aucun `CharacterBody3D`.
- **Mouvement des humains** : `player.gd` avance tout de suite et propose sa position. Le serveur la refuse si elle dépasse la vitesse de course de 15 % (plus 1 m de marge), sort du monde, s'écarte de la hauteur du sol (-2 à +15 m, plus haut si c'est une chute d'une falaise, comptée depuis la dernière place d'où il ait pu tomber : `_fall_from`) ou franchit l'enceinte fermée ; il renvoie alors la bonne position. Refusé 1,5 s de suite en l'air (`CLAIM_HUNG`), un joueur est reposé plutôt que de rester suspendu : sur son dernier appui s'il est tout près et pas plus haut, sinon au sol, sous lui (`_unhang`). C'est un compromis assumé de la version brute, à durcir à l'étape 5. Tout le reste est une intention.
- **Bots endormis** : sans humain vivant à moins de 200 m, un combattant avance un tic sur 4 (pas de 0,2 s) et réfléchit environ 1 fois/s, 4 fois/s en combat. Éveillé : chaque tic, réflexion 5 fois/s. Règles et dégâts sont identiques. Les réflexions sont étalées selon `id`.
- Tout hasard vient de `sim.rng`. Même île et même numéro de partie sans humain : même gagnant, même durée.
- `MatchServer.start()` doit pouvoir s'exécuter dans le fil de génération de `main.gd`.

**Navigation** (mesuré : `walk_field()` prend environ 0,25 s et s'arrête devant les portes). `NavGrid` calcule une fois les pas permis avec les mêmes critères que `walk_field()` (réutiliser `_steep_faces()` et `_closed_steps()`), dans les deux sens. Un champ par destination (chaque village, château), calculé à la première demande puis partagé par tous les bots. Pour une cible proche : ligne droite si les pas sont permis, sinon A* limité à 400 cases, sinon champ le plus proche. Après l'ouverture, ajouter le passage de chaque porte (axe x = 0 ou z = 0, ouverture de 6,4 m, cases bloquées à 52 et 56 m du centre) et la cour. Le donjon reste bloqué.

## 3. Partage des fichiers

Personne ne modifie un fichier d'un autre, ni `src/world/`. Un besoin sur l'interface d'autrui se signale dans le compte rendu.

| Agent | Fichiers |
|---|---|
| développeur-jeu | `src/game/*`, `src/net/*`, `src/player/player.gd`, `src/main.gd`, `tests/rules_test.gd`, `tests/net_test.gd`, `tests/match_batch.gd`, `.github/workflows/tests.yml` |
| développeur-créatures | `src/bots/nav_grid.gd`, `src/bots/bot_director.gd`, `src/bots/bot_brain.gd`, `tests/bots_test.gd` |
| artiste-technique | `src/view/*`, `src/ui/hud.gd`, `shaders/mist.gdshader`, `tests/view_test.gd`, `tools/capture_match.gd` |

**Premier geste de chacun**, avant tout le reste : créer ses fichiers avec les signatures du § 4 et des corps vides qui compilent. Les `preload` croisés fonctionnent alors tout de suite.

En attendant les autres : l'artiste crée un `MatchClient`, remplit ses champs et émet ses signaux ; les créatures commencent par `NavGrid`, qui ne dépend que d'`IslandData` ; le jeu teste combat et brume avec des intentions écrites à la main.

## 4. Interfaces

### `src/game/rules.gd` (jeu, à copier tel quel)

```gdscript
extends RefCounted
## Règles chiffrées de la partie. Aucun état.

const TICK := 0.05            ## secondes par tic
const SLEEP_TICKS := 4        ## un combattant endormi avance un tic sur 4
const WAKE_RADIUS := 200.0
const SNAPSHOT_TICKS := 2
const SEE_FIGHTERS := 250.0
const SEE_LOOT := 120.0

const FIGHTERS := 50
const MAX_HP := 100.0
const TRUCE := 15.0
const WALK_SPEED := 4.2
const RUN_SPEED := 7.5
const PICKUP_RANGE := 2.5
const PICK_NEAREST := 0       ## les numéros d'objets commencent à 1
const HEAL_AMOUNT := 40.0
const HEAL_SECONDS := 3.0
const MAX_BANDAGES := 5
const MAX_ARROWS := 40
const WEAPON_ARROWS := 12
const ARROW_BUNDLE := 10
const ARMOR_FACTOR: Array[float] = [1.0, 0.8, 0.65, 0.5]
const MELEE_HEIGHT := 2.0
const SHOT_HEIGHT := 1.4
const ARROW_HIT_RADIUS := 0.6

const MIN_SEPARATION := 0.8   ## écart horizontal minimal entre deux combattants vivants
const BOT_VS_HUMAN := 0.6     ## part des dégâts d'un bot qui atteint un humain
const HUMAN_GRACE := 1.0      ## secondes au moins avant le premier coup d'un bot sur un humain

const GATE_SURVIVORS := 10
const GATE_TIME := 1200.0

## angle : demi-angle en degrés ; speed > 0 : arme de tir.
const WEAPONS := {
	"fists": {"name": "Poings", "damage": 8.0, "range": 1.6, "cooldown": 0.6, "angle": 50.0, "speed": 0.0},
	"dagger": {"name": "Dague", "damage": 18.0, "range": 1.8, "cooldown": 0.5, "angle": 50.0, "speed": 0.0},
	"axe": {"name": "Hache", "damage": 34.0, "range": 2.2, "cooldown": 1.0, "angle": 50.0, "speed": 0.0},
	"sword": {"name": "Épée", "damage": 28.0, "range": 2.4, "cooldown": 0.75, "angle": 50.0, "speed": 0.0},
	"spear": {"name": "Lance", "damage": 26.0, "range": 3.2, "cooldown": 0.9, "angle": 25.0, "speed": 0.0},
	"bow": {"name": "Arc", "damage": 30.0, "range": 70.0, "cooldown": 1.2, "angle": 0.0, "speed": 45.0},
	"crossbow": {"name": "Arbalète", "damage": 55.0, "range": 90.0, "cooldown": 2.6, "angle": 0.0, "speed": 60.0},
}

## Clés : -1 près d'un départ, 1 à 3 niveau du village, 4 cour du château.
const LOOT := {
	-1: {"count": 1, "weapons": ["dagger", "axe"], "armor": []},
	1: {"count": 8, "weapons": ["dagger", "axe", "spear", "bow"], "armor": [1]},
	2: {"count": 12, "weapons": ["axe", "sword", "spear", "bow"], "armor": [1, 2]},
	3: {"count": 16, "weapons": ["sword", "spear", "bow", "crossbow"], "armor": [2, 3]},
	4: {"count": 16, "weapons": ["sword", "crossbow"], "armor": [3]},
}
const LOOT_CHANCES := {"weapon": 0.40, "armor": 0.20, "bandage": 0.25, "arrows": 0.15}

## [fin en secondes, rayon au début, rayon à la fin, dégâts par seconde]
const MIST: Array[Array] = [
	[180.0, 1000.0, 1000.0, 1.0], [360.0, 1000.0, 800.0, 1.0],
	[480.0, 800.0, 800.0, 2.0], [660.0, 800.0, 550.0, 2.0],
	[780.0, 550.0, 550.0, 3.0], [960.0, 550.0, 320.0, 4.0],
	[1050.0, 320.0, 320.0, 5.0], [1200.0, 320.0, 150.0, 6.0],
]
## Même format, compté depuis l'ouverture ; le premier rayon est le rayon courant.
const FINALE: Array[Array] = [
	[180.0, -1.0, 60.0, 8.0], [240.0, 60.0, 60.0, 10.0], [360.0, 60.0, 0.0, 12.0],
]


## État de la brume. gate_time : instant de l'ouverture, ou -1 si les portes sont fermées.
## Rend {radius, next_radius, left, shrinking, damage} ; left = secondes avant la phase suivante.
static func mist_at(time: float, gate_time: float) -> Dictionary:
	var table := MIST
	var t := time
	var first := 0.0
	if gate_time >= 0.0:
		table = FINALE
		t = time - gate_time
		first = mist_at(gate_time, -1.0).radius
	var start := 0.0
	for phase in table:
		var from: float = phase[1] if phase[1] >= 0.0 else first
		if t < phase[0]:
			return {"radius": lerpf(from, phase[2], (t - start) / (phase[0] - start)),
					"next_radius": phase[2], "left": phase[0] - t,
					"shrinking": from != phase[2], "damage": phase[3]}
		start = phase[0]
	var last: Array = table[-1]
	return {"radius": last[2], "next_radius": last[2], "left": 0.0,
			"shrinking": false, "damage": last[3]}
```

### `src/game/fighter.gd` (jeu, à copier tel quel)

```gdscript
extends RefCounted
## État d'un combattant sur le serveur. Seul MatchSim le modifie, sauf `intent`.

class Intent extends RefCounted:
	var move_dir := Vector3.ZERO   ## horizontal, longueur <= 1
	var run := false
	var aim := Vector3.FORWARD     ## direction de frappe ou de tir, normalisée
	var attack := false            ## maintenu
	# Gestes uniques : MatchSim les remet à -1 ou false après usage.
	var pickup := -1               ## numéro d'objet, ou Rules.PICK_NEAREST
	var slot := -1                 ## 0 ou 1 : arme à prendre en main
	var heal := false
	# Humains seulement : position proposée par le client.
	var has_claim := false
	var claim := Vector3.ZERO

var id := 0                        ## 1 à 50
var human := false
var alive := true
var awake := false                 ## un humain vivant est à moins de WAKE_RADIUS
var pos := Vector3.ZERO            ## pieds
var speed := 0.0
var heading := 0.0                 ## rotation Y, l'avant est -Z
var hp := 100.0
var armor := 0
var weapons: Array[String] = ["", ""]
var active_slot := 0
var arrows := 0
var bandages := 0
var cooldown := 0.0
var heal_left := 0.0               ## > 0 pendant un soin
var kills := 0
var rank := 0                      ## 0 tant que la partie continue pour lui
var last_hurt_by := 0              ## 0 : personne ou la brume
var last_hurt_time := -1000.0
var intent := Intent.new()


## Arme réellement en main ; « fists » si la case est vide.
func weapon() -> String:
	return weapons[active_slot] if weapons[active_slot] != "" else "fists"
```

### Autres fichiers du jeu (signatures ; `Fighter`, `IslandData`… sont des `preload`)

`src/game/sim_ground.gd`

| Méthode | Rôle |
|---|---|
| `setup(data: IslandData) -> void` | |
| `gates_open: bool` | faux au départ ; `MatchSim` le passe à vrai |
| `ground_y(x: float, z: float) -> float` | relief, ou tablier et rampes de pont (`bridge_ramp`) |
| `is_free(x: float, z: float) -> bool` | case non bloquée, eau pas trop profonde, passage des portes selon `gates_open` |
| `line_clear(a: Vector3, b: Vector3) -> bool` | ni relief ni boîte exacte de bâtiment entre les deux ; les arbres ne comptent pas |

`src/game/match_sim.gd`

| Membre | Rôle |
|---|---|
| `setup(data: IslandData, match_seed: int, humans: int) -> void` | combattants 1 à `humans` humains, les autres bots |
| `data`, `ground: SimGround`, `rng: RandomNumberGenerator` | |
| `tick: int`, `time: float`, `gate_time: float` (-1 si fermé), `mist: Dictionary` | |
| `fighters: Array[Fighter]` (indice = id - 1), `alive_count: int` | |
| `loot: Dictionary` | id -> `{id, kind, item, amount, pos}` ; `kind` : `weapon`, `armor`, `bandage`, `arrows` ; `item` : clé de `WEAPONS` ou `""` ; `amount` : niveau d'armure, quantité ou flèches jointes |
| `winner_id: int` | 0 tant que la partie dure |
| `events: Array[Dictionary]` | événements du dernier `step()`, vidés au début du suivant |
| `step_dt(f: Fighter) -> float` | durée dont `f` avancera au prochain `step()` : 0.05, 0.2, ou 0 si ce n'est pas son tour ou s'il est mort |
| `step() -> void` | avance d'un tic ; sans effet s'il y a un gagnant |
| `fighters_near(pos: Vector3, radius: float) -> Array[Fighter]` | vivants, par grille de hachage |
| `loot_near(pos: Vector3, radius: float) -> Array[Dictionary]` | |
| `drop_human(id: int) -> void` | l'humain parti devient un bot |

`src/game/loot_table.gd` : `static fill(sim: MatchSim) -> void` (sans `preload` de `MatchSim` : paramètre `RefCounted`, pour éviter une boucle).

Événements (`t` = type) : `attack {id, weapon}`, `hurt {id, by, amount}`, `died {id, by, cause, rank}` (`cause` : clé d'arme ou `mist`), `arrow {arrow, by, from, dir, speed, weapon}`, `arrow_end {arrow, pos}`, `picked {id, loot}`, `gates {}`, `over {winner}`.

`src/net/match_server.gd`

| Méthode | Rôle |
|---|---|
| `start(data: IslandData, match_seed: int, humans: int) -> void` | crée `sim`, `NavGrid`, `BotDirector` |
| `sim: MatchSim`, `bots: BotDirector` | |
| `tick() -> void` | `bots.update()` puis `sim.step()`, puis remplit les messages |
| `receive(fighter_id: int, msg: Dictionary) -> void` | vérifie types et valeurs ; ignore tout message invalide |
| `take_messages(fighter_id: int) -> Array[Dictionary]` | messages à envoyer, retirés de la file |

Messages, champ `k`. Du serveur : `welcome {id, seed, match_seed}` ; `snap {time, alive, gates, mist, me, fighters, loot}` ; `event {e}` (événements proches, plus `died`, `gates` et `over` pour tous) ; `fix {pos}`. Du client : `move {dir, run, aim, attack, pos}` à 20/s ; `act {a, v}` avec `a` = `pickup`, `slot` ou `heal`. `snap` et `move` peuvent se perdre ; les autres sont fiables.

`src/net/local_link.gd` et `src/net/enet_link.gd` ont la même forme : `send(msg: Dictionary) -> void`, `poll() -> Array[Dictionary]`, `close() -> void`. Création : `LocalLink.new(server, fighter_id)` ; `EnetLink.new()` puis `connect_to(address: String, port: int) -> Error`. `src/net/enet_host.gd` : `listen(port: int, max_humans: int) -> Error`, `poll()`, `flush()`. ENet par `ENetMultiplayerPeer` et paquets `var_to_bytes` / `bytes_to_var` (jamais avec objets), sans RPC : client et serveur se testent dans un seul processus.

`src/net/server_main.gd` : `godot --headless --path . -s src/net/server_main.gd -- --port=7777 --seed=1 --wait=30`. Attend les humains pendant `wait` secondes, comble avec des bots, joue, écrit le gagnant, quitte. Arrivée tardive refusée ; départ remplacé par un bot.

`src/net/match_client.gd` (l'artiste ne dépend que de ce fichier)

```gdscript
extends RefCounted
## Ce que ce joueur sait de la partie, hors ligne comme en réseau.

const IslandData := preload("res://src/world/island_data.gd")

signal fighter_attacked(id: int, weapon: String)
signal fighter_hurt(id: int, by: int, amount: float)
signal fighter_died(id: int, by: int, cause: String, rank: int)
signal arrow_fired(arrow: int, by: int, from: Vector3, dir: Vector3, speed: float, weapon: String)
signal arrow_ended(arrow: int, pos: Vector3)
signal item_picked(id: int, loot_id: int)
signal gates_opened
signal match_over(winner_id: int)
signal position_fixed(pos: Vector3)

var data: IslandData
var my_id := 0
var time := 0.0
var alive := 50
var gates_open := false
var winner_id := 0
var mist := {"radius": 1000.0, "next_radius": 1000.0, "left": 180.0, "shrinking": false, "damage": 1.0}
## Moi : {hp, armor, weapons: Array, slot, arrows, bandages, heal_left, cooldown, kills, rank, alive}
var me := {"hp": 100.0, "armor": 0, "weapons": ["", ""], "slot": 0, "arrows": 0, "bandages": 0,
		"heal_left": 0.0, "cooldown": 0.0, "kills": 0, "rank": 0, "alive": true}
## Vivants proches, sauf moi : id -> {id, pos, heading, speed, weapon, armor, human}
var fighters := {}
## Objets proches : id -> {id, kind, item, amount, pos}
var loot := {}


## À appeler à chaque image physique : envoie les intentions, lit les messages.
func update(_delta: float) -> void:
	pass


func send_move(_dir: Vector3, _run: bool, _aim: Vector3, _attack: bool, _pos: Vector3) -> void:
	pass


## action : « pickup », « slot » ou « heal ».
func send_action(_action: String, _value: int) -> void:
	pass
```

Les corps vides sont à remplir, et `setup(link, data)` à ajouter.

`src/player/player.gd` : ajouter `signal action_requested(action: String, value: int)`, `wants_attack: bool`, `aim_direction() -> Vector3` (vise ce qui est au centre de l'écran, couches 1 et 4, à 90 m au plus), `hand_anchor() -> Node3D` (main droite, l'arme y est accrochée par l'artiste) et `controls_enabled: bool` (faux après la mort). La marche existante et `walk_test.gd` ne changent pas.

`src/main.gd` : sans option, partie hors ligne avec 1 humain et 49 bots ; `--promenade` : l'île seule, comme à l'étape 1 (vol libre permis seulement là) ; `--connect=adresse:port` : partie en réseau. `main.gd` accumule le temps et appelle `server.tick()` à 20/s, au plus 3 tics par image. Il relie `gates_opened` à `IslandView.open_gates()` et `position_fixed` à la position du joueur, sans tourner sa caméra. R relance une île et une partie ; en pleine partie (vivant, sans gagnant), il faut un second appui dans les 2 s. Hors ligne, un instantané part à chaque tic et les autres combattants sont affichés avec 0,07 s de retard (0,15 s en réseau).

### `src/bots/` (créatures)

`nav_grid.gd`

| Méthode | Rôle |
|---|---|
| `setup(data: IslandData) -> void` | moins de 1,5 s |
| `open_gates() -> void` | ajoute portes et cour, invalide le champ du château |
| `is_walkable(cell: int) -> bool`, `can_step(from: int, to: int) -> bool` | |
| `field_to(target: Vector2) -> PackedInt32Array` | case suivante, comme `walk_field()` ; gardé en mémoire par case d'arrivée, 24 champs au plus |
| `path(from: Vector2, to: Vector2, max_cells := 400) -> PackedVector2Array` | vide si trop loin ou inaccessible |
| `straight_clear(from: Vector2, to: Vector2) -> bool` | |

`bot_director.gd` : `setup(sim: MatchSim, nav: NavGrid) -> void`, `update() -> void` (appelé avant chaque `sim.step()` ; écrit seulement `fighter.intent` des vivants non humains, suivi du chemin quand `step_dt(f) > 0`, réflexion étalée). `bot_brain.gd` : un par bot, `think(sim, nav)` et `steer(sim, nav, dt)`.

Comportement, par priorité :
1. sortir de la brume, en partant assez tôt pour arriver avant elle ;
2. se soigner sous 50 PV si aucun ennemi n'est à moins de 15 m, fuir sous 25 PV si l'on a un bandage ;
3. combattre un ennemi visible à moins de 60 m si l'on est armé, 8 m sinon ; approcher ou garder la distance selon l'arme ;
4. ramasser l'objet utile à moins de 40 m ;
5. aller au village le plus proche encore sûr et non visité, puis vers le centre ; entrer au château dès l'ouverture.

Battables : réaction de 0,4 à 0,9 s, erreur de tir de 3 à 7°, pas de visée à travers les murs. Un bot sans progrès depuis 5 s change de chemin.

### Affichage (artiste)

- `src/view/match_view.gd` (`Node3D`) : `setup(data: IslandData, client: MatchClient, player: Node3D) -> void`. Crée et retire les vues, dessine flèches et arme du joueur.
- `src/view/fighter_view.gd` (`Node3D`) : `setup(info: Dictionary)`, `apply(info: Dictionary)`, `play_attack(weapon: String)`, `play_hurt()`, `play_death()`. Position interpolée avec 150 ms de retard. Capsule de visée sur la couche 4 (`collision_layer = 8`), masque nul, sans gêner la marche. Au-delà de 120 m : une seule maille.
- `src/view/loot_view.gd` : `setup(info: Dictionary)`. Forme reconnaissable par type, couleur selon la valeur.
- `src/view/mist_view.gd` : `setup(client: MatchClient)`. Mur cylindrique visible de loin et voile d'écran quand on est dedans.
- `src/ui/hud.gd` : `setup(data: IslandData, player: Node3D, map: Image, client: MatchClient = null) -> void` ; `null` = promenade, comme aujourd'hui. Affiche vie, armure, 2 armes, flèches, bandages, barre de soin, survivants, temps, compte à rebours de la brume et distance au bord sûr, état des portes, viseur, objet à portée (« E : prendre Épée »), dernières éliminations. Carte : cercle actuel et prochain cercle. Fin : « VICTOIRE » ou « DÉFAITE », rang, éliminations, « R : rejouer ».

Touches (physiques, sauf R et M) : clic gauche attaquer, E ramasser, 1 et 2 armes, H se soigner, Maj courir, Espace sauter, molette distance de caméra, M carte, R nouvelle partie, Échap souris. `player.gd` les lit, `hud.gd` les affiche.

## 5. Tests exigés

Chaque test utilise `tests/error_counter.gd`, sort avec le code 1 au moindre échec et donne les numéros d'île et de partie.

| Test (auteur) | Vérifie |
|---|---|
| `rules_test.gd` (jeu) | chaque arme : dégâts, portée, délai, angle ; armure ; mur qui arrête coup et flèche ; soin ; ramassage et échange ; butin accessible et compte par zone ; brume aux bornes de chaque phase ; portes à 10 vivants et à 20 min ; égalité au dernier tic ; position trop rapide refusée ; même partie rejouée à l'identique |
| `net_test.gd` (jeu) | serveur et 2 clients ENet dans un processus : accueil, mouvement, coup reçu, départ remplacé par un bot, message invalide ignoré |
| `bots_test.gd` (créatures) | îles 1 à 5 : chaque départ atteint un village, puis la cour après l'ouverture et jamais avant ; `NavGrid.setup` sous 1,5 s ; un bot armé tue une cible immobile ; aucun bot plus de 60 s sans progrès alors qu'il veut avancer |
| `view_test.gd` (artiste) | faux `MatchClient` : 50 apparitions et disparitions, tous les signaux, victoire, défaite, sans erreur ni nœud restant |
| `match_batch.gd` (jeu) | le lot ci-dessous |

**Lot de 20 parties** : `godot --headless --path . -s tests/match_batch.gd -- --matches=20 --first=1`. Tics enchaînés sans attendre l'horloge, îles 1 à 20. Les parties 5, 10, 15 et 20 ont un humain fictif (combattant 1, `human = true`, conduit par un script de test simple) pour exercer les bots éveillés et la position proposée. Réussi si :
- 20 gagnants uniques, 0 erreur, chaque partie finie avant 28 min de jeu, portes ouvertes au bon moment ;
- au moins la moitié des morts du lot dues aux armes, et non à la brume ;
- 30 s réelles au plus par partie sur une machine à 4 cœurs, génération comprise ;
- une ligne par partie (île, gagnant, durée, ouverture, morts par arme et par brume, temps réel), puis un `RÉSUMÉ`.

Les tests de l'étape 1 passent toujours. `tests.yml` lance tous les tests ; le lot complet compris.

**Images** : `tools/capture_match.gd` produit combat, butin, mur de brume, dans la brume, carte, victoire et défaite. **Fluidité** : `server.tick()` prend 4 ms en moyenne et 12 ms au pire, avec 50 combattants et un humain.

## 6. Ordre et fin

1. Les trois agents posent leurs signatures, puis travaillent en parallèle.
2. Le développeur-jeu assemble dans `main.gd` et lance le lot ; chaque défaut revient à l'auteur du fichier.
3. Le testeur relance tous les tests et le lot, le relecteur relit le code et les images.
4. L'étape est réussie avec un lot de 20 sans échec et une partie hors ligne jouée du départ à l'écran de fin. Export Windows ensuite, puis feuille de route mise à jour.
