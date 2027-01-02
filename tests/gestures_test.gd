extends SceneTree
## Mouvements du corps : chaque arme a sa tenue et ses coups, les mains et les pieds arrivent
## où la pose le dit, la main gauche reste sur le manche, l'arme hors du corps et du sol, les
## pieds posés ne glissent pas, une roulade ne traverse pas le sol, un grand saut ne court pas
## dans le vide.
## godot --headless --path . -s tests/gestures_test.gd

const ErrorCounter := preload("res://tests/error_counter.gd")
const Body := preload("res://src/view/body_parts.gd")
const BodyRig := preload("res://src/view/body_rig.gd")
const BodyPose := preload("res://src/view/body_pose.gd")
const BodyMotion := preload("res://src/view/body_motion.gd")
const Collapse := preload("res://src/view/collapse.gd")
const Gaits := preload("res://src/view/gaits.gd")
const Bearing := preload("res://src/view/bearing.gd")
const CreaturesView := preload("res://src/view/creatures_view.gd")
const Folk := preload("res://src/creatures/folk.gd")
const FolkLooks := preload("res://src/view/folk_looks.gd")
const FighterView := preload("res://src/view/fighter_view.gd")
const CombatAnim := preload("res://src/view/combat_anim.gd")
const Gestures := preload("res://src/view/gestures.gd")
const Rules := preload("res://src/game/rules.gd")
const AnimalView := preload("res://src/view/animal_view.gd")
const BossView := preload("res://src/view/boss_view.gd")
const BossMotion := preload("res://src/view/boss_motion.gd")
const BossGestures := preload("res://src/view/boss_gestures.gd")
const BossPath := preload("res://src/view/boss_path.gd")
const BossFlex := preload("res://src/view/boss_flex.gd")
const Hinges := preload("res://src/view/hinges.gd")
const BossStrength := preload("res://src/creatures/boss_strength.gd")
const Catalog := preload("res://src/creatures/creature_catalog.gd")
const Moves := preload("res://src/creatures/boss_catalog.gd")
const ZoneThings := preload("res://src/view/zone_things.gd")
const LootView := preload("res://src/view/loot_view.gd")
const BeastMotion := preload("res://src/view/beast_motion.gd")
const CaveBeastView := preload("res://src/view/cave_beast_view.gd")
const DragonView := preload("res://src/view/dragon_view.gd")
const DragonGestures := preload("res://src/view/dragon_gestures.gd")
const DragonLimbs := preload("res://src/view/dragon_limbs.gd")
const DragonMotion := preload("res://src/view/dragon_motion.gd")
const Dragon := preload("res://src/world/dragon_catalog.gd")
const DragonFlight := preload("res://src/world/dragon_flight.gd")
const DragonLips := preload("res://src/audio/dragon_lips.gd")
const Sounds := preload("res://src/audio/sound_catalog.gd")
const Footing := preload("res://src/view/footing.gd")
const Slumber := preload("res://src/view/slumber.gd")
const Days := preload("res://src/creatures/routine_catalog.gd")
const ThroneHall := preload("res://src/world/throne_hall.gd")

const TOE_UP := 0.26 ## un pied avant qui se pose ne lève pas sa pointe davantage au-dessus du sol (rad)
const NEAR := 0.03 ## écart permis entre une main ou un pied et son but (m)
const ZONE := {"shape": "circle", "pos": Vector3.ZERO, "dir": Vector2(0, -1), "angle": 0.0, "radius": 3.0, "inner": 0.0,
		"length": 3.0, "width": 2.0} ## une zone d'attaque (boss_moves.zones_for)

## Tenues essayées par _held() : ce que fait le corps, et s'il est sur ses gardes ou pare.
const STANCES := {
	"au repos": {}, "en marche": {"speed": 3.0}, "en course": {"speed": 7.5}, "accroupi": {"crouched": true},
	"accroupi, en marche": {"crouched": true, "speed": 2.0}, "en garde": {"ready": true},
	"accroupi, en garde": {"crouched": true, "ready": true}, "en parade": {"ready": true, "guard": true},
}
const IN_BODY := 0.12 ## longueur d'arme permise contre le ventre (m)
const ONE_EDGED: Array[String] = ["cutlass", "leech_blade"] ## lames à un seul tranchant, vers +x dans leur maille
const EDGE_AT: Array[float] = [0.5, 0.65, 0.8, 0.9] ## où leur fil est vérifié, de la main (0) à la pointe (1)
const EDGE_BAND := 0.2 ## largeur du bord mesuré, en part de la lame
const EDGE_GAP := 0.02 ## mètre : un vide plus large que ça sépare la lame du bout de son crochet
const ELBOW_STEP := 0.26 ## chemin d'un coude en une image d'un coup à deux mains (m)
const NECK := 0.13 ## au-dessus des épaules, un coude reste au moins à cette distance de l'axe du corps (m)
const BEHIND := Vector2(0.3, 0.2) ## le haut d'un bras ne pointe pas plus haut (y) et plus en arrière (z) que cela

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
	_gaits()
	_bearings()
	_turns()
	_slopes()
	_uphill_arms()
	await _floors()
	_held()
	_edges()
	_strikes()
	_roll()
	_leaps()
	_leaps_afar()
	_collapses()
	_killed_aloft()
	_killed_at_once()
	_dropped()
	_sleepers()
	_killed_going_to_bed()
	await _narrow_beds()
	_enthroned(0.0)
	_enthroned(5.3)
	_trails()
	_swaps()
	_wades()
	_beasts()
	_hoofs()
	_footholds()
	_no_dive()
	_fallen_beasts()
	_crawlers()
	_bosses()
	await _casts_stopped("troll_epaves", "wreck_anchor")
	_dragons()
	_things()
	_riders()
	_mounted_hafts()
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


## Chaque allure (gaits.gd) : son modèle existe, le pied posé ne glisse pas, la jambe atteint son appui,
## la tête ne tombe pas entre les genoux et rien ne saute d'une image à l'autre.
func _gaits() -> void:
	var worn: Array[String] = []
	for kind: String in Folk.LOOKS:
		for look: Dictionary in Folk.of(kind):
			worn.append(look.model)
	for model: String in Gaits.GAITS:
		_check(model in worn, "allure « %s » : personne ne la porte (folk.gd)" % model)
		for key: String in Gaits.GAITS[model]:
			_check(Gaits.PLAIN.has(key), "allure « %s » : « %s » n'existe pas dans PLAIN" % [model, key])
		for speed: float in [0.0, 1.6, 5.0, 8.0]:
			var what := "allure « %s » à %.1f m/s" % [model, speed]
			var motion := BodyMotion.new()
			motion.manner = Gaits.of(model)
			var pose := BodyPose.new()
			var last: Array[Vector3] = []
			var feet: Array[Vector3] = [Vector3.ZERO, Vector3.ZERO]
			for frame in 150:
				motion.advance(1.0 / 60.0, {"velocity": Vector3(0, 0, -speed)})
				motion.fill(pose)
				_rig.pose(pose)
				var now := _joints()
				if frame > 60:
					for i in 2:
						var ankle: Vector3 = pose.feet[i] + BodyRig.turn(pose.foot_turn[i]) * Vector3(0, Body.ANKLE_HEIGHT, 0)
						var gap := _rig.ankles[i].global_position.distance_to(ankle)
						_check(gap < NEAR, "%s : pied %d à %.2f m de son appui" % [what, i, gap])
						_check(pose.feet[i].y > -0.01, "%s : pied %d sous le sol" % [what, i])
						if speed > 0.0 and pose.feet[i].y < 0.001 and feet[i].y < 0.001:
							var slid := absf(pose.feet[i].z - feet[i].z - speed / 60.0)
							_check(slid < 0.006, "%s : le pied posé %d glisse de %.3f m" % [what, i, slid])
					for i in now.size():
						_check(now[i].distance_to(last[i]) < 0.36, "%s : articulation %d saute de %.2f m" % [what, i, now[i].distance_to(last[i])])
					_check(_rig.neck.global_position.y > 1.1, "%s : tête à %.2f m" % [what, _rig.neck.global_position.y])
				last = now
				feet = pose.feet.duplicate()


## Le maintien de chacun (bearing.gd), avec chacune de ses armes : ses bras arrivent où il le demande, aucune
## main ne saute, une lance ou un bâton ne passe pas sous le sol et n'y glisse pas quand il est posé, et il ne
## reste rien du maintien quand il se bat, dès le premier tir d'un archer que rien n'avait alerté.
func _bearings() -> void:
	for kind: String in Folk.LOOKS:
		for breed in Folk.of(kind).size():
			for weapon in FolkLooks.arms(kind, breed):
				var view := _resident(kind, {"breed": breed, "weapon": weapon})
				var who := "%s, %s" % [Folk.of(kind)[breed].model, weapon]
				for act: Array in [["à l'arrêt", 0.0, 13.0], ["en marche", 1.3, 3.0], ["en course", 6.0, 1.5], ["qui s'arrête", 0.0, 2.0]]:
					_carries_on(view, "maintien « %s » %s" % [who, act[0]], act[1], act[2])
				if not FolkLooks.of(Folk.of(kind)[breed].model).get("weapons", {}).has(weapon):
					_check(_leftover(view, [1]) < 0.01, "maintien « %s » : fait pour son arme à lui, pas pour celle-ci" % who)
				if Catalog.RANGED.get(weapon, {}).get("draw", 0.0) > 0.0:
					_first_shot(view, who)
				view.anim._alert = 9.0
				for frame in 40:
					view._animate(1.0 / 30.0)
				_check(_leftover(view) < 0.01, "maintien « %s » : il en garde quelque chose en se battant" % who)
				view.free()


## Un archer que rien n'a alerté bande son arc, en plein dans son geste à lui : il lâche tout pour tirer.
func _first_shot(view: FighterView, who: String) -> void:
	var bearing: Variant = view.get("_bearing")
	if bearing != null:
		bearing._clock = -bearing._late
	for frame in 43: # une seconde de son geste, puis à peine de quoi le lâcher (Bearing.BLEND)
		view.anim.draw = -1.0 if frame < 30 else Rules.draw_power((frame - 30) / 30.0)
		view._animate(1.0 / 30.0)
	_check(_leftover(view) < 0.01, "maintien « %s » : il en garde quelque chose à son premier tir" % who)
	view.anim.draw = -1.0


## Ce que ses mains (0 gauche, 1 droite) gardent de son maintien (m) : l'écart avec la même pose, sans lui.
func _leftover(view: FighterView, sides := [0, 1]) -> float:
	var hands := view._pose.hands.duplicate()
	var bearing: Variant = view.get("_bearing")
	view.set("_bearing", null)
	view._animate(0.0)
	view.set("_bearing", bearing)
	return sides.map(func(i: int) -> float: return hands[i].distance_to(view._pose.hands[i])).max()


func _carries_on(view: FighterView, what: String, speed: float, seconds: float) -> void:
	view._speed = speed
	var last: Array[Vector3] = []
	var foot := Vector3.UP
	for frame in int(seconds * 30.0):
		view._animate(1.0 / 30.0)
		var trunk := view._rig.chest.transform
		var hands: Array[Vector3] = []
		for i in 2:
			hands.append(view._rig.arms[i].transform * view._rig.elbows[i].transform * view._rig.wrists[i].position)
			if i == 1 or view._pose.grip_k == 0.0:
				var gap := hands[i].distance_to(view._pose.hands[i])
				_check(gap < NEAR, "%s : main %d à %.2f m de là où elle doit être" % [what, i, gap])
			_check(last.is_empty() or hands[i].distance_to(last[i]) < 0.16 + speed * 0.015, "%s : main %d saute" % [what, i])
		last = hands
		var end := trunk * view._rig.arms[1].transform * view._rig.elbows[1].transform * view._rig.hand.transform * Vector3(0, 0, view._butt)
		_check(end.y > -0.02, "%s : l'arme passe à %.2f m sous le sol" % [what, -end.y])
		if frame > 20 and end.y < 0.005 and foot.y < 0.005: # posé au sol, il y reste
			var slid := absf(end.z - foot.z - speed / view.scale.y / 30.0)
			_check(slid < 0.02, "%s : le bout posé glisse de %.3f m" % [what, slid])
		foot = end


