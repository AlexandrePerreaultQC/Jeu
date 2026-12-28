extends SceneTree
## Maquette : un troll dans une salle sombre, ses flammes et sa lanterne éclairant autour de lui.
## Les lumières se placent d'elles-mêmes sur les matières « lueur » du modèle (comme pourra le
## faire le jeu). Se lance avec le dépôt du jeu en --path, modèle déjà gravé (render.sh).
## --out=<dossier> --theme=epaves|clochers [--video=1] : immobile, puis il avance et abat sa massue.

const BossView := preload("res://src/view/boss_view.gd")

const SIZE := Vector2i(1080, 1080)
const THEMES := {
	"epaves": {"stone": [Color(0.22, 0.28, 0.30), Color(0.40, 0.48, 0.50)], "fog": Color(0.02, 0.06, 0.08),
			"moon": Color(0.45, 0.75, 0.95), "fill": Color(0.10, 0.65, 0.62), "key": Color(0.55, 0.75, 0.85),
			"key_energy": 1.25, "fill_energy": 2.0, "back": [], "window": false, "water": true, "candles": 0, "ambient": 0.14, "flames": 2.6, "eyes": 0.8, "aim": 1.7,
			"wall_glows": [[Vector3(-3.1, 0.45, 5.9), Color(0.05, 0.75, 0.62), 1.6, 4.2], [Vector3(4.6, 1.6, 5.4), Color(0.10, 0.35, 0.95), 1.3, 4.0]]},
	"clochers": {"stone": [Color(0.17, 0.14, 0.145), Color(0.30, 0.255, 0.24)], "fog": Color(0.045, 0.022, 0.035),
			"moon": Color(0.62, 0.55, 1.0), "fill": Color(0.55, 0.25, 0.75), "key": Color(1.0, 0.60, 0.30),
			"key_energy": 2.6, "fill_energy": 1.3, "back": [Color(0.95, 0.18, 0.12), Color(0.20, 0.35, 1.0)], "window": true,
			"water": false, "ambient": 0.09, "candles": 30, "flames": 1.3, "eyes": 0.8, "aim": 2.15, "wall_glows": []},
}
const BEAM_SHADER := "shader_type spatial;
render_mode unshaded, blend_add, cull_disabled, depth_draw_never;
uniform vec3 color : source_color;
uniform float strength = 0.11;
varying float down;
void vertex() { down = UV.y; }
void fragment() {
	float facing = abs(dot(normalize(NORMAL), normalize(VIEW)));
	ALBEDO = color;
	ALPHA = strength * pow(facing, 3.0) * smoothstep(0.0, 0.12, down) * smoothstep(1.0, 0.35, down);
}"
const IDLE := 30      ## images immobiles avant qu'il marche
const WALK := 66      ## images de marche
const STRIKE := 72    ## images de son coup de massue, à l'arrêt
const PACE := 1.1     ## mètres par seconde
const START := Vector3(0.0, 0.0, 2.2)

var _lights: Array = []   ## [lumière, force, graine]
var _water: StandardMaterial3D
var _noise := FastNoiseLite.new()
var _rnd := RandomNumberGenerator.new()


func _initialize() -> void:
	_run()


