extends SceneTree
## Photos d'un PNJ proposé, monté sur les vrais os du jeu : l'acteur du jeu est créé, animé par
## son code habituel, puis ses pièces sont remplacées par celles des fichiers corps.glb et
## arme.glb (aucune importation). Même lumière que portraits.gd.
## Arguments : --type=resident|joueur --kind=castle_guard --modele=/dossier --out=/prefixe
##   --vues=face,dos,cote,pres,marche,coup --bouclier=0..3 --arme=clé de rules.gd
##   --epaules=0|1 (au lieu des vues : gros plans d'une épaule, 0 gauche ou 1 droite, dans les gestes de JOINTS)
##   --film (au lieu des vues : une suite d'images prefixe_0000.jpg, il marche en tournant puis frappe)
##   --tete=y (hauteur du gros plan) ou --point=x,y,z (son centre, repère du modèle) --rayon=0.30 --cap=-0.35 (d'où on le regarde) --plongee=0.06 (de combien d'en haut) --nuit (le soir, pour les lumières)
##   --decor=piliers|troncs|rochers|stalagmites|epave (silhouettes derrière lui, pour la nuit)
##   --raide (membres d'un bloc, sans les joints souples de soft_joints.gd) --marge=1.1 (de l'air autour) --entier (l'arme aussi dans le cadre du coup et de la marche) --lampe=x,y,z,portée,force,r,v,b;… (lumières portées, repère du modèle) --taille=900

const FOV := 26.0
const VIEWS := {"face": -0.45, "dos": PI - 0.5, "cote": PI / 2 - 0.15, "pres": -0.35, "devant": 0.0,
		"marche": -0.70, "coup": -0.70, "profil": PI / 2 - 0.15, "gauche": -PI / 2 + 0.15}
## Le film : images par seconde, hauteur vue et milieu de l'image (m, taille d'un humain), d'où il part (rad).
const FILM := {"rate": 30, "tall": 2.75, "middle": 1.13, "from": -0.70}
## Ses gestes : secondes, vitesse (m/s), tours sur lui-même, coup donné au début, arc bandé.
const ACTS := {
	"melee": [{"seconds": 3.2, "speed": 2.4, "turns": 1.0}, {"seconds": 0.35}, {"seconds": 0.95, "strike": true}, {"seconds": 1.1, "strike": true}],
	"bow": [{"seconds": 3.2, "speed": 2.4, "turns": 1.0}, {"seconds": 0.35}, {"seconds": 1.2, "draw": true}, {"seconds": 0.85, "strike": true}],
}
## Les épaules de près : gestes (vitesse, coup, images de jeu avant la photo), côtés d'où l'on regarde (rad), rayon (m).
const JOINTS := {"radius": 0.30, "sides": [-0.55, PI - 0.55], "poses": [{"wait": 40}, {"speed": 3.4, "wait": 22}, {"speed": 3.4, "wait": 9},
		{"strike": true, "wait": 5}, {"wait": 6}]}
const SCRIPTS := {"resident": "res://src/view/resident_view.gd", "joueur": "res://src/view/fighter_view.gd"}
const Glow := preload("res://src/view/breed_looks.gd")
const Body := preload("res://src/view/body_parts.gd")
const BodyShader := preload("res://shaders/body.gdshader")
const LootView := preload("res://src/view/loot_view.gd")
const SoftJoints := preload("res://src/view/soft_joints.gd")
const ZONES := {"metal": 7, "lueur": 8}
## Silhouettes derrière le personnage : rayon au pied, rayon en haut, hauteur, côtés, combien, penchant (rad).
const DECORS := {
	"piliers": {"low": 0.62, "high": 0.62, "tall": 9.0, "sides": 8, "count": 9, "lean": 0.0},
	"troncs": {"low": 0.30, "high": 0.16, "tall": 9.0, "sides": 9, "count": 22, "lean": 0.05},
	"rochers": {"low": 1.30, "high": 0.35, "tall": 3.4, "sides": 6, "count": 13, "lean": 0.16},
	"stalagmites": {"low": 0.62, "high": 0.04, "tall": 2.7, "sides": 7, "count": 24, "lean": 0.07},
	"epave": {"ribs": 9, "first": 2.3, "gap": 0.85, "wide": 2.3, "tall": 2.3, "thick": 0.095, "mast": 0.13, "turn": 0.38, "lean": 0.10, "strakes": [3, 5, 7]},
}

