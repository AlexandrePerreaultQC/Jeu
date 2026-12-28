extends SceneTree
## Mouvements du corps : chaque arme a sa tenue et ses coups, les mains et les pieds arrivent
## où la pose le dit, la main gauche reste sur le manche, les pieds posés ne glissent pas,
## une roulade ne traverse pas le sol.
## godot --headless --path . -s tests/gestures_test.gd

const ErrorCounter := preload("res://tests/error_counter.gd")
const Body := preload("res://src/view/body_parts.gd")
const BodyRig := preload("res://src/view/body_rig.gd")
const BodyPose := preload("res://src/view/body_pose.gd")
const BodyMotion := preload("res://src/view/body_motion.gd")
const FighterView := preload("res://src/view/fighter_view.gd")
const CombatAnim := preload("res://src/view/combat_anim.gd")
const Gestures := preload("res://src/view/gestures.gd")
const Rules := preload("res://src/game/rules.gd")
const AnimalView := preload("res://src/view/animal_view.gd")
const BossView := preload("res://src/view/boss_view.gd")
const BossMotion := preload("res://src/view/boss_motion.gd")
const Catalog := preload("res://src/creatures/creature_catalog.gd")
const Moves := preload("res://src/creatures/boss_catalog.gd")
const ZoneThings := preload("res://src/view/zone_things.gd")
const LootView := preload("res://src/view/loot_view.gd")
const BeastMotion := preload("res://src/view/beast_motion.gd")
const CaveBeastView := preload("res://src/view/cave_beast_view.gd")

const NEAR := 0.03 ## écart permis entre une main ou un pied et son but (m)

var _errors := ErrorCounter.new()
var _failures := 0
var _rig: BodyRig


func _initialize() -> void:
	OS.add_logger(_errors)
	_run.call_deferred()


func _run() -> void:
	await process_frame
	_rig = BodyRig.new()
	root.add_child(_rig)
	_rig.build()
	_data()
	_steps()
	_walk()
	_strikes()
	_roll()
	_beasts()
	_crawlers()
	_bosses()
	_things()
	_riders()
	var failed := _failures > 0 or _errors.count > 0
	print("RÉSUMÉ gestes : %s (%d échec(s), %d erreur(s))" % ["ÉCHEC" if failed else "OK", _failures, _errors.count])
	OS.remove_logger(_errors)
	quit(1 if failed else 0)


func _check(ok: bool, what: String) -> void:
	if not ok:
		_failures += 1
		printerr("ÉCHEC : %s" % what)


## Les armes qu'une main peut tenir : celles des animaux (défenses, crocs) n'ont pas de rang.
func _carried() -> Array:
	return Rules.WEAPONS.keys().filter(func(weapon: String) -> bool:
		return weapon == "fists" or Rules.WEAPONS[weapon].has("tier"))


## Chaque arme des règles a sa tenue ; chaque arme de mêlée, des coups complets.
func _data() -> void:
	for weapon: String in _carried():
		_check(weapon == "fists" or Gestures.CARRY.has(weapon), "%s : pas de tenue (CARRY)" % weapon)
		if CombatAnim.is_ranged(weapon):
			_check(Gestures.AIM.has(weapon), "%s : pas de visée (AIM)" % weapon)
			continue
		var style := CombatAnim.style(weapon)
		_check(Gestures.STRIKES.has(style), "%s : geste « %s » inconnu" % [weapon, style])
		for move: Dictionary in Gestures.STRIKES.get(style, []):
			for key: String in ["armed", "mid", "hit", "follow"]:
				_check(move.has(key) and (move[key] as Array).size() == 6, "%s : clé « %s » incomplète" % [style, key])
	for weapon: String in Gestures.CARRY:
		var held: Dictionary = Gestures.CARRY[weapon]
		for key: String in ["rest", "run", "ready", "swing"]:
			_check(held.has(key), "%s : tenue sans « %s »" % [weapon, key])
		_check(not held.has("grip") or held.has("grip_when"), "%s : grip sans grip_when" % weapon)


## Un pied posé recule exactement à la vitesse du corps ; il se lève et se repose à plat.
func _steps() -> void:
	for speed: float in [1.5, 4.2, 7.5]:
		var turn := speed / BodyMotion.cadence(speed) # mètres par tour de jambes
		var before := BodyMotion.step_at(0.0, speed, 0.8, 0.3)
		var planted := 0
		for n in range(1, 200):
			var at := n / 200.0
			var now := BodyMotion.step_at(at, speed, 0.8, 0.3)
			if now.planted and before.planted:
				planted += 1
				var slid := absf((float(before.along) - float(now.along)) - turn / 200.0)
				_check(slid < 0.0005, "à %.1f m/s, le pied posé glisse de %.4f m" % [speed, slid])
			_check(float(now.lift) >= 0.0, "à %.1f m/s, le pied passe sous le sol" % speed)
			before = now
		_check(planted > 20, "à %.1f m/s, le pied ne se pose jamais" % speed)


