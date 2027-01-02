extends SceneTree
## Planches des poses et des coups d'un combattant, sans île : une ligne par arme.
## xvfb-run -a godot --rendering-driver opengl3 --path . -s tools/capture_gestes.gd -- --out=captures
##     [--vue=profil|face|dos|dessus] [--scene=repos,course,coups,suite,divers] [--armes=sword,axe]
##     [--cadre=4.4 : mètres montrés, pour les armes longues] [--tuile=450 : pixels par image]
## scene=saut : le grand saut, en courant puis sur place, de l'élan à la réception ; scene=eau :
##     la marche dans l'eau, aux genoux, aux cuisses et à la taille (une ligne chacun).
## scene=tourne : il tourne sur place, d'un quart de tour par image ; scene=pente : il marche et
##     attend sur une côte de 25 degrés, en montant, en descendant et de travers.
## scene=gens : les personnes de src/creatures/folk.gd, une ligne par apparence, avec leur arme (repos,
##     pas, course, garde, coup, coup reçu, mort) ; --armes=goblin:0,lord:0 : sorte et rang.
## scene=betes : les animaux (repos, pas, course, attaque, mort).
## scene=portraits : les animaux immobiles, en grand, de profil, de trois quarts avant et arrière.
## scene=cavalier : un cavalier sur sa monture, à l'arrêt, au pas, au trot, au galop
##     (--armes=horse,film : plus une image par trentième de seconde, pour un clip).
## scene=montees : chaque arme à deux mains portée à cheval.
## scene=boss : les mini-boss (repos, marche, une attaque, coup reçu, mort) ;
##     --armes=troll:moss_log,troll_epaves:wreck_tide : celles-là seulement, une ligne par attaque.
## scene=film : une image par trentième de seconde de tout l'enchaînement, pour en faire un clip.

const FighterView := preload("res://src/view/fighter_view.gd")
const AnimalView := preload("res://src/view/animal_view.gd")
const Riding := preload("res://src/game/riding.gd")
const BEASTS := ["rabbit", "fox", "boar", "deer", "wolf", "bear", "horse"]
const BossView := preload("res://src/view/boss_view.gd")
const Catalog := preload("res://src/creatures/creature_catalog.gd")
const BossMoves := preload("res://src/creatures/boss_catalog.gd")
const BOSSES := {"troll": "troll_slam", "sorcerer": "menhir_crush", "sorcerer_raven": "raven_storm", "cursed_knight": "tomb_slab",
		"knight_thorns": "thorn_whip", "knight_swords": "nine_wheel", "magma_golem": "magma_fist"}
const CreaturesView := preload("res://src/view/creatures_view.gd")
const Folk := preload("res://src/creatures/folk.gd")
const FolkLooks := preload("res://src/view/folk_looks.gd")
const GOBLINS := ["goblin", "goblin_archer", "goblin_chief"]
const Rules := preload("res://src/game/rules.gd")

const WEAPONS := ["fists", "sword", "dagger", "axe", "mace", "spear", "bow", "crossbow", "lordblade", "troll_club", "warhammer", "halberd", "cutlass",
		"menhir_hammer", "thorn_sword", "ninth_blade", "obsidian_axe", "aurora_spear"]
const YAWS := {"profil": PI * 0.5, "face": PI * 0.86, "dos": 0.25, "dessus": 0.3}
const STEP := 1.0 / 60.0

var _view: SubViewport
var _camera: Camera3D
var _out := "captures"
var _yaw := 0.0
var _tile := Vector2i(300, 300)


func _initialize() -> void:
	_run.call_deferred()


func _run() -> void:
	var asked := {"vue": "face", "scene": "repos,course,coups,suite,divers", "armes": ",".join(WEAPONS), "cadre": "2.6", "tuile": "300"}
	for arg in OS.get_cmdline_user_args():
		var parts := arg.trim_prefix("--").split("=")
		if parts[0] == "out":
			_out = parts[1]
		elif parts.size() == 2:
			asked[parts[0]] = parts[1]
	DirAccess.make_dir_recursive_absolute(_out)
	_tile = Vector2i.ONE * int(asked.tuile)
	_build(asked.vue)
	_camera.size = float(asked.cadre)
	for scene: String in String(asked.scene).split(","):
		await call("_" + scene, String(asked.armes).split(","), "%s_%s.png" % [scene, asked.vue])
	quit()


