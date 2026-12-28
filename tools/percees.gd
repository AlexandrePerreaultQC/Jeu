extends "res://tools/capture_folk.gd"
## Mesure les morceaux de jambe qui percent l'étoffe des gens (src/creatures/folk.gd), en cm² : par
## modèle, par allure et par image. Range les pires dans percees.png. Une robe qui laisse voir le pied
## sous son ourlet, ou une main devant elle, compte parfois un peu : regarder l'image avant de corriger.
## xvfb-run -a -s "-screen 0 640x480x24" godot --audio-driver Dummy --rendering-driver opengl3 \
##     --path . -s tools/percees.gd -- --out=captures [--races=marchand_soies] [--allures=course,cote] [--pas=7,15,26,96]

## Ce qu'il fait : speed, il va à tant de m/s ; away, un coup le tue en le poussant par là (vu de lui).
const WAYS := {
	"marche": {"speed": 1.6}, "course": {"speed": 5.6},
	"dos": {"away": Vector3(0, 0, 1)}, "ventre": {"away": Vector3(0, 0, -1)}, "cote": {"away": Vector3(1, 0, 0)},
}
const SIDES_SEEN: Array[Vector2] = [Vector2(90, 7), Vector2(270, 7), Vector2(0, 52), Vector2(180, 52)] ## cap et hauteur de la caméra (degrés)
const WIDTH := 260          ## image (pixels)
const DISTANCE := 2.1       ## caméra (m)
const MIDDLE := Vector3(0, 0.62, 0) ## ce qu'elle regarde, vu du bassin
const APART := 24           ## deux pixels différents : somme des écarts de couleur
const LEAST := 6            ## un morceau plus petit ne compte pas (pixels)
const COVERED := 0.92       ## il perce si cette part de son contour est de l'étoffe
const WARM_UP := 40         ## images avant de mesurer
const WORST := 24           ## vignettes de percees.png, et par rangée
const PER_LINE := 8

var _ways: Array = WAYS.keys()
var _steps: Array = [7, 15, 26, 96] ## images où l'on mesure
var _found: Array[Dictionary] = []


func _sheets() -> void:
	for arg in OS.get_cmdline_user_args():
		if arg.begins_with("--allures="):
			_ways = Array(arg.get_slice("=", 1).split(","))
		elif arg.begins_with("--pas="):
			_steps = Array(arg.get_slice("=", 1).split(",")).map(func(step: String) -> int: return step.to_int())
	_size = Vector2i(WIDTH, WIDTH)
	_port.size = _size
	_port.msaa_3d = Viewport.MSAA_DISABLED # un contour net se compte mieux
	_sun.shadow_enabled = false
	RenderingServer.render_loop_enabled = false # chaque vue est dessinée quand il le faut
	for kind: String in Folk.LOOKS:
		for breed in Folk.of(kind).size():
			var model: String = Folk.entry(kind, breed).model
			if _races.is_empty() or model in _races:
				var line := "%-24s" % model
				for way: String in _ways:
					line += "  %s" % way
					for area: float in await _measure(kind, breed, way):
						line += "%5s" % ("·" if area < 1.0 else "%.0f" % area)
				print(line)
	_board()


## Les surfaces percées (cm²), une par image de _steps : la pire des vues.
func _measure(kind: String, breed: int, way: String) -> Array[float]:
	var view: Node3D = CreaturesView.make(kind)
	_port.add_child(view)
	view.setup({"id": 1, "kind": kind, "breed": breed, "pos": Vector3.ZERO, "heading": 0.0, "speed": 0.0, "weapon": "fists", "armor": 0})
	view.set_process(false)
	view._speed = WAYS[way].get("speed", 0.0)
	view._way = Vector3.FORWARD
	for k in WARM_UP:
		view._animate(1.0 / 60.0)
	var dies: bool = WAYS[way].has("away")
	if dies:
		view._kick_away = WAYS[way].away
		view.play_death()
	var areas: Array[float] = []
	var done := 0
	for step: int in _steps:
		while done < step:
			if dies:
				view._animate_death(1.0 / 60.0)
			else:
				view._animate(1.0 / 60.0)
			done += 1
		await process_frame # les os prennent leur place
		var worst := 0.0
		for seen in SIDES_SEEN:
			var pierced := _look(view, seen)
			if pierced.area > 0.0:
				_found.append({"area": pierced.area, "title": "%s, %s %d" % [Folk.entry(kind, breed).model, way, step], "image": pierced.image})
			worst = maxf(worst, pierced.area)
		areas.append(worst)
	view.free()
	return areas


