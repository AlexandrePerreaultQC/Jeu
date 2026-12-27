extends RefCounted
## Le déroulement des leçons, côté serveur : mise en place, conditions jugées sur les
## événements et l'état de la partie, réussite, passage à la suivante. Les leçons sont
## dans lessons.gd. Une condition nouvelle : un cas de plus dans _measure().

const Language := preload("res://src/text/language.gd")
const Lessons := preload("res://src/training/lessons.gd")
const Rules := preload("res://src/game/rules.gd")
const Powers := preload("res://src/powers/powers.gd")
const Fighter := preload("res://src/game/fighter.gd")
const Riding := preload("res://src/game/riding.gd")
const Creature := preload("res://src/creatures/creature.gd")
const Arena := preload("res://src/training/arena.gd")

const ME := 1
const DUMMY := 2
const CLEAR := 70.0       ## rien d'autre ne traîne dans ce rayon autour du terrain

var list: Array[Dictionary] = Lessons.of(Lessons.FULL) ## les leçons du parcours
var index := 0
var finished := false
var successes := 0        ## réussites depuis le début (l'écran s'en sert)
var note := ""            ## remarque sur la leçon en cours (« Vu ! », chute…)
var fix := false          ## le joueur a été déplacé : le client doit le savoir
var next_swing := 0.0     ## prochain coup de l'adversaire (dummy_director.gd)
var station := Vector3.ZERO

var _progress: Array[float] = []
var _done_at := -1.0
var _actors := {}         ## « horse », « merchant », « villager » -> Creature
var _loot := 0
var _marks := {}          ## « point », « cover », « loot » -> Vector3
var _chest: Dictionary = {}
var _slot := 0
var _hp := 100.0
var _fled := false        ## « escape » : on est devenu recherché


func setup(sim: RefCounted) -> void:
	station = _ground(sim, Lessons.STATION)
	_chest = sim.chests.list[sim.arena.chest] if not sim.chests.list.is_empty() else {}
	_go_to_station(sim)
	begin(sim, 0)


func lesson() -> Dictionary:
	return list[index]


func succeeded() -> bool:
	return _done_at >= 0.0


func skip(sim: RefCounted) -> void:
	if finished:
		return
	if index + 1 < list.size():
		begin(sim, index + 1)
	else:
		_clear(sim)
		finished = true


func previous(sim: RefCounted) -> void:
	begin(sim, index if finished else maxi(index - 1, 0))


func restart(sim: RefCounted) -> void:
	begin(sim, index)
	_go_to_station(sim)


func begin(sim: RefCounted, number: int) -> void:
	_clear(sim)
	index = clampi(number, 0, list.size() - 1)
	finished = false
	note = ""
	_done_at = -1.0
	var data := lesson()
	var f: Fighter = sim.fighters[ME - 1]
	_progress.clear()
	_progress.resize(data.goals.size())
	_progress.fill(0.0)
	_equip(f, data.get("gear", {}))
	var centre: Vector2 = sim.arena.centre
	if Vector2(f.pos.x, f.pos.z).distance_to(centre) > Lessons.FAR:
		_go_to_station(sim)
	_slot = f.active_slot
	_hp = f.hp
	_fled = false
	next_swing = sim.time + Lessons.SPAR_FIRST
	if data.has("point"):
		_marks.point = _clear_spot(sim, data.point)
	if data.has("dummy"):
		_place_dummy(sim, data.dummy)
	if data.has("horse"):
		_actors.horse = _spawn(sim, data.horse.kind, data.horse.at)
	if data.has("merchant"):
		_actors.merchant = _spawn(sim, "pedlar", data.merchant.at)
		_actors.merchant.deals.assign(data.merchant.deals.duplicate(true))
	if data.has("villager"):
		var spec: Dictionary = data.villager
		var c: Creature = _spawn(sim, spec.kind, spec.at)
		c.pace = spec.get("pace", c.pace)
		c.strength = spec.get("strength", c.strength)
		var to := station - c.pos
		if spec.get("watch", "player") == "away":
			to = -to
		c.heading = atan2(-to.x, -to.z)
		_actors.villager = c
	if data.has("loot"):
		var at := _clear_spot(sim, data.loot.at, true)
		var thing: Array = data.loot.item
		_loot = sim.add_loot(thing[0], thing[1], thing[2], at, sim.arena.village)
		_marks.loot = at
	if data.has("chest") and not _chest.is_empty():
		_chest.open = false
		_chest.village = -1 # le coffre d'exercice n'est à personne
		_chest.items = data.chest.duplicate(true)
	if data.get("cover", false):
		_marks.cover = _find_cover(sim)


