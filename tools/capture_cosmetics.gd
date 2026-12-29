extends SceneTree
## Images de la personnalisation : l'écran de choix, puis les tenues en rang (sans armure,
## avec armures, allié et couronne, habitants, cavaliers), de près et de loin.
## xvfb-run -a -s "-screen 0 1280x720x24" godot --audio-driver Dummy --rendering-driver opengl3 \
##     --resolution 1280x720 --path . -s tools/capture_cosmetics.gd -- --out=captures

const Cosmetics := preload("res://src/game/cosmetics.gd")

var _out := "captures"


func _initialize() -> void:
	_run()


func _shot(name: String, frames: int) -> void:
	for i in frames:
		await process_frame
	await RenderingServer.frame_post_draw
	root.get_texture().get_image().save_png("%s/%s.png" % [_out, name])


func _run() -> void:
	for arg in OS.get_cmdline_user_args():
		if arg.begins_with("--out="):
			_out = arg.get_slice("=", 1)
	DirAccess.make_dir_recursive_absolute(_out)
	var main: Node = load("res://src/main.tscn").instantiate()
	main.ask_mode = true
	root.add_child(main)
	await process_frame
	await _shot("perso_depart", 10)
	main._show_wardrobe()
	for slot: String in ["outfit", "crest", "horse", "garb", "face", "bag"]:
		main._wardrobe.cycle(slot, 1)
	await _shot("perso_choix", 30)
	await _shot("perso_choix_tourne", 90)
	main.free()

	var fighter: GDScript = load("res://src/view/fighter_view.gd")
	var resident: GDScript = load("res://src/view/resident_view.gd")
	var animal: GDScript = load("res://src/view/animal_view.gd")
	var world := Node3D.new()
	root.add_child(world)
	var env := Environment.new()
	env.background_mode = Environment.BG_COLOR
	env.background_color = Color(0.55, 0.72, 0.9)
	env.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	env.ambient_light_color = Color(0.6, 0.65, 0.75)
	var sky := WorldEnvironment.new()
	sky.environment = env
	world.add_child(sky)
	var sun := DirectionalLight3D.new()
	sun.rotation_degrees = Vector3(-45, 25, 0)
	world.add_child(sun)
	var ground := MeshInstance3D.new()
	var plane := PlaneMesh.new()
	plane.size = Vector2(400, 400)
	var grass := StandardMaterial3D.new()
	grass.albedo_color = Color(0.36, 0.55, 0.24)
	plane.material = grass
	ground.mesh = plane
	world.add_child(ground)
	var camera := Camera3D.new()
	world.add_child(camera)
	camera.make_current()

	var views := Node3D.new()
	world.add_child(views)
	var outfits: Array = Cosmetics.OUTFITS.keys()
	var crests: Array = Cosmetics.CRESTS.keys()
	var row := func(z: float, heading: float, armor: Callable) -> void:
		for i in outfits.size():
			var view: Node3D = fighter.new()
			views.add_child(view)
			view.setup({"id": i + 1, "pos": Vector3((i - 4) * 1.25, 0, z), "heading": heading,
					"weapon": "sword", "armor": armor.call(i), "shield": 1 if i % 3 == 0 else 0,
					"look": "%s/%s/naturelle" % [outfits[i], crests[(i + 1) % crests.size()]]})
	row.call(0.0, PI, func(_i: int) -> int: return 0)
	row.call(-3.0, PI, func(i: int) -> int: return 1 + i % 3)
	camera.position = Vector3(0, 3.0, 9.0)
	camera.rotation.x = -0.22
	camera.fov = 55
	await _shot("perso_tenues_face", 10)
	camera.position = Vector3(0, 3.0, -12.0)
	camera.rotation = Vector3(-0.2, PI, 0)
	await _shot("perso_tenues_dos", 5)

	for child in views.get_children():
		child.free()
	var kinds := ["pauper", "farmer", "militia", "merchant", "rich_merchant", "soldier", "castle_guard"]
	var catalog: GDScript = load("res://src/creatures/creature_catalog.gd")
	kinds = catalog.KINDS.keys().filter(func(k: String) -> bool: return catalog.is_resident(k))
	for i in kinds.size():
		var view: Node3D = resident.new()
		views.add_child(view)
		view.setup({"id": 100 + i, "kind": kinds[i], "pos": Vector3((i - 4) * 1.25, 0, -3), "heading": PI,
				"speed": 0.0, "weapon": "fists", "armor": 0, "shield": 0})
	for i in 7:
		var view: Node3D = fighter.new()
		views.add_child(view)
		view.setup({"id": i + 1, "pos": Vector3((i - 3) * 1.5, 0, 0), "heading": PI, "weapon": "sword",
				"armor": [0, 2, 0, 3, 0, 1, 0][i], "ally": i == 2 or i == 3,
				"crown": i == 4, "look": Cosmetics.encode(Cosmetics.random_look(3, i))})
		if i == 2 or i == 3:
			view.mark_ally(load("res://src/game/rules.gd").ALLY_COLOR)
		if i == 4:
			view.set_crowned(true)
	camera.position = Vector3(0, 3.0, 9.0)
	camera.rotation = Vector3(-0.22, 0, 0)
	await _shot("perso_habitants", 10)
	camera.position = Vector3(0, 8.0, 40.0)
	camera.rotation.x = -0.18
	camera.fov = 40
	await _shot("perso_loin", 5)

	# Les personnages : tête nue, sous un capuchon, sous un casque. Silhouette, peau, capuchon, coiffure, cheveux, barbe, couleur du
	# capuchon, peuple, visage, habit, sac (Cosmetics.SLOTS).
	var people := ["homme/halee/nue/courts/chatain/pleine/assorti/humain/brumes/brumes/cuir",
			"femme/claire/nue/lisses/roux/aucune/assorti/humain/bourgs/bourgs/sacoche",
			"homme/brune/nue/cordelettes/noir/courte/assorti/humain/greves/greves/panier",
			"femme/porcelaine/nue/queue/blond/aucune/assorti/humain/brumes/greves/sacoche",
			"homme/ebene/nue/tatoue/noir/longue/assorti/humain/bourgs/brumes/panier",
			"femme/doree/nue/nattes/chatain/aucune/assorti/humain/greves/bourgs/cuir",
			"homme/claire/nue/longs/cendre/moustache/assorti/humain/bourgs/bourgs/sacoche"]
	camera.position = Vector3(0, 1.62, 3.1)
	camera.rotation = Vector3(-0.02, 0, 0)
	camera.fov = 50
	for shot: Array in [["perso_tete_nue", "nue", 0], ["perso_chaperon", "chaperon", 0], ["perso_messager", "messager", 0],
			["perso_large", "large", 0], ["perso_casque", "nue", 2]]:
		for child in views.get_children():
			child.free()
		for i in people.size():
			var view: Node3D = fighter.new()
			views.add_child(view)
			view.setup({"id": i + 1, "pos": Vector3((i - 3) * 1.0, 0, 0), "heading": PI, "weapon": "fists",
					"armor": shot[2], "shield": 0, "look": "%s/aucun/naturelle/%s" % [outfits[(i + 1) % outfits.size()],
					(people[i] as String).replace("/nue/", "/%s/" % shot[1])]})
		await _shot(shot[0], 10)

	for child in views.get_children():
		child.free()
	var coats: Array = Cosmetics.COATS.keys()
	for k in 2:
		for i in coats.size():
			var horse: Node3D = animal.new()
			views.add_child(horse)
			horse.setup({"id": i, "kind": ["horse", "warhorse"][k],
					"pos": Vector3((i - 2.5) * 2.0, 0, -k * 3.0), "heading": PI * 0.65, "speed": 0.0})
			horse.set_coat(coats[i])
	camera.position = Vector3(0, 3.5, 11.0)
	camera.rotation = Vector3(-0.22, 0, 0)
	camera.fov = 55
	await _shot("perso_chevaux", 10)
	quit()