func _run() -> void:
	var args := {}
	for arg in OS.get_cmdline_user_args():
		if arg.begins_with("--"):
			args[arg.get_slice("=", 0).substr(2)] = arg.get_slice("=", 1)
	var theme: Dictionary = THEMES[args.get("theme", "clochers")]
	var out: String = args.get("out", "salle")
	DirAccess.make_dir_recursive_absolute(out)
	_rnd.seed = 7
	_noise.frequency = 1.0
	var vp := SubViewport.new()
	vp.size = SIZE
	vp.msaa_3d = Viewport.MSAA_4X
	vp.render_target_update_mode = SubViewport.UPDATE_ALWAYS
	root.add_child(vp)
	var env := Environment.new()
	env.background_mode = Environment.BG_COLOR
	env.background_color = theme.fog * 0.5
	env.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	env.ambient_light_color = Color(0.45, 0.52, 0.72)
	env.ambient_light_energy = theme.ambient
	env.tonemap_mode = Environment.TONE_MAPPER_FILMIC
	env.fog_enabled = true
	env.fog_light_color = theme.fog
	env.fog_density = 0.018
	env.glow_enabled = true
	env.glow_intensity = 0.9
	env.glow_bloom = 0.06
	env.glow_hdr_threshold = 0.9
	var world := WorldEnvironment.new()
	world.environment = env
	vp.add_child(world)
	_room(vp, theme)
	var moon := SpotLight3D.new()
	moon.light_color = theme.moon
	moon.light_energy = 9.0
	moon.spot_range = 18.0
	moon.spot_angle = 24.0
	moon.shadow_enabled = true
	vp.add_child(moon)
	moon.look_at_from_position(Vector3(-4.5, 9.0, 5.5), Vector3(0.0, 1.4, 0.4))
	_beam(vp, moon.position, Vector3(0.6, 0.0, 0.0), theme.moon)
	_omni(vp, Vector3(3.6, 0.7, 1.6), theme.fill, theme.fill_energy, 7.0)
	var key := _omni(vp, Vector3(-2.6, 2.8, -3.0), theme.key, theme.key_energy, 7.5)  # éclaire le visage
	_lights.append([key, theme.key_energy, 41])
	for i in theme.back.size():   # contre-jour coloré (vitrail)
		_omni(vp, Vector3(-2.6 + 5.2 * i, 3.4, 4.9), theme.back[i], 1.5, 5.0)
	for spot: Array in theme.wall_glows:
		_omni(vp, spot[0], spot[1], spot[2], spot[3])
	if theme.window:
		_window(vp)
	var cam := Camera3D.new()
	cam.fov = 38.0
	vp.add_child(cam)
	cam.current = true

	var info := {"id": 3, "kind": "troll", "pos": START, "heading": 0.0, "speed": 0.0, "health": 1.0}
	var boss := BossView.new()
	vp.add_child(boss)
	boss.setup(info)
	_light_up(boss, theme)
	var views: Array = [boss]
	if theme.water:
		var mirror := Node3D.new()
		mirror.scale = Vector3(1.0, -1.0, 1.0)
		vp.add_child(mirror)
		var image := BossView.new()
		mirror.add_child(image)
		image.setup(info)
		_light_up(image, theme)
		views.append(image)

	var video: bool = args.get("video", "0") == "1"
	var total := IDLE + WALK + STRIKE if video else IDLE
	for frame in total:
		var t := frame / 30.0
		var walking := frame >= IDLE and frame < IDLE + WALK
		var pos := START + Vector3(0.0, 0.0, -PACE * clampf(frame - IDLE, 0, WALK) / 30.0)
		info.pos = pos
		info.speed = PACE if walking else 0.0
		info.heading = -0.22
		for view in views:
			view.apply(info)
			(view.get("_bar") as Label3D).visible = false
			if frame == IDLE + WALK + 4:
				view.play_warn("troll_slam", [], 1.1)   # sans les zones rouges : on juge le geste
				if view != boss:
					view.set("_slammed", true)          # pas de seconde poussière pour le reflet
		if _water != null:
			_water.uv1_offset = Vector3(t * 0.035, t * 0.02, 0.0)
		for entry: Array in _lights:
			var light: Light3D = entry[0]
			light.light_energy = entry[1] * (1.0 + 0.22 * _noise.get_noise_1d(t * 6.0 + entry[2] * 31.0) + 0.10 * _noise.get_noise_1d(t * 17.0 + entry[2] * 7.0))
		var eye := Vector3(1.6, 1.55, -7.6)
		var aim := Vector3(0.0, theme.aim, lerpf(START.z, pos.z, 0.6))
		cam.look_at_from_position(eye, aim)
		var shoot := video or frame == total - 1
		RenderingServer.render_loop_enabled = shoot or frame >= total - 4
		await process_frame
		if shoot:
			await RenderingServer.frame_post_draw
			vp.get_texture().get_image().save_png("%s/%s_%03d.png" % [out, args.get("theme", "clochers"), frame if video else 0])
	print("lumières sur le troll : ", _lights.size())
	quit()


