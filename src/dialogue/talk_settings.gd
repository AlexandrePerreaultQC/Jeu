extends RefCounted
## Réglage des paroles, gardé dans user://. Aucun nœud.

const Language := preload("res://src/text/language.gd")
const LocalFile := preload("res://src/game/local_file.gd")

const PATH := "user://talk.json"
const MAX_BYTES := 256
const KEY := KEY_B ## change de réglage, en partie ; même place en AZERTY et en QWERTY
const MODES := {
	"all": {"name": "bulles et voix", "bubbles": true, "voice": true},
	"text": {"name": "bulles seules", "bubbles": true, "voice": false},
	"off": {"name": "coupées", "bubbles": false, "voice": false},
}
const DEFAULT := "all"


static func clean(raw: Variant) -> String:
	return raw if typeof(raw) == TYPE_STRING and MODES.has(raw) else DEFAULT


static func next(mode: String) -> String:
	var keys: Array = MODES.keys()
	return keys[(keys.find(clean(mode)) + 1) % keys.size()]


static func label(mode: String) -> String:
	return Language.t("Paroles des habitants : ") + Language.t(MODES[clean(mode)].name)


static func load_choice(path := PATH) -> String:
	return clean(LocalFile.read(path, MAX_BYTES).get("mode"))


static func save_choice(mode: String, path := PATH) -> void:
	LocalFile.write(path, {"mode": clean(mode)})
