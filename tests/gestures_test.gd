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
const CombatAnim := preload("res://src/view/combat_anim.gd")
const Gestures := preload("res://src/view/gestures.gd")
const Rules := preload("res://src/game/rules.gd")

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
		if CombatAnim.is_ranged(weapon) or Rules.is_instrument(weapon):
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