func _build(from: String) -> void:
	_view = SubViewport.new()
	_view.size = _tile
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
	var sheet := Image.create(_tile.x * columns, _tile.y * rows.size(), false, Image.FORMAT_RGB8)
	for r in rows.size():
		var fighter := _fighter(rows[r])
		for c in columns:
			act.call(fighter, rows[r], c)
			sheet.blit_rect(await _shot(), Rect2i(Vector2i.ZERO, _tile), Vector2i(c, r) * _tile)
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
	var sheet := Image.create(_tile.x * cases.size(), _tile.y * 2, false, Image.FORMAT_RGB8)
	for row in 2:
		for c in cases.size():
			var f := _fighter(cases[c][0].weapon, cases[c][0]) if row == 0 else _goblin(cases[c][0])
			f._speed = cases[c][1]
			_play(f, 0.8)
			if cases[c][2] == "attack":
				f.play_attack(cases[c][0].weapon)
				_play(f, float(Rules.WEAPONS[cases[c][0].weapon].windup) * 0.75)
			sheet.blit_rect(await _shot(), Rect2i(Vector2i.ZERO, _tile), Vector2i(c, row) * _tile)
			f.free()
	sheet.save_png(_out.path_join(file))


## Le grand saut (Rules.JUMP) : une ligne en courant, une sur place, par arme.
func _saut(weapons: Array, file: String) -> void:
	var rows := []
	for w: String in weapons:
		rows.append_array([w, w])
	var state := {"row": -1}
	var times := [0.02, 0.12, 0.35, 0.60, 0.85, 1.10, 1.35, 1.48, 1.56, 1.66, 1.80, 2.00]
	await _sheet(file, rows, times.size(), func(f: FighterView, _w: String, c: int) -> void:
		if c == 0:
			state.row += 1
			state.t = 0.0
		var run := float(Rules.JUMP.speed) if int(state.row) % 2 == 0 else 0.0
		if c == 0 and run > 0.0:
			f._speed = 7.5
			_play(f, 0.6 + 0.13)
		while float(state.t) < float(times[c]):
			state.t += STEP
			var up := Rules.jump_up() * float(state.t) - 0.5 * float(Rules.JUMP.gravity) * pow(state.t, 2.0)
			f._leaping = up > 0.0
			f.position.y = maxf(up, 0.0)
			f._speed = (run if up > 0.0 else 7.5) if run > 0.0 else 0.0
			f._animate(STEP)
		_look(f.position + Vector3(0, 0.95, -0.15)))


## La marche dans l'eau : genoux, cuisses, taille ; l'eau est montrée par une nappe claire.
func _eau(weapons: Array, file: String) -> void:
	var depths := [0.35, 0.65, 1.05]
	var sheet := MeshInstance3D.new()
	var plane := PlaneMesh.new()
	plane.size = Vector2(9, 9)
	var paint := StandardMaterial3D.new()
	paint.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	paint.albedo_color = Color(0.35, 0.60, 0.75, 0.45)
	plane.material = paint
	sheet.mesh = plane
	_view.add_child(sheet)
	var state := {"row": -1}
	await _sheet(file, [weapons[0], weapons[0], weapons[0]], 8, func(f: FighterView, _w: String, c: int) -> void:
		if c == 0:
			state.row += 1
			var depth: float = depths[state.row]
			sheet.position.y = depth
			FighterView.Footing.water = func(_at: Vector3) -> float: return depth
			f._speed = 5.0 * Rules.wade_pace(depth)
			_play(f, 1.2)
		else:
			_play(f, 1.0 / (8.0 * f._motion.cadence(f._speed))))
	FighterView.Footing.water = Callable()
	sheet.free()


