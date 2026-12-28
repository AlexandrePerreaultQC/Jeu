extends SceneTree
## Photos d'un habitant proposé, sans rien changer au jeu : ses pièces (glb et png de peinture.py)
## sont montées sur les vrais os du jeu (body_rig.gd), avec la vraie matière (body.gdshader), dans
## la pose écrite par habitant.py (json). Même lumière et même cadrage que portraits.gd.
## Arguments : --modele=/chemin/sans/extension --out=/chemin/prefixe
## Facultatifs : --vues=face,pres,dos,cote --fin=1 (double finesse) --pas=0.0 (pas de marche)
## --gros=nom:x,y,z,rayon,angle;... (gros plans en plus, point visé dans le repère du modèle)
## --allure=1.6:6 (vrais pas du jeu, à cette vitesse en m/s : autant d'images par tour de jambes, numérotées)

const BodyRig := preload("res://src/view/body_rig.gd")
const BodyPose := preload("res://src/view/body_pose.gd")
const BodyMotion := preload("res://src/view/body_motion.gd")
const Body := preload("res://src/view/body_parts.gd")
const SoftJoints := preload("res://src/view/soft_joints.gd")
const SIZE := Vector2i(900, 1000)
const FOV := 26.0
const VIEWS := {"face": -0.45, "pres": -0.35, "dos": PI - 0.5, "cote": PI / 2 - 0.15}
const LIMBS: Array[String] = ["bras_g", "bras_d", "avant_bras_g", "avant_bras_d", "poing", "poing_g",
		"cuisse_g", "cuisse_d", "tibia_g", "tibia_d", "pied_g", "pied_d"]


var _joints := SoftJoints.HUMAN.duplicate()


func _initialize() -> void:
	_run()


func _run() -> void:
	var args := {}
	for arg in OS.get_cmdline_user_args():
		if arg.begins_with("--"):
			args[arg.get_slice("=", 0).substr(2)] = arg.get_slice("=", 1)
	var info: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(args.modele + ".json"))
	var vp := _studio(int(args.get("fin", "1")))
	var cam: Camera3D = vp.get_node("cam")
	var actor := Node3D.new()
	vp.add_child(actor)
	if info.get("aisselle") != null: # le creux de ses manches, propre à chaque modèle
		_joints["armpit"] = Vector2(info.aisselle[0], info.aisselle[1])
	var rig := _mount(args.modele, actor)
	var pose := _pose(info.get("pose", {}))
	if args.has("pas"):
		_stride(pose, float(args.pas))
	rig.pose(pose)
	if args.has("allure"):
		for step: int in int(args.allure.get_slice(":", 1)):
			rig.pose(_walk(float(args.allure.get_slice(":", 0)), step / float(args.allure.get_slice(":", 1))))
			await _photos(args, info, vp, cam, actor, rig, "_%d" % step)
	else:
		await _photos(args, info, vp, cam, actor, rig, "")
	quit()


func _photos(args: Dictionary, info: Dictionary, vp: SubViewport, cam: Camera3D, actor: Node3D, rig: BodyRig, mark: String) -> void:
	var closeups := {}
	for entry: String in args.get("gros", "").split(";", false):
		closeups[entry.get_slice(":", 0)] = entry.get_slice(":", 1).split_floats(",")
	for view: String in Array(args.get("vues", "face,pres,dos,cote").split(",", false)) + closeups.keys():
		var heading: float = closeups[view][4] if closeups.has(view) else VIEWS[view] + float(info.get("tour", 0.0))
		actor.rotation.y = heading
		await process_frame
		var box := _box(actor)
		var half := Vector2(maxf(box.size.x, box.size.z * 0.6), box.size.y) / 2.0
		var tan_v := tan(deg_to_rad(FOV) / 2.0)
		var dist := maxf(half.y / tan_v, half.x / (tan_v * SIZE.x / SIZE.y)) * 1.10 + box.size.z / 2.0
		var target := box.get_center()
		if view == "pres":
			var p: Array = info.get("tete", [0.0, 1.62, 0.0])
			target = Basis(Vector3.UP, heading) * (rig.chest.transform * Vector3(p[0], p[1], p[2]))
			dist = float(info.get("rayon", 0.24)) / tan_v
		if closeups.has(view):
			var c: PackedFloat64Array = closeups[view]
			target = Basis(Vector3.UP, heading) * Vector3(c[0], c[1], c[2])
			dist = c[3] / tan_v
		cam.look_at_from_position(target + Vector3(0, dist * 0.13, -dist), target)
		for k in 3:
			await process_frame
		await RenderingServer.frame_post_draw
		var image := vp.get_texture().get_image()
		image.save_png("%s_%s%s.png" % [args.out, view, mark])
		print("image ", view, mark, " boîte ", box.size)


func _studio(fine: int) -> SubViewport:
	var vp := SubViewport.new()
	vp.size = SIZE * fine
	vp.msaa_3d = Viewport.MSAA_4X
	vp.render_target_update_mode = SubViewport.UPDATE_ALWAYS
	root.add_child(vp)
	var sun := DirectionalLight3D.new()
	sun.rotation_degrees = Vector3(-42, 215, 0)
	sun.light_energy = 0.9
	sun.shadow_enabled = true
	sun.directional_shadow_max_distance = 12.0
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
	cam.name = "cam"
	cam.fov = FOV
	cam.near = 0.1
	vp.add_child(cam)
	cam.current = true
	return vp


