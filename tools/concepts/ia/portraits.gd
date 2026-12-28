extends SceneTree
## Photos d'un personnage, dans le moteur du jeu, cadrées sur sa taille : face, dos, côté et
## gros plan de la tête. Se lance avec le dépôt du jeu en --path (render.sh le fait).
## Arguments : --type=boss|animal|cave|resident|fighter|goblin|dragon --kind=troll --out=/chemin/prefixe
## Facultatifs : --tete=x,y,z (centre du gros plan, mètres, repère du personnage, devant = -z),
## --rayon=0.5 (demi-hauteur du gros plan) et --feux=x,y,z,couleur,portée,force;… : une vue de
## plus, « nuit », où ces lumières l'éclairent (même repère ; couleur en hexadécimal) ; --feux=siens :
## les siennes seulement, celles que le jeu lui donne (body_lights.gd).
## Pour les grandes bêtes : --format=1500x1000 (taille des images, sauf le gros plan), --cadre=0.75
## (recul de la caméra), --gueule=0.4 (gueule ouverte), --vol=1 (vue de plus, « vol »), --vues=face,pres (seulement
## celles-ci), --lune=2 et --ciel=2 (clarté de la nuit), --appoint=30,35,9fb6e0,0.5 (la nuit, douce lumière de
## face sans ombre : cap et hauteur en degrés, couleur, force ; au plus huit --feux par ailleurs) et --details=nom:x,y,z:rayon:cap;… (gros plans de plus ; cap en degrés, 0 : de face).

const PORTRAIT := Vector2i(900, 1000)
const FOV := 26.0
const VIEWS := {"face": -0.45, "dos": PI - 0.5, "cote": PI / 2 - 0.15, "pres": -0.35}
## Vue « vol » : cap, hauteur (m), caméra plus bas, recul en plus de --cadre, moment du battement d'ailes (rad).
const ALOFT := {"heading": -0.58, "height": 9.0, "below": 0.42, "back": 0.86, "beat": 0.35}
const SCRIPTS := {"boss": "res://src/view/boss_view.gd", "animal": "res://src/view/animal_view.gd",
		"cave": "res://src/view/cave_beast_view.gd", "resident": "res://src/view/resident_view.gd",
		"fighter": "res://src/view/fighter_view.gd", "goblin": "res://src/view/goblin_view.gd",
		"dragon": "res://src/view/dragon_view.gd"}

const LIGHTS := "res://src/view/body_lights.gd"

var _gape := -1.0            ## gueule tenue ouverte (dragon)
var _beat := -10.0           ## moment du battement d'ailes tenu (dragon en vol)


func _initialize() -> void:
	_run()


func _run() -> void:
	var args := {}
	for arg in OS.get_cmdline_user_args():
		if arg.begins_with("--"):
			args[arg.get_slice("=", 0).substr(2)] = arg.get_slice("=", 1)
	var out: String = args.get("out", "portrait")
	var wide := PORTRAIT
	if args.has("format"):
		wide = Vector2i(int(args.format.get_slice("x", 0)), int(args.format.get_slice("x", 1)))
	var back := float(args.get("cadre", "1.0"))
	_gape = float(args.get("gueule", "-1.0"))
	var vp := SubViewport.new()
	vp.size = wide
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

	_own_lights(0.0)
	var type: String = args.get("type", "boss")
	var info := {"id": 3, "kind": args.get("kind", "troll"), "pos": Vector3.ZERO, "heading": 0.0,
			"speed": 0.0, "health": 1.0, "armor": 0, "shield": 0, "weapon": args.get("weapon", "fists")}
	var actor: Node3D = load(SCRIPTS[type]).new()
	vp.add_child(actor)
	actor.setup(info)

	var wanted: PackedStringArray = args.get("vues", ",".join(VIEWS.keys())).split(",", false)
	for view in wanted:
		var heading: float = VIEWS[view]
		vp.size = PORTRAIT if view == "pres" else wide
		info.heading = heading
		actor.rotation.y = heading
		actor.apply(info)
		await _settle(actor, info, 6)
		var box := _box(actor)
		var half := Vector2(maxf(box.size.x, box.size.z * 0.6), box.size.y) / 2.0
		var tan_v := tan(deg_to_rad(FOV) / 2.0)
		var dist := (maxf(half.y / tan_v, half.x / (tan_v * wide.x / wide.y)) * 1.16 + box.size.z / 2.0) * back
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
		await _shoot(vp, actor, info, "%s_%s.png" % [out, view])
		print("image ", view, " boîte ", box.size)
	for detail: String in args.get("details", "").split(";", false):
		var p: PackedStringArray = detail.split(":")
		var at := p[1].split(",")
		var heading := deg_to_rad(float(p[3]))
		vp.size = PORTRAIT
		info.heading = heading
		actor.rotation.y = heading
		var target := Basis(Vector3.UP, heading) * Vector3(float(at[0]), float(at[1]), float(at[2]))
		var dist := float(p[2]) / tan(deg_to_rad(FOV) / 2.0)
		cam.look_at_from_position(target + Vector3(0, dist * (float(p[4]) if p.size() > 4 else 0.13), -dist), target)
		await _shoot(vp, actor, info, "%s_%s.png" % [out, p[0]])
		print("image ", p[0])
	vp.size = wide
	if args.has("vol"):
		await _aloft(vp, cam, actor, info, back, out)
	if args.has("feux"):
		await _night(vp, actor, info, args, out, [sun, env, grass, cam])
	quit()