## Une lumière au cœur de chaque paquet de sommets « lueur » (flammes, lanterne, yeux).
func _light_up(boss: Node3D, theme: Dictionary) -> void:
	var image := Image.load_from_file(ProjectSettings.globalize_path("res://assets/style/monstres.png"))
	var weapon := Image.load_from_file(ProjectSettings.globalize_path("res://assets/style/armes.png"))
	var found: Array = [] ## [nœud, somme des points, nombre, somme des couleurs]
	for part: MeshInstance3D in boss.find_children("*", "MeshInstance3D", true, false):
		var mesh := part.mesh as ArrayMesh
		if mesh == null or not part.is_visible_in_tree():
			continue
		var skin := image
		if part.material_override is ShaderMaterial:
			var texture: Texture2D = part.material_override.get_shader_parameter("skin")
			if texture != null and texture.resource_path.contains("armes"):
				skin = weapon
		for s in mesh.get_surface_count():
			var arrays := mesh.surface_get_arrays(s)
			if arrays[Mesh.ARRAY_COLOR] == null:
				continue
			var colors: PackedColorArray = arrays[Mesh.ARRAY_COLOR]
			var verts: PackedVector3Array = arrays[Mesh.ARRAY_VERTEX]
			var uvs: PackedVector2Array = arrays[Mesh.ARRAY_TEX_UV]
			for i in verts.size():
				if colors[i].r < 0.95:
					continue
				var at := verts[i]
				var texel := uvs[i] * Vector2(skin.get_size() - Vector2i.ONE)
				var color := skin.get_pixelv(Vector2i(texel.clamp(Vector2.ZERO, Vector2(skin.get_size() - Vector2i.ONE))))
				var best: Array = []
				for cluster: Array in found:
					if cluster[0] == part and (cluster[1] / cluster[2]).distance_to(at) < 0.11:
						best = cluster
						break
				if best.is_empty():
					found.append([part, at, 1, Vector3(color.r, color.g, color.b)])
				else:
					best[1] += at
					best[2] += 1
					best[3] += Vector3(color.r, color.g, color.b)
	found.sort_custom(func(a: Array, b: Array) -> bool: return a[2] > b[2])
	var k := 0
	for cluster: Array in found:
		var count: int = cluster[2]
		var c: Vector3 = cluster[3] / count
		var at: Vector3 = cluster[1] / count
		print("lueur ", (cluster[0] as Node3D).name, " ", at, " sommets ", count, " couleur ", c)
		if k >= 6 or count < 6:
			continue
		var tone := Color(c.x, c.y, c.z)
		var flame := tone.h < 0.13 and tone.s > 0.5   # flamme ou lanterne : orange franc ; sinon, des yeux
		var light := OmniLight3D.new()
		# La texture est sombre : on garde sa teinte à pleine puissance, l'énergie règle la force.
		light.light_color = Color.from_hsv(tone.h, clampf(tone.s, 0.55, 0.72), 1.0)
		var strength := clampf(count / 60.0, 0.6, 1.2) * float(theme.flames) if flame else float(theme.eyes)
		light.light_energy = strength
		light.omni_range = 1.0 + 0.9 * strength if flame else 0.5
		light.omni_attenuation = 1.3
		light.position = at + Vector3(0.0, 0.05, 0.0)
		(cluster[0] as Node3D).add_child(light)
		_lights.append([light, strength, k])
		k += 1


