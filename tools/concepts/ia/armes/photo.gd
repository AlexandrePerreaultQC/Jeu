extends SceneTree
## Photos d'objets proposés (armes, boucliers, butin), avec le nuanceur et la lumière du jeu : lit les .glb et leurs
## images sans rien importer ni changer dans le jeu. Une seule partie de Godot fait toutes les photos d'un plan.
##   xvfb-run -a godot --audio-driver Dummy --rendering-driver opengl3 --path <jeu> \
##     -s tools/concepts/ia/armes/photo.gd -- plan.json
## Plan : {"photos": [ {…}, … ]}. Une photo d'objet sur fond transparent :
##   {"out", "glb", "png", "piece", "size": [l, h], "pose": "plat|profil|crosse|debout|dos", "turn": [tangage, lacet, roulis],
##    "look": [x, y, z] (point regardé, repère de l'objet), "half": demi-hauteur de l'image (m), "nuit": 0|1,
##    "corde": "bow|crossbow" (ajoute la corde que le jeu tend lui-même)}
## Dans la main d'un joueur du jeu, avec ses gestes à lui :
##   {"out", "glb", "png", "piece", "main": "dagger" (clé de rules.gd) ou "bouclier": 1..3, "armure": 0..3, "qui": numéro du joueur (sa tenue),
##    "cap": degrés, "geste": "repos|marche|coup|bande|joue" (joue : il joue de l'instrument), "instant": images après le coup, "look": [x, y, z], "half"}
##   "porte": {"torso": "armure_1", "head": …, "back": "carquois"} : des pièces du .glb portées par lui (clés de BodyRig.gear ;
##   back : au dos ; "" : rien), "corps": "torse_nu" : le buste qu'il a dessous
## Plusieurs pièces d'un même .glb posées côte à côte : "pieces": [[nom, [x, y, z], [tangage, lacet, roulis]], …].
## Sans "glb" : l'objet tel qu'il est dans le jeu ("jeu": clé de rules.gd, ou "decor": pièce, "image": sa peinture).

const Body := preload("res://src/view/body_parts.gd")
const LootView := preload("res://src/view/loot_view.gd")
const BodyShader := preload("res://shaders/body.gdshader")
const Glow := preload("res://src/view/breed_looks.gd")
const Fighter := preload("res://src/view/fighter_view.gd")
const FOV := 18.0
const ZONES := {"metal": 7.0, "lueur": 8.0} ## comme graver.gd : par le début du nom de la matière
## Le soleil et l'ombre des portraits du jeu ; la caméra regarde ici vers -z.
const DAY := {"ambient": 0.62, "tint": Color(0.68, 0.74, 0.86), "sun": 0.9, "color": Color.WHITE}
const NIGHT := {"ambient": 0.17, "tint": Color(0.50, 0.62, 0.88), "sun": 0.12, "color": Color(0.62, 0.74, 1.0)}
const SCENE := {"day": Color(0.56, 0.68, 0.76), "night": Color(0.045, 0.06, 0.085), "grass": Color(0.45, 0.55, 0.33), "dark": Color(0.30, 0.31, 0.33)}
## Objet couché pointe vers -z : vu à plat (son dos +y vers nous) ou de profil (son côté +x vers nous), pointe à droite.
const POSES := {"plat": [Vector3(0, -1, 0), Vector3(0, 0, 1), Vector3(-1, 0, 0)], "profil": [Vector3(0, 0, 1), Vector3(0, 1, 0), Vector3(-1, 0, 0)],
		"crosse": [Vector3(0, 0, 1), Vector3(-1, 0, 0), Vector3(0, -1, 0)], # l'arbalète, vue de son côté droit
		"debout": [Vector3(-1, 0, 0), Vector3(0, 1, 0), Vector3(0, 0, -1)], "dos": [Vector3(1, 0, 0), Vector3(0, 1, 0), Vector3(0, 0, 1)]}

var _vp := SubViewport.new()
var _env := Environment.new()
var _sun := DirectionalLight3D.new()
var _cam := Camera3D.new()
var _ground := MeshInstance3D.new()
var _grass := StandardMaterial3D.new()
var _known := {}          ## « glb » -> {pièce: maille}
var _actors := {}         ## « qui:armure:arme:bouclier » -> [acteur, fiche]


func _initialize() -> void:
	_run()