## Tourner sur place : un pied posé ne glisse pas, l'autre se lève seul pour se remettre droit, et
## tous deux finissent sous le corps.
func _turns() -> void:
	for on_guard: bool in [false, true]:
		for turn: float in [0.8, -2.5, 5.0]:
			var what := "tourner sur place à %.1f rad/s%s" % [turn, ", en garde" if on_guard else ""]
			var motion := BodyMotion.new()
			var pose := BodyPose.new()
			motion.want_ready = on_guard
			var heading := 0.0
			var last: Array[Vector3] = [Vector3.ZERO, Vector3.ZERO]
			var lifted: Array[bool] = [false, false]
			var steps := 0
			for frame in 240:
				var now := turn if frame >= 60 and frame < 180 else 0.0
				heading += now / 60.0
				motion.advance(1.0 / 60.0, {"turn": now})
				motion.fill(pose)
				motion.stand(pose)
				_rig.pose(pose)
				var up := 0
				for i in 2:
					var at := pose.feet[i].rotated(Vector3.UP, heading)
					var slid := Vector2(at.x - last[i].x, at.z - last[i].z).length()
					last[i] = at
					var lifting := motion._pivot_step[i] >= 0.0
					up += int(lifting)
					if frame > 60 and not lifting and not lifted[i]:
						_check(slid < 0.002, "%s : le pied posé %d glisse de %.0f mm" % [what, i, slid * 1000.0])
					lifted[i] = lifting
					var ankle: Vector3 = pose.feet[i] + BodyRig.turn(pose.foot_turn[i]) * Vector3(0, Body.ANKLE_HEIGHT, 0)
					_check(_rig.ankles[i].global_position.distance_to(ankle) < NEAR, "%s : pied %d hors de portée" % [what, i])
					_check(absf(motion._pivot[i]) < 1.05, "%s : pied %d de travers de %.1f rad" % [what, i, motion._pivot[i]])
				_check(up <= 1, "%s : les deux pieds en l'air" % what)
				steps += up
			_check(steps > 0, "%s : il ne fait aucun pas" % what)
	# Quelqu'un se tourne vers moi, sur une côte : ses pieds suivent, un pas à la fois, et s'y posent.
	Footing.ground = func(_x: float, z: float) -> float: return z * 0.3
	var guard := _resident("castle_guard")
	for frame in 10:
		guard._process(1.0 / 60.0)
	var stepped := false
	for frame in 60:
		guard.look_toward(Vector3(3, 0, 3))
		guard._process(1.0 / 60.0)
		stepped = stepped or guard._motion._pivot_step[0] >= 0.0 or guard._motion._pivot_step[1] >= 0.0
	_check(absf(guard._turn) > 0.5 and stepped, "il se tourne vers moi d'un bloc, sans bouger les pieds")
	_check(absf(guard._slope.y - 0.3 * cos(guard._turn)) < 0.02, "tourné vers moi, il lit la pente comme s'il regardait ailleurs")
	guard.free()
	Footing.ground = Callable()


## Sur une côte, à l'arrêt, en marche ou en course : la semelle est posée dessus, jamais dessous, et la jambe l'atteint.
func _slopes() -> void:
	for degrees: float in [10.0, 28.0]:
		var tilt := tan(deg_to_rad(degrees))
		for way: Vector2 in [Vector2(0, -1), Vector2(0, 1), Vector2(1, 0), Vector2(-0.7, 0.7)]: # vers où ça monte
			for speed: float in [0.0, 2.0, 5.0]:
				var what := "pente de %.0f degrés vers %s, %.0f m/s" % [degrees, way, speed]
				var motion := BodyMotion.new()
				var pose := BodyPose.new()
				var rise := Vector3(way.x * tilt, way.y * tilt, 0.0)
				for frame in 100:
					motion.advance(1.0 / 60.0, {"velocity": Vector3(0, 0, -speed), "slope": rise})
					motion.fill(pose)
					motion.stand(pose)
					_rig.pose(pose)
					if frame < 40:
						continue
					for i in 2:
						var foot := BodyRig.turn(pose.foot_turn[i])
						for sole: Vector3 in [Vector3(0, 0, -0.12), Vector3(0, 0, 0.05)]: # pointe et talon
							var at: Vector3 = pose.feet[i] + foot * sole
							var over := at.y - (rise.x * at.x + rise.y * at.z)
							_check(over > -0.025, "%s : pied %d à %.0f mm sous la pente" % [what, i, -over * 1000.0])
							if speed == 0.0:
								_check(over < 0.06, "%s : pied %d à %.0f mm au-dessus" % [what, i, over * 1000.0])
						var gap := _rig.ankles[i].global_position.distance_to(pose.feet[i] + foot * Vector3(0, Body.ANKLE_HEIGHT, 0))
						_check(gap < NEAR * 1.5, "%s : pied %d hors de portée de %.0f mm" % [what, i, gap * 1000.0])


## En pente, le buste descend et les bras avec lui : vus de lui, ils n'ont pas bougé. Seule une arme portée
## debout (« planted ») cherche le sol ; un arc, lui, ne glisse pas dans la main.
func _uphill_arms() -> void:
	for weapon: String in Gestures.CARRY:
		if FighterView.stands(weapon):
			_check((Gestures.CARRY[weapon].rest[1] as Vector3).normalized().y > 0.9 and not CombatAnim.is_ranged(weapon),
					"« %s » : seule une arme portée debout touche le sol" % weapon)
	var motion := BodyMotion.new()
	for frame in 60:
		motion.advance(1.0 / 60.0, {"slope": Vector3(0.1, 0.5, 0.0)})
	var pose := BodyPose.new()
	motion.fill(pose)
	var before := pose.hands.duplicate()
	motion.stand(pose)
	_check(pose.hips_at.y < -0.05, "en pente, le bassin descend")
	for i in 2:
		_check(before[i].distance_to(pose.hands[i]) < 0.001, "en pente, la main %d descend deux fois" % i)
	for tilt: float in [-0.5, 0.5]:
		Footing.ground = func(_x: float, z: float) -> float: return z * tilt
		var view := _fighter({"id": 1, "weapon": "bow"})
		view.anim.draw = 0.9
		for frame in 60:
			view._process(1.0 / 60.0)
		_check(view._pose.slide == 0.0, "arc bandé en pente : il glisse de %.2f m dans la main" % view._pose.slide)
		view.free()
		Footing.ground = Callable()


## Sur un plancher, à dix centimètres du relief, les pieds restent dessus ; sur le relief nu, ils en suivent
## la pente, même si sa collision s'en écarte un peu.
func _floors() -> void:
	const TILT := 0.36
	Footing.ground = func(x: float, z: float) -> float: return 0.0 if x < 50.0 else -z * TILT
	var slope := Basis(Vector3.RIGHT, atan(TILT))
	var solid := Node3D.new()
	root.add_child(solid)
	for floor_: Array in [[Vector3(0, 0.10 - 0.5, 0), Basis.IDENTITY], [Vector3(100, 0.025, 0) - slope.y * 0.5, slope]]:
		var body := StaticBody3D.new()
		var shape := CollisionShape3D.new()
		shape.shape = BoxShape3D.new()
		shape.shape.size = Vector3(8, 1, 8)
		body.collision_layer = Footing.FLOORS
		body.add_child(shape)
		solid.add_child(body)
		body.transform = Transform3D(floor_[1], floor_[0])
	for frame in 3:
		await physics_frame
	var indoors := _fighter({"id": 1, "pos": Vector3(0, 0.10, 0)})
	var outdoors := _fighter({"id": 1, "pos": Vector3(100, 0, 0)})
	for frame in 40:
		indoors._process(1.0 / 60.0)
		outdoors._process(1.0 / 60.0)
	for i in 2:
		_check(indoors._pose.feet[i].y > -0.005, "dans une maison, le pied %d passe à %.2f m sous le plancher" % [i, -indoors._pose.feet[i].y])
	_check(absf(outdoors._motion.rise_at(Vector3(0, 0, 1)) + TILT) < 0.02, "dehors, les pieds ne suivent plus la pente")
	for node: Node in [indoors, outdoors, solid]:
		node.free()
	Footing.ground = Callable()


## Où est l'arme que tient _rig, « box » étant la boîte de sa maille : { low : son point le plus
## bas (m), inside : longueur dans le torse ou la tête (m) }.
func _weapon_at(box: AABB) -> Dictionary:
	var hold := _rig.hand.global_transform
	var into := _rig.chest.global_transform.affine_inverse()
	var low := INF
	var inside := 0.0
	for k in 41:
		var at := hold * Vector3(0, 0, lerpf(box.position.z, box.end.z, k / 40.0))
		low = minf(low, at.y)
		var c := into * at
		var torso := c.y > 0.80 and c.y < 1.48 and pow(c.x / 0.21, 2.0) + pow(c.z / 0.155, 2.0) < 1.0
		if torso or (c.y >= 1.48 and c.distance_to(Vector3(0, 1.62, -0.03)) < 0.15):
			inside += box.size.z / 40.0
	return {"low": low, "inside": inside}


## Chaque arme de mêlée, dans chaque tenue : ni dans le corps, ni dans le sol.
func _held() -> void:
	for weapon: String in _carried():
		if CombatAnim.is_ranged(weapon) or Rules.is_weaponless(weapon) or weapon == "fists":
			continue
		var box := LootView.weapon_mesh(weapon).get_aabb()
		for name: String in STANCES:
			var stance: Dictionary = STANCES[name]
			var anim := CombatAnim.new()
			var motion := BodyMotion.new()
			var pose := BodyPose.new()
			anim.equip(weapon)
			anim.guard = stance.get("guard", false)
			motion.want_ready = stance.get("ready", false)
			var now := {"velocity": Vector3(0, 0, -float(stance.get("speed", 0.0))), "crouched": stance.get("crouched", false)}
			for frame in 80:
				anim.advance(1.0 / 60.0)
				motion.advance(1.0 / 60.0, now)
				motion.fill(pose)
				anim.apply(pose, motion)
				_rig.pose(pose)
				if frame < 40:
					continue
				var at := _weapon_at(box)
				_check(at.low > -0.03, "%s %s : dans le sol de %.2f m" % [weapon, name, -at.low])
				_check(at.inside < IN_BODY, "%s %s : %.2f m dans le corps" % [weapon, name, at.inside])


## Une lame à un seul tranchant : son fil, le côté mince, est vers +x, qui mène les coups ; son dos, épais, de
## l'autre. Vérifié à plusieurs hauteurs, car une pointe peut se rejeter en arrière (sabre). Un bec crochu
## (lame-sangsue) y est coupé deux fois : la lame est le plus large des morceaux, l'autre est le bout du crochet.
func _edges() -> void:
	for weapon in ONE_EDGED:
		var mesh := LootView.weapon_mesh(weapon)
		var faces := mesh.get_faces()
		var tip := mesh.get_aabb().position.z
		for share: float in EDGE_AT:
			var cut := _widest(_slice(faces, tip * share))
			var wide: Vector2 = cut.reduce(func(at: Vector2, p: Vector2) -> Vector2:
					return Vector2(minf(at.x, p.x), maxf(at.y, p.x)), Vector2(INF, -INF))
			var thick := [0.0, 0.0] # du côté -x, du côté +x : la plus grande épaisseur près du bord
			for p: Vector2 in cut:
				for side in 2:
					if absf(p.x - wide[side]) < (wide.y - wide.x) * EDGE_BAND:
						thick[side] = maxf(thick[side], absf(p.y))
			_check(thick[1] < thick[0] * 0.75, "%s, à %.2f de la pointe : fil de %.1f mm, dos de %.1f mm (lame à l'envers ?)" % [
					weapon, share, thick[1] * 2000.0, thick[0] * 2000.0])


## Le plus large morceau d'une coupe : deux morceaux sont séparés par un vide de plus de EDGE_GAP mètre selon x.
func _widest(cut: Array[Vector2]) -> Array[Vector2]:
	cut.sort_custom(func(a: Vector2, b: Vector2) -> bool: return a.x < b.x)
	var best: Array[Vector2] = []
	var first := 0
	for k in cut.size():
		if k + 1 < cut.size() and cut[k + 1].x - cut[k].x < EDGE_GAP:
			continue
		var piece := cut.slice(first, k + 1)
		if best.is_empty() or piece[-1].x - piece[0].x > best[-1].x - best[0].x:
			best = piece
		first = k + 1
	return best


## Points (x, y) où un plan z = at coupe une maille.
func _slice(faces: PackedVector3Array, at: float) -> Array[Vector2]:
	var out: Array[Vector2] = []
	for k in faces.size():
		var a := faces[k]
		@warning_ignore("integer_division")
		var b := faces[k / 3 * 3 + (k + 1) % 3]
		if (a.z - at) * (b.z - at) < 0.0:
			var p := a.lerp(b, (at - a.z) / (b.z - a.z))
			out.append(Vector2(p.x, p.y))
	return out


