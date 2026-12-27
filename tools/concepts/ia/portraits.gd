extends SceneTree
## Photos d'un personnage, dans le moteur du jeu, cadrées sur sa taille : face, dos, côté et
## gros plan de la tête. Se lance avec le dépôt du jeu en --path (render.sh le fait).
## Arguments : --type=boss|animal|cave|resident|fighter|goblin|dragon --kind=troll --out=/chemin/prefixe
## Facultatifs : --tete=x,y,z (centre du gros plan, mètres, repère du personnage, devant = -z),
## --rayon=0.5 (demi-hauteur du gros plan) et --feux=x,y,z,couleur,portée,force;… : une vue de
## plus, « nuit », où ces lumières l'éclairent (même repère ; couleur en hexadécimal).

const SIZE := Vector2i(900, 1000)
const FOV := 26.0
const VIEWS := {"face": -0.45, "dos": PI - 0.5, "cote": PI / 2 - 0.15, "pres": -0.35}
const SCRIPTS := {"boss": "res://src/view/boss_view.gd", "animal": "res://src/view/animal_view.gd",
		"cave": "res://src/view/cave_beast_view.gd", "resident": "res://src/view/resident_view.gd",
		"fighter": "res://src/view/fighter_view.gd", "goblin": "res://src/view/goblin_view.gd",
		"dragon": "res://src/view/dragon_view.gd"}


func _initialize() -> void:
	_run()


func _run() -> void:
	var args := {}
	for arg in OS.get_cmdline_user_args():
		if arg.begins_with("--"):
			args[arg.get_slice("=", 0).substr(2)] = arg.get_slice("=", 1)
	var out: String = args.get("out", "portrait")
	var vp := SubViewport.new()
	vp.size = SIZE
	vp.msaa_3d = Viewport.MSAA_4X
	vp.render_target_update_mode = SubViewport.UPDATE_ALWAYS
	root.add_child(vp)
	var sun := DirectionalLight3D.new()
	sun.rotation_degrees = Vector3(-42, 215, 0)
	sun.light_energy = 0.9
	sun.shadow_enabled = true
	vp.add_child(sun)
	var env := Environment.new()
	env.background_mode = Environment.BG_COLOR
	env.background_color = Color(0.56, 0.68, 0.76)
	env.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	env.ambient_light_color = Color(0.68, 0.74, 0.86)
	env.ambient_light_energy = 0.62
	var world := WorldEnvironment.new()
	world.environment = env
	vp.add_child(world)
	var ground := MeshInstance3D.new()
	var plane := PlaneMesh.new()
	plane.size = Vector2(80, 80)
	var grass := StandardMaterial3D.new()
	grass.albedo_color = Color(0.45, 0.55, 0.33)
	plane.material = grass
	ground.mesh = plane
	vp.add_child(ground)
	var cam := Camera3D.new()
	cam.fov = FOV
	vp.add_child(cam)
	cam.current = true

	var type: String = args.get("type", "boss")
	var info := {"id": 3, "kind": args.get("kind", "troll"), "pos": Vector3.ZERO, "heading": 0.0,
			"speed": 0.0, "health": 1.0, "armor": 0, "shield": 0, "weapon": args.get("weapon", "fists")}
	var actor: Node3D = load(SCRIPTS[type]).new()
	vp.add_child(actor)
	actor.setup(info)

	for view: String in VIEWS:
		var heading: float = VIEWS[view]
		info.heading = heading
		actor.rotation.y = heading
		actor.apply(info)
		await _settle(actor, info, 6)
		var box := _box(actor)
		var half := Vector2(maxf(box.size.x, box.size.z * 0.6), box.size.y) / 2.0
		var tan_v := tan(deg_to_rad(FOV) / 2.0)
		var dist := maxf(half.y / tan_v, half.x / (tan_v * SIZE.x / SIZE.y)) * 1.16 + box.size.z / 2.0
		var target := box.get_center()
		if view == "pres":
			var head := Vector3(0.0, box.end.y - box.size.y * 0.17, -box.size.z * 0.22)
			if args.has("tete"):
				var p: PackedStringArray = args.tete.split(",")
				head = Vector3(float(p[0]), float(p[1]), float(p[2]))
			target = Basis(Vector3.UP, heading) * head
			var radius := float(args.get("rayon", box.size.y * 0.21))
			dist = radius / tan_v
		cam.look_at_from_position(target + Vector3(0, dist * 0.13, -dist), target)
		RenderingServer.render_loop_enabled = false # sans carte graphique : seules les dernières images comptent
		await _settle(actor, info, 40)
		RenderingServer.render_loop_enabled = true
		await _settle(actor, info, 5)
		await RenderingServer.frame_post_draw
		vp.get_texture().get_image().save_png("%s_%s.png" % [out, view])
		print("image ", view, " boîte ", box.size)
	if args.has("feux"):
		await _night(vp, actor, info, args, out, [sun, env, grass, cam])
	quit()


