extends SceneTree
## Gros plans des personnages, des bêtes et des boss aux mêmes cadrages d'une version à
## l'autre (planche avant/après), et compte des triangles de chacun.
## xvfb-run -a godot --audio-driver Dummy --rendering-driver opengl3 --fixed-fps 30 --path . \
##     -s tools/capture_characters.gd -- --out=captures/perso [--mesure] [--only=face,dos]
## Avec --foule : 50 combattants et 30 bêtes en mouvement, triangles, appels et durée.

const Player := preload("res://src/player/player.gd")
const FighterView := preload("res://src/view/fighter_view.gd")
const ResidentView := preload("res://src/view/resident_view.gd")
const CaveBeastView := preload("res://src/view/cave_beast_view.gd")
const AnimalView := preload("res://src/view/animal_view.gd")
const BossView := preload("res://src/view/boss_view.gd")

const SIZE := Vector2i(800, 500)

## Une vue : caméra [position, cible], champ, et les acteurs [sorte, x, z, cap, réglages].
## Cap 0 : de dos à la caméra (l'avant est -Z, la caméra est en -Z : PI le tourne vers elle).
const VIEWS := {
	"face": {"cam": [Vector3(0, 1.55, -6.4), Vector3(0, 0.98, 0)], "fov": 33.0, "actors": [
		["player", -2.0, 0.0, 0.35, {}], ["fighter", -1.2, 0.0, 0.25, {"armor": 0, "weapon": "fists"}],
		["fighter", -0.4, 0.0, 0.15, {"armor": 2, "weapon": "sword"}], ["resident", 0.4, 0.0, -0.15, {"kind": "farmer"}],
		["resident", 1.2, 0.0, -0.25, {"kind": "merchant"}], ["resident", 2.05, 0.0, -0.35, {"kind": "soldier"}]]},
	"visages": {"cam": [Vector3(0, 1.75, -3.0), Vector3(0, 1.55, 0)], "fov": 30.0, "actors": [
		["fighter", -0.93, 0.0, 0.25, {"armor": 0, "weapon": "fists"}], ["resident", -0.31, 0.0, 0.1, {"kind": "pauper"}],
		["resident", 0.31, 0.0, -0.1, {"kind": "militia"}], ["player", 0.93, 0.0, -0.3, {}]]},
	"metiers": {"cam": [Vector3(0, 1.5, -6.6), Vector3(0, 0.98, 0)], "fov": 34.0, "actors": [
		["resident", -2.4, 0.0, 0.35, {"kind": "villager"}], ["resident", -1.6, 0.0, 0.3, {"kind": "burgher"}],
		["resident", -0.8, 0.0, 0.2, {"kind": "pedlar"}], ["resident", 0.0, 0.0, 0.0, {"kind": "musician"}],
		["resident", 0.8, 0.0, -0.2, {"kind": "patron"}], ["resident", 1.6, 0.0, -0.3, {"kind": "bandit"}],
		["resident", 2.4, 0.0, -0.35, {"kind": "castle_guard"}]]},
	"dos": {"cam": [Vector3(0, 1.5, -6.6), Vector3(0, 0.98, 0)], "fov": 34.0, "actors": [
		["resident", -2.4, 0.0, PI - 0.4, {"kind": "bandit_chief"}], ["resident", -1.6, 0.0, 0.2, {"kind": "bandit_chief"}],
		["resident", -0.7, 0.0, 0.1, {"kind": "lord"}], ["resident", 0.3, 0.0, PI - 0.4, {"kind": "lord"}],
		["resident", 1.1, 0.0, PI, {"kind": "militia", "weapon": "bow"}],
		["fighter", 1.8, 0.0, -0.3, {"armor": 3, "boots": 3, "look": "azur/tour/noire"}],
		["fighter", 2.6, 0.0, -0.4, {"armor": 0, "boots": 2, "look": "soleil/lune/noire"}]]},
	"armes": {"cam": [Vector3(0, 1.5, -5.2), Vector3(0, 1.0, 0)], "fov": 36.0, "actors": [
		["fighter", -2.2, 0.0, 0.5, {"weapon": "dagger", "shield": 1, "look": "azur/uni/courte"}],
		["fighter", -1.3, 0.0, 0.5, {"weapon": "axe", "shield": 2, "look": "azur/uni/courte"}],
		["fighter", -0.4, 0.0, 0.5, {"weapon": "mace", "shield": 3, "look": "azur/uni/courte"}],
		["fighter", 0.5, 0.0, 0.7, {"weapon": "bow", "look": "azur/uni/courte"}],
		["fighter", 1.3, 0.0, 0.7, {"weapon": "crossbow", "look": "azur/uni/courte"}],
		["fighter", 2.2, 0.0, 0.7, {"weapon": "spear", "look": "azur/uni/courte"}]]},
	"longues": {"cam": [Vector3(0, 1.5, -5.6), Vector3(0, 1.0, 0)], "fov": 36.0, "actors": [
		["fighter", -2.3, 0.0, 0.5, {"weapon": "halberd", "look": "azur/uni/courte"}],
		["fighter", -1.4, 0.0, 0.5, {"weapon": "warhammer", "look": "azur/uni/courte"}],
		["fighter", -0.5, 0.0, 0.5, {"weapon": "cutlass", "shield": 1, "look": "azur/tour/courte"}],
		["fighter", 0.4, 0.0, 0.5, {"weapon": "sword", "shield": 2, "look": "azur/tour/courte"}],
		["fighter", 1.3, 0.0, 0.7, {"weapon": "spyglass", "look": "azur/uni/courte"}],
		["fighter", 2.2, 0.0, 0.7, {"weapon": "lute", "look": "azur/uni/courte"}]]},
	"rares": {"cam": [Vector3(0, 1.5, -5.2), Vector3(0, 1.0, 0)], "fov": 36.0, "actors": [
		["fighter", -1.8, 0.0, 0.5, {"weapon": "sword", "look": "azur/uni/courte"}],
		["fighter", -0.6, 0.0, 0.5, {"weapon": "lordblade", "look": "azur/uni/courte"}],
		["fighter", 0.6, 0.0, 0.5, {"weapon": "leech_blade", "look": "azur/uni/courte"}],
		["fighter", 1.8, 0.0, 0.7, {"weapon": "troll_club", "look": "azur/uni/courte"}]]},
	"action": {"cam": [Vector3(0, 2.0, -7.6), Vector3(0, 0.9, 0)], "fov": 33.0, "actors": [
		["fighter", -2.45, 0.0, 1.35, {"armor": 0, "weapon": "fists", "speed": 7.0}],
		["fighter", -1.15, 0.0, 1.0, {"armor": 1, "weapon": "sword", "speed": 4.2}],
		["fighter", 0.15, 0.0, 0.6, {"armor": 0, "weapon": "axe", "attack": 0.28}],
		["fighter", 1.35, 0.0, 0.7, {"armor": 0, "weapon": "fists", "crouch": true}],
		["fighter", 2.45, 0.0, PI + 0.4, {"armor": 0, "weapon": "bow"}]]},
	"petites_betes": {"cam": [Vector3(0, 1.9, -6.0), Vector3(0, 0.55, 0)], "fov": 34.0, "actors": [
		["animal", -2.0, -0.6, 1.05, {"kind": "rabbit"}], ["animal", -0.85, 0.2, 1.1, {"kind": "boar"}],
		["animal", 0.65, 0.0, 1.15, {"kind": "wolf"}], ["animal", 2.15, 0.6, 1.0, {"kind": "deer"}]]},
	"grandes_betes": {"cam": [Vector3(0, 2.4, -10.0), Vector3(0, 1.05, 0)], "fov": 36.0, "actors": [
		["animal", -3.7, 0.0, 1.15, {"kind": "bear"}], ["animal", -1.25, 0.0, 1.15, {"kind": "pony"}],
		["animal", 1.15, 0.0, 1.15, {"kind": "horse"}], ["animal", 3.6, 0.0, 1.15, {"kind": "warhorse"}]]},
	"renard": {"cam": [Vector3(0, 1.3, -4.2), Vector3(0, 0.55, 0)], "fov": 34.0, "actors": [
		["animal", -1.3, 0.0, 0.7, {"kind": "fox"}], ["animal", -0.1, 0.0, 0.5, {"kind": "wolf"}], ["animal", 1.4, 0.2, -0.6, {"kind": "courser"}]]},
	"grottes": {"cam": [Vector3(0, 1.9, -6.4), Vector3(0, 0.9, 0)], "fov": 36.0, "actors": [
		["cave", -2.3, 0.0, 0.5, {"kind": "bat"}], ["cave", -0.4, 0.0, 0.5, {"kind": "spider"}], ["cave", 2.0, 0.4, -0.5, {"kind": "brood_spider"}]]},
	"boss": {"cam": [Vector3(0, 2.6, -11.0), Vector3(0, 1.45, 0)], "fov": 36.0, "actors": [
		["boss", -3.2, 0.0, -0.35, {"kind": "troll"}], ["boss", 0.0, 0.0, 0.0, {"kind": "sorcerer"}],
		["boss", 3.0, 0.0, 0.35, {"kind": "cursed_knight"}]]},
	"boss_versions": {"cam": [Vector3(0, 2.6, -13.0), Vector3(0, 1.45, 0)], "fov": 36.0, "actors": [
		["boss", -4.6, 0.0, -0.35, {"kind": "sorcerer_raven"}], ["boss", -1.6, 0.0, -0.1, {"kind": "knight_thorns"}],
		["boss", 1.3, 0.0, 0.1, {"kind": "knight_swords"}], ["boss", 4.6, 0.0, 0.35, {"kind": "magma_golem"}]]},
}


