extends Control
## Les pouvoirs à l'écran : le médaillon de celui qu'on porte, à côté des armes ; l'invite et
## la prière devant un autel ; l'annonce d'un pouvoir reçu, qui rejoint ensuite le médaillon.
## Loin d'un autel, rien ne reste au milieu de l'écran.
##
## Interface : show_state(me, altar) à chaque image ; gain(key) quand un pouvoir est reçu.

const PowerRules := preload("res://src/powers/power_rules.gd")
const Language := preload("res://src/text/language.gd")
const MenuTheme := preload("res://src/ui/menu_theme.gd")
const Controls := preload("res://src/player/controls.gd")
const Style := preload("res://src/ui/hud_style.gd")
const Arms := preload("res://src/ui/hud_arms.gd")
const Medal := preload("res://src/ui/power_medal.gd")
const Looks := preload("res://src/powers/power_looks.gd")

# --- Réglages (points, parts de la hauteur de l'écran, secondes) ---
const HELD_SIDE := 92.0
const HELD_GAP := 16.0             ## entre le médaillon et les cases d'arme
const CARD := {"height": 0.865, "side": 76.0, "gap": 18, "margin": Vector2(20, 12)}
const CUTS := {"held": 4, "altar": 5} ## arcs de l'anneau : à l'autel, un par pierre levée
const GIFT := {"height": 0.25, "side": 132.0, "come": 0.4, "stay": 3.2, "leave": 0.6, "from": 0.55}
const GIFT_VEIL := Vector2(620, 190) ## ombre douce derrière son nom

var held: Medal            ## le pouvoir porté, dans le coin
var card: PanelContainer   ## l'autel à portée

var _card_plate: StyleBoxFlat
var _card_medal: Medal
var _name: Label
var _hint: Label
var _key: Label
var _action: Label
var _gift: Medal           ## celui qu'on vient de recevoir
var _gift_text: VBoxContainer
var _gift_name: Label
var _gift_hint: Label
var _dashes: Array[Dash] = [] ## les traits de part et d'autre du titre
var _gift_time := -1.0     ## négatif : aucune annonce en cours
var _gift_worn := false    ## depuis, l'état du joueur a montré un pouvoir : le perdre finit l'annonce
var _was_waiting := false  ## la recharge courait à l'image d'avant


func _init() -> void:
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	held = Medal.new(HELD_SIDE, CUTS.held)
	held.visible = false
	add_child(held)
	held.set_anchors_preset(Control.PRESET_BOTTOM_RIGHT)
	held.offset_right = -Style.MARGIN - Arms.WIDTH - HELD_GAP
	held.offset_left = held.offset_right - HELD_SIDE
	held.offset_bottom = -Style.MARGIN - (Style.SLOT.y - HELD_SIDE) * 0.5
	held.offset_top = held.offset_bottom - HELD_SIDE
	_build_card()
	_build_gift()


func _build_card() -> void:
	_card_plate = Style.plate(Style.PLATE_ACTIVE, Color.WHITE, CARD.margin)
	card = MenuTheme.holder(_card_plate)
	card.visible = false
	add_child(card)
	card.anchor_left = 0.5
	card.anchor_right = 0.5
	card.anchor_top = CARD.height
	card.anchor_bottom = CARD.height
	card.grow_horizontal = Control.GROW_DIRECTION_BOTH
	card.grow_vertical = Control.GROW_DIRECTION_BOTH
	var row := HBoxContainer.new()
	row.mouse_filter = Control.MOUSE_FILTER_IGNORE
	row.add_theme_constant_override("separation", CARD.gap)
	card.add_child(row)
	_card_medal = Medal.new(CARD.side, CUTS.altar)
	row.add_child(_card_medal)
	var lines := _column(row)
	_name = _line(lines, 28, MenuTheme.TEXT, true)
	_hint = _line(lines, 19, MenuTheme.TEXT)
	var use := HBoxContainer.new()
	use.mouse_filter = Control.MOUSE_FILTER_IGNORE
	use.add_theme_constant_override("separation", 8)
	lines.add_child(use)
	_key = _line(use, 18, MenuTheme.TEXT, true)
	_key.add_theme_stylebox_override("normal", Style.key_cap())
	_action = _line(use, 19, MenuTheme.GOLD)


