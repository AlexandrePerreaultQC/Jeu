extends SceneTree
## Écrit chaque son en WAV, pour les mesurer et les écouter.
## godot --headless --path . -s tools/export_sounds.gd -- --out=captures/sons

const Catalog := preload("res://src/audio/sound_catalog.gd")
const Library := preload("res://src/audio/sound_library.gd")


func _initialize() -> void:
	var out := "captures/sons"
	for arg in OS.get_cmdline_user_args():
		if arg.begins_with("--out="):
			out = arg.substr(6)
	DirAccess.make_dir_recursive_absolute(out)
	var library := Library.new()
	library.build()
	print("Synthèse : %d ms" % library.build_msec)
	var names: Array = Catalog.SOUNDS.keys() + Catalog.LOOPS.keys()
	for name: String in names:
		var variants: Array = library.get_variants(name)
		for k in variants.size():
			var error: Error = variants[k].save_to_wav("%s/%s_%d.wav" % [out, name, k])
			if error != OK:
				printerr("Écriture impossible : %s (%d)" % [name, error])
	print("%d sons écrits dans %s" % [names.size(), out])
	quit()