## Un tic de partie vient de passer.
func step(sim: RefCounted) -> void:
	if finished:
		return
	var f: Fighter = sim.fighters[ME - 1]
	_hold(sim, f)
	if _done_at >= 0.0:
		if sim.time - _done_at >= Lessons.HOLD - 0.001:
			skip(sim)
		return
	var goals: Array = lesson().goals
	var done := not goals.is_empty() # une carte attend la touche « suivante »
	for k in goals.size():
		var check: String = goals[k][0]
		var need := float(goals[k][1])
		_progress[k] = minf(_measure(sim, f, check, _progress[k]), need)
		done = done and _progress[k] >= need - 0.001
	_slot = f.active_slot
	_hp = f.hp
	if done:
		_done_at = sim.time
		successes += 1
		note = ""
		if _fled:
			_forgive(sim, f)
		return
	_retry_if_stuck(sim, f)


## La condition « check » après ce tic, sachant qu'elle valait « so_far ».
func _measure(sim: RefCounted, f: Fighter, check: String, so_far: float) -> float:
	match check:
		"reach":
			var at: Vector3 = _marks.point
			return 1.0 if so_far >= 1.0 or Vector2(f.pos.x - at.x, f.pos.z - at.z).length() \
					<= Lessons.REACHED else 0.0
		"run":
			return so_far + (Rules.TICK if f.running else 0.0)
		"hit":
			return so_far + _count(sim, "hurt", DUMMY, {"by": ME})
		"shot": # seule une flèche compte : pas un coup de poing de près
			return so_far + (_count(sim, "arrow_end", 0, {"by": ME, "hit": true})
					if Rules.can_aim(f.weapon()) else 0)
		"block":
			return so_far + _count(sim, "blocked", ME, {"parry": false, "broken": false})
		"parry":
			return so_far + _count(sim, "blocked", ME, {"parry": true})
		"roll":
			return so_far + _count(sim, "roll", ME)
		"cast":
			return so_far + _count(sim, "fireball", ME)
		"swap":
			return so_far + (1.0 if f.active_slot != _slot else 0.0)
		"heal":
			return so_far + (1.0 if f.hp > _hp + 1.0 else 0.0)
		"open":
			return so_far + _count(sim, "opened", ME)
		"gallop":
			return so_far + (Rules.TICK if f.mount != null and f.speed >= Lessons.GALLOP_SPEED else 0.0)
		"trade":
			return so_far + _count(sim, "traded", ME)
		"hide":
			return so_far + Rules.TICK if f.crouched and sim.is_hidden(f) else 0.0
		"steal":
			return so_far + (1.0 if not f.wanted and _count(sim, "picked", ME, {"loot": _loot}) > 0 else 0.0)
		"escape":
			_fled = _fled or f.wanted
			if not _fled:
				return 0.0
			var guard: Fighter = _actors.get("villager")
			var away: bool = guard == null or f.pos.distance_to(guard.pos) >= Lessons.ESCAPE_GAP \
					or (sim.is_hidden(f) and guard.foe != f.id)
			if not f.wanted: # les gardes ont oublié : c'est semé aussi
				return INF
			return so_far + Rules.TICK if away else 0.0
	push_error("Condition de leçon inconnue : " + check)
	return so_far


## Nombre d'événements de ce tic : ce type, ce numéro (0 : n'importe), ces valeurs.
static func _count(sim: RefCounted, type: String, id: int, match_values := {}) -> int:
	var total := 0
	for e: Dictionary in sim.events:
		if e.t == type and (id == 0 or e.get("id", 0) == id) \
				and match_values.keys().all(func(k: String) -> bool: return e.get(k) == match_values[k]):
			total += 1
	return total


## Ce qui doit rester en place à chaque tic.
func _hold(sim: RefCounted, f: Fighter) -> void:
	var data := lesson()
	if int(data.get("gear", {}).get("arrows", 0)) > 0:
		f.arrows = Lessons.RELOAD
	var dummy: Fighter = sim.fighters[DUMMY - 1]
	if dummy.alive:
		dummy.hp = Rules.MAX_HP
		var to := f.pos - dummy.pos
		dummy.heading = atan2(-to.x, -to.z)
	# Personne ne s'en va tout seul ; le milicien poursuit quand même un voleur.
	for key: String in _actors:
		var c: RefCounted = _actors[key]
		if c.alive and c.rider == 0 and c.foe == 0 and not (f.wanted and c.stats.temper == "guard"):
			c.path = PackedVector2Array()
			c.rest_until = sim.time + Lessons.HOLD_STILL


