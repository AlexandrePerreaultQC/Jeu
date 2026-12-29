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
## Une armure sur un corps proposé : "personne": chemin sans extension d'un modèle de la bibliothèque des habitants (corps.py),
##   monté sur les os du jeu avec ses plis ; "porte": "tout" met chaque pièce de l'armure à sa place (SLOTS) ; "sans": [clés] à
##   laisser de côté ; "arme", "ecu": [glb, png, pièce] ce qu'il tient ; "fond": "ardoise" : ni ciel ni sol. Les pièces des membres sont celles de droite : la gauche est leur miroir.
##   "teinte": {"tenue", "chaperon", "peau", "cheveux": clés de cosmetics.gd, "motif": clé de PATTERNS} : les couleurs du joueur, sur les matières
##   que la fiche du modèle (.json, « zones » : début du nom de la matière -> zone de body.gdshader) dit teintées ;
##   "tete": chemin sans extension d'une tête proposée, à la place de la sienne ; "cache": [pièces du modèle à ne pas montrer]
## Posé au sol comme dans le jeu, avec son halo : "sol": la sorte de butin (loot_view.gd), "objet", "quantite" ; avec "glb", notre pièce
##   prend la place de la sienne ; "cap": degrés.
## Plusieurs pièces d'un même .glb posées côte à côte : "pieces": [[nom, [x, y, z], [tangage, lacet, roulis]], …].
## Sans "glb" : l'objet tel qu'il est dans le jeu ("jeu": clé de rules.gd, ou "decor": pièce, "image": sa peinture, ou "meuble": un meuble de
##   home_mesh.gd, "boite": [large, haut, profond]).

const Body := preload("res://src/view/body_parts.gd")
const LootView := preload("res://src/view/loot_view.gd")
const BodyShader := preload("res://shaders/body.gdshader")
const Glow := preload("res://src/view/breed_looks.gd")
const Fighter := preload("res://src/view/fighter_view.gd")
const SoftJoints := preload("res://src/view/soft_joints.gd")
const Cosmetics := preload("res://src/game/cosmetics.gd")
const HomeMesh := preload("res://src/world/home_mesh.gd")
const MeshBuilder := preload("res://src/world/mesh_builder.gd")
const BuiltShader := preload("res://shaders/built.gdshader")
const Decor := preload("res://src/view/decor.gd")
const Surface := preload("res://src/view/surface_settings.gd")
const FOV := 18.0
## Où va chaque pièce d'une armure proposée : clé de BodyRig.gear, ou « shoulder » (haut du bras) et « thigh » (cuisse) -> nom de la pièce.
const SLOTS := {"torso": "torse", "waist": "taille", "head": "casque", "arm": "canon", "shin": "jambiere", "boot": "botte", "foot": "pied",
		"shoulder": "epaule", "thigh": "cuisse", "back": "dos", "cape": "pelerine", "bag": "sac", "hood": "capuchon"}
const CHEST := ["torse", "pelerine"] ## les pièces où le jeu dessine le motif de la tenue
const HAIR := ["cheveux", "barbe", "meches"] ## ce qu'une tête proposée porte ; les mèches : ce qui dépasse d'un capuchon
const OVER := ["capuchon", "pelerine", "sac"] ## ce qu'il porte par-dessus : avec la tête, puis avec le buste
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
var _left := {}           ## maille d'un membre droit -> son miroir
var _actors := {}         ## « qui:armure:arme:bouclier… » -> [acteur, fiche]
var _count := 0           ## personnes proposées déjà montées


## Une personne proposée, sur les os du jeu à la place du voyageur.
## Ce qui rentre sous une armure : pièce -> [de combien (m), hauteurs où cela commence, est plein, faiblit, finit].
const THIN := {"torse": [0.013, 0.50, 0.55, 1.50, 1.53], "bas": [0.012, 0.60, 0.72, 2.0, 2.1], "bras": [0.010, -0.17, -0.06, 2.0, 2.1]}


class Porteur extends "res://src/view/fighter_view.gd":
	var model := ""

	func _kit() -> Dictionary:
		return BodyRig.whole(model)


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
		if shot.has("sol"):
			await _on_ground(shot, night)
		elif shot.has("main") or shot.has("bouclier") or shot.has("personne"):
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


