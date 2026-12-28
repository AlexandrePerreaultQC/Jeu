extends SceneTree
## Photos d'une bête dans le moteur du jeu, à la lumière du jeu (island_view.gd) : trois quarts,
## gros plan de la tête, dos, profil, en pleine course, et dans le noir avec ses propres lueurs.
## Se lance par photos.sh. Arguments : --type=animal|cave --kind=wolf --out=/chemin/prefixe
##   --vues=face,tete,dos,cote,course,attaque,nuit   --lumieres=/chemin/lumieres.json
##   --tete=x,y,z,rayon : cadrage du gros plan (repère de la bête, devant = -z) ; sinon la boîte
##   de la tête. --taille=1.0 : images plus petites pour un essai. --film=dossier : images d'un clip.
##   --phase=0.3 --speed=1.0 : moment de la foulée et allure des vues en mouvement.

const SCRIPTS := {"animal": "res://src/view/animal_view.gd", "cave": "res://src/view/cave_beast_view.gd"}
const FOV := 24.0
const STEP := 1.0 / 60.0
const FILL := 0.86 ## part de l'image que la bête remplit
## Sol : trois tons, mousse des bois ou roche des grottes.
const GROUND := {"animal": [Color(0.21, 0.23, 0.16), Color(0.29, 0.31, 0.21), Color(0.27, 0.235, 0.185)],
		"cave": [Color(0.20, 0.20, 0.21), Color(0.31, 0.30, 0.29), Color(0.25, 0.235, 0.22)]}
## yaw : la bête tourne le museau vers la gauche de l'image ; high : hauteur de la caméra (part
## de la distance) ; speed : allure (racine de g x patte) ; look : la tête se tourne vers nous.
const VIEWS := {
	"face": {"yaw": -0.62, "high": 0.16, "size": Vector2i(1280, 960), "look": -0.22, "near": 1.0},
	"tete": {"yaw": -0.62, "high": 0.10, "size": Vector2i(960, 960), "look": -0.12, "near": 1.0, "head": true},
	"dos": {"yaw": 2.45, "high": 0.24, "size": Vector2i(960, 960), "look": 0.0, "near": 1.0},
	"cote": {"yaw": -1.5708, "high": 0.08, "size": Vector2i(1280, 960), "look": 0.0, "near": 1.0},
	"trot": {"yaw": 1.5708, "high": 0.08, "size": Vector2i(1280, 960), "look": 0.0, "near": 1.0, "speed": 0.9, "phase": 0.31},
	"profil": {"yaw": 1.5708, "high": 0.04, "size": Vector2i(960, 960), "look": 0.0, "near": 1.0, "head": true},
	"front": {"yaw": 0.0, "high": 0.04, "size": Vector2i(960, 960), "look": 0.0, "near": 1.0, "head": true},
	"devant": {"yaw": 0.0, "high": 0.10, "size": Vector2i(960, 960), "look": 0.0, "near": 1.0},
	"dessus": {"yaw": 2.0, "high": 1.0, "size": Vector2i(960, 960), "look": 0.0, "near": 1.0},
	"course": {"yaw": -0.95, "high": 0.14, "size": Vector2i(1280, 960), "look": 0.0, "near": 1.0, "speed": 2.1, "phase": 0.30, "beat": 2.6},
	"pas": {"yaw": -1.2, "high": 0.12, "size": Vector2i(1280, 960), "look": 0.0, "near": 1.0, "speed": 0.4, "phase": 0.2},
	"attaque": {"yaw": -0.75, "high": 0.14, "size": Vector2i(1280, 960), "look": 0.0, "near": 1.0, "strike": 0.45, "bite": 0.40},
	"nuit": {"yaw": -0.62, "high": 0.16, "size": Vector2i(1280, 960), "look": -0.22, "near": 1.0, "night": true},
	"nuit_dos": {"yaw": 2.45, "high": 0.24, "size": Vector2i(960, 960), "look": 0.0, "near": 1.0, "night": true},
}

## Angles propres à une bête : les pattes levées d'une araignée cacheraient sa tête de trois quarts.
const ANGLES := {
	"spider": {"face": {"yaw": -0.42, "high": 0.34}, "tete": {"yaw": -0.30, "high": 0.20}, "dos": {"yaw": 2.55, "high": 0.62}, "course": {"yaw": -0.85, "high": 0.34},
			"attaque": {"yaw": -0.50, "high": 0.20}, "nuit": {"yaw": -0.42, "high": 0.34}, "nuit_dos": {"yaw": 2.55, "high": 0.62}},
}

var _vp: SubViewport
var _cam: Camera3D
var _sun: DirectionalLight3D
var _moon: DirectionalLight3D
var _env: Environment
var _ground: StandardMaterial3D
var _lamps: Array[OmniLight3D] = []
var _actor: Node3D
var _type := "animal"
var _info := {}