var _args := {}
var _soft: Array[Array] = [] ## membres souples : [maille, son os, l'os d'avant le tient, l'os d'après]


func _initialize() -> void:
	_run()


## Les joints suivent la pose de l'image qu'on dessine : avant, la manche avait un pas de retard.
func _bend() -> void:
	for limb: Array in _soft:
		SoftJoints.bend(limb[0], limb[1], limb[2], limb[3])


func _run() -> void:
	RenderingServer.frame_pre_draw.connect(_bend)
	for arg in OS.get_cmdline_user_args():
		if arg.begins_with("--"):
			_args[arg.get_slice("=", 0).substr(2)] = arg.substr(arg.find("=") + 1) if "=" in arg else "1"
	Glow.dark = 0.0 # seulement les lumières demandées (« --lampe »), pas celles que le jeu donne à cette sorte
	var out: String = _args.get("out", "photo")
	var wide := int(_args.get("taille", "900"))
	var size := Vector2i(wide, wide * 10 / 9)
	var night: bool = _args.has("nuit")
	var vp := SubViewport.new()
	vp.size = size
	vp.msaa_3d = Viewport.MSAA_4X
	vp.render_target_update_mode = SubViewport.UPDATE_ALWAYS
	root.add_child(vp)
	var sun := DirectionalLight3D.new()
	sun.rotation_degrees = Vector3(-42, 215, 0)
	sun.light_energy = 0.10 if night else 0.9
	sun.light_color = Color(0.62, 0.74, 1.0) if night else Color.WHITE
	sun.shadow_enabled = true
	vp.add_child(sun)
	var env := Environment.new()
	env.background_mode = Environment.BG_COLOR
	env.background_color = Color(0.045, 0.06, 0.085) if night else Color(0.56, 0.68, 0.76)
	env.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	env.ambient_light_color = Color(0.50, 0.62, 0.88) if night else Color(0.68, 0.74, 0.86)
	env.ambient_light_energy = 0.16 if night else 0.62
	var world := WorldEnvironment.new()
	world.environment = env
	vp.add_child(world)
	var ground := MeshInstance3D.new()
	var plane := PlaneMesh.new()
	plane.size = Vector2(80, 80)
	var grass := StandardMaterial3D.new()
	grass.albedo_color = Color(0.30, 0.31, 0.33) if night else Color(0.45, 0.55, 0.33)
	plane.material = grass
	ground.mesh = plane
	vp.add_child(ground)
	if _args.has("decor"):
		_backdrop(vp, DECORS[_args.decor])
	var cam := Camera3D.new()
	cam.fov = FOV
	vp.add_child(cam)
	cam.current = true

	var info := {"id": 3, "kind": _args.get("kind", "castle_guard"), "pos": Vector3.ZERO, "heading": 0.0, "speed": 0.0,
			"health": 1.0, "armor": 0, "shield": int(_args.get("bouclier", "0")), "weapon": _args.get("arme", "sword")}
	var actor: Node3D = load(SCRIPTS[_args.get("type", "resident")]).new()
	vp.add_child(actor)
	actor.setup(info)
	actor.apply(info)
	await process_frame
	var folder: String = _args.get("modele", "")
	var swap := {}
	if folder != "":
		swap = _pieces(folder)
		_mount(actor, swap)
	if _args.has("epaules"):
		await _joints(actor, info, swap, vp, cam, out)
		quit()
		return
	if _args.has("film"):
		await _film(actor, info, swap, vp, cam, out)
		quit()
		return
	for view: String in String(_args.get("vues", "face,pres,dos")).split(","):
		var heading: float = float(_args.get("cap", VIEWS[view])) if view == "pres" else VIEWS[view]
		info.heading = heading
		info.speed = 0.0
		info.erase("draw")
		actor.rotation.y = heading
		actor.apply(info)
		RenderingServer.render_loop_enabled = false
		await _settle(actor, info, swap, 50)
		if view == "marche":
			info.speed = 3.4
			await _settle(actor, info, swap, 26)
		elif view == "coup":
			if info.weapon == "bow": # il bande son arc
				info.draw = 5.0
				await _settle(actor, info, swap, 40)
			else:
				actor.play_attack(info.weapon)
				await _settle(actor, info, swap, int(_args.get("instant", "11")))
		var box := _box(actor, _args.has("entier") and view in ["coup", "marche"])
		var half := Vector2(maxf(box.size.x, box.size.z * 0.6), box.size.y) / 2.0 * float(_args.get("marge", "1.0"))
		var tan_v := tan(deg_to_rad(FOV) / 2.0)
		var dist := maxf(half.y / tan_v, half.x / (tan_v * size.x / size.y)) * 1.10 + box.size.z / 2.0
		var target := box.get_center()
		if view == "pres":
			var spot := String(_args.get("point", "0,%s,-0.04" % _args.get("tete", "1.60"))).split_floats(",")
			target = Basis(Vector3.UP, heading) * (Vector3(spot[0], spot[1], spot[2]) * actor.scale.y)
			dist = float(_args.get("rayon", "0.34")) * actor.scale.y / tan_v
		cam.look_at_from_position(target + Vector3(0, dist * (float(_args.get("plongee", "0.06")) if view == "pres" else 0.13), -dist), target)
		RenderingServer.render_loop_enabled = true
		await _settle(actor, info, swap, 3)
		await RenderingServer.frame_post_draw
		vp.get_texture().get_image().save_png("%s_%s.png" % [out, view])
		print("image ", view, " boîte ", box.size)
	quit()


