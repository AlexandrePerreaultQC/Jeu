extends SceneTree
## Tournée « rien ne flotte » : écrit toute la géométrie posée dans le vrai jeu, puis
## tools/audit_sol.py cherche ce qui ne touche pas le sol et les vides sous les objets.
## xvfb-run -a godot --audio-driver Dummy --rendering-driver opengl3 --path . \
##     -s tools/audit_sol.gd -- --seed=1 --out=/tmp/audit1
## python tools/audit_sol.py /tmp/audit1

const IslandData := preload("res://src/world/island_data.gd")

## Nœuds qui ne se posent pas : ciel, eau, brume, personnages, écran.
const SKIP: Array[String] = ["Ciel", "Eau", "Brume", "Camera", "Joueur", "Relief"]

var _file: FileAccess
var _names: Array[Dictionary] = []


func _initialize() -> void:
	_run()


func _run() -> void:
	var out := "/tmp/audit"
	var seed_value := 1
	for arg in OS.get_cmdline_user_args():
		if arg.begins_with("--out="):
			out = arg.get_slice("=", 1)
		elif arg.begins_with("--seed="):
			seed_value = arg.get_slice("=", 1).to_int()
	DirAccess.make_dir_recursive_absolute(out)
	RenderingServer.render_loop_enabled = false # rien à dessiner : on lit seulement les formes
	var main: Node = load("res://src/main.tscn").instantiate()
	main.match_mode = "solo"
	root.add_child(main)
	await _loaded(main)
	main.new_island(seed_value)
	await _loaded(main)
	var data: IslandData = main.data
	var heights := FileAccess.open(out + "/sol.bin", FileAccess.WRITE)
	heights.store_buffer(data.heights.to_byte_array())
	# Au-dessus d'une caverne, on se pose aussi sur la montagne.
	var tops := data.heights.duplicate()
	for i: int in data.caps:
		tops[i] = maxf(tops[i], data.caps[i])
	heights.store_buffer(tops.to_byte_array())
	heights.close()
	_file = FileAccess.open(out + "/formes.bin", FileAccess.WRITE)
	_walk(main)
	_file.close()
	var list := FileAccess.open(out + "/noms.json", FileAccess.WRITE)
	list.store_string(JSON.stringify({"n": IslandData.N, "cell": IslandData.CELL, "pieces": _names,
			"buildings": data.buildings.map(func(b: Dictionary) -> Array: return [b.kind, b.pos.x, b.pos.y, b.pos.z])}))
	list.close()
	print("AUDIT : %d formes écrites" % _names.size())
	quit()


func _loaded(main: Node) -> void:
	await process_frame
	while main._thread != null or main.player == null:
		await process_frame
	for k in 5:
		await process_frame


func _walk(node: Node) -> void:
	for word in SKIP:
		if String(node.name).begins_with(word):
			return
	if node is GeometryInstance3D and node.cast_shadow == GeometryInstance3D.SHADOW_CASTING_SETTING_SHADOWS_ONLY:
		pass # silhouette simplifiée, invisible : seule son ombre se voit
	elif node is MeshInstance3D and node.mesh != null and node.is_visible_in_tree():
		_write(node, node.mesh, [node.global_transform])
	elif node is MultiMeshInstance3D and node.multimesh != null and node.multimesh.mesh != null:
		var all: Array[Transform3D] = []
		for k in node.multimesh.instance_count:
			all.append(node.global_transform * node.multimesh.get_instance_transform(k))
		_write(node, node.multimesh.mesh, all)
	for child in node.get_children():
		_walk(child)


func _write(node: Node, mesh: Mesh, at: Array[Transform3D]) -> void:
	var faces := mesh.get_faces()
	if faces.is_empty() or at.is_empty():
		return
	_names.append({"path": String(node.get_path()), "corners": faces.size(), "copies": at.size()})
	var rows := PackedFloat32Array()
	for t in at:
		for v: Vector3 in [t.basis.x, t.basis.y, t.basis.z, t.origin]:
			rows.append_array([v.x, v.y, v.z])
	_file.store_buffer(rows.to_byte_array())
	_file.store_buffer(faces.to_byte_array())