## Tourner sur place : le corps tourne de 90 degrés en une seconde, puis s'arrête.
func _tourne(weapons: Array, file: String) -> void:
	await _sheet(file, weapons, 12, func(f: FighterView, _w: String, c: int) -> void:
		if c == 0:
			_play(f, 0.5)
		for k in 6:
			if f.rotation.y < PI:
				f.rotation.y += deg_to_rad(150.0) * STEP
			f._animate(STEP)
		_look(f.position + Vector3(0, 0.95, 0)))


## Sur une côte : arrêté puis en marche, face à la montée, à la descente, puis en travers.
func _pente(weapons: Array, file: String) -> void:
	var tilt := tan(deg_to_rad(25.0))
	FighterView.Footing.ground = func(x: float, _z: float) -> float: return x * tilt
	var hill := MeshInstance3D.new()
	var plane := PlaneMesh.new()
	plane.size = Vector2(12, 6)
	var paint := StandardMaterial3D.new()
	paint.albedo_color = Color(0.42, 0.52, 0.32)
	plane.material = paint
	hill.mesh = plane
	hill.rotation.z = atan(tilt)
	_view.add_child(hill)
	var state := {"row": -1}
	var headings := [-PI * 0.5, PI * 0.5, 0.0]
	await _sheet(file, [weapons[0], weapons[0], weapons[0]], 9, func(f: FighterView, _w: String, c: int) -> void:
		if c == 0:
			state.row += 1
			f.rotation.y = headings[state.row]
			f._last_turn = f.rotation.y
			f._way = Vector3.FORWARD.rotated(Vector3.UP, f.rotation.y)
			_play(f, 0.6)
		else:
			f._speed = 4.0
			_play(f, 0.5 if c == 1 else 1.0 / (8.0 * f._motion.cadence(f._speed)))
		_look(f.position + Vector3(0, 0.95, 0)))
	FighterView.Footing.ground = Callable()
	hill.free()


const FOLK_ACTS: Array = [["walk", 0.0, 0.8], ["walk", 1.6, 0.8], ["walk", 1.6, 0.28], ["walk", 5.0, 0.6], ["walk", 5.0, 0.17],
		["guard", true, 0.4], ["guard", false, 0.5], ["attack", 0.7, 0.0], ["attack", 1.0, 0.0], ["wait", 0.0, 0.12],
		["hurt", 0.0, 0.10], ["death", 0.0, 0.35], ["death", 0.0, 0.45], ["death", 0.0, 1.0]]


## Les gens et leur modèle, avec l'arme que leur donne le catalogue.
func _gens(asked: Array, file: String) -> void:
	var rows: Array = []
	for name: String in asked:
		if name.contains(":"):
			rows.append([name.get_slice(":", 0), int(name.get_slice(":", 1))])
	if rows.is_empty():
		for kind: String in Folk.LOOKS:
			for breed: int in Folk.of(kind).size():
				rows.append([kind, breed])
	var sheet := Image.create(_tile.x * FOLK_ACTS.size(), _tile.y * rows.size(), false, Image.FORMAT_RGB8)
	for r in rows.size():
		var f := _person(rows[r][0], rows[r][1])
		var windup := 0.0
		for c in FOLK_ACTS.size():
			var act: Array = FOLK_ACTS[c]
			match act[0]:
				"walk":
					f._speed = act[1]
				"guard":
					f._speed = 0.0
					f.anim.guard = act[1]
				"attack" when f.CombatAnim.is_ranged(f.weapon):
					f.anim.draw = act[1]
					_play(f, 0.5)
				"wait" when f.CombatAnim.is_ranged(f.weapon):
					f.anim.draw = -1.0
					f.play_attack(f.weapon)
				"attack":
					if windup == 0.0:
						f.play_attack(f.weapon)
					var until: float = f.anim.windup() * float(act[1])
					_play(f, until - windup)
					windup = until
				"hurt":
					_play(f, 0.6)
					f.play_hurt("hit", f.position + Vector3(0, 0, -1))
				"death":
					if not f.dying:
						f.play_death()
			if f.dying:
				for k in roundi(float(act[2]) / STEP):
					f._animate_death(STEP)
			else:
				_play(f, act[2])
			_look(f.position + Vector3(0, 0.95, -0.1) * f.scale.y)
			sheet.blit_rect(await _shot(), Rect2i(Vector2i.ZERO, _tile), Vector2i(c, r) * _tile)
		f.free()
	sheet.save_png(_out.path_join(file))


