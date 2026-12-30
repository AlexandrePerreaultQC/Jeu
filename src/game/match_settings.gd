extends RefCounted
## Réglages d'une partie, modifiables sans toucher au code (docs/reglages.md).
## Une entrée de SETTINGS = un réglage : sa clé, ses bornes, sa ligne sur la page. Aucun
## état : les valeurs d'une partie voyagent dans un Dictionary, porté par IslandData.settings.
## Tout est en nombres entiers ; avec les défauts, le jeu est celui d'origine.

const LocalFile := preload("res://src/game/local_file.gd")
const BotLevels := preload("res://src/bots/bot_levels.gd")

const FILE_NAME := "reglages.json"
const MAX_BYTES := 4096

## unit : texte après la valeur ; choices : noms des valeurs 0, 1, 2… (liste au lieu d'un
## curseur). « players » ne dépasse pas Rules.FIGHTERS (50 départs sur les plages).
const SETTINGS: Array[Dictionary] = [
	{"key": "map_size", "name": "Taille de la carte", "help": "Rayon de l'île (100 % : environ 2 km).",
			"min": 90, "max": 100, "step": 5, "default": 100, "unit": " %"},
	{"key": "players", "name": "Nombre de joueurs", "help": "Bots compris. Les places sans humain sont des bots.",
			"min": 2, "max": 50, "step": 1, "default": 50, "unit": ""},
	{"key": "bot_level", "name": "Niveau des bots",
			"help": "Classée : votre cote bouge, les autres réglages reviennent à l'origine.",
			"min": 0, "max": BotLevels.RANKED, "step": 1, "default": BotLevels.BY_ELO, "unit": "",
			"choices": ["Facile", "Normal", "Difficile", "Selon ma cote", "Partie classée"]},
	{"key": "bot_skill", "name": "Habileté des bots", "help": "Garde, roulade et parade des bots.",
			"min": 0, "max": 100, "step": 5, "default": 50, "unit": ""},
	{"key": "bot_damage", "name": "Dégâts des bots sur les joueurs", "help": "Part des coups d'un bot qui vous atteint.",
			"min": 10, "max": 150, "step": 5, "default": 60, "unit": " %"},
	{"key": "damage", "name": "Dégâts", "help": "Tous les coups et flèches (pas la brume).",
			"min": 25, "max": 300, "step": 5, "default": 100, "unit": " %"},
	{"key": "loot", "name": "Butin au sol", "help": "Objets des villages et du donjon (pas les coffres).",
			"min": 25, "max": 300, "step": 25, "default": 100, "unit": " %"},
	{"key": "animals", "name": "Animaux sauvages", "help": "Lapins, cerfs, sangliers, loups, ours.",
			"min": 0, "max": 200, "step": 25, "default": 100, "unit": " %"},
	{"key": "horses", "name": "Chevaux", "help": "Chevaux à monter.",
			"min": 0, "max": 300, "step": 25, "default": 100, "unit": " %"},
	{"key": "villagers", "name": "Villageois", "help": "Habitants et marchands des villages.",
			"min": 0, "max": 200, "step": 25, "default": 100, "unit": " %"},
	{"key": "guards", "name": "Gardes des villages", "help": "Miliciens et soldats (pas la garde du château).",
			"min": 0, "max": 200, "step": 25, "default": 100, "unit": " %"},
	{"key": "truce", "name": "Trêve au départ", "help": "Aucun dégât entre combattants.",
			"min": 0, "max": 120, "step": 5, "default": 15, "unit": " s"},
	{"key": "mist_delay", "name": "Délai avant la brume", "help": "Temps avant qu'elle commence à avancer.",
			"min": 30, "max": 600, "step": 30, "default": 180, "unit": " s"},
	{"key": "mist_pace", "name": "Durée de la brume", "help": "Plus haut : elle avance plus lentement.",
			"min": 50, "max": 300, "step": 10, "default": 100, "unit": " %"},
	{"key": "mist_damage", "name": "Dégâts de la brume", "help": "0 % : la brume ne blesse pas.",
			"min": 0, "max": 300, "step": 25, "default": 100, "unit": " %"},
	{"key": "day_minutes", "name": "Durée d'un jour", "help": "Jour et nuit complets.",
			"min": 2, "max": 60, "step": 1, "default": 14, "unit": " min"},
	{"key": "weather", "name": "Météo", "help": "Au hasard, ou la même toute la partie.",
			"min": 0, "max": 5, "step": 1, "default": 0, "unit": "",
			"choices": ["Au hasard", "Clair", "Nuages", "Pluie", "Averse", "Brouillard"]},
	{"key": "powers", "name": "Autels de brume", "help": "Des autels qui donnent un pouvoir.",
			"min": 0, "max": 1, "step": 1, "default": 1, "unit": "", "choices": ["Non", "Oui"]},
	{"key": "golem", "name": "Météorite", "help": "Une météorite tombe en milieu de partie ; un boss en sort.",
			"min": 0, "max": 1, "step": 1, "default": 1, "unit": "", "choices": ["Non", "Oui"]},
	{"key": "convoy", "name": "Convoi", "help": "Une charrette à attaquer, une fois par partie.",
			"min": 0, "max": 1, "step": 1, "default": 1, "unit": "", "choices": ["Non", "Oui"]},
	{"key": "convoy_time", "name": "Départ du convoi", "help": "Temps après le début (à 30 s près).",
			"min": 60, "max": 900, "step": 30, "default": 240, "unit": " s"},
]