func _build_gift() -> void:
	_gift_text = _column(self)
	_gift_text.visible = false
	_gift_text.add_theme_constant_override("separation", 2)
	_gift_text.anchor_left = 0.5
	_gift_text.anchor_right = 0.5
	_gift_text.anchor_top = GIFT.height
	_gift_text.anchor_bottom = GIFT.height
	_gift_text.offset_top = float(GIFT.side) * 0.5 + 12.0
	_gift_text.grow_horizontal = Control.GROW_DIRECTION_BOTH
	var top := HBoxContainer.new()
	top.mouse_filter = Control.MOUSE_FILTER_IGNORE
	top.alignment = BoxContainer.ALIGNMENT_CENTER
	top.add_theme_constant_override("separation", 12)
	_gift_text.add_child(top)
	_dashes.append(Dash.new(false))
	top.add_child(_dashes[0])
	var title := _line(top, 19, MenuTheme.TEXT)
	title.text = "Pouvoir reçu"
	_dashes.append(Dash.new(true))
	top.add_child(_dashes[1])
	_gift_name = _line(_gift_text, 44, MenuTheme.TEXT, true)
	_gift_hint = _line(_gift_text, 21, MenuTheme.TEXT)
	for line: Label in [title, _gift_name, _gift_hint]:
		line.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_gift_text.draw.connect(_draw_veil)
	_gift = Medal.new(GIFT.side, CUTS.altar)
	_gift.visible = false
	_gift.pivot_offset = Vector2.ONE * float(GIFT.side) * 0.5
	add_child(_gift)


func _column(parent: Control) -> VBoxContainer:
	var box := VBoxContainer.new()
	box.mouse_filter = Control.MOUSE_FILTER_IGNORE
	box.add_theme_constant_override("separation", 0)
	parent.add_child(box)
	return box


func _line(parent: Control, font_size: int, color: Color, strong := false) -> Label:
	var label := Style.label(font_size, color, strong)
	parent.add_child(label)
	return label


## « altar » : pouvoir de l'autel à portée, "" sans autel.
func show_state(me: Dictionary, altar: String) -> void:
	_show_held(me)
	_show_altar(me, altar)


func _show_held(me: Dictionary) -> void:
	var key: String = me.get("power", "")
	held.visible = me.alive and key != ""
	if not held.visible:
		_was_waiting = false
		# En salle, l'annonce peut devancer d'un instant l'état qui la confirme.
		if _gift_worn or not me.alive:
			_gift_time = -1.0
		return
	_gift_worn = true
	var stats: Dictionary = PowerRules.POWERS[key]
	var wait: float = me.get("power_cd", 0.0)
	var lasting: float = me.get("sprint_left", 0.0)
	var share := 1.0
	var count := ""
	if lasting > 0.0:
		share = lasting / float(stats.get("seconds", lasting))
	elif wait > 0.0:
		share = clampf(1.0 - wait / maxf(stats.cooldown, wait), 0.0, 1.0)
		count = str(ceili(wait))
	var live: bool = lasting > 0.0 or (wait <= 0.0 and float(me.get("stamina", 0.0)) >= float(stats.cost))
	held.show_power(key, share, live, count, Controls.label("roll" if key == "dash" else "power"))
	if _was_waiting and wait <= 0.0:
		held.flash()
	_was_waiting = wait > 0.0


func _show_altar(me: Dictionary, altar: String) -> void:
	var key: String = me.get("power", "")
	var left: float = me.get("channel", -1.0)
	card.visible = me.alive and altar != "" and (altar != key or left >= 0.0)
	if not card.visible:
		return
	var stats: Dictionary = PowerRules.POWERS[altar]
	var whole: float = PowerRules.ALTAR.channel
	var praying := left >= 0.0
	_card_plate.border_color = Looks.tint(altar)
	_card_medal.show_power(altar, 1.0 - left / whole if praying else 0.0, true)
	_name.text = Language.t(stats.name)
	MenuTheme.tint(_name, Looks.ink(altar))
	_hint.text = Language.t(stats.hint)
	_key.visible = not praying
	_key.text = Controls.label("interact")
	if praying:
		_action.text = Language.t("L'autel répond… ne bougez pas")
	else:
		_action.text = Language.t("prier %d s sans bouger") % roundi(whole)
		if key != "":
			_action.text += "  ·  " + Language.t("remplace %s") % Language.t(PowerRules.POWERS[key].name)


