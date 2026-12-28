extends RefCounted
## Ce que soulèvent les gros corps (boss_view.gd, wake_marks.gd) : un nuage doux qui gonfle et s'efface, une
## motte qui retombe, une lueur qui s'envole. Chaque nœud reste où il est né dans le monde et se retire seul.
## Apparence seule.

const MeshBuilder := preload("res://src/world/mesh_builder.gd")
const LootView := preload("res://src/view/loot_view.gd")
const Decor := preload("res://src/view/decor.gd")

const EARTH := Color(0.66, 0.58, 0.46, 0.75)
const CLOUD := {"size": 2.2, "seconds": 1.0, "rise": 0.5, "grow": Vector2(0.45, 1.25)} ## un nuage (m, s), et ce qu'il monte et gonfle
const GLOW := {"size": 0.5, "seconds": 0.9, "grow": Vector2(0.9, 0.2)} ## une lueur, qui s'éteint en rapetissant
const CLOD := {"size": Vector3(0.13, 0.10, 0.12), "vary": Vector2(0.7, 1.6), "seconds": 0.65, "color": Color(0.27, 0.21, 0.15)}
## Un gros choc sur le sol : nuages en couronne et mottes projetées. ring : rayon où vont les nuages (par
## mètre de sa taille) ; throw, high : où vont les mottes et à quelle hauteur (m).
const BURST := {"puffs": 8, "big": 1.15, "clods": 9, "ring": 0.75, "throw": Vector2(1.2, 2.6), "high": Vector2(0.7, 1.7)}


## Un nuage né en « at » (dans le monde), poussé de « drift ».
static func puff(parent: Node3D, at: Vector3, big := 1.0, drift := Vector3.ZERO, color := EARTH) -> void:
	if not parent.is_inside_tree():
		return
	var paint := _paint(color)
	paint.shading_mode = BaseMaterial3D.SHADING_MODE_PER_VERTEX
	var node := _card(parent, paint, float(CLOUD.size) * big)
	var from := at + Vector3.UP * 0.35 * big
	var fly := node.create_tween()
	fly.tween_method(func(k: float) -> void:
		var out := 1.0 - (1.0 - k) * (1.0 - k)
		node.global_position = from + (drift + Vector3.UP * float(CLOUD.rise) * big) * out
		node.scale = Vector3.ONE * lerpf(CLOUD.grow.x, CLOUD.grow.y, out)
		paint.albedo_color.a = color.a * minf(k / 0.08, 1.0) * (1.0 - k), 0.0, 1.0, float(CLOUD.seconds))
	fly.tween_callback(node.queue_free)


## Une lueur qui monte de « high » en tournant autour de l'axe debout en « middle » (dans le monde).
static func glow(parent: Node3D, middle: Vector3, off: Vector3, turn: float, high: float, color: Color, big := 1.0) -> void:
	if not parent.is_inside_tree():
		return
	var paint := _paint(color)
	paint.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	paint.blend_mode = BaseMaterial3D.BLEND_MODE_ADD
	var node := _card(parent, paint, float(GLOW.size) * big)
	var fly := node.create_tween()
	fly.tween_method(func(k: float) -> void:
		node.global_position = middle + off.rotated(Vector3.UP, turn * k) * (1.0 - 0.45 * k) + Vector3.UP * high * k
		node.scale = Vector3.ONE * lerpf(GLOW.grow.x, GLOW.grow.y, k)
		paint.albedo_color.a = sin(PI * minf(k * 1.6, 1.0)) if k < 0.3 else 1.0 - (k - 0.3) / 0.7, 0.0, 1.0, float(GLOW.seconds))
	fly.tween_callback(node.queue_free)


## Une motte lancée de « at », qui retombe à « way » de là en passant par « high ».
static func clod(parent: Node3D, at: Vector3, way: Vector3, high: float, big := 1.0) -> void:
	if not parent.is_inside_tree():
		return
	var mb := MeshBuilder.new()
	mb.blob(Vector3.ZERO, (CLOD.size as Vector3) * randf_range(CLOD.vary.x, CLOD.vary.y) * big, CLOD.color)
	var node := MeshInstance3D.new()
	node.mesh = mb.mesh(LootView.material())
	_place(parent, node)
	var spin := Vector3(randf_range(5.0, 9.0), randf_range(3.0, 7.0), 0.0)
	var fly := node.create_tween()
	fly.tween_method(func(k: float) -> void:
		node.global_position = at + way * k + Vector3.UP * high * 4.0 * k * (1.0 - k)
		node.rotation = spin * k, 0.0, 1.0, float(CLOD.seconds))
	fly.tween_property(node, "scale", Vector3.ONE * 0.01, 0.5)
	fly.tween_callback(node.queue_free)


## Un corps ou une arme s'abat en « at » (dans le monde). size : sa taille ; hard : 1 pour un grand coup.
static func burst(parent: Node3D, at: Vector3, size: float, hard := 1.0) -> void:
	for k in int(BURST.puffs):
		var way := Vector3.FORWARD.rotated(Vector3.UP, TAU * k / float(BURST.puffs))
		puff(parent, at + way * 0.2 * size, float(BURST.big) * hard, way * float(BURST.ring) * size * hard)
	for k in roundi(float(BURST.clods) * hard):
		var way := Vector3.FORWARD.rotated(Vector3.UP, TAU * (k + randf()) / float(BURST.clods))
		clod(parent, at, way * randf_range(BURST.throw.x, BURST.throw.y), randf_range(BURST.high.x, BURST.high.y) * hard, hard)


## Une de chaque en « at », pour que la première d'une partie n'arrête pas l'image (warmup.gd).
static func sample(parent: Node3D, at: Vector3) -> void:
	puff(parent, at)
	glow(parent, at, Vector3.ZERO, 0.0, 0.0, EARTH)
	clod(parent, at, Vector3.ZERO, 0.0)


static func _paint(color: Color) -> StandardMaterial3D:
	var paint := StandardMaterial3D.new()
	paint.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	paint.billboard_mode = BaseMaterial3D.BILLBOARD_ENABLED
	paint.billboard_keep_scale = true
	paint.albedo_texture = Decor.picture("fumee")
	paint.albedo_color = Color(color, 0.0)
	return paint


## Un carré toujours face à la caméra.
static func _card(parent: Node3D, paint: StandardMaterial3D, wide: float) -> MeshInstance3D:
	var quad := QuadMesh.new()
	quad.size = Vector2.ONE * wide
	quad.material = paint
	var node := MeshInstance3D.new()
	node.mesh = quad
	_place(parent, node)
	return node


static func _place(parent: Node3D, node: MeshInstance3D) -> void:
	node.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	node.top_level = true
	parent.add_child(node)
