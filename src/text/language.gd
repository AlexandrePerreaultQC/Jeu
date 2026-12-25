extends RefCounted
## Langue du jeu (docs/langues.md). Le français est écrit dans le code et sert de clé ;
## une autre langue est une suite de tables « français -> traduction » (src/text/en/).
## Un texte sans traduction reste en français. Aucun nœud.
##
## Un texte fixe donné tel quel à un Label ou à un Button est traduit par Godot tout seul.
## Un texte composé (« Vie : %d ») passe par t() avant d'être rempli :
##     label.text = Language.t("Vie : %d") % vie
## Le serveur n'envoie jamais de phrase, seulement des clés : chacun lit dans sa langue.

const LocalFile := preload("res://src/game/local_file.gd")

const PATH := "user://language.json"
const MAX_BYTES := 1024
const DEFAULT := "fr" ## la langue du code

## Ajouter une langue = ajouter une entrée. « decimal » : le signe des nombres à virgule.
const LANGUAGES := {
	"fr": {"name": "Français", "decimal": ",", "tables": []},
	"en": {"name": "English", "decimal": ".", "tables": [
		preload("res://src/text/en/interface.gd"),
		preload("res://src/text/en/reseau.gd"),
		preload("res://src/text/en/jeu.gd"),
		preload("res://src/text/en/entrainement.gd"),
		preload("res://src/text/en/paroles.gd"),
	]},
}

static var current := DEFAULT
static var chosen := false ## déjà lue du disque ou de la ligne de commande (main.gd)
static var _loaded: Translation


## Le texte dans la langue choisie.
static func t(french: String) -> String:
	return french if french == "" else String(TranslationServer.translate(french))


## 1.5 -> « 1,5 » en français, « 1.5 » en anglais.
static func decimal(value: float, digits := 1) -> String:
	return String.num(value, digits).pad_decimals(digits).replace(".", LANGUAGES[current].decimal)


## Change la langue. Les écrans déjà construits gardent leurs textes composés.
static func apply(key: String) -> void:
	current = clean(key)
	if _loaded != null:
		TranslationServer.remove_translation(_loaded)
		_loaded = null
	var words := table(current)
	if not words.is_empty():
		_loaded = Translation.new()
		_loaded.locale = current
		for french: String in words:
			_loaded.add_message(french, words[french])
		TranslationServer.add_translation(_loaded)
	TranslationServer.set_locale(current)


## Toutes les traductions d'une langue.
static func table(key: String) -> Dictionary:
	var words := {}
	for source: GDScript in LANGUAGES[key].tables:
		words.merge(source.TEXTS)
	return words


static func clean(key: Variant) -> String:
	return key if typeof(key) == TYPE_STRING and LANGUAGES.has(key) else DEFAULT


## La langue qui suit, dans l'ordre de LANGUAGES.
static func next(key: String) -> String:
	var keys := LANGUAGES.keys()
	return keys[(keys.find(clean(key)) + 1) % keys.size()]


static func load_choice(path := PATH) -> String:
	return clean(LocalFile.read(path, MAX_BYTES).get("language"))


static func save_choice(key: String, path := PATH) -> void:
	LocalFile.write(path, {"language": clean(key)})