func _stone(colors: Array, scale: float, seed_: int) -> StandardMaterial3D:
	var noise := FastNoiseLite.new()
	noise.seed = seed_
	noise.noise_type = FastNoiseLite.TYPE_CELLULAR
	noise.frequency = 0.04
	noise.fractal_octaves = 4
	var gradient := Gradient.new()
	gradient.set_color(0, colors[0])
	gradient.set_color(1, colors[1])
	var image := noise.get_seamless_image(256, 256)
	var tinted := Image.create_empty(256, 256, false, Image.FORMAT_RGB8)
	for y in 256:
		for x in 256:
			tinted.set_pixel(x, y, gradient.sample(image.get_pixel(x, y).r))
	tinted.generate_mipmaps()
	var material := StandardMaterial3D.new()
	material.albedo_texture = ImageTexture.create_from_image(tinted)
	material.uv1_triplanar = true
	material.uv1_world_triplanar = true
	material.uv1_scale = Vector3.ONE * scale
	material.roughness = 0.92
	return material


func _block(parent: Node, size: Vector3, at: Vector3, material: Material, turn := 0.0) -> void:
	var mesh := BoxMesh.new()
	mesh.size = size
	var node := MeshInstance3D.new()
	node.mesh = mesh
	node.material_override = material
	node.position = at
	node.rotation.y = turn
	parent.add_child(node)


func _room(parent: Node, theme: Dictionary) -> void:
	var walls := [_stone(theme.stone, 0.45, 1), _stone([theme.stone[0] * 0.8, theme.stone[1] * 0.85], 0.55, 2)]
	var floor_ := _stone([theme.stone[0] * 0.75, theme.stone[1] * 0.75], 0.3, 3)
	if not theme.water:
		_block(parent, Vector3(30, 0.4, 30), Vector3(0, -0.2, 0), floor_)
	for row in 9:          # mur du fond en blocs, chacun un peu en retrait ou en saillie
		var x := -10.0 + (row % 2) * 0.7
		while x < 10.0:
			var w := _rnd.randf_range(1.1, 1.9)
			_block(parent, Vector3(w - 0.05, 0.74, 0.8), Vector3(x + w / 2, 0.37 + row * 0.77, 6.6 + _rnd.randf_range(-0.12, 0.12)), walls[_rnd.randi() % 2])
			x += w
	for side: float in [-1.0, 1.0]:
		for row in 9:
			var z := -4.0 + (row % 2) * 0.7
			while z < 6.6:
				var w := _rnd.randf_range(1.1, 1.9)
				_block(parent, Vector3(0.8, 0.74, w - 0.05), Vector3(side * (7.4 + _rnd.randf_range(-0.12, 0.12)), 0.37 + row * 0.77, z + w / 2), walls[_rnd.randi() % 2])
				z += w
		for z: float in [1.2, 5.6]:      # piliers
			var x := side * 4.6
			_block(parent, Vector3(1.1, 0.35, 1.1), Vector3(x, 0.17, z), walls[1])
			for k in 8:
				_block(parent, Vector3(0.78, 0.8, 0.78), Vector3(x, 0.75 + k * 0.82, z), walls[k % 2], _rnd.randf_range(-0.05, 0.05))
	for k in 60:           # gravats
		var at := Vector3(_rnd.randf_range(-7.0, 7.0), 0.0, _rnd.randf_range(-2.0, 6.2))
		if absf(at.x) < 2.4 and at.z < 4.0:
			continue
		var s := _rnd.randf_range(0.08, 0.32)
		_block(parent, Vector3(s * _rnd.randf_range(1.0, 1.9), s * _rnd.randf_range(0.5, 0.9), s), at + Vector3(0, s * 0.3, 0), walls[k % 2], _rnd.randf() * TAU)
		(parent.get_child(parent.get_child_count() - 1) as Node3D).rotation += Vector3(_rnd.randf_range(-0.3, 0.3), 0, _rnd.randf_range(-0.3, 0.3))
	if theme.water:   # le sol de la salle est noyé sous une lame d'eau qui accroche les lumières
		var pool := MeshInstance3D.new()
		var plane := PlaneMesh.new()
		plane.size = Vector2(20.0, 19.0)
		pool.mesh = plane
		var ripples := FastNoiseLite.new()
		ripples.frequency = 0.025
		ripples.fractal_octaves = 3
		var bumps := ripples.get_seamless_image(256, 256)
		bumps.bump_map_to_normal_map(5.0)
		bumps.generate_mipmaps()
		_water = StandardMaterial3D.new()
		_water.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
		_water.albedo_color = Color(0.015, 0.070, 0.090, 0.52)
		_water.metallic = 0.3
		_water.roughness = 0.05
		_water.normal_enabled = true
		_water.normal_texture = ImageTexture.create_from_image(bumps)
		_water.normal_scale = 0.22
		_water.uv1_scale = Vector3(3.0, 3.0, 1.0)
		pool.material_override = _water
		pool.position = Vector3(0.0, 0.015, -2.0)
		parent.add_child(pool)
		var wood := StandardMaterial3D.new()
		wood.albedo_color = Color(0.20, 0.13, 0.08)
		for k in 9:          # planches d'épave
			var at := Vector3(_rnd.randf_range(-6.0, -2.6), 0.1 + _rnd.randf() * 0.2, _rnd.randf_range(1.5, 5.8))
			_block(parent, Vector3(_rnd.randf_range(1.2, 2.6), 0.09, 0.22), at, wood, _rnd.randf() * TAU)
	var wax := StandardMaterial3D.new()
	wax.albedo_color = Color(0.75, 0.66, 0.50)
	var flame := StandardMaterial3D.new()
	flame.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	flame.albedo_color = Color(1.0, 0.72, 0.30) * 1.6
	var groups := [Vector3(-3.4, 0, 2.6), Vector3(3.5, 0, 3.9), Vector3(-5.6, 0, 0.2)]
	for k in int(theme.candles):
		var center: Vector3 = groups[k % groups.size()]
		var at := center + Vector3(_rnd.randf_range(-0.7, 0.7), 0, _rnd.randf_range(-0.5, 0.5))
		var h := _rnd.randf_range(0.15, 0.55)
		var stick := MeshInstance3D.new()
		var cylinder := CylinderMesh.new()
		cylinder.top_radius = 0.045
		cylinder.bottom_radius = 0.06
		cylinder.height = h
		stick.mesh = cylinder
		stick.material_override = wax
		stick.position = at + Vector3(0, h / 2, 0)
		parent.add_child(stick)
		var tip := MeshInstance3D.new()
		var ball := SphereMesh.new()
		ball.radius = 0.028
		ball.height = 0.09
		tip.mesh = ball
		tip.material_override = flame
		tip.position = at + Vector3(0, h + 0.045, 0)
		parent.add_child(tip)
	if int(theme.candles) > 0:
		for center: Vector3 in groups.slice(0, 2):
			var glow := OmniLight3D.new()
			glow.light_color = Color(1.0, 0.62, 0.28)
			glow.omni_range = 3.4
			glow.position = center + Vector3(0, 0.75, 0)
			parent.add_child(glow)
			_lights.append([glow, 1.4, _lights.size() + 9])