## Une épaule de près dans chaque geste, une bande par côté regardé : on y voit si la manche tient au corps.
func _joints(actor: Node3D, info: Dictionary, swap: Dictionary, vp: SubViewport, cam: Camera3D, out: String) -> void:
	var poses: Array = JOINTS.poses
	var joint: Node3D = actor._rig.arms[int(_args.epaules)]
	var dist: float = JOINTS.radius * actor.scale.y / tan(deg_to_rad(FOV) / 2.0)
	var size := vp.size
	var sheet := Image.create(size.x * poses.size(), size.y * JOINTS.sides.size(), false, Image.FORMAT_RGB8)
	for row: int in JOINTS.sides.size():
		info.heading = JOINTS.sides[row]
		info.speed = 0.0
		actor.rotation.y = info.heading
		RenderingServer.render_loop_enabled = false # rien à voir entre deux gestes (demande --fixed-fps)
		await _settle(actor, info, swap, 60)
		for k in poses.size():
			var pose: Dictionary = poses[k]
			info.speed = pose.get("speed", 0.0)
			if pose.has("strike"):
				await _settle(actor, info, swap, 30)
				actor.play_attack(info.weapon)
			await _settle(actor, info, swap, pose.wait)
			var target := joint.global_position + Vector3(0.0, -0.03, 0.0) * actor.scale.y
			cam.look_at_from_position(target + Vector3(0.0, dist * 0.30, -dist), target)
			RenderingServer.render_loop_enabled = true
			await _settle(actor, info, swap, 1)
			await RenderingServer.frame_post_draw
			var shot := vp.get_texture().get_image()
			shot.convert(Image.FORMAT_RGB8)
			sheet.blit_rect(shot, Rect2i(Vector2i.ZERO, size), Vector2i(size.x * k, size.y * row))
			RenderingServer.render_loop_enabled = false
	sheet.save_png(out + "_epaules.png")


## Il marche en faisant un tour sur lui-même, s'arrête, puis frappe : une image par pas de temps, même cadre pour tous.
func _film(actor: Node3D, info: Dictionary, swap: Dictionary, vp: SubViewport, cam: Camera3D, out: String) -> void:
	var big: float = actor.scale.y
	var target := Vector3(0.0, FILM.middle * big, 0.0)
	var dist: float = FILM.tall * big / 2.0 / tan(deg_to_rad(FOV) / 2.0)
	cam.look_at_from_position(target + Vector3(0.0, dist * 0.13, -dist), target)
	info.heading = FILM.from
	actor.rotation.y = FILM.from
	RenderingServer.render_loop_enabled = false # rien à voir pendant qu'il prend sa pose (demande --fixed-fps)
	await _settle(actor, info, swap, 50)
	RenderingServer.render_loop_enabled = true
	var frame := 0
	for act: Dictionary in ACTS["bow" if info.weapon == "bow" else "melee"]:
		var count := roundi(act.seconds * FILM.rate)
		info.speed = act.get("speed", 0.0)
		if act.has("strike"):
			actor.play_attack(info.weapon)
		for k in count:
			info.heading = FILM.from + TAU * act.get("turns", 0.0) * smoothstep(0.0, 1.0, (k + 1.0) / count)
			if act.has("draw"):
				info.draw = float(k) / FILM.rate
			else:
				info.erase("draw")
			await _settle(actor, info, swap, 1)
			await RenderingServer.frame_post_draw
			vp.get_texture().get_image().save_jpg("%s_%04d.jpg" % [out, frame], 0.93)
			frame += 1
		info.heading = FILM.from
	print("film : ", frame, " images")


