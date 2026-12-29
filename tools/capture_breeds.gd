extends SceneTree
## Images des races de bêtes (src/creatures/breeds.gd), telles que le jeu les montre : toutes de
## jour, puis dans le noir avec leurs lumières, de loin, chaque monture dans chaque robe, et montée,
## vue des deux côtés.
## xvfb-run -a -s "-screen 0 640x480x24" godot --audio-driver Dummy --rendering-driver opengl3 \
##     --path . -s tools/capture_breeds.gd -- --out=captures [--only=jour,nuit,loin,robes,montees] [--races=loup_gris]
##     [--agrandi=2 : vignettes deux fois plus grandes]

const Breeds := preload("res://src/creatures/breeds.gd")
const Cosmetics := preload("res://src/game/cosmetics.gd")
const CreaturesView := preload("res://src/view/creatures_view.gd")
const FighterView := preload("res://src/view/fighter_view.gd")
const Sky3D := preload("res://src/view/sky_settings.gd")
const BreedLooks := preload("res://src/view/breed_looks.gd")

const PER_ROW := 5
const FOV := 40.0
const TURN := deg_to_rad(215.0) ## la bête regarde un peu à droite de la caméra
const SIDES: Array[float] = [215.0, 140.0, 35.0] ## « montees » : caps de la monture (degrés)
const RISE := deg_to_rad(12.0)
const FAR := 22.0               ## « loin » : distance de la caméra (m)
const SPEED := 2.0              ## elle marche, pour voir ses articulations
const FRAMES := 40
const MOMENTS := {"nuit": "night"} ## planche -> heure (sky_settings.gd), le plein jour sinon

var _out := "captures"
var _prefix := "races" ## début du nom des planches
var _size := Vector2i(480, 400) ## d'une vignette
var _only: PackedStringArray = []
var _races: PackedStringArray = []
var _port: SubViewport
var _camera: Camera3D
var _sun: DirectionalLight3D
var _fill: DirectionalLight3D
var _air: Environment


func _initialize() -> void:
	_run()


func _run() -> void:
	await process_frame
	for arg in OS.get_cmdline_user_args():
		if arg.begins_with("--out="):
			_out = arg.get_slice("=", 1)
		elif arg.begins_with("--only="):
			_only = arg.get_slice("=", 1).split(",")
		elif arg.begins_with("--races="):
			_races = arg.get_slice("=", 1).split(",")
		elif arg.begins_with("--agrandi="):
			_size *= arg.get_slice("=", 1).to_int()
	DirAccess.make_dir_recursive_absolute(_out)
	_stage()
	await _sheets()
	quit()


## Toutes les planches (tools/capture_folk.gd a les siennes).
func _sheets() -> void:
	var all: Array[Dictionary] = []
	var worn: Array[Dictionary] = []
	var ridden: Array[Dictionary] = []
	for kind: String in Breeds.BREEDS:
		for breed in Breeds.of(kind).size():
			if not _races.is_empty() and not Breeds.entry(kind, breed).model in _races:
				continue
			all.append({"kind": kind, "breed": breed})
	for kind: String in CreaturesView.AnimalView.SHAPES:
		if not CreaturesView.AnimalView.SHAPES[kind].has("mane"):
			continue
		for breed in maxi(Breeds.of(kind).size(), 1):
			if _races.is_empty() or Breeds.entry(kind, breed).get("model", kind) in _races:
				for coat: String in Cosmetics.COATS:
					worn.append({"kind": kind, "breed": breed, "coat": coat})
				for side in SIDES:
					ridden.append({"kind": kind, "breed": breed, "turn": deg_to_rad(side), "rider": true})
	await _sheet("jour", all, PER_ROW)
	await _sheet("nuit", all, PER_ROW)
	await _sheet("loin", all, PER_ROW)
	await _sheet("robes", worn, Cosmetics.COATS.size())
	await _sheet("montees", ridden, SIDES.size())


