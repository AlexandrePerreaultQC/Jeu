extends SceneTree
## Apparence des pouvoirs : les réglages, les effets en jeu, les autels, les gestes et
## l'affichage à l'écran (docs/pouvoirs.md).
## godot --headless --path . -s tests/power_look_test.gd

const PowerRules := preload("res://src/powers/power_rules.gd")
const Looks := preload("res://src/powers/power_looks.gd")
const Rules := preload("res://src/game/rules.gd")
const IslandData := preload("res://src/world/island_data.gd")
const MatchClient := preload("res://src/net/match_client.gd")
const Icons := preload("res://src/ui/icons.gd")
const PowerPanel := preload("res://src/ui/power_panel.gd")
const PowerView := preload("res://src/view/power_view.gd")
const Parts := preload("res://src/view/powers/power_parts.gd")
const AltarView := preload("res://src/view/powers/altar_view.gd")
const Ghosts := preload("res://src/view/powers/ghosts.gd")
const PowerSamples := preload("res://src/view/powers/power_samples.gd")
const FighterView := preload("res://src/view/fighter_view.gd")
const LootView := preload("res://src/view/loot_view.gd")
const Catalog := preload("res://src/audio/sound_catalog.gd")
const ErrorCounter := preload("res://tests/error_counter.gd")

const STEP := 1.0 / 60.0
const JOLT := 12.0 ## un membre qui change de vitesse de plus que ça en une image (m/s) : il a sauté
## Les grands sauts essayés, hauts et longs comme les vrais (Rules.JUMP) : « z », où ; « floor », la
## hauteur où il se pose ; « run », secondes de course après l'annonce, sur une pente « slope » ;
## « lost », une nouvelle perdue pendant sa chute ; « wall », un muret frôlé en partant ; « roof », un
## toit rasé en montant ;
## « ground », le vrai sol, s'il s'arrête un peu au-dessus (bot sur un relief anguleux) ; « dust »,
## combien de retombées il doit montrer.
const LEAPS := {
	"prairie": {"z": 9.0},
	"nouvelle perdue": {"z": 9.0, "lost": 1.2},
	"descente": {"z": 19.0, "run": 0.15, "slope": 0.35},
	"rempart": {"z": 29.0, "floor": 3.0},
	"muret": {"z": 39.0, "wall": 1.3},
	"toit rasé": {"z": 49.0, "roof": 4.0},
	"relief anguleux": {"z": 9.0, "floor": 0.25, "ground": 0.0},
	"mer": {"z": 69.0, "floor": -1.25, "dust": 0},
}
const ROOF := {"z": 3.0, "floor": 4.0} ## mon saut : je me pose sur un toit


class FakePlayer extends Node3D:
	signal action_requested(action: String, value: int)
	var standing := true
	func is_on_floor() -> bool:
		return standing


var _errors := ErrorCounter.new()
var _checks := 0
var _failures := 0
var _started := false


## _run attend des images : la fin est dite par quit().
func _process(_delta: float) -> bool:
	if not _started:
		_started = true
		_run()
	return false


func _run() -> void:
	OS.add_logger(_errors)
	_test_data()
	_test_settings()
	await _test_effects()
	_test_altar()
	_test_samples()
	_test_gestures()
	await _test_panel()
	_check(_errors.count == 0, "%d erreur(s) de script ou du moteur" % _errors.count)
	print("RÉSUMÉ power_look_test : %d vérifications, %d échec(s)" % [_checks, _failures])
	quit(1 if _failures > 0 else 0)


func _check(ok: bool, message: String) -> void:
	_checks += 1
	if not ok:
		_failures += 1
		print("ÉCHEC : %s" % message)


func _frames(count: int) -> void:
	for k in count:
		await process_frame


## Un pouvoir ajouté aux règles doit avoir son apparence, son icône et son bruit.
func _test_data() -> void:
	for key: String in PowerRules.POWERS:
		_check(Looks.LOOKS.get(key, {}).has_all(["aura", "altar", "wake"]), "sans apparence dans power_looks.gd : %s" % key)
		_check(Icons.has(key), "sans icône : %s" % key)
		_check(Catalog.SOUNDS.has(Catalog.EVENTS.get(key, "")), "sans bruit dans EVENTS (sound_catalog.gd) : %s" % key)


