extends "res://tools/capture_beauty.gd"
## Essai de style (docs/essai-style.md) : le vrai jeu, avec le personnage et le décor faits dans
## Blender (tools/blender) posés à la place des anciens. Mêmes options que capture_beauty.gd,
## plus --style=avant ou --style=apres. Rien de ceci n'est encore dans le jeu.

const DIR := "res://assets/style/"
const HeroPreset := {"arm": 0.305, "leg": 0.115}

var _after := true
var _swap := {}          ## ancienne maille -> nouvelle
var _scene: Dictionary = {}
var _leaf_mats: Array[ShaderMaterial] = []
var _rays: MeshInstance3D
var _screens: Array[MeshInstance3D] = []


func _tour() -> void:
	_after = not OS.get_cmdline_user_args().has("--style=avant")
	_me.weapons[0] = "sword"
	if _after:
		_dress_world()
		_dress_hero()
	var tier2: Dictionary = _data.villages.filter(func(x: Dictionary) -> bool: return x.tier == 2)[0]
	var square := Vector3(tier2.pos.x, tier2.y, tier2.pos.y)
	var edge: Vector3 = square + Vector3(square.x, 0, square.z).normalized() * (tier2.radius + 14.0)
	var spot := _free_near(edge)
	await _shot("oree", spot, square - spot, -0.10, 16.2)
	var hour := 17.0
	var sun := _sun_way(hour)
	await _shot("foret", _clearing(sun), sun, 0.03, hour)
	await _shot("village", _free_near(square + Vector3(square.x, 0, square.z).normalized() * tier2.radius * 0.85), square - spot, -0.08, 15.0)
	if _wanted("portrait"):
		_put(spot, spot - square) # le village derrière le personnage
		await _portrait(spot, (spot - square).normalized())


## Vers le soleil à cette heure (même calcul que ambience.gd).
func _sun_way(hour: float) -> Vector3:
	var turn := clampf((hour - Weather.DAWN) / (Weather.DUSK - Weather.DAWN), 0.0, 1.0)
	return Basis.from_euler(Vector3(-deg_to_rad(lerpf(14.0, 62.0, sin(turn * PI))), lerpf(-1.9, 1.9, turn) + 0.66, 0.0)).z


## Le point dégagé d'où l'on voit le plus d'arbres proches, face au soleil.
func _clearing(sun: Vector3) -> Vector3:
	var way := Vector2(sun.x, sun.z).normalized()
	var best := -1.0
	var found := Vector3.ZERO
	for t: Dictionary in _data.trees:
		if t.kind != "pine" and t.kind != "oak":
			continue
		var p := Vector2(t.pos.x, t.pos.z) - way * 11.0
		var i: int = _data.index_at(p.x, p.y)
		var flat := true
		for k in 8:
			var q := p + Vector2.from_angle(k * TAU / 8.0) * 7.0
			flat = flat and absf(_data.height_at(q.x, q.y) - _data.heights[i]) < 1.4
		if not flat or _data.blocked[i] != 0 or _data.heights[i] < 3.0 or _data.heights[i] > 40.0 or _data.inland[i] > 0.5:
			continue
		var score := 0.0
		for o: Dictionary in _data.trees:
			var d := Vector2(o.pos.x, o.pos.z) - p
			var far := d.dot(way)
			if d.length() < 5.5 or (far < 0.0 and far > -8.0 and absf(d.cross(way)) < 4.0):
				score -= 6.0
			elif far > 0.0 and far < 45.0 and absf(d.cross(way)) < far * 0.8:
				score += 1.6 if o.kind == "pine" else 0.7 if o.kind == "oak" else 0.3
		var rise: float = _data.height_at(p.x + way.x * 30.0, p.y + way.y * 30.0) - _data.heights[i]
		score -= absf(rise) * 0.8
		if score > best:
			best = score
			found = Vector3(p.x, 0, p.y)
	return _ground(found)


func _shot(shot: String, spot: Vector3, ahead: Vector3, pitch: float, hour: float) -> void:
	if not _wanted(shot):
		return
	_main._ambience._sky_wait = 0.0
	if _after:
		_mood.call_deferred(hour)
	await _view(shot, spot, ahead, pitch, {"hour": hour})