## Repos, marche, course, accroupi : les pieds sont où la pose le dit et le corps reste entier.
func _walk() -> void:
	for crouched: bool in [false, true]:
		for speed: float in [0.0, 2.0, 4.2, 7.5]:
			var motion := BodyMotion.new()
			var pose := BodyPose.new()
			var head_low := INF
			for frame in 90:
				motion.advance(1.0 / 60.0, {"velocity": Vector3(0, 0, -speed), "crouched": crouched})
				motion.fill(pose)
				_rig.pose(pose)
				if frame < 30:
					continue
				var what := "%.1f m/s%s" % [speed, ", accroupi" if crouched else ""]
				for i in 2:
					var foot := BodyRig.turn(pose.foot_turn[i])
					var ankle: Vector3 = pose.feet[i] + foot * Vector3(0, Body.ANKLE_HEIGHT, 0)
					var gap := _rig.ankles[i].global_position.distance_to(ankle)
					_check(gap < NEAR, "%s : pied %d à %.2f m de son appui" % [what, i, gap])
					_check(pose.feet[i].y > -0.01, "%s : pied %d sous le sol" % [what, i])
				head_low = minf(head_low, _rig.neck.global_position.y)
			_check(head_low > (0.9 if crouched else 1.25), "tête à %.2f m à %.1f m/s" % [head_low, speed])


## Chaque coup de chaque arme : la main droite suit le geste, la gauche reste sur le manche.
func _strikes() -> void:
	for weapon: String in _carried():
		if CombatAnim.is_ranged(weapon) or Rules.is_weaponless(weapon):
			continue
		var held: Dictionary = Gestures.CARRY.get(weapon, {})
		for turn_of in (Gestures.STRIKES[CombatAnim.style(weapon)] as Array).size():
			var move := CombatAnim.move_of(weapon, turn_of)
			var anim := CombatAnim.new()
			var motion := BodyMotion.new()
			var pose := BodyPose.new()
			anim.equip(weapon)
			anim.play_attack(weapon)
			anim.variant = turn_of
			var seconds: float = float(Rules.WEAPONS[weapon].windup) + Rules.RECOVERY
			var steps := ceili(seconds * 60.0) + 2
			for n in steps:
				anim.advance(1.0 / 60.0)
				motion.want_ready = anim.on_guard()
				motion.advance(1.0 / 60.0, {})
				motion.fill(pose)
				anim.apply(pose, motion)
				_rig.pose(pose)
				var what := "%s, coup %d, image %d" % [weapon, turn_of, n]
				var wrist := _rig.wrists[1].global_position
				var aim: Vector3 = _rig.chest.global_transform * pose.hands[1]
				_check(wrist.distance_to(aim) < NEAR, "%s : main droite à %.2f m du geste" % [what, wrist.distance_to(aim)])
				_check(wrist.y > 0.3, "%s : main au sol" % what)
				if pose.grip_k < 0.999 or not (move.has("grip") and held.has("grip")):
					continue
				# Deux mains : le poing gauche est sur la droite que fait le manche.
				var haft: Vector3 = (_rig.chest.global_transform.basis * pose.fist_axis).normalized()
				var left := _rig.wrists[0].global_position - wrist
				var off := (left - haft * left.dot(haft)).length()
				_check(off < NEAR, "%s : main gauche à %.2f m du manche" % [what, off])
			_check(anim.attack < 0.0, "%s : le coup %d ne finit pas" % [weapon, turn_of])


## En boule, rien ne passe sous le sol et le corps se relève à sa place.
func _roll() -> void:
	var anim := CombatAnim.new()
	var motion := BodyMotion.new()
	var pose := BodyPose.new()
	anim.equip("sword")
	anim.play_roll(Vector3.FORWARD)
	var lowest := INF
	var steps := ceili(Rules.ROLL_SECONDS * 60.0) + 12
	for n in steps:
		anim.advance(1.0 / 60.0)
		motion.advance(1.0 / 60.0, {})
		motion.fill(pose)
		anim.apply(pose, motion)
		_rig.pose(pose)
		_rig.transform = anim.roll_transform(0.0)
		for bone: Node3D in [_rig.neck, _rig.hips, _rig.wrists[0], _rig.wrists[1], _rig.ankles[0], _rig.ankles[1]]:
			var at := bone.global_position if bone != _rig.hips else _rig.hips.global_transform * Body.WAIST
			lowest = minf(lowest, at.y)
	_check(lowest > 0.02, "roulade : un os descend à %.2f m" % lowest)
	_check(not anim.rolling() and _rig.transform.is_equal_approx(Transform3D.IDENTITY), "roulade : pas remis debout")
	_rig.transform = Transform3D.IDENTITY