## Chaque coup de chaque arme : la main droite suit le geste, la gauche reste sur le manche,
## l'arme ne traverse ni le corps ni le sol, et le tranchant va devant à l'impact. Aucun coude ne passe
## derrière la tête ni à travers le cou, et ceux d'une arme à deux mains ne sautent pas.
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
			motion.want_ready = turn_of > 0 # le second geste suit toujours un premier : il part de la garde
			for n in 30:
				motion.advance(1.0 / 60.0, {})
			var windup: float = Rules.WEAPONS[weapon].windup
			var steps := ceili((windup + Rules.RECOVERY) * 60.0) + 2
			var box := AABB() if weapon == "fists" else LootView.weapon_mesh(weapon).get_aabb()
			var blade := Vector3.INF
			var elbows := [Vector3.INF, Vector3.INF]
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
				for i in 2:
					var arm := -_rig.arms[i].basis.y # vers où va le haut du bras, vu du buste
					var elbow := _rig.arms[i].transform * _rig.elbows[i].position
					_check(arm.y < BEHIND.x or arm.z < BEHIND.y, "%s : coude %d derrière la tête" % [what, i])
					_check(elbow.y < Body.SHOULDER.y or Vector2(elbow.x, elbow.z).length() > NECK, "%s : coude %d dans le cou" % [what, i])
					if held.has("grip") and elbows[i] != Vector3.INF:
						var far: float = elbow.distance_to(elbows[i])
						_check(far < ELBOW_STEP, "%s : le coude %d saute de %.2f m" % [what, i, far])
					elbows[i] = elbow
				if weapon == "fists":
					continue
				var at := _weapon_at(box)
				_check(at.low > -0.03, "%s : dans le sol de %.2f m" % [what, -at.low])
				_check(at.inside < IN_BODY, "%s : %.2f m dans le corps" % [what, at.inside])
				var hold := _rig.hand.global_transform
				var now := hold * Vector3(0, 0, box.position.z * 0.8)
				if n == floori(windup * 60.0) - 1 and not move.get("flat", false):
					var edge: Vector3 = held.get("edge", Vector3.RIGHT)
					var ahead := (hold.basis * edge).normalized().dot((now - blade).normalized())
					# Un fil selon X a deux tranchants, sauf ONE_EDGED ; les autres n'en ont qu'un.
					ahead = absf(ahead) if edge == Vector3.RIGHT and not weapon in ONE_EDGED else ahead
					_check(ahead > 0.7, "%s : le tranchant n'est pas devant (%.2f)" % [what, ahead])
				blade = now
				if pose.grip_k < 0.999 or not (move.has("grip") and held.has("grip")):
					continue
				# Deux mains : le poing gauche est sur la droite que fait le manche.
				var haft: Vector3 = (_rig.chest.global_transform.basis * pose.fist_axis).normalized()
				var left := _rig.wrists[0].global_position - wrist
				var off := (left - haft * left.dot(haft)).length()
				_check(off < NEAR, "%s : main gauche à %.2f m du manche" % [what, off])
			_check(anim.attack < 0.0, "%s : le coup %d ne finit pas" % [weapon, turn_of])


## Le grand saut de _rig, départ à « speed » m/s ; « seen » reçoit (temps, hauteur, pose) à
## chaque image, jusqu'à une demi-seconde après la réception.
func _leap_of(motion: BodyMotion, speed: float, seen: Callable) -> void:
	var pose := BodyPose.new()
	for frame in 60:
		motion.advance(1.0 / 60.0, {"velocity": Vector3(0, 0, -speed)})
	var t := 0.0
	var before := 0.0
	while t < Rules.jump_seconds() + 0.6:
		t += 1.0 / 60.0
		var height := maxf(Rules.jump_up() * t - 0.5 * float(Rules.JUMP.gravity) * t * t, 0.0)
		var up := height > 0.0
		motion.advance(1.0 / 60.0, {"velocity": Vector3(0, 0, -(float(Rules.JUMP.speed) if up and speed > 0.0 else speed)),
				"leaping": up, "fall": (before - height) * 60.0})
		before = height
		motion.fill(pose)
		_rig.pose(pose)
		seen.call(t, height, pose)


## Le grand saut : le corps passe d'une pose à l'autre sans à-coup, les pieds arrivent où elle
## le dit et jamais sous le sol, et la réception fléchit bien plus que celle d'un petit saut.
func _leaps() -> void:
	for speed: float in [0.0, 7.5]:
		for start: float in [0.0, 0.5]: # d'un pied, puis de l'autre
			var motion := BodyMotion.new()
			motion.phase = start
			var last := {}
			var low := [INF]
			var what := "saut à %.1f m/s" % speed
			_leap_of(motion, speed, func(t: float, height: float, pose: BodyPose) -> void:
				for i in 2:
					var foot := BodyRig.turn(pose.foot_turn[i])
					var ankle: Vector3 = pose.feet[i] + foot * Vector3(0, Body.ANKLE_HEIGHT, 0)
					var gap := _rig.ankles[i].global_position.distance_to(ankle)
					_check(gap < NEAR, "%s, %.2f s : pied %d à %.2f m de son appui" % [what, t, i, gap])
					_check(pose.feet[i].y + height > -0.01, "%s, %.2f s : pied %d sous le sol" % [what, t, i])
					if height > 0.3 and last.has(i):
						var hop: float = pose.feet[i].distance_to(last[i])
						_check(hop < 0.15, "%s, %.2f s : pied %d saute de %.2f m" % [what, t, i, hop]) # 9 m/s : l'allure de la course
					last[i] = pose.feet[i]
				if height <= 0.0:
					low[0] = minf(low[0], pose.hips_at.y))
			_check(motion.leap == 0.0, "%s : encore en l'air après la réception" % what)
			_check(low[0] < -float(BodyMotion.LAND.drop[0]) - 0.08, "%s : réception à peine fléchie (%.2f m)" % [what, low[0]])


## Un autre combattant, dont on reçoit une nouvelle toutes les quelques images : il est en l'air
## pour de bon du départ à la réception, même au sommet où il ne monte ni ne tombe ; sur un toit,
## il se repose avant la fin du saut compté par le serveur ; et quand il repart, plus tard, le
## saut est bien oublié. Nouvelles régulières, perdues, irrégulières, en retard ou répétées.
func _leaps_afar() -> void:
	for roof: float in [0.0, 1.5, 3.0, 4.5]:
		for after: float in [0.0, 5.0]: # puis il reste là, ou il court
			for news: Dictionary in [{}, {"lost": 5}, {"every": [2, 4]}, {"every": [4, 2]}]:
				_leap_afar(roof, after, news)
	for shift in 6: # une place vieille de 50 ms, juste avant ou après le sommet
		_leap_afar(0.0, 5.0, {"late": 0.60 + 0.05 * shift})
		_leap_afar(3.0, 5.0, {"late": 0.60 + 0.05 * shift, "twice": true})
	for slope: float in [0.12, -0.12]: # un robot suit le relief pendant son saut
		_leap_afar(0.0, 5.0, {"slope": slope})
		_leap_afar(0.0, 5.0, {"slope": slope, "every": [2, 4]})


## news : every, images entre deux nouvelles ; lost, une sur tant se perd ; late, celle qui part à
## cet instant (s) dit une place vieille de 50 ms, ou la même qu'avant si « twice » ; slope, le sol
## qui monte sous lui après le sommet (m par m).
func _leap_afar(roof: float, after: float, news: Dictionary) -> void:
	var what := "saut vu de loin (toit à %.1f m, puis %.0f m/s, %s)" % [roof, after, news]
	var view := _fighter({"weapon": "sword"})
	var g: float = Rules.JUMP.gravity
	var land := (Rules.jump_up() + sqrt(Rules.jump_up() * Rules.jump_up() - 2.0 * g * roof)) / g
	var every: Array = news.get("every", [6])
	var place := func(t: float) -> Vector3:
		var ground: float = 9.0 * maxf(minf(t, land) - Rules.jump_seconds() * 0.5, 0.0) * float(news.get("slope", 0.0))
		var up := Rules.jump_up() * t - 0.5 * g * t * t if t < land else roof
		return Vector3(0, ground + (up if t > 0.0 else 0.0), -9.0 * (minf(t, land) + 1.0) - after * maxf(t - land, 0.0))
	var info := {}
	var told := 0
	var next := 0
	for frame in 260:
		var t := (frame - 60) / 60.0
		if frame == next:
			told += 1
			next += int(every[told % every.size()])
			if not news.has("lost") or told % int(news.lost) != 0:
				var late: bool = news.has("late") and absf(t - float(news.late)) < 0.05
				var pos: Vector3 = place.call(t - 0.05 if late else t)
				info = {"weapon": "sword", "speed": 9.0 if t < land else after, "leap": t > 0.0 and t < Rules.jump_seconds(),
						"pos": info.pos if late and news.has("twice") else pos}
		view.apply(info) # la même nouvelle sert à plusieurs images
		view._process(1.0 / 60.0)
		var shown := t - view.delay
		if shown > 0.2 and shown < land - 0.2:
			_check(view._motion.leap == 1.0, "%s : il court dans le vide à %.1f m" % [what, view.position.y])
			_check(view._motion.land_left == 0.0, "%s : il se reçoit en l'air" % what)
		elif shown > land + 0.3:
			_check(view._motion.leap == 0.0, "%s : encore en l'air %.2f s après la réception" % [what, shown - land])
	view.apply({"weapon": "sword", "speed": 0.0, "pos": view.position, "heading": 0.6, "leap": false})
	for frame in 20:
		view._process(1.0 / 60.0)
		_check(view._motion.leap == 0.0, "%s : il saute encore en se retournant" % what)
	view.free()


## Un combattant que l'essai fait vivre image par image.
func _fighter(info: Dictionary) -> FighterView:
	var view := FighterView.new()
	root.add_child(view)
	view.set_process(false)
	view.setup(info)
	return view


func _resident(kind: String, info := {}) -> FighterView:
	var stats: Dictionary = Catalog.KINDS[kind]
	var view: FighterView = CreaturesView.make(kind)
	root.add_child(view)
	view.set_process(false)
	view.setup({"id": 1, "kind": kind, "weapon": stats.get("archer", stats.get("weapon", "fists")),
			"armor": stats.get("armor", 0), "shield": stats.get("shield", 0)}.merged(info, true))
	return view


## Mort : de quelque côté qu'il tombe, à l'arrêt ou en pleine course, rien ne passe sous le sol, aucun
## membre ne saute d'un coup, et il finit couché, immobile.
func _collapses() -> void:
	for way: String in Collapse.WAYS:
		for flip: bool in [false, true]:
			for speed: float in [0.0, 6.0]:
				var what := "mort « %s »%s à %.0f m/s" % [way, " en miroir" if flip else "", speed]
				var motion := BodyMotion.new()
				for frame in 40:
					motion.advance(1.0 / 60.0, {"velocity": Vector3(0, 0, -speed)})
				var pose := BodyPose.new()
				motion.fill(pose)
				_rig.pose(pose)
				var fall := Collapse.new()
				fall.start(way, pose, flip)
				var last := _joints()
				var head := _rig.neck.global_basis.get_rotation_quaternion()
				for frame in int(Collapse.SECONDS * 60.0) + 30:
					fall.fill(pose, frame / 60.0)
					_rig.pose(pose)
					var now := _joints()
					var turned := head.angle_to(_rig.neck.global_basis.get_rotation_quaternion())
					_check(turned < 0.3, "%s, %.2f s : la tête bascule de %.0f degrés d'un coup" % [what, frame / 60.0, rad_to_deg(turned)])
					head = _rig.neck.global_basis.get_rotation_quaternion()
					for i in now.size():
						_check(now[i].y > -0.05, "%s, %.2f s : articulation %d à %.2f m sous le sol" % [what, frame / 60.0, i, -now[i].y])
						var hop := now[i].distance_to(last[i])
						_check(hop < 0.20, "%s, %.2f s : articulation %d saute de %.2f m" % [what, frame / 60.0, i, hop])
						_check(frame < Collapse.SECONDS * 60.0 or hop < 0.0001, "%s : articulation %d bouge encore à la fin" % [what, i])
					last = now
				_check(_rig.chest.global_basis.y.y < 0.35, "%s : il ne finit pas couché" % what)
				_check((_rig.head.global_transform * Vector3(0, 1.62, 0)).y < 0.3, "%s : sa tête ne repose pas" % what)