## Brume, lumière chaude, éclat des clartés ; l'ambience du jeu ne repasse plus dessus.
func _mood(hour: float) -> void:
	for k in 6:
		await process_frame
	_main._ambience._sky_wait = 1.0e9
	var view: Node = _main._island_view if "_island_view" in _main else _main._ambience._view
	var env: Environment = view.environment
	var low := clampf((hour - 14.0) / 4.0, 0.0, 1.0)
	env.fog_enabled = true
	env.fog_light_color = Color(0.58, 0.71, 0.82).lerp(Color(0.80, 0.68, 0.56), low)
	env.fog_density = lerpf(0.0022, 0.0062, low)
	env.fog_sun_scatter = 0.25
	env.fog_sky_affect = 0.45
	env.fog_aerial_perspective = 0.0
	env.ambient_light_color = Color(0.60, 0.70, 0.86)
	env.ambient_light_energy = 0.50
	env.tonemap_mode = Environment.TONE_MAPPER_FILMIC
	env.tonemap_exposure = 1.0
	env.glow_enabled = true
	env.glow_intensity = 0.35
	env.glow_bloom = 0.0
	env.glow_hdr_threshold = 1.0
	view.sun.light_energy = lerpf(1.05, 1.2, low)
	view.sun.light_color = Color(1.0, 0.86, 0.66).lerp(Color(1.0, 0.74, 0.48), low)
	var ray: ShaderMaterial = _rays.material_override
	ray.set_shader_parameter("strength", lerpf(0.10, 0.34, low))
	ray.set_shader_parameter("sun_way", view.sun.global_basis.z)
	for m in _leaf_mats:
		m.set_shader_parameter("viewer", _main.player.global_position)
	_swap_all(root)


# --- Décor --------------------------------------------------------------------

func _skin(name: String) -> ImageTexture:
	var image := Image.load_from_file(ProjectSettings.globalize_path(DIR + name + ".png"))
	image.generate_mipmaps()
	return ImageTexture.create_from_image(image)


## Les objets d'un fichier de Blender : nom -> nœud.
func _load_scene(file: String) -> Dictionary:
	var doc := GLTFDocument.new()
	var state := GLTFState.new()
	doc.append_from_file(ProjectSettings.globalize_path(DIR + file), state)
	var out := {}
	for node: Node in doc.generate_scene(state).find_children("*", "MeshInstance3D", true, false):
		out[String(node.name)] = node
	return out


func _cards(skin: String, settings: Dictionary) -> ShaderMaterial:
	var m := ShaderMaterial.new()
	m.shader = load("res://shaders/essai/cartes.gdshader")
	m.set_shader_parameter("skin", _skin(skin))
	for key: String in settings:
		m.set_shader_parameter(key, settings[key])
	_leaf_mats.append(m)
	return m


func _plain(skin: String, tint := Vector3.ONE) -> ShaderMaterial:
	var m := ShaderMaterial.new()
	m.shader = load("res://shaders/essai/matiere.gdshader")
	m.set_shader_parameter("skin", _skin(skin))
	m.set_shader_parameter("tint", tint)
	return m


## La maille d'un objet, chaque surface avec la matière de son nom.
func _made(name: String, mats: Dictionary) -> Mesh:
	var mesh: Mesh = (_scene[name] as MeshInstance3D).mesh
	for k in mesh.get_surface_count():
		mesh.surface_set_material(k, mats[mesh.surface_get_material(k).resource_name])
	return mesh


func _dress_world() -> void:
	var view: Node = _main._ambience._view
	_scene = _load_scene("nature.glb")
	var bark := _plain("ecorce")
	var stone := _plain("rocher")
	var pine := _made("sapin", {"ecorce": bark, "aiguilles": _cards("aiguilles", {"heart": Vector3(0, 3.6, 0), "puff": 0.55, "through": Vector3(0.12, 0.18, 0.10), "near_reach": 9.0})})
	var oak := _made("chene", {"ecorce": bark, "feuilles": _cards("feuilles", {"heart": Vector3(0, 4.2, 0), "through": Vector3(0.18, 0.22, 0.07), "near_reach": 9.0})})
	var bush := _made("buisson", {"feuilles": _cards("feuilles", {"heart": Vector3(0, 0.5, 0), "tint": Vector3(0.82, 0.92, 0.80), "sway": 0.02, "through": Vector3(0.14, 0.18, 0.06)})})
	var rock := _made("rocher", {"roche": stone})
	var grass := _made("herbe", {"herbe": _blades()})
	# Les anciennes mailles se retrouvent par leur dossier : Vegetation, Buissons, herbe rase.
	var kinds := {}
	for t: Dictionary in _data.trees:
		kinds[Vector3(t.pos).snapped(Vector3.ONE * 0.05)] = t.kind
	for node: MultiMeshInstance3D in view.get_node("Vegetation").get_children():
		var at: Vector3 = (node.position + node.multimesh.get_instance_transform(0).origin).snapped(Vector3.ONE * 0.05)
		var kind: String = kinds.get(at, "")
		if kind in ["pine", "oak", "rock"]:
			_swap[node.multimesh.mesh] = {"pine": pine, "oak": oak, "rock": rock}[kind]
	for node: MultiMeshInstance3D in view.get_node("Buissons").get_children():
		_swap[node.multimesh.mesh] = bush
	_swap[view._details._lawn] = grass
	_swap_all(root)
	view._details._lawn = grass
	_swap[grass] = grass
	# Sol et murs : mêmes couleurs, autre dessin.
	var skins := {"grass_skin": "herbe_sol", "earth_skin": "terre", "rock_skin": "roche", "stone_skin": "pierre"}
	view._ground.shader = load("res://shaders/essai/sol.gdshader")
	for key: String in skins:
		view._ground.set_shader_parameter(key, _skin(skins[key]))
	skins = {"wood": "bois", "stone": "pierre", "tiles": "tuiles", "plaster": "enduit", "dirt": "terre"}
	view._built.shader = load("res://shaders/essai/murs.gdshader")
	for key: String in skins:
		view._built.set_shader_parameter(key, _skin(skins[key]))
	view._solid.albedo_texture = _bright("roche")
	view._solid.uv1_triplanar = true
	view._solid.uv1_scale = Vector3.ONE * 0.4
	_main._ambience._sky.shader = load("res://shaders/essai/ciel.gdshader")
	if not OS.get_cmdline_user_args().has("--sans-creux"):
		_screen("creux", -120)
	_rays = _screen("rayons", 100)