## Des formes sombres en arc derrière lui, toujours les mêmes d'une photo à l'autre.
func _backdrop(where: Node, shape: Dictionary) -> void:
	var rng := RandomNumberGenerator.new()
	rng.seed = 7
	var stone := StandardMaterial3D.new()
	stone.albedo_color = Color(0.20, 0.21, 0.24)
	stone.roughness = 1.0
	if shape.has("ribs"):
		_wreck(where, shape, stone, rng)
		return
	for k: int in shape.count:
		var form := CylinderMesh.new()
		var scale := rng.randf_range(0.75, 1.25)
		form.bottom_radius = shape.low * scale
		form.top_radius = shape.high * scale
		form.height = shape.tall * rng.randf_range(0.7, 1.15)
		form.radial_segments = shape.sides
		form.rings = 1
		form.material = stone
		var node := MeshInstance3D.new()
		node.mesh = form
		var turn := (k + 0.5 + rng.randf_range(-0.25, 0.25)) / float(shape.count) * 1.9 - 0.95
		var far := rng.randf_range(3.6, 5.0) if k % 2 == 0 else rng.randf_range(5.6, 8.5)
		node.position = Vector3(sin(turn) * far * 1.25, form.height * 0.48, cos(turn) * far)
		node.rotation = Vector3(rng.randf_range(-1, 1) * shape.lean, rng.randf() * TAU, rng.randf_range(-1, 1) * shape.lean)
		where.add_child(node)


## Carcasse de navire échouée : membrures en U plus ou moins cassées, quelques bordés, mât penché et sa vergue.
func _wreck(where: Node, shape: Dictionary, wood: Material, rng: RandomNumberGenerator) -> void:
	var hull := Node3D.new()
	hull.rotation = Vector3(0.0, shape.turn, shape.lean)
	where.add_child(hull)
	for side: float in [-1.0, 1.0]:
		var before: Array[Vector3] = []
		for k: int in shape.ribs:
			var far: float = shape.first + k * shape.gap
			var stop := rng.randf_range(0.62, 1.0)
			var rib: Array[Vector3] = []
			for i in 11:
				var turn := i / 10.0 * 1.8 * stop
				rib.append(Vector3(side * (0.15 + shape.wide * sin(turn)), shape.tall * (1.0 - cos(turn)) - 0.3, far))
				if i > 0:
					_beam(hull, rib[i - 1], rib[i], lerpf(shape.thick, shape.thick * 0.55, i / 10.0), wood)
			for i: int in shape.strakes:
				if not before.is_empty() and rng.randf() < 0.72:
					_beam(hull, before[i], rib[i], shape.thick * 0.6, wood)
			before = rib
	_beam(hull, Vector3(-0.4, -0.3, 6.0), Vector3(-3.4, 6.2, 7.0), shape.mast, wood)
	_beam(hull, Vector3(-3.9, 3.1, 6.4), Vector3(-0.4, 4.9, 6.6), shape.mast * 0.55, wood)


func _beam(where: Node, from: Vector3, to: Vector3, radius: float, wood: Material) -> void:
	var form := CylinderMesh.new()
	form.bottom_radius = radius
	form.top_radius = radius * 0.94
	form.height = from.distance_to(to) * 1.06
	form.radial_segments = 7
	form.rings = 1
	form.material = wood
	var node := MeshInstance3D.new()
	node.mesh = form
	node.transform = Transform3D(Basis(Quaternion(Vector3.UP, (to - from).normalized())), (from + to) * 0.5)
	where.add_child(node)


