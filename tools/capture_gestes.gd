extends SceneTree
## Planches des poses et des coups d'un combattant, sans île : une ligne par arme.
## xvfb-run -a godot --rendering-driver opengl3 --path . -s tools/capture_gestes.gd -- --out=captures
##     [--vue=profil|face|dos|dessus] [--scene=repos,course,coups,suite,divers] [--armes=sword,axe]
## scene=film : une image par trentième de seconde de tout l'enchaînement, pour en faire un clip.

const FighterView := preload("res://src/view/fighter_view.gd")
const GoblinView := preload("res://src/view/goblin_view.gd")
const GOBLINS := ["goblin", "goblin_archer", "goblin_chief"]
const Rules := preload("res://src/game/rules.gd")

const TILE := Vector2i(300, 300)
const WEAPONS := ["fists", "sword", "dagger", "axe", "mace", "spear", "bow", "crossbow", "lordblade", "troll_club"]
const YAWS := {"profil": PI * 0.5, "face": PI * 0.86, "dos": 0.25, "dessus": 0.3}
const STEP := 1.0 / 60.0

var _view: SubViewport
var _camera: Camera3D
var _out := "captures"
var _yaw := 0.0


func _initialize() -> void:
	_run.call_deferred()


func _run() -> void:
	var asked := {"vue": "face", "scene": "repos,course,coups,suite,divers", "armes": ",".join(WEAPONS)}
	for arg in OS.get_cmdline_user_args():
		var parts := arg.trim_prefix("--").split("=")
		if parts[0] == "out":
			_out = parts[1]
		elif parts.size() == 2:
			asked[parts[0]] = parts[1]
	DirAccess.make_dir_recursive_absolute(_out)
	_build(asked.vue)
	for scene: String in String(asked.scene).split(","):
		await call("_" + scene, String(asked.armes).split(","), "%s_%s.png" % [scene, asked.vue])
	quit()


func _build(from: String) -> void:
	_view = SubViewport.new()
	_view.size = TILE
	_view.own_world_3d = true
	_view.msaa_3d = Viewport.MSAA_4X
	_view.render_target_update_mode = SubViewport.UPDATE_ALWAYS
	root.add_child(_view)
	var env := WorldEnvironment.new()
	env.environment = Environment.new()
	env.environment.background_mode = Environment.BG_COLOR
	env.environment.background_color = Color(0.36, 0.43, 0.46)
	env.environment.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	env.environment.ambient_light_color = Color(0.62, 0.64, 0.70)
	_view.add_child(env)
	var sun := DirectionalLight3D.new()
	sun.rotation = Vector3(-0.8, 2.4, 0)
	sun.light_energy = 1.3
	_view.add_child(sun)
	var ground := MeshInstance3D.new()
	var plane := PlaneMesh.new()
	plane.size = Vector2(12, 12)
	var paint := StandardMaterial3D.new()
	paint.albedo_color = Color(0.33, 0.40, 0.27)
	plane.material = paint
	ground.mesh = plane
	_view.add_child(ground)
	_yaw = YAWS[from]
	_camera = Camera3D.new()
	_camera.projection = Camera3D.PROJECTION_ORTHOGONAL
	_camera.size = 2.6
	_view.add_child(_camera)
	_camera.make_current()
	# Le personnage regarde vers -Z : la caméra tourne autour de lui.
	var up := 3.0 if from == "dessus" else 1.0
	_look(Vector3(0, 1.1, -0.25), up)


func _look(at: Vector3, up := 1.0) -> void:
	_camera.position = at + Vector3(sin(_yaw), 0.0, cos(_yaw)) * 6.0 + Vector3.UP * up
	_camera.look_at(at)


func _fighter(weapon: String, info := {}) -> FighterView:
	var fighter := FighterView.new()
	_view.add_child(fighter)
	var all := {"id": 1, "weapon": weapon, "armor": 0, "look": "azur/uni/courte"}
	all.merge(info, true)
	fighter.setup(all)
	fighter.set_process(false)
	_play(fighter, 0.5)
	return fighter


func _play(fighter: FighterView, seconds: float) -> void:
	for k in maxi(roundi(seconds / STEP), 0):
		fighter._animate(STEP)


func _shot() -> Image:
	await process_frame
	await RenderingServer.frame_post_draw
	var shot := _view.get_texture().get_image()
	shot.convert(Image.FORMAT_RGB8)
	return shot


## columns : liste de Callable(fighter) à jouer avant chaque image.
func _sheet(file: String, rows: Array, columns: int, act: Callable) -> void:
	var sheet := Image.create(TILE.x * columns, TILE.y * rows.size(), false, Image.FORMAT_RGB8)
	for r in rows.size():
		var fighter := _fighter(rows[r])
		for c in columns:
			act.call(fighter, rows[r], c)
			sheet.blit_rect(await _shot(), Rect2i(Vector2i.ZERO, TILE), Vector2i(c, r) * TILE)
		fighter.free()
	sheet.save_png(_out.path_join(file))


## Repos, marche, course, garde, garde avec bouclier, accroupi, viser ou en alerte.
func _repos(weapons: Array, file: String) -> void:
	await _sheet(file, weapons, 7, func(f: FighterView, w: String, c: int) -> void:
		f._speed = [0.0, 4.2, 7.5, 0.0, 0.0, 0.0, 0.0][c]
		f.anim.guard = c in [3, 4] and not _ranged(w)
		f._set_shield(2 if c == 4 else 0)
		f._set_crouched(c == 5)
		f.anim.aiming = c == 6 and _ranged(w)
		f.anim.draw = 0.9 if c == 6 and w == "bow" else -1.0
		if c == 6 and not _ranged(w):
			f.anim._alert = 4.0
		_play(f, 0.7))


