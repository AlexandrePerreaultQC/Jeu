extends RefCounted
## Les commandes du jeu : une seule table (nom à l'écran, touches par défaut), les touches
## choisies (user://controls.json) et les actions Godot (InputMap) qui en découlent. Ajouter
## une commande, c'est ajouter une entrée à ACTIONS. Rien ici n'est envoyé au serveur.
##
## Une touche s'écrit en texte (ASCII) :
##   "k:87"      touche à cette PLACE du clavier (code QWERTY : Z en AZERTY, W en QWERTY) ;
##   "l:77"      touche qui porte cette LETTRE (ou à sa place QWERTY) : M reste M ;
##   "k:...:1"   touche de gauche seulement, ":2" de droite (Ctrl, Maj, Alt) ;
##   "m:1"       bouton de souris ; "m:side" : l'un ou l'autre bouton latéral ; "" : aucune.

const Rules := preload("res://src/game/rules.gd")
const LocalFile := preload("res://src/game/local_file.gd")
const SoundSettings := preload("res://src/audio/sound_settings.gd")
const TalkSettings := preload("res://src/dialogue/talk_settings.gd")
const Language := preload("res://src/text/language.gd")
const Pad := preload("res://src/player/pad_rules.gd")

const PATH := "user://controls.json"
const MAX_BYTES := 8192
const SLOTS := 2            ## deux touches par action
const PREFIX := "game_"     ## préfixe des actions Godot
const SIDE := "m:side"
## Fixes : libérer la souris ou fermer un écran, et ouvrir l'écran des commandes.
const CANCEL_KEY := KEY_ESCAPE
const MENU_KEY := KEY_F2
const MENU_LABEL := "F2"

## Groupes de l'écran, dans l'ordre.
const GROUPS := {"move": "Déplacement", "fight": "Combat et sac", "act": "Actions",
		"other": "Divers"}

## clé -> {name, group, keys}. Les soins (Rules.CONSUMABLES) s'ajoutent après « soigner ».
const ACTIONS := {
	"forward": {"name": "Avancer", "group": "move", "keys": [KEY_W, KEY_UP]},
	"back": {"name": "Reculer", "group": "move", "keys": [KEY_S, KEY_DOWN]},
	"left": {"name": "Aller à gauche", "group": "move", "keys": [KEY_A, KEY_LEFT]},
	"right": {"name": "Aller à droite", "group": "move", "keys": [KEY_D, KEY_RIGHT]},
	"jump": {"name": "Sauter (vol : monter)", "group": "move", "keys": [KEY_SPACE]},
	"run": {"name": "Courir, galoper", "group": "move", "keys": [KEY_SHIFT]},
	"crouch": {"name": "S'accroupir (vol : descendre)", "group": "move", "keys": [KEY_C]},
	"roll": {"name": "Rouler", "group": "move", "keys": ["left:%d" % KEY_CTRL, SIDE]},
	"power": {"name": "Utiliser le pouvoir", "group": "fight", "keys": [KEY_F]},
	"attack": {"name": "Attaquer, tirer", "group": "fight", "keys": ["m:1"]},
	"block": {"name": "Bloquer, viser", "group": "fight", "keys": ["m:2", KEY_V]},
	"swap": {"name": "Changer d'arme", "group": "fight", "keys": ["m:3", KEY_Q]},
	"slot1": {"name": "Première arme", "group": "fight", "keys": [KEY_1]},
	"slot2": {"name": "Seconde arme", "group": "fight", "keys": [KEY_2]},
	"heal": {"name": "Se soigner (au mieux)", "group": "fight", "keys": [KEY_H]},
	"drop": {"name": "Jeter (maintenu + chiffre)", "group": "fight", "keys": [KEY_G]},
	"interact": {"name": "Ramasser, ouvrir", "group": "act", "keys": [KEY_E]},
	"mount": {"name": "Monter à cheval, descendre", "group": "act", "keys": [KEY_E]},
	"trade": {"name": "Échanger avec un marchand", "group": "act", "keys": [KEY_T]},
	"ping": {"name": "Poser un repère d'équipe", "group": "act", "keys": [KEY_X]},
	"map": {"name": "Carte", "group": "other", "keys": ["letter:%d" % KEY_M]},
	"help": {"name": "Aide des touches", "group": "other", "keys": [KEY_F1]},
	"talk": {"name": "Paroles des habitants", "group": "other",
			"keys": ["letter:%d" % TalkSettings.KEY]},
	"mute": {"name": "Couper le son", "group": "other",
			"keys": ["letter:%d" % SoundSettings.MUTE_KEY]},
	"restart": {"name": "Nouvelle partie", "group": "other", "keys": ["letter:%d" % KEY_R]},
	"watch": {"name": "Mort : regarder, résultats", "group": "other", "keys": [KEY_V]},
	"fly": {"name": "Promenade : vol libre", "group": "other", "keys": [KEY_F]},
	"lesson_next": {"name": "Entraînement : passer", "group": "other",
			"keys": ["letter:%d" % KEY_N]},
	"lesson_previous": {"name": "Entraînement : précédente", "group": "other",
			"keys": ["letter:%d" % KEY_P]},
	"lesson_quit": {"name": "Entraînement : menu", "group": "other", "keys": [KEY_BACKSPACE]},
}
## Actions qui peuvent partager une touche sans conflit : le jeu choisit selon la situation.
const SHARED := [["interact", "mount"], ["block", "watch"], ["power", "fly"]]
const SUPPLY_PREFIX := "use_"
const SUPPLY_FIRST_KEY := KEY_3

