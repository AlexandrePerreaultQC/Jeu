extends RefCounted
## Sensibilité de la souris choisie par le joueur, gardée dans user://souris.json. Aucun nœud.

const LocalFile := preload("res://src/game/local_file.gd")

const PATH := "user://souris.json"
const MAX_BYTES := 256
const TURN := 0.0025         ## rad par point de souris, à 100 %
const DEFAULT := 100         ## %
const RANGE := Vector2i(10, 400)
const STEP := 5

static var percent := DEFAULT ## celle de maintenant, lue par player.gd


static func clean(value: Variant) -> int:
	return clampi(roundi(value), RANGE.x, RANGE.y) if LocalFile.is_count(value) else DEFAULT


## De combien tourne la caméra (rad) pour ce mouvement de la souris.
static func turn(motion: Vector2) -> Vector2:
	return motion * TURN * percent / 100.0


static func load_saved(path := PATH) -> void:
	percent = clean(LocalFile.read(path, MAX_BYTES).get("sensibilite"))


static func save(path := PATH) -> void:
	LocalFile.write(path, {"sensibilite": percent})
