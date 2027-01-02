extends RefCounted
## Monter à cheval : réglages communs, puis tout ce que la partie fait d'un cavalier.
## Les qualités de chaque monture sont dans `ride`, src/creatures/creature_catalog.gd.
##
## Une charrette a aussi une place de passager (« seats » de sa ligne « drive ») : un coéquipier
## du conducteur y monte (Fighter.aboard, Fighter.mate), ne marche plus et se laisse porter.
##
## La monture reste une créature : elle a sa vie et sa place dans la population. Montée,
## elle ne décide plus rien et suit son cavalier (Fighter.mount, Fighter.rider).

const ThroneHall := preload("res://src/world/throne_hall.gd")
const Rules := preload("res://src/game/rules.gd")
const Fighter := preload("res://src/game/fighter.gd")
const ConvoyData := preload("res://src/creatures/convoy_catalog.gd")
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


## Conduite : une monture ne va que droit devant ou à reculons, et tourne peu à peu. Une ligne « ride » ou « drive »
## peut changer « turn » (rad/s : au pas, au galop), « back » (m/s à reculons).
const TURN := Vector2(2.8, 1.5)
const BACK_SPEED := 1.8
const BACK_ANGLE := 1.9       ## rad : demandée plus en arrière que cela, avec la touche reculer, elle recule
const SHARP_PACE := 0.25      ## part de l'allure gardée tant qu'elle doit encore beaucoup tourner


## Un pas de conduite (chez le joueur). velocity, wish : vitesse à plat et direction voulue (ZERO : arrêt) ;
## pace : allure voulue en m/s ; back : la touche reculer est tenue. Rend {heading, velocity, speed}
## (speed < 0 : à reculons).
static func steer(ride: Dictionary, heading: float, velocity: Vector2, wish: Vector2, pace: float,
		back: bool, delta: float) -> Dictionary:
	var ahead := Vector2(-sin(heading), -cos(heading))
	var speed := velocity.dot(ahead)
	var target := 0.0
	if wish != Vector2.ZERO:
		var want := atan2(-wish.x, -wish.y)
		var reverse := back and absf(angle_difference(heading, want)) > BACK_ANGLE
		if reverse:
			want += PI # la croupe vers où l'on va
			target = -minf(float(ride.get("back", BACK_SPEED)), pace)
		var turn: Vector2 = ride.get("turn", TURN)
		var fast := clampf((absf(speed) - float(ride.walk)) / maxf(float(ride.run) - float(ride.walk), 0.1), 0.0, 1.0)
		heading = rotate_toward(heading, heading + angle_difference(heading, want), lerpf(turn.x, turn.y, fast) * delta)
		if not reverse:
			target = pace * maxf(cos(angle_difference(heading, want)), SHARP_PACE)
	speed = move_toward(speed, target, float(ride.grip) * delta)
	ahead = Vector2(-sin(heading), -cos(heading))
	return {"heading": heading, "velocity": ahead * speed, "speed": speed}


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
	var horse := nearest(f.pos, sim.population.near(f.pos, REACH), f.human)
	# On ne prend pas les rênes avec le passager d'une autre équipe à bord.
	if horse != null and horse.mate != 0 and not Fighter.allied(f, sim.being(horse.mate)):
		return null
	return horse


# --- Passager ----------------------------------------------------------------

## Où est assis le passager d'une charrette. Sa place (« pos ») est celle de son conducteur ;
## sans conducteur, le milieu de la caisse.
static func seat_place(cart: Fighter) -> Vector3:
	var back := ConvoyData.PASSENGER_BACK - (0.0 if cart.rider != 0 else ConvoyData.DRIVER_AHEAD)
	return cart.pos + Vector3(0, 0, back).rotated(Vector3.UP, cart.heading)


## Sa place côté serveur : si un mur ou une porte close la sépare de la charrette (un conducteur dos à
## une maison), le passager reste à la place de celle-ci, et ne passe donc jamais à travers.
static func seat(sim: RefCounted, cart: Fighter) -> Vector3:
	var at := seat_place(cart)
	return at if _open(sim, cart.pos, at) else cart.pos


## Peut-on passer d'un point à l'autre (ni mur, ni porte close, ni enceinte fermée) ?
static func _open(sim: RefCounted, from: Vector3, to: Vector3) -> bool:
	if sim.gate_time < 0.0 and sim._in_castle(from) != sim._in_castle(to):
		return false
	return not sim._through_wall(from, to)


## La charrette où ce combattant peut s'asseoir derrière un coéquipier, ou null.
static func ride_along(sim: RefCounted, f: Fighter) -> Fighter:
	if f.mount != null or f.aboard != null or not _rideable(sim, f.pos):
		return null
	for cart: Fighter in sim.population.near(f.pos, REACH + ConvoyData.PASSENGER_BACK):
		if int(stats(cart.kind).get("seats", 0)) < 1 or not cart.alive or cart.rider == 0 or cart.mate != 0 \
				or not Fighter.allied(f, sim.being(cart.rider)):
			continue
		var at := seat(sim, cart)
		if Vector2(at.x - f.pos.x, at.z - f.pos.z).length() <= REACH \
				and absf(at.y - f.pos.y) < Rules.MELEE_HEIGHT and _open(sim, f.pos, at):
			return cart
	return null


static func board(sim: RefCounted, f: Fighter, cart: Fighter) -> void:
	f.aboard = cart
	cart.mate = f.id
	f.lift = stats(cart.kind).saddle
	f.heal_left = 0.0
	f.draw = -1.0
	f.roll_wait = 0.0
	f.roll_left = 0.0
	f.leap_left = 0.0
	carry_passenger(sim, f)


## Descend de la charrette, à côté d'elle. « teleport » : faux pour un mort, qui reste là.
static func leave(sim: RefCounted, f: Fighter, teleport := true) -> void:
	var cart := f.aboard
	f.aboard = null
	f.lift = 0.0
	cart.mate = 0
	if not teleport:
		return
	var at := Vector2(cart.pos.x, cart.pos.z) # faute de place à côté : là où est la charrette
	for side: float in [1.0, -1.0]:
		var beside := Vector2(cart.pos.x, cart.pos.z) + Vector2.RIGHT.rotated(-cart.heading) * STEP_ASIDE * side
		if sim.ground.is_free(beside.x, beside.y) \
				and _open(sim, cart.pos, Vector3(beside.x, cart.pos.y, beside.y)):
			at = beside
			break
	f.pos = Vector3(at.x, sim.ground.ground_y(at.x, at.y, f.pos.y), at.y)
	if f.human: # sa position vient de lui : le serveur la lui impose ici
		sim._stand(f, f.pos)
		sim.refused.append(f.id)


static func carry_passenger(sim: RefCounted, f: Fighter) -> void:
	f.pos = seat(sim, f.aboard)
	f.speed = f.aboard.speed


## Se met en selle, ou descend.
static func toggle(sim: RefCounted, f: Fighter) -> void:
	if f.aboard != null:
		leave(sim, f)
		return
	if f.mount != null:
		dismount(sim, f)
		return
	var horse := available(sim, f)
	if horse == null:
		var cart := ride_along(sim, f)
		if cart != null and not f.busy():
			board(sim, f, cart)
		return
	if f.busy():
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
		# Un joueur recule sans que sa monture se retourne : un petit pas vers l'arrière, à petite allure.
		if f.human and f.speed <= float(stats(horse.kind).get("back", BACK_SPEED)) + 0.3 \
				and step.dot(Vector2(-sin(horse.heading), -cos(horse.heading))) < 0.0:
			step = -step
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
