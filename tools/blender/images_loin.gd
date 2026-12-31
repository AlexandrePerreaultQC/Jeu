extends SceneTree
## Remet d'aplomb les images des formes lointaines (maisons, remparts, meubles, objets) : simplifier une maille étire
## les images des faces qui restent, et le crépi « bougeait » quand on approchait d'un mur. Chaque face lointaine étirée
## reprend l'image de la face de près qu'elle couvre (images_loin.py fait le calcul) ; les formes ne changent pas.
## À relancer après graver_lieu.gd, dans cet ordre (dossier : un dossier de travail vide) :
##   godot --headless --path . -s tools/blender/images_loin.gd -- --sortir=<dossier> [--noms=maison_house_1,eglise_1]
##   python3 tools/blender/images_loin.py <dossier>
##   godot --headless --path . -s tools/blender/images_loin.gd -- --ranger=<dossier>

const Graver := preload("res://tools/blender/graver_lieu.gd")
const SiteModel := preload("res://src/view/site_model.gd")
const PackedMesh := preload("res://src/view/packed_mesh.gd")
const FOLDER := "res://assets/decor/objets/"
const COLUMNS := [Mesh.ARRAY_VERTEX, Mesh.ARRAY_NORMAL, Mesh.ARRAY_COLOR, Mesh.ARRAY_TEX_UV2]


func _initialize() -> void:
	var only: Array = []
	var work := ""
	var back := false
	for arg in OS.get_cmdline_user_args():
		var value := arg.get_slice("=", 1)
		if arg.begins_with("--noms="):
			only = Array(value.split(","))
		elif arg.begins_with("--sortir=") or arg.begins_with("--ranger="):
			work = value
			back = arg.begins_with("--ranger=")
	if work == "":
		printerr("il manque --sortir=<dossier> ou --ranger=<dossier>")
		quit(1)
		return
	for file in DirAccess.get_files_at(FOLDER):
		var name := file.get_basename()
		if not file.ends_with(".res") or not only.is_empty() and not only.has(name):
			continue
		if back:
			_take_back(name, work)
		else:
			_take_out(name, work)
	quit()


## Une pièce : <nom>.<numéro>.json (nombre de sommets, tailles des formes) et .bin (places, images, matières, faces).
func _take_out(name: String, work: String) -> void:
	var file: Resource = load(FOLDER + name + ".res")
	var cells: Array = file.get_meta("cases", [])
	var laid: Array[int] = [] # matières posées d'après l'endroit (site_common.gdshaderinc) : rien ne s'y étire
	if not cells.is_empty():
		var paints: Array = load(SiteModel.FOLDER % (SiteModel.PAINTS + file.get_meta("famille"))).get_meta("matieres")
		for k in paints.size():
			if paints[k].get("laid", false):
				laid.append(k)
	for k in cells.size():
		var parts := PackedMesh.spread(cells[k])
		var arrays: Array = parts.arrays
		var layers := PackedInt32Array()
		for color: Color in arrays[Mesh.ARRAY_COLOR]:
			layers.append(color.a8)
		var sizes: Array = [arrays[Mesh.ARRAY_INDEX].size()]
		var bytes: PackedByteArray = arrays[Mesh.ARRAY_VERTEX].to_byte_array()
		for more: PackedByteArray in [arrays[Mesh.ARRAY_TEX_UV].to_byte_array(), layers.to_byte_array(), arrays[Mesh.ARRAY_INDEX].to_byte_array()]:
			bytes.append_array(more)
		for size: float in parts.lods:
			sizes.append(parts.lods[size].size())
			bytes.append_array(parts.lods[size].to_byte_array())
		_write("%s/%s.%d.json" % [work, name, k], JSON.stringify({"count": layers.size(), "sizes": sizes, "laid": laid}).to_utf8_buffer())
		_write("%s/%s.%d.bin" % [work, name, k], bytes)


## Ce que rend images_loin.py : <nom>.<numéro>.fait = nombre de sommets ajoutés, celui dont chacun est tiré, son image, puis
## les faces de toutes les formes lointaines.
func _take_back(name: String, work: String) -> void:
	var path := FOLDER + name + ".res"
	var file: Resource = load(path)
	var cells: Array = file.get_meta("cases", []).duplicate()
	var changed := false
	for k in cells.size():
		var data := FileAccess.get_file_as_bytes("%s/%s.%d.fait" % [work, name, k])
		if data.is_empty():
			continue
		changed = true
		var parts := PackedMesh.spread(cells[k])
		var arrays: Array = parts.arrays
		var added := data.decode_s32(0)
		var from := data.slice(4, 4 + added * 4).to_int32_array()
		for kind: int in COLUMNS:
			var values: Variant = arrays[kind]
			if values != null:
				for old in from:
					values.append(values[old])
				arrays[kind] = values
		var uv: PackedVector2Array = arrays[Mesh.ARRAY_TEX_UV]
		uv.append_array(data.slice(4 + added * 4, 4 + added * 12).to_vector2_array())
		arrays[Mesh.ARRAY_TEX_UV] = uv
		var at := 4 + added * 12
		for size: float in parts.lods:
			var long: int = parts.lods[size].size() * 4
			parts.lods[size] = data.slice(at, at + long).to_int32_array()
			at += long
		var fresh: Resource = PackedMesh.pack(PackedMesh.build(parts), Graver.FINEST)
		for key: String in ["sorte", "fin"]:
			fresh.set_meta(key, cells[k].get_meta(key))
		cells[k] = fresh
	if not changed:
		return
	var before := FileAccess.get_file_as_bytes(path).size()
	file.set_meta("cases", cells)
	var error := ResourceSaver.save(file, path, ResourceSaver.FLAG_COMPRESS)
	print("%s : %s, %d -> %d Ko" % [name, error_string(error), before / 1024, FileAccess.get_file_as_bytes(path).size() / 1024])


func _write(path: String, bytes: PackedByteArray) -> void:
	FileAccess.open(path, FileAccess.WRITE).store_buffer(bytes)
