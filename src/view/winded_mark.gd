extends Node3D
## Un boss qui reprend son souffle : des bouffées à la bouche, et « Essoufflé ! » au-dessus de
## lui quand il est à bout (boss_moves._rest). La vue du boss l'ajoute à son corps, appelle
## start, et se penche tant que « weight » le dit.

const Language := preload("res://src/text/language.gd")
const MeshBuilder := preload("res://src/world/mesh_builder.gd")
const LootView := preload("res://src/view/loot_view.gd")

const TEXT := "Essoufflé !"
const COLOR := Color(0.75, 0.93, 1.0)
const BREATH := Color(0.93, 0.95, 0.98)
const PUFF_EVERY := 0.77     ## secondes d'un souffle à l'autre
const PUFF_SECONDS := 0.65
const BLEND := 0.35          ## secondes pour se plier, et pour se redresser

var left := 0.0              ## secondes de répit encore
var time := 0.0              ## secondes depuis son début : le rythme du halètement
var _mouth := Vector3.ZERO   ## où sort le souffle, dans le repère du corps (-Z devant)
var _size := 1.0
var _next := 0.0
var _label: Label3D


## mouth : la bouche ; top : hauteur de l'annonce ; size : taille des bouffées.
func setup(mouth: Vector3, top: float, size: float) -> void:
	_mouth = mouth
	_size = size
	_label = Label3D.new()
	_label.text = Language.t(TEXT)
	_label.modulate = COLOR
	_label.outline_size = 14
	_label.font_size = 64
	_label.pixel_size = 0.008
	_label.billboard = BaseMaterial3D.BILLBOARD_ENABLED
	_label.position.y = top
	_label.visible = false
	add_child(_label)


func start(seconds: float, spent: bool) -> void:
	left = seconds
	time = 0.0
	_next = BLEND
	_label.visible = spent


func stop() -> void:
	left = 0.0
	_label.visible = false


## De 0 (debout) à 1 (plié en deux).
func weight() -> float:
	return clampf(minf(time, left) / BLEND, 0.0, 1.0)


func _process(delta: float) -> void:
	if left <= 0.0:
		return
	left -= delta
	time += delta
	if left <= 0.0:
		stop()
	elif time >= _next:
		_next += PUFF_EVERY
		_puff()


func _puff() -> void:
	if not is_inside_tree():
		return
	var mb := MeshBuilder.new()
	mb.blob(Vector3.ZERO, Vector3(0.16, 0.12, 0.16) * _size, BREATH)
	var node := MeshInstance3D.new()
	node.mesh = mb.mesh(LootView.material())
	node.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	node.position = _mouth
	add_child(node)
	var fade := node.create_tween().set_parallel()
	fade.tween_property(node, "scale", Vector3.ONE * 2.4, PUFF_SECONDS)
	fade.tween_property(node, "position", _mouth + Vector3(0, -0.25, -0.9) * _size, PUFF_SECONDS)
	fade.tween_property(node, "transparency", 1.0, PUFF_SECONDS)
	fade.chain().tween_callback(node.queue_free)