## Où sont ses articulations : épaules, coudes, poignets, hanches, genoux, chevilles, puis le cou et le
## sommet du crâne.
func _joints(rig := _rig) -> Array[Vector3]:
	var out: Array[Vector3] = []
	for pair: Array[Node3D] in [rig.arms, rig.elbows, rig.wrists, rig.legs, rig.knees, rig.ankles]:
		for node in pair:
			out.append(node.global_position)
	out.append(rig.neck.global_position)
	out.append(rig.neck.global_transform * Vector3(0, 0.25, 0))
	return out


## Tué en plein saut, en montant comme en tombant, ou en selle : il tombe jusqu'au sol sans y arriver d'un
## coup, y finit couché, et aucun membre ne saute.
func _killed_aloft() -> void:
	Footing.ground = func(_x: float, _z: float) -> float: return 0.0
	for case: Array in [["en l'air", {"pos": Vector3(0, 4.0, 0)}, 0.0], ["en montant", {"pos": Vector3(0, 0.5, 0)}, 12.0],
			["en tombant", {"pos": Vector3(0, 2.0, 0)}, -9.0], ["en selle", {"mount": "horse"}, 0.0]]:
		for away: Vector3 in [Vector3(0, 0, -2), Vector3(0, 0, 2), Vector3(2, 0, 0)]:
			var what := "mort %s, frappé de %s" % [case[0], away]
			var view := _fighter(case[1])
			for frame in 40:
				view._process(1.0 / 60.0)
			var pose := BodyPose.new()
			pose.copy(view._pose)
			view.stand_in(view._rig.global_transform, pose, Vector3(0, case[2], 0), view.position + away)
			view.play_death()
			var before: float = view._rig.global_position.y
			var last := _joints(view._rig)
			for frame in 180:
				view._process(1.0 / 60.0)
				var now: float = view._rig.global_position.y
				_check(before - now < 0.25, "%s : il tombe de %.2f m d'un coup" % [what, before - now])
				var joints := _joints(view._rig)
				for i in joints.size():
					var hop := (joints[i] - last[i] - Vector3(0, now - before, 0)).length()
					_check(hop < 0.20, "%s, %.2f s : articulation %d saute de %.2f m" % [what, frame / 60.0, i, hop])
				last = joints
				before = now
			_check(absf(before) < 0.01 and last[-1].y < 0.35, "%s : il finit à %.2f m du sol, le crâne à %.2f m" % [what, before, last[-1].y])
			view.free()
	# Deux mètres au-dessus d'une côte : il se couche dessus, pas à plat.
	Footing.ground = func(_x: float, z: float) -> float: return z * 0.36
	for away: Vector3 in [Vector3(0, 0, -2), Vector3(0, 0, 2)]:
		var view := _fighter({"pos": Vector3(0, 2.0, 0)})
		view._process(1.0 / 60.0)
		view.kick("hit", view.position + away)
		view.play_death()
		for frame in 180:
			view._process(1.0 / 60.0)
		for at: Vector3 in _joints(view._rig):
			var high: float = (at.y - at.z * 0.36) / sqrt(1.0 + 0.36 * 0.36)
			_check(high > -0.1 and high < 0.45, "mort en l'air au-dessus d'une côte, frappé de %s : une articulation à %.2f m du sol" % [away, high])
		view.free()
	Footing.ground = Callable()
	# En boule, en pleine roulade : il se couche là où il roulait.
	for ticks: int in [6, 12, 18, 21]:
		var view := _fighter({})
		view._process(1.0 / 60.0)
		view.play_roll(Vector3.FORWARD)
		for frame in ticks:
			view._process(1.0 / 60.0)
		var waist: Vector3 = view._rig.hips.global_transform * Body.WAIST
		view.play_death()
		var foot := view._dead_foot() - waist
		_check(Vector2(foot.x, foot.z).length() < 0.5, "tué après %.2f s de roulade : son corps part à %.2f m" % [ticks / 60.0, Vector2(foot.x, foot.z).length()])
		view.free()


## Tué avant sa première image, ou à la place de mon personnage : il part d'une vraie pose, à sa hauteur.
func _killed_at_once() -> void:
	for info: Dictionary in [{}, {"mount": "horse"}]:
		for mine: bool in [false, true]:
			var what := "tué aussitôt%s%s" % [", en selle" if info.has("mount") else "", ", à ma place" if mine else ""]
			var view := _fighter(info)
			if mine:
				var motion := BodyMotion.new()
				for frame in 30:
					motion.advance(1.0 / 60.0, {"velocity": Vector3(0, 0, -5), "mounted": info.has("mount")})
				var pose := BodyPose.new()
				motion.fill(pose)
				view.stand_in(Transform3D(Basis.IDENTITY, Vector3(0, view._saddle, -0.4)), pose, Vector3(0, 0, -5), Vector3(0, 0, 2))
			var high: float = view._saddle
			view.play_death()
			view._process(1.0 / 60.0)
			var place := view._rig.transform * view._rig.hips.transform
			_check(place.origin.y + Body.WAIST.y > high + 0.6, "%s : sa taille est à %.2f m" % [what, place.origin.y + Body.WAIST.y])
			_check(not mine or view._rig.position.z < -0.4, "%s, en plein coup : il recule d'un coup" % what)
			var apart: float = view._rig.ankles[0].global_position.distance_to(view._rig.ankles[1].global_position)
			_check(apart > 0.12, "%s : ses jambes n'en font qu'une (%.2f m)" % [what, apart])
			_check(not mine or view._collapse._way == Collapse.WAYS.front, "%s, frappé de dos en courant : il tombe sur le ventre" % what)
			view.free()
	for asleep: int in 2: # avant et après sa première image
		for id: int in [1, 2]: # sur le côté, puis sur le dos
			var sleeper := _resident("farmer", {"id": id, "sleep": true})
			for frame in asleep:
				sleeper._process(1.0 / 60.0)
			sleeper.play_death()
			for frame in 60:
				sleeper._process(1.0 / 60.0)
				var skull := _joints(sleeper._rig)[-1].y
				_check(_waist(sleeper) < 0.3 and skull < 0.45, "tué dans son sommeil, il se redresse (taille %.2f m, crâne %.2f m)" % [_waist(sleeper), skull])
			sleeper.free()


## Ce que tenait un habitant lui tombe des mains quand il meurt : une seule chose par main, couchée au sol à
## côté de lui. À son poste, ce sont ses outils.
func _dropped() -> void:
	for place: String in ["", "forge", "shore"]:
		var view := _resident("villager", {"id": 1})
		for frame in 60:
			if place != "":
				view.work(place, 0.0, frame / 60.0, Vector3.ZERO)
			view._process(1.0 / 60.0)
		view.play_death()
		for frame in 90:
			view._process(1.0 / 60.0)
		var seen := [0, 0]
		var held: Array = [view._weapon_node, view._kept] + view._tools
		for i in held.size():
			if held[i] == null or not held[i].visible or held[i].mesh == null:
				continue
			seen[i % 2] += 1
			var box: AABB = held[i].global_transform * held[i].mesh.get_aabb()
			_check(absf(box.position.y) < 0.02 and box.size.y < 0.6, "tué à « %s » : ce qu'il tenait est de %.2f à %.2f m du sol" % [place, box.position.y, box.end.y])
		_check(seen == ([1, 0] if place == "shore" else [1, 1]), "tué à « %s » : %s objets à droite et à gauche" % [place, seen])
		view.free()


## Hauteur de sa taille.
func _waist(view: FighterView) -> float:
	return (view._rig.global_transform * view._rig.hips.transform * Body.WAIST).y


## Se coucher, dormir et se relever (slumber.gd), pour chacun de ceux qui ont un lit : aucune articulation
## ne passe sous le sol ni ne saute, il respire, ce qu'il tenait est au sol à côté de lui ; puis il se
## relève et le reprend, plus vite s'il s'enfuit.
func _sleepers() -> void:
	const STEP := 1.0 / 30.0
	for kind: String in Days.DAYS:
		for breed in Folk.of(kind).size():
			for id: int in [breed + 1, breed + 3]: # ses deux façons, d'un côté ou de l'autre
				var view := _resident(kind, {"id": id, "breed": breed})
				var who := "%s, dormeur %d" % [Folk.of(kind)[breed].model, id]
				for frame in 30:
					view._process(STEP)
				_check(not view._bedded, "%s : couché sans qu'on le lui dise" % who)
				var last := _joints(view._rig)
				view._sleeping = true
				var chest: Array[float] = [INF, -INF]
				for frame in 300:
					view._process(STEP)
					last = _settles(view, last, STEP, who)
					if frame >= 150: # un souffle dure 4,4 s
						chest = [minf(chest[0], last[-2].y), maxf(chest[1], last[-2].y)]
				_check(view._slumber.at == Slumber.SECONDS and _waist(view) < 0.3, "%s : pas couché (taille à %.2f m)" % [who, _waist(view)])
				_check(chest[1] - chest[0] > 0.004 and chest[1] - chest[0] < 0.05 or view._slumber._habit == "seat", "%s : son souffle le soulève de %.3f m" % [who, chest[1] - chest[0]])
				for held: MeshInstance3D in [view._kept, view._weapon_node]:
					if held != null and held.mesh != null:
						var box := held.global_transform * held.mesh.get_aabb()
						var aside := Vector2(box.get_center().x, box.get_center().z).length()
						_check(held.visible and absf(box.position.y) < 0.01 and aside > 0.4, "%s : ce qu'il tenait est à %.2f m du sol et %.2f m de lui" % [who, box.position.y, aside])
				var rushed := id > breed + 1
				view._sleeping = false
				view._speed = 5.0 if rushed else 0.0
				var up := 0.0
				while view._slumber.at > 0.0 and up < 4.0:
					view._process(STEP)
					last = _settles(view, last, STEP * (4.0 if rushed else 1.0), who + " qui se relève")
					up += STEP
				_check(up < (0.8 if rushed else 2.6), "%s : %.1f s pour se relever" % [who, up])
				_check(_waist(view) > 0.8 and view._weapon_node.transform.is_equal_approx(Transform3D.IDENTITY), "%s : relevé, il n'est pas debout, ses affaires en main" % who)
				view.free()


## Rien sous le sol, aucun saut d'une image à la suivante. Rend où sont ses articulations.
func _settles(view: FighterView, last: Array[Vector3], span: float, what: String) -> Array[Vector3]:
	var now := _joints(view._rig)
	for i in now.size():
		_check(now[i].y > 0.035, "%s, à %.2f : articulation %d à %.3f m du sol" % [what, view._slumber.at, i, now[i].y])
		_check(now[i].distance_to(last[i]) < 0.01 + 4.0 * span, "%s, à %.2f : articulation %d saute de %.2f m" % [what, view._slumber.at, i, now[i].distance_to(last[i])])
	return now


## Tué en se couchant, à genoux ou assis : il ne se relève pas pour mourir, et finit couché.
func _killed_going_to_bed() -> void:
	for id: int in [1, 2]:
		for until: float in [0.4, 0.8, 1.3, 1.7, 2.3]:
			var what := "tué en se couchant, à %.1f s" % until
			var view := _resident("villager", {"id": id})
			for frame in 30:
				view._process(1.0 / 60.0)
			view._sleeping = true
			while view._slumber.at < until:
				view._process(1.0 / 60.0)
			view.play_death()
			var last := _joints(view._rig)
			var low := _waist(view)
			for frame in 120:
				view._process(1.0 / 60.0)
				var now := _joints(view._rig)
				# Couché sur le flanc, sa taille est un peu plus haute qu'assis.
				_check(_waist(view) < low + 0.08, "%s : sa taille remonte de %.2f m" % [what, _waist(view) - low])
				low = minf(low, _waist(view))
				for i in now.size():
					_check(now[i].distance_to(last[i]) < 0.20, "%s : articulation %d saute de %.2f m" % [what, i, now[i].distance_to(last[i])])
				last = now
			_check(low < 0.3 and last[-1].y < 0.45, "%s : il finit la taille à %.2f m, le crâne à %.2f m" % [what, low, last[-1].y])
			view.free()