## Les bêtes : chaque pied arrive où l'allure le pose, un pied posé ne glisse pas, la bête
## morte finit couchée sur le sol, et les cotes des pattes sont celles de Blender.
func _beasts() -> void:
	var blender := FileAccess.get_file_as_string("res://tools/blender/betes.py")
	for hind in 2:
		var name := "arriere" if hind == 1 else "avant"
		for key: String in ["slack", "knee"]:
			var found := RegEx.create_from_string("LEG_%s = \\{.*'%s': ([0-9.]+)" % [key.to_upper(), name]).search(blender)
			_check(found != null and is_equal_approx(float(found.get_string(1)), float(AnimalView.LEG_PARTS[key][hind])),
					"pattes : « %s » %s diffère entre animal_view.gd et betes.py" % [key, name])
	for kind: String in AnimalView.SHAPES:
		var shape: Dictionary = AnimalView.SHAPES[kind]
		if shape.has("form"):
			continue
		_check(BeastMotion.ATTACKS.has(shape.get("attack", "bite")), "%s : attaque inconnue" % kind)
		var view := AnimalView.new()
		root.add_child(view)
		view.setup({"id": 4, "kind": kind, "pos": Vector3.ZERO, "heading": 0.0, "speed": 0.0})
		view.set_process(false)
		var motion: BeastMotion = view._motion
		for speed: float in [0.0, 1.2, 3.5, 8.0]:
			view._speed = speed
			var last: Array[Vector3] = []
			var planted := 0
			for frame in 150:
				view._animate(1.0 / 60.0)
				if frame < 60: # le temps de prendre son allure
					continue
				var step := speed / 60.0
				for k in 4:
					var foot: Vector3 = view._feet[k].global_position
					var gap := foot.distance_to(motion.feet[k])
					_check(gap < 0.04 + 0.05 * float(shape.leg), "%s à %.1f m/s : pied %d à %.2f m de son appui" % [kind, speed, k, gap])
					_check(motion.feet[k].y > -0.001, "%s à %.1f m/s : pied %d sous le sol" % [kind, speed, k])
					if last.size() == 4 and motion.feet[k].y < 0.0005 and last[k].y < 0.0005 and speed > 0.0:
						planted += 1
						var slid := absf((motion.feet[k].z - last[k].z) - step)
						_check(slid < step * 0.12, "%s à %.1f m/s : le pied %d glisse de %.3f m" % [kind, speed, k, slid])
				last = motion.feet.duplicate()
			_check(speed == 0.0 or planted > 10, "%s à %.1f m/s : aucun pied ne se pose" % [kind, speed])
		view.play_attack("fangs")
		view.play_hurt()
		for frame in 40:
			view._animate(1.0 / 60.0)
		view._speed = 0.0
		view.play_death()
		for frame in 120:
			view._dead_time += 1.0 / 60.0
			view._animate_death(1.0 / 60.0)
		var low := INF
		var high := -INF
		for bone: Node3D in view._feet + view._knees + [view._head]:
			low = minf(low, bone.global_position.y)
			high = maxf(high, bone.global_position.y)
		_check(low > -0.08 and high < float(shape.wide) + float(shape.leg) + 0.3,
				"%s mort : os entre %.2f et %.2f m" % [kind, low, high])
		view.free()