const MOUSE_NAMES := {"m:1": "Clic gauche", "m:2": "Clic droit", "m:3": "Clic molette",
		"m:8": "Bouton latéral 1", "m:9": "Bouton latéral 2", "m:side": "Bouton latéral"}
const KEY_NAMES := {KEY_SPACE: "Espace", KEY_SHIFT: "Maj", KEY_CTRL: "Ctrl", KEY_ALT: "Alt",
		KEY_META: "Méta", KEY_ENTER: "Entrée", KEY_KP_ENTER: "Entrée (pavé)", KEY_TAB: "Tab",
		KEY_BACKSPACE: "⌫", KEY_DELETE: "Suppr", KEY_INSERT: "Inser", KEY_HOME: "Début",
		KEY_END: "Fin", KEY_PAGEUP: "Page haut", KEY_PAGEDOWN: "Page bas",
		KEY_CAPSLOCK: "Verr. maj", KEY_UP: "Flèche haut", KEY_DOWN: "Flèche bas",
		KEY_LEFT: "Flèche gauche", KEY_RIGHT: "Flèche droite"}
const SIDED := [KEY_SHIFT, KEY_CTRL, KEY_ALT, KEY_META] ## touches en double sur le clavier

static var revision := 0      ## augmente à chaque changement : les aides se réécrivent
static var _table := {}       ## ACTIONS et les soins, construite une fois
static var _bindings := {}    ## clé -> Array de SLOTS textes
## La manette (pad_rules.gd, tenue à jour par gamepad.gd). Ses boutons ne se choisissent pas.
static var pad_active := false ## on joue à la manette : les aides montrent ses boutons
static var pad_device := 0     ## la manette qui sert
static var pad_brand := "xbox"


static func _static_init() -> void:
	reset()


# --- La table -----------------------------------------------------------------

static func table() -> Dictionary:
	if _table.is_empty():
		for key: String in ACTIONS:
			_table[key] = ACTIONS[key]
			if key != "heal":
				continue
			var number := 0
			for kind: String in Rules.CONSUMABLES:
				_table[SUPPLY_PREFIX + kind] = {"group": "fight", "supply": kind,
						"name": "Soin : %s" % String(Rules.CONSUMABLES[kind].name).to_lower(),
						"keys": [SUPPLY_FIRST_KEY + number]}
				number += 1
	return _table


## Le nom d'une action dans la langue choisie. La table est bâtie avant le choix de la
## langue : on traduit ici, à l'usage.
static func action_name(action: String) -> String:
	var entry: Dictionary = table()[action]
	if entry.has("supply"):
		return Language.t("Soin : %s") % Language.t(Rules.CONSUMABLES[entry.supply].name).to_lower()
	return Language.t(entry.name)


## Les actions choisies par un chiffre, dans l'ordre : les deux armes puis les soins. Étal
## ouvert, la n-ième choisit le n-ième échange.
static func numbered() -> PackedStringArray:
	var out := PackedStringArray(["slot1", "slot2"])
	for kind: String in Rules.CONSUMABLES:
		out.append(SUPPLY_PREFIX + kind)
	return out