## Chaque réglage donné à une matière existe dans son shader : une faute de frappe dans
## power_looks.gd ne se verrait pas autrement.
func _test_settings() -> void:
	var known := {}
	for kind: String in Parts.SHADERS:
		known[kind] = (Parts.SHADERS[kind] as Shader).get_shader_uniform_list().map(
				func(one: Dictionary) -> String: return one.name)
	var given: Array[Array] = [["stone", Looks.ALTAR.stone, []], ["dust", Looks.ALTAR.vapour, ["count", "up"]],
			["swarm", Looks.ALTAR.motes, ["count", "up"]], ["swarm", Looks.ALTAR.stream, ["count", "up"]],
			["swarm", Looks.FIRE.gather, ["count"]], ["swarm", Looks.FIRE.trail, ["count"]],
			["ghost", Ghosts.GLAZE, []], ["halo", Looks.FIRE.halo, ["radius"]], ["halo", Looks.FIRE.heart, ["radius"]],
			["halo", Looks.FIRE.hand.halo, ["radius"]]]
	for key: String in Looks.LOOKS:
		var look: Dictionary = Looks.LOOKS[key]
		given.append(["wisp", look.get("aura", {}), ["count"]])
		given.append(["ribbon", look.wake, ["ribbons", "lasts"]])
		if look.has("embers"):
			given.append(["swarm", look.embers, ["count"]])
		for name: String in ["start", "stop", "lands"]:
			_check(not look.has(name) or Looks.BURSTS.has(look.get(name)), "%s : éclat inconnu, %s" % [key, name])
		if look.has("altar"):
			_check(ResourceLoader.exists("res://assets/decor/corps/%s.res" % look.altar.stones), "%s : autel sans pierres" % key)
		for one: Array in look.wake.ribbons:
			_check(one.size() in [5, 6], "%s : ruban de %d nombres" % [key, one.size()])
	for kind: String in Looks.BURSTS:
		for part: Array in Looks.BURSTS[kind].parts:
			if part[0] == "lamp":
				_check(part[1].has_all(["energy", "range", "span"]), "%s : lampe incomplète" % kind)
			elif part[0] == "halo":
				_check(part[1].has_all(["radius", "span"]), "%s : halo incomplet" % kind)
			else:
				given.append([part[0], part[1], ["up", "count", "half", "late"]])
	for one in given:
		if not known.has(one[0]):
			_check(false, "matière inconnue : %s" % one[0])
			continue
		for name: String in one[1]:
			_check(name in known[one[0]] or name in one[2], "%s : réglage que le shader ne lit pas, « %s »" % [one[0], name])


## Ce qui se voit sous ce nœud, une fois partis ceux qu'on a retirés.
func _shown(node: Node) -> int:
	await process_frame
	return node.find_children("*", "GeometryInstance3D", true, false).filter(
			func(one: Node3D) -> bool: return one.is_visible_in_tree()).size()


func _info(id: int, at: Vector3, more := {}) -> Dictionary:
	var info := {"id": id, "pos": at, "power": "", "sprint": false, "cast": false, "channel": false}
	info.merge(more, true)
	return info