func _initialize() -> void:
	_run.call_deferred()


func _run() -> void:
	var args := {"vues": "face,tete,dos", "taille": "1.0", "out": "bete", "type": "animal", "kind": "wolf"}
	for arg in OS.get_cmdline_user_args():
		if arg.begins_with("--"):
			args[arg.get_slice("=", 0).substr(2)] = arg.get_slice("=", 1)
	_type = args.type
	_stage()
	_info = {"id": 3, "kind": args.kind, "pos": Vector3.ZERO, "heading": 0.0, "speed": 0.0, "health": 1.0}
	_actor = load(SCRIPTS[_type]).new()
	_vp.add_child(_actor)
	_actor.setup(_info)
	_actor.set_process(false)
	if args.has("lumieres"):
		_light(args.lumieres)
	RenderingServer.render_loop_enabled = false
	for view: String in String(args.vues).split(","):
		if not VIEWS.has(view):
			push_error("Vue inconnue : %s (choix : %s)" % [view, ", ".join(VIEWS.keys())])
			continue
		var how: Dictionary = VIEWS[view].duplicate()
		how.merge(ANGLES.get(String(args.kind).replace("brood_", ""), {}).get(view, {}), true)
		await _shoot(view, how, args)
	if args.has("film"):
		await _film(args)
	quit()


func _stage() -> void:
	_vp = SubViewport.new()
	_vp.own_world_3d = true
	_vp.msaa_3d = Viewport.MSAA_4X
	_vp.render_target_update_mode = SubViewport.UPDATE_ALWAYS
	root.add_child(_vp)
	_sun = DirectionalLight3D.new()
	_sun.shadow_enabled = true
	_sun.shadow_bias = 0.03
	_sun.shadow_normal_bias = 1.0
	_sun.directional_shadow_mode = DirectionalLight3D.SHADOW_ORTHOGONAL
	_sun.directional_shadow_max_distance = 40.0
	RenderingServer.directional_shadow_atlas_set_size(4096, true)
	_vp.add_child(_sun)
	_moon = DirectionalLight3D.new() # contre-jour de lune : la silhouette se détache de la nuit
	_moon.light_color = Color(0.55, 0.72, 1.0)
	_moon.light_energy = 0.45
	_moon.rotation_degrees = Vector3(-28, 25, 0)
	_vp.add_child(_moon)
	_env = Environment.new()
	_env.background_mode = Environment.BG_COLOR
	_env.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	_env.fog_enabled = true
	_env.fog_mode = Environment.FOG_MODE_DEPTH
	_env.fog_density = 1.0
	_env.fog_sky_affect = 0.0
	_env.tonemap_mode = Environment.TONE_MAPPER_FILMIC
	var world := WorldEnvironment.new()
	world.environment = _env
	_vp.add_child(world)
	var plane := PlaneMesh.new()
	plane.size = Vector2(160, 160)
	_ground = StandardMaterial3D.new()
	_ground.albedo_texture = _moss()
	_ground.uv1_scale = Vector3(40, 40, 1)
	_ground.texture_filter = BaseMaterial3D.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS_ANISOTROPIC
	_ground.roughness = 1.0
	_ground.metallic_specular = 0.0
	plane.material = _ground
	var floor_ := MeshInstance3D.new()
	floor_.mesh = plane
	_vp.add_child(floor_)
	_cam = Camera3D.new()
	_cam.fov = FOV
	_cam.near = 0.03
	_vp.add_child(_cam)
	_cam.current = true


## Un sol de mousse et de terre (ou de roche), sans dessin qui se répète à l'œil.
func _moss() -> ImageTexture:
	var a := FastNoiseLite.new()
	a.seed = 5
	a.frequency = 0.012
	a.fractal_octaves = 5
	var b := FastNoiseLite.new()
	b.seed = 11
	b.frequency = 0.09
	b.fractal_octaves = 3
	var ia := a.get_seamless_image(512, 512)
	var ib := b.get_seamless_image(512, 512)
	var img := Image.create(512, 512, true, Image.FORMAT_RGB8)
	var tones: Array = GROUND[_type]
	for y in 512:
		for x in 512:
			var m := ia.get_pixel(x, y).r
			var f := ib.get_pixel(x, y).r
			var c := (tones[0] as Color).lerp(tones[1], smoothstep(0.3, 0.7, m))
			c = c.lerp(tones[2], smoothstep(0.55, 0.8, 1.0 - m) * 0.9)
			img.set_pixel(x, y, c * (0.72 + 0.5 * f))
	img.generate_mipmaps()
	return ImageTexture.create_from_image(img)