static func defaults(action: String) -> Array:
	var out := []
	for entry: Variant in table()[action].keys:
		var code := ""
		if typeof(entry) == TYPE_INT:
			code = "k:%d" % entry
		elif String(entry).begins_with("letter:"):
			code = "l:" + String(entry).substr(7)
		elif String(entry).begins_with("left:"):
			code = "k:%s:1" % String(entry).substr(5)
		else:
			code = entry
		out.append(code)
	while out.size() < SLOTS:
		out.append("")
	return out


static func binding(action: String, slot: int) -> String:
	return _bindings[action][slot]


# --- Changer ------------------------------------------------------------------

## Toutes les touches par défaut.
static func reset() -> void:
	_bindings = {}
	for action: String in table():
		_bindings[action] = defaults(action)
	_apply()


## Donne cette touche à l'action. Qui l'avait reçoit en échange l'ancienne (ou rien).
## Rend les clés des actions ainsi modifiées.
static func assign(action: String, slot: int, code: String) -> PackedStringArray:
	var old: String = _bindings[action][slot]
	var moved := PackedStringArray()
	if code != "":
		# La même touche dans l'autre case de l'action : on les échange.
		for k in SLOTS:
			if k != slot and overlap(_bindings[action][k], code):
				_bindings[action][k] = old
		for other: String in table():
			if other == action or may_share(action, other):
				continue
			for k in SLOTS:
				if overlap(_bindings[other][k], code):
					# L'ancienne touche ne revient que si personne d'incompatible ne la porte
					# (« ramasser » et « monter » se partagent E).
					var free := old != "" and not _held_against(other, old, action, slot)
					_bindings[other][k] = old if free else ""
					if not other in moved:
						moved.append(other)
	_bindings[action][slot] = code
	_apply()
	return moved


## Une action incompatible avec celle-ci (ou elle-même) a-t-elle déjà cette touche ?
## La case en cours de changement ne compte pas.
static func _held_against(action: String, code: String, changing: String, slot: int) -> bool:
	for a: String in table():
		if a != action and may_share(a, action):
			continue
		for k in SLOTS:
			if (a != changing or k != slot) and overlap(_bindings[a][k], code):
				return true
	return false


static func may_share(a: String, b: String) -> bool:
	return SHARED.any(func(pair: Array) -> bool: return a in pair and b in pair)


## Les autres actions qui réagiraient aussi à l'une des touches de celle-ci.
static func conflicts(action: String) -> PackedStringArray:
	var out := PackedStringArray()
	for other: String in table():
		if other != action and not may_share(action, other) and share_key(action, other):
			out.append(other)
	return out


## Les deux actions ont-elles une touche commune ?
static func share_key(a: String, b: String) -> bool:
	return _bindings[a].any(func(x: String) -> bool: return _bindings[b].any(
			func(y: String) -> bool: return overlap(x, y)))


## Deux touches qu'un même appui déclencherait.
static func overlap(a: String, b: String) -> bool:
	if a == "" or b == "":
		return false
	var first := a.split(":")
	var second := b.split(":")
	if (first[0] == "m") != (second[0] == "m"):
		return false
	if first[0] == "m":
		var sides := ["8", "9"]
		return a == b or (a == SIDE and second[1] in sides) or (b == SIDE and first[1] in sides)
	var side_a := first[2].to_int() if first.size() > 2 else 0
	var side_b := second[2].to_int() if second.size() > 2 else 0
	if side_a != 0 and side_b != 0 and side_a != side_b:
		return false
	var x := first[1].to_int()
	var y := second[1].to_int()
	if x == y:
		return true
	# Une lettre et une place : la même touche si la place porte cette lettre ici.
	return (first[0] == "l" and second[0] == "k" and _printed(y) == x) \
			or (first[0] == "k" and second[0] == "l" and _printed(x) == y)


## Le texte d'une touche ou d'un bouton appuyé ; "" s'il ne peut pas être choisi.
static func code_of(event: InputEvent) -> String:
	if event is InputEventMouseButton:
		var code := "m:%d" % event.button_index
		return code if MOUSE_NAMES.has(code) else ""
	if not event is InputEventKey:
		return ""
	var place: int = event.physical_keycode
	var code := "k:%d" % place
	if place == 0:
		code = "l:%d" % event.keycode
	elif place in SIDED and event.location != KEY_LOCATION_UNSPECIFIED:
		code += ":%d" % event.location
	return code if is_valid(code) else ""