func _run() -> void:
	Glow.dark = 0.0
	var plan: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(OS.get_cmdline_user_args()[0]))
	_vp.own_world_3d = true
	_vp.msaa_3d = Viewport.MSAA_4X
	_vp.render_target_update_mode = SubViewport.UPDATE_ALWAYS
	root.add_child(_vp)
	_sun.shadow_enabled = true
	_sun.directional_shadow_max_distance = 12.0
	_sun.directional_shadow_mode = DirectionalLight3D.SHADOW_ORTHOGONAL
	_vp.add_child(_sun)
	_env.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	var world := WorldEnvironment.new()
	world.environment = _env
	_vp.add_child(world)
	_cam.fov = FOV
	_vp.add_child(_cam)
	_cam.current = true
	var plane := PlaneMesh.new()
	plane.size = Vector2(80, 80)
	plane.material = _grass
	_ground.mesh = plane
	_vp.add_child(_ground)
	for shot: Dictionary in plan.photos:
		_vp.size = Vector2i(int(shot.size[0]), int(shot.size[1]))
		var night: bool = shot.get("nuit", 0) > 0
		var mood := NIGHT if night else DAY
		_env.ambient_light_color = mood.tint
		_env.ambient_light_energy = mood.ambient
		_sun.light_energy = mood.sun
		_sun.light_color = mood.color
		if shot.has("main") or shot.has("bouclier"):
			await _in_hand(shot, night)
		else:
			await _alone(shot)
	quit()


func _alone(shot: Dictionary) -> void:
	_vp.transparent_bg = true
	_env.background_mode = Environment.BG_CLEAR_COLOR
	_ground.visible = false
	for other: String in _actors:
		_actors[other][0].visible = false
	_sun.rotation_degrees = Vector3(-42, -35, 0)
	var node := MeshInstance3D.new()
	node.mesh = _mesh(shot)
	if shot.has("decor"):
		node.material_override = Body.own_paint({}, shot.image)
	var pose: Array = POSES[shot.get("pose", "plat")]
	var turn: Array = shot.get("turn", [0, 0, 0])
	var stand := Basis(pose[0], pose[1], pose[2])
	var spin := Basis.from_euler(Vector3(deg_to_rad(turn[0]), deg_to_rad(turn[1]), deg_to_rad(turn[2])))
	node.basis = spin * stand
	_vp.add_child(node)
	if shot.has("corde"):
		_child(node, "Corde").mesh = _string(shot.corde)
	var look: Array = shot.get("look", [])
	var half: float = shot.get("half", 0.0)
	var target := Vector3.ZERO
	if look.is_empty():
		var box := _bounds(node.mesh, node.basis)
		target = box.get_center()
		half = maxf(box.size.y, box.size.x * shot.size[1] / shot.size[0]) * 0.5 * float(shot.get("marge", 1.06))
	else:
		target = node.basis * Vector3(look[0], look[1], look[2])
	_cam.far = 200.0
	# un objet long vu de biais : reculer et zoomer, sinon le bout proche sort de l'image
	var away := half / tan(deg_to_rad(FOV) / 2.0)
	if look.is_empty():
		away = maxf(away, _bounds(node.mesh, node.basis).size.x * 2.4)
		for k in 2: # recentrer sur ce que la caméra voit vraiment, bout proche compris
			var seen := _seen(node.mesh, node.basis, target, away)
			target += Vector3(seen.get_center().x, seen.get_center().y, 0) * away
			half = maxf(seen.size.y, seen.size.x * shot.size[1] / shot.size[0]) * 0.5 * float(shot.get("marge", 1.06)) * away
	_cam.fov = rad_to_deg(2.0 * atan(half / away))
	_cam.look_at_from_position(target + Vector3(0, 0, away), target)
	await _snap(shot.out)
	node.queue_free()


## Le cadre d'une maille tournée vue d'une caméra à « away » de « target », en tangentes d'angle.
func _seen(mesh: Mesh, turned: Basis, target: Vector3, away: float) -> Rect2:
	var low := Vector2(INF, INF)
	var high := -low
	for surface in mesh.get_surface_count():
		for v: Vector3 in mesh.surface_get_arrays(surface)[Mesh.ARRAY_VERTEX]:
			var from := turned * v - target
			var at := Vector2(from.x, from.y) / (away - from.z)
			low = low.min(at)
			high = high.max(at)
	return Rect2(low, high - low)


## La boîte au plus juste d'une maille tournée, sommet par sommet.
func _bounds(mesh: Mesh, turned: Basis) -> AABB:
	var box := AABB()
	var first := true
	for surface in mesh.get_surface_count():
		for v: Vector3 in mesh.surface_get_arrays(surface)[Mesh.ARRAY_VERTEX]:
			if first:
				box = AABB(turned * v, Vector3.ZERO)
				first = false
			else:
				box = box.expand(turned * v)
	return box