## Un calcul sur toute l'image, posé devant la caméra ; les petits rangs d'abord.
func _screen(shader: String, rank: int) -> MeshInstance3D:
	var node := MeshInstance3D.new()
	node.mesh = QuadMesh.new()
	node.extra_cull_margin = 16000.0
	node.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	var m := ShaderMaterial.new()
	m.shader = load("res://shaders/essai/%s.gdshader" % shader)
	m.render_priority = rank
	node.material_override = m
	_main.player._camera.add_child(node)
	node.position.z = -1.0
	_screens.append(node)
	return node


func _blades() -> ShaderMaterial:
	var m := ShaderMaterial.new()
	m.shader = load("res://shaders/essai/brins.gdshader")
	m.render_priority = -100
	return m


## Une image grise éclaircie : elle ne fait qu'ajouter du grain aux couleurs unies.
func _bright(name: String) -> ImageTexture:
	var image := Image.load_from_file(ProjectSettings.globalize_path(DIR + name + ".png"))
	image.convert(Image.FORMAT_RGB8)
	image.adjust_bcs(1.75, 0.8, 1.0)
	image.generate_mipmaps()
	return ImageTexture.create_from_image(image)


func _swap_all(from: Node) -> void:
	for node: MultiMeshInstance3D in from.find_children("*", "MultiMeshInstance3D", true, false):
		var next: Mesh = _swap.get(node.multimesh.mesh)
		if next != null and next != node.multimesh.mesh:
			node.multimesh.mesh = next


# --- Personnage ---------------------------------------------------------------

func _dress_hero() -> void:
	var player: Node3D = _main.player
	var keep: Array[Node] = [player._hand, player._shield]
	for node: MeshInstance3D in player._model.find_children("*", "MeshInstance3D", true, false):
		if not keep.any(func(k: Node) -> bool: return k.is_ancestor_of(node)):
			node.layers = 0
	for node: MeshInstance3D in player._hand.find_children("*", "MeshInstance3D", true, false):
		node.layers = 0
	var steel := StandardMaterial3D.new()
	steel.albedo_texture = _skin("armes")
	steel.metallic = 0.35
	steel.metallic_specular = 0.7
	steel.roughness = 0.42
	var sword := MeshInstance3D.new()
	sword.mesh = (_load_scene("armes.glb")["epee"] as MeshInstance3D).mesh
	sword.material_override = steel
	player._hand.add_child(sword)
	var skin := _plain("heros")
	var parts := _load_scene("heros.glb")
	for name: String in parts:
		var part: MeshInstance3D = parts[name]
		var i := 0 if name.ends_with("_g") else 1
		var bone: Node3D = player._model
		if name.begins_with("bras"):
			bone = player._arms[i]
			bone.position.x = HeroPreset.arm * (i * 2 - 1)
		elif name.begins_with("cuisse"):
			bone = player._legs[i]
			bone.position.x = HeroPreset.leg * (i * 2 - 1)
		elif name.begins_with("tibia"):
			bone = player._knees[i]
		var mesh := MeshInstance3D.new()
		mesh.mesh = part.mesh
		mesh.material_override = skin
		bone.add_child(mesh)


func _portrait(spot: Vector3, ahead: Vector3) -> void:
	var player: Node3D = _main.player
	_main._ambience._sky_wait = 0.0
	var state := CLEAR.duplicate()
	state.hour = 16.2
	state.night = 0.0
	_main._ambience.freeze(state)
	if _after:
		_mood.call_deferred(16.2)
	var hidden: Array[Node] = root.find_children("*", "CanvasLayer", true, false)
	for layer: CanvasLayer in hidden:
		layer.visible = false
	var camera := Camera3D.new()
	root.add_child(camera)
	camera.fov = 34.0
	camera.far = 4000.0
	for k in 14:
		_me.hp = 100.0
		await process_frame
	var front: Vector3 = (-player._model.global_basis.z).rotated(Vector3.UP, 0.55)
	var at: Vector3 = player.global_position
	camera.look_at_from_position(at + front * 3.3 + Vector3.UP * 1.45, at + Vector3.UP * 1.02)
	camera.make_current()
	for node in _screens:
		node.reparent(camera, false)
	for k in 4:
		await process_frame
	await RenderingServer.frame_post_draw
	root.get_texture().get_image().save_png("%s/ile%d_portrait.png" % [_out, _seed])
