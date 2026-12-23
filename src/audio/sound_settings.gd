extends RefCounted
## Volumes choisis par le joueur : bus audio et fichier user://. Aucun nœud.

const LocalFile := preload("res://src/game/local_file.gd")

const PATH := "user://sound.json"
const MAX_BYTES := 4096
const EFFECTS := "Effets"
const AMBIENCE := "Ambiance"

## Réglage -> {bus, nom à l'écran, valeur de départ (0 à 1)}.
const SLIDERS := {
	"master": {"bus": "Master", "name": "Général", "value": 0.8},
	"effects": {"bus": EFFECTS, "name": "Effets", "value": 1.0},
	"ambience": {"bus": AMBIENCE, "name": "Ambiance", "value": 0.8},
}


static func defaults() -> Dictionary:
	var values := {"muted": false}
	for key: String in SLIDERS:
		values[key] = SLIDERS[key].value
	return values


## Des valeurs sûres, quoi qu'on reçoive.
static func clean(raw: Dictionary) -> Dictionary:
	var values := defaults()
	for key: String in SLIDERS:
		var found: Variant = raw.get(key)
		if LocalFile.is_count(found):
			values[key] = minf(found, 1.0)
	if typeof(raw.get("muted")) == TYPE_BOOL:
		values.muted = raw.muted
	return values


static func load_settings(path := PATH) -> Dictionary:
	return clean(LocalFile.read(path, MAX_BYTES))


static func save_settings(values: Dictionary, path := PATH) -> void:
	LocalFile.write(path, clean(values))


## Crée les bus des effets et de l'ambiance, s'ils n'existent pas.
static func ensure_buses() -> void:
	for key: String in SLIDERS:
		var bus: String = SLIDERS[key].bus
		if AudioServer.get_bus_index(bus) >= 0:
			continue
		AudioServer.add_bus()
		var index := AudioServer.bus_count - 1
		AudioServer.set_bus_name(index, bus)
		AudioServer.set_bus_send(index, "Master")


static func apply(values: Dictionary) -> void:
	ensure_buses()
	var safe := clean(values)
	for key: String in SLIDERS:
		var index := AudioServer.get_bus_index(SLIDERS[key].bus)
		var value: float = safe[key]
		AudioServer.set_bus_volume_db(index, linear_to_db(maxf(value, 0.0001)))
		AudioServer.set_bus_mute(index, value <= 0.0 or (key == "master" and safe.muted))
