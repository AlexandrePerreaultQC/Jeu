extends Node3D
## Un boss qui reprend son souffle : des bouffées à la bouche, et « Essoufflé ! » au-dessus de
## lui quand il est à bout (boss_moves._rest). La vue du boss l'ajoute à son corps, appelle
## start, et se penche tant que « weight » le dit.

const Language := preload("res://src/text/language.gd")
const Dust := preload("res://src/view/dust.gd")

const TEXT := "Essoufflé !"
const COLOR := Color(0.75, 0.93, 1.0)
const BREATH := Color(0.93, 0.95, 0.98, 0.55)
const PUFF_EVERY := 0.77     ## secondes d'un souffle à l'autre
const PUFF := {"big": 0.34, "way": Vector3(0, -0.10, -0.75)} ## une bouffée : taille, et où elle va (m, à la taille 1)
const BLEND := 0.35          ## secondes pour se plier, et pour se redresser

var left := 0.0              ## secondes de répit encore
var time := 0.0              ## secondes depuis son début : le rythme du halètement
var _mouth := Vector3.ZERO   ## où sort le souffle, dans le repère de sa tête (-Z devant)
var _head: Node3D            ## … sa tête, ou lui-même si elle ne bouge pas seule
var _size := 1.0
var _next := 0.0
var _label: Label3D


## mouth : la bouche ; top : hauteur de l'annonce ; size : taille des bouffées ; head : ce qui porte la
## bouche, s'il bouge.
func setup(mouth: Vector3, top: float, size: float, head: Node3D = null) -> void:
	_mouth = mouth
	_head = head if head != null else self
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
	if is_inside_tree():
		var way := _head.global_basis.orthonormalized() * (PUFF.way as Vector3) * _size
		Dust.puff(self, _head.to_global(_mouth), float(PUFF.big) * _size, way, BREATH)