static func is_valid(code: Variant) -> bool:
	if typeof(code) != TYPE_STRING:
		return false
	if code == "" or MOUSE_NAMES.has(code):
		return true
	var parts: PackedStringArray = String(code).split(":")
	if parts.size() < 2 or parts.size() > 3 or not parts[0] in ["k", "l"] \
			or not parts[1].is_valid_int() or (parts.size() == 3 and not parts[2] in ["1", "2"]):
		return false
	var key := parts[1].to_int()
	return key > 0 and key <= KEY_CODE_MASK and not key in [CANCEL_KEY, MENU_KEY] \
			and OS.get_keycode_string(key) != ""


# --- Fichier --------------------------------------------------------------------

## Fichier absent ou abîmé : les touches par défaut. Une entrée illisible garde la sienne.
static func load_saved(path := PATH) -> void:
	var saved := LocalFile.read(path, MAX_BYTES)
	reset()
	for action: String in table():
		var codes: Variant = saved.get(action)
		if typeof(codes) == TYPE_ARRAY and codes.size() == SLOTS and codes.all(is_valid):
			_bindings[action] = codes.duplicate()
	_apply()


static func save(path := PATH) -> void:
	LocalFile.write(path, _bindings)


# --- Lire le clavier et la souris ---------------------------------------------

## Cet évènement est-il un appui (sans répétition) sur une touche de l'action ?
static func hit(event: InputEvent, action: String) -> bool:
	if event is InputEventJoypadButton:
		return event.pressed and _pad_means(action, event.button_index)
	return (event is InputEventKey or event is InputEventMouseButton) and event.pressed \
			and not event.is_echo() and event.is_action(PREFIX + action)


## Une touche de l'action est-elle tenue ?
static func held(action: String) -> bool:
	return Input.is_action_pressed(PREFIX + action) or pad_held(action)


# --- Manette ------------------------------------------------------------------

static func pad_held(action: String) -> bool:
	if not pad_active or not Pad.BUTTONS.has(action):
		return false
	var bound: Variant = Pad.BUTTONS[action]
	var button: int = bound[1] if bound is Array else bound
	return pad_down(button) and _pad_means(action, button)


static func pad_down(button: int) -> bool:
	return Input.is_joy_button_pressed(pad_device, button as JoyButton)


## Ce bouton vaut-il cette action, MODIFIER tenu ou non ?
static func _pad_means(action: String, button: int) -> bool:
	var bound: Variant = Pad.BUTTONS.get(action, -1)
	var modified := button != Pad.MODIFIER and pad_down(Pad.MODIFIER)
	if bound is Array:
		return modified and bound[1] == button
	if bound != button:
		return false
	# MODIFIER tenu, une autre action a pris ce bouton.
	return not modified or not Pad.BUTTONS.values().any(func(other: Variant) -> bool:
			return other is Array and other[1] == button)


## Un stick, mis en forme ; rien si l'on joue au clavier.
static func pad_stick(left: bool, curve := 1.0) -> Vector2:
	if not pad_active:
		return Vector2.ZERO
	return Pad.shape(Vector2(
			Input.get_joy_axis(pad_device, JOY_AXIS_LEFT_X if left else JOY_AXIS_RIGHT_X),
			Input.get_joy_axis(pad_device, JOY_AXIS_LEFT_Y if left else JOY_AXIS_RIGHT_Y)), curve)


## Passe de la manette au clavier, ou l'inverse : les aides se réécrivent.
static func use_pad(on: bool, device := 0, brand := "xbox") -> void:
	if on == pad_active and (not on or (device == pad_device and brand == pad_brand)):
		return
	pad_active = on
	if on:
		pad_device = device
		pad_brand = brand
	revision += 1


static func pad_name(button: int) -> String:
	return Language.t(Pad.name_of(button, pad_brand))


## Le bouton de l'action : « LB », « RB + Y » ; « — » s'il n'y en a pas.
static func pad_label(action: String) -> String:
	if not Pad.BUTTONS.has(action):
		return "—"
	var bound: Variant = Pad.BUTTONS[action]
	return "%s + %s" % [pad_name(bound[0]), pad_name(bound[1])] if bound is Array else pad_name(bound)