func _omni(parent: Node, at: Vector3, color: Color, energy: float, reach: float) -> OmniLight3D:
	var light := OmniLight3D.new()
	light.light_color = color
	light.light_energy = energy
	light.omni_range = reach
	light.position = at
	parent.add_child(light)
	return light


## Vitrail du sanctuaire : une lancette à losanges et une rosace, peinte point par point.
func _window(parent: Node) -> void:
	var size := Vector2(3.6, 4.6)
	var pixels := Vector2i(360, 460)
	var image := Image.create_empty(pixels.x, pixels.y, false, Image.FORMAT_RGBA8)
	var tones := [Color(0.07, 0.10, 0.42), Color(0.10, 0.20, 0.55), Color(0.26, 0.07, 0.36), Color(0.05, 0.26, 0.30), Color(0.12, 0.09, 0.45)]
	var half := size.x / 2.0
	var spring := 2.45          # hauteur où commence l'ogive
	var rose := Vector2(0.0, 3.05)
	var grain := FastNoiseLite.new()
	grain.frequency = 0.09
	for py in pixels.y:
		for px in pixels.x:
			var p := Vector2((float(px) / pixels.x - 0.5) * size.x, (1.0 - float(py) / pixels.y) * size.y)
			var inside := minf(half - absf(p.x), p.y)
			if p.y > spring:
				inside = minf(inside, size.x - maxf(p.distance_to(Vector2(-half, spring)), p.distance_to(Vector2(half, spring))))
			if inside <= 0.0:
				continue
			var color: Color
			var lead := inside < 0.05
			var away := p.distance_to(rose)
			if away < 0.95:
				var angle := (p - rose).angle() + TAU
				var petal := fmod(angle / TAU * 12.0, 1.0)
				lead = lead or absf(away - 0.95) < 0.045 or absf(away - 0.62) < 0.025 or absf(away - 0.24) < 0.025 \
						or (away > 0.24 and minf(petal, 1.0 - petal) * away < 0.014)
				color = Color(1.0, 0.72, 0.18) if away < 0.24 else (Color(0.75, 0.10, 0.06) if away < 0.62 else Color(0.90, 0.42, 0.06))
				if away >= 0.62 and int(angle / TAU * 12.0) % 2 == 0:
					color = Color(0.14, 0.22, 0.65)
			elif inside < 0.22:
				var step := fmod((p.x + p.y) * 3.1 + 100.0, 1.0)
				lead = lead or absf(inside - 0.22) < 0.03 or step < 0.08
				color = Color(0.62, 0.07, 0.05) if int((p.x + p.y) * 3.1 + 100.0) % 2 == 0 else Color(0.80, 0.50, 0.10)
			else:
				var a := (p.x * 2.6 + p.y * 1.55) + 50.0
				var b := (p.x * -2.6 + p.y * 1.55) + 50.0
				lead = lead or minf(fmod(a, 1.0), 1.0 - fmod(a, 1.0)) < 0.05 or minf(fmod(b, 1.0), 1.0 - fmod(b, 1.0)) < 0.05 \
						or absf(inside - 0.22) < 0.03 or absf(p.x) < 0.025
				color = tones[absi(hash(Vector2i(int(a), int(b)))) % tones.size()]
			var shade := 0.82 + 0.36 * grain.get_noise_2d(px * 2.3, py * 2.3) + 0.12 * grain.get_noise_2d(px * 9.0, py * 9.0)
			color = Color(color.r * shade, color.g * shade, color.b * shade, 1.0)
			image.set_pixel(px, py, Color(0.015, 0.012, 0.014) if lead else color)
	image.generate_mipmaps()
	var material := StandardMaterial3D.new()
	material.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	material.albedo_texture = ImageTexture.create_from_image(image)
	material.albedo_color = Color(1.05, 1.05, 1.05)
	material.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA_SCISSOR
	var quad := QuadMesh.new()
	quad.size = size
	var node := MeshInstance3D.new()
	node.mesh = quad
	node.material_override = material
	node.position = Vector3(0.0, 1.95 + size.y / 2.0, 6.05)
	node.rotation.y = PI
	parent.add_child(node)
	_beam(parent, Vector3(0.0, 5.0, 6.0), Vector3(0.6, 0.0, 1.2), Color(0.55, 0.35, 0.85))


## Rai de lumière : un cône transparent qui s'ajoute à l'image, doux sur les bords.
func _beam(parent: Node, from: Vector3, to: Vector3, color: Color) -> void:
	var mesh := CylinderMesh.new()
	mesh.top_radius = 0.25
	mesh.bottom_radius = 2.0
	mesh.height = from.distance_to(to)
	mesh.cap_top = false
	mesh.cap_bottom = false
	var shader := Shader.new()
	shader.code = BEAM_SHADER
	var material := ShaderMaterial.new()
	material.shader = shader
	material.set_shader_parameter("color", color)
	var node := MeshInstance3D.new()
	node.mesh = mesh
	node.material_override = material
	parent.add_child(node)
	var up := (from - to).normalized()
	var side := up.cross(Vector3.FORWARD).normalized()
	node.transform = Transform3D(Basis(side, up, side.cross(up)), (from + to) / 2.0)
