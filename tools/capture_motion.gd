extends SceneTree
## Bandes d'images d'une créature en mouvement, pour juger ses gestes : elle avance sur un damier qui
## défile dessous, une image toutes les « pas » secondes. Une ligne par geste.
## xvfb-run -a godot --audio-driver Dummy --rendering-driver opengl3 --path . -s tools/capture_motion.gd -- \
##     --out=captures --kind=wolf --breed=0 --gestes=pas,trot,galop,graze,attaque,touche,mort
## Gestes : pas, trot, galop, repos, virage, arret, attaque, touche, mort, une occupation de
## beast_manners.gd (graze, sit, stand…) ou « vitesse:4.4 ». Options : --vue=profil|face|dos|trois,
## --images=12 (sur --colonnes=6 : plusieurs lignes par geste), --pas=0.05, --tuile=320, --cadre=1.0 (plus grand : de plus loin), --film (une image par
## trentième de seconde dans <out>/film_<kind>/, à assembler avec ffmpeg), --seconds=3 (durée d'un geste filmé),
## --pente=20 (degrés, elle monte ; négatif : elle descend).
## Un boss (« figure » de creature_catalog.gd) avance vraiment, une nouvelle tous les dixièmes de seconde comme en
## partie, et la caméra le suit : pas, repos, tourne, virage, arret, touche, mort, reveil, essouffle, ou une
## attaque de boss_catalog.gd par son nom ; --avant=0.4 : secondes montrées avant son annonce. Un dragon aussi, avec
## en plus vol, envol, pose (dragon_quest.gd : ses cercles au-dessus du plateau, en montant, en descendant) et chute (tué en vol).

const CreaturesView := preload("res://src/view/creatures_view.gd")
const AnimalView := preload("res://src/view/animal_view.gd")
const Manners := preload("res://src/view/beast_manners.gd")
const Catalog := preload("res://src/creatures/creature_catalog.gd")
const Rules := preload("res://src/game/rules.gd")
const Footing := preload("res://src/view/footing.gd")
const BossView := preload("res://src/view/boss_view.gd")
const DragonView := preload("res://src/view/dragon_view.gd")
const Dragon := preload("res://src/world/dragon_catalog.gd")
const Moves := preload("res://src/creatures/boss_catalog.gd")
const BossMoves := preload("res://src/creatures/boss_moves.gd")
const Flat := preload("res://tools/capture_attaques.gd").Flat
const Someone := preload("res://tools/capture_attaques.gd").Someone

const STEP := 1.0 / 60.0
const YAWS := {"profil": PI * 0.5, "face": PI * 0.86, "dos": 0.35, "trois": PI * 0.70, "gauche": -PI * 0.5}
## Vitesse montrée (m/s) de chaque geste de marche, en part de la première et de la dernière allure.
const PACES := {"pas": 1.2, "trot": 4.4, "galop": 8.5}

var _view: SubViewport
var _camera: Camera3D
var _floor: ShaderMaterial
var _asked := {"out": "captures", "kind": "wolf", "breed": "0", "gestes": "pas,trot,galop,repos,attaque,touche,mort", "vue": "profil",
		"images": "12", "pas": "0.05", "tuile": "320", "cadre": "1.0", "seconds": "3", "pente": "0", "avant": "0.4", "loin": "9"}
var _speed := 0.0
var _turn := 0.0
var _run_by := 0.0
var _heading := 0.0
var _place := Vector3.ZERO   ## boss : où la partie le met
var _told := 0.0             ## … secondes depuis la dernière nouvelle
var _warn := ""              ## … attaque à annoncer dans « _until »
var _until := INF
var _hop := Vector3.INF      ## … où elle le mène, à l'impact
var _wake := 1.0
var _flight := -1.0          ## dragon : secondes depuis son envol, -1 au sol
var _eye := Vector3.ZERO


func _initialize() -> void:
	_run.call_deferred()


func _run() -> void:
	for arg in OS.get_cmdline_user_args():
		var parts := arg.trim_prefix("--").split("=")
		_asked[parts[0]] = parts[1] if parts.size() == 2 else "1"
	DirAccess.make_dir_recursive_absolute(_asked.out)
	_build()
	var acts := String(_asked.gestes).split(",")
	for kind: String in String(_asked.kind).split(","):
		if _asked.has("film"):
			await _film(kind, acts)
		else:
			await _sheet(kind, acts)
	quit()


