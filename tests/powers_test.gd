extends SceneTree
## Autels de brume et pouvoirs (docs/pouvoirs.md).
## godot --headless --path . -s tests/powers_test.gd

const IslandData := preload("res://src/world/island_data.gd")
const IslandGenerator := preload("res://src/world/island_generator.gd")
const Style := preload("res://src/world/ground_style.gd")
const GroundDetails := preload("res://src/view/ground_details.gd")
const AltarView := preload("res://src/view/powers/altar_view.gd")
const Rules := preload("res://src/game/rules.gd")
const Fighter := preload("res://src/game/fighter.gd")
const MatchSim := preload("res://src/game/match_sim.gd")
const PowerRules := preload("res://src/powers/power_rules.gd")
const Powers := preload("res://src/powers/powers.gd")
const AltarPlan := preload("res://src/world/altar_plan.gd")
const ErrorCounter := preload("res://tests/error_counter.gd")

const LINE_Z := 35.0 ## bande dégagée de la cour, entre le donjon et le mur
const WALL_HEIGHT := 11.0 ## rempart du château (island_generator.gd)

var _errors := ErrorCounter.new()
var _data: IslandData
var _checks := 0
var _failures := 0
var _started := false
var _events: Array[Dictionary] = []


func _process(_delta: float) -> bool:
	if _started:
		quit(1) # _run s'est interrompu : erreur de script
		return true
	_started = true
	_run()
	return false


func _run() -> void:
	OS.add_logger(_errors)
	_data = IslandGenerator.generate(1)
	_test_altars()
	_test_channel()
	_test_dash()
	_test_sprint()
	_test_jump()
	_test_fire()
	_check(_errors.count == 0, "%d erreur(s) de script ou du moteur" % _errors.count)
	print("RÉSUMÉ powers_test : %d vérifications, %d échec(s)" % [_checks, _failures])
	quit(1 if _failures > 0 else 0)


func _check(ok: bool, message: String) -> void:
	_checks += 1
	if not ok:
		_failures += 1
		print("ÉCHEC : %s" % message)


## Partie sans butin, après la trêve. Les 4 premiers combattants sont humains.
func _arena() -> MatchSim:
	var sim := MatchSim.new()
	sim.setup(_data, 7, 4)
	for id in sim.loot.keys():
		sim.remove_loot(id)
	for f in sim.fighters:
		f.alive = f.id <= 8
		_put(sim, f, -40.0 + f.id * 6.0, -40.0 if f.id > 4 else -30.0)
	sim.alive_count = 8
	sim.tick = 400
	sim.time = 400 * Rules.TICK
	_events.clear()
	return sim


func _put(sim: MatchSim, f: Fighter, x: float, z: float) -> void:
	f.pos = Vector3(x, sim.ground.ground_y(x, z), z)


func _step(sim: MatchSim, seconds: float) -> void:
	for k in roundi(seconds / Rules.TICK):
		sim.step()
		_events.append_array(sim.events.duplicate(true))


func _count(type: String, id: int) -> int:
	return _events.filter(func(e: Dictionary) -> bool: return e.t == type and e.id == id).size()


func _use(f: Fighter, dir := Vector3.RIGHT) -> void:
	f.intent.power = true
	f.intent.power_dir = dir


## « by » donne un coup d'épée à « target », à un mètre de lui.
func _strike(sim: MatchSim, by: Fighter, target: Fighter) -> void:
	by.weapons = ["sword", ""]
	by.cooldown = 0.0
	_put(sim, by, target.pos.x + 1.2, target.pos.z)
	by.intent.aim = Vector3.LEFT
	by.intent.attack = true
	_step(sim, Rules.TICK)
	by.intent.attack = false
	_step(sim, 0.5)


func _test_altars() -> void:
	var altars := AltarPlan.make(_data)
	_check(altars == AltarPlan.make(_data), "autels : deux calculs différents")
	var sim := _arena()
	var reach := {}
	for altar in altars:
		reach[altar.power] = maxf(reach.get(altar.power, 0.0), Vector2(altar.pos.x, altar.pos.z).length())
		_check(sim.ground.is_free(altar.pos.x, altar.pos.z, altar.pos.y), "autel dans un obstacle : %s" % altar)
	for key: String in PowerRules.POWERS:
		_check(altars.filter(func(a: Dictionary) -> bool: return a.power == key).size()
				== PowerRules.POWERS[key].altars, "autels manquants : %s" % key)
	_check(reach.fire < reach.dash and reach.fire < reach.sprint,
			"la boule de feu doit être plus près du château : %s" % reach)
	_test_clearings(altars.size())


