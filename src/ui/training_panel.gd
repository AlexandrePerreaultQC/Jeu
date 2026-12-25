extends CanvasLayer
## L'écran de l'entraînement : la leçon en cours en haut à gauche, la réussite, un repère
## vers ce qu'il faut atteindre, et le message de fin. Lit la leçon sur le serveur local ;
## ne demande que passer, revenir, recommencer ou partir.

const Language := preload("res://src/text/language.gd")
const Controls := preload("res://src/player/controls.gd")
const SoundSettings := preload("res://src/audio/sound_settings.gd")
const TrainingServer := preload("res://src/training/training_server.gd")
const ModeMenu := preload("res://src/ui/mode_menu.gd")
const Hud := preload("res://src/ui/hud.gd")
const MenuTheme := preload("res://src/ui/menu_theme.gd")
const Lessons := preload("res://src/training/lessons.gd")

signal quit_requested
signal mode_chosen(mode: String)

const WIDTH := 350.0
const END_DELAY := 1.0     ## secondes avant que 1 et 2 choisissent un mode
## Le repère reste dans ces marges, loin des barres et de la boussole.
const MARGIN_SIDE := 60.0
const MARGIN_TOP := 130.0
const MARGIN_BOTTOM := 250.0
const CLEAR_CENTRE := 70.0 ## il ne passe pas sur le viseur
## Hauteur du repère au-dessus de ce qu'il désigne (m).
const LIFT := {"dummy": 2.4, "merchant": 2.4, "horse": 2.4, "chest": 0.7, "loot": 0.8,
		"cover": 1.6, "point": 1.6}

var _keyed: Array = [] ## [bouton, texte avec {action}]
var _controls_seen := -1
var _server: TrainingServer
var _player: Node3D
var _state := {}
var _panel: PanelContainer
var _style: StyleBoxFlat
var _count: Label
var _title: Label
var _text: Label
var _keys: Label
var _goals: Label
var _note: Label
var _success: Label
var _marker: Control
var _end: ColorRect
var _sound: AudioStreamPlayer
var _successes := 0


func setup(server: TrainingServer, player: Node3D) -> void:
	_server = server
	_player = player
	layer = 3
	_marker = Control.new()
	_marker.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_marker.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	_marker.draw.connect(_draw_marker)
	add_child(_marker)
	_build_panel()
	_success = _label(self, 46, MenuTheme.DONE)
	_success.text = "Réussi !"
	_success.visible = false
	_success.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_success.set_anchors_and_offsets_preset(Control.PRESET_CENTER)
	_success.grow_horizontal = Control.GROW_DIRECTION_BOTH
	_success.offset_top = -200.0
	_success.offset_bottom = -140.0
	_build_end()
	_sound = AudioStreamPlayer.new()
	_sound.bus = SoundSettings.EFFECTS
	_sound.stream = Hud.ding(880.0, 0.5, 6.0)
	_sound.volume_db = -8.0
	add_child(_sound)


func _label(parent: Node, size: int, color := MenuTheme.TEXT) -> Label:
	var label := Label.new()
	label.mouse_filter = Control.MOUSE_FILTER_IGNORE
	label.add_theme_font_size_override("font_size", size)
	label.add_theme_color_override("font_color", color)
	label.add_theme_color_override("font_outline_color", Color(0, 0, 0, 0.85))
	label.add_theme_constant_override("outline_size", 5)
	parent.add_child(label)
	return label


func _wrapped(parent: Node, size: int, color := MenuTheme.TEXT) -> Label:
	var label := _label(parent, size, color)
	label.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	label.custom_minimum_size = Vector2(WIDTH, 0)
	return label


func _button(parent: Node, text: String, size: int, action: Callable) -> Button:
	var button := Button.new()
	button.text = text
	button.add_theme_font_size_override("font_size", size)
	button.focus_mode = Control.FOCUS_NONE # la barre d'espace ne doit rien choisir
	button.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	button.pressed.connect(action)
	parent.add_child(button)
	return button


