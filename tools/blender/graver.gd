extends SceneTree
## Range les modèles et textures de Blender (assets/style, ignoré par le jeu) en ressources que
## Godot lit sans import : assets/decor/*.res. À relancer après chaque script Python.
## godot --headless --path . -s tools/blender/graver.gd [-- --seulement=corps,equipement]

const FROM := "res://assets/style/"
const TO := "res://assets/decor/"
const PICTURES := "res://assets/decor/images/"
const LARGE := 1024 ## côté à partir duquel une image est compressée (points)
const MODELS := ["nature"]
## Corps, vêtements et armes : une seule surface par pièce, avec des formes allégées pour le lointain.
const DRESSED := ["corps", "equipement", "armes", "betes", "monstres", "gobelins", "dragon", "sommet", "golem"]
## Matière de Blender -> numéro de zone, écrit dans le rouge des sommets (body_parts.gd, TINTS).
## Les matières « metal… » brillent ; toutes les autres gardent leur couleur peinte ; « lueur… » éclaire.
const ZONES := {"tunique": 1, "galon": 2, "braies": 3, "chaperon": 4, "peau": 5, "cheveux": 6, "metal": 7, "lueur": 8,
		"robe": 1, "tapis": 2, "crins": 6}
## Pièces fondues en une seule maille : un seul dessin par os.
const TOGETHER := {
	"torse_equipe": ["buste", "pelerine", "sac"],
	"torse_nu": ["buste"],
	"torse_sac": ["buste", "sac"],
	"tete_chaperon": ["tete", "chaperon"],
	"tete_nue": ["tete", "cheveux"],
	"tete_barbe": ["tete", "cheveux", "barbe"],
}
## Vêtements qui descendent sous la taille : le bas (« …_bas ») suit le bassin, le haut le buste.
## Les capes et les sacs, plus loin derrière que « back », restent d'une pièce.
const WAIST := {"pieces": ["armure_", "tenue_"], "height": 0.915, "back": 0.25}
## Pièces du buste : le motif de la tenue s'y dessine (vert des sommets).
const PATTERNED := ["buste", "pelerine"]
const LOD_ANGLES := Vector2(60.0, 25.0) ## réunion et coupure des normales, en degrés


var _only: PackedStringArray = [] ## vide : tout


func _initialize() -> void:
	for arg in OS.get_cmdline_user_args():
		if arg.begins_with("--seulement="):
			_only = arg.get_slice("=", 1).split(",")
	DirAccess.make_dir_recursive_absolute(ProjectSettings.globalize_path(PICTURES))
	DirAccess.make_dir_recursive_absolute(ProjectSettings.globalize_path(TO + "corps"))
	for file: String in DirAccess.get_files_at(ProjectSettings.globalize_path(FROM)):
		if file.ends_with(".png") and _wanted(file.get_basename()):
			_texture(file.get_basename())
	# Seuls les scripts relancés sont rangés : les autres ressources restent telles quelles.
	for model: String in MODELS:
		if FileAccess.file_exists(FROM + model + ".glb") and _wanted(model):
			_model(model)
	for model: String in DRESSED:
		if FileAccess.file_exists(FROM + model + ".glb") and _wanted(model):
			_dressed(model)
	quit()


func _wanted(name: String) -> bool:
	return _only.is_empty() or name in _only


func _texture(name: String) -> void:
	var image := Image.load_from_file(ProjectSettings.globalize_path(FROM + name + ".png"))
	image.generate_mipmaps()
	var texture := PortableCompressedTexture2D.new()
	texture.keep_compressed_buffer = true # sans quoi rien n'est écrit dans le fichier
	# Les grandes images, photos ou peintes, restent compressées dans la carte graphique : six
	# fois moins de mémoire, sans différence visible. Les petites gardent chaque pixel.
	var large := image.get_width() >= LARGE
	texture.create_from_image(image, PortableCompressedTexture2D.COMPRESSION_MODE_S3TC if large \
			else PortableCompressedTexture2D.COMPRESSION_MODE_LOSSLESS)
	print(name, " ", image.get_size(), " ", error_string(ResourceSaver.save(texture, PICTURES + name + ".res", ResourceSaver.FLAG_COMPRESS)))