## Entre deux murs : il s'étend dans le sens où il a la place, et s'assoit s'il ne l'a nulle part.
func _narrow_beds() -> void:
	var walls := Node3D.new()
	root.add_child(walls)
	for wall: Array in [[Vector3(0, 1, 0.75), Vector3(8, 2, 0.1)], [Vector3(0, 1, -0.75), Vector3(8, 2, 0.1)], # un couloir en travers de son cap
			[Vector3(20.6, 1, 0), Vector3(0.1, 2, 8)], [Vector3(19.4, 1, 0), Vector3(0.1, 2, 8)], [Vector3(20, 1, 0.6), Vector3(8, 2, 0.1)], [Vector3(20, 1, -0.65), Vector3(8, 2, 0.1)]]: # un réduit
		var body := StaticBody3D.new()
		var shape := CollisionShape3D.new()
		shape.shape = BoxShape3D.new()
		shape.shape.size = wall[1]
		body.collision_layer = Footing.FLOORS
		body.add_child(shape)
		walls.add_child(body)
		body.position = wall[0]
	for frame in 3:
		await physics_frame
	for id: int in [1, 2, 3, 4]:
		for at: Vector3 in [Vector3.ZERO, Vector3(20, 0, 0)]:
			var view := _resident("farmer", {"id": id, "pos": at})
			view._sleeping = true
			for frame in 200:
				view._process(1.0 / 30.0)
			var closet := at != Vector3.ZERO
			for joint in _joints(view._rig):
				_check(absf(joint.z) < 0.72 and (not closet or absf(joint.x - at.x) < 0.6), "dormeur %d entre des murs : une articulation à %s, dans le mur" % [id, joint - at])
			_check(view._slumber.at == Slumber.SECONDS, "dormeur %d entre des murs : il ne se couche pas" % id)
			_check((_joints(view._rig)[-1].y > 0.6) == closet, "dormeur %d : %s" % [id, "dans un réduit, il ne s'assoit pas" if closet else "il a la place de s'étendre et reste assis"])
			view.free()
	walls.free()


## Le seigneur sur son trône : assis dans le siège dessiné, les pieds au sol et le bras sur l'accoudoir.
## Réveillé, il se lève et marche jusqu'où le serveur l'a mené : ses pieds posés ne glissent pas, aucun
## membre ne saute, et il arrive à sa place. after : à quelle vitesse il court, sitôt levé (m/s).
func _enthroned(after: float) -> void:
	const STEP := 1.0 / 60.0
	const HOME := -12.0
	var sleep: Dictionary = Catalog.KINDS.lord.sleep
	var info := {"id": 3, "kind": "lord", "weapon": "lordblade", "pos": Vector3(sleep.seat.x, 0, sleep.seat.y), "heading": PI, "wake": 0.0}
	var lord := _resident("lord", info)
	lord.delay = 0.0
	for frame in 60:
		lord._process(STEP)
	var last := _joints(lord._rig)
	var box: AABB = ThroneHall.walls()[-1]
	for i in 2:
		var hip := last[6 + i]
		var ankle := last[10 + i]
		_check(hip.y > float(ThroneHall.SEAT.high) + 0.05 and hip.y < float(ThroneHall.SEAT.high) + 0.2, "le seigneur : hanche %d à %.2f m du sol, le siège à %.2f m" % [i, hip.y, ThroneHall.SEAT.high])
		_check(hip.z > box.position.z + float(ThroneHall.SEAT.back) + 0.1 and hip.z < box.end.z, "le seigneur : hanche %d hors de l'assise" % i)
		_check(absf(ankle.y / lord.scale.y - Body.ANKLE_HEIGHT) < 0.02 and ankle.z > box.end.z, "le seigneur : cheville %d à %.2f m du sol, %.2f m devant le siège" % [i, ankle.y, ankle.z - box.end.z])
	var hand := last[4]
	_check(hand.y > float(ThroneHall.SEAT.arms) and hand.y < float(ThroneHall.SEAT.arms) + 0.12 and absf(hand.x) > float(ThroneHall.SEAT.wide) * 0.5 and hand.z < box.end.z,
			"le seigneur : sa main n'est pas sur l'accoudoir (%s)" % hand)
	for frame in roundi((float(sleep.rise) + 0.8) / STEP):
		var risen := minf(frame * STEP / float(sleep.rise), 1.0)
		var at := (info.pos as Vector3).lerp(Vector3(0, 0, HOME), risen)
		if after > 0.0: # à peine levé, il court sur quelqu'un
			at.z += maxf(frame * STEP - float(sleep.rise), 0.0) * after
		lord.apply(info.merged({"wake": clampf(risen, 0.01, 1.0), "pos": at, "speed": after if risen >= 1.0 else 0.0}, true))
		lord._process(STEP)
		var now := _joints(lord._rig)
		for i in now.size():
			_check(now[i].distance_to(last[i]) < 0.01 + 15.0 * STEP, "le seigneur se lève, %.2f s : articulation %d saute de %.2f m" % [frame * STEP, i, now[i].distance_to(last[i])])
		for i in 2:
			var ankle := now[10 + i]
			if maxf(ankle.y, last[10 + i].y) / lord.scale.y < Body.ANKLE_HEIGHT + 0.002:
				_check(ankle.distance_to(last[10 + i]) < 0.03, "le seigneur se lève, %.2f s : le pied posé %d glisse de %.3f m" % [frame * STEP, i, ankle.distance_to(last[10 + i])])
		last = now
	_check(lord._throne == null and absf(lord._rig.position.z) < 0.03, "le seigneur : levé, il est encore à %.2f m de sa place" % lord._rig.position.z)
	lord.free()


## À l'impact, la traînée finit à la pointe de l'arme, à pied comme en selle.
func _trails() -> void:
	for weapon: String in _carried():
		if CombatAnim.is_ranged(weapon) or not Rules.can_charge(weapon) or weapon == "fists":
			continue
		for mount: String in ["", "horse"]:
			var view := _fighter({"weapon": weapon, "mount": mount})
			for frame in 40:
				view._process(1.0 / 60.0)
			view.play_attack(weapon)
			while view.anim.attack < view.anim.windup() - 0.001:
				view._process(1.0 / 60.0)
			var box := LootView.weapon_mesh(weapon).get_aabb()
			var tip: Vector3 = view._rig.hand.global_transform * Vector3(0, 0, box.position.z)
			var trail := CombatAnim.trail_points(weapon, -box.position.z, CombatAnim.TRAIL_FRAMES - 1, 0, mount != "")
			var gap := tip.distance_to(view._swoosh.global_transform * (trail[-1][0] as Vector3))
			_check(gap < 0.15, "%s%s : la traînée finit à %.2f m de la pointe" % [weapon, " en selle" if mount != "" else "", gap])
			view.free()


## En selle, une arme à deux mains se tient à côté du cavalier : son manche ne traverse ni sa
## tête ni son buste, au repos, au galop et pendant les coups en selle.
func _mounted_hafts() -> void:
	for weapon: String in Gestures.CARRY:
		var held: Dictionary = Gestures.CARRY[weapon]
		if not held.has("grip") or CombatAnim.is_ranged(weapon):
			continue
		_check(held.has("ride") and Gestures.STRIKES.has(CombatAnim.style(weapon, true)), "%s : pas de tenue en selle" % weapon)
		var view := _fighter({"weapon": weapon, "mount": "horse"})
		var box := LootView.weapon_mesh(weapon).get_aabb()
		for speed: float in [0.0, 11.0]:
			view._speed = speed
			for frame in 40:
				view._process(1.0 / 60.0)
			_check(_haft_clear(view, box), "%s en selle à %.0f m/s : le manche traverse le cavalier" % [weapon, speed])
		view._speed = 0.0
		for swing in 2:
			view.play_attack(weapon)
			var clear := true
			while view.anim.attack >= 0.0:
				view._process(1.0 / 60.0)
				clear = clear and _haft_clear(view, box)
			_check(clear, "%s en selle, coup %d : le manche traverse le cavalier" % [weapon, swing + 1])
		view.free()


## La ligne de l'arme (repère du buste) reste loin de la tête et du milieu de la poitrine.
func _haft_clear(view: FighterView, box: AABB) -> bool:
	var pose: BodyPose = view.anim._last
	var along := -pose.weapon.z
	var from := pose.hands[1] - along * (pose.slide + box.end.z)
	var to := pose.hands[1] + along * (-box.position.z - pose.slide)
	for spot: Array in [[Vector3(0, 1.64, 0), 0.20], [Vector3(0, 1.25, 0), 0.20]]:
		if Geometry3D.get_closest_point_to_segment(spot[0], from, to).distance_to(spot[0]) < float(spot[1]):
			return false
	return true


## Une arme prise juste après un coup de hallebarde arrive dans la main, pas à côté.
func _swaps() -> void:
	for at: float in [0.1, 0.5, 0.9]: # part du geste déjà faite
		var view := _fighter({"weapon": "halberd"})
		for frame in 40:
			view._process(1.0 / 60.0)
		view.play_attack("halberd")
		var seconds: float = float(Rules.WEAPONS.halberd.windup) + Rules.RECOVERY
		for frame in 90:
			if frame == roundi(seconds * at * 60.0):
				view.apply({"weapon": "sword"})
			view._process(1.0 / 60.0)
			if view.anim.shown == "sword":
				_check(absf(view._pose.slide) < 0.01, "épée prise après la hallebarde : à %.2f m du poing" % view._pose.slide)
		view.free()


## Dans l'eau : les pieds se posent au fond, montent plus haut pour en sortir, et ni les mains
## ni l'arme ne trempent.
func _wades() -> void:
	var dry := _foot_top(0.0)
	_check(_foot_top(0.4) > dry + 0.08, "eau aux genoux : les pieds ne montent pas plus haut qu'au sec")
	for depth: float in [0.4, 0.7, 1.0]:
		for weapon: String in ["fists", "sword", "halberd"]:
			var anim := CombatAnim.new()
			var motion := BodyMotion.new()
			var pose := BodyPose.new()
			anim.equip(weapon)
			for frame in 150:
				anim.advance(1.0 / 60.0)
				motion.advance(1.0 / 60.0, {"velocity": Vector3(0, 0, -7.5 * Rules.wade_pace(depth)), "depth": depth})
				motion.fill(pose)
				anim.apply(pose, motion)
				_rig.pose(pose)
				if frame < 60:
					continue
				for i in 2:
					_check(pose.feet[i].y > -0.01, "eau de %.1f m : pied %d sous le fond" % [depth, i])
					_check(_rig.wrists[i].global_position.y > depth, "eau de %.1f m, %s : main %d mouillée" % [depth, weapon, i])


## Jusqu'où montent les pieds en marchant à 4 m/s dans tant d'eau (m).
func _foot_top(depth: float) -> float:
	var motion := BodyMotion.new()
	var pose := BodyPose.new()
	var top := 0.0
	for frame in 150:
		motion.advance(1.0 / 60.0, {"velocity": Vector3(0, 0, -4.0), "depth": depth})
		motion.fill(pose)
		if frame > 60:
			top = maxf(top, pose.feet[0].y)
	return top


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
	var blender := FileAccess.get_file_as_string("res://tools/concepts/ia/betes/atelier.py")
	for hind in 2:
		var name := "arriere" if hind == 1 else "avant"
		for key: String in ["slack", "knee"]:
			var found := RegEx.create_from_string("LEG_%s = \\{.*'%s': ([0-9.]+)" % [key.to_upper(), name]).search(blender)
			_check(found != null and is_equal_approx(float(found.get_string(1)), float(AnimalView.LEG_PARTS[key][hind])),
					"pattes : « %s » %s diffère entre animal_view.gd et atelier.py" % [key, name])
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


## Un pied avant se pose presque à plat : au pas, au trot, à l'arrêt, sur le plat ou en descente.
func _hoofs() -> void:
	for kind: String in AnimalView.SHAPES:
		if AnimalView.SHAPES[kind].has("form"):
			continue
		var view := AnimalView.new()
		root.add_child(view)
		view.setup({"id": 4, "kind": kind, "pos": Vector3.ZERO, "heading": 0.0, "speed": 0.0})
		view.set_process(false)
		for slope: float in [0.0, 0.12, 0.25]:
			for speed: float in [0.0, 1.5, 3.0, 5.0]:
				var most := 0.0
				for frame in 240:
					view._motion.ground = Vector3(0, slope, 0)
					view._motion.advance(1.0 / 60.0, Vector3(0, 0, -speed / 60.0), 0.0)
					view._pose()
					if frame < 90: # le temps de prendre son allure
						continue
					for k in 2:
						var ahead: Vector3 = view._feet[k].global_basis * Vector3.FORWARD
						most = maxf(most, atan2(ahead.y, -ahead.z) + atan(slope))
				_check(most < TOE_UP, "%s à %.1f m/s, pente %.2f : un pied avant lève sa pointe de %.0f°" % [
						kind, speed, slope, rad_to_deg(most)])
		view.free()


