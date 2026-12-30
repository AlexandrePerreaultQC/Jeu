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
## Au-dessus de la selle, à partir de la taille. Un coup droit porté à pied (Rules.SHOT_HEIGHT)
## y arrive, même sur la plus haute monture.
const UNSEAT_HEIGHT := 0.65
const FALL_STAGGER := 0.8     ## vacillement quand la monture est tuée sous soi
const LEGS := Vector2(1.0, 0.45) ## pose en selle : cuisses en avant et écartées (radians)
const STEP_ASIDE := 1.3       ## écart de la monture quand on descend
## Tir en selle : au galop, visé ou non, le trait s'écarte d'au plus ces degrés de plus.
const GALLOP_SPREAD := 2.5
const GALLOP_SPEED := CHARGE_SPEED ## vitesse (m/s) à partir de laquelle on galope
const HIP := Vector2(0.14, 0.82)   ## hanche d'un corps affiché : écart et hauteur


## m : hauteur d'un saut en selle. Doit rester sous la marge que le serveur accorde à un
## saut (MatchSim.CLAIM_AIR) : il n'a rien à savoir de plus. Une ligne « ride » ou « drive »
## peut la changer (« hop » ; 0 : ne saute pas).
const HOP := 1.6


static func hop_height(ride: Dictionary) -> float:
	return float(ride.get("hop", HOP)) if not ride.is_empty() else 0.0


## Qualités d'une monture, {} si cette créature ne se monte pas (ou à pied, "").
static func stats(kind: String) -> Dictionary:
	if kind == "":
		return {}
	var entry: Dictionary = Catalog.KINDS[kind]
	return entry.get("ride", entry.get("drive", {}))


## Vitesse en selle (serveur, bots et joueur).
static func speed(ride: Dictionary, run: bool, staggered: bool) -> float:
	if staggered:
		return Rules.STAGGER_SPEED
	return ride.run if run else ride.walk


## La monture libre la plus proche, ou null.
static func nearest(pos: Vector3, horses: Array, human := true) -> Fighter:
	var found: Fighter = null
	var best := REACH
	for horse: Fighter in horses:
		var at: Vector3 = horse.pos
		var gap := Vector2(at.x - pos.x, at.z - pos.z).length()
		if gap <= best and horse.rider == 0 and not stats(horse.kind).is_empty() \
				and horse.get("locked") != true and (human or not Catalog.KINDS[horse.kind].has("drive")) \
				and absf(at.y - pos.y) < Rules.MELEE_HEIGHT:
			best = gap
			found = horse
	return found



# --- Serveur (sim : MatchSim) ------------------------------------------------

## La monture que ce combattant peut prendre ici, ou null.
static func available(sim: RefCounted, f: Fighter) -> Fighter:
	if f.mount != null or not _rideable(sim, f.pos):
		return null
	return nearest(f.pos, sim.population.near(f.pos, REACH), f.human)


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


## En selle, on ne roule pas, on ne garde pas, on ne se soigne pas et on ne ramasse rien.
## Avec un arc ou une arbalète, on tire, et le bouton de garde sert à viser.
static func restrain(f: Fighter) -> void:
	var i := f.intent
	i.roll = false
	i.heal = false
	i.pickup = -1
	i.open = -1
	i.trade = -1
	if not Rules.can_aim(f.weapon()):
		i.block = false


## Écart (degrés) qu'ajoute le galop à un tir. La demande de course compte aussi : la
## position d'un humain arrive par paquets, sa vitesse d'un tic peut être nulle.
static func shot_spread(f: Fighter) -> float:
	var galloping := f.mount != null and (f.speed >= GALLOP_SPEED
			or (f.intent.run and f.intent.move_dir != Vector3.ZERO))
	return GALLOP_SPREAD if galloping else 0.0


## Jambe « index » (0 : gauche) d'un corps affiché. En selle, à califourchon et tournée
## comme la monture (« twist », radians), même quand le buste vise de côté ou en arrière.
static func pose_leg(leg: Node3D, index: int, mounted: bool, twist := 0.0) -> void:
	var side := -1.0 if index == 0 else 1.0
	leg.position = Basis(Vector3.UP, twist) * Vector3(side * HIP.x, HIP.y, 0.0)
	leg.rotation = Vector3(LEGS.x, twist, side * LEGS.y) if mounted else Vector3.ZERO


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


## Un coup à cette hauteur (au-dessus du sol, comme « part ») fait-il tomber de cheval ?
## La charrette n'est pas un cheval : son conducteur y reste.
static func unseats(target: Fighter, height: float) -> bool:
	return target.mount != null and Catalog.KINDS[target.mount.kind].has("ride") \
			and height - target.lift >= UNSEAT_HEIGHT


## Hauteur de ce que les flèches peuvent toucher, cavalier compris.
static func top(sim: RefCounted, target: Fighter) -> float:
	if target.rider == 0:
		return target.lift + target.height()
	var rider: Fighter = sim.being(target.rider)
	return rider.lift + rider.height()
