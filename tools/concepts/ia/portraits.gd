extends SceneTree
## Photos d'un personnage, dans le moteur du jeu, cadrées sur sa taille : face, dos, côté et
## gros plan de la tête. Se lance avec le dépôt du jeu en --path (render.sh le fait).
## Arguments : --type=boss|animal|cave|resident|fighter|goblin|dragon --kind=troll --out=/chemin/prefixe
## Facultatifs : --tete=x,y,z (centre du gros plan, mètres, repère du personnage, devant = -z)
## et --rayon=0.5 (demi-hauteur du gros plan).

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
	quit()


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