## La leçon ne peut plus se finir (recherché, personnage mort ou enfui, objet perdu) :
## elle se remet en place, avec un mot.
func _retry_if_stuck(sim: RefCounted, f: Fighter) -> void:
	var data := lesson()
	var why := ""
	if data.has("loot") and not sim.loot.has(_loot) and not _fled:
		why = "On recommence."
	for key: String in _actors:
		var c: Creature = _actors[key]
		if not c.alive:
			why = "On recommence."
		elif not c.deals.is_empty() and sim.time < c.fear_until:
			why = "Le marchand a pris peur : on recommence."
	for thing: Array in data.get("needs", []):
		if not _has(f, thing):
			why = "Il vous manquait de quoi faire la leçon : revoilà le nécessaire."
	if f.wanted and not data.get("wanted_ok", false): # en dernier : c'est la cause du reste
		why = data.get("caught", "Vous voilà recherché : on recommence.")
	if why != "":
		begin(sim, index)
		note = why


## Le joueur a-t-il encore cela ? [sorte, objet, quantité], comme le butin.
static func _has(f: Fighter, thing: Array) -> bool:
	match thing[0]:
		"weapon":
			return thing[1] in f.weapons
		"shield":
			return f.shield >= int(thing[2])
		"arrows":
			return f.arrows >= int(thing[2])
	return int(f.supplies.get(thing[0], 0)) >= int(thing[2])


## Le joueur est tombé : il se relève au départ et la leçon reprend, sans perdre les buts
## déjà atteints. Rien ne reprend si tout est fini ou si la leçon vient d'être réussie.
func fallen(sim: RefCounted) -> void:
	if finished:
		return
	if succeeded():
		_go_to_station(sim)
		return
	var kept := _progress.duplicate()
	begin(sim, index)
	var goals: Array = lesson().goals
	for k in goals.size():
		if kept[k] >= float(goals[k][1]) - 0.001:
			_progress[k] = kept[k]
	_go_to_station(sim)
	note = "Vous êtes tombé : relevez-vous, on recommence."


## Ce que montre l'écran.
func state(sim: RefCounted) -> Dictionary:
	if finished:
		return {"finished": true, "index": index, "count": list.size(), "done": false,
				"successes": successes, "mark": null}
	var data := lesson()
	var goals: Array = []
	for k in data.goals.size():
		goals.append([Language.t(data.goals[k][2]), _progress[k], data.goals[k][1]])
	var line := Language.t(note)
	var guard: Fighter = _actors.get("villager")
	if _fled and guard != null and _done_at < 0.0:
		line = Language.t("Recherché ! Garde à %d m (au moins %d).") % [
				roundi(sim.fighters[ME - 1].pos.distance_to(guard.pos)), roundi(Lessons.ESCAPE_GAP)]
	return {"finished": false, "index": index, "count": list.size(), "key": data.key,
			"title": Language.t(data.title), "text": Language.t(data.text),
			"keys": Language.t(data.keys), "goals": goals,
			"done": _done_at >= 0.0, "successes": successes, "note": line, "mark": _mark(sim)}


## Position que désigne le repère, ou null.
func _mark(sim: RefCounted) -> Variant:
	if _done_at >= 0.0:
		return null
	var kind: String = lesson().get("mark", "")
	match kind:
		"dummy":
			return sim.fighters[DUMMY - 1].pos
		"horse":
			return null if sim.fighters[ME - 1].mount != null else _actors.horse.pos
		"merchant":
			return _actors.merchant.pos
		"chest":
			return null if _chest.is_empty() else _chest.pos
		"loot":
			return _marks.loot if sim.loot.has(_loot) else null
	return _marks.get(kind)


# --- Mise en place -----------------------------------------------------------

## Retire les personnages et les objets de la leçon précédente, et remet le joueur au calme.
func _clear(sim: RefCounted) -> void:
	var f: Fighter = sim.fighters[ME - 1]
	if f.mount != null:
		Riding.dismount(sim, f)
	var centre: Vector2 = sim.arena.centre
	var middle := Vector3(centre.x, 0.0, centre.y)
	for c: RefCounted in sim.population.near(middle, CLEAR):
		sim.population.remove(c)
	for item: Dictionary in sim.loot_near(middle, CLEAR):
		sim.remove_loot(item.id)
	var dummy: Fighter = sim.fighters[DUMMY - 1]
	dummy.alive = false
	sim.alive_count = 1
	_actors.clear()
	_marks.clear()
	_loot = 0
	f.wanted = false
	f.wanted_until = INF


