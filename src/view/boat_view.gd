extends Node3D
## La barque du débarquement (modèle : tools/blender/barque.py) : elle avance et tangue sur
## l'eau, soulève un sillage, s'échoue, et son équipage saute à terre. La même dans le jeu
## (landing_view.gd) et dans la vidéo d'intro (intro/stage.gd). Apparence seule.
## Repère : la proue vers -Z, la ligne de flottaison à y = 0.

const Body := preload("res://src/view/body_parts.gd")

## Où l'équipage se tient (les pieds). Le premier est à la proue, debout.
const SEATS: Array[Vector3] = [Vector3(0.28, 0.06, -1.95), Vector3(0.42, -0.05, -1.25),
		Vector3(-0.42, -0.05, -0.95), Vector3(0.40, -0.05, 0.25), Vector3(-0.38, -0.05, 1.05)]
## Couleurs de la voile : [toile, bandes].
const SAILS: Array[Array] = [
	[Color(0.74, 0.70, 0.60), Color(0.50, 0.17, 0.14)],
	[Color(0.74, 0.70, 0.60), Color(0.17, 0.31, 0.41)],
	[Color(0.70, 0.66, 0.55), Color(0.23, 0.36, 0.26)],
]
## Mer : [hauteur (m) ou angle (rad), tours par seconde] ; s'éteint une fois échouée.
const HEAVE := [0.07, 0.42]
const PITCH := [0.045, 0.37]
const ROLL := [0.055, 0.29]
const BEACHED := {"rise": 0.16, "pitch": 0.075, "roll": 0.06, "seconds": 0.5} ## proue sur le sable
const JOLT := 0.05           ## elle pique en touchant le fond (rad)
const HOP_SECONDS := 0.62    ## du bord jusqu'au sable
const HOP_HEIGHT := 0.75
const BOW_REACH := 4.4       ## du milieu de la barque au sable où l'on retombe (m)
## « start » : où il commence, le long de la coque ; « from », « to » : son écart à la proue, puis au bout.
const WAKE := {"color": Color(1, 1, 1, 0.42), "length": 9.0, "spread": 2.3, "width": 0.5, "full": 5.0,
		"start": -2.6, "from": 0.35, "to": 1.2}

var _clock := 0.0
var _beached := 0.0          ## secondes depuis qu'elle est échouée
var _sway := Node3D.new()    ## la coque, qui tangue ; l'équipage suit seat()
var _wake := MeshInstance3D.new()


func _init(sail := 0) -> void:
	add_child(_sway)
	var colors: Array = SAILS[sail % SAILS.size()]
	var paint := Body.own_paint({"tunic": colors[0], "trim": colors[1]}, "barque")
	for piece: String in ["barque_coque", "barque_voile"]:
		var node := MeshInstance3D.new()
		node.mesh = Body.piece(piece)
		node.material_override = paint
		_sway.add_child(node)
	_clock = sail * 1.7
	_wake.mesh = wake_mesh(WAKE)
	_wake.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(_wake)


## speed : son allure (m/s), pour le sillage ; grounded : elle a touché le sable.
func advance(delta: float, speed: float, grounded: bool) -> void:
	_clock += delta
	# Remise à flot, elle se redresse en douceur.
	_beached = _beached + delta if grounded else maxf(minf(_beached, float(BEACHED.seconds)) - delta, 0.0)
	var firm := smoothstep(0.0, float(BEACHED.seconds), _beached)
	var sea := 1.0 - 0.9 * firm
	_sway.position.y = sin(_clock * TAU * HEAVE[1]) * HEAVE[0] * sea + float(BEACHED.rise) * firm
	var jolt := sin(minf(_beached * 9.0, PI)) * JOLT if grounded else 0.0
	_sway.rotation = Vector3(sin(_clock * TAU * PITCH[1]) * PITCH[0] * sea + float(BEACHED.pitch) * firm - jolt,
			0.0, sin(_clock * TAU * ROLL[1]) * ROLL[0] * sea + float(BEACHED.roll) * firm)
	var force := clampf(speed / float(WAKE.full), 0.0, 1.0)
	_wake.visible = force > 0.02
	_wake.scale = Vector3(1.0, 1.0, maxf(force, 0.05))
	_wake.transparency = 1.0 - force


## Où se tiennent les pieds de ce passager, dans le monde.
func seat(k: int) -> Vector3:
	return global_transform * (_sway.transform * SEATS[k % SEATS.size()])


## Un saut de « from » à « to », k de 0 à 1.
static func hop(from: Vector3, to: Vector3, k: float) -> Vector3:
	return from.lerp(to, k) + Vector3.UP * HOP_HEIGHT * 4.0 * k * (1.0 - k)


## Deux traînées d'écume qui s'écartent derrière la proue.
static func wake_mesh(shape: Dictionary) -> ArrayMesh:
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	var clear := Color(shape.color, 0.0)
	for side: float in [-1.0, 1.0]:
		const PARTS := 8
		var edge := func(part: float, across: float) -> Vector3:
			var x := lerpf(float(shape.from), float(shape.to) + float(shape.spread) * part, sqrt(part)) + across * float(shape.width) * (0.4 + part)
			return Vector3(side * x, 0.05, float(shape.start) + float(shape.length) * part)
		for k in PARTS:
			var a := float(k) / PARTS
			var b := float(k + 1) / PARTS
			for band in 2: # pleine au milieu, transparente sur les bords
				var inner := band - 1.0
				var corners := [[a, inner], [b, inner], [b, inner + 1.0], [a, inner], [b, inner + 1.0], [a, inner + 1.0]]
				for corner: Array in corners:
					var full := absf(float(corner[1])) < 0.5
					st.set_color(Color(shape.color, shape.color.a * (1.0 - float(corner[0]))) if full else clear)
					st.add_vertex(edge.call(corner[0], corner[1]))
	var material := StandardMaterial3D.new()
	material.vertex_color_use_as_albedo = true
	material.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	material.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	material.cull_mode = BaseMaterial3D.CULL_DISABLED
	st.set_material(material)
	return st.commit()
