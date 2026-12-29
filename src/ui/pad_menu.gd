extends Control
## Les écrans à la manette : un cadre doré passe d'un bouton à l'autre (croix ou stick
## gauche), A le presse, gauche et droite règlent une barre ou un choix, le stick droit fait
## défiler. Marche avec tous les écrans, sans rien leur demander : il regarde ce qui est
## affiché. Une saisie de texte ouvre pad_keyboard.gd.

const Controls := preload("res://src/player/controls.gd")
const Pad := preload("res://src/player/pad_rules.gd")
const MenuTheme := preload("res://src/ui/menu_theme.gd")
const PadKeyboard := preload("res://src/ui/pad_keyboard.gd")

const WAYS := {JOY_BUTTON_DPAD_UP: Vector2.UP, JOY_BUTTON_DPAD_DOWN: Vector2.DOWN,
		JOY_BUTTON_DPAD_LEFT: Vector2.LEFT, JOY_BUTTON_DPAD_RIGHT: Vector2.RIGHT}
const ASIDE := 2.5     ## s'écarter de la direction demandée coûte tant de fois la distance
const OFF_LINE := 300.0  ## ce que coûte de quitter la rangée ou la colonne, en pixels
const RING := 5.0      ## pixels autour du choix
const SLIDER_STEPS := 20.0 ## une barre se parcourt en autant d'appuis, au moins

## Peut-on choisir quelque chose ? La souris libre : un écran. (Les tests la remplacent.)
var free_pointer := func() -> bool: return Input.mouse_mode != Input.MOUSE_MODE_CAPTURED
var current: Control       ## ce que le cadre entoure ; null : rien encore
var keyboard := PadKeyboard.new()
var _way := Vector2.ZERO   ## direction tenue
var _wait := 0.0


func _init() -> void:
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	add_child(keyboard)


## Y a-t-il un écran où choisir ?
func active() -> bool:
	return Controls.pad_active and free_pointer.call() and not _choices().is_empty()


## Ce bouton est-il pour les menus en ce moment ?
func takes(button: int) -> bool:
	var ours := button in [Pad.ACCEPT, Pad.CANCEL] or WAYS.has(button) \
			or (button == Pad.ERASE and keyboard.visible)
	return ours and active()


## Rend vrai si l'écran doit recevoir « Échap ».
func press(button: int) -> bool:
	if keyboard.visible and button == Pad.ERASE:
		keyboard.erase()
	elif keyboard.visible and button == Pad.CANCEL:
		keyboard.close()
	elif button == Pad.CANCEL:
		return true
	elif button == Pad.ACCEPT:
		_accept()
	else:
		go(WAYS[button])
	return false


func advance(delta: float) -> void:
	if not Controls.pad_active or not free_pointer.call():
		current = null
		_way = Vector2.ZERO
	else:
		_repeat(delta)
		_scroll(delta)
		if not _usable(current):
			current = null
			_start()
	queue_redraw()


func _draw() -> void:
	if current == null:
		return
	var rect := _rect(current).grow(RING)
	draw_rect(rect.grow(2.0), MenuTheme.INK, false, 7.0)
	draw_rect(rect, MenuTheme.GOLD, false, 4.0)


## Direction tenue : un pas, une attente, puis des pas réguliers.
func _repeat(delta: float) -> void:
	var stick := Controls.pad_stick(true)
	var way := Vector2.ZERO
	if stick.length() > Pad.WAKE:
		way = Vector2(signf(stick.x), 0) if absf(stick.x) > absf(stick.y) else Vector2(0, signf(stick.y))
	var pushed := way != Vector2.ZERO # la croix fait son premier pas dans press()
	for button: int in WAYS:
		if Controls.pad_down(button):
			way = WAYS[button]
			pushed = false
	if way != _way:
		_way = way
		_wait = Pad.REPEAT.x
		if pushed:
			go(way)
		return
	_wait -= delta
	if way != Vector2.ZERO and _wait <= 0.0:
		_wait = Pad.REPEAT.y
		go(way)


func _scroll(delta: float) -> void:
	var push := Controls.pad_stick(false).y
	if push == 0.0:
		return
	var list := _scroll_of(current) if _usable(current) else null
	if list != null:
		list.scroll_vertical += roundi(push * Pad.SCROLL * delta)


# --- Choisir --------------------------------------------------------------------

## Déplace le choix, ou règle la barre choisie.
func go(way: Vector2) -> void:
	if not _usable(current):
		_start()
		return
	if way.y == 0.0 and _adjust(int(way.x)):
		return
	var from := _rect(current)
	var best: Control = null
	var least := INF
	for other in _choices():
		if other == current:
			continue
		var to := _rect(other)
		var gap := to.get_center() - from.get_center()
		var ahead := gap.dot(way)
		if ahead <= 1.0:
			continue
		# De bord à bord en travers : deux boutons de largeurs différentes restent alignés.
		var aside := maxf(maxf(to.position.x - from.end.x, from.position.x - to.end.x), 0.0) if way.x == 0.0 \
				else maxf(maxf(to.position.y - from.end.y, from.position.y - to.end.y), 0.0)
		if aside > ahead * 2.0: # presque pas dans cette direction
			continue
		var cost := ahead + aside * ASIDE + (OFF_LINE if aside > 0.0 else 0.0) \
				+ absf(gap.dot(Vector2(way.y, way.x))) * 0.1
		if cost < least:
			least = cost
			best = other
	if best != null:
		_choose(best)