## Une minute de combat résumée : chaque pouvoir sert, puis il n'en reste rien.
func _test_effects() -> void:
	var client := MatchClient.new()
	client.my_id = 1
	client.me = _me({"power": "dash"})
	var player := FakePlayer.new()
	root.add_child(player)
	var data := IslandData.new()
	data.settings = {"powers": 0}
	var view := PowerView.new()
	view.ground = func(_x: float, _z: float) -> float: return 0.0
	root.add_child(view)
	view.setup(data, client, player)
	view.set_process(false)
	var shakes := [0]
	view.shaken.connect(func(_far: float) -> void: shakes[0] += 1)
	var walk := func(seconds: float, each := Callable()) -> void:
		for k in roundi(seconds / STEP):
			if each.is_valid():
				each.call(k * STEP)
			view._process(STEP)

	# Les lueurs de qui porte un pouvoir ; à la mort ou hors de vue, elles partent.
	for key: String in PowerRules.POWERS:
		client.fighters[2] = _info(2, Vector3(4, 0, 0), {"power": key})
		walk.call(1.0)
		_check(await _shown(view) > 0, "%s : rien autour de qui le porte" % key)
		client.fighters.erase(2)
		walk.call(0.1)
	client.me.power = ""
	walk.call(2.0)
	_check(await _shown(view) == 0, "des lueurs restent sans porteur : %d" % await _shown(view))

	# Dash : le mien part sans attendre, celui d'un autre à l'annonce ; assez d'endurance ou rien.
	client.me.power = "dash"
	client.me.stamina = 0.0
	walk.call(1.0)
	var calm := await _shown(view)
	player.action_requested.emit("roll", 0)
	walk.call(0.05)
	_check(await _shown(view) == calm, "Dash sans souffle : un sillage part quand même")
	client.me.stamina = 100.0
	client.fighters[3] = _info(3, Vector3(0, 0, 6))
	player.action_requested.emit("roll", 0)
	client.fighter_dashed.emit(1, Vector3.FORWARD) # la confirmation du serveur n'en rejoue pas un deuxième
	client.fighter_dashed.emit(3, Vector3.RIGHT)
	_check(view._dashes.size() == 2 and view._bursts.size() == 2, "départs de Dash : %d" % view._bursts.size())
	walk.call(0.15, func(t: float) -> void:
		client.fighters[3].pos = Vector3(17.0 * t, 0, 6)
		player.position = Vector3(0, 0, -17.0 * t))
	_check(await _shown(view) > calm + 4, "Dash : ni rubans ni silhouettes")
	client.fighters.erase(3) # il disparaît en plein élan
	walk.call(0.1)
	_check(not view._dashes.has(3), "Dash d'un disparu : on le suit encore")

	# Bond d'un autre : une retombée, une seule, quand il touche, où qu'il se pose. C'est le saut de
	# tous : sa queue de renard s'efface avant la descente, et les lueurs du pouvoir qu'il porte
	# ne clignotent pas à chaque saut.
	var floors := _floors()
	root.add_child(floors)
	for k in 2:
		await physics_frame
	for k in LEAPS.size() * 2: # sans pouvoir, plus rien ne brille sur lui bien avant qu'il se pose
		var held: String = ["", "dash"][k % 2]
		var name := "%s, %s" % [LEAPS.keys()[k / 2], "les mains vides" if held == "" else "pouvoir porté"]
		var leap: Dictionary = LEAPS.values()[k / 2]
		client.fighters[4] = _info(4, _leap_at(leap, 0.0), {"power": held})
		walk.call(2.0)
		client.power_used.emit(4, "leap")
		# La poussière du départ, puis de la retombée : [moment, endroit] ; le moment où il touche.
		var seen := {"leap": [], "landing": [], "down": -1.0, "tail": -1.0, "dim": false}
		walk.call(2.4, func(t: float) -> void:
			for burst in view._bursts:
				if is_equal_approx(burst._age, STEP): # né à l'image d'avant
					seen[burst.kind].append([t - STEP, burst.position])
			client.fighters[4].pos = _leap_at(leap, t)
			if view._bearers.has(4) and view._bearers[4]._wakes.has("leap") and view._bearers[4]._wakes.leap.visible:
				seen.tail = t - leap.get("run", 0.0)
			seen.dim = seen.dim or (held != "" and view._bearers[4]._shown < 1.0)
			if seen.down < 0.0 and t > leap.get("run", 0.0) + 0.5 and is_equal_approx(client.fighters[4].pos.y, leap.get("floor", 0.0)):
				seen.down = t)
		_check(seen.leap.size() == 1 and absf(seen.leap[0][0] - leap.get("run", 0.0)) < 0.05
				and seen.leap[0][1].distance_to(Vector3(0, 0, leap.z)) < 0.5, "départ du bond, %s : %s" % [name, seen])
		var wanted: int = leap.get("dust", 1)
		_check(seen.landing.size() == wanted and (wanted == 0 or absf(seen.landing[0][0] - seen.down) < 0.05)
				and view._flights.is_empty(), "retombée du bond, %s : %s" % [name, seen])
		_check(wanted == 0 or absf(seen.landing[0][1].y - leap.get("ground", leap.get("floor", 0.0))) < 0.01,
				"%s : la poussière flotte, %s" % [name, seen])
		_check(seen.tail > 0.2 and seen.tail < 0.75, "queue de renard, %s : vue jusqu'à %.2f s" % [name, seen.tail])
		_check(not seen.dim, "%s : un saut éteint les lueurs de son pouvoir" % name)
		_check(view._bearers.has(4) == (held != ""), "%s : des lueurs restent sur lui" % name)
	# Il ressaute à peine posé : l'annonce arrive quand on le voit encore en l'air. Rien ne se perd.
	var lasts := Rules.jump_seconds()
	var hops := {"told": false, "seen": []}
	client.fighters[4] = _info(4, _leap_at(LEAPS.prairie, 0.0))
	walk.call(2.0)
	client.power_used.emit(4, "leap")
	walk.call(lasts * 2.0 + 0.5, func(t: float) -> void:
		for burst in view._bursts:
			if is_equal_approx(burst._age, STEP):
				hops.seen.append(burst.kind)
				_check(burst.position.y < 0.01, "ressaut : poussière à %.2f m, %s" % [burst.position.y, burst.kind])
		if not hops.told and t > lasts - 0.15:
			hops.told = true
			client.power_used.emit(4, "leap")
		var turn := mini(int(t / lasts), 1)
		client.fighters[4].pos = _leap_at(LEAPS.prairie, t - lasts * turn) + Vector3.RIGHT * _leap_at(LEAPS.prairie, lasts).x * turn)
	_check(hops.seen == ["leap", "landing", "leap", "landing"], "deux sauts de suite : %s" % [hops.seen])
	# Un saut annoncé qui ne vient pas ne montre rien, et s'oublie.
	client.power_used.emit(4, "leap")
	walk.call(PowerView.FLIGHT_MAX + 0.1)
	_check(view._bursts.is_empty() and view._flights.is_empty(), "un saut jamais parti laisse une trace")
	floors.free()
	client.fighters[4] = _info(4, Vector3(8, 0, 9))
	# Le mien part avec mon geste ; l'annonce du serveur, qui me trouve déjà en l'air, n'y ajoute rien.
	# La retombée, c'est quand je touche : ici sur un toit, à 4 m.
	client.me.power = ""
	player.position = _leap_at(ROOF, 0.0)
	walk.call(1.5)
	player.action_requested.emit("jump", 0)
	player.standing = false
	walk.call(0.1, func(t: float) -> void: player.position = _leap_at(ROOF, t))
	client.power_used.emit(1, "leap")
	_check(view._bursts.size() == 1 and view._bursts[0].position.is_equal_approx(_leap_at(ROOF, 0.0)),
			"départ de mon saut : %s" % [view._bursts.map(func(one: Node3D) -> Vector3: return one.position)])
	_check(view._flights[1].air > 0.05, "l'annonce du serveur recommence mon saut")
	walk.call(1.0, func(t: float) -> void: player.position = _leap_at(ROOF, 0.1 + t))
	_check(view._flights.has(1) and view._bursts.is_empty(), "mon saut est oublié avant que je me pose")
	player.standing = true
	walk.call(STEP)
	_check(not view._flights.has(1) and view._bursts.size() == 1
			and view._bursts[0].position.is_equal_approx(player.position), "ma retombée sur un toit")
	walk.call(5.0)

	# Cinquante joueurs sautent sans cesse : au loin, un saut ne coûte rien.
	var camera := Camera3D.new()
	root.add_child(camera)
	camera.make_current()
	for far: bool in [false, true]:
		client.fighters[4].pos = Vector3(PowerView.NEAR + 30.0 if far else 8.0, 0, 9)
		walk.call(5.0)
		client.power_used.emit(4, "leap")
		walk.call(STEP * 2.0) # la poussière, puis la queue
		_check(view._bursts.is_empty() == far and view._bearers.is_empty() == far and view._flights.is_empty() == far,
				"ce qu'on dessine d'un saut, au loin : %s" % far)
	camera.free()
	walk.call(5.0)
	client.fighters[4].pos = Vector3(8, 0, 9)

	# Sprint, puis boule de feu : la main, le vol, l'éclat, la fumée.
	client.fighters[4].merge({"power": "sprint", "sprint": true}, true)
	client.power_used.emit(4, "sprint")
	walk.call(0.5, func(t: float) -> void: client.fighters[4].pos = Vector3(8.0 + 7.0 * t, 0, 9))
	_check(view._bearers[4]._wakes.has("sprint"), "Sprint : pas de rubans")
	client.fighters[4] = _info(4, Vector3(12, 0, 9), {"power": "fire", "cast": true})
	walk.call(float(PowerRules.POWERS.fire.cast))
	_check(view._bearers[4]._fire != null, "incantation : pas de flamme dans la main")
	client.fighters[4].cast = false
	client.fireball_fired.emit(7, Vector3(12, 1.5, 9), Vector3.FORWARD)
	walk.call(0.3)
	_check(view._bearers[4]._fire == null and view._balls.size() == 1, "la boule est partie : la main reste allumée")
	client.fireball_ended.emit(7, Vector3(12, 1.0, 2))
	walk.call(0.2)
	_check(view._balls.is_empty() and view._bursts.size() == 1 and shakes[0] == 1, "explosion")
	client.fireball_ended.emit(8, Vector3(0, 1.0, 2)) # tirée hors de vue : elle éclate quand même
	client.fireball_fired.emit(9, Vector3(0, 1.5, 0), Vector3.FORWARD) # et celle-ci, on ne saura pas où
	client.fighters.clear()
	client.me = _me()
	walk.call(8.0)
	_check(await _shown(view) == 0 and view._bursts.is_empty() and view._balls.is_empty() and view._fires.is_empty()
			and view._bearers.is_empty(), "il reste quelque chose des pouvoirs : %d" % await _shown(view))
	view.free()
	player.free()


