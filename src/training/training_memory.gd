extends RefCounted
## Se souvient que le jeu a déjà été lancé : au tout premier lancement, l'écran de départ
## met l'entraînement en avant. Aucun nœud.

const LocalFile := preload("res://src/game/local_file.gd")

const PATH := "user://entrainement.json"
const MAX_BYTES := 1000


static func seen(path := PATH) -> bool:
	return LocalFile.read(path, MAX_BYTES).get("seen", false) == true


static func mark_seen(path := PATH) -> void:
	LocalFile.write(path, {"seen": true})
