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
## Visée à l'arc et à l'arbalète (humains).
const AIM_SPEED := 2.6         ## m/s en visant
const HIP_SPREAD := 2.0        ## écart maximal, en degrés, d'un tir en marchant sans viser
## Coup à la tête : facteurs de dégâts et zone, en mètres depuis les pieds et l'axe.
const HEAD_ARROW := 1.75
const HEAD_MELEE := 1.4
const HEAD_LOW := 1.5
const HEAD_HIGH := 1.95
const HEAD_RADIUS := 0.35      ## flèches : distance horizontale à l'axe du corps

const MIN_SEPARATION := 0.8   ## écart horizontal minimal entre deux combattants vivants
const BOT_VS_HUMAN := 0.6     ## part des dégâts d'un bot qui atteint un humain
const HUMAN_GRACE := 1.0      ## secondes au moins avant le premier coup d'un bot sur un humain

const MAX_STAMINA := 100.0
const STAMINA_DELAY := 0.8
const STAMINA_REGEN := 25.0
const STAMINA_REGEN_RUN := 12.0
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
const GUARD_UPKEEP := 4.0       ## endurance par seconde de garde tenue
const GUARD_REARM := 20.0       ## après une garde tombée : endurance avant de la relever
const STAGGER_REST := 1.5       ## après une garde brisée, pas d'autre vacillement
const ARROW_SHIELD_DRAIN := 2.0 ## flèche ou carreau arrêté par un bouclier
const ENGAGED_SECONDS := 3.0
const ENGAGE_RADIUS := 6.0
## Indice : niveau du bouclier ; 0 = arme seule (« leak » vient alors de l'arme).
const SHIELD_NAMES: Array[String] = ["", "Bouclier de bois", "Bouclier de fer"]
const SHIELD_LEAK: Array[float] = [1.0, 0.2, 0.1]
const SHIELD_DRAIN: Array[float] = [1.0, 0.7, 0.5]

const GATE_SURVIVORS := 10
const GATE_TIME := 1200.0

## angle : demi-angle en degrés ; speed > 0 : arme de tir. hands : mains prises ;
## windup : élan (s) ; cost : endurance ; crush : poids sur la garde ; leak : part des
## dégâts qui passe quand on garde avec cette arme seule.
const WEAPONS := {
	"fists": {"name": "Poings", "damage": 8.0, "range": 1.6, "cooldown": 0.6, "angle": 50.0, "speed": 0.0,
			"hands": 1, "windup": 0.15, "cost": 6.0, "crush": 0.5, "leak": 0.8},
	"dagger": {"name": "Dague", "damage": 18.0, "range": 1.8, "cooldown": 0.5, "angle": 50.0, "speed": 0.0,
			"hands": 1, "windup": 0.15, "cost": 8.0, "crush": 0.6, "leak": 0.65},
	"axe": {"name": "Hache", "damage": 34.0, "range": 2.2, "cooldown": 1.0, "angle": 50.0, "speed": 0.0,
			"hands": 1, "windup": 0.4, "cost": 22.0, "crush": 1.6, "leak": 0.5},
	"sword": {"name": "Épée", "damage": 28.0, "range": 2.4, "cooldown": 0.75, "angle": 50.0, "speed": 0.0,
			"hands": 1, "windup": 0.25, "cost": 14.0, "crush": 1.0, "leak": 0.4},
	"spear": {"name": "Lance", "damage": 26.0, "range": 3.2, "cooldown": 0.9, "angle": 25.0, "speed": 0.0,
			"hands": 2, "windup": 0.25, "cost": 14.0, "crush": 0.9, "leak": 0.45},
	"bow": {"name": "Arc", "damage": 30.0, "range": 70.0, "cooldown": 1.2, "angle": 0.0, "speed": 45.0,
			"hands": 2, "windup": 0.0, "cost": 10.0, "crush": 0.8, "leak": 1.0},
	"crossbow": {"name": "Arbalète", "damage": 55.0, "range": 90.0, "cooldown": 2.6, "angle": 0.0, "speed": 60.0,
			"hands": 2, "windup": 0.0, "cost": 6.0, "crush": 1.2, "leak": 1.0},
}

## Clés : -1 près d'un départ, 1 à 3 niveau du village, 4 cour du château.
const LOOT := {
	-1: {"count": 1, "weapons": ["dagger", "axe"], "armor": [], "shield": []},
	1: {"count": 8, "weapons": ["dagger", "axe", "spear", "bow"], "armor": [1], "shield": [1]},
	2: {"count": 12, "weapons": ["axe", "sword", "spear", "bow"], "armor": [1, 2], "shield": [1]},
	3: {"count": 16, "weapons": ["sword", "spear", "bow", "crossbow"], "armor": [2, 3], "shield": [1, 2]},
	4: {"count": 16, "weapons": ["sword", "crossbow"], "armor": [3], "shield": [2]},
}
const LOOT_CHANCES := {"weapon": 0.36, "armor": 0.18, "shield": 0.12, "bandage": 0.22, "arrows": 0.12}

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


## Bouclier qui sert avec cette arme : aucun avec une arme à deux mains.
static func usable_shield(weapon: String, shield: int) -> int:
	return shield if WEAPONS[weapon].hands == 1 else 0


## L'arc et l'arbalète ne gardent pas. Le bouclier ne change rien à la réponse,
## toutes les autres armes pouvant garder seules.
static func can_guard(weapon: String, _shield: int) -> bool:
	return WEAPONS[weapon].speed == 0.0


## La plus lente des vitesses qui s'appliquent (serveur, bots et joueur).
static func move_speed(run: bool, healing: bool, guarding: bool, swinging: bool,
		staggered: bool, aiming := false) -> float:
	var speed := RUN_SPEED if run else WALK_SPEED
	if healing or swinging:
		speed = minf(speed, WALK_SPEED)
	if guarding:
		speed = minf(speed, GUARD_SPEED)
	if aiming:
		speed = minf(speed, AIM_SPEED)
	if staggered:
		speed = minf(speed, STAGGER_SPEED)
	return speed


## Le clic droit vise (au lieu de garder) avec une arme de tir.
static func can_aim(weapon: String) -> bool:
	return WEAPONS[weapon].speed > 0.0


static func is_head(height: float) -> bool:
	return height >= HEAD_LOW and height <= HEAD_HIGH


## Objet utile à qui porte cette armure, ces bandages, ces flèches et ce bouclier.
static func wants(item: Dictionary, armor: int, bandages: int, arrows: int,
		shield := 0) -> bool:
	match item.kind:
		"armor":
			return item.amount > armor
		"shield":
			return item.amount > shield
		"bandage":
			return bandages < MAX_BANDAGES
		"arrows":
			return arrows < MAX_ARROWS
	return true


## L'objet que prend la touche E : le plus proche des objets utiles à portée ({} s'il
## n'y en a pas). Sert au serveur comme à l'affichage.
static func nearest_pickup(pos: Vector3, items: Array, armor: int, bandages: int,
		arrows: int, shield := 0) -> Dictionary:
	var found := {}
	var best := INF
	for item: Dictionary in items:
		var dist: float = pos.distance_squared_to(item.pos)
		if dist < best and in_reach(pos, item.pos) and wants(item, armor, bandages, arrows, shield):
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
