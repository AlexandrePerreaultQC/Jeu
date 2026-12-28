extends SceneTree
## Range dans le buste de chaque boss les poids de ses plis (src/view/boss_flex.gd, PARTS), sans refaire
## sa sculpture. À relancer après un changement de PARTS ; graver.gd le fait déjà pour un modèle neuf.
## godot --headless --path . -s tools/blender/assouplir.gd [-- --seulement=troll_mousse,golem_obsidienne]

const Flex := preload("res://src/view/boss_flex.gd")
const PackedMesh := preload("res://src/view/packed_mesh.gd")
const FOLDER := "res://assets/decor/corps/"


func _initialize() -> void:
	var only := PackedStringArray()
	for arg in OS.get_cmdline_user_args():
		only = arg.trim_prefix("--seulement=").split(",")
	for model: String in Flex.PARTS:
		if not only.is_empty() and model not in only:
			continue
		var piece := model + Flex.TORSO
		var file: Resource = load(FOLDER + piece + ".res")
		var mesh := PackedMesh.unpack(file)
		var arrays := mesh.surface_get_arrays(0)
		var weights := Flex.weights(arrays[Mesh.ARRAY_VERTEX], arrays[Mesh.ARRAY_INDEX], piece)
		var colors: PackedColorArray = arrays[Mesh.ARRAY_COLOR]
		for i in colors.size():
			colors[i] = Flex.painted(colors[i], weights[i])
		PackedMesh.recolor(file, colors)
		print(piece, " ", colors.size(), " sommets ", error_string(ResourceSaver.save(file, FOLDER + piece + ".res")))
	quit()