## L'herbe laisse la place aux dalles de chaque autel, et pousse autour.
func _test_clearings(altars: int) -> void:
	var details := GroundDetails.new()
	details.setup(_data, func(_i: int) -> Color: return Color(1, 1, 1, Style.KIND_GRASS), true, ShaderMaterial.new())
	details.bare = AltarView.clearings(_data)
	_check(details.bare.size() == altars, "ronds nus : %d pour %d autels" % [details.bare.size(), altars])
	var tufts := 0
	var closest := INF
	for spot in details.bare:
		var heart := Vector2(spot.x, spot.y)
		details._compute(Vector2i((heart / Style.DETAIL_CHUNK).floor()))
		var lawn: PackedFloat32Array = details._made.lawn
		for k in range(0, lawn.size(), GroundDetails.FLOATS): # la place d'une touffe : colonne 4 du placement
			var p := Vector2(details._made.origin.x + lawn[k + 3], details._made.origin.z + lawn[k + 11])
			closest = minf(closest, p.distance_to(heart) / spot.z)
			tufts += 1
	_check(tufts > 1000 and closest > 0.85, "herbe dans un autel : à %.2f rayon, %d touffes" % [closest, tufts])
	details.free()
	var before: Dictionary = _data.settings
	_data.settings = before.merged({"powers": 0}, true)
	_check(AltarView.standing(_data).is_empty() and AltarView.clearings(_data).is_empty(), "autels d'une partie sans pouvoirs")
	_data.settings = before


func _test_channel() -> void:
	var sim := _arena()
	var f := sim.fighters[0]
	var at: Vector3 = sim.powers.altars[0].pos
	var key: String = sim.powers.altars[0].power
	_put(sim, f, at.x + 1.0, at.z)
	f.intent.pickup = Rules.PICK_NEAREST
	_step(sim, 2.0)
	_check(f.power == "" and f.channel > 0.0, "prière : trop tôt (%s)" % f.power)
	_step(sim, 1.2)
	_check(f.power == key and _count("power_gain", f.id) == 1, "prière : pas de pouvoir")
	_check(sim.powers.rested_mask(sim.time) == 1, "autel : ne s'endort pas")
	var other := sim.fighters[1]
	_put(sim, other, at.x - 1.0, at.z)
	other.intent.pickup = Rules.PICK_NEAREST
	_step(sim, 3.5)
	_check(other.power == "", "autel endormi : a donné un pouvoir")
	_step(sim, PowerRules.ALTAR.rest)
	# Un coup reçu ou un pas interrompent.
	f.power = ""
	other.intent.pickup = Rules.PICK_NEAREST
	_step(sim, 1.0)
	_put(sim, other, at.x - 2.5, at.z)
	_step(sim, 3.0)
	_check(other.power == "", "prière : bouger n'interrompt pas")
	_put(sim, other, at.x - 1.0, at.z)
	other.intent.pickup = Rules.PICK_NEAREST
	_step(sim, 1.0)
	_strike(sim, f, other)
	_check(other.hp < 100.0, "prière : le coup n'a pas porté")
	_step(sim, 3.0)
	_check(other.power == "", "prière : un coup n'interrompt pas")


func _test_dash() -> void:
	var sim := _arena()
	var f := sim.fighters[4] # un bot : le serveur le déplace
	f.awake = true
	sim.fighters[0].pos = f.pos + Vector3(-20, 0, 0)
	_put(sim, f, -10.0, LINE_Z)
	f.power = "dash"
	f.intent.roll = true
	f.intent.roll_dir = Vector3.RIGHT
	_step(sim, Rules.TICK)
	_check(f.dashing and is_equal_approx(f.stamina, 100.0 - Rules.ROLL_COST * 0.5),
			"dash : coût (%.1f)" % f.stamina)
	_step(sim, PowerRules.POWERS.dash.seconds)
	_check(f.roll_left == 0.0 and not f.busy(), "dash : pas fini à temps")
	_check(f.pos.x + 10.0 > 2.5, "dash : %.2f m" % (f.pos.x + 10.0))
	# La touche du pouvoir fait la même chose.
	var x := f.pos.x
	_use(f)
	_step(sim, 0.4)
	_check(f.pos.x - x > 2.5, "dash par la touche du pouvoir : %.2f m" % (f.pos.x - x))