func _in_hand(shot: Dictionary, night: bool) -> void:
	_vp.transparent_bg = false
	_env.background_mode = Environment.BG_COLOR
	_env.background_color = SCENE.night if night else SCENE.day
	_grass.albedo_color = SCENE.dark if night else SCENE.grass
	_ground.visible = true
	_sun.rotation_degrees = Vector3(-42, 215, 0)
	var weapon: String = shot.get("main", "sword")
	var shield := int(shot.get("bouclier", 0))
	var who := int(shot.get("qui", 3))
	var key := "%d:%d:%s:%d" % [who, int(shot.get("armure", 1)), weapon, shield]
	for other: String in _actors:
		_actors[other][0].visible = other == key
	if not _actors.has(key):
		var made: Node3D = Fighter.new()
		_vp.add_child(made)
		var card := {"id": who, "kind": "", "pos": Vector3.ZERO, "heading": 0.0, "speed": 0.0, "health": 1.0,
				"armor": int(shot.get("armure", 1)), "shield": shield, "weapon": weapon}
		made.setup(card)
		_actors[key] = [made, card]
	var actor: Node3D = _actors[key][0]
	var info: Dictionary = _actors[key][1]
	var mesh := _mesh(shot) if shot.has("glb") else null
	info.heading = deg_to_rad(float(shot.get("cap", -40)))
	info.speed = 0.0
	info.erase("draw")
	info.erase("air")
	actor.rotation.y = info.heading
	RenderingServer.render_loop_enabled = false
	await _settle(actor, info, mesh, shot, 45)
	match String(shot.get("geste", "repos")):
		"marche":
			info.speed = 3.4
			await _settle(actor, info, mesh, shot, int(shot.get("instant", 26)))
		"coup":
			actor.play_attack(info.weapon)
			await _settle(actor, info, mesh, shot, int(shot.get("instant", 11)))
		"bande":
			info.draw = 5.0
			await _settle(actor, info, mesh, shot, 40)
		"joue":
			info.air = 0
			await _settle(actor, info, mesh, shot, 40)
	var look: Array = shot.get("look", [0, 0.95, 0])
	var target := Basis(Vector3.UP, info.heading) * Vector3(look[0], look[1], look[2]) if shot.get("suit", 1) > 0 else Vector3(look[0], look[1], look[2])
	var dist := float(shot.get("half", 1.0)) / tan(deg_to_rad(FOV) / 2.0)
	_cam.fov = FOV
	_cam.look_at_from_position(target + Vector3(0, dist * float(shot.get("plongee", 0.10)), -dist), target)
	RenderingServer.render_loop_enabled = true
	await _settle(actor, info, mesh, shot, 2)
	await _snap(shot.out)


## Le jeu remet sa propre arme à chaque image : on repose la nôtre par-dessus.
func _settle(actor: Node3D, info: Dictionary, mesh: Mesh, shot: Dictionary, frames: int) -> void:
	for k in frames:
		actor.apply(info)
		for label: Label3D in actor.find_children("*", "Label3D", true, false):
			label.visible = false
		if mesh != null and shot.has("main") and not shot.has("portebouclier"):
			if shot.main == "bow":
				_bow(actor, mesh)
			elif String(shot.get("geste", "")) == "joue":
				_instead(actor._lute, "Instrument", mesh)
			else:
				actor._weapon_node.mesh = mesh
				actor._weapon_node.material_override = null
			if shot.main == "crossbow" and shot.has("corde"):
				_child(actor._weapon_node, "Corde").mesh = _string("crossbow")
		elif mesh != null and int(shot.get("bouclier", 0)) > 0:
			actor._shield.mesh = mesh
			actor._shield.material_override = null
		if shot.has("porte"):
			_wear(actor, shot)
		await process_frame


## Habille le joueur des pièces demandées ("" : rien) ; une clé absente garde ce que le jeu y met.
func _wear(actor: Node3D, shot: Dictionary) -> void:
	var pieces: Dictionary = _pieces(shot)
	for slot: String in shot.porte:
		if slot != "back":
			for node: MeshInstance3D in actor._rig.gear[slot]:
				node.mesh = pieces.get(shot.porte[slot])
				node.material_override = null
	_child(actor._rig.torso, "Dos").mesh = pieces.get(shot.porte.get("back", ""))
	if shot.has("corps"):
		actor._rig.torso.mesh = Body.piece(shot.corps)