func _settle(actor: Node3D, info: Dictionary, swap: Dictionary, frames: int) -> void:
	for k in frames:
		actor.apply(info)
		for label: Label3D in actor.find_children("*", "Label3D", true, false):
			label.visible = false
		_hold(actor, swap)
		await process_frame


## L'arme et le bouclier du jeu changent de maille à chaque geste : on remet les nôtres.
func _hold(actor: Node3D, swap: Dictionary) -> void:
	if swap.has("arme"):
		if _args.get("arme", "") == "bow":
			_bow(actor, swap)
		else:
			actor._weapon_node.mesh = swap.arme
			actor._weapon_node.material_override = null
	if swap.has("bouclier"):
		actor._shield.mesh = swap.bouclier
		actor._shield.material_override = null


## L'arc : le jeu refait le sien à chaque image pour tendre la corde. On cache le sien, on pose le
## nôtre à côté, avec sa corde (deuxième surface), et notre flèche s'il y en a une.
func _bow(actor: Node3D, swap: Dictionary) -> void:
	var hand: MeshInstance3D = actor._weapon_node
	hand.layers = 0
	hand.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	var drawn: Mesh = LootView.weapon_mesh("bow", actor.anim.string_pull())
	var string := ArrayMesh.new()
	string.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, drawn.surface_get_arrays(1))
	var thread := StandardMaterial3D.new()
	thread.albedo_color = Color(0.40, 0.35, 0.27)
	string.surface_set_material(0, thread)
	_child(hand, "Arc").mesh = swap.arme
	_child(hand, "Corde").mesh = string
	if swap.has("fleche"):
		actor._nock.mesh = swap.fleche


func _child(parent: Node3D, name: String) -> MeshInstance3D:
	var node: MeshInstance3D = parent.get_node_or_null(name)
	if node == null:
		node = MeshInstance3D.new()
		node.name = name
		parent.add_child(node)
	return node


## Nos pièces sur les os du jeu ; les siennes disparaissent.
func _mount(actor: Node3D, swap: Dictionary) -> void:
	var rig: Node3D = actor._rig
	for mesh: MeshInstance3D in rig.meshes:
		mesh.visible = false
	var places := {"torse": [rig.chest, Vector3.ZERO], "bassin": [rig.hips, Vector3.ZERO], "tete": [rig.neck, -Body.NECK], "cape": [rig.chest, Vector3.ZERO]}
	for i in 2:
		var side: String = ["g", "d"][i]
		places["bras_" + side] = [rig.arms[i], Vector3.ZERO]
		places["avant_bras_" + side] = [rig.elbows[i], Vector3.ZERO]
		places["cuisse_" + side] = [rig.legs[i], Vector3.ZERO]
		places["tibia_" + side] = [rig.knees[i], Vector3.ZERO]
		places["pied_" + side] = [rig.ankles[i], -Body.ANKLE]
	places["poing_d"] = [rig.wrists[1], Vector3.ZERO]
	places["poing_g"] = [rig.wrists[0], Vector3.ZERO]
	for name: String in places:
		var mesh: ArrayMesh = swap.get(name)
		if name == "poing_g" and swap.has("avant_bras_g"): # main gauche ouverte, comprise dans l'avant-bras
			continue
		if mesh == null and name.ends_with("_g") and swap.has(name.trim_suffix("_g") + "_d"):
			mesh = _mirror(swap[name.trim_suffix("_g") + "_d"])
		if mesh == null:
			continue
		var node := MeshInstance3D.new()
		node.mesh = mesh
		node.position = places[name][1]
		places[name][0].add_child(node)
		_softly(node, name, rig)
	for text: String in String(_args.get("lampe", "")).split(";", false):
		var v := text.split_floats(",")
		var lamp := OmniLight3D.new()
		lamp.position = Vector3(v[0], v[1], v[2])
		lamp.omni_range = v[3]
		lamp.light_energy = v[4]
		lamp.light_color = Color(v[5], v[6], v[7])
		lamp.shadow_enabled = false
		rig.chest.add_child(lamp)


## Une maille de bras ou de jambe plie avec l'os d'avant et l'os d'après.
func _softly(node: MeshInstance3D, name: String, rig: Node3D) -> void:
	var i := 0 if name.ends_with("_g") else 1
	match name.left(-2):
		"bras": _soft.append([node, rig.arms[i], true, rig.elbows[i]])
		"avant_bras": _soft.append([node, rig.elbows[i], true, null])
		"cuisse": _soft.append([node, rig.legs[i], false, rig.knees[i]])
		"tibia": _soft.append([node, rig.knees[i], true, null])