func _on_ground(shot: Dictionary, night: bool) -> void:
	_vp.transparent_bg = false
	_env.background_mode = Environment.BG_COLOR
	_env.background_color = SCENE.night if night else SCENE.day
	_grass.albedo_color = SCENE.dark if night else SCENE.grass
	_ground.visible = true
	_sun.rotation_degrees = Vector3(-42, 215, 0)
	for other: String in _actors:
		_actors[other][0].visible = false
	var loot: Node3D = LootView.new()
	_vp.add_child(loot)
	loot.setup({"kind": shot.sol, "item": shot.get("objet", ""), "amount": int(shot.get("quantite", 1)), "id": 0})
	loot.set_process(false)
	loot._model.rotation.y = deg_to_rad(float(shot.get("cap", 25)))
	if shot.has("glb"):
		for old in loot._model.get_children():
			old.free()
		var node := MeshInstance3D.new()
		node.mesh = _mesh(shot)
		loot._model.add_child(node)
	var look: Array = shot.get("look", [0, 0.60, 0])
	var target := Vector3(look[0], look[1], look[2])
	var dist := float(shot.get("half", 0.66)) / tan(deg_to_rad(FOV) / 2.0)
	_cam.fov = FOV
	_cam.look_at_from_position(target + Vector3(0, dist * float(shot.get("plongee", 0.22)), -dist), target)
	await _snap(shot.out)
	loot.queue_free()


func _in_hand(shot: Dictionary, night: bool) -> void:
	var alone := shot.has("fond") # sur l'ardoise de la planche : sans ciel ni sol
	_vp.transparent_bg = alone
	_env.background_mode = Environment.BG_CLEAR_COLOR if alone else Environment.BG_COLOR
	_env.background_color = SCENE.night if night else SCENE.day
	_grass.albedo_color = SCENE.dark if night else SCENE.grass
	_ground.visible = not alone
	_sun.rotation_degrees = Vector3(-42, 215, 0)
	var person: String = shot.get("personne", "")
	var weapon: String = shot.get("main", "sword" if person == "" else "fists")
	var shield := int(shot.get("bouclier", 0))
	var who := int(shot.get("qui", 3))
	var armor := int(shot.get("armure", 1 if person == "" else 0))
	var key := "%d:%d:%s:%d:%s:%s:%s:%s" % [who, armor, weapon, shield, person, JSON.stringify(shot.get("teinte", {})), shot.get("tete", ""), shot.get("cache", [])]
	for other: String in _actors:
		_actors[other][0].visible = other == key
	if not _actors.has(key):
		var made: Node3D = Fighter.new() if person == "" else _person(person, shot)
		_vp.add_child(made)
		var card := {"id": who, "kind": "", "pos": Vector3.ZERO, "heading": 0.0, "speed": 0.0, "health": 1.0,
				"armor": armor, "shield": shield, "weapon": weapon}
		made.setup(card)
		_actors[key] = [made, card]
	var actor: Node3D = _actors[key][0]
	var info: Dictionary = _actors[key][1]
	var mesh: Mesh = null
	if person != "":
		mesh = _held(shot, "arme")
	elif shot.has("glb") and not shot.has("porte"):
		mesh = _mesh(shot)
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
		if shot.has("ecu"):
			actor._shield.mesh = _held(shot, "ecu")
			actor._shield.material_override = null
		if shot.has("tete"):
			_behead(actor, shot)
		if shot.has("porte"):
			_wear(actor, shot)
		await process_frame


## Ce que tient une personne proposée : [glb, png, pièce].
func _held(shot: Dictionary, key: String) -> Mesh:
	if not shot.has(key):
		return null
	var pieces := _pieces({"glb": shot[key][0], "png": shot[key][1]})
	return pieces[shot[key][2]] if shot[key].size() > 2 else pieces.values()[0]


## Habille le joueur des pièces demandées ("" : rien) ; une clé absente garde ce que le jeu y met.
func _wear(actor: Node3D, shot: Dictionary) -> void:
	var pieces: Dictionary = _pieces(shot)
	var worn: Dictionary = {}
	if shot.porte is String:
		for slot: String in SLOTS:
			if pieces.has(SLOTS[slot]) and not slot in shot.get("sans", []):
				worn[slot] = SLOTS[slot]
	else:
		worn = shot.porte
	var rig: Node3D = actor._rig
	for slot: String in SLOTS:
		var mesh: Mesh = pieces.get(worn.get(slot, ""))
		match slot:
			"back", "cape", "bag":
				_child(rig.torso, slot).mesh = mesh
			"hood":
				_child(rig.head, slot).mesh = mesh
			"shoulder", "thigh":
				for i in 2:
					_child((rig.arms if slot == "shoulder" else rig.legs)[i], slot).mesh = mesh if i == 1 else _mirror(mesh)
			_:
				if worn.has(slot) or shot.has("personne"):
					for i: int in rig.gear[slot].size():
						var node: MeshInstance3D = rig.gear[slot][i]
						node.mesh = mesh if i == 1 or rig.gear[slot].size() == 1 else _mirror(mesh)
						node.material_override = null
	if shot.has("corps"):
		rig.torso.mesh = Body.piece(shot.corps)
	if shot.has("personne"):
		_child(rig.head, "Cheveux").visible = not worn.has("head") and not worn.has("hood")
		_child(rig.head, "Meches").visible = worn.has("hood") and not worn.has("head")