static func defaults() -> Dictionary:
	var out := {}
	for entry in SETTINGS:
		out[entry.key] = int(entry.default)
	return out


## Toutes les clés, chacune un entier dans ses bornes. Ce qui arrive d'un fichier ou du
## réseau passe par ici : type faux ou clé absente -> défaut, clé inconnue -> ignorée.
static func clean(raw: Variant) -> Dictionary:
	var out := defaults()
	if typeof(raw) != TYPE_DICTIONARY:
		return out
	for entry in SETTINGS:
		var value: Variant = raw.get(entry.key)
		if (typeof(value) != TYPE_INT and typeof(value) != TYPE_FLOAT) or is_nan(value):
			continue
		var bounded := clampf(value, entry.min, entry.max)
		var steps := roundi((bounded - entry.min) / float(entry.step))
		out[entry.key] = mini(int(entry.min) + steps * int(entry.step), int(entry.max))
	# Partie classée : les réglages d'origine pour tous, sinon la cote ne voudrait rien dire.
	if out.bot_level == BotLevels.RANKED:
		out = defaults()
		out.bot_level = BotLevels.RANKED
		return out
	# Des curseurs retouchés sans niveau (ancien fichier) : ils gardent leur effet.
	if not raw.has("bot_level") and (out.bot_skill != defaults().bot_skill
			or out.bot_damage != defaults().bot_damage):
		out.bot_level = BotLevels.NORMAL
	# Un fichier qui ne donne que le niveau : ses curseurs suivent.
	var preset := level_preset(out.bot_level)
	for key: String in preset:
		if not raw.has(key):
			out[key] = preset[key]
	return out


## Les curseurs que met le choix d'un niveau.
static func level_preset(level: int) -> Dictionary:
	if level >= BotLevels.LEVELS.size():
		return {} # la cote décide
	var chosen: Dictionary = BotLevels.LEVELS[level]
	return {"bot_skill": int(chosen.skill), "bot_damage": int(chosen.damage)}


static func value(settings: Dictionary, key: String) -> int:
	if settings.has(key):
		return settings[key]
	return defaults()[key]


## Un réglage en pourcentage, en facteur (100 -> 1.0).
static func factor(settings: Dictionary, key: String) -> float:
	return value(settings, key) / 100.0


# --- Fichier ------------------------------------------------------------------

## Le fichier à côté du jeu, s'il y en a un, passe avant celui du dossier de l'utilisateur.
static func beside_path() -> String:
	return OS.get_executable_path().get_base_dir().path_join(FILE_NAME)


static func user_path() -> String:
	return "user://" + FILE_NAME


## Le fichier lu et écrit. Un fichier abîmé à côté du jeu est ignoré.
static func active_path(beside := beside_path(), user := user_path()) -> String:
	return beside if not LocalFile.read(beside, MAX_BYTES).is_empty() else user


static func load_settings(beside := beside_path(), user := user_path()) -> Dictionary:
	return clean(LocalFile.read(active_path(beside, user), MAX_BYTES))


## Une ligne par réglage, pour le modifier à la main.
static func save(settings: Dictionary, path: String) -> bool:
	var file := FileAccess.open(path, FileAccess.WRITE)
	if file == null:
		return false
	return file.store_string(JSON.stringify(clean(settings), "\t", false) + "\n")