func _stage() -> void:
	_port = SubViewport.new()
	_port.size = _size
	_port.msaa_3d = Viewport.MSAA_4X
	_port.render_target_update_mode = SubViewport.UPDATE_ALWAYS
	root.add_child(_port)
	_air = Environment.new()
	_air.background_mode = Environment.BG_COLOR
	_air.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	_air.tonemap_mode = Environment.TONE_MAPPER_FILMIC
	var air := WorldEnvironment.new()
	air.environment = _air
	_port.add_child(air)
	_sun = DirectionalLight3D.new()
	_sun.rotation_degrees = Vector3(-46.0, -30.0, 0.0)
	_sun.shadow_enabled = true
	_port.add_child(_sun)
	_fill = DirectionalLight3D.new()
	_fill.rotation_degrees = Vector3(-Sky3D.FILL_HEIGHT, 150.0, 0.0)
	_fill.light_specular = 0.0
	_port.add_child(_fill)
	var ground := MeshInstance3D.new()
	var plane := PlaneMesh.new()
	plane.size = Vector2(120, 120)
	var soil := StandardMaterial3D.new()
	soil.albedo_color = Color(0.40, 0.40, 0.34)
	soil.roughness = 1.0
	plane.material = soil
	ground.mesh = plane
	_port.add_child(ground)
	_camera = Camera3D.new()
	_camera.fov = FOV
	_port.add_child(_camera)


## Une planche : une vignette par bête, sauf si « --only » n'en veut pas.
func _sheet(name: String, beasts: Array[Dictionary], per_row: int) -> void:
	if beasts.is_empty() or (not _only.is_empty() and not name in _only):
		return
	var now: Dictionary = Sky3D.MOMENTS[MOMENTS.get(name, "day")]
	_sun.light_color = now.sun
	_sun.light_energy = now.sun_energy
	_fill.light_color = now.fill
	_fill.light_energy = now.fill_energy
	_air.ambient_light_color = now.ambient
	_air.ambient_light_energy = now.ambient_energy
	_air.background_color = now.low
	BreedLooks.dark = 1.0 if MOMENTS.has(name) else 0.0
	per_row = mini(per_row, beasts.size())
	var sheet := Image.create(_size.x * per_row, _size.y * ceili(float(beasts.size()) / per_row), false, Image.FORMAT_RGB8)
	for k in beasts.size():
		var tile := await _tile(beasts[k], name == "loin")
		@warning_ignore("integer_division")
		sheet.blit_rect(tile, Rect2i(Vector2i.ZERO, _size), Vector2i(k % per_row, k / per_row) * _size)
	sheet.save_png("%s/%s_%s.png" % [_out, _prefix, name])


func _tile(beast: Dictionary, far: bool) -> Image:
	var view: Node3D = CreaturesView.make(beast.kind)
	_port.add_child(view)
	var heading: float = beast.get("turn", TURN)
	view.setup({"id": 1, "kind": beast.kind, "breed": beast.breed, "pos": Vector3.ZERO, "heading": heading, "speed": 0.0})
	view.set_coat(beast.get("coat", "naturelle"))
	view.set_process(false)
	view._speed = SPEED
	var rider: FighterView = null
	if beast.has("rider"):
		rider = FighterView.new()
		_port.add_child(rider)
		rider.setup({"id": 2, "pos": Vector3.ZERO, "heading": heading, "speed": 0.0, "weapon": "sword", "armor": 1, "mount": beast.kind,
				"look": Cosmetics.encode(Cosmetics.random_look(3, 2))})
		rider.set_process(false)
		rider.seat_of = view.seat
	for k in FRAMES:
		view._clock += 1.0 / 60.0
		view._animate(1.0 / 60.0)
		if rider != null:
			rider._animate(1.0 / 60.0)
	var box := AABB(view.global_position, Vector3.ZERO)
	for piece: MeshInstance3D in view.find_children("*", "MeshInstance3D", true, false):
		box = box.merge(piece.global_transform * piece.get_aabb())
	var image := await _shot(box.get_center(), FAR if far else box.size.length() * 0.5 / sin(deg_to_rad(FOV * 0.5)) * 0.92)
	view.free()
	if rider != null:
		rider.free()
	return image


## Photographie ce point, à « away » mètres.
func _shot(middle: Vector3, away: float) -> Image:
	_camera.position = middle + Vector3(0, sin(RISE), cos(RISE)) * away
	_camera.look_at(middle)
	for k in 3:
		await process_frame
	await RenderingServer.frame_post_draw
	var image := _port.get_texture().get_image()
	image.convert(Image.FORMAT_RGB8)
	return image