func _person(kind: String, breed: int) -> FighterView:
	var stats: Dictionary = Catalog.KINDS[kind]
	var view: FighterView = CreaturesView.make(kind)
	_view.add_child(view)
	view.setup({"id": 1, "kind": kind, "breed": breed, "weapon": FolkLooks.arms(kind, breed)[0],
			"armor": stats.get("armor", 0), "shield": stats.get("shield", 0)})
	view.set_process(false)
	_play(view, 0.3)
	return view


func _goblin(info: Dictionary) -> FighterView:
	var all := {"id": 2, "kind": GOBLINS[int(info.get("armor", 0)) % GOBLINS.size()]}
	var goblin: FighterView = CreaturesView.make(all.kind)
	_view.add_child(goblin)
	all.merge(info)
	goblin.setup(all)
	goblin.set_process(false)
	_play(goblin, 0.5)
	return goblin


## Les bêtes : repos, pas, course, attaque, coup reçu, mort. --armes=wolf,bear pour choisir.
func _betes(asked: Array, file: String) -> void:
	var kinds: Array = asked if AnimalView.SHAPES.has(asked[0]) else BEASTS
	var acts: Array = [[0.0, 0.5], [0.0, 2.2], [1.6, 0.6], [1.6, 0.12], [1.6, 0.12], [-1.0, 0.5], [-1.0, 0.07], [-1.0, 0.07],
			["attack", 0.1], ["", 0.12], ["", 0.12], ["death", 0.3], ["", 2.0]]
	var sheet := Image.create(_tile.x * acts.size(), _tile.y * kinds.size(), false, Image.FORMAT_RGB8)
	for r in kinds.size():
		var shape: Dictionary = AnimalView.SHAPES[kinds[r]]
		var beast := AnimalView.new()
		_view.add_child(beast)
		beast.setup({"id": 3, "kind": kinds[r], "pos": Vector3.ZERO, "heading": 0.0, "speed": 0.0})
		beast.set_process(false)
		_camera.size = clampf(float(shape.long) * 2.0 + float(shape.leg), 1.3, 4.2)
		_look(Vector3(0, (float(shape.leg) + float(shape.deep)) * 0.6, 0), _camera.size * 0.25)
		for c in acts.size():
			var act: Variant = acts[c][0]
			if act is float:
				beast._speed = float(Riding.stats(kinds[r]).get("run", 7.0)) if act < 0.0 else float(act)
			elif act == "attack":
				beast._speed = 0.0
				beast.play_attack("fangs")
			elif act == "death":
				beast.play_death()
			for k in roundi(float(acts[c][1]) * 60.0):
				beast._process(STEP)
				beast.position = Vector3.ZERO
			sheet.blit_rect(await _shot(), Rect2i(Vector2i.ZERO, _tile), Vector2i(c, r) * _tile)
		beast.free()
	sheet.save_png(_out.path_join(file))
	_camera.size = 2.6