## Laisse le personnage prendre sa pose, puis le photographie.
func _shoot(vp: SubViewport, actor: Node3D, info: Dictionary, path: String, frames := 5) -> void:
	await _unseen(actor, info, 40)
	await _settle(actor, info, frames)
	await RenderingServer.frame_post_draw
	vp.get_texture().get_image().save_png(path)


## En vol, ailes ouvertes, vu d'un peu plus bas. Il se repose ensuite.
func _aloft(vp: SubViewport, cam: Camera3D, actor: Node3D, info: Dictionary, back: float, out: String) -> void:
	info.aloft = true
	info.heading = ALOFT.heading
	info.pos = Vector3(0, ALOFT.height, 0)
	actor.rotation.y = info.heading
	_beat = ALOFT.beat
	await _unseen(actor, info, 60)
	var box := _box(actor)
	var tan_v := tan(deg_to_rad(FOV) / 2.0)
	var dist := float(ALOFT.back) * (maxf(box.size.y / 2.0 / tan_v, box.size.x / 2.0 / (tan_v * vp.size.x / vp.size.y)) * 1.16 + box.size.z / 2.0) * back
	var target := box.get_center()
	cam.look_at_from_position(target + Vector3(0, -dist * float(ALOFT.below), -dist), target)
	await _shoot(vp, actor, info, "%s_vol.png" % out)
	print("image vol")
	_beat = -10.0
	info.aloft = false
	info.pos = Vector3.ZERO
	await _unseen(actor, info, 60)


## La même créature, la nuit, éclairée par ses propres feux et par la lune dans le dos.
func _night(vp: SubViewport, actor: Node3D, info: Dictionary, args: Dictionary, out: String, stage: Array) -> void:
	var sun: DirectionalLight3D = stage[0]
	var env: Environment = stage[1]
	var grass: StandardMaterial3D = stage[2]
	var cam: Camera3D = stage[3]
	sun.rotation_degrees = Vector3(-34, 38, 0)
	sun.light_color = Color(0.52, 0.66, 1.0)
	sun.light_energy = float(args.get("lune", "1.25"))
	var sky := float(args.get("ciel", "1.0"))
	env.background_color = Color(0.028, 0.040, 0.066) * sky
	env.ambient_light_color = Color(0.36, 0.46, 0.72)
	env.ambient_light_energy = 0.16
	env.fog_enabled = true
	env.fog_light_color = Color(0.045, 0.064, 0.100) * sky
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
	_own_lights(1.0)
	for text: String in args.feux.split(";"):
		if text == "siens":
			continue
		var p := text.split(",")
		var light := OmniLight3D.new()
		light.position = Vector3(float(p[0]), float(p[1]), float(p[2]))
		light.light_color = Color(p[3])
		light.omni_range = float(p[4])
		light.light_energy = float(p[5])
		light.omni_attenuation = 1.3
		light.shadow_enabled = p.size() > 6
		actor.add_child(light)
	if args.has("appoint"):
		var a: PackedStringArray = args.appoint.split(",")
		var fill := DirectionalLight3D.new()
		fill.rotation_degrees = Vector3(-float(a[1]), 180.0 + float(a[0]), 0)
		fill.light_color = Color(a[2])
		fill.light_energy = float(a[3])
		fill.light_specular = 0.3
		vp.add_child(fill)
	await _unseen(actor, info, 6)
	var box := _box(actor)
	var tan_v := tan(deg_to_rad(FOV) / 2.0)
	var dist := (maxf(box.size.y / 2.0 / tan_v, maxf(box.size.x, box.size.z * 0.6) / 2.0 / (tan_v * vp.size.x / vp.size.y)) * 1.10 + box.size.z / 2.0) * float(args.get("cadre", "1.0"))
	var target := box.get_center() + Vector3(0, box.size.y * 0.02, 0)
	cam.look_at_from_position(target + Vector3(0, -box.size.y * 0.24, -dist), target)
	await _shoot(vp, actor, info, "%s_nuit.png" % out, 8)
	print("image nuit")


## Le jour, le jeu adoucit les lumières que porte un boss.
func _own_lights(night: float) -> void:
	if ResourceLoader.exists(LIGHTS):
		load(LIGHTS).night = night


## Laisse passer des images sans les dessiner : sans carte graphique, seules les dernières comptent.
func _unseen(actor: Node3D, info: Dictionary, frames: int) -> void:
	RenderingServer.render_loop_enabled = false
	await _settle(actor, info, frames)
	RenderingServer.render_loop_enabled = true


func _settle(actor: Node3D, info: Dictionary, frames: int) -> void:
	for k in frames:
		actor.apply(info)
		if _gape >= 0.0 and actor.get("_pose") is Dictionary:
			actor._pose.jaw = _gape
		if _beat > -9.0:
			actor._phase = _beat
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
