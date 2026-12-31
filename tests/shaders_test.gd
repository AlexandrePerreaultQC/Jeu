extends SceneTree
## Les pièges qu'une vraie carte graphique montre et que le rendu du nuage cache (docs/beaute.md).
## godot --headless --path . -s tests/shaders_test.gd

const FOLDERS := ["res://shaders", "res://src"]
const KINDS := ["gdshader", "gdshaderinc", "gd"]
const NEVER := "textureGrad("                              ## murs étirés autour de la caméra
const BEFORE_DISCARD := ["texture(", "dFdx(", "dFdy(", "fwidth("] ## faussés chez les voisins d'un point jeté

var _checks := 0
var _failures := 0


func _initialize() -> void:
	for folder: String in FOLDERS:
		_scan(folder)
	_expect(_checks > 40, "les fichiers sont bien lus")
	print("RÉSUMÉ shaders : %d vérification(s), %d échec(s)" % [_checks, _failures])
	quit(1 if _failures > 0 else 0)


func _scan(folder: String) -> void:
	for name in DirAccess.get_files_at(folder):
		if name.get_extension() in KINDS:
			_check("%s/%s" % [folder, name])
	for name in DirAccess.get_directories_at(folder):
		_scan("%s/%s" % [folder, name])


func _check(path: String) -> void:
	var code := ""
	for line in FileAccess.get_file_as_string(path).split("\n"):
		code += line.get_slice("//", 0) + "\n"
	_expect(not NEVER in code, "%s : pas de textureGrad" % path)
	var thrown := code.find("discard;")
	if thrown < 0:
		return
	var rest := code.substr(thrown)
	for word: String in BEFORE_DISCARD:
		_expect(not word in rest, "%s : rien ne lit une image après un point jeté (%s)" % [path, word])


func _expect(ok: bool, what: String) -> void:
	_checks += 1
	if not ok:
		_failures += 1
		print("ÉCHEC : " + what)