func _equip(f: Fighter, gear: Dictionary) -> void:
	var all := Lessons.GEAR.merged(gear, true)
	f.weapons.assign(all.weapons)
	f.active_slot = 0
	f.shield = all.shield
	f.armor = all.armor
	f.boots = int(all.get("boots", 0))
	f.arrows = all.arrows
	f.supplies = all.supplies.duplicate()
	Powers.clear(f)
	f.power = all.get("power", "")
	f.hp = all.hp
	_reset(f)


## Plus aucun geste en cours, plein de souffle.
func _reset(f: Fighter) -> void:
	f.stamina = Rules.MAX_STAMINA
	f.winded = false
	f.cooldown = 0.0
	f.stowed_cooldown = 0.0
	f.draw = -1.0
	f.swing = ""
	f.windup_left = 0.0
	f.recover_left = 0.0
	f.stagger_left = 0.0
	f.roll_left = 0.0
	f.roll_wait = 0.0
	f.guard = false
	f.guard_lock = 0
	f.heal_left = 0.0
	f.intent.slot = -1
	f.intent.heal = false


func _place_dummy(sim: RefCounted, spec: Dictionary) -> void:
	var dummy: Fighter = sim.fighters[DUMMY - 1]
	_reset(dummy)
	dummy.alive = true
	dummy.hp = Rules.MAX_HP
	dummy.pos = _clear_spot(sim, spec.at)
	dummy.weapons.assign([spec.get("weapon", ""), ""])
	dummy.shield = spec.get("shield", 0)
	dummy.strength = Lessons.SPAR_STRENGTH
	dummy.intent = Fighter.Intent.new()
	sim.alive_count = 2


func _spawn(sim: RefCounted, kind: String, at: Vector2) -> RefCounted:
	var p := _clear_spot(sim, at)
	var c: RefCounted = sim.population.add(sim, kind, Vector2(p.x, p.z), sim.arena.village,
			sim.arena.village)
	c.span_ticks = 1
	c.rest_until = sim.time + Lessons.HOLD_STILL # sinon il part se promener avant d'être retenu (_hold)
	return c


func _go_to_station(sim: RefCounted) -> void:
	var f: Fighter = sim.fighters[ME - 1]
	f.pos = station
	f.intent.has_claim = false
	fix = true


## Point libre au plus près d'une position du terrain (droite, devant). « open » : loin de
## toute cachette, pour qu'un vol à cet endroit puisse être vu.
func _clear_spot(sim: RefCounted, offset: Vector2, open := false) -> Vector3:
	var wanted := _ground(sim, offset)
	for ring in 16:
		for k in 16:
			var q := Vector2(wanted.x, wanted.z) + Vector2.from_angle(k * TAU / 16.0) * ring * 0.5
			if sim.ground.is_free(q.x, q.y) and not (open and _covered(sim, q)):
				return Vector3(q.x, sim.ground.ground_y(q.x, q.y), q.y)
	return wanted


## Une cachette à deux pas de ce point ?
func _covered(sim: RefCounted, at: Vector2) -> bool:
	for k in 9:
		var p := at if k == 8 else at + Vector2.from_angle(k * TAU / 8.0) * Lessons.OPEN_GAP
		if sim.ground.in_cover(Vector3(p.x, sim.ground.ground_y(p.x, p.y), p.y), true):
			return true
	return false


func _ground(sim: RefCounted, offset: Vector2) -> Vector3:
	var forward: Vector2 = sim.arena.forward
	var right := Vector2(-forward.y, forward.x)
	# Sur un terrain de repli, plus petit, tout se resserre.
	var scale: float = sim.arena.radius / Arena.RADII[0]
	var p: Vector2 = sim.arena.centre + (right * offset.x + forward * offset.y) * scale
	return Vector3(p.x, sim.ground.ground_y(p.x, p.y), p.y)


## Le buisson (à défaut, les hautes herbes) le plus proche du terrain.
func _find_cover(sim: RefCounted) -> Vector3:
	var centre: Vector2 = sim.arena.centre
	for sort: Array in [sim.data.bushes, sim.data.grass]:
		var best := INF
		var found := Vector3.ZERO
		for patch: Dictionary in sort:
			var p: Vector3 = patch.pos
			var gap := centre.distance_to(Vector2(p.x, p.z))
			if gap < best and sim.ground.is_free(p.x, p.z) and sim.ground.in_cover(p, true):
				best = gap
				found = p
		if best < Lessons.FAR:
			return found
	return station


func _forgive(sim: RefCounted, f: Fighter) -> void:
	_fled = false
	var guard: RefCounted = _actors.get("villager")
	if guard != null:
		guard.foe = 0
	if f.wanted:
		f.wanted = false
		f.wanted_until = INF
		sim.events.append({"t": "forgiven", "id": f.id})