## Les araignées : un pied posé ne glisse pas, en ligne droite ou en tournant, la pointe de la patte
## arrive à son appui, et la mort ne passe pas à travers le sol.
func _crawlers() -> void:
	for kind: String in AnimalView.SHAPES:
		if AnimalView.SHAPES[kind].get("form", "") != "spider":
			continue
		var view := CaveBeastView.new()
		root.add_child(view)
		view.setup({"id": 4, "kind": kind, "pos": Vector3.ZERO, "heading": 0.0, "speed": 0.0})
		view.set_process(false)
		var size: float = view._shape.size
		for way: Vector2 in [Vector2(0, 0), Vector2(1.5, 0), Vector2(5, 0), Vector2(5, 1.6), Vector2(0, 1.5)]: # m/s, rad/s
			view._speed = way.x
			var last: Array[Vector3] = []
			var planted := 0
			var spin := way.y / 60.0
			for frame in 150:
				view._last_turn = -spin
				view._animate(1.0 / 60.0)
				var feet: Array[Vector3] = view._steps.feet
				for k in CaveBeastView.LEGS:
					if frame < 60 or view._steps.lifted(k):
						continue
					var tip: Vector3 = view._toes[k].global_transform * Vector3(CaveBeastView.SPIDER.bones[2], 0, 0)
					var gap := tip.distance_to(view._rig.transform * (feet[k] * size))
					_check(gap < 0.05 * size, "%s à %s : pointe %d à %.2f m de son appui" % [kind, way, k, gap])
					if last.size() == CaveBeastView.LEGS and last[k].y == 0.0 and feet[k].y == 0.0:
						planted += 1
						var slid := feet[k].distance_to(last[k] + Vector3(-spin * last[k].z, 0, way.x / 60.0 / size + spin * last[k].x))
						_check(slid < 0.001, "%s à %s : le pied %d glisse de %.3f m" % [kind, way, k, slid])
				last = feet.duplicate()
			_check(planted > 100, "%s à %s : trop peu de pieds au sol (%d)" % [kind, way, planted])
		view.play_death()
		var low := INF
		for frame in 240:
			view._dead_time += 1.0 / 60.0
			view._animate_death(1.0 / 60.0)
			for k in CaveBeastView.LEGS:
				low = minf(low, minf(view._shins[k].global_position.y, view._toes[k].global_position.y))
		_check(low > -0.10 * size, "%s morte : une patte à %.2f m sous le sol" % [kind, -low])
		view.free()


## Les mini-boss : chaque silhouette a son allure, un pied posé ne glisse pas, la jambe
## d'appui touche le sol, et le boss mort finit couché.
func _bosses() -> void:
	for kind: String in Catalog.KINDS:
		var figure: String = Catalog.KINDS[kind].get("figure", "")
		if not BossView.SHAPES.has(figure):
			continue
		_check(BossMotion.STYLES.has(figure), "%s : pas d'allure dans boss_motion.gd" % kind)
		var view := BossView.new()
		root.add_child(view)
		view.setup({"id": 5, "kind": kind, "pos": Vector3.ZERO, "heading": 0.0, "health": 1.0})
		view.set_process(false)
		var motion: BossMotion = view._motion
		var leg := float(BossView.SHAPES[figure].hip[1]) * float(BossView.SHAPES[figure].size)
		for speed: float in [0.0, 1.5, float(BossMotion.STYLES[figure].full)]:
			view._speed = speed
			var last: Array[Vector3] = []
			var was: Array[bool] = []
			var planted := 0
			for frame in 180:
				view._process(1.0 / 60.0)
				if frame < 60: # le temps de prendre son allure
					continue
				for k in 2:
					if not motion.planted[k]:
						continue
					var reach: float = view._legs[k].position.distance_to(motion.feet[k])
					_check(absf(reach - leg) < 0.02 * leg or reach < leg,
							"%s à %.1f m/s : la jambe %d ne touche pas le sol (%.2f m pour %.2f)" % [kind, speed, k, reach, leg])
					if last.size() == 2 and was[k] and speed > 0.0:
						planted += 1
						var slid := absf((motion.feet[k].z - last[k].z) - speed / 60.0)
						_check(slid < speed / 60.0 * 0.12, "%s à %.1f m/s : le pied %d glisse de %.3f m" % [kind, speed, k, slid])
				last = motion.feet.duplicate()
				was = motion.planted.duplicate()
			_check(speed == 0.0 or planted > 10, "%s à %.1f m/s : aucun pied ne se pose" % [kind, speed])
		# Jambes raides : pendant ses gestes, le pied posé le plus loin touche le sol sans s'y enfoncer.
		if view._joints.is_empty():
			for move: String in Catalog.moves_of(Catalog.KINDS[kind]):
				view.play_warn(move, [], 0.4)
				var sunk := _sunk(view, leg)
				_check(sunk < 0.03, "%s, %s : un pied s'enfonce de %.2f m" % [kind, move, sunk])
		view.play_hurt()
		var hurt := _sunk(view, leg, 1)
		_check(view._rig.rotation.x > 0.02, "%s : touché, il ne recule pas le buste" % kind)
		_check(view._joints.size() > 0 or hurt < 0.03, "%s touché : un pied s'enfonce de %.2f m" % [kind, hurt])
		view.play_death()
		for frame in 240:
			view._process(1.0 / 60.0)
		_check(absf(absf(view._rig.rotation.x) - PI * 0.5) < 0.15, "%s mort : il ne finit pas couché" % kind)
		view.free()


