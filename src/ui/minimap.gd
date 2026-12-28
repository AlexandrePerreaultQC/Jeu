extends Control
## Mini-carte ronde en haut à droite : le nord en haut, moi au centre. La même image que la
## grande carte (M), avec la brume, le prochain cercle, les alliés, les repères et le château.

const Style := preload("res://src/ui/hud_style.gd")
const MenuTheme := preload("res://src/ui/menu_theme.gd")
const Rules := preload("res://src/game/rules.gd")
const PingRules := preload("res://src/game/ping_rules.gd")
const IslandData := preload("res://src/world/island_data.gd")
const MapMarks := preload("res://src/ui/map_marks.gd")

const SIDES := 64
const MOVE := 0.6  ## mètres : en deçà, rien n'est redessiné
const TURN := 0.03 ## radians

var texture: Texture2D
var _client: RefCounted
var _data: IslandData
var _at := Vector2.ZERO
var _heading := 0.0
var _shown := []


func _init() -> void:
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	custom_minimum_size = Vector2.ONE * Style.MAP_SIZE
	size = custom_minimum_size
	texture_repeat = CanvasItem.TEXTURE_REPEAT_DISABLED


func setup(map: Image, client: RefCounted, data: IslandData = null) -> void:
	_data = data
	texture = ImageTexture.create_from_image(map) if map != null else null
	_client = client
	visible = texture != null


func point(pos: Vector3, heading: float) -> void:
	_at = Vector2(pos.x, pos.z)
	_heading = heading
	var now := [(_at / MOVE).round(), snappedf(heading, TURN)]
	if _client != null:
		now.append(snappedf(float(_client.mist.get("radius", 0.0)), 1.0))
		now.append(_client.pings.size())
		for mate: Dictionary in _client.allies.values():
			now.append((Vector2(mate.pos.x, mate.pos.z) / 2.0).round())
	if now != _shown:
		_shown = now
		queue_redraw()


## Où tombe un point de l'île (x, z) sur la mini-carte ; hors du rond s'il est trop loin.
func place(world: Vector2) -> Vector2:
	return size * 0.5 + (world - _at) * (size.x * 0.5 / Style.MAP_RANGE)


func _draw() -> void:
	if texture == null:
		return
	var centre := size * 0.5
	var radius := size.x * 0.5
	var points := PackedVector2Array()
	var uvs := PackedVector2Array()
	for k in SIDES:
		var way := Vector2.from_angle(k * TAU / SIDES)
		points.append(centre + way * radius)
		var world := _at + way * Style.MAP_RANGE
		uvs.append((world + Vector2.ONE * IslandData.HALF) / (IslandData.HALF * 2.0))
	draw_colored_polygon(points, Color.WHITE, uvs, texture)
	if _data != null:
		MapMarks.doors(self, _data, place, func(at: Vector2) -> bool: return at.distance_to(centre) < radius - 8.0)
	if _client != null:
		if not _client.mist.is_empty():
			_ring(float(_client.mist.radius), MenuTheme.MIST, 3.0)
			_ring(float(_client.mist.next_radius), Color(1, 1, 1, 0.8), 1.5)
		for mate: Dictionary in _client.allies.values():
			if mate.alive:
				_dot(place(Vector2(mate.pos.x, mate.pos.z)), Rules.ALLY_COLOR)
		for mark: Dictionary in _client.pings:
			_dot(place(Vector2(mark.pos.x, mark.pos.z)), PingRules.COLOR)
	# Le château (centre de l'île), retenu au bord quand il est loin.
	var castle := centre + (place(Vector2.ZERO) - centre).limit_length(radius - 9.0)
	var diamond := PackedVector2Array([castle + Vector2(0, -8), castle + Vector2(7, 0),
			castle + Vector2(0, 8), castle + Vector2(-7, 0)])
	draw_colored_polygon(diamond, MenuTheme.GOLD)
	draw_polyline(diamond + PackedVector2Array([diamond[0]]), Color.BLACK, 1.5, true)
	draw_arc(centre, radius, 0.0, TAU, SIDES, Color(1, 1, 1, 0.75), 2.5, true)
	var arrow := PackedVector2Array()
	for corner: Vector2 in [Vector2(0, -12), Vector2(8, 9), Vector2(0, 4), Vector2(-8, 9)]:
		arrow.append(centre + corner.rotated(-_heading))
	draw_colored_polygon(arrow, Color.WHITE)
	draw_polyline(arrow + PackedVector2Array([arrow[0]]), Color.BLACK, 1.5, true)


func _dot(at: Vector2, color: Color) -> void:
	var centre := size * 0.5
	at = centre + (at - centre).limit_length(size.x * 0.5 - 7.0)
	draw_circle(at, 6.0, Color.BLACK)
	draw_circle(at, 4.5, color)


## Un cercle de la brume (centré sur l'île) : seulement ce qui tient dans le rond.
func _ring(metres: float, color: Color, width: float) -> void:
	var middle := place(Vector2.ZERO)
	var reach := metres * size.x * 0.5 / Style.MAP_RANGE
	var centre := size * 0.5
	var steps := clampi(int(reach / 3.0), SIDES, 720)
	var line := PackedVector2Array()
	for k in steps + 1:
		var at := middle + Vector2.from_angle(k * TAU / steps) * reach
		if at.distance_to(centre) <= size.x * 0.5:
			line.append(at)
		elif line.size() > 1:
			draw_polyline(line, color, width, true)
			line = PackedVector2Array()
		else:
			line.clear()
	if line.size() > 1:
		draw_polyline(line, color, width, true)