## Le membre gauche : la pièce de droite vue dans le miroir.
func _mirror(mesh: Mesh) -> Mesh:
	if mesh == null:
		return null
	if not _left.has(mesh):
		var out := ArrayMesh.new()
		for k in mesh.get_surface_count():
			var arrays := mesh.surface_get_arrays(k)
			for i: int in arrays[Mesh.ARRAY_VERTEX].size():
				arrays[Mesh.ARRAY_VERTEX][i].x *= -1.0
				arrays[Mesh.ARRAY_NORMAL][i].x *= -1.0
			for i in range(0, arrays[Mesh.ARRAY_INDEX].size(), 3):
				var first: int = arrays[Mesh.ARRAY_INDEX][i]
				arrays[Mesh.ARRAY_INDEX][i] = arrays[Mesh.ARRAY_INDEX][i + 1]
				arrays[Mesh.ARRAY_INDEX][i + 1] = first
			out.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays)
			out.surface_set_material(k, mesh.surface_get_material(k))
		_left[mesh] = out
	return _left[mesh]


## Monte un modèle de la bibliothèque des habitants : ses pièces entrent dans la réserve du jeu (body_parts.gd) sous un
## nom à elles, avec les plis de ses articulations.
func _person(path: String, shot: Dictionary) -> Node3D:
	_count += 1
	var model := "essai%d" % _count
	var pieces := _load(path + ".glb", path + ".png", _joints(path), shot.get("teinte", {}))
	for name: String in pieces:
		if shot.has("porte") and not shot.has("teinte"):
			pieces[name] = _thin(pieces[name], name)
	for name: String in shot.get("cache", []):
		pieces.erase(name)
	for name: String in pieces:
		Body._cache[model + "_" + ("bassin" if name == "bas" else name)] = pieces[name]
	var paint: Material = pieces.torse.surface_get_material(0)
	Body._cache["%s/%s/%s" % [Body.BASE.values().map(func(c: Color) -> String: return c.to_html(false)), "uni", model]] = paint
	var made := Porteur.new()
	made.model = model
	_dress_hair.call_deferred(made, pieces)
	return made


func _joints(path: String) -> Dictionary:
	var joints := SoftJoints.HUMAN.duplicate()
	var pit: Variant = _card(path).get("aisselle")
	if pit != null:
		joints["armpit"] = Vector2(pit[0], pit[1])
	return joints


## La fiche d'un modèle : le .json à côté de son .glb.
func _card(path: String) -> Dictionary:
	return JSON.parse_string(FileAccess.get_file_as_string(path + ".json")) if FileAccess.file_exists(path + ".json") else {}


## Une tête proposée, avec sa coiffure et sa barbe, à la place de celle du corps.
func _behead(actor: Node3D, shot: Dictionary) -> void:
	var key := "%s:%s" % [shot.tete, shot.get("teinte", {})]
	if not _known.has(key):
		_known[key] = _load(shot.tete + ".glb", shot.tete + ".png", _joints(shot.tete), shot.get("teinte", {}))
	actor._rig.head.mesh = _known[key].tete
	actor._rig.head.material_override = null
	_dress_hair(actor, _known[key])


## Sous une armure, l'étoffe du corps rentre de quelques millimètres : ses plis ne la percent plus quand il bouge.
func _thin(mesh: ArrayMesh, name: String) -> ArrayMesh:
	var way := name.get_slice("_", 0)
	if not way in THIN:
		return mesh
	var band: Array = THIN[way]
	var out := ArrayMesh.new()
	for k in mesh.get_surface_count():
		var arrays := mesh.surface_get_arrays(k)
		var spots: PackedVector3Array = arrays[Mesh.ARRAY_VERTEX]
		var normals: PackedVector3Array = arrays[Mesh.ARRAY_NORMAL]
		for i in spots.size():
			var here := smoothstep(band[1], band[2], spots[i].y) * (1.0 - smoothstep(band[3], band[4], spots[i].y))
			spots[i] -= normals[i] * band[0] * here
			if way == "torse": # le col de la tunique descend sous celui de l'armure
				spots[i].y -= 0.020 * smoothstep(1.42, 1.46, spots[i].y)
		arrays[Mesh.ARRAY_VERTEX] = spots
		out.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays)
		out.surface_set_material(k, mesh.surface_get_material(k))
	return out


func _dress_hair(actor: Node3D, pieces: Dictionary) -> void:
	for name: String in HAIR:
		_child(actor._rig.head, name.capitalize()).mesh = pieces.get(name)
	for name: String in OVER: # le bonnet, la pèlerine et le sac d'un joueur proposé
		if pieces.has(name):
			_child(actor._rig.head if name == "capuchon" else actor._rig.torso, name.capitalize()).mesh = pieces[name]
	var hooded: bool = actor._rig.head.has_node("Capuchon")
	_child(actor._rig.head, "Cheveux").visible = not hooded
	_child(actor._rig.head, "Meches").visible = hooded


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
	if shot.has("meuble"):
		return _home_piece(shot.meuble, Vector3(shot.boite[0], shot.boite[1], shot.boite[2]))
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