func _creature(kind: String) -> Node3D:
	var view := CreaturesView.make(kind)
	_view.add_child(view)
	view.setup({"id": 3, "kind": kind, "breed": int(_asked.breed), "pos": Vector3.ZERO, "heading": 0.0, "speed": 0.0, "health": 1.0})
	view.set_process(false)
	if _big(view):
		view._bar.layers = 2 # son nom cacherait la rangée du dessus
	return view


## Un boss ou un dragon : la partie le déplace pour de vrai.
func _big(view: Node3D) -> bool:
	return view is BossView or view is DragonView


func _frame(kind: String) -> void:
	var tall: float = Catalog.KINDS[kind].tall
	var long: float = AnimalView.SHAPES[kind].long if AnimalView.SHAPES.has(kind) else tall * 0.7
	var size := maxf(tall * 1.5, long * 1.5 + tall * 0.75) * float(_asked.cadre)
	_camera.size = size
	var at := Vector3(0, minf(size * 0.36, tall * 0.62), -0.10 * long)
	var yaw: float = YAWS[_asked.vue]
	_camera.position = at + Vector3(sin(yaw), 0.16, cos(yaw)) * 12.0
	_camera.look_at(at)
	_eye = _camera.position


## Met la créature dans l'état voulu au début d'un geste.
func _begin(view: Node3D, act: String) -> void:
	_speed = 0.0
	_turn = 0.0
	_place = Vector3.ZERO
	_heading = 0.0
	_until = INF
	_hop = Vector3.INF
	_flight = -1.0
	if _big(view):
		_begin_boss(view, act)
	elif act in PACES or act.begins_with("vitesse:"):
		_speed = PACES[act] if act in PACES else float(act.get_slice(":", 1))
		_play(view, 2.5)
	elif act == "virage":
		_speed = 4.4
		_turn = 1.6
		_play(view, 2.0)
	elif act == "tourne":
		_turn = 1.4
		_play(view, 1.0)
	elif act == "arret":
		_speed = 5.0
		_play(view, 2.0)
		_speed = 0.0
	elif act == "depart":
		_play(view, 1.0)
		_speed = 5.0
	elif act == "attaque":
		_play(view, 1.0)
		view.play_attack("fangs")
	elif act == "touche":
		_play(view, 1.0)
		view.play_hurt()
	elif act == "mort":
		_play(view, 0.5)
		view.play_death()
	elif act == "mort_course":
		_speed = 8.0
		_play(view, 2.0)
		view.play_death()
	else:
		_play(view, 0.4)
		if view.get("_motion") != null and Manners.ACTS.has(act):
			view._motion._act = act
			view._motion._act_time = 0.0
			view._motion._act_long = 30.0 if act != "shake" else 1.05
			if act != "shake" and act != "paw":
				_play(view, 1.6)


func _begin_boss(view: Node3D, act: String) -> void:
	var pace := float(Catalog.KINDS[view._kind].pace) * Rules.WALK_SPEED
	if Moves.MOVES.has(act):
		if act == Dragon.RAIN: # il la crache du ciel
			_flight = Dragon.FLIGHT_RISE
		_play(view, 1.0)
		_warn = act
		_until = float(_asked.avant)
		return
	match act:
		"pas", "arret":
			_speed = pace
			_play(view, 2.0)
			_speed = pace if act == "pas" else 0.0
		"virage":
			_speed = pace
			_turn = 0.9
			_play(view, 1.5)
		"tourne":
			_play(view, 1.0)
			_turn = 1.4
		"touche":
			_play(view, 1.0)
			view.play_hurt()
		"essouffle":
			_play(view, 1.0)
			view.play_rest(4.0, true)
		"reveil":
			if not Catalog.KINDS[view._kind].has("sleep"):
				return
			view._woken = 0.0
			_wake = 0.0
			view.apply({"pos": _place, "wake": 0.0})
			_play(view, 0.3)
			_wake = 0.01
		"mort":
			_play(view, 0.5)
			view.play_death()
		"envol":
			_play(view, 1.0)
			_flight = 0.0
		"vol":
			_flight = Dragon.FLIGHT_RISE
			_play(view, 2.0)
		"chute":
			_flight = Dragon.FLIGHT_RISE
			_play(view, 1.5)
			view.play_death()
		"pose":
			_flight = Dragon.FLIGHT_RISE
			_play(view, Dragon.FLIGHT_SECONDS - Dragon.FLIGHT_RISE * 2.0 + 0.4)
		_:
			_play(view, 0.5 if act != "repos" else 1.0)