## Une bête debout, dont rien ne bouge sans advance().
func _beast(kind: String, id := 4) -> AnimalView:
	var view := AnimalView.new()
	root.add_child(view)
	view.setup({"id": id, "kind": kind, "pos": Vector3.ZERO, "heading": 0.0, "speed": 0.0})
	view.set_process(false)
	return view


func _quadrupeds() -> Array:
	return AnimalView.SHAPES.keys().filter(func(kind: String) -> bool: return not AnimalView.SHAPES[kind].has("form"))


## Une bête tourne sur place à petits pas : ses pattes ne se croisent pas, un pied posé ne glisse pas, un pied
## levé ne flotte pas ; au pas lent non plus. Sur une côte, montée ou descente, un pied posé touche le sol.
func _footholds() -> void:
	const STEP := 1.0 / 60.0
	for kind: String in _quadrupeds():
		var shape: Dictionary = AnimalView.SHAPES[kind]
		var view := _beast(kind)
		var motion: BeastMotion = view._motion
		for turn: float in [0.4, 0.6, 1.2, 2.5]: # rad/s
			var nearest := INF
			var slid := 0.0
			var aloft: Array[float] = [0.0, 0.0, 0.0, 0.0]
			var longest := 0.0
			for frame in 240:
				var was := motion.feet.duplicate()
				var held := motion._air.duplicate()
				motion.advance(STEP, Vector3.ZERO, turn)
				if frame < 90: # le temps de prendre son allure
					continue
				for k in [0, 2]:
					nearest = minf(nearest, motion.feet[k + 1].x - motion.feet[k].x)
				for k in 4:
					if motion._air[k] < 0.0 and held[k] < 0.0:
						slid = maxf(slid, motion.feet[k].distance_to(was[k].rotated(Vector3.UP, -turn * STEP)))
					aloft[k] = aloft[k] + STEP if motion._air[k] >= 0.0 else 0.0
					longest = maxf(longest, aloft[k])
			_check(nearest > 0.0, "%s qui tourne à %.1f rad/s : ses pattes se croisent de %.2f m" % [kind, turn, -nearest])
			_check(slid < 0.004, "%s qui tourne à %.1f rad/s : un pied posé glisse de %.3f m" % [kind, turn, slid])
			_check(longest < 0.55, "%s qui tourne à %.1f rad/s : un pied reste en l'air %.2f s" % [kind, turn, longest])
		for slope: float in [-0.5, -0.25, 0.25, 0.5]:
			for speed: float in [2.0, 5.0]:
				var gap := 0.0
				for frame in 240:
					motion.ground = Vector3(0, slope, 0)
					motion.advance(STEP, Vector3(0, 0, -speed * STEP), 0.0)
					view._pose()
					if frame < 90:
						continue
					for k in 4:
						if motion._air[k] >= 0.0:
							continue
						var foot: Transform3D = view._feet[k].global_transform
						var sole: Vector2 = view._soles[k / 2]
						var toe := foot * Vector3(0, 0, sole.x)
						var heel := foot * Vector3(0, 0, sole.y)
						gap = maxf(gap, minf(toe.y - slope * toe.z, heel.y - slope * heel.z))
				_check(gap < 0.01 + 0.08 * float(shape.leg), "%s à %.0f m/s, pente %.2f : un pied posé à %.2f m du sol" % [
						kind, speed, slope, gap])
		view.free()


## Une bête part en course puis s'arrête, à plusieurs moments de son pas, sur le plat et en montée : son corps
## ne plonge pas vers un pied resté derrière, même si une image dure une seconde. Un pied s'envole d'où il est.
func _no_dive() -> void:
	const STEP := 1.0 / 60.0
	for kind: String in _quadrupeds():
		var bounds: bool = AnimalView.SHAPES[kind].get("pace", "") == "bound" # un lapin s'écrase à chaque bond
		for slope: float in [0.0, -0.25, -0.5]:
			var low := INF
			var leap := 0.0
			for n in 6:
				var view := _beast(kind, n)
				var motion: BeastMotion = view._motion
				var speed := 0.0
				var late := 240 + n * 5
				var held := [false, false, false, false]
				var spots := motion._spot.duplicate()
				for frame in 420:
					var wish := Rules.RUN_SPEED if frame > 60 and frame < 180 + n * 5 or frame > late else 0.0
					speed = move_toward(speed, wish, 12.0 * STEP) if view._shape.has("mane") else wish
					motion.ground = Vector3(0, slope, 0)
					var span := 1.0 if frame == late + 60 else STEP
					motion.advance(span, Vector3(0, 0, -speed * span), 0.0)
					if motion._stand.x < 0.05 and motion._sit.x < 0.05:
						low = minf(low, 1.0 + motion.body_at.y / view._roots[0].y)
					for k in 4:
						var down: bool = motion._going and fposmod(motion.phase - motion._beats[k], 1.0) < motion._duty
						if held[k] and not down and motion._going:
							leap = maxf(leap, motion._from[k].distance_to(spots[k]) - speed * span)
						held[k] = down
					spots = motion._spot.duplicate()
				view.free()
			_check(low > (0.35 if bounds else 0.6), "%s, pente %.2f : au départ ou à l'arrêt, son corps plonge à %.2f de sa hauteur" % [
					kind, slope, low])
			_check(leap < 0.02, "%s, pente %.2f : au départ ou à l'arrêt, un pied s'envole à %.2f m d'où il est" % [kind, slope, leap])


## Une bête tuée sur une côte tombe de la pose où elle est, sans sauter, et se couche le long de la pente.
func _fallen_beasts() -> void:
	const STEP := 1.0 / 60.0
	for kind: String in _quadrupeds():
		var shape: Dictionary = AnimalView.SHAPES[kind]
		var mid := float(shape.leg) + float(shape.deep) * 0.5
		for ground: Vector3 in [Vector3.ZERO, Vector3(0, 0.4, 0), Vector3(0, -0.4, 0), Vector3(0.3, 0.3, 0)]:
			var view := _beast(kind)
			for frame in 130: # elle court
				view._motion.ground = ground
				view._motion.advance(STEP, Vector3(0, 0, -5.0 * STEP), 0.0)
				view._pose()
			var was := [view._rig.transform]
			view.play_death()
			for frame in 110:
				view._dead_time += STEP
				view._animate_death(STEP)
				if frame == 0:
					was.append(view._rig.transform)
			for end: float in [-0.45, 0.45]:
				var at := Vector3(0, mid, end * float(shape.long))
				var jump: float = (was[0] * at).distance_to(was[1] * at)
				_check(jump < 0.03 + 0.04 * float(shape.leg), "%s tué, pente %s : son corps saute de %.2f m" % [kind, ground, jump])
				at = view._rig.transform * at
				var high := at.y - ground.x * at.x - ground.y * at.z
				_check(absf(high - float(shape.wide) * 0.5) < 0.12 * float(shape.wide),
						"%s mort, pente %s : couché à %.2f m du sol au lieu de %.2f" % [kind, ground, high, float(shape.wide) * 0.5])
			view.free()
		var view := _beast(kind)
		for frame in 170: # le museau au sol
			view._motion._act = "graze"
			view._motion._act_time = 0.0
			view._motion.advance(STEP, Vector3.ZERO, 0.0)
		view._pose()
		var muzzle: Vector3 = view._rig.transform * view._flex.neck_point(view._flex.muzzle)
		view.play_death()
		view._animate_death(STEP)
		var jump := muzzle.distance_to(view._rig.transform * view._flex.neck_point(view._flex.muzzle))
		_check(jump < 0.03 + 0.08 * float(shape.leg), "%s tué en broutant : sa tête saute de %.2f m" % [kind, jump])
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


## Les mini-boss : chaque silhouette a son allure et son corps souple ; il avance sans que ses pieds posés
## glissent, sa jambe d'appui touche le sol, et rien ne passe dessous, ni pied ni arme, pendant ses attaques ;
## touché, il recule ; il se lève, et mort, il finit couché.
func _bosses() -> void:
	_boss_poses()
	_boss_path()
	_boss_chains()
	for kind: String in Catalog.KINDS:
		var figure: String = Catalog.KINDS[kind].get("figure", "")
		if not BossView.SHAPES.has(figure):
			continue
		_check(BossMotion.STYLES.has(figure), "%s : pas d'allure dans boss_motion.gd" % kind)
		var view := BossView.new()
		root.add_child(view)
		view.setup({"id": 5, "kind": kind, "pos": Vector3.ZERO, "heading": 0.0, "health": 1.0})
		view.set_process(false)
		_boss_body(view, kind)
		var size := float(view._shape.size)
		for speed: float in [0.0, 1.5, float(BossMotion.STYLES[figure].full)]:
			_boss_walks(view, "%s à %.1f m/s" % [kind, speed], speed, 0.0)
		_boss_walks(view, kind + " qui tourne sur place", 0.0, 1.2)
		for speed: float in [2.0, 3.0, 4.0, 5.0, 6.0, 7.0]:
			_boss_sets_off(kind, speed, Vector3.FORWARD)
		_boss_sets_off(kind, 3.0, Vector3.BACK)
		_boss_sets_off(kind, 3.0, Vector3.RIGHT)
		for turn: float in [-1.2, 1.2]:
			for speed: float in [2.0, 3.0]:
				_boss_sets_off(kind, speed, Vector3.FORWARD, turn)
		for move: String in Catalog.moves_of(Catalog.KINDS[kind]):
			view.play_warn(move, [], 0.5)
			var low := _lowest(view, ceili((BossGestures.length(view._gesture, 0.5) + 0.1) * 60.0))
			_check(low > -0.05 * size, "%s, %s : un pied ou l'arme passe à %.2f m sous le sol" % [kind, move, -low])
			_check(view._gesture == "", "%s, %s : le geste ne finit pas" % [kind, move])
		var before := view._posture.chest.y.z
		view.play_hurt()
		view._process(0.07)
		_check(view._posture.chest.y.z > before + 0.04, "%s : touché, il ne recule pas le buste" % kind)
		view.play_death()
		var sunk := _lowest(view, 240)
		_check(sunk > -0.06 * size, "%s mort : un pied à %.2f m sous le sol" % [kind, -sunk])
		_check(absf(absf(Hinges.pitch_of(view._posture.pelvis)) - PI * 0.5) < 0.15 \
				and view._posture.hips.y < 0.6 * float(view._shape.hip[1]) * size, "%s mort : il ne finit pas couché" % kind)
		view.free()
		_boss_wakes(kind)
		for move: String in Catalog.moves_of(Catalog.KINDS[kind]):
			if Moves.MOVES[move].get("effect", "") == "leap":
				_boss_killed_aloft(kind, move)
			if BossGestures.GESTURES.get(Moves.MOVES[move].get("gesture", ""), {}).has("flies"):
				_boss_casts(kind, move)


## Les poses ne nomment que ce que REST connaît : une faute de frappe ne se verrait pas. Et ce qu'un boss
## lance à bout de bras se voit voler.
func _boss_poses() -> void:
	var poses := {}
	for name: String in BossGestures.GESTURES:
		for part: String in ["load", "raise", "strike", "rush", "haul"]:
			poses["%s.%s" % [name, part]] = BossGestures.GESTURES[name].get(part, {})
	for how: String in BossGestures.WAKE:
		for step: Array in BossGestures.WAKE[how].poses:
			poses["%s à %.2f" % [how, step[0]]] = step[1]
	for figure: String in BossView.SHAPES:
		poses["repos de " + figure] = BossView.SHAPES[figure].get("rest", {})
	for name: String in poses:
		for key: String in poses[name]:
			_check(BossGestures.REST.has(key), "%s : « %s » n'existe pas dans REST" % [name, key])
	for move: String in Moves.MOVES:
		var gesture: Dictionary = BossGestures.GESTURES.get(Moves.MOVES[move].get("gesture", ""), {})
		_check(not gesture.get("throws", false) or ZoneThings.way_of(Moves.MOVES[move]) != "",
				"%s : ce qu'il lance disparaît en l'air (ni falls, ni rolls, ni shoots)" % move)


## Un bond décolle avant l'impact et retombe à l'impact, là où il est annoncé.
func _boss_path() -> void:
	var path := BossPath.new()
	path.start(Vector3.ZERO)
	path.expect("leap", 1.0, Vector3(0, 0, -9))
	var top := 0.0
	var fell := -1.0
	for frame in 90:
		path.advance(1.0 / 60.0, 0.15)
		top = maxf(top, path.high)
		if path.landed and fell < 0.0:
			fell = (frame + 1) / 60.0
	_check(top > 1.5, "un bond de 9 m ne monte qu'à %.1f m" % top)
	_check(absf(fell - 1.0) < 0.05, "il retombe à %.2f s pour un impact à 1 s" % fell)
	_check(path.at.distance_to(Vector3(0, 0, -9)) < 0.1, "il retombe en %s" % path.at)
	for k in 5: # puis la nouvelle vient : il est déjà là
		path.hear(Vector3(0, 0, -9))
		path.advance(0.1, 0.15)
	_check(path.at.distance_to(Vector3(0, 0, -9)) < 0.1 and path.high == 0.0, "retombé, il repart en %s" % path.at)