func _ranged(weapon: String) -> bool:
	return float(Rules.WEAPONS[weapon].speed) > 0.0


## Un tour de jambes, en marchant puis en courant.
func _course(_weapons: Array, file: String) -> void:
	await _sheet(file, ["fists", "sword", "fists", "spear"], 8, func(f: FighterView, w: String, c: int) -> void:
		var speed := 7.5 if f.get_index() % 1 == 0 and w != "fists" else 4.2
		if c == 0:
			f._speed = speed
			_play(f, 0.8)
			f._motion.phase = 0.0
			f._motion.advance(0.0, {})
			f._animate(0.0001)
		else:
			_play(f, 0.0)
			f._animate(1.0 / (8.0 * f._motion.cadence(speed))))


## Un coup : armé, trois images de frappe, impact, suite, retour.
func _coups(weapons: Array, file: String) -> void:
	await _strikes(weapons, file, 0)


## Le coup suivant de l'enchaînement.
func _suite(weapons: Array, file: String) -> void:
	await _strikes(weapons, file, 1)


func _strikes(weapons: Array, file: String, variant: int) -> void:
	var melee := weapons.filter(func(w: String) -> bool: return not _ranged(w))
	await _sheet(file, melee, 8, func(f: FighterView, w: String, c: int) -> void:
		var wind: float = Rules.WEAPONS[w].windup
		var times := [wind * 0.35, wind * 0.7, wind * 0.85, wind * 0.93, wind, wind + 0.05, wind + 0.1, wind + 0.35]
		if c == 0:
			f.play_attack(w)
			f.anim.variant = variant
			f._animate(times[0])
		else:
			for k in 4:
				f._animate((times[c] - times[c - 1]) / 4.0))


## Mouvements sans arme propre : saut, réception, roulade, vacillement, coup reçu, mort.
func _divers(_weapons: Array, file: String) -> void:
	await _sheet(file, ["roll", "hurt", "daze", "death"].map(func(_n: String) -> String: return "sword"), 8, _various.bind({"row": -1}))


func _various(f: FighterView, _w: String, c: int, state: Dictionary) -> void:
	if c == 0:
		state.row += 1
	match state.row:
		0:
			if c == 0:
				f.anim.play_roll(Vector3.FORWARD)
			f._animate(0.06)
		1:
			if c == 0:
				f.play_hurt("head", f.position + Vector3(0, 0, -1))
			f._animate(0.04)
		2:
			f.anim.stagger = c < 6
			_play(f, 0.12)
		3:
			if c == 0:
				f.position.z = -0.9 # il tombe vers le milieu de l'image
				f.play_death()
			f._animate_death(0.11)


## Autres corps et autres états : armure complète, en selle, luth, gobelin.
func _etats(_weapons: Array, file: String) -> void:
	var cases: Array = [
		[{"weapon": "sword", "armor": 3, "boots": 3}, 0.0, ""], [{"weapon": "sword", "armor": 3, "boots": 3}, 7.5, ""],
		[{"weapon": "axe", "armor": 2}, 0.0, "attack"], [{"weapon": "sword", "mount": "horse"}, 0.0, ""],
		[{"weapon": "sword", "mount": "horse"}, 9.0, "attack"], [{"weapon": "lute", "air": 1}, 0.0, ""],
		[{"weapon": "spear", "armor": 1, "shield": 2, "guard": true}, 0.0, ""], [{"weapon": "bow", "crouch": true}, 0.0, ""]]
	var sheet := Image.create(TILE.x * cases.size(), TILE.y * 2, false, Image.FORMAT_RGB8)
	for row in 2:
		for c in cases.size():
			var f := _fighter(cases[c][0].weapon, cases[c][0]) if row == 0 else _goblin(cases[c][0])
			f._speed = cases[c][1]
			_play(f, 0.8)
			if cases[c][2] == "attack":
				f.play_attack(cases[c][0].weapon)
				_play(f, float(Rules.WEAPONS[cases[c][0].weapon].windup) * 0.75)
			sheet.blit_rect(await _shot(), Rect2i(Vector2i.ZERO, TILE), Vector2i(c, row) * TILE)
			f.free()
	sheet.save_png(_out.path_join(file))


func _goblin(info: Dictionary) -> FighterView:
	var goblin: FighterView = GoblinView.new()
	_view.add_child(goblin)
	var all := {"id": 2, "kind": GOBLINS[int(info.get("armor", 0)) % GOBLINS.size()]}
	all.merge(info)
	goblin.setup(all)
	goblin.set_process(false)
	_play(goblin, 0.5)
	return goblin


## Tout l'enchaînement, image par image : film_0001.png…
func _film(weapons: Array, _file: String) -> void:
	var n := 0
	for w: String in weapons:
		var f := _fighter(w)
		for part: Array in [[0.0, 1.0, ""], [4.2, 1.1, ""], [7.5, 1.3, ""], [0.0, 0.7, ""], [0.0, 0.8, "attack"], [0.0, 1.4, "attack"]]:
			f._speed = part[0]
			if part[2] == "attack":
				f.play_attack(w)
			for k in roundi(float(part[1]) * 30.0):
				f._animate(1.0 / 60.0)
				f._animate(1.0 / 60.0)
				n += 1
				(await _shot()).save_jpg(_out.path_join("film_%04d.jpg" % n), 0.92)
		f.free()
