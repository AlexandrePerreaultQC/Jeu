extends Control
## La barre de la page de chargement : une bande de mer, une île et son château au bout, et un drakkar
## dont la place dit où en est le chargement. Le château s'allume à l'arrivée.

const BOAT := preload("res://assets/loading/bateau.png") ## la voile, de relâchée à gonflée, côte à côte
const ISLE := preload("res://assets/loading/ile.png")    ## éteinte, puis allumée

const SWAY := {"frames": 7, "speed": 2.2, "tilt": 0.05, "roll": 2.1} ## la voile qui bat, la coque qui roule
const BOAT_SPOT := Vector2(80, 95)  ## dans son image, le point posé sur l'eau (en mesures de l'écran)
const ISLE_SPOT := Vector2(145, 155)
const PICTURE_SCALE := 2.0          ## points d'image par point d'écran
const UP := 123.0                   ## du bas de l'écran à la mer
const START := 50.0                 ## le drakkar au départ, depuis le bord gauche
const SHORE := 284.0                ## … et à l'arrivée, depuis le bord droit
const ISLE_PLACE := 144.0
const LIT := 0.97                   ## le château s'allume à cette part
const STEP := 6.0                   ## finesse des vagues
const DEPTH := 28.0
const FADE := 0.03                  ## les deux bouts de la mer s'effacent sur cette part
const WAVES := [[4.5, 31.0, -2.2], [2.5, 13.0, 1.7]] ## hauteur, longueur, vitesse
const SWELL := [4.0, 22.0, 1.0]     ## le dessous de la mer
const FAR := {"color": Color("3f7488"), "shift": 0.0, "down": 0.0, "squeeze": 1.0}
const NEAR := {"color": Color("2c566a"), "shift": 60.0, "down": 7.0, "squeeze": 1.15}
const INK := Color("1c1513")
const FOAM := Color("eef7f6")
const WAKE := {"down": 5.0, "width": 6.0, "behind": 44.0}
const DASHES := {"down": 14.0, "width": 3.0, "behind": 64.0, "long": 26.0, "gap": 18.0, "speed": 30.0}
const CATCH_UP := 5.0               ## le drakkar rejoint sa vraie place en une fraction de seconde
const LONG_FRAME := 0.1             ## s : après un arrêt, ni saut ni vague qui sursaute

var goal := 0.0  ## part du chargement réellement faite
var share := 0.0 ## celle que montre le drakkar : jamais plus que goal

var _time := 0.0
var _left := 0.0
var _right := 0.0
var _level := 0.0


func _init() -> void:
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS


func restart() -> void:
	goal = 0.0
	share = 0.0


func stretch(left: float, right: float, bottom: float) -> void:
	_left = left
	_right = right
	_level = bottom - UP
	queue_redraw()


func advance(delta: float) -> void:
	var step := minf(delta, LONG_FRAME)
	_time += step
	share = 1.0 if goal >= 1.0 else maxf(share, lerpf(share, goal, 1.0 - exp(-step * CATCH_UP)))
	queue_redraw()


func _draw() -> void:
	if _right - _left < START + SHORE:
		return
	var at := lerpf(_left + START, _right - SHORE, share)
	_picture(ISLE, 2, int(share > LIT), Vector2(_right - ISLE_PLACE, _level + 6.0), ISLE_SPOT, 0.0)
	var frames: int = SWAY.frames
	@warning_ignore("integer_division")
	var sail := roundi(frames / 2 * (1.0 + sin(_time * SWAY.speed)))
	_picture(BOAT, frames, sail, Vector2(at, _wave(at) - 6.0), BOAT_SPOT, SWAY.tilt * sin(_time * SWAY.roll + 1.0))
	_water(FAR)
	draw_polyline(_crest(_left, _right, 0.0), INK, 3.0, true)
	_water(NEAR)
	if at - WAKE.behind > _left + STEP:
		draw_polyline(_crest(_left + 3.0, at - WAKE.behind, WAKE.down), FOAM, WAKE.width, true)
	var cycle: float = DASHES.long + DASHES.gap
	var from := _left + 3.0 - fposmod(_time * DASHES.speed, cycle)
	while from < at - DASHES.behind:
		var a := maxf(from, _left + 3.0)
		var b := minf(from + DASHES.long, at - DASHES.behind)
		if b - a > 1.0:
			draw_polyline(_crest(a, b, DASHES.down), FOAM, DASHES.width, true)
		from += cycle


## Hauteur de la mer à cet endroit.
func _wave(x: float) -> float:
	var y := _level + 8.0
	for wave: Array in WAVES:
		y += wave[0] * sin(x / wave[1] + _time * wave[2])
	return y


func _crest(from: float, to: float, down: float) -> PackedVector2Array:
	var line := PackedVector2Array()
	var x := from
	while x < to:
		line.append(Vector2(x, _wave(x) + down))
		x += STEP
	line.append(Vector2(to, _wave(to) + down))
	return line


func _water(look: Dictionary) -> void:
	var points := PackedVector2Array()
	var colors := PackedColorArray()
	var corners := PackedInt32Array()
	var count := ceili((_right - _left) / STEP)
	for k in count + 1:
		var part := float(k) / count
		var x := lerpf(_left, _right, part)
		var color := Color(look.color, clampf(minf(part, 1.0 - part) / FADE, 0.0, 1.0))
		points.append(Vector2(x, _wave(x * look.squeeze + look.shift) + look.down))
		points.append(Vector2(x, _level + DEPTH + SWELL[0] * sin(x / SWELL[1] + _time * SWELL[2])))
		colors.append_array([color, color])
		if k > 0:
			var i := k * 2
			corners.append_array([i - 2, i - 1, i, i - 1, i + 1, i])
	RenderingServer.canvas_item_add_triangle_array(get_canvas_item(), corners, points, colors)


## Une des images d'une bande, son point « spot » posé là.
func _picture(strip: Texture2D, count: int, which: int, at: Vector2, spot: Vector2, tilt: float) -> void:
	var size := Vector2(strip.get_width() / float(count), strip.get_height())
	draw_set_transform(at, tilt)
	draw_texture_rect_region(strip, Rect2(-spot, size / PICTURE_SCALE), Rect2(Vector2(size.x * which, 0), size))
	draw_set_transform(Vector2.ZERO)
