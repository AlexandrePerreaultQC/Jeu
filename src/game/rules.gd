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


## Objet assez près pour être ramassé.
static func in_reach(pos: Vector3, item_pos: Vector3) -> bool:
	return Vector2(item_pos.x - pos.x, item_pos.z - pos.z).length() <= PICKUP_RANGE \
			and absf(item_pos.y - pos.y) < MELEE_HEIGHT


## Objet utile à qui porte cette armure, ces bandages et ces flèches.
static func wants(item: Dictionary, armor: int, bandages: int, arrows: int) -> bool:
	match item.kind:
		"armor":
			return item.amount > armor
		"bandage":
			return bandages < MAX_BANDAGES
		"arrows":
			return arrows < MAX_ARROWS
	return true


## L'objet que prend la touche E : le plus proche des objets utiles à portée ({} s'il
## n'y en a pas). Sert au serveur comme à l'affichage.
static func nearest_pickup(pos: Vector3, items: Array, armor: int, bandages: int,
		arrows: int) -> Dictionary:
	var found := {}
	var best := INF
	for item: Dictionary in items:
		var dist: float = pos.distance_squared_to(item.pos)
		if dist < best and in_reach(pos, item.pos) and wants(item, armor, bandages, arrows):
			best = dist
			found = item
	return found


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
