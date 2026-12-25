extends PanelContainer
## Haut centre, sous la boussole : survivants et chrono en gros, puis une ligne pour la
## brume, une pour les portes du château, et l'avis de recherche. hud.gd lit status.

const MenuTheme := preload("res://src/ui/menu_theme.gd")
const Icons := preload("res://src/ui/icons.gd")
const Rules := preload("res://src/game/rules.gd")
const MatchSettings := preload("res://src/game/match_settings.gd")
const Language := preload("res://src/text/language.gd")

const WIDTH := 520.0 ## au moins : le bloc ne change pas de largeur à chaque seconde

var status: Label
var wanted: Label
var _rows: Array[Control] = [] ## cachées à l'entraînement
var _mist_label: Label
var _edge_label: Label
var _gates_label: Label
var _mist_icon: Icons.Icon
var _gates_icon: Icons.Icon


func _init() -> void:
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_theme_stylebox_override("panel", MenuTheme.panel(Color(MenuTheme.EDGE, 0.7),
			MenuTheme.GAME_PANEL, Vector2(14, 4)))
	var column := VBoxContainer.new()
	column.add_theme_constant_override("separation", 0)
	add_child(column)
	var head := _row(column, 8)
	head.add_child(Icons.Icon.new("survivors", 26.0, MenuTheme.GOLD))
	status = MenuTheme.label(28)
	head.add_child(status)
	var mist := _row(column, 6)
	_mist_icon = Icons.Icon.new("mist", 20.0, MenuTheme.MIST)
	mist.add_child(_mist_icon)
	_mist_label = MenuTheme.label(17, MenuTheme.MIST)
	mist.add_child(_mist_label)
	_edge_label = MenuTheme.label(17)
	mist.add_child(_edge_label)
	var gates := _row(column, 6)
	_gates_icon = Icons.Icon.new("gate_closed", 18.0, MenuTheme.FADED)
	gates.add_child(_gates_icon)
	_gates_label = MenuTheme.label(15)
	gates.add_child(_gates_label)
	_rows = [head, mist, gates]
	wanted = MenuTheme.label(18, MenuTheme.DANGER)
	wanted.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	wanted.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	wanted.custom_minimum_size.x = WIDTH
	wanted.visible = false
	column.add_child(wanted)


func _row(parent: Control, separation: int) -> HBoxContainer:
	var row := HBoxContainer.new()
	row.mouse_filter = Control.MOUSE_FILTER_IGNORE
	row.alignment = BoxContainer.ALIGNMENT_CENTER
	row.add_theme_constant_override("separation", separation)
	parent.add_child(row)
	return row


## training : ni compteurs ni brume, seulement l'avis de recherche.
func show_match(client: RefCounted, from_centre: float, training: bool, clock: Callable) -> void:
	wanted.visible = client.me.get("wanted", false)
	if wanted.visible:
		wanted.text = Language.t("RECHERCHÉ — sans nouveau crime, les gardes vous oublient dans %s") \
				% clock.call(client.me.get("wanted_left", 0.0))
	status.visible = not training
	for row in _rows:
		row.visible = not training
	visible = not training or wanted.visible
	if training:
		return
	var rules: Dictionary = Rules.MODES[client.mode]
	status.text = Language.t("%s : %d    %s") % [Language.t(rules.left),
			client.alive if rules.team_size == 1 else client.teams, clock.call(floorf(client.time))]
	var mist: Dictionary = client.mist
	var line: String
	var truce := MatchSettings.value(client.settings, "truce")
	if client.time < truce:
		line = Language.t("Trêve : %d s — aucun dégât entre combattants") % ceili(truce - client.time)
	elif mist.shrinking:
		line = Language.t("La brume avance — encore %s") % clock.call(mist.left)
	elif mist.left > 0.0:
		line = Language.t("Brume immobile — prochaine phase dans %s") % clock.call(mist.left)
	else:
		line = Language.t("La brume a tout recouvert")
	_mist_label.text = line
	var out: float = from_centre - float(mist.radius)
	if out > 0.0:
		# Dans la brume, l'alerte prend toute la ligne, en rouge.
		_edge_label.text = Language.t("DANS LA BRUME — zone sûre à %d m (%d PV/s)") \
				% [ceili(out), roundi(mist.damage)]
		MenuTheme.tint(_edge_label, MenuTheme.DANGER)
		_mist_label.visible = false
		_mist_icon.set_icon("mist", MenuTheme.DANGER)
	else:
		_edge_label.text = "· " + Language.t("Bord de la brume à %d m") % floori(-out)
		MenuTheme.tint(_edge_label, MenuTheme.TEXT)
		_mist_label.visible = true
		_mist_icon.set_icon("mist", MenuTheme.MIST)
	if client.gates_open:
		_gates_label.text = Language.t("Portes du château : OUVERTES")
		MenuTheme.tint(_gates_label, MenuTheme.GOLD)
		_gates_icon.set_icon("gate", MenuTheme.GOLD)
	else:
		var survivors := Rules.gate_survivors(client.settings)
		var at: String = clock.call(Rules.gate_after(client.settings))
		_gates_label.text = Language.t("Portes fermées — ouverture à %s de jeu") % at if survivors <= 0 \
				else Language.t("Portes fermées — ouverture à %d survivants ou à %s de jeu") % [survivors, at]
		MenuTheme.tint(_gates_label, MenuTheme.TEXT)
		_gates_icon.set_icon("gate_closed", MenuTheme.FADED)