## La partie annonce l'attaque suivante avant qu'on sache où la précédente l'a mené : les deux déplacements se
## voient, sans saut d'une image à l'autre. Une nouvelle perdue ne l'arrête pas. Mort, il ne repart plus.
func _boss_chains() -> void:
	for first: String in ["dash", "retreat"]:
		var path := BossPath.new()
		path.start(Vector3.ZERO)
		path.expect(first, 0.5, Vector3.INF, "un")
		var worst := 0.0
		var moved := 0
		var was := path.at
		for frame in 150:
			if frame == 30: # son impact : la suivante s'annonce, puis vient la nouvelle de sa place
				path.expect("dash", 1.0, Vector3.INF, "deux")
				path.hear(Vector3(0, 0, 8))
				_check((path.charging or path.flying()) and path.doing == "un" and path.overtaken(), "%s enchaîné : il ne se voit pas" % first)
			elif frame == 90:
				path.hear(Vector3(8, 0, 8))
				_check(path.charging and path.doing == "deux" and not path.overtaken(), "la charge qui suit ne se voit pas")
			elif frame % 6 == 0:
				path.hear(path.place())
			path.advance(1.0 / 60.0, 0.15)
			worst = maxf(worst, path.at.distance_to(was))
			moved += 1 if path.at.distance_to(was) > 0.05 else 0
			was = path.at
		_check(worst < 0.4 and moved > 40, "%s puis charge : il saute de %.2f m en une image" % [first, worst])
	var late := BossPath.new()
	late.start(Vector3.ZERO)
	var steps := Vector2(INF, 0.0)
	var before := late.at
	for frame in 300:
		if frame % 6 == 0 and frame % 30 != 24: # une nouvelle sur cinq se perd
			late.hear(Vector3(0, 0, -3.0 * frame / 60.0))
		late.advance(1.0 / 60.0, 0.15)
		if frame > 60:
			steps = Vector2(minf(steps.x, late.at.distance_to(before)), maxf(steps.y, late.at.distance_to(before)))
		before = late.at
	_check(steps.x > 0.04 and steps.y < 0.06, "nouvelles perdues : il avance de %.3f à %.3f m par image, au lieu de 0,05" % [steps.x, steps.y])
	for killed: float in [0.1, 0.5, 0.8]: # tué avant de décoller, puis en l'air
		var path := BossPath.new()
		path.start(Vector3.ZERO)
		path.expect("leap", 1.0, Vector3(0, 0, -9))
		for frame in 200:
			if frame == roundi(killed * 60.0):
				path.stop()
			path.advance(1.0 / 60.0, 0.15)
		var spot := Vector3.ZERO if killed < 0.4 else Vector3(0, 0, -9)
		_check(path.at.distance_to(spot) < 0.01 and path.high == 0.0, "tué à %.1f s d'un bond, son corps finit en %s, à %.1f m de haut" % [killed, path.at, path.high])


## Son buste plie : poids gravés, et une matière à lui, car celle de ses membres plie autrement.
func _boss_body(view: BossView, kind: String) -> void:
	var model: String = view._shape.model
	_check(BossFlex.PARTS.has(model) and not view._joints.is_empty(), "%s : ni plis ni articulations" % kind)
	_check(view._body.material_override.shader == BossFlex.BossShader, "%s : son buste ne plie pas" % kind)
	for part: MeshInstance3D in view._legs + view._arms:
		_check(part.material_override.shader == Body.BodyShader, "%s : un membre a la matière du buste" % kind)
	var least := 1.0
	var most := 0.0
	for color: Color in view._body.mesh.surface_get_arrays(0)[Mesh.ARRAY_COLOR]:
		least = minf(least, color.b)
		most = maxf(most, color.b)
	_check(least < 0.05 and most > 0.95, "%s : poids de pli non gravés (tools/blender/assouplir.gd)" % kind)


## Fait avancer (« speed ») ou tourner (« turn ») un boss, une nouvelle tous les dixièmes de seconde comme en
## partie : un pied posé reste où il est dans le monde et touche le sol.
func _boss_walks(view: BossView, what: String, speed: float, turn: float) -> void:
	var motion: BossMotion = view._motion
	var size := float(view._shape.size)
	var place: Vector3 = view.position
	var heading: float = view.rotation.y
	var last: Array[Vector3] = [Vector3.ZERO, Vector3.ZERO]
	var was: Array[bool] = [false, false]
	var worst := 0.0
	var gap := 0.0
	var landed := 0
	for frame in 210:
		heading += turn / 60.0
		place += Vector3(0, 0, -speed / 60.0).rotated(Vector3.UP, heading)
		if frame % 6 == 0:
			view.apply({"pos": place, "heading": heading})
		view._process(1.0 / 60.0)
		for k in 2:
			var foot: Vector3 = view.global_transform * motion.feet[k]
			if frame > 60 and motion.planted[k]:
				gap = maxf(gap, absf(_sole(view, k)))
				if was[k]:
					worst = maxf(worst, foot.distance_to(last[k]))
				else:
					landed += 1
			last[k] = foot
			was[k] = motion.planted[k]
	_check(worst < maxf(speed / 60.0 * 0.12, 0.004), "%s : un pied posé glisse de %.3f m par image" % [what, worst])
	_check(gap < 0.03 * size, "%s : un pied posé est à %.3f m du sol" % [what, gap])
	_check(speed == 0.0 and turn == 0.0 or landed > 3, "%s : aucun pied ne se pose" % what)


## Parti d'un coup, il ne s'accroupit pas pour garder au sol le pied qu'il laisse derrière lui. Arrêté puis
## reparti à tout moment du pas, aucun pied ne saute ; à l'arrêt, son allure retombe en douceur.
func _boss_sets_off(kind: String, speed: float, way: Vector3, turn := 0.0) -> void:
	for pause: int in [6, 18, 30, 60]: # images d'arrêt avant de repartir
		var view := BossView.new()
		root.add_child(view)
		view.setup({"id": 5, "kind": kind, "pos": Vector3.ZERO, "heading": 0.0, "health": 1.0})
		view.set_process(false)
		var motion: BossMotion = view._motion
		var leg := float(view._shape.hip[1]) * float(view._shape.size)
		var what := "%s part à %.0f m/s vers %s en tournant de %.1f" % [kind, speed, way, turn]
		var heading := 0.0
		var at := Vector3.ZERO
		var low := INF
		var settled := INF # le plus bas une fois lancé : de côté ou à reculons, il marche plus fléchi
		var jump := 0.0
		var drop := 0.0
		var last := motion.feet.duplicate()
		var amount := 0.0
		for frame in 270 + pause:
			if frame >= 30 and frame < 90 or frame >= 90 + pause:
				heading += turn / 60.0
				at += way.rotated(Vector3.UP, heading) * speed / 60.0
			if frame % 6 == 0:
				view.apply({"pos": at, "heading": heading})
			view._process(1.0 / 60.0)
			if frame < 150 + pause:
				low = minf(low, view._posture.hips.y)
			else:
				settled = minf(settled, view._posture.hips.y)
			for k in 2:
				var foot: Vector3 = view.global_transform * (motion.feet[k] + Vector3.UP * motion.lift[k])
				if frame > 0:
					jump = maxf(jump, foot.distance_to(last[k]))
				last[k] = foot
			drop = maxf(drop, amount - motion.amount)
			amount = motion.amount
		_check(low > settled - 0.06 * leg, "%s, %d images d'arrêt : son bassin descend à %.0f %% de ses jambes, %.0f %% une fois lancé" \
				% [what, pause, 100.0 * low / leg, 100.0 * settled / leg])
		_check(jump < 0.32 * leg + speed / 60.0 * 3.0, "%s, %d images d'arrêt : un pied saute de %.2f m" % [what, pause, jump])
		_check(drop < 0.12, "%s : à l'arrêt, son allure tombe de %.2f en une image" % [what, drop])
		view.free()


## Tué en plein bond, il s'écrase où il retombe et n'en bouge plus.
func _boss_killed_aloft(kind: String, move: String) -> void:
	var view := BossView.new()
	root.add_child(view)
	view.setup({"id": 8, "kind": kind, "pos": Vector3.ZERO, "heading": 0.0, "health": 1.0})
	view.set_process(false)
	view.play_warn(move, [ZONE.merged({"pos": Vector3(0, 0, -9)}, true)], 1.0)
	for frame in 48:
		view._process(1.0 / 60.0)
	_check(view.position.y > 0.5, "%s, %s : il n'est pas en l'air" % [kind, move])
	view.play_death()
	for frame in 240:
		view._process(1.0 / 60.0)
	_check(view.position.distance_to(Vector3(0, 0, -9)) < 0.05 and view._motion.fall > 0.99,
			"%s tué pendant %s : il finit en %s" % [kind, move, view.position])
	view.free()


## Son arme lancée va d'un trait au bout de la zone, autour de l'impact, puis revient dans sa main, sans saut ni
## passer sous le sol. Tué pendant ce temps, elle reste par terre là où elle est tombée ; tué avant, elle ne part pas.
func _boss_casts(kind: String, move: String) -> void:
	var what := "%s, %s" % [kind, move]
	var data: Dictionary = Moves.MOVES[move]
	var flies: Dictionary = BossGestures.GESTURES[data.gesture].flies
	var far := float(data.length)
	for killed: float in [INF, -0.5, 0.0, 0.5 * (float(flies.out) + float(flies.back)) + float(flies.stay)]:
		var kept := killed < -0.5 * float(flies.out)
		var view := BossView.new()
		root.add_child(view)
		view.setup({"id": 9, "kind": kind, "pos": Vector3.ZERO, "heading": 0.0, "health": 1.0})
		view.set_process(false)
		view.play_warn(move, [ZONE.merged({"shape": "line", "length": far}, true)], data.windup)
		var was := view._held.global_position
		var worst := 0.0
		var low := INF
		var reached := 0.0
		for frame in roundi((float(data.windup) + 3.0) * 60.0):
			var gone := (frame + 1) / 60.0 - float(data.windup)
			if gone > killed and not view.dying:
				view.play_death()
			view._process(1.0 / 60.0)
			worst = maxf(worst, view._held.global_position.distance_to(was))
			was = view._held.global_position
			low = minf(low, view._tip().y)
			if gone < 0.5 * float(flies.out):
				reached = -view._tip().z
		_check(kept or absf(reached - far) < 1.6, "%s : lancée, elle s'arrête à %.1f m sur %.1f" % [what, reached, far])
		_check(worst < far / float(flies.out) / 60.0 * 1.5, "%s : elle saute de %.2f m en une image" % [what, worst])
		_check(low > -0.12 * float(view._shape.size), "%s : elle passe à %.2f m sous le sol" % [what, -low])
		if killed == INF or kept:
			_check(not view._tether.flying() and view._held.position.distance_to(view._hands[0].transform * BossView.HAND) < 0.01,
					"%s%s : elle n'est pas dans sa main" % [what, ", tué avant de la lancer" if kept else ""])
		else:
			_check(view._tether.flying() and view._tip().y < 0.6, "%s, tué à %.1f s : son arme reste en l'air (%.1f m)" % [what, killed, view._tip().y])
		view.free()


## Un rocher l'arrête, comme il protège celui qui est derrière.
func _casts_stopped(kind: String, move: String) -> void:
	for near: float in [8.0, 2.5]:
		var rock := StaticBody3D.new()
		var box := CollisionShape3D.new()
		box.shape = BoxShape3D.new()
		box.shape.size = Vector3(3, 3, 2)
		rock.collision_layer = Footing.FLOORS
		rock.add_child(box)
		rock.position = Vector3(0, 1.5, -near - 1.0)
		root.add_child(rock)
		await physics_frame
		var view := BossView.new()
		root.add_child(view)
		view.setup({"id": 9, "kind": kind, "pos": Vector3.ZERO, "heading": 0.0, "health": 1.0})
		view.set_process(false)
		view.play_warn(move, [ZONE.merged({"shape": "line", "length": Moves.MOVES[move].length}, true)], 1.0)
		var reached := 0.0
		for frame in 120:
			view._process(1.0 / 60.0)
			reached = maxf(reached, -view._tip().z if view._tether.flying() else 0.0)
		var reach: float = view._reach * float(view._shape.size) # le rocher est trop près : elle va au bout de son bras
		_check(absf(reached - maxf(near, reach)) < 1.2, "%s, %s : un rocher à %.1f m, elle va à %.1f m" % [kind, move, near, reached])
		view.free()
		rock.free()


