extends SceneTree
## Range un lieu préparé par tools/concepts/ia/lieux/alleger_lieu.py en une seule ressource, et l'image
## des matières de sa famille (une couche par matière) :
##   godot --headless --path . -s tools/blender/graver_lieu.gd -- --lieu=<sans extension> [--images=<dossier>]
## Écrit assets/decor/lieux/<nom>.res et, avec --images, assets/decor/lieux/matieres_<famille>.res.
## Lu par src/view/site_model.gd.
## De même pour les objets préparés par tools/concepts/ia/village/alleger_objet.py, tous ceux d'un dossier :
##   -- --objets=<dossier> [--images=<dossier>]      -> assets/decor/objets/<nom>.res (src/view/prop_model.gd)
## Et des images seules, celles des shaders du jeu :
##   -- --decor=<dossier>                            -> assets/decor/images/<nom>.res (src/view/decor.gd)

const PackedMesh := preload("res://src/view/packed_mesh.gd")
const FineMesh := preload("res://tools/blender/maille_fine.gd")
const SiteModel := preload("res://src/view/site_model.gd")
const PropModel := preload("res://src/view/prop_model.gd")
const Decor := preload("res://src/view/decor.gd")

const SIDE := 512          ## côté d'une couche (points)
const RELIEF := {"village": 256, "divers": 256} ## côté du relief d'une famille, sinon le même : il se lit bien à la moitié, et pèse quatre fois moins à l'affichage
const QUALITY := [0.80, 0.84] ## du WebP : couleur, relief
const FLAT := Color(0.5, 0.5, 1.0) ## relief d'une matière qui n'en a pas
const FINEST := 0.006      ## cran d'une position, au plus (m) : une case de montagne est haute de cent mètres


func _initialize() -> void:
	var args := {"lieu": "", "objets": "", "images": "", "decor": ""}
	for arg in OS.get_cmdline_user_args():
		args[arg.get_slice("=", 0).trim_prefix("--")] = arg.substr(arg.find("=") + 1)
	var sources := PackedStringArray()
	if args.objets != "":
		for file in DirAccess.get_files_at(args.objets):
			if file.ends_with(".json"):
				sources.append("%s/%s" % [args.objets, file.trim_suffix(".json")])
	elif args.lieu != "":
		sources.append(args.lieu)
	var plan := {}
	for source in sources:
		plan = _engrave(source, PropModel.FOLDER if args.objets != "" else SiteModel.FOLDER)
	if args.images != "":
		_pictures(plan, args.images)
	if args.decor != "":
		for file in DirAccess.get_files_at(args.decor):
			var path := Decor.PICTURES % file.get_basename()
			var error := Decor.pack_picture(Image.load_from_file("%s/%s" % [args.decor, file]), QUALITY[0], path)
			print("%s : %s, %d Ko" % [path, error_string(error), FileAccess.get_file_as_bytes(path).size() / 1024])
	quit()


## Range le modèle « source » (.json et .bin) à sa place ; rend son plan.
static func _engrave(source: String, folder: String) -> Dictionary:
	var plan: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(source + ".json"))
	var data := FileAccess.get_file_as_bytes(source + ".bin")
	var out := Resource.new()
	out.set_meta("cases", _cells(plan.pieces, data))
	out.set_meta("feux", plan.fires)
	out.set_meta("famille", plan.family)
	var apart: Dictionary = plan.get("parts", {})
	if not apart.is_empty():
		var parts := {}
		for name: String in apart:
			var p: Dictionary = apart[name]
			parts[name] = {"cases": _cells(p.pieces, data), "feux": p.fires, "pos": _point(p.at), "cap": float(p.yaw)}
		out.set_meta("pieces", parts)
		out.set_meta("places", PackedVector3Array(plan.slots.map(_point)))
	_save(out, folder % source.get_file())
	return plan


static func _point(p: Array) -> Vector3:
	return Vector3(p[0], p[1], p[2])


static func _cells(pieces: Array, data: PackedByteArray) -> Array[Resource]:
	var cells: Array[Resource] = []
	for piece: Dictionary in pieces:
		var file: Resource = PackedMesh.pack(_mesh(piece, data), FINEST)
		file.set_meta("sorte", piece.sort)
		file.set_meta("fin", piece.gone[0] if not piece.gone.is_empty() else 0.0)
		cells.append(file)
	return cells


static func _save(file: Resource, path: String) -> void:
	var error := ResourceSaver.save(file, path, ResourceSaver.FLAG_COMPRESS)
	print("%s : %s, %d Ko" % [path, error_string(error), FileAccess.get_file_as_bytes(path).size() / 1024])


static func _mesh(piece: Dictionary, data: PackedByteArray) -> ArrayMesh:
	var part := func(at: Array) -> PackedByteArray: return data.slice(int(at[0]), int(at[0]) + int(at[1]))
	var arrays := []
	arrays.resize(Mesh.ARRAY_MAX)
	arrays[Mesh.ARRAY_VERTEX] = part.call(piece.at).to_vector3_array()
	arrays[Mesh.ARRAY_NORMAL] = part.call(piece.normal).to_vector3_array()
	arrays[Mesh.ARRAY_TEX_UV] = part.call(piece.uv).to_vector2_array()
	arrays[Mesh.ARRAY_COLOR] = part.call(piece.color).to_color_array()
	arrays[Mesh.ARRAY_TEX_UV2] = part.call(piece.away).to_vector2_array()
	arrays[Mesh.ARRAY_INDEX] = part.call(piece.index).to_int32_array()
	var lods := {}
	for far: Array in piece.far:
		lods[float(far[0]) * FineMesh.VIEW / FineMesh.SCREEN] = part.call([far[1], far[2]]).to_int32_array()
	var mesh := ArrayMesh.new()
	mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays, [], lods)
	mesh.surface_set_name(0, piece.name)
	return mesh


## Une couche par matière, couleur (« a ») et relief (« n »), en WebP ; et les réglages de chacune.
static func _pictures(plan: Dictionary, folder: String) -> void:
	var out := Resource.new()
	for k in 2:
		var side: int = RELIEF.get(plan.family, SIDE) if k == 1 else SIDE
		var layers: Array[PackedByteArray] = []
		for paint: Dictionary in plan.paints:
			var path := "%s/%s_%s.png" % [folder, paint.name, "an"[k]]
			var image: Image
			if FileAccess.file_exists(path):
				image = Image.load_from_file(path)
				image.resize(side, side, Image.INTERPOLATE_LANCZOS)
			else:
				image = Image.create(8, 8, false, Image.FORMAT_RGB8)
				image.fill(FLAT)
			layers.append(image.save_webp_to_buffer(true, QUALITY[k]))
		out.set_meta(["couleurs", "reliefs"][k], layers)
	out.set_meta("matieres", plan.paints)
	_save(out, SiteModel.FOLDER % (SiteModel.PAINTS + plan.family))