func _mood(night: bool, far: float) -> void:
	var haze := Color(0.035, 0.05, 0.075) if night else Color(0.58, 0.66, 0.70)
	_env.background_color = haze
	_env.fog_light_color = haze
	_env.fog_depth_begin = far + (1.0 if night else 3.0)
	_env.fog_depth_end = far * 2.0 + (6.0 if night else 16.0)
	_env.fog_depth_curve = 0.8
	_env.ambient_light_color = Color(0.50, 0.62, 0.85) if night else Color(0.68, 0.74, 0.86)
	_env.ambient_light_energy = 0.26 if night else 0.64
	_moon.visible = night
	_env.glow_enabled = night
	_env.glow_intensity = 0.9
	_env.glow_strength = 1.0
	_env.glow_hdr_threshold = 0.95
	_env.glow_bloom = 0.04
	_sun.light_color = Color(0.50, 0.66, 1.0) if night else Color(1.0, 0.94, 0.82)
	_sun.light_energy = 0.12 if night else 0.80
	_sun.rotation_degrees = Vector3(-40, 215, 0)
	for lamp in _lamps:
		lamp.light_energy = float(lamp.get_meta("energy")) * (1.0 if night else 0.12)


## Lueurs portées par la bête : [{"piece": "corps", "at": [x,y,z], "color": [r,g,b], "energy": 1, "range": 2}],
## repère de la pièce. En jeu, ce seraient de vraies petites lampes.
func _light(file: String) -> void:
	var text := FileAccess.get_file_as_string(file)
	if text == "":
		return
	for spot: Dictionary in JSON.parse_string(text):
		for part: MeshInstance3D in _parts(String(spot.piece)):
			var lamp := OmniLight3D.new()
			lamp.light_color = Color(spot.color[0], spot.color[1], spot.color[2])
			lamp.omni_range = spot.range
			lamp.omni_attenuation = 1.3
			lamp.light_specular = 0.0
			lamp.set_meta("energy", float(spot.energy))
			part.add_child(lamp)
			lamp.position = Vector3(spot.at[0], spot.at[1], spot.at[2])
			_lamps.append(lamp)


func _parts(piece: String) -> Array[MeshInstance3D]:
	var out: Array[MeshInstance3D] = []
	var all: Array = _actor.get("_meshes")
	var names: Array = _actor.get("_pieces")
	for i in all.size():
		if i < names.size() and names[i] == piece:
			out.append(all[i])
	if out.is_empty() and not all.is_empty() and piece == "corps":
		out.append(all[0])
	return out


func _pose(how: Dictionary) -> void:
	var motion: Object = _actor.get("_motion")
	if motion == null:
		_info.speed = how.get("speed", 0.0)
		_actor.set("_speed", float(how.get("speed", 0.0)) * 2.4)
		_actor.set("_bite", -1.0)
		_actor.set("_phase", 0.0)
		for k in 60: # l'allure s'établit
			_actor.call("_animate", STEP)
		_actor.set("_phase", float(how.get("beat", 0.7)))
		_actor.call("_animate", STEP * 0.1)
		if how.has("strike"):
			_actor.call("play_attack", "")
			for k in roundi(0.45 * float(how.get("bite", how.strike)) / STEP):
				_actor.call("_animate", STEP)
		return
	motion.set("gait", 0.0)
	motion.set("moving", 0.0)
	motion.set("_attack", -1.0)
	motion.set("_clock", 0.0)
	motion.call("start", _actor.get("_shape"), motion.get("_stance"), 2.0)
	var speed := float(how.get("speed", 0.0)) * sqrt(9.8 * float(_actor.get("_shape").leg))
	_actor.set("_speed", speed)
	if speed > 0.0:
		for k in 180:
			_actor.call("_animate", STEP)
		for k in 240:
			if absf(wrapf(float(motion.get("phase")) - float(how.phase), -0.5, 0.5)) < 0.03:
				break
			_actor.call("_animate", STEP)
		return
	_actor.call("_animate", STEP)
	if how.has("strike"):
		var style: String = _actor.get("_shape").get("attack", "bite")
		var seconds: float = motion.get("ATTACKS")[style].seconds if motion.get("ATTACKS") else 0.5
		motion.call("attack")
		for k in roundi(seconds * float(how.strike) / STEP):
			_actor.call("_animate", STEP)
		return
	motion.set("body_at", Vector3.ZERO)
	motion.set("body_turn", Vector3.ZERO)
	motion.set("neck", Vector3(0.0, float(how.look) * 0.5, 0.0))
	motion.set("nod", Vector3(0.0, float(how.look) * 0.5, 0.0))
	_actor.call("_pose")