## Un fichier par objet ; le nom de chaque surface est celui de sa matière (decor.gd).
func _model(name: String) -> void:
	var doc := GLTFDocument.new()
	var state := GLTFState.new()
	doc.append_from_file(ProjectSettings.globalize_path(FROM + name + ".glb"), state)
	var scene := doc.generate_scene(state)
	for node: MeshInstance3D in scene.find_children("*", "MeshInstance3D", true, false):
		var mesh := ArrayMesh.new()
		for k in node.mesh.get_surface_count():
			var arrays: Array = node.mesh.surface_get_arrays(k)
			arrays[Mesh.ARRAY_TANGENT] = null
			mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays)
			var material: Material = node.mesh.surface_get_material(k)
			mesh.surface_set_name(k, material.resource_name if material != null else name)
		var file := String(node.name)
		var tris := 0
		for k in mesh.get_surface_count():
			@warning_ignore("integer_division")
			tris += mesh.surface_get_array_index_len(k) / 3
		print(file, " ", tris, " ", error_string(ResourceSaver.save(mesh, TO + file + ".res", ResourceSaver.FLAG_COMPRESS)))
	scene.free()


func _scene(name: String) -> Node:
	var doc := GLTFDocument.new()
	var state := GLTFState.new()
	doc.append_from_file(ProjectSettings.globalize_path(FROM + name + ".glb"), state)
	return doc.generate_scene(state)


func _dressed(name: String) -> void:
	var scene := _scene(name)
	var pieces := {}
	for node: MeshInstance3D in scene.find_children("*", "MeshInstance3D", true, false):
		pieces[String(node.name)] = node
	var wanted := {}
	if name == "corps":
		wanted = TOGETHER.duplicate()
	for piece: String in pieces:
		if name != "corps" or not TOGETHER.values().any(func(list: Array) -> bool: return piece in list):
			wanted[piece] = [piece]
	wanted.merge({"tete": ["tete"]} if name == "corps" else {})
	for file: String in wanted:
		var split: bool = WAIST.pieces.any(func(start: String) -> bool: return file.begins_with(start))
		var tools: Array[SurfaceTool] = [SurfaceTool.new(), SurfaceTool.new()] # haut, bas
		var corners := [0, 0]
		for st in tools:
			st.begin(Mesh.PRIMITIVE_TRIANGLES)
		for piece: String in wanted[file]:
			var mesh: Mesh = pieces[piece].mesh
			for k in mesh.get_surface_count():
				var arrays := mesh.surface_get_arrays(k)
				var zone := _zone(mesh.surface_get_material(k))
				var color := Color(zone / 8.0, 1.0 if piece in PATTERNED else 0.0, 0.0)
				var index: PackedInt32Array = arrays[Mesh.ARRAY_INDEX]
				var at: PackedVector3Array = arrays[Mesh.ARRAY_VERTEX]
				for t in range(0, index.size(), 3):
					var middle := (at[index[t]] + at[index[t + 1]] + at[index[t + 2]]) / 3.0
					var low := int(split and middle.y < float(WAIST.height) and middle.z < float(WAIST.back))
					for i in index.slice(t, t + 3):
						tools[low].set_color(color)
						tools[low].set_normal(arrays[Mesh.ARRAY_NORMAL][i])
						tools[low].set_uv(arrays[Mesh.ARRAY_TEX_UV][i])
						tools[low].add_vertex(at[i])
					corners[low] += 3
		for low in 2:
			if corners[low] > 0:
				_save(tools[low], file + ("_bas" if low == 1 else ""), corners[low], name)
	scene.free()


func _save(st: SurfaceTool, file: String, corners: int, material: String) -> void:
	st.index()
	var light := ImporterMesh.new()
	light.add_surface(Mesh.PRIMITIVE_TRIANGLES, st.commit_to_arrays(), [], {}, null, material)
	light.generate_lods(LOD_ANGLES.x, LOD_ANGLES.y, [])
	@warning_ignore("integer_division")
	print(file, " ", corners / 3, ", formes allégées : ", light.get_surface_lod_count(0), " ",
			error_string(ResourceSaver.save(light.get_mesh(), TO + "corps/" + file + ".res", ResourceSaver.FLAG_COMPRESS)))


func _zone(material: Material) -> int:
	for key: String in ZONES:
		if material.resource_name.begins_with(key):
			return ZONES[key]
	return 0
