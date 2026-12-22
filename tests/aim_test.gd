extends SceneTree
## Visée : un repère de chute posé sur la cible doit toucher, en passant par la
## vraie caméra et la vraie aim_direction() du joueur, puis par la simulation.
## godot --headless --fixed-fps 60 --path . -s tests/aim_test.gd

const IslandGenerator := preload("res://src/world/island_generator.gd")
const Rules := preload("res://src/game/rules.gd")
const Fighter := preload("res://src/game/fighter.gd")
const MatchSim := preload("res://src/game/match_sim.gd")
const Player := preload("res://src/player/player.gd")
const Hud := preload("res://src/ui/hud.gd")
const ErrorCounter := preload("res://tests/error_counter.gd")

const LINE_Z := 35.0   ## bande dégagée de la cour du château
const START_X := -27.0
const FOCAL := 1000.0  ## pixels : seul son rapport avec les repères compte
const HEIGHTS := {"corps": 1.0, "tête": 1.72}

var _errors := ErrorCounter.new()
var _data
var _checks := 0
var _failures := 0
var _finished := false


func _initialize() -> void:
	OS.add_logger(_errors)
	_run()


func _process(_delta: float) -> bool:
	if _errors.count > 0 and not _finished:
		quit(1) # _run s'est interrompu : erreur de script
	return false


func _run() -> void:
	await process_frame
	_data = IslandGenerator.generate(1)
	for weapon: String in ["bow", "crossbow"]:
		for dist: int in [15, 30, 40, 50]:
			for spot: String in HEIGHTS:
				# Décor juste derrière la cible, puis rien avant 90 m.
				for wall: bool in [true, false]:
					await _case(weapon, float(dist), spot, wall)
	_finished = true
	print("RÉSUMÉ : visée, %d vérification(s), %d échec(s), %d erreur(s) de script" % [
			_checks, _failures, _errors.count])
	quit(0 if _failures == 0 and _errors.count == 0 else 1)


func _check(ok: bool, message: String) -> void:
	_checks += 1
	if not ok:
		_failures += 1
		print("ÉCHEC : %s" % message)


func _arena() -> MatchSim:
	var sim := MatchSim.new()
	sim.setup(_data, 7, 4)
	for id in sim.loot.keys():
		sim.remove_loot(id)
	for f in sim.fighters:
		f.alive = f.id <= 2
	sim.alive_count = 2
	sim.tick = 400
	sim.time = 400 * Rules.TICK
	return sim


func _case(weapon: String, dist: float, spot: String, wall: bool) -> void:
	var sim := _arena()
	var a: Fighter = sim.fighters[0]
	var b: Fighter = sim.fighters[1]
	a.weapons = [weapon, ""]
	a.active_slot = 0
	a.arrows = 5
	a.pos = Vector3(START_X, sim.ground.ground_y(START_X, LINE_Z), LINE_Z)
	b.pos = Vector3(START_X + dist, sim.ground.ground_y(START_X + dist, LINE_Z), LINE_Z)
	var label := "%s à %.0f m, %s, %s" % [weapon, dist, spot, "mur" if wall else "ciel"]

	var player := Player.new()
	root.add_child(player)
	player.set_physics_process(false)
	player.place(a.pos, b.pos)
	player.combat = {"weapons": [weapon, ""], "slot": 0, "arrows": 5, "stagger": 0.0,
			"roll_left": 0.0, "windup": 0.0}
	player.wants_block = true
	player._update_aim(1.0)
	player.set("targets", PackedVector3Array([b.pos]))
	var body: StaticBody3D = null
	if wall:
		body = StaticBody3D.new()
		var shape := CollisionShape3D.new()
		var box := BoxShape3D.new()
		box.size = Vector3(1, 60, 60)
		shape.shape = box
		body.add_child(shape)
		body.position = b.pos + Vector3(4, 0, 0)
		root.add_child(body)

	await _lay(player, weapon, dist, b.pos + Vector3.UP * float(HEIGHTS[spot]))
	var aim: Vector3 = player.aim_direction()
	player.queue_free()
	if body != null:
		body.queue_free()
	await physics_frame

	a.intent.aim = aim
	b.intent.aim = Vector3.LEFT
	a.intent.block = true
	a.intent.attack = true
	var hurt: Array[Dictionary] = []
	var draw_ticks := roundi(Rules.DRAW_FULL / Rules.TICK) + 1 if Rules.can_draw(weapon) else 1
	for k in draw_ticks + 60:
		a.intent.attack = k < draw_ticks
		sim.step()
		for e in sim.events:
			if e.t == "hurt" and e.id == b.id:
				hurt.append(e.duplicate())
	_check(hurt.size() == 1, "%s : manqué" % label)
	if hurt.size() == 1:
		_check(hurt[0].get("head", false) == (spot == "tête"), "%s : mauvaise zone" % label)


## Tourne la caméra jusqu'à poser sur « point » le repère de cette distance, tel
## que l'affichage le dessine (entre 30 et 50 m, le même calcul).
func _lay(player: Player, weapon: String, dist: float, point: Vector3) -> void:
	for i in 10:
		await physics_frame # le bras de la caméra se place
		await process_frame
		var camera: Camera3D = player._camera
		var back := Hud.camera_setback(camera, player.global_position)
		var pixels := Hud.mark_pixels(dist, Rules.shot(weapon).speed, FOCAL, back)
		for mark: Array in Hud.drop_marks(weapon, 1.0, FOCAL, back):
			if mark[0] == int(dist):
				pixels = mark[1]
		var to := point - camera.global_position
		var now := -camera.global_basis.z
		player._yaw.rotation.y += wrapf(atan2(-to.x, -to.z) - atan2(-now.x, -now.z), -PI, PI)
		player._pitch.rotation.x += asin(to.normalized().y) + atan(pixels / FOCAL) - asin(now.y)