func _build_panel() -> void:
	_panel = PanelContainer.new()
	_panel.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_style = StyleBoxFlat.new()
	_style.bg_color = MenuTheme.GAME_PANEL
	_style.set_content_margin_all(12)
	_style.set_border_width_all(3)
	_style.set_corner_radius_all(8)
	_style.corner_detail = 1
	_panel.add_theme_stylebox_override("panel", _style)
	_panel.position = Vector2(16, 16)
	add_child(_panel)
	var box := VBoxContainer.new()
	box.mouse_filter = Control.MOUSE_FILTER_IGNORE
	box.add_theme_constant_override("separation", 6)
	_panel.add_child(box)
	_count = _label(box, 20, MenuTheme.GOLD)
	_title = _wrapped(box, 25)
	_text = _wrapped(box, 17)
	_keys = _wrapped(box, 17, MenuTheme.GOLD)
	_goals = _wrapped(box, 18)
	_note = _wrapped(box, 17, MenuTheme.DANGER)
	var buttons := GridContainer.new() # à la souris (Échap la libère) ou au clavier
	buttons.mouse_filter = Control.MOUSE_FILTER_IGNORE
	buttons.columns = 2
	box.add_child(buttons)
	for spec: Array in [["{lesson_previous} · Précédente", _previous], ["{lesson_next} · Passer", _skip],
			["{restart} · Recommencer", _restart], ["{lesson_quit} · Menu", quit_requested.emit]]:
		_keyed.append([_button(buttons, "", 14, spec[1]), spec[0]])


func _build_end() -> void:
	_end = ColorRect.new()
	_end.color = Color(MenuTheme.BACK, 0.66)
	_end.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	_end.visible = false
	add_child(_end)
	var centre := CenterContainer.new()
	centre.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	_end.add_child(centre)
	var box := VBoxContainer.new()
	box.add_theme_constant_override("separation", 22)
	centre.add_child(box)
	var course: Dictionary = Lessons.COURSES[_server.course_key]
	for line: Array in [[course.done, 60, MenuTheme.DONE], [course.farewell, 26, MenuTheme.TEXT]]:
		var label := _label(box, line[1], line[2])
		label.text = line[0]
		label.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	var choice := ModeMenu.new()
	choice.delay = END_DELAY
	box.add_child(choice)
	var next: Array = course.next.map(func(key: String) -> Array:
		return [Lessons.COURSES[key].mode, Lessons.COURSES[key].menu])
	choice.setup(26, 320.0, true, next)
	choice.chosen.connect(mode_chosen.emit)
	var more := HBoxContainer.new()
	more.alignment = BoxContainer.ALIGNMENT_CENTER
	more.add_theme_constant_override("separation", 16)
	box.add_child(more)
	for spec: Array in [["{lesson_previous} · Revoir la dernière leçon", _previous],
			["{lesson_quit} · Menu principal", quit_requested.emit]]:
		var button := _button(more, "", 20, spec[1])
		button.size_flags_horizontal = Control.SIZE_SHRINK_CENTER
		_keyed.append([button, spec[0]])
	_show_buttons()


## Les boutons disent leur touche, telle qu'elle est choisie.
func _show_buttons() -> void:
	if _controls_seen == Controls.revision:
		return
	_controls_seen = Controls.revision
	for entry: Array in _keyed:
		(entry[0] as Button).text = Controls.fill(Language.t(entry[1]))


func _skip() -> void:
	_server.skip()


func _previous() -> void:
	_server.previous()


func _restart() -> void:
	_server.restart()


func _unhandled_input(event: InputEvent) -> void:
	var actions := {"lesson_next": _skip, "lesson_previous": _previous,
			"lesson_quit": quit_requested.emit}
	for action: String in actions:
		if Controls.hit(event, action):
			get_viewport().set_input_as_handled() # avant : partir retire ce nœud
			actions[action].call()
			return