## Fait jouer « frames » images et rend de combien un pied posé passe sous le sol, au pire (m).
func _sunk(view: BossView, leg: float, frames := 45) -> float:
	var worst := 0.0
	for frame in frames:
		view._process(1.0 / 30.0 if frames > 1 else 0.05)
		var reach := -INF
		for k in 2:
			if view._motion.planted[k]:
				reach = maxf(reach, view._legs[k].position.distance_to(view._motion.feet[k]))
		if reach > -INF:
			worst = maxf(worst, leg - reach)
	return worst


## Ce que lancent les boss et ce qu'ils laissent : tout ce que nomment les données existe, pièce et image.
func _things() -> void:
	for name: String in Moves.MOVES:
		var way := ZoneThings.way_of(Moves.MOVES[name])
		_check(way == "" or ZoneThings.THINGS.has(Moves.MOVES[name][way]),
				"%s : « %s » manque à zone_things.gd" % [name, Moves.MOVES[name].get(way, "")])
	for name: String in ZoneThings.THINGS:
		if ZoneThings.THINGS[name].has("piece"): # les autres sont faites de flammes ou de lumière
			var piece: String = ZoneThings.THINGS[name].piece
			_piece(name, piece, ZoneThings.THINGS[name].get("paint", piece.left(piece.rfind("_"))))
	for piece: String in LootView.WEAPONS.values() + LootView.SHIELDS:
		_piece("butin", piece, LootView.Body.piece(piece).surface_get_name(0))
	for kind: String in Catalog.KINDS:
		for drop: Array in Catalog.KINDS[kind].get("drops", []): # [sorte, objet, niveau, chance]
			_check(drop[0] != "weapon" or LootView.weapon_mesh(drop[1]) != null,
					"%s laisse « %s », qui n'a pas de modèle" % [kind, drop[1]])


func _piece(owner: String, piece: String, picture: String) -> void:
	_check(ResourceLoader.exists("res://assets/decor/corps/%s.res" % piece), "%s : pas de pièce « %s »" % [owner, piece])
	_check(ResourceLoader.exists("res://assets/decor/images/%s.res" % picture), "%s : pas d'image « %s »" % [owner, picture])


## En selle : le cavalier suit sa monture (il monte et descend avec elle, se lève au trot, se
## penche au galop), ses pieds restent près des étriers, et chaque allure a ses réglages.
func _riders() -> void:
	for pace: String in BeastMotion.GAITS:
		_check(pace == "bound" or BodyMotion.RIDE.has(pace), "en selle : pas de réglage pour l'allure « %s »" % pace)
	for key: String in BodyMotion.RIDE.walk:
		for pace: String in BodyMotion.RIDE:
			_check(BodyMotion.RIDE[pace].has(key), "en selle : « %s » manque à l'allure « %s »" % [key, pace])
	var beast := AnimalView.new()
	root.add_child(beast)
	beast.setup({"id": 4, "kind": "horse", "pos": Vector3.ZERO, "heading": 0.0, "speed": 0.0})
	beast.set_process(false)
	var rider := FighterView.new()
	root.add_child(rider)
	rider.setup({"id": 5, "weapon": "sword", "armor": 0, "look": "azur/uni/courte", "mount": "horse"})
	rider.set_process(false)
	rider.seat_of = beast.seat
	var leans := {}
	for speed: float in [0.0, 1.6, 4.5, 11.0]:
		beast._speed = speed
		rider._speed = speed
		var low := INF
		var high := -INF
		var lean := 0.0
		for frame in 240:
			beast._animate(1.0 / 60.0)
			rider._animate(1.0 / 60.0)
			if frame < 120:
				continue
			var hips: Node3D = rider._rig.hips
			low = minf(low, hips.position.y - float(beast.seat().rise))
			high = maxf(high, hips.position.y - float(beast.seat().rise))
			lean += rider._rig.chest.rotation.x / 120.0
			for i in 2:
				var ankle: Vector3 = rider._rig.ankles[i].global_position - rider._rig.global_position
				_check(ankle.y > -0.05 and ankle.y < 0.75 and absf(ankle.x) < 0.75,
						"en selle à %.1f m/s : le pied %d quitte l'étrier (%s)" % [speed, i, ankle])
		leans[speed] = lean
		_check(high - low < 0.12, "en selle à %.1f m/s : le cavalier décolle de %.2f m" % [speed, high - low])
		if speed == 4.5:
			_check(high - low > 0.02, "en selle au trot : le cavalier ne se lève pas")
	_check(leans[11.0] < leans[0.0] - 0.15, "en selle au galop : le cavalier ne se penche pas")
	beast.free()
	rider.free()