## Il se lève : à demi, rien ne passe sous le sol ; debout, il a sa pose à lui.
func _boss_wakes(kind: String) -> void:
	var stats: Dictionary = Catalog.KINDS[kind]
	if not stats.has("sleep") or not BossGestures.WAKE.has(stats.sleep.how):
		return
	var view := BossView.new()
	root.add_child(view)
	view.setup({"id": 6, "kind": kind, "pos": Vector3.ZERO, "heading": 0.0, "health": 1.0, "wake": 0.0})
	view.set_process(false)
	var low := INF
	for frame in roundi(float(stats.sleep.rise) * 60.0) + 60:
		view.apply({"wake": clampf((frame - 30) / (float(stats.sleep.rise) * 60.0), 0.0, 1.0)})
		view._process(1.0 / 60.0)
		if stats.sleep.how == "lying":
			low = minf(low, _lowest(view, 0))
	_check(low > -0.05 * float(view._shape.size), "%s se lève : un pied ou l'arme à %.2f m sous le sol" % [kind, -low])
	_check(view._woken >= 1.0 and absf(view._figure.position.y) < 0.01, "%s : il ne finit pas de se lever" % kind)
	view.free()


## Joue « frames » images et rend la hauteur du plus bas de ses pieds et du bout de son arme (m).
func _lowest(view: BossView, frames: int) -> float:
	var low := INF
	for frame in maxi(frames, 1):
		if frames > 0:
			view._process(1.0 / 60.0)
		for k in 2:
			low = minf(low, _sole(view, k))
		if view._held != null and not view.dying:
			low = minf(low, view._tip().y)
	return low


## Hauteur du dessous d'un pied dessiné, à la pointe ou au talon, le plus bas des deux : le même pli que
## shaders/body.gdshader.
func _sole(view: BossView, k: int) -> float:
	var joints: Dictionary = view._joints
	var paint: ShaderMaterial = view._legs[k].material_override
	var low := INF
	for z: float in joints.foot:
		var p := Hinges.turned(Vector3(0, joints.sole.y, z), joints.ankle, paint.get_shader_parameter("bend_end"))
		p = Hinges.turned(p, joints.knee, paint.get_shader_parameter("bend"))
		low = minf(low, (view._legs[k].global_transform * p).y)
	return low


## Ce que lancent les boss et ce qu'ils laissent : tout ce que nomment les données existe, pièce et image.
## Les dragons marchent sur leurs poignets sans glisser, chaque attaque a son geste, ils volent, se posent, meurent.
func _dragons() -> void:
	for name: String in DragonGestures.POSES:
		for key: String in DragonGestures.POSES[name]:
			_check(DragonGestures.POSES.stand.has(key), "dragon, %s : « %s » n'existe pas dans stand" % [name, key])
	for name: String in DragonGestures.GESTURES:
		for part: String in ["first", "wind", "strike", "after"]:
			_check(DragonGestures.POSES.has(DragonGestures.GESTURES[name].get(part, "stand")), "dragon, %s : pas d'attitude « %s »" % [name, part])
	for move: String in DragonGestures.OWN:
		_check(Moves.MOVES.has(move) and DragonGestures.GESTURES.has(DragonGestures.OWN[move]), "dragon : geste à part de « %s » inconnu" % move)
	for kind: String in Dragon.KINDS:
		var view := _dragon(kind, false)
		_check(view._shins[0].material_override.shader == DragonLimbs.DragonShader and view._thighs[0].material_override.shader == Body.BodyShader,
				"%s : une pièce a la matière d'une autre" % kind)
		_dragon_walks(view, kind + " au pas", float(BossStrength.stats(Catalog.KINDS[kind]).pace) * Rules.WALK_SPEED, 0.0)
		_dragon_walks(view, kind + " qui tourne sur place", 0.0, 1.2)
		for frame in 90:
			view._process(1.0 / 60.0)
		for move: String in Catalog.moves_of(Catalog.KINDS[kind]):
			var zone := ZONE.merged({"shape": "cone", "pos": view.position, "dir": Vector2(0.8, -0.6).rotated(-view.rotation.y), "angle": 30.0}, true)
			var before := view.rotation.y + float(view._pose.twist)
			view.play_warn(move, [zone], 0.9)
			var low := INF
			for frame in 270:
				view._process(1.0 / 60.0)
				low = minf(low, _dragon_low(view))
			_check(low > -0.05, "%s, %s : quelque chose passe à %.2f m sous le sol" % [kind, move, -low])
			_check(view._gesture == "" and absf(float(view._pose.twist)) < 0.05 and absf(angle_difference(before, view.rotation.y)) < 0.05,
					"%s, %s : il ne revient pas à son attitude" % [kind, move])
		_dragon_speaks(view, kind)
		view.play_death()
		_check(_dragon_dies(view) > -0.10, "%s mort : quelque chose passe sous le sol" % kind)
		view.free()
	_dragon_flies()


func _dragon(kind: String, aloft: bool) -> DragonView:
	var view := DragonView.new()
	root.add_child(view)
	view.setup({"id": 7, "kind": kind, "pos": Vector3.UP * (14.0 if aloft else 0.0), "heading": 0.0, "health": 1.0, "aloft": aloft})
	view.set_process(false)
	return view


## Ses quatre appuis dans le monde : les poignets de ses ailes, puis la pointe de ses pieds.
func _dragon_props(view: DragonView) -> Array[Vector3]:
	var out: Array[Vector3] = [view._hands[0].global_position, view._hands[1].global_position]
	for k in 2:
		var shin: Node3D = view._shins[k]
		out.append(shin.to_global((DragonLimbs.SHAPE.ankle as Vector3) + view._motion.ankles[k] * (DragonMotion.FOOT.toe as Vector3)))
	return out


## Le plus bas de ses poignets, de ses pieds, de son museau et de sa queue (m).
func _dragon_low(view: DragonView) -> float:
	var low := INF
	var props := _dragon_props(view)
	for at in props:
		low = minf(low, at.y)
	low = minf(low, view._head.to_global(DragonLimbs.SHAPE.mouth).y)
	return minf(low, view._tail[-1].to_global(Vector3(0, 0, 2.0)).y)


func _dragon_walks(view: DragonView, what: String, speed: float, turn: float) -> void:
	var place: Vector3 = view.position
	var heading: float = view.rotation.y
	var last := _dragon_props(view)
	var was: Array[bool] = [false, false, false, false]
	var worst := 0.0
	var which := 0
	var landed := 0
	for frame in 300:
		heading += turn / 60.0
		place += Vector3(0, 0, -speed / 60.0).rotated(Vector3.UP, heading)
		if frame % 6 == 0:
			view.apply({"pos": place, "heading": heading})
		view._process(1.0 / 60.0)
		var props := _dragon_props(view)
		for k in 4:
			var down: bool = not view._motion.steps.lifted(k)
			var slid := Vector2(props[k].x - last[k].x, props[k].z - last[k].z).length()
			if frame > 60 and down and was[k] and slid > worst:
				worst = slid
				which = k
			elif frame > 60 and down and not was[k]:
				landed += 1
			was[k] = down
		last = props
	_check(worst < 0.012, "%s : %s glisse de %.3f m par image" % [what, ["un poignet", "un poignet", "un pied", "un pied"][which], worst])
	_check(landed > 6, "%s : il ne fait que %d pas" % [what, landed])


## Sa gueule s'ouvre et se referme avec les sons de ce qu'il crie, sans à-coup, et se tait avec lui.
func _dragon_speaks(view: DragonView, kind: String) -> void:
	for what: String in Sounds.DRAGON_VOICES[kind]:
		var sound: String = Sounds.DRAGON_VOICES[kind][what][0]
		var lips: Array = DragonLips.LIPS[sound]
		_check(float(lips[-1][0]) <= float(Sounds.SOUNDS[sound].len), "%s : sa gueule bouge encore après « %s »" % [kind, sound])
		view.say(what)
		var last: float = view._motion.jaw
		var widest := 0.0
		var jump := 0.0
		var turns := 0
		var rising := true
		for frame in ceili(float(Sounds.SOUNDS[sound].len) * 60.0):
			view._process(1.0 / 60.0)
			var now: float = view._motion.jaw
			widest = maxf(widest, now)
			jump = maxf(jump, absf(now - last))
			if absf(now - last) > 0.002 and (now > last) != rising:
				rising = not rising
				turns += 1
			last = now
		_check(widest > 0.4, "%s : il crie « %s » la gueule fermée (%.2f)" % [kind, sound, widest])
		_check(jump < 0.17, "%s : sa gueule saute de %.2f rad en une image (%s)" % [kind, jump, sound])
		_check(turns >= (3 if Sounds.DRAGON_VOICES[kind][what][1] != "" else 1), "%s : « %s » n'a pas de syllabes (%d)" % [kind, sound, turns])
		_check(not view._motion.saying() and last < 0.1, "%s : la gueule reste ouverte après « %s » (%.2f)" % [kind, sound, last])


## Joue sa mort jusqu'au bout ; rend le plus bas où il est passé.
func _dragon_dies(view: DragonView) -> float:
	var low := INF
	for frame in 400:
		view._process(1.0 / 60.0)
		if not view._motion.falling:
			low = minf(low, _dragon_low(view))
	_check(view._motion.still() and view._motion.trunk.origin.y < -0.9, "un dragon mort ne finit pas couché")
	return low


## Il s'envole, tourne en battant des ailes, se pose ; tué en vol, il tombe jusqu'au sol.
func _dragon_flies() -> void:
	var view := _dragon("mist_dragon", false)
	var top := 0.0
	var beat := Vector2(INF, -INF)
	var tips := INF
	var highest := 0.0
	var site := {"pos": Vector2.ZERO, "y": 0.0, "turn0": 0.0, "layout": "glacier"}
	var flight := DragonFlight.outing(site, Vector2.ZERO, 0.0)
	for frame in roundi((float(flight.seconds) + 1.5) * 60.0):
		var t := frame / 60.0
		var now := DragonFlight.at(site, flight, t)
		highest = maxf(highest, now[0].y)
		if frame % 6 == 0:
			view.apply({"pos": now[0], "heading": now[1], "aloft": t < float(flight.seconds)})
		view._process(1.0 / 60.0)
		top = maxf(top, view.position.y)
		if t > 3.0 and t < 8.0:
			beat = Vector2(minf(beat.x, view._motion.wings[0].x.y), maxf(beat.y, view._motion.wings[0].x.y))
		if t > 1.5:
			for k in 2:
				tips = minf(tips, view._hands[k].to_global(Vector3(4.0 if k == 0 else -4.0, 0, 0)).y if float(view._pose.shut) < 0.3 else INF)
	_check(highest > 13.0 and top > highest * 0.95, "un dragon ne monte qu'à %.1f m" % top)
	_check(beat.y - beat.x > 0.5, "en vol, ses ailes ne battent que de %.2f" % (beat.y - beat.x))
	_check(tips > -0.4, "en se posant, le bout d'une aile passe à %.2f m sous le sol" % -tips)
	_check(view.position.length() < 0.1 and not view._motion.flying, "posé, il est en %s" % view.position)
	view.free()
	view = _dragon("mist_dragon", false)
	view.apply({"pos": Vector3.ZERO})
	for frame in 180:
		view.apply({"pos": Vector3(0, minf(frame * 0.1, 14.0), 0), "aloft": true})
		view._process(1.0 / 60.0)
	view.play_death()
	_dragon_dies(view)
	_check(absf(view.position.y) < 0.05, "tué en vol, il finit à %.1f m du sol" % view.position.y)
	view.free()
	view = _dragon("mist_dragon", false)
	view.play_warn("dragon_pounce", [ZONE.merged({"pos": Vector3(0, 0, -14)}, true)], 1.2)
	for frame in 50:
		view._process(1.0 / 60.0)
	_check(view.position.y > 1.0, "un dragon ne bondit qu'à %.1f m" % view.position.y)
	view.play_death()
	_dragon_dies(view)
	_check(absf(view.position.y) < 0.05, "tué en plein bond, il finit à %.1f m du sol" % view.position.y)
	view.free()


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