func _process(_delta: float) -> void:
	if _server == null or not is_instance_valid(_player):
		return
	_state = _server.lesson_state()
	var finished: bool = _state.finished
	if finished != _end.visible: # à l'écran de fin, les boutons ; en le quittant, la vue
		Input.mouse_mode = Input.MOUSE_MODE_VISIBLE if finished else Input.MOUSE_MODE_CAPTURED
	_end.visible = finished
	_panel.visible = not finished
	_success.visible = _state.done
	if _state.successes > _successes:
		_sound.play()
	_successes = _state.successes
	_marker.queue_redraw()
	if finished:
		return
	_count.text = Language.t("Leçon %d sur %d") % [_state.index + 1, _state.count]
	_title.text = Language.t(_state.title)
	_text.text = Language.t(_state.text)
	if not _state.goals.is_empty(): # une carte de texte garde une phrase par ligne
		_text.text = _text.text.replace("\n", " ")
	_keys.text = Language.t("Touches : ") + Controls.fill(Language.t(_state.keys))
	_show_buttons()
	var lines := PackedStringArray()
	for goal: Array in _state.goals:
		var reached: bool = goal[1] >= float(goal[2]) - 0.001
		lines.append(Language.t("%s %s : %d / %d") % ["✔" if reached else "•", Language.t(goal[0]),
				floori(goal[1] + 0.001), ceili(goal[2])])
	_goals.text = "\n".join(lines)
	_goals.visible = not lines.is_empty()
	_note.text = Language.t(_state.note)
	_note.visible = _state.note != ""
	_style.border_color = MenuTheme.DONE if _state.done else Color(MenuTheme.GOLD, 0.35)
	_panel.reset_size() # le panneau se resserre quand le texte raccourcit


## Un losange au-dessus de la cible, avec la distance ; au bord de l'écran, une flèche
## montre de quel côté se tourner.
func _draw_marker() -> void:
	var at: Variant = _state.get("mark")
	var camera := get_viewport().get_camera_3d()
	if at == null or camera == null or _end.visible:
		return
	var target: Vector3 = at
	target.y += LIFT.get(_server.lesson_kind(), 1.6)
	var size := _marker.size
	var centre := size * 0.5
	var safe := Rect2(MARGIN_SIDE, MARGIN_TOP, size.x - MARGIN_SIDE * 2.0,
			size.y - MARGIN_TOP - MARGIN_BOTTOM)
	var seen := camera.global_transform.affine_inverse() * target
	var point := camera.unproject_position(target) if seen.z < 0.0 else Vector2.ZERO
	var outside := seen.z >= 0.0 or not safe.has_point(point)
	var toward := Vector2.DOWN
	if seen.z >= 0.0: # derrière : on indique le côté le plus court
		point = Vector2(safe.end.x if seen.x >= 0.0 else safe.position.x, centre.y + 80.0)
		toward = Vector2(signf(seen.x) if seen.x != 0.0 else 1.0, 0.0)
	elif outside:
		toward = (point - centre).normalized()
		point = point.clamp(safe.position, safe.end)
	if absf(point.x - centre.x) < CLEAR_CENTRE and absf(point.y - centre.y) < CLEAR_CENTRE:
		point.y = centre.y - CLEAR_CENTRE
	var under := _panel.get_rect().grow(24.0)
	if _panel.visible and under.has_point(point):
		point.x = under.end.x
	var side := toward.orthogonal()
	var shape := PackedVector2Array([point + toward * 14.0, point + side * 10.0,
			point - toward * 10.0, point - side * 10.0]) if outside else PackedVector2Array([
			point + Vector2(0, 14), point + Vector2(10, 0), point + Vector2(0, -14), point + Vector2(-10, 0)])
	_marker.draw_colored_polygon(shape, MenuTheme.GOLD)
	_marker.draw_polyline(shape + PackedVector2Array([shape[0]]), Color.BLACK, 2.0, true)
	var text := "%d m" % roundi(_player.global_position.distance_to(at))
	var font := ThemeDB.fallback_font
	var where := point + Vector2(-font.get_string_size(text, HORIZONTAL_ALIGNMENT_LEFT, -1, 17).x * 0.5, -20.0)
	_marker.draw_string_outline(font, where, text, HORIZONTAL_ALIGNMENT_LEFT, -1, 17, 5, Color(0, 0, 0, 0.85))
	_marker.draw_string(font, where, text, HORIZONTAL_ALIGNMENT_LEFT, -1, 17, MenuTheme.TEXT)
