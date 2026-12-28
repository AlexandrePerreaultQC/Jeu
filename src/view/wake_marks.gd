extends Node3D
## Ce qu'on voit autour d'un boss pas encore debout : le troll ronfle (« z z z »), la terre
## vole quand on sort de sa tombe, des lueurs montent en tournant quand on apparaît (dust.gd).

const Dust := preload("res://src/view/dust.gd")

## Par façon de dormir, toutes les « every » secondes, à « spread » mètres au plus : clods : des mottes
## jetées à « throw » mètres et « high » de haut ; puff : taille d'un nuage de poussière ; glow : taille des lueurs,
## à sa couleur, qui montent de « high » (part de sa taille) en tournant de « turn » (rad).
const STYLES := {
	"buried": {"every": 0.11, "spread": 1.0, "clods": 2, "throw": 0.9, "high": 0.8, "puff": 0.55},
	"vanished": {"every": 0.03, "spread": 1.15, "glow": 0.7, "high": 0.85, "turn": 5.0},
}
const SNORE := "z z z"

var time := 0.0
var _how := ""
var _tall := 2.0
var _color := Color.WHITE
var _wake := 1.0
var _next := 0.0
var _snore: Label3D
var _rng := RandomNumberGenerator.new()


## color : celle de ses lumières.
func setup(how: String, tall: float, color := Color.WHITE) -> void:
	_how = how
	_tall = tall
	_color = color
	if how != "lying":
		return
	_snore = Label3D.new()
	_snore.text = SNORE
	_snore.font_size = 96
	_snore.outline_size = 16
	_snore.pixel_size = 0.008
	_snore.billboard = BaseMaterial3D.BILLBOARD_ENABLED
	_snore.position.y = tall * 0.55
	_snore.visible = false
	add_child(_snore)


func show_wake(wake: float) -> void:
	_wake = wake
	if _snore != null:
		_snore.visible = wake <= 0.0


func advance(delta: float) -> void:
	time += delta
	if _snore != null:
		_snore.position.x = sin(time * 1.6) * 0.25
		_snore.modulate.a = 0.55 + 0.45 * sin(time * 1.6)
	if _wake <= 0.0 or not STYLES.has(_how) or time < _next or not is_inside_tree():
		return
	var style: Dictionary = STYLES[_how]
	_next = time + float(style.every)
	var out := Vector3.FORWARD.rotated(Vector3.UP, _rng.randf() * TAU)
	var off := out * _rng.randf_range(0.4, 1.0) * float(style.spread)
	for k in int(style.get("clods", 0)):
		Dust.clod(self, global_position + off * 0.6, out.rotated(Vector3.UP, _rng.randf_range(-0.6, 0.6)) * float(style.throw) * _rng.randf_range(0.6, 1.4),
				float(style.high) * _rng.randf_range(0.6, 1.3), 0.7)
	if style.has("puff"):
		Dust.puff(self, global_position + off, style.puff, out * 0.4)
	if style.has("glow"):
		Dust.glow(self, global_position + Vector3.UP * 0.1, off, style.turn, _tall * float(style.high) * _rng.randf_range(0.5, 1.2),
				_color, float(style.glow) * _rng.randf_range(0.5, 1.3))