## L'arc du jeu refait sa corde à chaque image : on cache le sien, on garde sa corde.
func _bow(actor: Node3D, mesh: Mesh) -> void:
	_instead(actor._weapon_node, "Arc", mesh)
	_child(actor._weapon_node, "Corde").mesh = _string("bow", actor.anim.string_pull())


## Un objet que le jeu refait à chaque image : on cache le sien et on montre le nôtre à la même place.
func _instead(hand: MeshInstance3D, name: String, mesh: Mesh) -> void:
	hand.layers = 0
	hand.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	_child(hand, name).mesh = mesh


## La corde que le jeu tend lui-même à l'arc et à l'arbalète, sans l'arme.
func _string(weapon: String, pull := 0.0) -> ArrayMesh:
	var drawn: Mesh = LootView.weapon_mesh(weapon, pull)
	var string := ArrayMesh.new()
	string.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, drawn.surface_get_arrays(1))
	var thread := StandardMaterial3D.new()
	thread.albedo_color = Color(0.62, 0.55, 0.42)
	string.surface_set_material(0, thread)
	return string


func _child(parent: Node3D, name: String) -> MeshInstance3D:
	var node: MeshInstance3D = parent.get_node_or_null(name)
	if node == null:
		node = MeshInstance3D.new()
		node.name = name
		parent.add_child(node)
	return node


func _snap(path: String) -> void:
	for k in 2:
		await process_frame
	await RenderingServer.frame_post_draw
	_vp.get_texture().get_image().save_png(path)


## La maille demandée : une proposition (glb et png), ou ce que le jeu montre aujourd'hui.
func _mesh(shot: Dictionary) -> Mesh:
	if shot.has("jeu"):
		var now: String = shot.jeu # "bouclier:2", ou la clé d'une arme
		return LootView.shield_mesh(int(now.get_slice(":", 1))) if now.begins_with("bouclier") else LootView.weapon_mesh(now)
	if shot.has("decor"):
		return Body.piece(shot.decor)
	var pieces := _pieces(shot)
	if not shot.has("pieces"):
		return pieces[shot.piece] if shot.has("piece") else pieces.values()[0]
	var out := ArrayMesh.new()
	for one: Array in shot.pieces:
		var turn: Array = one[2] if one.size() > 2 else [0, 0, 0]
		var place := Transform3D(Basis.from_euler(Vector3(deg_to_rad(turn[0]), deg_to_rad(turn[1]), deg_to_rad(turn[2]))), Vector3(one[1][0], one[1][1], one[1][2]))
		var mesh: ArrayMesh = pieces[one[0]]
		for k in mesh.get_surface_count():
			var arrays := mesh.surface_get_arrays(k)
			for i in arrays[Mesh.ARRAY_VERTEX].size():
				arrays[Mesh.ARRAY_VERTEX][i] = place * arrays[Mesh.ARRAY_VERTEX][i]
				arrays[Mesh.ARRAY_NORMAL][i] = place.basis * arrays[Mesh.ARRAY_NORMAL][i]
			out.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays)
			out.surface_set_material(out.get_surface_count() - 1, mesh.surface_get_material(k))
	return out


func _pieces(shot: Dictionary) -> Dictionary:
	if not _known.has(shot.glb):
		_known[shot.glb] = _load(shot.glb, shot.png)
	return _known[shot.glb]


## Les pièces du .glb, chaque sommet marqué de la zone de sa matière comme dans le jeu.
func _load(path: String, picture: String) -> Dictionary:
	var image := Image.load_from_file(picture)
	image.generate_mipmaps()
	var paint := ShaderMaterial.new()
	paint.shader = BodyShader
	paint.set_shader_parameter("skin", ImageTexture.create_from_image(image))
	var doc := GLTFDocument.new()
	var state := GLTFState.new()
	doc.append_from_file(path, state)
	var scene := doc.generate_scene(state)
	var out := {}
	for node: MeshInstance3D in scene.find_children("*", "MeshInstance3D", true, false):
		var mesh := ArrayMesh.new()
		for s in node.mesh.get_surface_count():
			var arrays: Array = node.mesh.surface_get_arrays(s)
			var zone := 0.0
			for start: String in ZONES:
				if node.mesh.surface_get_material(s).resource_name.begins_with(start):
					zone = ZONES[start] / 8.0
			var colors := PackedColorArray()
			colors.resize(arrays[Mesh.ARRAY_VERTEX].size())
			colors.fill(Color(zone, 0, 0))
			arrays[Mesh.ARRAY_COLOR] = colors
			arrays[Mesh.ARRAY_TANGENT] = null
			mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays)
			mesh.surface_set_material(s, paint)
		out[String(node.name)] = mesh
	scene.free()
	return out
