extends RefCounted
## Monter à cheval : réglages communs, puis tout ce que la partie fait d'un cavalier.
## Les qualités de chaque monture sont dans `ride`, src/creatures/creature_catalog.gd.
##
## La monture reste une créature : elle a sa vie et sa place dans la population. Montée,
## elle ne décide plus rien et suit son cavalier (Fighter.mount, Fighter.rider).

const ThroneHall := preload("res://src/world/throne_hall.gd")
const Rules := preload("res://src/game/rules.gd")
const Fighter := preload("res://src/game/fighter.gd")
const Catalog := preload("res://src/creatures/creature_catalog.gd")

const REACH := 3.0            ## distance où l'on peut se mettre en selle
const RIDER_HEIGHT := 1.2     ## un coup plus haut que cela touche le cavalier, sinon la monture
const CHARGE := 1.3           ## facteur des dégâts de mêlée au galop
const CHARGE_SPEED := 7.0     ## vitesse (m/s) à partir de laquelle on charge
const FALL_STAGGER := 0.8     ## vacillement quand la monture est tuée sous soi
const LEGS := Vector2(0.75, 0.5) ## pose en selle : jambes en avant et écartées (radians)
const STEP_ASIDE := 1.3       ## écart de la monture quand on descend


## Qualités d'une monture, {} si cette créature ne se monte pas (ou à pied, "").
static func stats(kind: String) -> Dictionary:
	return Catalog.KINDS[kind].get("ride", {}) if kind != "" else {}


## Vitesse en selle (serveur, bots et joueur).
static func speed(ride: Dictionary, run: bool, staggered: bool) -> float:
	if staggered:
		return Rules.STAGGER_SPEED
	return ride.run if run else ride.walk


## La monture libre la plus proche, ou null.
static func nearest(pos: Vector3, horses: Array) -> Fighter:
	var found: Fighter = null
	var best := REACH
	for horse: Fighter in horses:
		var at: Vector3 = horse.pos
		var gap := Vector2(at.x - pos.x, at.z - pos.z).length()
		if gap <= best and horse.rider == 0 and not stats(horse.kind).is_empty() \
				and absf(at.y - pos.y) < Rules.MELEE_HEIGHT:
			best = gap
			found = horse
	return found



# --- Serveur (sim : MatchSim) ------------------------------------------------

## La monture que ce combattant peut prendre ici, ou null.
static func available(sim: RefCounted, f: Fighter) -> Fighter:
	if f.mount != null or not _rideable(sim, f.pos):
		return null
	return nearest(f.pos, sim.population.near(f.pos, REACH))


## Se met en selle, ou descend.
static func toggle(sim: RefCounted, f: Fighter) -> void:
	if f.mount != null:
		dismount(sim, f)
		return
	var horse := available(sim, f)
	if horse == null or f.busy():
		return
	f.mount = horse
	f.lift = stats(horse.kind).saddle
	f.girth = horse.girth
	f.heal_left = 0.0
	f.draw = -1.0
	f.roll_wait = 0.0
	horse.rider = f.id
	horse.foe = 0
	horse.pos = f.pos
	sim.population.moved(horse)


static func dismount(sim: RefCounted, f: Fighter, thrown := false) -> void:
	var horse := f.mount
	f.mount = null
	f.lift = 0.0
	f.girth = 0.0
	horse.rider = 0
	horse.speed = 0.0
	horse.settle(sim.time)
	if horse.alive:
		if horse.pos.distance_to(f.pos) < Rules.MIN_SEPARATION + horse.girth:
			sim._push(horse, Vector2.RIGHT.rotated(-horse.heading) * STEP_ASIDE)
		sim.population.moved(horse)
	if thrown and f.alive:
		sim._stagger(f, FALL_STAGGER)


## En selle, on ne roule pas, on ne garde pas, on ne tire pas, on ne se soigne pas et on ne
## ramasse rien.
static func restrain(f: Fighter) -> void:
	var i := f.intent
	i.roll = false
	i.heal = false
	i.block = false
	i.pickup = -1
	i.open = -1
	i.trade = -1
	if Rules.WEAPONS[f.weapon()].speed > 0.0:
		i.attack = false


## La monture rejoint son cavalier. Elle refuse l'eau profonde, les maisons et les hauteurs
## (escaliers, remparts) : il continue alors à pied.
static func carry(sim: RefCounted, f: Fighter) -> void:
	var horse := f.mount
	if not _rideable(sim, f.pos):
		dismount(sim, f)
		return
	var step := Vector2(f.pos.x - horse.pos.x, f.pos.z - horse.pos.z)
	if step.length_squared() > 0.0001:
		horse.heading = atan2(-step.x, -step.y)
	horse.pos = f.pos
	horse.speed = f.speed
	sim.population.moved(horse)


static func _rideable(sim: RefCounted, pos: Vector3) -> bool:
	return sim.data.height_at(pos.x, pos.z) >= sim.SWIM_Y and sim.ground.homes.at(pos.x, pos.z).is_empty() \
			and not sim.ground.decks.raised(pos) \
			and not (ThroneHall.inside(pos.x, pos.z) or ThroneHall.in_doorway(pos.x, pos.z))


## Facteur des dégâts de mêlée d'un combattant.
static func charge(f: Fighter) -> float:
	return CHARGE if f.mount != null and f.speed >= CHARGE_SPEED else 1.0


## Qui, du cavalier ou de sa monture, reçoit un coup à cette hauteur au-dessus du sol.
static func part(sim: RefCounted, target: Fighter, height: float) -> Fighter:
	var rider := target if target.mount != null else null
	if target.rider != 0:
		rider = sim.being(target.rider)
	if rider == null:
		return target
	return rider if height >= RIDER_HEIGHT else rider.mount


## Hauteur de ce que les flèches peuvent toucher, cavalier compris.
static func top(sim: RefCounted, target: Fighter) -> float:
	if target.rider == 0:
		return target.lift + target.height()
	var rider: Fighter = sim.being(target.rider)
	return rider.lift + rider.height()