func _test_sprint() -> void:
	var sim := _arena()
	var f := sim.fighters[4]
	f.awake = true
	sim.fighters[0].pos = f.pos + Vector3(-20, 0, 0)
	_put(sim, f, -30.0, LINE_Z)
	f.power = "sprint"
	f.stamina = 10.0
	f.winded = true
	f.intent.aim = Vector3.RIGHT
	f.intent.move_dir = Vector3.RIGHT
	f.intent.run = true
	_use(f)
	_step(sim, 2.0)
	var expected := Rules.RUN_SPEED * float(PowerRules.POWERS.sprint.pace) * 2.0
	_check(absf(f.pos.x + 30.0 - expected) < 1.0, "sprint : %.1f m en 2 s" % (f.pos.x + 30.0))
	_check(f.stamina >= 10.0, "sprint : a coûté de l'endurance (%.1f)" % f.stamina)
	_step(sim, 5.0)
	_check(f.sprint_left == 0.0 and f.power_cd > 0.0, "sprint : ne finit pas")
	# Un humain : la vitesse du sprint est acceptée, pas avant de l'avoir demandé.
	for powered: bool in [true, false]:
		sim = _arena()
		var a := sim.fighters[0]
		_put(sim, a, -30.0, LINE_Z)
		a.intent.aim = Vector3.RIGHT
		a.intent.run = true
		a.power = "sprint" if powered else ""
		_use(a)
		var refusals := 0
		for k in 40:
			a.intent.has_claim = true
			a.intent.claim = a.pos + Vector3(Rules.RUN_SPEED * Rules.TICK * 1.3, 0, 0)
			_step(sim, Rules.TICK)
			refusals += int(1 in sim.refused)
		_check((refusals == 0) == powered, "humain à 1,3 fois la course, pouvoir %s : %d refus" % [powered, refusals])


