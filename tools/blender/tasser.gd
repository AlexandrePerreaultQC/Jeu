extends SceneTree
## Range au mieux les mailles des corps, des lieux, des objets et des plantes (src/view/packed_mesh.gd) et les images du décor (decor.gd) :
## au format d'aujourd'hui, et comprimées au plus fort. Les mêmes nombres dans moins de place : rien ne change à
## l'écran. À lancer après avoir gravé des modèles, ou réuni une branche qui en a gravé ; ce qui n'y gagne rien
## n'est pas touché.
## godot --headless --path . -s tools/blender/tasser.gd

const PackedMesh := preload("res://src/view/packed_mesh.gd")
const Decor := preload("res://src/view/decor.gd")
const FOLDERS: Array[String] = ["res://assets/decor/corps/", "res://assets/decor/lieux/", "res://assets/decor/objets/",
		"res://assets/decor/nature/", "res://assets/decor/images/"]
## Au plus fort. Le moteur ne lit ces réglages qu'à son démarrage ; le jeu garde les siens, rapides (src/net/wire.gd).
const STRONGEST := {"compression/formats/zstd/compression_level": 22,
		"rendering/textures/webp_compression/compression_method": 6,
		"rendering/textures/webp_compression/lossless_compression_factor": 100.0}
const OVERRIDE := "res://override.cfg"

var _pictures := {} ## chemin -> image, prise avant de partager le travail : une texture ne se lit que d'ici


func _initialize() -> void:
	if STRONGEST.keys().any(func(key: String) -> bool: return ProjectSettings.get_setting(key) != STRONGEST[key]):
		quit(_again())
		return
	_drop_override() # lu : interrompu, l'outil ne le laisserait pas traîner et ralentir le jeu lancé d'ici
	var before := 0
	var after := 0
	var paths: Array[String] = []
	for folder in FOLDERS:
		for file in DirAccess.get_files_at(folder):
			if not file.ends_with(".res"):
				continue
			paths.append(folder + file)
			var picture: Resource = load(folder + file)
			if picture is PortableCompressedTexture2D:
				_pictures[folder + file] = picture.get_image()
			elif picture.has_meta(Decor.BLOCKS) or Decor.is_exact(picture):
				_pictures[folder + file] = Decor._read(picture, 1.0)
	var weights := paths.map(_weight)
	var task := WorkerThreadPool.add_group_task(func(k: int) -> void: _tighten(paths[k]), paths.size(), -1, true)
	WorkerThreadPool.wait_for_group_task_completion(task)
	for k in paths.size():
		before += weights[k]
		after += _weight(paths[k])
	print("modèles et images : %d Ko, %d avant" % [after / 1024.0, before / 1024.0])
	quit()


## Le même travail, dans un moteur lancé avec ces réglages-là.
func _again() -> int:
	if FileAccess.file_exists(OVERRIDE):
		push_error("%s existe déjà : à ranger ailleurs le temps du travail" % OVERRIDE)
		return 1
	var settings := ConfigFile.new()
	for key: String in STRONGEST:
		settings.set_value(key.get_slice("/", 0), key.substr(key.find("/") + 1), STRONGEST[key])
	settings.save(OVERRIDE)
	var said := []
	var code := OS.execute(OS.get_executable_path(), ["--headless", "--path", ProjectSettings.globalize_path("res://"),
			"-s", (get_script() as Script).resource_path], said, true)
	_drop_override()
	print("\n".join(said))
	return code


func _drop_override() -> void:
	if FileAccess.file_exists(OVERRIDE):
		DirAccess.remove_absolute(ProjectSettings.globalize_path(OVERRIDE))


func _tighten(path: String) -> void:
	if _pictures.has(path):
		_tighten_picture(_pictures[path], path)
		return
	var file: Resource = load(path)
	var better := false
	var kept := file
	if file is ArrayMesh:
		if file.get_surface_count() != 1:
			push_error("%s : %d surfaces, une seule attendue" % [path, file.get_surface_count()])
			return
		kept = PackedMesh.pack(file)
		better = true
	for mesh: Resource in _packed(kept):
		better = PackedMesh.repack(mesh) or better
	if not better:
		return
	var error := ResourceSaver.save(kept, path, 0 if kept.has_meta(PackedMesh.DATA) else ResourceSaver.FLAG_COMPRESS)
	if error != OK:
		push_error("%s : %s" % [path, error_string(error)])


## Une image du décor, au point près et avec les mêmes versions réduites ; sinon, ou si elle n'y gagne rien, elle
## reste comme elle était.
func _tighten_picture(image: Image, path: String) -> void:
	var before := FileAccess.get_file_as_bytes(path)
	var bare: Image = image.duplicate()
	if not image.is_compressed():
		bare.clear_mipmaps()
	var error := Decor.pack_blocks(image, path) if image.is_compressed() else Decor.pack_picture(bare, Decor.EXACT, path)
	var again := Decor._read(ResourceLoader.load(path, "", ResourceLoader.CACHE_MODE_IGNORE), 1.0)
	if error != OK or again.get_format() != image.get_format() or again.get_data() != image.get_data() or _weight(path) >= before.size():
		FileAccess.open(path, FileAccess.WRITE).store_buffer(before)


## Les mailles tassées d'un fichier : lui-même, ou les cases d'un lieu, d'un objet ou d'une plante, et celles de ses pièces à part.
func _packed(file: Resource) -> Array[Resource]:
	var out: Array[Resource] = []
	if file.has_meta(PackedMesh.DATA):
		out.append(file)
	out.append_array(file.get_meta("cases", [] as Array[Resource]))
	for part: Dictionary in file.get_meta("pieces", {}).values():
		out.append_array(part.cases)
	return out


func _weight(path: String) -> int:
	return FileAccess.get_file_as_bytes(path).size()