## Étal ouvert : l'échange que choisit cet appui, -1 pour aucun.
static func deal_hit(event: InputEvent) -> int:
	if event is InputEventJoypadButton:
		return Pad.DEALS.find(event.button_index) if event.pressed else -1
	var keys := numbered()
	for k in keys.size():
		if hit(event, keys[k]):
			return k
	return -1


static func deal_label(k: int) -> String:
	return pad_name(Pad.DEALS[k]) if pad_active else label(numbered()[k])


static func _apply() -> void:
	revision += 1
	for action: String in _bindings:
		var name := PREFIX + action
		if InputMap.has_action(name):
			InputMap.action_erase_events(name)
		else:
			InputMap.add_action(name)
		for code: String in _bindings[action]:
			for event in _events(code):
				InputMap.action_add_event(name, event)


static func _events(code: String) -> Array[InputEvent]:
	var out: Array[InputEvent] = []
	if code == "":
		return out
	var parts := code.split(":")
	if parts[0] == "m":
		for index: int in ([8, 9] if code == SIDE else [parts[1].to_int()]):
			var button := InputEventMouseButton.new()
			button.button_index = index as MouseButton
			button.device = -1 # tous les périphériques
			out.append(button)
		return out
	var key := parts[1].to_int() as Key
	var place := InputEventKey.new()
	place.physical_keycode = key
	out.append(place)
	if parts[0] == "l":
		var letter := InputEventKey.new()
		letter.keycode = key
		out.append(letter)
	for event: InputEventKey in out:
		event.device = -1
		if parts.size() > 2:
			event.location = parts[2].to_int() as KeyLocation
	return out


# --- Noms à l'écran -----------------------------------------------------------

## La lettre gravée à cette place sur le clavier du joueur.
static func _printed(place: int) -> int:
	if DisplayServer.get_name() == "headless":
		return place
	var key := DisplayServer.keyboard_get_keycode_from_physical(place as Key)
	return key if key != KEY_NONE else place


static func code_name(code: String) -> String:
	if code == "":
		return "—"
	if MOUSE_NAMES.has(code):
		return Language.t(MOUSE_NAMES[code])
	var parts := code.split(":")
	var key := parts[1].to_int()
	if parts[0] == "k":
		key = _printed(key)
	var text: String = Language.t(KEY_NAMES[key]) if KEY_NAMES.has(key) \
			else OS.get_keycode_string(key)
	if parts.size() > 2:
		var right := parts[2] == "2"
		if key == KEY_SHIFT:
			text = Language.t("Maj droite") if right else Language.t("Maj gauche")
		else:
			text = (Language.t("%s droit") if right else Language.t("%s gauche")) % text
	return text


## La touche principale de l'action, pour les aides.
static func label(action: String) -> String:
	if pad_active:
		return pad_label(action)
	for code: String in _bindings[action]:
		if code != "":
			return code_name(code)
	return "—"


## Comme label(), en un signe pour les touches fléchées de la manette.
static func short_label(action: String) -> String:
	return Pad.SIGNS.get(Pad.BUTTONS.get(action), label(action)) if pad_active else label(action)


## Toutes les touches de l'action : « Clic droit ou V ».
static func labels(action: String) -> String:
	if pad_active:
		return pad_label(action)
	var names := PackedStringArray()
	for code: String in _bindings[action]:
		if code != "":
			names.append(code_name(code))
	return "—" if names.is_empty() else Language.t(" ou ").join(names)


## Les quatre touches de marche : « Z Q S D ».
static func walk_keys() -> String:
	if pad_active:
		return Language.t(Pad.WALK)
	return " ".join(PackedStringArray(["forward", "left", "back", "right"].map(label)))


## Ce qui ouvre l'écran des commandes.
static func menu_label() -> String:
	return pad_name(Pad.MENU) if pad_active else MENU_LABEL


## Remplace dans un texte {action} par sa touche, {action+} par toutes ses touches et
## {walk} par les touches de marche, {deal1} par le choix du premier échange, {menu}.
static func fill(text: String) -> String:
	var values := {"walk": walk_keys(), "deal1": deal_label(0), "menu": menu_label()}
	for action: String in table():
		values[action] = label(action)
		values[action + "+"] = labels(action)
	return text.format(values)