## Le grand saut de tous (ancien « bond du renard ») : sans pouvoir, mais il coûte du souffle.
func _test_jump() -> void:
	var height: float = Rules.JUMP.height
	_check(height + 2.0 < WALL_HEIGHT, "le saut (%.1f m) doit rester sous le rempart" % height)
	_check(not PowerRules.POWERS.has("leap") and PowerRules.POWERS.size() == 3, "trois pouvoirs")
	var sim := _arena()
	var f := sim.fighters[4]
	f.awake = true
	sim.fighters[0].pos = f.pos + Vector3(-20, 0, 0)
	_put(sim, f, -30.0, LINE_Z)
	var floor_y := f.pos.y
	_jump(f, Vector3.RIGHT)
	var top := 0.0
	var air := 0
	for k in 40:
		_step(sim, Rules.TICK)
		top = maxf(top, f.pos.y - floor_y)
		air += int(f.leap_left > 0.0)
	_check(top > height - 0.5 and top < height + 0.3, "saut : %.2f m de haut" % top)
	# Toute la longueur d'un saut couru : sa vitesse pendant sa durée.
	var far := -30.0 + float(Rules.JUMP.speed) * Rules.jump_seconds() - 1.0
	_check(f.pos.x > far and absf(f.pos.y - floor_y) < 0.3, "saut : arrivée %s" % f.pos)
	_check(air > 20 and f.leap_left == 0.0, "saut : durée %d tics" % air)
	# Sur place : on retombe au même endroit.
	_put(sim, f, -30.0, LINE_Z)
	var from := f.pos
	_jump(f, Vector3.ZERO)
	_step(sim, 0.7)
	_check(f.pos.y > floor_y + height - 1.0, "saut sur place : %.2f m" % (f.pos.y - floor_y))
	_step(sim, 1.0)
	_check(f.pos.distance_to(from) < 0.3, "saut sur place : %s au lieu de %s" % [f.pos, from])
	# Sans souffle : refusé.
	f.stamina = 1.0 # un bot n'a droit à aucune avance
	f.stamina_wait = 10.0
	_jump(f, Vector3.RIGHT)
	_step(sim, Rules.TICK)
	_check(f.leap_left == 0.0, "saut sans souffle accordé")
	# Contre le rempart : on reste dedans.
	_put(sim, f, 48.0, 30.0)
	f.stamina = 100.0
	_jump(f, Vector3.RIGHT)
	_step(sim, 2.0)
	_check(f.pos.x < IslandData.CASTLE_HALF, "saut : a franchi le rempart (%.1f)" % f.pos.x)
	# Un humain : les positions en l'air ne passent qu'avec un saut demandé, et le rempart
	# ni la porte close ne se franchissent, même du haut de son saut.
	for asked: bool in [true, false]:
		sim = _arena()
		var a := sim.fighters[0]
		_put(sim, a, -30.0, LINE_Z)
		var base := a.pos
		if asked:
			_jump(a, Vector3.RIGHT)
		_step(sim, Rules.TICK)
		var refusals := 0
		var up := Rules.jump_up()
		for k in roundi(Rules.jump_seconds() / Rules.TICK):
			var t := (k + 1) * Rules.TICK
			a.intent.has_claim = true
			a.intent.claim = base + Vector3(Rules.JUMP.speed * t,
					maxf(up * t - 0.5 * float(Rules.JUMP.gravity) * t * t, 0.0), 0)
			_step(sim, Rules.TICK)
			refusals += int(1 in sim.refused)
		_check((refusals == 0) == asked, "humain en l'air, saut demandé %s : %d refus" % [asked, refusals])
	_test_late_jump()
	_test_shore_jump()
	sim = _arena()
	var h := sim.fighters[0]
	for axis: Vector3 in [Vector3.RIGHT, Vector3.BACK]: # le rempart, puis la porte close
		var side := Vector3(IslandData.CASTLE_HALF + 1.5, 0, 30.0) if axis == Vector3.RIGHT \
				else Vector3(0, 0, IslandData.CASTLE_HALF + 3.0)
		_put(sim, h, side.x, side.z)
		h.stamina = 100.0
		h.leap_left = 0.0
		_jump(h, -axis)
		_step(sim, Rules.TICK)
		h.intent.has_claim = true
		h.intent.claim = h.pos - axis * 6.0 + Vector3.UP * height
		_step(sim, Rules.TICK)
		var flat := Vector2(h.pos.x, h.pos.z)
		_check(1 in sim.refused and maxf(absf(flat.x), absf(flat.y)) >= IslandData.CASTLE_HALF,
				"saut : entré au château portes closes (%s)" % h.pos)


## Le souffle dépensé à l'instant (un coup, une roulade) n'est pas encore connu de l'écran du joueur : son saut passe,
## une seule fois, et plus du tout après « late » secondes.
func _test_late_jump() -> void:
	for wait: float in [0.3, float(Rules.JUMP.late) + 0.2]:
		var sim := _arena()
		var f := sim.fighters[0]
		_put(sim, f, -30.0, LINE_Z)
		_step(sim, Rules.TICK)
		f.stamina = 0.0
		f.stamina_wait = 10.0
		_step(sim, wait)
		_jump(f, Vector3.RIGHT)
		_step(sim, Rules.TICK)
		var granted := f.leap_left > 0.0
		_check(granted == (wait < float(Rules.JUMP.late)), "souffle dépensé il y a %.1f s, saut accordé : %s" % [wait, granted])
		f.leap_left = 0.0
		_jump(f, Vector3.RIGHT)
		_step(sim, Rules.TICK)
		_check(f.leap_left == 0.0, "second saut sans souffle accordé")


