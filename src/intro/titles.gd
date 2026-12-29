extends Control
## Ce qui s'écrit sur la vidéo d'intro : la phrase du plan, le titre et « Échap : passer ».
## Posé par-dessus l'image, jamais filmé : il suit donc la langue du joueur.

const Film := preload("res://src/intro/film.gd")
const MainMenu := preload("res://src/ui/main_menu.gd")
const MenuTheme := preload("res://src/ui/menu_theme.gd")

const SKIP_KEYS: Array[Key] = [KEY_ESCAPE, KEY_ENTER, KEY_SPACE]
const POP := 0.35   ## le titre saute à l'écran, en secondes

var _caption := MenuTheme.label(34, MenuTheme.TEXT, 10)
var _title: Control


func _init() -> void:
	set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	_caption.set_anchors_and_offsets_preset(Control.PRESET_BOTTOM_WIDE)
	_caption.offset_top = -160
	_caption.offset_bottom = -92
	_caption.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	add_child(_caption)
	add_child(skip_label())
	var centre := CenterContainer.new()
	centre.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	centre.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(centre)
	_title = MainMenu.title(1.7)
	centre.add_child(_title)
	for line: Label in _title.get_children():
		line.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_title.visible = false


## « Échap : passer », en bas à droite.
static func skip_label() -> Label:
	var made := MenuTheme.label(16, MenuTheme.FADED)
	made.text = "Échap : passer"
	made.set_anchors_and_offsets_preset(Control.PRESET_BOTTOM_WIDE)
	made.offset_top = -46
	made.offset_right = -40
	made.horizontal_alignment = HORIZONTAL_ALIGNMENT_RIGHT
	return made


## Cet évènement passe-t-il la vidéo ?
static func skips(event: InputEvent) -> bool:
	return (event is InputEventKey and event.pressed and event.keycode in SKIP_KEYS) \
			or ((event is InputEventJoypadButton or event is InputEventMouseButton) and event.pressed)


## t : secondes depuis le début du plan.
func pose(shot: Dictionary, t: float) -> void:
	var left := float(shot.seconds) - t
	_caption.text = shot.get("caption", "")
	_caption.modulate.a = clampf(minf(t, left) / Film.CAPTION_SECONDS, 0.0, 1.0)
	var since := t - float(shot.get("title", INF))
	_title.visible = since > 0.0 and left > Film.IRIS_SECONDS
	if _title.visible:
		_title.pivot_offset = _title.size * 0.5
		var k := minf(since / POP, 1.0)
		_title.scale = Vector2.ONE * (k + 0.25 * sin(k * PI)) # dépasse, puis revient