## Un meuble des maisons d'aujourd'hui, sa face vers -z ; un coffre avec son couvercle fermé.
func _home_piece(kind: String, size: Vector3) -> Mesh:
	var walls := ShaderMaterial.new()
	walls.shader = BuiltShader
	Decor.dress(walls, Surface.BUILT)
	Decor.dress(walls, Decor.WALLS)
	var box := AABB(Vector3(-size.x, 0, -size.z) * Vector3(0.5, 0, 0.5), size)
	var item := {"kind": kind, "box": box, "front": Vector3(0, 0, -1)}
	var mb := MeshBuilder.new()
	var glow := MeshBuilder.new()
	HomeMesh._furniture(mb, glow, Transform3D.IDENTITY, item, {"hearth_side": 1}, 0.3)
	mb.append(glow)
	var out := mb.mesh(walls)
	if kind == "chest":
		var hinge: Transform3D = HomeMesh.lid_hinge(item)
		var lid: ArrayMesh = HomeMesh.chest_lid(box, walls)
		for k in lid.get_surface_count():
			var arrays := lid.surface_get_arrays(k)
			for i in arrays[Mesh.ARRAY_VERTEX].size():
				arrays[Mesh.ARRAY_VERTEX][i] = hinge * arrays[Mesh.ARRAY_VERTEX][i]
				arrays[Mesh.ARRAY_NORMAL][i] = hinge.basis * arrays[Mesh.ARRAY_NORMAL][i]
			out.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays)
			out.surface_set_material(out.get_surface_count() - 1, walls)
	return out


func _pieces(shot: Dictionary) -> Dictionary:
	var key := "%s:%s" % [shot.glb, shot.get("teinte", {})]
	if not _known.has(key):
		_known[key] = _load(shot.glb, shot.png, {}, shot.get("teinte", {}))
	return _known[key]


## Les couleurs du joueur, dans l'ordre de body.gdshader (comme Body._painted).
func _tints(worn: Dictionary) -> PackedVector3Array:
	var all := Body.BASE.duplicate()
	if worn.has("tenue"):
		all.merge(Body.outfit_colors(Cosmetics.OUTFITS[worn.tenue]), true)
	for one: Array in [["chaperon", "hood", Cosmetics.HOODS], ["peau", "skin", Cosmetics.SKINS], ["cheveux", "hair", Cosmetics.HAIR_COLORS]]:
		if worn.has(one[0]):
			all[one[1]] = one[2][worn[one[0]]].get("color", all[one[1]])
	var out := PackedVector3Array()
	for tint in Body.TINTS:
		var c: Color = all.get(tint, Color.WHITE)
		out.append(Vector3(c.r, c.g, c.b))
	return out


## Les pièces du .glb, chaque sommet marqué de la zone de sa matière comme dans le jeu.
func _load(path: String, picture: String, joints := {}, worn := {}) -> Dictionary:
	var zones := ZONES.duplicate()
	zones.merge(_card(path.get_basename()).get("zones", {}), true)
	var image := Image.load_from_file(picture)
	image.generate_mipmaps()
	var paint := ShaderMaterial.new()
	paint.shader = BodyShader
	paint.set_shader_parameter("skin", ImageTexture.create_from_image(image))
	paint.set_shader_parameter("tints", _tints(worn))
	var pattern: String = worn.get("motif", Cosmetics.OUTFITS[worn.tenue].pattern if worn.has("tenue") else "uni")
	paint.set_shader_parameter("patterned", pattern != "uni")
	if pattern != "uni":
		paint.set_shader_parameter("motif", Body._motif(pattern))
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
			for start: String in zones:
				if node.mesh.surface_get_material(s).resource_name.begins_with(start):
					zone = float(zones[start]) / 8.0
			var colors := PackedColorArray()
			colors.resize(arrays[Mesh.ARRAY_VERTEX].size())
			colors.fill(Color(zone, 1.0 if String(node.name) in CHEST else 0.0, 0))
			if not joints.is_empty():
				var parts := SoftJoints.weights(arrays, "torse" if String(node.name) in CHEST else String(node.name), node.mesh.surface_get_material(s).resource_name, joints)
				for i in parts.size():
					colors[i] = SoftJoints.painted(colors[i], parts[i])
			arrays[Mesh.ARRAY_COLOR] = colors
			arrays[Mesh.ARRAY_TANGENT] = null
			mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays)
			mesh.surface_set_material(s, paint)
		out[String(node.name)] = mesh
	scene.free()
	return out
