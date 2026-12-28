extends SceneTree
## Planches des attaques d'un boss, sans île : une ligne par attaque, une image par instant.
## xvfb-run -a godot --rendering-driver opengl3 --fixed-fps 30 --path . -s tools/capture_attaques.gd -- \
##     --boss=sorcerer [--moves=menhir_fall,rune_flood] [--instants=-0.25,0.05,0.7] [--nuit] [--out=captures]
## Sans --moves : ses attaques propres (« own » de creature_catalog.gd). Les instants se comptent
## depuis l'impact de la première vague (s).

const Catalog := preload("res://src/creatures/creature_catalog.gd")
const Moves := preload("res://src/creatures/boss_catalog.gd")
const BossMoves := preload("res://src/creatures/boss_moves.gd")
const CreaturesView := preload("res://src/view/creatures_view.gd")
const BodyLights := preload("res://src/view/body_lights.gd")

const TILE := Vector2i(620, 400)
const AWAY := 9.0 ## la cible est à tant de mètres de lui
const DRAGON_AWAY := 16.0
const DRAWN := 0.1 ## on dessine tant de secondes avant chaque image gardée


## Juste ce que boss_moves.zones_for demande à la partie : un sol plat et une seule cible.
class Flat:
	extends RefCounted
	class Folk:
		extends RefCounted
		var rng := RandomNumberGenerator.new()
	var population := Folk.new()
	var ground: RefCounted = self
	func ground_y(_x: float, _z: float) -> float:
		return 0.0
	func is_free(_x: float, _z: float) -> bool:
		return true
	func line_clear(_from: Vector3, _to: Vector3) -> bool:
		return true
	func fighters_near(_pos: Vector3, _reach: float) -> Array:
		return []


class Someone:
	extends RefCounted
	var pos := Vector3.ZERO
	var stats := {}


var _view: SubViewport


func _initialize() -> void:
	_run.call_deferred()


func _run() -> void:
	var asked := {"boss": "sorcerer", "moves": "", "instants": "-0.25,0.05,0.7", "out": "captures", "nuit": ""}
	for arg in OS.get_cmdline_user_args():
		var parts := arg.trim_prefix("--").split("=")
		asked[parts[0]] = parts[1] if parts.size() == 2 else "oui"
	var kind: String = asked.boss
	var night: bool = asked.nuit != ""
	var far := DRAGON_AWAY if Catalog.KINDS[kind].has("view") else AWAY
	_build(night, far)
	BodyLights.night = 1.0 if night else 0.0
	var moves: Array = Array(String(asked.moves).split(",")) if asked.moves != "" else Array(Catalog.KINDS[kind].own)
	var instants := String(asked.instants).split_floats(",")
	var board := Image.create(TILE.x * instants.size(), TILE.y * moves.size(), false, Image.FORMAT_RGB8)
	for row in moves.size():
		var shots: Array[Image] = await _film(kind, moves[row], instants, far)
		for k in shots.size():
			board.blit_rect(shots[k], Rect2i(Vector2i.ZERO, TILE), Vector2i(k * TILE.x, row * TILE.y))
	DirAccess.make_dir_recursive_absolute(asked.out)
	var path := "%s/attaques_%s%s.jpg" % [asked.out, kind, "_nuit" if night else ""]
	board.save_jpg(path, 0.9)
	print("image : ", path, " ", moves)
	quit()


func _film(kind: String, key: String, instants: PackedFloat64Array, far: float) -> Array[Image]:
	var sim := Flat.new()
	sim.population.rng.seed = hash(key)
	var boss := Someone.new()
	boss.stats = Catalog.KINDS[kind]
	var target := Someone.new()
	target.pos = Vector3(0, 0, far)
	var move: Dictionary = Moves.MOVES[key]
	var zones: Array = BossMoves.zones_for(sim, boss, move, target, Vector2(0, 1))
	var view := CreaturesView.make(kind)
	_view.add_child(view)
	view.setup({"id": 1, "kind": kind, "pos": Vector3.ZERO, "heading": PI, "speed": 0.0})
	await process_frame
	var windup: float = move.windup
	view.play_warn(key, zones, windup)
	var clock := -windup
	var out: Array[Image] = []
	for at: float in instants:
		while clock < at:
			# Rien n'est dessiné entre deux images gardées : bien plus vite sans carte graphique. Tient
			# parce que --fixed-fps donne le temps ; à retirer si le jeu prend des particules GPU.
			RenderingServer.render_loop_enabled = at - clock < DRAWN
			await process_frame
			clock += root.get_process_delta_time()
		await RenderingServer.frame_post_draw
		var image := _view.get_texture().get_image()
		image.convert(Image.FORMAT_RGB8)
		out.append(image)
	view.queue_free()
	await process_frame
	return out


func _build(night: bool, far: float) -> void:
	_view = SubViewport.new()
	_view.size = TILE
	_view.own_world_3d = true
	_view.msaa_3d = Viewport.MSAA_4X
	_view.render_target_update_mode = SubViewport.UPDATE_ALWAYS
	root.add_child(_view)
	var env := WorldEnvironment.new()
	env.environment = Environment.new()
	env.environment.background_mode = Environment.BG_COLOR
	env.environment.background_color = Color(0.03, 0.04, 0.07) if night else Color(0.55, 0.65, 0.72)
	env.environment.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	env.environment.ambient_light_color = Color(0.16, 0.19, 0.28) if night else Color(0.62, 0.64, 0.70)
	_view.add_child(env)
	var sun := DirectionalLight3D.new()
	sun.rotation = Vector3(-0.9, 0.7, 0)
	sun.light_energy = 0.25 if night else 1.2
	sun.shadow_enabled = true
	_view.add_child(sun)
	var ground := MeshInstance3D.new()
	var plane := PlaneMesh.new()
	plane.size = Vector2(120, 120)
	var paint := StandardMaterial3D.new()
	paint.albedo_color = Color(0.34, 0.41, 0.27)
	plane.material = paint
	ground.mesh = plane
	_view.add_child(ground)
	var post := MeshInstance3D.new() # la cible : un repère de la taille d'un joueur
	var capsule := CapsuleMesh.new()
	capsule.radius = 0.3
	capsule.height = 1.8
	post.mesh = capsule
	post.position = Vector3(0, 0.9, far)
	_view.add_child(post)
	var camera := Camera3D.new()
	camera.fov = 58.0
	_view.add_child(camera)
	camera.look_at_from_position(Vector3(far * 0.8 + 2.0, far * 0.5 + 1.5, far * 1.0 + 2.5), Vector3(0, 1.0, far * 0.55))
	camera.make_current()