## La même créature, la nuit, éclairée par ses propres feux et par la lune dans le dos.
func _night(vp: SubViewport, actor: Node3D, info: Dictionary, args: Dictionary, out: String, stage: Array) -> void:
	var sun: DirectionalLight3D = stage[0]
	var env: Environment = stage[1]
	var grass: StandardMaterial3D = stage[2]
	var cam: Camera3D = stage[3]
	sun.rotation_degrees = Vector3(-34, 38, 0)
	sun.light_color = Color(0.52, 0.66, 1.0)
	sun.light_energy = float(args.get("lune", "1.25"))
	env.background_color = Color(0.028, 0.040, 0.066)
	env.ambient_light_color = Color(0.36, 0.46, 0.72)
	env.ambient_light_energy = 0.16
	env.fog_enabled = true
	env.fog_light_color = Color(0.045, 0.064, 0.100)
	env.fog_density = 0.030
	env.glow_enabled = true
	env.glow_intensity = 0.9
	env.glow_bloom = 0.08
	env.glow_hdr_threshold = 0.85
	grass.albedo_color = Color(0.34, 0.38, 0.33)
	grass.albedo_texture = await _noise(0.012, Color(0.32, 0.30, 0.27), Color(0.95, 1.0, 0.90), false)
	grass.normal_enabled = true
	grass.normal_texture = await _noise(0.030, Color.BLACK, Color.WHITE, true)
	grass.uv1_scale = Vector3(26, 26, 26)
	_stones(vp, float(args.get("pierres", "1.0")), _box(actor).size)
	var heading: float = -0.62
	info.heading = heading
	actor.rotation.y = heading
	for text: String in args.feux.split(";"):
		var p := text.split(",")
		var light := OmniLight3D.new()
		light.position = Vector3(float(p[0]), float(p[1]), float(p[2]))
		light.light_color = Color(p[3])
		light.omni_range = float(p[4])
		light.light_energy = float(p[5])
		light.omni_attenuation = 1.3
		light.shadow_enabled = p.size() > 6
		actor.add_child(light)
	await _settle(actor, info, 6)
	var box := _box(actor)
	var tan_v := tan(deg_to_rad(FOV) / 2.0)
	var dist := maxf(box.size.y / 2.0 / tan_v, maxf(box.size.x, box.size.z * 0.6) / 2.0 / (tan_v * SIZE.x / SIZE.y)) * 1.10 + box.size.z / 2.0
	var target := box.get_center() + Vector3(0, box.size.y * 0.02, 0)
	cam.look_at_from_position(target + Vector3(0, -box.size.y * 0.24, -dist), target)
	RenderingServer.render_loop_enabled = false
	await _settle(actor, info, 40)
	RenderingServer.render_loop_enabled = true
	await _settle(actor, info, 8)
	await RenderingServer.frame_post_draw
	vp.get_texture().get_image().save_png("%s_nuit.png" % out)
	print("image nuit")


func _settle(actor: Node3D, info: Dictionary, frames: int) -> void:
	for k in frames:
		actor.apply(info)
		var bar: Label3D = actor.get("_bar")
		if bar:
			bar.visible = false
		for label: Label3D in actor.find_children("*", "Label3D", true, false):
			label.visible = false
		await process_frame


