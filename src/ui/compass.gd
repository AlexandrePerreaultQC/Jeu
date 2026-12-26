extends Control
## Boussole : bandeau des directions autour du regard, avec le repère du château
## (centre de la brume). Le nord est vers -Z, comme en haut de la carte.

const SIZE := Vector2(560, 34)
const SPAN := 180.0          ## degrés visibles d'un bord à l'autre
const TICK_STEP := 15
const REDRAW := 0.25         ## degrés : en deçà, le bandeau n'est pas redessiné
const NAMES := {0: "N", 45: "NE", 90: "E", 135: "SE", 180: "S", 225: "SO", 270: "O", 315: "NO"}
const Rules := preload("res://src/game/rules.gd")
const Language := preload("res://src/text/language.gd")
const MenuTheme := preload("res://src/ui/menu_theme.gd")
const Icons := preload("res://src/ui/icons.gd")
const PingRules := preload("res://src/game/ping_rules.gd")
const TEXT := MenuTheme.TEXT
const NORTH := MenuTheme.DANGER
const CASTLE := MenuTheme.GOLD

var bearing := 0.0           ## direction du regard, en degrés depuis le nord vers l'est
var castle := 0.0            ## direction du château depuis le joueur
var distance := 0
var opened := false
var allies := PackedFloat32Array() ## directions des coéquipiers debout
var crowns := PackedFloat32Array() ## directions des autres porteurs de couronne
var pings := PackedFloat32Array() ## directions des repères de l'équipe
var _shown := [] ## ce que montre le dernier dessin


func _init() -> void:
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	custom_minimum_size = SIZE
	size = SIZE


static func bearing_of(dir: Vector3) -> float:
	return fposmod(rad_to_deg(atan2(dir.x, -dir.z)), 360.0)


func point(look: Vector3, pos: Vector3, gates_open: bool) -> void:
	bearing = bearing_of(look)
	castle = bearing_of(-pos)
	distance = roundi(Vector2(pos.x, pos.z).length())
	opened = gates_open
	# Le redessiner coûte bien plus que comparer : rien si l'on n'a presque pas tourné.
	var now := [snappedf(bearing, REDRAW), snappedf(castle, REDRAW), distance, opened,
			_rounded(allies), _rounded(crowns), _rounded(pings), Language.current]
	if now != _shown:
		_shown = now
		queue_redraw()


static func _rounded(angles: PackedFloat32Array) -> PackedFloat32Array:
	var out := PackedFloat32Array()
	for angle in angles:
		out.append(snappedf(angle, REDRAW))
	return out


## Abscisse d'une direction sur le bandeau ; hors du bandeau si elle n'est pas visible.
func x_of(angle: float) -> float:
	return size.x * (0.5 + wrapf(angle - bearing, -180.0, 180.0) / SPAN)


func _write(text: String, x: float, y: float, font_size: int, color: Color) -> void:
	var font := ThemeDB.fallback_font
	var at := Vector2(x - font.get_string_size(text, HORIZONTAL_ALIGNMENT_LEFT, -1, font_size).x * 0.5, y)
	draw_string_outline(font, at, text, HORIZONTAL_ALIGNMENT_LEFT, -1, font_size, 5, Color(0, 0, 0, 0.85))
	draw_string(font, at, text, HORIZONTAL_ALIGNMENT_LEFT, -1, font_size, color)


## Petite couronne dorée cernée de noir, centrée sur « at » (boussole et carte).
static func draw_crown(on: CanvasItem, at: Vector2, scale_px: float) -> void:
	var shape := PackedVector2Array()
	var flat: Array = Icons.SHAPES.crown[0][1]
	for i in range(0, flat.size(), 2):
		shape.append(at + Vector2(flat[i], flat[i + 1]) * 10.0 * scale_px)
	on.draw_colored_polygon(shape, CASTLE)
	on.draw_polyline(shape + PackedVector2Array([shape[0]]), Color.BLACK, 2.0, true)


func _draw() -> void:
	# Bandeau aux coins taillés, comme les panneaux.
	var c := float(MenuTheme.HUD_CUT)
	var frame := PackedVector2Array([Vector2(c, 0), Vector2(size.x - c, 0), Vector2(size.x, c),
			Vector2(size.x, size.y - c), Vector2(size.x - c, size.y), Vector2(c, size.y),
			Vector2(0, size.y - c), Vector2(0, c)])
	draw_colored_polygon(frame, MenuTheme.GAME_PANEL)
	draw_polyline(frame + PackedVector2Array([frame[0]]), Color(MenuTheme.EDGE, 0.7), 2.0, true)
	for angle in range(0, 360, TICK_STEP):
		var x := x_of(angle)
		if x < 8.0 or x > size.x - 8.0:
			continue
		if NAMES.has(angle):
			_write(String(NAMES[angle]).replace("O", Language.t("Ouest").left(1)), x, 22.0, 20 if angle % 90 == 0 else 14, NORTH if angle == 0 else TEXT)
		else:
			draw_line(Vector2(x, 10), Vector2(x, 20), Color(TEXT, 0.6), 2.0)
	# Le château : un losange, retenu au bord du bandeau quand il est derrière.
	var at := Vector2(clampf(x_of(castle), 8.0, size.x - 8.0), size.y - 4.0)
	var diamond := PackedVector2Array([at + Vector2(0, -8), at + Vector2(7, 0), at + Vector2(0, 8),
			at + Vector2(-7, 0)])
	draw_colored_polygon(diamond, CASTLE)
	draw_polyline(diamond + PackedVector2Array([diamond[0]]), Color.BLACK, 1.5)
	draw_line(Vector2(size.x * 0.5, 0), Vector2(size.x * 0.5, 6), Color.WHITE, 3.0)
	# Les alliés : un triangle en haut du bandeau, retenu au bord comme le château.
	for angle in allies:
		var top := Vector2(clampf(x_of(angle), 8.0, size.x - 8.0), 0.0)
		var mark := PackedVector2Array([top + Vector2(-7, -3), top + Vector2(7, -3), top + Vector2(0, 10)])
		draw_colored_polygon(mark, Rules.ALLY_COLOR)
		draw_polyline(mark + PackedVector2Array([mark[0]]), Color.BLACK, 1.5)
	for angle in pings:
		var mid := Vector2(clampf(x_of(angle), 8.0, size.x - 8.0), size.y * 0.5)
		var gem := PackedVector2Array([mid + Vector2(0, -12), mid + Vector2(6, 0),
				mid + Vector2(0, 12), mid + Vector2(-6, 0)])
		draw_colored_polygon(gem, PingRules.COLOR)
		draw_polyline(gem + PackedVector2Array([gem[0]]), Color.BLACK, 1.5)
	# Les couronnes adverses : retenues au bord du bandeau elles aussi.
	for angle in crowns:
		var base := Vector2(clampf(x_of(angle), 10.0, size.x - 10.0), 11.0)
		draw_crown(self, base, 1.0)
	_write(Language.t("Château %d m%s") % [distance, Language.t(" (ouvert)") if opened else ""],
			clampf(at.x, 70.0, size.x - 70.0), size.y + 16.0, 14, CASTLE)
