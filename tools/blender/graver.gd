extends SceneTree
## Range les modèles et textures de Blender (assets/style, ignoré par le jeu) en ressources que
## Godot lit sans import : assets/decor/*.res. À relancer après chaque script Python.
## godot --headless --path . -s tools/blender/graver.gd

const FROM := "res://assets/style/"
const TO := "res://assets/decor/"
const PICTURES := "res://assets/decor/images/"
const MODELS := ["nature"]
## Corps, vêtements et armes : une seule surface par pièce, avec des formes allégées pour le lointain.
const DRESSED := ["corps", "equipement", "armes", "betes", "monstres", "gobelins", "dragon", "sommet"]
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
## Pièces du buste : le motif de la tenue s'y dessine (vert des sommets).
const PATTERNED := ["buste", "pelerine"]
const LOD_ANGLES := Vector2(60.0, 25.0) ## réunion et coupure des normales, en degrés


func _initialize() -> void:
	DirAccess.make_dir_recursive_absolute(ProjectSettings.globalize_path(PICTURES))
	DirAccess.make_dir_recursive_absolute(ProjectSettings.globalize_path(TO + "corps"))
	for file: String in DirAccess.get_files_at(ProjectSettings.globalize_path(FROM)):
		if file.ends_with(".png"):
			_texture(file.get_basename())
	# Seuls les scripts relancés sont rangés : les autres ressources restent telles quelles.
	for model: String in MODELS:
		if FileAccess.file_exists(FROM + model + ".glb"):
			_model(model)
	for model: String in DRESSED:
		if FileAccess.file_exists(FROM + model + ".glb"):
			_dressed(model)
	quit()


func _texture(name: String) -> void:
	var image := Image.load_from_file(ProjectSettings.globalize_path(FROM + name + ".png"))
	image.generate_mipmaps()
	var texture := PortableCompressedTexture2D.new()
	texture.keep_compressed_buffer = true # sans quoi rien n'est écrit dans le fichier
	texture.create_from_image(image, PortableCompressedTexture2D.COMPRESSION_MODE_LOSSLESS)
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
		var st := SurfaceTool.new()
		st.begin(Mesh.PRIMITIVE_TRIANGLES)
		var tris := 0
		for piece: String in wanted[file]:
			var mesh: Mesh = pieces[piece].mesh
			for k in mesh.get_surface_count():
				var arrays := mesh.surface_get_arrays(k)
				var zone := _zone(mesh.surface_get_material(k))
				var color := Color(zone / 8.0, 1.0 if piece in PATTERNED else 0.0, 0.0)
				for i: int in arrays[Mesh.ARRAY_INDEX]:
					st.set_color(color)
					st.set_normal(arrays[Mesh.ARRAY_NORMAL][i])
					st.set_uv(arrays[Mesh.ARRAY_TEX_UV][i])
					st.add_vertex(arrays[Mesh.ARRAY_VERTEX][i])
					tris += 1
		st.index()
		var light := ImporterMesh.new()
		light.add_surface(Mesh.PRIMITIVE_TRIANGLES, st.commit_to_arrays(), [], {}, null, name)
		light.generate_lods(LOD_ANGLES.x, LOD_ANGLES.y, [])
		@warning_ignore("integer_division")
		print(file, " ", tris / 3, ", formes allégées : ", light.get_surface_lod_count(0), " ",
				error_string(ResourceSaver.save(light.get_mesh(), TO + "corps/" + file + ".res", ResourceSaver.FLAG_COMPRESS)))
	scene.free()


func _zone(material: Material) -> int:
	for key: String in ZONES:
		if material.resource_name.begins_with(key):
			return ZONES[key]
	return 0