## Toutes les pièces d'un dossier : nom -> maille prête (zones dans la couleur des sommets).
func _pieces(folder: String) -> Dictionary:
	var out := {}
	var joints := SoftJoints.HUMAN.duplicate()
	if FileAccess.file_exists(folder.path_join("corps.json")): # son aisselle, quand les bras sont cousus
		joints.merge(_joints_of(folder.path_join("corps.json")), true)
	for name: String in ["corps", "arme", "bouclier"]:
		var path := folder.path_join(name + ".glb")
		if not FileAccess.file_exists(path):
			continue
		var image := Image.load_from_file(folder.path_join(name + ".png"))
		image.generate_mipmaps()
		var material := ShaderMaterial.new()
		material.shader = BodyShader
		material.set_shader_parameter("skin", ImageTexture.create_from_image(image))
		var doc := GLTFDocument.new()
		var state := GLTFState.new()
		doc.append_from_file(path, state)
		var scene := doc.generate_scene(state)
		for node: MeshInstance3D in scene.find_children("*", "MeshInstance3D", true, false):
			var mesh := ArrayMesh.new()
			for k in node.mesh.get_surface_count():
				var arrays: Array = node.mesh.surface_get_arrays(k)
				var zone := _zone(node.mesh.surface_get_material(k))
				var colors := PackedColorArray()
				colors.resize(arrays[Mesh.ARRAY_VERTEX].size())
				colors.fill(Color(zone / 8.0, 0, 0))
				if not _args.has("raide"):
					var parts := SoftJoints.weights(arrays, node.name, node.mesh.surface_get_material(k).resource_name, joints)
					for i in parts.size():
						colors[i] = SoftJoints.painted(colors[i], parts[i])
				arrays[Mesh.ARRAY_COLOR] = colors
				arrays[Mesh.ARRAY_TANGENT] = null
				mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays)
				mesh.surface_set_material(k, material)
			out[String(node.name)] = mesh
		scene.free()
	return out


## L'aisselle écrite par couture.py, vue de l'épaule.
func _joints_of(path: String) -> Dictionary:
	var at: Array = JSON.parse_string(FileAccess.get_file_as_string(path)).get("aisselle", [])
	return {} if at.is_empty() else {"armpit": Vector2(at[0], at[1])}


func _zone(material: Material) -> int:
	for key: String in ZONES:
		if material.resource_name.begins_with(key):
			return ZONES[key]
	return 0


## La même pièce pour l'autre côté.
func _mirror(mesh: ArrayMesh) -> ArrayMesh:
	var out := ArrayMesh.new()
	for k in mesh.get_surface_count():
		var arrays := mesh.surface_get_arrays(k)
		var at: PackedVector3Array = arrays[Mesh.ARRAY_VERTEX]
		var normals: PackedVector3Array = arrays[Mesh.ARRAY_NORMAL]
		for i in at.size():
			at[i].x = -at[i].x
			normals[i].x = -normals[i].x
		arrays[Mesh.ARRAY_VERTEX] = at
		arrays[Mesh.ARRAY_NORMAL] = normals
		var index: PackedInt32Array = arrays[Mesh.ARRAY_INDEX]
		for t in range(0, index.size(), 3):
			var keep := index[t]
			index[t] = index[t + 1]
			index[t + 1] = keep
		arrays[Mesh.ARRAY_INDEX] = index
		out.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays)
		out.surface_set_material(k, mesh.surface_get_material(k))
	return out


func _box(actor: Node3D, whole := false) -> AABB:
	var box := AABB()
	var first := true
	for part: MeshInstance3D in actor.find_children("*", "MeshInstance3D", true, false):
		if part.mesh == null or not part.is_visible_in_tree() or part.visibility_range_begin > 0.0:
			continue
		if not whole and (part == actor._weapon_node or part == actor.get("_shield")):  # le cadre suit le corps, pas la lame
			continue
		var mine := part.global_transform * part.get_aabb()
		box = mine if first else box.merge(mine)
		first = false
	return box