## De quoi se poser : une prairie au bord de la mer, une pente et un rempart. À sauter : un muret, un toit.
func _floors() -> Node3D:
	var world := Node3D.new()
	var tilt := Basis(Vector3.BACK, -atan(LEAPS.descente.slope))
	for one: Array in [[Vector3(200, 1, 80), Transform3D(Basis(), Vector3(0, -0.5, 10))],
			[Vector3(10, 1, 4), Transform3D(tilt, Vector3(0, 0, LEAPS.descente.z) - tilt * Vector3(5, 0.5, 0))],
			[Vector3(10, 1, 4), Transform3D(Basis(), Vector3(9.5, LEAPS.rempart.floor - 0.5, LEAPS.rempart.z))],
			[Vector3(0.4, LEAPS.muret.wall, 4), Transform3D(Basis(), Vector3(0.8, LEAPS.muret.wall * 0.5, LEAPS.muret.z))],
			[Vector3(1, LEAPS["toit rasé"].roof, 4), Transform3D(Basis(),
					Vector3(4.2, LEAPS["toit rasé"].roof * 0.5, LEAPS["toit rasé"].z))]]:
		var body := StaticBody3D.new()
		var shape := CollisionShape3D.new()
		shape.shape = BoxShape3D.new()
		shape.shape.size = one[0]
		body.add_child(shape)
		body.transform = one[1]
		world.add_child(body)
	return world


