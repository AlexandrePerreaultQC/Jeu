extends SceneTree
## Cherche les trous dans les cavernes : le ciel est peint en magenta et la caméra regarde de
## l'intérieur. Tout magenta vu ailleurs que par une bouche est une paroi à travers laquelle on
## voit. xvfb-run -a godot --audio-driver Dummy --rendering-driver opengl3 --path . \
##     -s tools/capture_leaks.gd -- --seed=1 --out=captures/trous

const IslandGenerator := preload("res://src/world/island_generator.gd")
const IslandView := preload("res://src/world/island_view.gd")
const Massif := preload("res://src/world/massif.gd")
const CaveNet := preload("res://src/world/cave_net.gd")
const IslandData := preload("res://src/world/island_data.gd")

const SIZE := Vector2i(320, 180)
const EYES := [3.3]  ## m au-dessus du sol : debout et en plein saut

var _viewport: SubViewport
var _camera: Camera3D
var _out := "captures/trous"


func _initialize() -> void:
	_run()


func _run() -> void:
	await process_frame
	var seed_value := 1
	for arg in OS.get_cmdline_user_args():
		if arg.begins_with("--seed="):
			seed_value = arg.get_slice("=", 1).to_int()
		elif arg.begins_with("--out="):
			_out = arg.get_slice("=", 1)
	DirAccess.make_dir_recursive_absolute(_out)
	var data := IslandGenerator.generate(seed_value)
	_viewport = SubViewport.new()
	_viewport.size = SIZE
	_viewport.render_target_update_mode = SubViewport.UPDATE_DISABLED
	root.add_child(_viewport)
	var island := IslandView.new()
	_viewport.add_child(island)
	island.build(data)
	_camera = Camera3D.new()
	_camera.fov = 90.0
	_camera.far = 4000.0
	var sky := Environment.new()
	sky.background_mode = Environment.BG_COLOR
	sky.background_color = Color(1, 0, 1)
	sky.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	sky.ambient_light_color = Color(0.6, 0.6, 0.6)
	_camera.environment = sky
	_viewport.add_child(_camera)
	for k in data.mountains.size() if not "--montagnes" in OS.get_cmdline_user_args() else 1:
		await _lair(data, data.mountains[k], k)
	quit()


func _lair(data: RefCounted, lair: Dictionary, index: int) -> void:
	var doors: Array = [] # [point, direction vers le dehors]
	var mouths := Massif.mouths(lair)
	var ways := Massif.entries(lair)
	for k in mouths.size():
		doors.append([mouths[k], ways[k]])
	var found: Array = []
	var shot := 0
	for from: Vector3 in _spots(data, lair, doors):
		for turn in 6:
			for pitch: float in [12.0, 55.0]:
				var yaw := turn * TAU / 6.0
				var dir := Vector3(cos(yaw), 0, sin(yaw)) * cos(deg_to_rad(pitch)) \
						+ Vector3.UP * sin(deg_to_rad(pitch))
				_camera.look_at_from_position(from, from + dir)
				var holes := await _holes(data, doors, from)
				if holes[0] > 12:
					found.append([holes[0], shot, from, turn, pitch, holes[1]])
				shot += 1
	found.sort_custom(func(a: Array, b: Array) -> bool: return a[0] > b[0])
	print("caverne %d (%s) : %d vues, %d avec un trou" % [index, lair.get("name", lair.get("boss", "reseau")), shot, found.size()])
	for n in mini(found.size(), 6):
		var f: Array = found[n]
		print("  trou_%d_%d : %d px, depuis %s, cap %d, pente %d" % [index, n, f[0], f[2], f[3] * 60, f[4]])
		(f[5] as Image).save_png("%s/trou_%d_%d.png" % [_out, index, n])


## Places d'où regarder : dans la montagne, la gorge et la salle ; dans un réseau, des cases
## de sol loin des parois, sous la voûte.
func _spots(data: RefCounted, lair: Dictionary, doors: Array) -> Array[Vector3]:
	var out: Array[Vector3] = []
	if not lair.has("net"):
		for door: Array in doors:
			var at: Vector2 = door[0]
			var way: Vector2 = door[1]
			for deep: float in [4.0, 14.0, 24.0]:
				for side: float in [-2.5, 2.5]:
					var p := at - way * deep + way.orthogonal() * side
					out.append(Vector3(p.x, data.height_at(p.x, p.y) + 3.3, p.y))
		for k in 7: # la salle : son milieu et un tour
			var p: Vector2 = lair.pos + (Vector2.from_angle(k * TAU / 6.0) * 15.0 if k < 6 else Vector2.ZERO)
			out.append(Vector3(p.x, data.height_at(p.x, p.y) + 3.3, p.y))
		return out
	# Le long de l'axe des galeries et au milieu des salles : là où l'on est sûrement dans le vide.
	var axis: Array[Vector2] = []
	for room: Dictionary in lair.net.rooms:
		axis.append(Vector2(room.at))
	for way: Array in lair.net.ways:
		for k in way.size() - 1:
			axis.append((Vector2(way[k]) + Vector2(way[k + 1])) * 0.5)
	for k in range(0, axis.size(), maxi(axis.size() / 14, 1)):
		var p: Vector2 = lair.pos + axis[k] * IslandData.CELL
		if CaveNet.kind_at(lair.net, data.index_at(p.x, p.y)) == CaveNet.FLOOR:
			out.append(Vector3(p.x, data.height_at(p.x, p.y) + 3.3, p.y))
	return out


## [pixels magenta hors des bouches, image].
func _holes(data: RefCounted, doors: Array, from: Vector3) -> Array:
	_viewport.render_target_update_mode = SubViewport.UPDATE_ONCE
	await process_frame
	await RenderingServer.frame_post_draw # sinon on lit l'image de la pose d'avant
	var image := _viewport.get_texture().get_image()
	var count := 0
	for y in range(0, SIZE.y, 2):
		for x in range(0, SIZE.x, 2):
			var c := image.get_pixel(x, y)
			if c.r < 0.9 or c.g > 0.1 or c.b < 0.9:
				continue
			var dir := _camera.project_ray_normal(Vector2(x + 0.5, y + 0.5))
			if not _by_a_door(data, doors, from, dir):
				count += 1
	return [count, image]


func _by_a_door(data: RefCounted, doors: Array, from: Vector3, dir: Vector3) -> bool:
	for door: Array in doors:
		var at: Vector2 = door[0]
		var way: Vector2 = door[1]
		var speed := Vector2(dir.x, dir.z).dot(way)
		if speed <= 0.02:
			continue
		var t := (at - Vector2(from.x, from.z)).dot(way) / speed
		if t < 0.0:
			continue
		var p := from + dir * t
		if absf((Vector2(p.x, p.z) - at).cross(way)) < 9.0 \
				and p.y < data.height_at(at.x, at.y) + 11.0:
			return true
	return false