func _box(actor: Node3D) -> AABB:
	var box := AABB()
	var first := true
	for part: MeshInstance3D in actor.find_children("*", "MeshInstance3D", true, false):
		if part.mesh == null or not part.is_visible_in_tree() or part.visibility_range_begin > 0.0:
			continue
		var mine := part.global_transform * part.get_aabb()
		box = mine if first else box.merge(mine)
		first = false
	return box


func _noise(frequency: float, low: Color, high: Color, bump: bool) -> NoiseTexture2D:
	var texture := NoiseTexture2D.new()
	texture.width = 512
	texture.height = 512
	texture.seamless = true
	texture.noise = FastNoiseLite.new()
	texture.noise.frequency = frequency
	texture.noise.fractal_octaves = 5
	if bump:
		texture.as_normal_map = true
		texture.bump_strength = 7.0
	else:
		var ramp := Gradient.new()
		ramp.colors = PackedColorArray([low, high])
		texture.color_ramp = ramp
	await texture.changed
	return texture


## Quelques pierres levées derrière lui, pour que la nuit ait un lieu.
func _stones(vp: SubViewport, size: float, body: Vector3) -> void:
	if size <= 0.0:
		return
	var rng := RandomNumberGenerator.new()
	rng.seed = 7
	var rock := StandardMaterial3D.new()
	rock.albedo_color = Color(0.36, 0.39, 0.44)
	rock.albedo_texture = await _noise(0.020, Color(0.45, 0.45, 0.48), Color(1, 1, 1), false)
	rock.normal_enabled = true
	rock.normal_texture = await _noise(0.020, Color.BLACK, Color.WHITE, true)
	rock.uv1_triplanar = true
	rock.uv1_scale = Vector3(0.6, 0.6, 0.6)
	var wide := maxf(body.x, body.z)
	for k in 9:
		var side := lerpf(-1.0, 1.0, (k + rng.randf_range(0.2, 0.8)) / 9.0)
		var far := body.y * rng.randf_range(1.2, 2.4)
		var high := body.y * rng.randf_range(0.34, 0.86) * size
		var stone := MeshInstance3D.new()
		stone.mesh = _stone(rng, high)
		stone.material_override = rock
		stone.position = Vector3(side * (wide * 0.7 + far * 0.62), -0.1, far)
		stone.rotation = Vector3(rng.randf_range(-0.10, 0.10), rng.randf_range(0, TAU), rng.randf_range(-0.13, 0.13))
		vp.add_child(stone)


func _stone(rng: RandomNumberGenerator, high: float) -> ArrayMesh:
	var noise := FastNoiseLite.new()
	noise.seed = rng.randi()
	noise.frequency = 0.9 / high
	var wide := high * rng.randf_range(0.16, 0.26)
	var deep := wide * rng.randf_range(0.45, 0.75)
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	var rows := 14
	var cols := 18
	for i in rows + 1:
		var t := float(i) / rows
		var taper := (1.0 - 0.34 * t) * sqrt(maxf(1.0 - pow(t, 9.0), 0.0))
		for j in cols + 1:
			var a := TAU * j / cols
			var p := Vector3(signf(cos(a)) * pow(absf(cos(a)), 0.55) * wide * taper, high * t, signf(sin(a)) * pow(absf(sin(a)), 0.55) * deep * taper)
			var q := Vector3(cos(a) * wide, p.y, sin(a) * deep)
			st.add_vertex(p * Vector3(1, 1, 1) + Vector3(p.x, 0, p.z).normalized() * noise.get_noise_3dv(q * 2.0) * wide * 0.55 * minf(taper * 2.0, 1.0))
	for i in rows:
		for j in cols:
			var k := i * (cols + 1) + j
			for v in [k, k + cols + 1, k + 1, k + 1, k + cols + 1, k + cols + 2]:
				st.add_index(v)
	st.generate_normals()
	return st.commit()