func _choose(control: Control) -> void:
	current = control
	if control.focus_mode != Control.FOCUS_NONE and not (control is LineEdit or control is TextEdit):
		control.grab_focus() # l'effet propre à l'écran de départ
	# Une liste qui défile dans une autre : chacune montre celle qu'elle contient.
	var shown := control
	var parent := control.get_parent()
	while parent != null:
		if parent is ScrollContainer:
			parent.ensure_control_visible(shown)
			shown = parent
		parent = parent.get_parent()


## Premier choix d'un écran : celui qu'il met en avant, sinon le plus haut à gauche.
func _start() -> void:
	var choices := _choices()
	if choices.is_empty():
		return
	var focused := get_viewport().gui_get_focus_owner()
	if focused in choices:
		_choose(focused)
		return
	var best := choices[0]
	for other in choices:
		var a := _rect(other).position
		var b := _rect(best).position
		if a.y < b.y - 4.0 or (absf(a.y - b.y) <= 4.0 and a.x < b.x):
			best = other
	_choose(best)


func _accept() -> void:
	if not _usable(current):
		_start()
		return
	if current is LineEdit or current is TextEdit:
		keyboard.open(current)
		current = null
	elif current is OptionButton:
		_adjust(1)
	elif current is BaseButton:
		var button := current as BaseButton
		button.button_down.emit()
		if button.toggle_mode:
			button.button_pressed = not button.button_pressed
		button.pressed.emit()
		if is_instance_valid(button) and not button.is_queued_for_deletion():
			button.button_up.emit()


## Barre ou choix multiple : un cran. Rend faux pour les autres.
func _adjust(way: int) -> bool:
	if current is Slider:
		var bar := current as Slider
		var range_size := bar.max_value - bar.min_value
		bar.value += way * maxf(bar.step, range_size / SLIDER_STEPS)
		bar.drag_ended.emit(true)
		return true
	if current is OptionButton:
		var list := current as OptionButton
		if list.item_count > 0:
			var next := posmod(list.selected + way, list.item_count)
			list.select(next)
			list.item_selected.emit(next)
		return true
	return false


# --- Ce qui est à l'écran ---------------------------------------------------------

func _usable(control: Variant) -> bool:
	return is_instance_valid(control) and control in _choices()


static func _rect(control: Control) -> Rect2:
	return control.get_global_transform_with_canvas() * Rect2(Vector2.ZERO, control.size)


## Tout ce qu'on pourrait cliquer maintenant : affiché, permis, et pas sous un autre écran.
func _choices() -> Array[Control]:
	var out: Array[Control] = []
	if not is_inside_tree():
		return out
	var found: Array[Control] = []
	var walls: Array[Array] = [] # [hauteur, rang, écran qui arrête la souris]
	_collect(get_tree().root, 0, found, walls)
	var bounds := get_viewport_rect()
	for control in found:
		var rect := _rect(control)
		var scroll := _scroll_of(control)
		if scroll != null: # caché plus bas dans une liste : on jugera la liste
			rect = _rect(scroll)
		if not bounds.intersects(rect):
			continue
		var top: Array = [-INF, -1, null]
		var at := rect.get_center()
		for wall in walls:
			if (wall[0] > top[0] or (wall[0] == top[0] and wall[1] > top[1])) and _rect(wall[2]).has_point(at):
				top = wall
		var shown: Control = scroll if scroll != null else control
		if top[2] == null or top[2] == shown or shown.is_ancestor_of(top[2]) or top[2].is_ancestor_of(shown):
			out.append(control)
	return out


func _collect(node: Node, height: int, found: Array[Control], walls: Array[Array]) -> void:
	if node == self:
		if keyboard.visible:
			_collect(keyboard, height, found, walls)
		return
	if node is CanvasLayer:
		if not node.visible:
			return
		height = node.layer
	elif node is CanvasItem and not node.visible:
		return
	elif node is SubViewport or (node is Node3D and node.get_parent() is Node3D):
		return # le monde, sous la scène principale : pas d'écran là-dedans, et des milliers de nœuds
	if node is Control:
		if node.mouse_filter == Control.MOUSE_FILTER_STOP:
			walls.append([height, walls.size(), node])
		var button: bool = node is BaseButton and not node.disabled
		var field: bool = (node is LineEdit or node is TextEdit) and node.editable
		if button or field or (node is Slider and node.editable):
			found.append(node)
	for child in node.get_children():
		_collect(child, height, found, walls)


static func _scroll_of(control: Control) -> ScrollContainer:
	var parent := control.get_parent()
	while parent != null:
		if parent is ScrollContainer:
			return parent
		parent = parent.get_parent()
	return null