## Le joueur sort de l'eau et saute aussitôt : le serveur le croit encore à la nage, ses positions disent le contraire.
func _test_shore_jump() -> void:
	var data := IslandGenerator.generate(1)
	var at := Vector3.ZERO
	var out := Vector3.ZERO ## vers la terre
	for k in 200: # le premier point où l'on perd pied, en marchant vers la mer
		var p := Vector3(0, 0, IslandData.HALF * (0.5 + 0.0025 * k))
		if data.height_at(p.x, p.z) < MatchSim.SWIM_Y:
			at = p
			out = Vector3.FORWARD
			break
	_check(out != Vector3.ZERO, "pas de rivage trouvé")
	for dry: bool in [true, false]:
		var sim := MatchSim.new()
		sim.setup(data, 3, 1)
		var f := sim.fighters[0]
		var edge := at
		while data.height_at(edge.x, edge.z) >= MatchSim.SWIM_Y - 0.02 or not dry and data.height_at(edge.x, edge.z) > MatchSim.SWIM_Y - 1.0:
			edge -= out * 0.05
		f.pos = Vector3(edge.x, MatchSim.SWIM_Y, edge.z)
		f.stamina = 100.0
		_jump(f, out)
		f.intent.has_claim = true
		var to := edge + out * 0.4
		f.intent.claim = Vector3(to.x, MatchSim.SWIM_Y + 0.3, to.z)
		_check((data.height_at(to.x, to.z) >= MatchSim.SWIM_Y) == dry, "place d'essai : %.2f" % data.height_at(to.x, to.z))
		sim._start_jump(f)
		_check((f.leap_left > 0.0) == dry, "saut au bord de l'eau, pied retrouvé %s : accordé %s" % [dry, f.leap_left > 0.0])
		if not dry: # en pleine mer, une position annoncée au loin sur la terre ne donne pas pied
			_check(data.height_at(0.0, 0.0) >= MatchSim.SWIM_Y, "centre de l'île sous l'eau")
			_jump(f, out)
			f.intent.claim = Vector3(0, 0, 0)
			sim._start_jump(f)
			_check(f.leap_left == 0.0, "saut en pleine mer accordé sur une fausse position")


func _jump(f: Fighter, dir: Vector3) -> void:
	f.intent.jump = true
	f.intent.jump_dir = dir


func _test_fire() -> void:
	var sim := _arena()
	var a := sim.fighters[0]
	var b := sim.fighters[1]
	var c := sim.fighters[2]
	_put(sim, a, -20.0, LINE_Z)
	_put(sim, b, -8.0, LINE_Z)
	_put(sim, c, -8.0, LINE_Z + 2.0)
	a.power = "fire"
	a.intent.aim = Vector3.RIGHT
	_use(a)
	_step(sim, 0.5)
	_check(a.cast_left > 0.0 and b.hp == 100.0 and is_equal_approx(a.stamina, 65.0),
			"incantation : %.2f s, %.1f d'endurance" % [a.cast_left, a.stamina])
	a.intent.attack = true
	_step(sim, 0.1)
	a.intent.attack = false
	_check(_count("attack", a.id) == 0, "incantation : on frappe quand même")
	_step(sim, 1.2)
	_check(is_equal_approx(b.hp, 100.0 - PowerRules.POWERS.fire.damage), "boule de feu : %.1f PV" % b.hp)
	_check(c.hp < 100.0 and c.hp > b.hp, "souffle : %.1f PV à côté" % c.hp)
	_check(a.hp == 100.0 and a.power_cd > 0.0, "boule de feu : lanceur ou recharge")
	# Pas assez de souffle : refusée. Un vacillement la casse.
	a.power_cd = 0.0
	a.stamina = 20.0
	a.stamina_wait = 10.0
	_use(a)
	_step(sim, 0.1)
	_check(a.cast_left == 0.0, "boule de feu sans endurance")
	_check(sim.powers.fireballs.is_empty(), "boule de feu : il en reste")
	# Un bouclier l'arrête en partie.
	sim = _arena()
	a = sim.fighters[0]
	b = sim.fighters[1]
	_put(sim, a, -20.0, LINE_Z)
	_put(sim, b, -8.0, LINE_Z)
	b.weapons = ["sword", ""]
	b.shield = 2
	b.intent.aim = Vector3.LEFT
	b.intent.block = true
	a.power = "fire"
	a.intent.aim = Vector3.RIGHT
	_step(sim, 1.0)
	_use(a)
	_step(sim, 2.0)
	_check(b.hp > 90.0 and _count("blocked", b.id) == 1, "boule de feu sur un bouclier : %.1f PV" % b.hp)
	# La mort fait perdre le pouvoir.
	sim = _arena()
	a = sim.fighters[0]
	a.power = "fire"
	a.hp = 1.0
	_strike(sim, sim.fighters[1], a)
	_check(not a.alive and a.power == "", "mort : garde son pouvoir")
