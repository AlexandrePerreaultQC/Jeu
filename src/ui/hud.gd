extends CanvasLayer
## Affichage en jeu : zone, distance au château, numéro d'île, touches et carte (M).

const IslandData := preload("res://src/world/island_data.gd")
const HELP_SECONDS := 12.0
const HELP := "ZQSD / WASD ou flèches : marcher — Maj : courir — Espace : sauter\n" \
		+ "Souris : regarder — molette : distance — Échap : libérer la souris\n" \
		+ "M : carte — F : vol libre (Espace : monter, C : descendre) — R : nouvelle île"

var _data: IslandData
var _player: Node3D
var _info: Label
var _help: Label
var _map_root: Control
var _map: TextureRect
var _marker: Polygon2D
var _age := 0.0


## `map` peut être null si la vue de l'île n'est pas disponible.
func setup(data: IslandData, player: Node3D, map: Image) -> void:
	_data = data
	_player = player
	_info = _label(22)
	_info.position = Vector2(20, 16)
	add_child(_info)
	_help = _label(18)
	_help.text = HELP
	_help.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_help.set_anchors_and_offsets_preset(Control.PRESET_CENTER_BOTTOM)
	_help.grow_horizontal = Control.GROW_DIRECTION_BOTH
	_help.grow_vertical = Control.GROW_DIRECTION_BEGIN
	_help.position.y -= 20
	add_child(_help)
	_build_map(map)
	move_child(_help, -1) # le rappel des touches reste lisible par-dessus la carte


func _label(font_size: int) -> Label:
	var label := Label.new()
	label.mouse_filter = Control.MOUSE_FILTER_IGNORE
	label.add_theme_font_size_override("font_size", font_size)
	label.add_theme_color_override("font_outline_color", Color(0, 0, 0, 0.85))
	label.add_theme_constant_override("outline_size", 6)
	return label


func _build_map(map: Image) -> void:
	_map_root = ColorRect.new()
	(_map_root as ColorRect).color = Color(0, 0, 0, 0.6)
	_map_root.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_map_root.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	_map_root.visible = false
	add_child(_map_root)
	if map == null:
		var missing := _label(24)
		missing.text = "Carte indisponible"
		missing.set_anchors_and_offsets_preset(Control.PRESET_CENTER)
		_map_root.add_child(missing)
		return
	_map = TextureRect.new()
	_map.texture = ImageTexture.create_from_image(map)
	_map.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	_map.stretch_mode = TextureRect.STRETCH_SCALE
	_map.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_map_root.add_child(_map)
	_marker = Polygon2D.new()
	# Flèche pointant vers le haut (nord, -Z).
	_marker.polygon = PackedVector2Array([Vector2(0, -13), Vector2(9, 10),
			Vector2(0, 5), Vector2(-9, 10)])
	_marker.color = Color(1.0, 0.92, 0.2)
	var outline := Line2D.new()
	outline.points = _marker.polygon
	outline.closed = true
	outline.width = 2.0
	outline.default_color = Color.BLACK
	_marker.add_child(outline)
	_map.add_child(_marker)


func _unhandled_input(event: InputEvent) -> void:
	# M selon le caractère ou la position, pour AZERTY comme QWERTY.
	if event is InputEventKey and event.pressed and not event.echo \
			and (event.keycode == KEY_M or event.physical_keycode == KEY_M):
		_map_root.visible = not _map_root.visible


func _process(delta: float) -> void:
	if _data == null or not is_instance_valid(_player):
		return
	_age += delta
	_help.modulate.a = clampf(HELP_SECONDS - _age, 0.0, 1.0)
	var p := _player.global_position
	var text := "%s\nChâteau : %d m\nÎle n° %d" % [_data.zone_name(p.x, p.z),
			roundi(Vector2(p.x, p.z).length()), _data.seed_value]
	if _player.flying:
		text += "\nVol libre"
	elif _player.swimming:
		text += "\nÀ la nage"
	_info.text = text
	if _map_root.visible and _map != null:
		var view := _map_root.size
		# Tant que le rappel des touches est affiché, la carte lui laisse le bas de l'écran.
		var reserved := _help.size.y + 20.0 if _help.modulate.a > 0.0 else 0.0
		var side := minf(view.x, view.y - reserved) - 60.0
		_map.size = Vector2(side, side)
		_map.position = (view - Vector2(side, side + reserved)) * 0.5
		var rel := (Vector2(p.x, p.z) + Vector2.ONE * IslandData.HALF) / (IslandData.HALF * 2.0)
		_marker.position = rel * side
		_marker.rotation = -float(_player.heading)
