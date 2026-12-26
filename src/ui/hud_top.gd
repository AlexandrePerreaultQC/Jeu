extends VBoxContainer
## Haut droite, sous la mini-carte : survivants, éliminations et chrono, puis la brume, les
## portes du château et l'avis de recherche, sur un voile léger. hud.gd lit status et wanted.

const MenuTheme := preload("res://src/ui/menu_theme.gd")
const Style := preload("res://src/ui/hud_style.gd")
const Icons := preload("res://src/ui/icons.gd")
const Rules := preload("res://src/game/rules.gd")
const MatchSettings := preload("res://src/game/match_settings.gd")
const Language := preload("res://src/text/language.gd")

var status: Label ## survivants (ou équipes) restants
var wanted: Label
var _rows: Array[Control] = [] ## cachées à l'entraînement
var _kills: Label
var _time: Label
var _mist_label: Label
var _edge_label: Label
var _gates_label: Label
var _mist_icon: Icons.Icon


func _init() -> void:
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	custom_minimum_size.x = Style.TOP_WIDTH
	add_theme_constant_override("separation", 2)
	var head := _row(self, 8)
	head.add_child(Icons.Icon.new("survivors", 24.0))
	status = Style.label(32, MenuTheme.TEXT, true)
	head.add_child(status)
	_gap(head)
	head.add_child(Icons.Icon.new("kills", 22.0))
	_kills = Style.label(32, MenuTheme.TEXT, true)
	head.add_child(_kills)
	_gap(head)
	_time = Style.label(24)
	head.add_child(_time)
	var mist := _row(self, 6)
	_mist_icon = Icons.Icon.new("mist", 18.0, MenuTheme.MIST)
	mist.add_child(_mist_icon)
	_mist_label = Style.label(19, MenuTheme.MIST)
	mist.add_child(_mist_label)
	_edge_label = _line(18, MenuTheme.TEXT)
	_gates_label = _line(17, MenuTheme.FADED)
	_rows = [head, mist, _edge_label, _gates_label]
	wanted = _line(19, MenuTheme.DANGER)
	wanted.visible = false


## Voile léger : sans lui le texte se perd sur les murs clairs.
func _draw() -> void:
	draw_style_box(Style.plate(Style.VEIL), Rect2(Vector2(-10, -2), size + Vector2(18, 8)))


func _row(parent: Control, separation: int) -> HBoxContainer:
	var row := HBoxContainer.new()
	row.mouse_filter = Control.MOUSE_FILTER_IGNORE
	row.alignment = BoxContainer.ALIGNMENT_END
	row.add_theme_constant_override("separation", separation)
	parent.add_child(row)
	return row


func _gap(row: Control) -> void:
	var space := Control.new()
	space.mouse_filter = Control.MOUSE_FILTER_IGNORE
	space.custom_minimum_size.x = 8
	row.add_child(space)


func _line(font_size: int, color: Color) -> Label:
	var label := Style.label(font_size, color)
	label.horizontal_alignment = HORIZONTAL_ALIGNMENT_RIGHT
	label.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	label.custom_minimum_size.x = Style.TOP_WIDTH
	add_child(label)
	return label


## training : ni compteurs ni brume, seulement l'avis de recherche.
func show_match(client: RefCounted, from_centre: float, training: bool, clock: Callable) -> void:
	wanted.visible = client.me.get("wanted", false)
	if wanted.visible:
		wanted.text = Language.t("RECHERCHÉ — sans nouveau crime, les gardes vous oublient dans %s") \
				% clock.call(client.me.get("wanted_left", 0.0))
	for row in _rows:
		row.visible = not training
	visible = not training or wanted.visible
	if training:
		return
	var rules: Dictionary = Rules.MODES[client.mode]
	status.text = str(client.alive if rules.team_size == 1 else client.teams)
	_kills.text = str(client.me.get("kills", 0))
	_time.text = clock.call(floorf(client.time))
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
		# Dans la brume, l'alerte remplace la ligne, en rouge.
		_edge_label.text = Language.t("DANS LA BRUME — zone sûre à %d m (%d PV/s)") \
				% [ceili(out), roundi(mist.damage)]
		MenuTheme.tint(_edge_label, MenuTheme.DANGER)
		_mist_label.visible = false
		_mist_icon.set_icon("mist", MenuTheme.DANGER)
	else:
		_edge_label.text = Language.t("Bord de la brume à %d m") % floori(-out)
		MenuTheme.tint(_edge_label, MenuTheme.TEXT)
		_mist_label.visible = true
		_mist_icon.set_icon("mist", MenuTheme.MIST)
	if client.gates_open:
		_gates_label.text = Language.t("Portes du château : OUVERTES")
		MenuTheme.tint(_gates_label, MenuTheme.GOLD)
	else:
		var survivors := Rules.gate_survivors(client.settings)
		var at: String = clock.call(Rules.gate_after(client.settings))
		_gates_label.text = Language.t("Portes fermées — ouverture à %s de jeu") % at if survivors <= 0 \
				else Language.t("Portes fermées — ouverture à %d survivants ou à %s de jeu") % [survivors, at]
		MenuTheme.tint(_gates_label, MenuTheme.FADED)
		_gates_label.visible = client.time < Style.GATES_SECONDS