func _initialize() -> void:
	_run()


func _run() -> void:
	await process_frame
	var out := "captures/perso"
	var measure := false
	var only := PackedStringArray()
	for arg in OS.get_cmdline_user_args():
		if arg.begins_with("--out="):
			out = arg.get_slice("=", 1)
		elif arg == "--mesure":
			measure = true
		elif arg.begins_with("--only="):
			only = arg.get_slice("=", 1).split(",")
	DirAccess.make_dir_recursive_absolute(out)
	var viewport := SubViewport.new()
	viewport.size = SIZE
	viewport.msaa_3d = Viewport.MSAA_4X
	viewport.render_target_update_mode = SubViewport.UPDATE_ALWAYS
	root.add_child(viewport)
	var sun := DirectionalLight3D.new()
	sun.rotation_degrees = Vector3(-42, 215, 0)
	sun.light_energy = 0.85
	sun.shadow_enabled = true
	viewport.add_child(sun)
	var env := Environment.new()
	env.background_mode = Environment.BG_COLOR
	env.background_color = Color(0.56, 0.68, 0.76)
	env.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	env.ambient_light_color = Color(0.68, 0.74, 0.86)
	env.ambient_light_energy = 0.62
	var world := WorldEnvironment.new()
	world.environment = env
	viewport.add_child(world)
	var ground := MeshInstance3D.new()
	var plane := PlaneMesh.new()
	plane.size = Vector2(60, 60)
	var grass := StandardMaterial3D.new()
	grass.albedo_color = Color(0.45, 0.55, 0.33)
	plane.material = grass
	ground.mesh = plane
	viewport.add_child(ground)
	var camera := Camera3D.new()
	viewport.add_child(camera)
	camera.current = true
	if "--foule" in OS.get_cmdline_user_args():
		await _crowd(viewport, camera)
		quit()
		return

	for view: String in VIEWS:
		if not only.is_empty() and not view in only:
			continue
		var shot: Dictionary = VIEWS[view]
		var holder := Node3D.new()
		viewport.add_child(holder)
		var actors: Array = []
		for entry: Array in shot.actors:
			actors.append([_actor(holder, entry), entry])
		camera.fov = shot.fov
		camera.look_at_from_position(shot.cam[0], shot.cam[1])
		for k in 40:
			for pair: Array in actors:
				var options: Dictionary = pair[1][4]
				var node: Node3D = pair[0]
				if options.has("speed") and pair[1][0] == "fighter":
					node.apply(_info(pair[1]))
				if options.has("attack") and k == 40 - roundi(float(options.attack) * 30.0):
					node.play_attack(options.weapon)
			await process_frame
		await RenderingServer.frame_post_draw
		viewport.get_texture().get_image().save_png("%s/%s.png" % [out, view])
		print("image ", view)
		if measure:
			for pair: Array in actors:
				_report(pair[0], pair[1])
		holder.free()
	quit()