## Le grand saut de Rules.JUMP, t secondes après son annonce : il peut courir encore un peu avant de
## monter, et une nouvelle perdue peut le figer un instant.
func _leap_at(leap: Dictionary, t: float) -> Vector3:
	var since: float = t - leap.get("run", 0.0)
	if since < 0.0:
		return Vector3(7.5 * since, -7.5 * since * leap.get("slope", 0.0), leap.z)
	if leap.has("lost") and since > leap.lost and since < leap.lost + 0.1:
		since = leap.lost
	var lasts := Rules.jump_seconds()
	var high := Rules.jump_up() * since - float(Rules.JUMP.gravity) * since * since * 0.5
	return Vector3(float(Rules.JUMP.speed) * minf(since, lasts),
			maxf(high, leap.get("floor", 0.0)) if since > lasts * 0.5 else high, leap.z)


## Un autel : éveillé, prié, endormi, de près et de loin.
func _test_altar() -> void:
	var slope := func(x: float, _z: float) -> float: return x * 0.2
	for key: String in PowerRules.POWERS:
		var altar := AltarView.new()
		root.add_child(altar)
		altar.setup(key, Vector3(5, 1, 5), slope)
		var near := Vector3(5, 3, 11)
		var turn := func(seconds: float, awake: bool, share := 0.0) -> bool:
			var woke := false
			for k in roundi(seconds / STEP):
				if share > 0.0:
					altar.pray(share, Vector3(5, 2, 8))
				woke = altar.advance(STEP, awake, near) or woke
			return woke
		_check(not turn.call(0.5, true) and altar._emblem.is_visible_in_tree(), "%s : autel éveillé sans emblème" % key)
		var lit := altar._charge
		turn.call(0.1, true, 0.6)
		_check(lit == 0.0 and is_equal_approx(altar._charge, 0.6), "%s : la prière n'allume pas les runes" % key)
		turn.call(1.0, true)
		_check(altar._charge == 0.0, "%s : prière interrompue, les runes restent allumées" % key)
		for rate: float in [30.0, 60.0, 144.0, 240.0]: # un seul réveil, quel que soit l'écran
			turn.call(1.5, false)
			_check(not altar._emblem.is_visible_in_tree() and not altar._veil.visible, "%s : endormi, il brille encore" % key)
			var woken := 0
			for k in roundi(rate * 0.2):
				woken += int(altar.advance(1.0 / rate, true, near))
			_check(woken == 1, "%s : %d réveils à %.0f images par seconde" % [key, woken, rate])
		altar.advance(STEP, true, near + Vector3(AltarView.DETAILS_KEEP + 5.0, 0, 0))
		_check(altar._details == null, "%s : ses détails restent au loin" % key)
		altar.free()