## Un pouvoir vient d'être reçu : on le présente, puis il va prendre sa place dans le coin.
func gain(key: String) -> void:
	var stats: Dictionary = PowerRules.POWERS[key]
	_gift.show_power(key, 1.0, true)
	_gift.flash()
	_gift_name.text = Language.t(stats.name)
	MenuTheme.tint(_gift_name, Looks.ink(key))
	_gift_hint.text = Language.t(stats.hint)
	for dash in _dashes:
		dash.tint(Looks.ink(key))
	_gift_time = 0.0
	_gift_worn = false


func _process(delta: float) -> void:
	_gift.visible = _gift_time >= 0.0
	_gift_text.visible = _gift.visible
	if not _gift.visible:
		return
	_gift_time += delta
	var come := clampf(_gift_time / float(GIFT.come), 0.0, 1.0)
	var leave := clampf((_gift_time - float(GIFT.come) - float(GIFT.stay)) / float(GIFT.leave), 0.0, 1.0)
	var way := smoothstep(0.0, 1.0, leave)
	var centre := Vector2(size.x * 0.5, size.y * float(GIFT.height))
	_gift.position = centre.lerp(held.position + held.size * 0.5, way) - _gift.pivot_offset
	# Il arrive en dépassant un peu sa taille, puis se range à celle du médaillon.
	_gift.scale = Vector2.ONE * lerpf(lerpf(GIFT.from, 1.0, ease_back(come)), HELD_SIDE / float(GIFT.side), way)
	_gift.modulate.a = come
	_gift_text.modulate.a = come * (1.0 - clampf(leave * 2.0, 0.0, 1.0))
	if leave >= 1.0:
		_gift_time = -1.0
		held.flash()


## Une ombre sans bord derrière le nom : il se lit sur un ciel clair.
func _draw_veil() -> void:
	const RINGS := 24
	var centre := _gift_text.size * 0.5
	var points := PackedVector2Array([centre])
	var colors := PackedColorArray([Color(Style.VEIL, 0.62)])
	var fan := PackedInt32Array()
	for k in RINGS + 1:
		points.append(centre + Vector2.from_angle(TAU * k / RINGS) * GIFT_VEIL * 0.5)
		colors.append(Color(Style.VEIL, 0.0))
		if k > 0:
			fan.append_array([0, k, k + 1])
	RenderingServer.canvas_item_add_triangle_array(_gift_text.get_canvas_item(), fan, points, colors)


## Monte vers 1 en le dépassant un peu.
static func ease_back(t: float) -> float:
	const OVER := 1.9
	var back := t - 1.0
	return 1.0 + (OVER + 1.0) * back * back * back + OVER * back * back


## Un trait qui s'efface en s'éloignant du titre, un losange à son pied.
class Dash extends Control:
	const LONG := Vector2(110, 24)
	const GEM := 4.5
	var _color := Color.WHITE
	var _to_right := true

	func _init(to_right: bool) -> void:
		mouse_filter = Control.MOUSE_FILTER_IGNORE
		custom_minimum_size = LONG
		_to_right = to_right

	func tint(color: Color) -> void:
		_color = color
		queue_redraw()

	func _draw() -> void:
		var way := 1.0 if _to_right else -1.0
		var foot := Vector2(0.0 if _to_right else size.x, size.y * 0.5) + Vector2(GEM * way, 0.0)
		draw_colored_polygon(PackedVector2Array([foot + Vector2(-GEM, 0), foot + Vector2(0, -GEM),
				foot + Vector2(GEM, 0), foot + Vector2(0, GEM)]), _color)
		var start := foot + Vector2(way * GEM * 2.2, 0.0)
		var tip := foot + Vector2(way * (LONG.x - GEM * 2.0), 0.0)
		draw_polygon(PackedVector2Array([start + Vector2(0, -1.2), tip, start + Vector2(0, 1.2)]),
				PackedColorArray([_color, Color(_color, 0.0), _color]))
