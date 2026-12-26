extends SceneTree
## Triangles de l'île à dessiner, par famille de décor, sans carte graphique ni affichage :
## moyenne sur des points de vue fixes (villages, forêt, plage), dans le champ de la caméra.
## « ombre » : ce que les ombres du soleil redessinent, à portée du profil.
## godot --headless --path . -s tools/count_view.gd -- [--seed=1] [--affichage=normal]

const IslandGenerator := preload("res://src/world/island_generator.gd")
const IslandView := preload("res://src/world/island_view.gd")
const DisplaySettings := preload("res://src/view/display_settings.gd")

const EYE := 2.6      ## hauteur de la caméra (m)
const FOV := 70.0
const DIRECTIONS := 4 ## regards par point de vue


func _initialize() -> void:
	_run()


func _run() -> void:
	var seed_value := 1
	var quality := DisplaySettings.DEFAULT
	for arg in OS.get_cmdline_user_args():
		if arg.begins_with("--seed="):
			seed_value = arg.get_slice("=", 1).to_int()
		elif arg.begins_with("--affichage="):
			quality = DisplaySettings.clean(arg.get_slice("=", 1))
	var data := IslandGenerator.generate(seed_value)
	var view := IslandView.new()
	view.display = DisplaySettings.resolve(quality)
	root.add_child(view)
	view.build(data)
	await process_frame
	var camera := Camera3D.new()
	camera.fov = FOV
	camera.far = 3000.0
	root.add_child(camera)
	var spots: Array[Vector2] = []
	for v in data.villages:
		spots.append(v.pos)
	for k in 6: # en pleine nature, au pied d'un arbre
		var t: Dictionary = data.trees[(k * 2 + 1) * data.trees.size() / 12]
		spots.append(Vector2(t.pos.x + 2.0, t.pos.z))
	for k in 2:
		var s: Vector3 = data.spawns[k * data.spawns.size() / 2]
		spots.append(Vector2(s.x, s.z))
	var totals := {} # famille -> [triangles vus, appels, triangles dans l'ombre]
	var views := 0
	for spot in spots:
		var eye := Vector3(spot.x, maxf(data.height_at(spot.x, spot.y), 0.0) + EYE, spot.y)
		view._details.update(eye)
		while view._details.pending():
			view._details.update(eye)
			OS.delay_msec(1)
		var nodes := view.find_children("*", "GeometryInstance3D", true, false)
		for k in DIRECTIONS:
			views += 1
			camera.global_transform = Transform3D(Basis(Vector3.UP, k * TAU / DIRECTIONS + 0.4), eye)
			var planes := camera.get_frustum()
			for node: GeometryInstance3D in nodes:
				_count(node, eye, planes, totals, view.display)
	var rows: Array = []
	var sum := [0, 0, 0]
	for family: String in totals:
		var t: Array = totals[family]
		for k in 3:
			sum[k] += t[k]
		rows.append([t[0] + t[2], "%-28s %7.0f k vus, %5.0f appels, %7.0f k en ombre" % [family,
				t[0] / 1000.0 / views, float(t[1]) / views, t[2] / 1000.0 / views]])
	rows.sort()
	rows.reverse()
	for r: Array in rows:
		if r[0] > 1000 * views:
			print("  ", r[1])
	print("BANC île %d, %s, %d vues : %.0f k triangles vus, %.0f appels, %.0f k en ombre" % [seed_value,
			quality, views, sum[0] / 1000.0 / views, float(sum[1]) / views, sum[2] / 1000.0 / views])
	quit()


func _count(node: GeometryInstance3D, eye: Vector3, planes: Array[Plane], totals: Dictionary,
		display: Dictionary) -> void:
	if not node.is_visible_in_tree():
		return
	var tris := 0
	var surfaces := 0
	var mesh: Mesh = null
	var many := 1
	if node is MultiMeshInstance3D and node.multimesh != null:
		mesh = node.multimesh.mesh
		many = node.multimesh.instance_count if node.multimesh.visible_instance_count < 0 \
				else node.multimesh.visible_instance_count
	elif node is MeshInstance3D:
		mesh = node.mesh
	if mesh == null:
		return
	for s in mesh.get_surface_count():
		surfaces += 1
		if mesh is ArrayMesh:
			var n: int = mesh.surface_get_array_index_len(s)
			tris += (n if n > 0 else mesh.surface_get_array_len(s)) / 3
	tris *= many
	var box := node.global_transform * node.get_aabb()
	var away := box.get_center().distance_to(eye)
	if away < node.visibility_range_begin or (node.visibility_range_end > 0.0 and away > node.visibility_range_end):
		return
	var family := str(node.get_parent().name).rstrip("0123456789").split("_")[0].trim_prefix("@")
	if node.get_parent().get_script() != null:
		family = node.get_parent().get_script().resource_path.get_file()
	family += "/" + ("champs, herbes" if node is MultiMeshInstance3D and family.begins_with("island") else "")
	if node is MultiMeshInstance3D and node.visibility_range_end > 0.0:
		family += " %.0f à %.0f m" % [node.visibility_range_begin, node.visibility_range_end]
	var t: Array = totals.get_or_add(family, [0, 0, 0])
	if node.cast_shadow != GeometryInstance3D.SHADOW_CASTING_SETTING_OFF \
			and _gap(box, eye) < float(display.shadow_range):
		t[2] += tris
	if node.cast_shadow == GeometryInstance3D.SHADOW_CASTING_SETTING_SHADOWS_ONLY:
		return
	for plane in planes:
		if plane.distance_to(box.get_support(-plane.normal)) > 0.0:
			return
	t[0] += tris
	t[1] += surfaces


## Distance de l'œil à la boîte.
static func _gap(box: AABB, eye: Vector3) -> float:
	return eye.distance_to(eye.clamp(box.position, box.end))
