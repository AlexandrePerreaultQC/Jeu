extends SceneTree
## Range dans le jeu le sol exact des montagnes du dragon (src/world/peak_ground.gd), relevé par
## tools/concepts/ia/lieux/plan_montagne.py :
## godot --headless --path . -s tools/blender/graver_sol.gd -- --dossier=<dossier des montagnes>

const PeakGround := preload("res://src/world/peak_ground.gd")
const Layouts := preload("res://src/world/dragon_layouts.gd")


func _init() -> void:
	var folder := ""
	for arg in OS.get_cmdline_user_args():
		if arg.begins_with("--dossier="):
			folder = arg.trim_prefix("--dossier=")
	for peak: String in Layouts.PEAKS:
		var plan: Dictionary = JSON.parse_string(FileAccess.get_file_as_string("%s/sol_%s.json" % [folder, peak]))
		var file := Resource.new()
		file.set_meta("first", Vector2(plan.first[0], plan.first[1]))
		file.set_meta("step", float(plan.step))
		file.set_meta("wide", int(plan.wide))
		file.set_meta("heights", FileAccess.get_file_as_bytes("%s/sol_%s.bin" % [folder, peak]).to_float32_array())
		var path := PeakGround.FILE % peak
		var error := ResourceSaver.save(file, path, ResourceSaver.FLAG_COMPRESS)
		print("%s : %s, %d o" % [path, error_string(error), FileAccess.get_file_as_bytes(path).size()])
	quit()