## Le préchauffage montre toutes les matières des pouvoirs, sinon la première fois saccade.
func _test_samples() -> void:
	var samples := PowerSamples.new()
	root.add_child(samples)
	samples.setup(Vector3(3, 2, 1))
	var seen := {}
	for node: GeometryInstance3D in samples.find_children("*", "GeometryInstance3D", true, false):
		for material: Material in [node.material_override, node.material_overlay]:
			if material is ShaderMaterial and node.is_visible_in_tree():
				seen[(material as ShaderMaterial).shader] = true
	for kind: String in Parts.SHADERS:
		_check(seen.has(Parts.SHADERS[kind]), "matière jamais préparée au chargement : %s" % kind)
	samples.free()


## Demande d'Alexandre : les mouvements restent fluides. Aucune main, aucun pied ne saute
## d'une image à l'autre en entrant dans un geste, en le tenant, en le quittant.
func _test_gestures() -> void:
	for weapon: String in Rules.WEAPONS:
		if weapon != "fists" and LootView.weapon_mesh(weapon) == null:
			continue # griffes et crocs : aucun combattant ne les porte
		var fighter := FighterView.new()
		root.add_child(fighter)
		var info := {"id": 2, "pos": Vector3.ZERO, "weapon": weapon, "armor": 1, "shield": 2}
		fighter.setup(info)
		var worst := 0.0
		var places: Array[Vector3] = []
		var speeds: Array[Vector3] = [Vector3.ZERO, Vector3.ZERO, Vector3.ZERO, Vector3.ZERO]
		for k in roundi(6.0 / STEP):
			var t := k * STEP
			info.cast = t > 0.5 and t < 0.5 + float(PowerRules.POWERS.fire.cast)
			info.channel = t > 2.2 and t < 4.0
			fighter.apply(info)
			if k == roundi(4.8 / STEP):
				fighter.play_dash(Vector3.FORWARD)
			fighter._process(STEP)
			var now: Array[Vector3] = []
			for joint: Node3D in fighter.rig().wrists + fighter.rig().ankles:
				now.append(joint.global_position)
			for i in places.size():
				var speed := (now[i] - places[i]) / STEP
				worst = maxf(worst, speed.distance_to(speeds[i]))
				speeds[i] = speed
			places = now
		_check(is_finite(worst) and worst < JOLT, "%s : un membre saute de %.1f m/s" % [weapon, worst])
		fighter.free()


