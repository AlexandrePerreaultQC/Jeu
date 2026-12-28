extends Node3D
## Ce qu'on voit autour d'un boss pas encore debout : le troll ronfle (« z z z »), la terre
## vole quand on sort de sa tombe, une lueur tourbillonne quand on apparaît.

const MeshBuilder := preload("res://src/world/mesh_builder.gd")
const LootView := preload("res://src/view/loot_view.gd")

## Par façon de dormir : bouffées {toutes les « every » secondes, couleur, taille, montée}.
const STYLES := {
	"buried": {"every": 0.12, "color": Color(0.30, 0.22, 0.14), "size": 0.28, "rise": 1.1, "spread": 1.3},
	"vanished": {"every": 0.08, "color": Color(0.62, 0.45, 1.0), "size": 0.16, "rise": 2.6, "spread": 1.0},
}
const SNORE := "z z z"
const PUFF_SECONDS := 0.8

var time := 0.0
var _how := ""
var _wake := 1.0
var _next := 0.0
var _snore: Label3D
var _rng := RandomNumberGenerator.new()


func setup(how: String, tall: float) -> void:
	_how = how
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
	var mb := MeshBuilder.new()
	mb.blob(Vector3.ZERO, Vector3.ONE * float(style.size), style.color)
	var node := MeshInstance3D.new()
	node.mesh = mb.mesh(LootView.material())
	node.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	var angle := _rng.randf() * TAU
	node.position = Vector3(cos(angle), 0.1, sin(angle)) * _rng.randf_range(0.2, float(style.spread))
	add_child(node)
	var fade := node.create_tween().set_parallel()
	fade.tween_property(node, "position:y", float(style.rise), PUFF_SECONDS)
	fade.tween_property(node, "transparency", 1.0, PUFF_SECONDS)
	fade.chain().tween_callback(node.queue_free)