func _crowd(viewport: SubViewport, camera: Camera3D) -> void:
	viewport.size = Vector2i(1280, 720)
	var holder := Node3D.new()
	viewport.add_child(holder)
	var kinds := ["rabbit", "deer", "boar", "wolf", "bear", "horse"]
	for k in 80:
		@warning_ignore("integer_division")
		var at := Vector2((k % 10 - 4.5) * 2.4, (k / 10) * 3.0)
		var entry: Array = ["fighter", at.x, at.y, 0.3, {"armor": k % 4, "weapon": "sword", "speed": 4.0}]
		if k >= 50:
			entry = ["animal", at.x, at.y, 1.0, {"kind": kinds[k % kinds.size()], "speed": 3.0}]
		_actor(holder, entry)
	camera.fov = 70.0
	camera.look_at_from_position(Vector3(0, 9, -13), Vector3(0, 0, 9))
	for k in 6:
		await process_frame
	var times: Array[float] = []
	var last := Time.get_ticks_usec()
	for k in 41:
		await process_frame
		var now := Time.get_ticks_usec()
		times.append((now - last) / 1000.0)
		last = now
	times.sort()
	print("FOULE : %.1f ms (médiane), %d triangles, %d appels" % [times[20],
			int(Performance.get_monitor(Performance.RENDER_TOTAL_PRIMITIVES_IN_FRAME)),
			int(Performance.get_monitor(Performance.RENDER_TOTAL_DRAW_CALLS_IN_FRAME))])


