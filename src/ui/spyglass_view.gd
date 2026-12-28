extends Control
## L'œil à la longue-vue : tout est noir hors d'un rond. Montré par hud.gd.

const RADIUS := 0.46   ## rayon de la lentille, en part de la hauteur de l'écran
const RIM := 6.0       ## largeur du cerclage (pixels)
const STEPS := 64
const SHADE := Color(0.02, 0.02, 0.02)
const BRASS := Color(0.55, 0.40, 0.16)


func _init() -> void:
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	set_anchors_preset(Control.PRESET_FULL_RECT)
	resized.connect(queue_redraw)


func _draw() -> void:
	var centre := size * 0.5
	var radius := size.y * RADIUS
	var far := size.length()
	# Un anneau épais jusqu'aux coins cache tout ce qui est hors de la lentille.
	draw_arc(centre, (radius + far) * 0.5, 0.0, TAU, STEPS, SHADE, far - radius)
	draw_arc(centre, radius, 0.0, TAU, STEPS, BRASS, RIM, true)
	for side: float in [-1.0, 1.0]:
		draw_line(centre + Vector2(side * 12.0, 0), centre + Vector2(side * 40.0, 0), Color(SHADE, 0.7), 2.0)
