extends SceneTree
## Range les plantes, les rochers et les pierres préparés par tools/concepts/ia/nature/alleger_nature.py :
##   godot --headless --path . -s tools/blender/graver_nature.gd -- --de=<dossier> --images=<dossier des matières>
## Écrit assets/decor/nature/<nom>.res (les trois formes d'un modèle) et assets/decor/nature/images.res. Lu par src/view/nature_model.gd.

const PackedMesh := preload("res://src/view/packed_mesh.gd")
const NatureModel := preload("res://src/view/nature_model.gd")

const SOLID := 512         ## côté d'une image de matière pleine (points)
const RELIEF := 256        ## et de son relief
const QUALITY := {"feuilles": 0.78, "pleins": 0.80, "reliefs": 0.84, "silhouettes": 0.84} ## du WebP
const FLAT := Color(0.5, 0.5, 1.0) ## relief d'une matière qui n'en a pas


func _initialize() -> void:
	var args := {"de": "", "images": ""}
	for arg in OS.get_cmdline_user_args():
		args[arg.get_slice("=", 0).trim_prefix("--")] = arg.substr(arg.find("=") + 1)
	DirAccess.make_dir_recursive_absolute(ProjectSettings.globalize_path(NatureModel.FOLDER.get_base_dir()))
	for file in DirAccess.get_files_at(args.de):
		if file.ends_with(".json") and file != "famille.json":
			_engrave("%s/%s" % [args.de, file.trim_suffix(".json")])
	_pictures(args.de, args.images)
	quit()


static func _engrave(source: String) -> void:
	var plan: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(source + ".json"))
	var data := FileAccess.get_file_as_bytes(source + ".bin")
	var pieces: Array[Resource] = []
	for piece: Dictionary in plan.pieces:
		var part := func(at: Array) -> PackedByteArray: return data.slice(int(at[0]), int(at[0]) + int(at[1]))
		var arrays := []
		arrays.resize(Mesh.ARRAY_MAX)
		arrays[Mesh.ARRAY_VERTEX] = part.call(piece.at).to_vector3_array()
		arrays[Mesh.ARRAY_NORMAL] = part.call(piece.normal).to_vector3_array()
		arrays[Mesh.ARRAY_TEX_UV] = part.call(piece.uv).to_vector2_array()
		arrays[Mesh.ARRAY_COLOR] = part.call(piece.color).to_color_array()
		arrays[Mesh.ARRAY_INDEX] = part.call(piece.index).to_int32_array()
		var mesh := ArrayMesh.new()
		mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays)
		mesh.surface_set_name(0, piece.sort)
		var file := PackedMesh.pack(mesh)
		file.set_meta("forme", int(piece.form))
		pieces.append(file)
	var out := Resource.new()
	out.set_meta("pieces", pieces)
	out.set_meta("cadre", plan.frame)
	_save(out, NatureModel.FOLDER % source.get_file())


## Les planches de feuilles, une couche par matière pleine avec son relief, et les silhouettes, dans l'ordre de famille.json.
static func _pictures(from: String, images: String) -> void:
	var plan: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(from + "/famille.json"))
	var lists := {"feuilles": range(int(plan.planches)).map(func(k: int) -> String: return "%s/feuilles_%d.png" % [from, k]),
			"pleins": plan.pleins.map(func(name: String) -> String: return "%s/%s_a.png" % [images, name]),
			"reliefs": plan.pleins.map(func(name: String) -> String: return "%s/%s_n.png" % [images, name]),
			"silhouettes": plan.silhouettes.map(func(name: String) -> String: return "%s/silhouette_%s.png" % [from, name])}
	var out := Resource.new()
	for key: String in lists:
		var layers: Array[PackedByteArray] = []
		for path: String in lists[key]:
			var image: Image
			if FileAccess.file_exists(path):
				image = Image.load_from_file(path)
			else:
				image = Image.create(8, 8, false, Image.FORMAT_RGB8)
				image.fill(FLAT)
			if key in ["pleins", "reliefs"]:
				var side := RELIEF if key == "reliefs" else SOLID
				if key == "reliefs":
					image.convert(Image.FORMAT_RGB8)
				image.resize(side, side, Image.INTERPOLATE_LANCZOS)
			layers.append(image.save_webp_to_buffer(true, QUALITY[key]))
		out.set_meta(key, layers)
	out.set_meta("matieres", plan.matieres)
	out.set_meta("ordre", plan.silhouettes)
	_save(out, NatureModel.FOLDER % NatureModel.PICTURES)


static func _save(file: Resource, path: String) -> void:
	var error := ResourceSaver.save(file, path, ResourceSaver.FLAG_COMPRESS)
	print("%s : %s, %d Ko" % [path, error_string(error), FileAccess.get_file_as_bytes(path).size() / 1024])