func _me(changes := {}) -> Dictionary:
	var me := {"alive": true, "power": "", "power_cd": 0.0, "sprint_left": 0.0, "cast_left": 0.0,
			"channel": -1.0, "stamina": 100.0}
	me.merge(changes, true)
	return me


## Les textes visibles du panneau, hors du coin où se tient le médaillon.
func _middle_texts(panel: PowerPanel) -> Array:
	return panel.find_children("*", "Label", true, false).filter(func(label: Label) -> bool:
		return label.is_visible_in_tree() and label.text != "" and not panel.held.is_ancestor_of(label))


func _test_panel() -> void:
	var panel := PowerPanel.new()
	panel.size = Vector2(1600, 900)
	root.add_child(panel)
	panel.show_state(_me(), "")
	_check(not panel.held.visible and not panel.card.visible, "sans pouvoir : quelque chose s'affiche")
	# Demande d'Alexandre (27 décembre) : plus de message de touche qui suit le joueur.
	for key: String in PowerRules.POWERS:
		for state: Dictionary in [{}, {"power_cd": 4.0}, {"stamina": 0.0}, {"sprint_left": 3.0, "power_cd": 17.0}]:
			var me := _me({"power": key})
			me.merge(state, true)
			panel.show_state(me, "")
			_check(panel.held.visible, "%s : pas de médaillon" % key)
			_check(_middle_texts(panel).is_empty(), "%s : un texte reste au milieu de l'écran" % key)
	await process_frame
	var corner := panel.held.get_global_rect()
	_check(corner.position.x > 900.0 and corner.position.y > 700.0, "médaillon hors du coin : %s" % corner)
	panel.show_state(_me({"power": "dash"}), "fire")
	_check(panel.card.visible, "autel à portée : pas d'invite")
	panel.show_state(_me({"power": "fire"}), "fire")
	_check(not panel.card.visible, "l'autel du pouvoir qu'on a déjà : invite inutile")
	panel.show_state(_me({"channel": 1.5}), "fire")
	_check(panel.card.visible, "prière : pas d'avancement")
	# L'annonce passe, puis laisse l'écran libre.
	panel.show_state(_me({"power": "fire"}), "")
	panel.gain("fire")
	await process_frame
	_check(not _middle_texts(panel).is_empty(), "pouvoir reçu : pas d'annonce")
	panel._process(PowerPanel.GIFT.come + PowerPanel.GIFT.stay + PowerPanel.GIFT.leave)
	await _frames(2)
	_check(_middle_texts(panel).is_empty(), "l'annonce d'un pouvoir reste à l'écran")
	# En salle, elle peut devancer d'un instant l'état qui la confirme : elle reste quand même.
	panel.show_state(_me(), "")
	panel.gain("fire")
	panel.show_state(_me(), "")
	panel._process(STEP)
	_check(not _middle_texts(panel).is_empty(), "pouvoir reçu avant l'état : l'annonce disparaît")
	panel.show_state(_me({"power": "fire"}), "")
	panel._process(STEP)
	_check(not _middle_texts(panel).is_empty(), "pouvoir reçu, puis l'état : l'annonce disparaît")
	panel.show_state(_me({"alive": false, "power": "fire"}), "fire")
	panel._process(STEP)
	_check(not panel.held.visible and not panel.card.visible and _middle_texts(panel).is_empty(), "mort : le panneau reste")
	panel.queue_free()
	await process_frame
