extends SceneTree
## Tasse les mailles encore rangées à l'ancienne dans assets/decor/corps (src/view/packed_mesh.gd) :
## deux fois moins lourdes à télécharger. Celles qui le sont déjà ne sont pas touchées. À relancer après
## avoir réuni le travail d'un fil dont graver.gd ne les tasse pas.
## godot --headless --path . -s tools/blender/tasser.gd

const PackedMesh := preload("res://src/view/packed_mesh.gd")
const FOLDER := "res://assets/decor/corps/"


func _initialize() -> void:
	var before := 0
	var after := 0
	for file in DirAccess.get_files_at(FOLDER):
		var mesh := load(FOLDER + file) as ArrayMesh if file.ends_with(".res") else null
		if mesh == null:
			continue
		if mesh.get_surface_count() != 1:
			push_error("%s : %d surfaces, une seule attendue" % [file, mesh.get_surface_count()])
			continue
		before += _weight(file)
		var error := ResourceSaver.save(PackedMesh.pack(mesh), FOLDER + file)
		if error != OK:
			push_error("%s : %s" % [file, error_string(error)])
		after += _weight(file)
	print("mailles tassées : %d Ko, %d avant" % [after / 1024.0, before / 1024.0])
	quit()


func _weight(file: String) -> int:
	return FileAccess.get_file_as_bytes(FOLDER + file).size()
