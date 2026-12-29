extends SceneTree
## Photos d'armes et de boucliers proposés, avec la matière du jeu et sans rien y changer : lit le
## .glb et l'image que rend armes.py ou reliques.py, et met toutes les vues sur une seule planche.
##   xvfb-run -a godot --audio-driver Dummy --rendering-driver opengl3 --path <jeu> \
##     -s tools/concepts/ia/butin/photo.gd -- --glb=….glb --png=….png --out=….png --pieces=a,b
## Facultatifs : --format=420x900 (une vue) et --vues=cap:hauteur:rayon:nuit;… (cap en degrés, hauteur
## du centre et demi-hauteur de l'image en mètres ; rayon 0 : la pièce entière ; nuit : 0 ou 1).

const Body := preload("res://src/view/body_parts.gd")
const FOV := 20.0
const WHOLE := "-20:0:0:0;40:0:0:0;90:0:0:0;180:0:0:0;-20:0:0:1"
const ZONES := {"metal": 7.0, "lueur": 8.0} ## comme graver.gd : par le début du nom de la matière
const DAY := {"sky": Color(0.56, 0.68, 0.76), "ambient": 0.62, "sun": 0.9}
const NIGHT := {"sky": Color(0.05, 0.07, 0.10), "ambient": 0.16, "sun": 0.12}

var _env := Environment.new()
var _sun := DirectionalLight3D.new()


func _initialize() -> void:
	_run()


func _run() -> void:
	var args := {}
	for arg in OS.get_cmdline_user_args():
		args[arg.get_slice("=", 0).trim_prefix("--")] = arg.get_slice("=", 1)
	var size := Vector2i(420, 900)
	if args.has("format"):
		size = Vector2i(int(args.format.get_slice("x", 0)), int(args.format.get_slice("x", 1)))
	var vp := SubViewport.new()
	vp.size = size
	vp.own_world_3d = true
	vp.msaa_3d = Viewport.MSAA_4X
	vp.render_target_update_mode = SubViewport.UPDATE_ALWAYS
	root.add_child(vp)
	_sun.rotation_degrees = Vector3(-42, 215, 0)
	_sun.shadow_enabled = true
	vp.add_child(_sun)
	_env.background_mode = Environment.BG_COLOR
	_env.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	_env.ambient_light_color = Color(0.68, 0.74, 0.86)
	var world := WorldEnvironment.new()
	world.environment = _env
	vp.add_child(world)
	var cam := Camera3D.new()
	cam.fov = FOV
	vp.add_child(cam)
	cam.current = true
	var paint: ShaderMaterial = Body.own_paint({}, "butin").duplicate()
	var image := Image.load_from_file(args.png)
	image.generate_mipmaps()
	paint.set_shader_parameter("skin", ImageTexture.create_from_image(image))
	var pieces := _load(args.glb, paint)
	var names: PackedStringArray = args.get("pieces", ",".join(pieces.keys())).split(",", false)
	var views: PackedStringArray = args.get("vues", WHOLE).split(";", false)
	var sheet := Image.create(size.x * views.size(), size.y * names.size(), false, Image.FORMAT_RGB8)
	for row in names.size():
		var node := MeshInstance3D.new()
		node.mesh = pieces[names[row]]
		var box := node.mesh.get_aabb()
		# Une arme est rangée couchée, la pointe vers -z : on la relève. Un bouclier est déjà debout.
		var lying := box.size.z > box.size.y
		var stand := Basis(Vector3.RIGHT, PI / 2.0) if lying else Basis.IDENTITY
		vp.add_child(node)
		box = Transform3D(stand) * box
		for column in views.size():
			var v := views[column].split_floats(":")
			_light(NIGHT if v[3] > 0.5 else DAY)
			node.basis = Basis(Vector3.UP, deg_to_rad(v[0])) * stand
			var half: float = v[2] if v[2] > 0.0 else maxf(box.size.y, maxf(box.size.x, box.size.z) * size.y / size.x) * 0.53
			var target := Vector3(0, v[1] if v[2] > 0.0 else box.get_center().y, 0)
			var dist := half / tan(deg_to_rad(FOV) / 2.0)
			cam.look_at_from_position(target + Vector3(0, dist * 0.10, -dist), target)
			for _k in 3:
				await process_frame
			await RenderingServer.frame_post_draw
			var shot := vp.get_texture().get_image()
			shot.convert(Image.FORMAT_RGB8)
			sheet.blit_rect(shot, Rect2i(Vector2i.ZERO, size), Vector2i(column * size.x, row * size.y))
		node.queue_free()
	sheet.save_png(args.out)
	print("image ", args.out)
	quit()


func _light(mood: Dictionary) -> void:
	_env.background_color = mood.sky
	_env.ambient_light_energy = mood.ambient
	_sun.light_energy = mood.sun


## Les pièces du .glb, chaque sommet marqué de la zone de sa matière comme dans le jeu.
func _load(path: String, paint: ShaderMaterial) -> Dictionary:
	var doc := GLTFDocument.new()
	var state := GLTFState.new()
	doc.append_from_file(path, state)
	var out := {}
	for source: GLTFMesh in state.get_meshes():
		var mesh := ArrayMesh.new()
		var from: ImporterMesh = source.mesh
		for s in from.get_surface_count():
			var arrays := from.get_surface_arrays(s)
			var zone := 0.0
			for start: String in ZONES:
				if from.get_surface_material(s).resource_name.begins_with(start):
					zone = ZONES[start] / 8.0
			var colors := PackedColorArray()
			colors.resize(arrays[Mesh.ARRAY_VERTEX].size())
			colors.fill(Color(zone, 0, 0))
			arrays[Mesh.ARRAY_COLOR] = colors
			mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays)
			mesh.surface_set_material(s, paint)
		out[String(source.original_name if source.original_name != "" else from.resource_name)] = mesh
	return out
