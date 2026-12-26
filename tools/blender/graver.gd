extends SceneTree
## Range les modèles et textures de Blender (assets/style, ignoré par le jeu) en ressources que
## Godot lit sans import : assets/decor/*.res. À relancer après chaque script Python.
## godot --headless --path . -s tools/blender/graver.gd

const FROM := "res://assets/style/"
const TO := "res://assets/decor/"
const PICTURES := "res://assets/decor/images/"
const MODELS := ["nature", "heros", "armes"]


func _initialize() -> void:
	DirAccess.make_dir_recursive_absolute(ProjectSettings.globalize_path(PICTURES))
	for file: String in DirAccess.get_files_at(ProjectSettings.globalize_path(FROM)):
		if file.ends_with(".png"):
			_texture(file.get_basename())
	for model: String in MODELS:
		_model(model)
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
		var file: String = String(node.name) if name == "nature" else "%s_%s" % [name, node.name]
		var tris := 0
		for k in mesh.get_surface_count():
			@warning_ignore("integer_division")
			tris += mesh.surface_get_array_index_len(k) / 3
		print(file, " ", tris, " ", error_string(ResourceSaver.save(mesh, TO + file + ".res", ResourceSaver.FLAG_COMPRESS)))
	scene.free()