## Une vue, dessinée trois fois : telle quelle, puis les jambes et l'étoffe tour à tour en rouge.
func _look(view: Node3D, seen: Vector2) -> Dictionary:
	var rig: Node3D = view._rig
	var middle: Vector3 = rig.global_transform * (rig.hips.transform * MIDDLE)
	var way := Vector3(sin(deg_to_rad(seen.x)) * cos(deg_to_rad(seen.y)), sin(deg_to_rad(seen.y)), cos(deg_to_rad(seen.x)) * cos(deg_to_rad(seen.y)))
	_camera.position = middle + way * DISTANCE
	_camera.look_at(middle)
	_camera.force_update_transform()
	var legs: Array = []
	for bone: Node3D in rig.legs + rig.knees + rig.ankles:
		legs.append_array(bone.get_children().filter(func(node: Node) -> bool: return node is MeshInstance3D))
	var shots: Array[Image] = []
	for red: Array in [[], legs, [rig.torso, rig.skirt]]:
		for node: MeshInstance3D in red:
			node.set_instance_shader_parameter(&"hurt", 1.0)
		RenderingServer.force_draw(false)
		shots.append(_port.get_texture().get_image())
		shots[-1].convert(Image.FORMAT_RGB8)
		for node: MeshInstance3D in red:
			node.set_instance_shader_parameter(&"hurt", 0.0)
	var pixel := 2.0 * DISTANCE * tan(deg_to_rad(FOV * 0.5)) / WIDTH * 100.0 # cm, à la distance du corps
	return {"area": _pierced(shots[0].get_data(), shots[1].get_data(), shots[2].get_data()) * pixel * pixel, "image": shots[0]}


## Le plus grand morceau de jambe entouré d'étoffe (pixels).
static func _pierced(plain: PackedByteArray, legs: PackedByteArray, cloth: PackedByteArray) -> int:
	var most := 0
	var seen := PackedByteArray()
	seen.resize(WIDTH * WIDTH)
	for start in WIDTH * WIDTH:
		if seen[start] or not _differs(plain, legs, start):
			continue
		seen[start] = 1
		var stack := PackedInt32Array([start])
		var area := 0
		var edge := 0
		var covered := 0
		while not stack.is_empty():
			var at := stack[-1]
			stack.resize(stack.size() - 1)
			area += 1
			for step: int in [-1, 1, -WIDTH, WIDTH]:
				var near := at + step
				if near < 0 or near >= WIDTH * WIDTH or absi(near % WIDTH - at % WIDTH) > 1:
					edge += 1
				elif _differs(plain, legs, near):
					if not seen[near]:
						seen[near] = 1
						stack.append(near)
				else:
					edge += 1
					covered += int(_differs(plain, cloth, near))
		if area >= LEAST and covered > edge * COVERED:
			most = maxi(most, area)
	return most


static func _differs(a: PackedByteArray, b: PackedByteArray, pixel: int) -> bool:
	var at := pixel * 3
	return absi(a[at] - b[at]) + absi(a[at + 1] - b[at + 1]) + absi(a[at + 2] - b[at + 2]) > APART


## Range les pires, du plus grand au plus petit.
func _board() -> void:
	_found.sort_custom(func(a: Dictionary, b: Dictionary) -> bool: return a.area > b.area)
	_found.resize(mini(_found.size(), WORST))
	if _found.is_empty():
		print("Aucune jambe ne perce l'étoffe.")
		return
	var board := Image.create(WIDTH * PER_LINE, WIDTH * ceili(_found.size() / float(PER_LINE)), false, Image.FORMAT_RGB8)
	for k in _found.size():
		board.blit_rect(_found[k].image, Rect2i(Vector2i.ZERO, _size), Vector2i(k % PER_LINE, k / PER_LINE) * WIDTH)
		print("percees.png %d,%d : %s, %.0f cm²" % [k / PER_LINE + 1, k % PER_LINE + 1, _found[k].title, _found[k].area])
	board.save_png(_out + "/percees.png")