## Ce que fait la partie : elle le déplace, donne de ses nouvelles, annonce ses attaques et ce qu'elles déplacent.
func _drive(view: Node3D) -> void:
	_heading += _turn * STEP
	_place += Vector3(0, 0, -_speed * STEP).rotated(Vector3.UP, _heading)
	if _flight >= 0.0:
		_fly()
	_until -= STEP
	if _wake < 1.0 and _wake > 0.0:
		_wake = minf(_wake + STEP / float(Catalog.KINDS[view._kind].sleep.rise), 1.0)
	if _until <= 0.0 and _hop.is_finite():
		_place = _hop
		_hop = Vector3.INF
		_until = INF
	elif _until <= 0.0:
		var move: Dictionary = Moves.MOVES[_warn]
		var way := Vector3.FORWARD.rotated(Vector3.UP, _heading)
		var boss := Someone.new()
		boss.stats = Catalog.KINDS[view._kind]
		boss.pos = _place
		var target := Someone.new()
		target.pos = _place + way * float(_asked.loin)
		view.play_warn(_warn, BossMoves.zones_for(Flat.new(), boss, move, target, Vector2(way.x, way.z)), move.windup)
		_place += way * float(move.get("lunge", 0.0)) * 0.8
		_until = move.windup
		_hop = {"dash": _place + way * float(move.get("length", 0.0)), "leap": target.pos,
				"retreat": _place - way * float(move.get("back", 0.0)), "blink": _place + way.rotated(Vector3.UP, 1.2) * 5.0,
				"behind": target.pos + way * 2.0}.get(move.get("effect", ""), _place)
	_told += STEP
	if _told >= 0.1:
		_told = 0.0
		view.apply({"pos": _place, "heading": _heading, "wake": _wake, "speed": _speed, "aloft": _flight >= 0.0})
	view._process(STEP)
	_camera.position = _eye + Vector3(view.position.x, view.position.y, view.position.z)


## Le vol d'un dragon, comme dragon_quest.gd._aloft : il monte, tourne au-dessus du plateau et revient se poser.
func _fly() -> void:
	_flight += STEP
	if _flight >= Dragon.FLIGHT_SECONDS:
		_flight = -1.0
		_speed = 0.0
		_place = Vector3.ZERO
		return
	var up := smoothstep(0.0, 1.0, clampf(minf(_flight, Dragon.FLIGHT_SECONDS - _flight) / Dragon.FLIGHT_RISE, 0.0, 1.0))
	var a := Dragon.FLIGHT_SPIN * _flight
	var to := Vector3(cos(a) * Dragon.FLIGHT_CIRCLE * up, Dragon.FLIGHT_HEIGHT * up, sin(a) * Dragon.FLIGHT_CIRCLE * up)
	var moved := to - _place
	if Vector2(moved.x, moved.z).length() > 0.001:
		_heading = atan2(-moved.x, -moved.z)
	_place = to


func _play(view: Node3D, seconds: float) -> void:
	if _big(view):
		for k in maxi(roundi(seconds / STEP), 0):
			_drive(view)
		return
	for k in maxi(roundi(seconds / STEP), 0):
		_heading += _turn * STEP
		_run_by += _speed * STEP
		view.rotation.y = 0.0
		if view is AnimalView:
			view._speed = _speed
			view._last_turn = -_turn * STEP
			view._clock += STEP
			if view.dying:
				view._dead_time += STEP
				view._animate_death(STEP)
			else:
				view._animate(STEP)
		else:
			view._speed = _speed
			view._process(STEP)
	_floor.set_shader_parameter("run", _run_by)
	_floor.set_shader_parameter("heading", _heading)