func _info(entry: Array) -> Dictionary:
	var info: Dictionary = (entry[4] as Dictionary).duplicate()
	info.merge({"id": 3, "pos": Vector3(entry[1], 0, entry[2]), "heading": float(entry[3])})
	for key: String in ["speed", "armor", "shield"]:
		info.get_or_add(key, 0)
	info.get_or_add("weapon", "fists")
	return info


func _actor(holder: Node3D, entry: Array) -> Node3D:
	var info := _info(entry)
	var node: Node3D
	match entry[0]:
		"player":
			var player := Player.new()
			player.local_control = false
			holder.add_child(player)
			player.set_physics_process(false)
			player.set_process(false)
			player.position = info.pos
			player.body().rotation.y = info.heading
			return player
		"fighter":
			node = FighterView.new()
		"resident":
			node = ResidentView.new()
		"animal":
			node = AnimalView.new()
		"cave":
			node = CaveBeastView.new()
		"boss":
			node = BossView.new()
	holder.add_child(node)
	node.setup(info)
	return node


## Triangles, pièces dessinées et boîte englobante (mesh visibles de près).
func _report(node: Node3D, entry: Array) -> void:
	var triangles := 0
	var parts := 0
	var box := AABB()
	for child in node.find_children("*", "MeshInstance3D", true, false):
		var part := child as MeshInstance3D
		if part.mesh == null or not part.is_visible_in_tree() or part.visibility_range_begin > 0.0:
			continue
		parts += 1
		for s in part.mesh.get_surface_count():
			triangles += (part.mesh.surface_get_arrays(s)[Mesh.ARRAY_VERTEX] as PackedVector3Array).size() / 3
		var mine := node.global_transform.affine_inverse() * part.global_transform * part.get_aabb()
		box = mine if parts == 1 else box.merge(mine)
	print("MESURE %s %s : %d triangles, %d pièces, boîte %.2f x %.2f x %.2f (haut %.2f)" % [entry[0],
			(entry[4] as Dictionary).get("kind", (entry[4] as Dictionary).get("armor", "")), triangles, parts,
			box.size.x, box.size.y, box.size.z, box.end.y])