## Monte les pièces du modèle sur les os du jeu.
func _mount(path: String, actor: Node3D) -> BodyRig:
	var doc := GLTFDocument.new()
	var state := GLTFState.new()
	doc.append_from_file(path + ".glb", state)
	var scene := doc.generate_scene(state)
	var pieces := {}
	for node: Node in scene.find_children("*", "", true, false):
		if node is MeshInstance3D:
			pieces[String(node.name)] = _colored(node.mesh, node.name)
		elif node is ImporterMeshInstance3D:
			pieces[String(node.name)] = _colored(node.mesh.get_mesh(), node.name)
	scene.free()
	var image := Image.load_from_file(path + ".png")
	image.generate_mipmaps()
	var material := ShaderMaterial.new()
	material.shader = Body.BodyShader
	material.set_shader_parameter("skin", ImageTexture.create_from_image(image))
	for limb in LIMBS:
		Body._cache["hab_" + limb] = pieces.get(limb)
	for part: String in ["torse", "tete"]:
		Body._cache["hab_" + part] = pieces.get(part)
	Body._cache["hab_bassin"] = pieces.get("bas")
	var rig := BodyRig.new()
	actor.add_child(rig)
	rig.build(BodyRig.whole("hab"))
	for hand: String in ["objet", "objet_g"]: # ce qu'il tient : poignée à l'origine, pointe vers -Z
		if pieces.has(hand):
			var held := MeshInstance3D.new()
			held.mesh = pieces[hand]
			(rig.hand if hand == "objet" else rig.wrists[0]).add_child(held)
			rig.meshes.append(held)
	for node in rig.meshes:
		node.material_override = material
	return rig


## La zone de chaque matière (métal, lueur) et les plis des articulations (soft_joints.gd) dans la
## couleur des sommets, comme graver.gd.
func _colored(mesh: ArrayMesh, piece: String) -> ArrayMesh:
	var out := ArrayMesh.new()
	for k in mesh.get_surface_count():
		var arrays := mesh.surface_get_arrays(k)
		var name := mesh.surface_get_material(k).resource_name if mesh.surface_get_material(k) else ""
		var zone := 7.0 if name.begins_with("metal") else 8.0 if name.begins_with("lueur") else 0.0
		var colors := PackedColorArray()
		colors.resize(arrays[Mesh.ARRAY_VERTEX].size())
		colors.fill(Color(zone / 8.0, 0, 0))
		var parts := SoftJoints.weights(arrays, piece, name, _joints)
		for i in parts.size():
			colors[i] = SoftJoints.painted(colors[i], parts[i])
		arrays[Mesh.ARRAY_COLOR] = colors
		out.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays)
	return out


func _vec(a: Array) -> Vector3:
	return Vector3(a[0], a[1], a[2])


func _pose(p: Dictionary) -> BodyPose:
	var pose := BodyPose.new()
	for key: String in ["hips_at", "hips", "chest", "head"]:
		if p.has(key):
			pose.set(key, _vec(p[key]))
	for i in 2:
		pose.hands[i] = _vec(p.mains[i])
		pose.poles[i] = _vec(p.coudes[i])
		pose.feet[i] = _vec(p.pieds[i])
		pose.foot_turn[i] = _vec(p.pointes[i])
	var way := _vec(p.arme).normalized()
	var up := _vec(p.get("arme_haut", [0, 1, 0]))
	pose.weapon = Basis.looking_at(way, up)
	pose.fist_axis = _vec(p.poing).normalized() if p.has("poing") else way
	pose.slide = p.get("glisse", 0.0)
	pose.grip = p.get("prise", 0.0)
	pose.grip_k = p.get("prise_k", 0.0)
	return pose


## Un vrai pas du jeu : à cette vitesse (m/s), à cette part du tour de jambes.
func _walk(speed: float, part: float) -> BodyPose:
	var motion := BodyMotion.new()
	motion.start(0.0)
	var now := {"velocity": Vector3(0, 0, -speed)}
	for k in 60:
		motion.advance(1.0 / 30.0, now)
	while absf(wrapf(motion.phase - part, -0.5, 0.5)) > 0.004:
		motion.advance(0.002, now)
	var pose := BodyPose.new()
	motion.fill(pose)
	return pose


## Un pas de marche figé, pour vérifier que rien ne se déchire quand il bouge.
func _stride(pose: BodyPose, k: float) -> void:
	pose.feet[0] += Vector3(0, 0.0, -0.30 * k)
	pose.feet[1] += Vector3(0, 0.10 * absf(k), 0.32 * k)
	pose.foot_turn[1].x = -0.7 * absf(k)
	pose.hands[0] += Vector3(0, 0.08, 0.22 * k)
	pose.hands[1] += Vector3(0, 0.10, -0.24 * k)


func _box(actor: Node3D) -> AABB:
	var box := AABB()
	var first := true
	for part: MeshInstance3D in actor.find_children("*", "MeshInstance3D", true, false):
		if part.mesh == null or not part.is_visible_in_tree():
			continue
		var mine := part.global_transform * part.get_aabb()
		box = mine if first else box.merge(mine)
		first = false
	return box