func _shoot(view: String, how: Dictionary, args: Dictionary) -> void:
	if args.has("lacet"): # le gros plan tourné autrement (radians)
		how = how.merged({"yaw": float(args.lacet)}, true)
	for key in ["phase", "speed"]: # un autre moment de la foulée, une autre allure
		if args.has(key) and how.has("speed"):
			how[key] = float(args[key])
	var size := Vector2i(Vector2(how.size) * float(args.taille))
	_vp.size = size
	_actor.rotation.y = how.yaw
	if _type == "cave":
		_info.heading = how.yaw
		_actor.apply(_info)
	_pose(how)
	_actor.rotation.y = how.yaw
	_actor.force_update_transform()
	var tan_v := tan(deg_to_rad(FOV) / 2.0)
	var ratio := float(size.x) / size.y
	var target: Vector3
	var dist: float
	if how.has("head"):
		var radius: float
		if args.has("tete"):
			var p: PackedStringArray = String(args.tete).split(",")
			var bone: Node3D = _actor.get("_head") if _type == "cave" else _actor # grottes : repère du corps, avant l'échelle
			target = bone.to_global(Vector3(float(p[0]), float(p[1]), float(p[2])))
			radius = float(p[3]) * bone.scale.x
		else:
			var box := _box(_parts("tete"))
			target = box.get_center()
			radius = maxf(box.size.y, box.size.x) * 0.5
		dist = radius / tan_v
	else:
		var box := _box(_all())
		target = box.get_center()
		var wide := maxf(absf(box.size.x), 0.1) / 2.0
		dist = maxf(box.size.y / 2.0 / tan_v, wide / (tan_v * ratio)) * 1.10 + box.size.z * 0.42
	var way := Vector3(0, float(how.high), -1.0).normalized()
	_cam.look_at_from_position(target + way * dist, target)
	if not how.has("head"):
		for k in 3: # la bête au milieu de l'image, qu'elle remplit
			var seen := _seen()
			target += _cam.global_basis.x * seen.get_center().x * dist + _cam.global_basis.y * seen.get_center().y * dist
			dist *= maxf(seen.size.y / 2.0 / tan_v, seen.size.x / 2.0 / (tan_v * ratio)) / FILL
			_cam.look_at_from_position(target + way * dist, target)
	_mood(how.get("night", false), dist)
	await _shot(args.out + "_" + view + ".png")
	print("image ", view)


## Rectangle où tombe la bête dans l'image (tangentes des angles).
func _seen() -> Rect2:
	var lo := Vector2(INF, INF)
	var hi := -lo
	for part in _all():
		var to_cam := _cam.global_transform.affine_inverse() * part.global_transform
		for i in part.mesh.get_surface_count():
			var points: PackedVector3Array = part.mesh.surface_get_arrays(i)[Mesh.ARRAY_VERTEX]
			for k in range(0, points.size(), 7):
				var q := to_cam * points[k]
				var p := Vector2(q.x, q.y) / -q.z
				lo = lo.min(p)
				hi = hi.max(p)
	return Rect2(lo, hi - lo)


func _film(args: Dictionary) -> void:
	DirAccess.make_dir_recursive_absolute(args.film)
	var how := {"yaw": -1.0, "look": 0.0, "speed": 2.1, "phase": 0.0}
	_vp.size = Vector2i(960, 720)
	_pose(how)
	var box := _box(_all())
	var tan_v := tan(deg_to_rad(FOV) / 2.0)
	var dist := maxf(box.size.y / 2.0 / tan_v, box.size.z / 2.0 / (tan_v * 4.0 / 3.0)) * 1.25
	_mood(false, dist)
	var target := Vector3(0, box.get_center().y, 0)
	_cam.look_at_from_position(target + Vector3(0, dist * 0.14, -dist), target)
	var frames := int(args.get("images", "90"))
	for k in frames:
		_actor.rotation.y = -1.0 - TAU * float(k) / frames
		_actor.call("_animate", STEP)
		_actor.call("_animate", STEP)
		await _shot("%s/%04d.png" % [args.film, k])


func _shot(file: String) -> void:
	await process_frame
	RenderingServer.render_loop_enabled = true
	await process_frame
	await RenderingServer.frame_post_draw
	await process_frame
	await RenderingServer.frame_post_draw
	_vp.get_texture().get_image().save_png(file)
	RenderingServer.render_loop_enabled = false


func _all() -> Array[MeshInstance3D]:
	var out: Array[MeshInstance3D] = []
	for part: MeshInstance3D in _actor.find_children("*", "MeshInstance3D", true, false):
		if part.mesh != null and part.is_visible_in_tree() and part.visibility_range_begin <= 0.0:
			out.append(part)
	return out


func _box(parts: Array[MeshInstance3D]) -> AABB:
	var box := AABB()
	for i in parts.size():
		parts[i].force_update_transform()
		var mine := parts[i].global_transform * parts[i].get_aabb()
		box = mine if i == 0 else box.merge(mine)
	return box