## Les modèles des bêtes, en grand : profil, trois quarts avant, trois quarts arrière.
func _portraits(asked: Array, file: String) -> void:
	var kinds: Array = asked if AnimalView.SHAPES.has(asked[0]) else BEASTS
	var tile := Vector2i(640, 520)
	var yaws: Array = [PI * 0.5, PI * 0.78, 0.45]
	_view.size = tile
	var sheet := Image.create(tile.x * yaws.size(), tile.y * kinds.size(), false, Image.FORMAT_RGB8)
	var keep := _yaw
	for r in kinds.size():
		var shape: Dictionary = AnimalView.SHAPES[kinds[r]]
		var beast := AnimalView.new()
		_view.add_child(beast)
		beast.setup({"id": 3, "kind": kinds[r], "pos": Vector3.ZERO, "heading": 0.0, "speed": 0.0})
		beast.set_process(false)
		beast._motion._clock = 0.0 # tête haute, sans brouter
		for k in 30:
			beast._process(STEP)
		var high := float(shape.leg) + float(shape.deep) + maxf(float(shape.neck[1]), 0.0) + float(shape.head[1])
		_camera.size = maxf(float(shape.long) + (float(shape.neck[0]) + float(shape.head[2]) + float(shape.snout[2])) * 1.2, high) * 1.12
		for c in yaws.size():
			_yaw = yaws[c]
			_look(Vector3(0, high * 0.48, -(float(shape.neck[0]) + float(shape.head[2])) * 0.5), _camera.size * 0.22)
			sheet.blit_rect(await _shot(), Rect2i(Vector2i.ZERO, tile), Vector2i(c, r) * tile)
		beast.free()
	sheet.save_png(_out.path_join(file))
	_yaw = keep
	_view.size = _tile
	_camera.size = 2.6


## Le cavalier et sa monture : arrêt, pas, trot, galop, quatre images par allure.
func _cavalier(asked: Array, file: String) -> void:
	var kind: String = asked[0] if AnimalView.SHAPES.has(asked[0]) else "horse"
	var speeds: Array = [0.0, 1.6, 4.5, 11.0]
	var tile := Vector2i(520, 520)
	_view.size = tile
	_camera.size = 3.6
	_look(Vector3(0, 1.35, -0.3), 0.6)
	var sheet := Image.create(tile.x * 4, tile.y * speeds.size(), false, Image.FORMAT_RGB8)
	var beast := AnimalView.new()
	_view.add_child(beast)
	beast.setup({"id": 3, "kind": kind, "pos": Vector3.ZERO, "heading": 0.0, "speed": 0.0})
	beast.set_process(false)
	beast._motion._clock = 0.0
	var rider := _fighter("sword", {"mount": kind})
	rider.seat_of = beast.seat
	for r in speeds.size():
		beast._speed = speeds[r]
		rider._speed = speeds[r]
		for c in 4:
			# Un quart de tour de pattes entre deux images.
			var from: float = beast._motion.phase
			for k in 240:
				beast._process(STEP)
				beast.position = Vector3.ZERO
				rider._animate(STEP)
				if k >= 50 and (speeds[r] == 0.0 or fposmod(beast._motion.phase - from, 1.0) >= 0.25) and (c > 0 or k >= 90):
					break
			sheet.blit_rect(await _shot(), Rect2i(Vector2i.ZERO, tile), Vector2i(c, r) * tile)
	if asked.has("film"): # --armes=horse,film : en plus, une image par trentième de seconde
		var n := 0
		for speed: float in speeds:
			beast._speed = speed
			rider._speed = speed
			for k in 150:
				beast._process(STEP)
				beast.position = Vector3.ZERO
				rider._animate(STEP)
				if k % 2 == 1:
					n += 1
					(await _shot()).save_jpg(_out.path_join("cavalier_%04d.jpg" % n), 0.92)
	beast.free()
	rider.free()
	sheet.save_png(_out.path_join(file))
	_view.size = _tile
	_camera.size = 2.6