func _sheet(kind: String, acts: PackedStringArray) -> void:
	var images := int(_asked.images)
	var columns := int(_asked.colonnes) if _asked.has("colonnes") else images
	var rows := ceili(float(images) / columns)
	var tile := Vector2i.ONE * int(_asked.tuile)
	var sheet := Image.create(tile.x * columns, tile.y * rows * acts.size(), false, Image.FORMAT_RGB8)
	_frame(kind)
	for r in acts.size():
		var view := _creature(kind)
		_begin(view, acts[r])
		for n in images:
			@warning_ignore("integer_division")
			var at := Vector2i(n % columns, r * rows + n / columns)
			sheet.blit_rect(await _shot(), Rect2i(Vector2i.ZERO, tile), at * tile)
			_play(view, float(_asked.pas))
		view.free()
	var file := "%s/%s_%s_%s.png" % [_asked.out, kind, _asked.breed, _asked.vue]
	sheet.save_png(file)
	print("planche ", file)


func _film(kind: String, acts: PackedStringArray) -> void:
	var folder := "%s/film_%s_%s" % [_asked.out, kind, _asked.breed]
	DirAccess.make_dir_recursive_absolute(folder)
	_frame(kind)
	var n := 0
	for act in acts:
		var view := _creature(kind)
		_begin(view, act)
		for k in roundi(float(_asked.seconds) * 30.0):
			(await _shot()).save_jpg("%s/%05d.jpg" % [folder, n], 0.92)
			n += 1
			_play(view, 1.0 / 30.0)
		view.free()
	print("film ", folder, " ", n)


func _shot() -> Image:
	await process_frame
	await RenderingServer.frame_post_draw
	var shot := _view.get_texture().get_image()
	shot.convert(Image.FORMAT_RGB8)
	return shot


func _build() -> void:
	_view = SubViewport.new()
	_view.size = Vector2i.ONE * int(_asked.tuile)
	_view.own_world_3d = true
	_view.msaa_3d = Viewport.MSAA_4X
	_view.render_target_update_mode = SubViewport.UPDATE_ALWAYS
	root.add_child(_view)
	var env := WorldEnvironment.new()
	env.environment = Environment.new()
	env.environment.background_mode = Environment.BG_COLOR
	env.environment.background_color = Color(0.55, 0.62, 0.66)
	env.environment.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	env.environment.ambient_light_color = Color(0.72, 0.74, 0.80)
	_view.add_child(env)
	var sun := DirectionalLight3D.new()
	sun.rotation = Vector3(-0.9, 2.2, 0)
	sun.light_energy = 1.4
	sun.shadow_enabled = true
	_view.add_child(sun)
	var ground := MeshInstance3D.new()
	var plane := PlaneMesh.new()
	plane.size = Vector2.ONE * (60.0 if Catalog.KINDS[String(_asked.kind).get_slice(",", 0)].get("boss", false) else 16.0)
	_floor = ShaderMaterial.new()
	_floor.shader = Shader.new()
	_floor.shader.code = """shader_type spatial;
uniform float run = 0.0;
uniform float heading = 0.0;
varying vec2 at;
void vertex() { at = VERTEX.xz; }
void fragment() {
	vec2 p = mat2(vec2(cos(heading), sin(heading)), vec2(-sin(heading), cos(heading))) * at - vec2(0.0, run);
	float odd = mod(floor(p.x * 2.0) + floor(p.y * 2.0), 2.0);
	ALBEDO = mix(vec3(0.17, 0.22, 0.13), vec3(0.24, 0.30, 0.17), odd);
	ROUGHNESS = 1.0;
}"""
	plane.material = _floor
	ground.mesh = plane
	var steep := deg_to_rad(float(_asked.pente))
	ground.rotation.x = steep
	Footing.ground = func(_x: float, z: float) -> float: return -tan(steep) * z
	_view.add_child(ground)
	_camera = Camera3D.new()
	_camera.projection = Camera3D.PROJECTION_ORTHOGONAL
	_camera.cull_mask = 1
	_view.add_child(_camera)
	_camera.make_current()
