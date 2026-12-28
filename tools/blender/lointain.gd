extends SceneTree
## Refait les formes lointaines des pièces déjà gravées, sans leurs sources (maille_fine.gd) : après un
## changement de leurs réglages. Sans --modeles : tous les gens de graver.gd (FOLK).
## godot --headless --path . -s tools/blender/lointain.gd [-- --modeles=bandit_gibet,seigneur_noir]

const FineMesh := preload("res://tools/blender/maille_fine.gd")
const Graver := preload("res://tools/blender/graver.gd")
const PackedMesh := preload("res://src/view/packed_mesh.gd")
const FOLDER := "res://assets/decor/corps/"


func _initialize() -> void:
	var models: Array = Graver.FOLK.keys()
	for arg in OS.get_cmdline_user_args():
		if arg.begins_with("--modeles="):
			models = Array(arg.get_slice("=", 1).split(","))
	for file in DirAccess.get_files_at(FOLDER):
		var model: Variant = models.filter(func(name: String) -> bool: return file.begins_with(name + "_")).pop_back()
		if model == null or not file.ends_with(".res"):
			continue
		var parts := PackedMesh.spread(load(FOLDER + file))
		var before: int = parts.lods.size()
		parts.lods = FineMesh.lods(parts.arrays, FineMesh.BEASTS if Graver.FINE.has(model) else FineMesh.PEOPLE)
		var mesh := PackedMesh.build(parts)
		print(file.trim_suffix(".res"), " ", FineMesh.counts(mesh), " (%d formes avant) " % before,
				error_string(ResourceSaver.save(PackedMesh.pack(mesh), FOLDER + file)))
	quit()