## En selle avec une arme à deux mains : à l'arrêt, au trot, au galop, arme levée, à l'impact,
## la suite, puis en garde (ou l'arc bandé). --armes=menhir_hammer,halberd pour choisir.
func _montees(asked: Array, file: String) -> void:
	var weapons := asked.filter(func(w: String) -> bool: return Rules.WEAPONS.has(w) and (int(Rules.WEAPONS[w].hands) == 2
			or FighterView.CombatAnim.Gestures.CARRY.get(w, {}).has("grip")))
	var sheet := Image.create(_tile.x * 7, _tile.y * weapons.size(), false, Image.FORMAT_RGB8)
	for r in weapons.size():
		var w: String = weapons[r]
		var beast := AnimalView.new()
		_view.add_child(beast)
		beast.setup({"id": 3, "kind": "horse", "pos": Vector3.ZERO, "heading": 0.0, "speed": 0.0})
		beast.set_process(false)
		var rider := _fighter(w, {"mount": "horse"})
		rider.seat_of = beast.seat
		_look(Vector3(0, 1.75, -0.3), 0.9)
		var step := func(seconds: float, speed: float) -> void:
			beast._speed = speed
			rider._speed = speed
			for k in maxi(roundi(seconds / STEP), 1):
				beast._process(STEP)
				beast.position = Vector3.ZERO
				rider._animate(STEP)
		var wind: float = Rules.WEAPONS[w].windup
		for c in 7:
			match c:
				0, 1, 2:
					step.call(1.5, [0.0, 4.5, 11.0][c])
				3:
					step.call(1.5, 0.0)
					if _ranged(w):
						rider.anim.aiming = true
						rider.anim.draw = 0.9 if w == "bow" else -1.0
						step.call(0.6, 0.0)
					else:
						rider.play_attack(w)
						step.call(wind * 0.6, 0.0)
				4:
					if not _ranged(w):
						step.call(wind * 0.4, 0.0)
				5:
					if not _ranged(w):
						step.call(0.1, 0.0)
				6:
					rider.anim.aiming = false
					rider.anim.draw = -1.0
					step.call(1.5, 0.0)
					rider.anim.guard = not _ranged(w)
					step.call(0.6, 0.0)
			sheet.blit_rect(await _shot(), Rect2i(Vector2i.ZERO, _tile), Vector2i(c, r) * _tile)
		beast.free()
		rider.free()
	sheet.save_png(_out.path_join(file))


## Les mini-boss : repos, marche, leur attaque (élan, tenue, impact, suite), coup reçu, mort.
func _boss(asked: Array, file: String) -> void:
	var rows: Array = asked.filter(func(a: String) -> bool: return ":" in a).map(func(a: String) -> Array: return Array(a.split(":")))
	if rows.is_empty():
		for kind: String in BOSSES:
			rows.append([kind, BOSSES[kind]])
	var acts: Array = [["", 0.5], ["", 1.6], ["walk", 0.8], ["", 0.15], ["", 0.15], ["", 0.15], ["warn", 0.35], ["", 0.4],
			["hit", 0.0], ["", 0.15], ["", 0.5], ["hurt", 0.08], ["death", 0.35], ["", 0.5], ["", 2.0]]
	var sheet := Image.create(_tile.x * acts.size(), _tile.y * rows.size(), false, Image.FORMAT_RGB8)
	for r in rows.size():
		var kind: String = rows[r][0]
		var boss := BossView.new()
		_view.add_child(boss)
		boss.setup({"id": 3, "kind": kind, "pos": Vector3.ZERO, "heading": 0.0, "speed": 0.0, "health": 1.0})
		boss.set_process(false)
		_camera.size = float(Catalog.KINDS[kind].tall) * 1.45
		_look(Vector3(0, float(Catalog.KINDS[kind].tall) * 0.42, 0), _camera.size * 0.2)
		var windup: float = BossMoves.MOVES[rows[r][1]].windup
		var pace := 0.0
		var at := Vector3.ZERO
		for c in acts.size():
			var seconds: float = acts[c][1]
			match acts[c][0]:
				"walk":
					pace = float(Catalog.KINDS[kind].pace) * Rules.WALK_SPEED
				"warn":
					pace = 0.0
					boss.play_warn(rows[r][1], [], windup)
				"hit":
					seconds = windup - 0.75
				"hurt":
					boss.play_hurt()
				"death":
					boss.play_death()
					_camera.size *= 1.5
			for k in roundi(seconds * 60.0):
				at.z -= pace * STEP
				if k % 6 == 0: # une nouvelle tous les dixièmes de seconde, comme en partie
					boss.apply({"pos": at})
				boss._process(STEP)
			_look(boss.position + Vector3(0, float(Catalog.KINDS[kind].tall) * 0.42, 0), _camera.size * 0.2)
			sheet.blit_rect(await _shot(), Rect2i(Vector2i.ZERO, _tile), Vector2i(c, r) * _tile)
		boss.free()
	sheet.save_png(_out.path_join(file))
	_camera.size = 2.6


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
