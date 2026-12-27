extends "res://src/view/animal_view.gd"
## Les monstres des grottes, articulés (modèles 32 à 34). La chauve-souris plie l'aile au poignet
## avec un temps de retard ; chaque patte d'araignée a trois os, avance à son tour et garde son pied
## où il s'est posé ; le ventre suit avec un peu de mollesse.
## Proposée avec les modèles (tools/concepts/ia/betes) : prendra la place de
## src/view/cave_beast_view.gd s'ils entrent dans le jeu. grottes.py lit WING et SPIDER ici pour
## sculpter les pièces à ces mesures. Repère d'une pièce : mètres avant l'échelle « size », -z devant.

## Aile droite (la gauche est son miroir). shoulder : épaule ; wrist, fold : poignet et pointe du
## cinquième doigt, repère de l'aile : la main plie autour de cette ligne. Angles en radians.
const WING := {
	"shoulder": Vector3(0.10, 0.06, 0.0), "wrist": Vector3(0.40, 0.05, -0.21), "fold": Vector3(0.56, -0.04, 0.33),
	"rate": 13.0, "hurry": 0.35, ## battements : rad/s, et part de plus en pleine vitesse
	"rest": 0.15, "beat": 0.72, ## bras : angle moyen, battement
	"hand_rest": -0.12, "hand_beat": 0.48, ## main : plus basse quand l'aile monte, relevée quand elle descend
	"twist": 0.16, "sweep": 0.14, ## l'aile tourne et avance en descendant
	"bob": 0.05, "sway": 0.12, "lean": 0.35, ## corps : secousse, balancement (m), penché en vitesse
	"dive": 0.45, "rear": 0.40, ## morsure : bond en avant (m), corps cabré
}
## Pattes, de l'avant vers l'arrière. hips : hanche droite ; yaw : ouverture vers l'avant ; reach :
## de la hanche au pied, au sol ; size : échelle ; bones : cuisse, jambe, pied ; lean : la pointe du
## pied est plus loin que la cheville ; duty : part du pas où le pied est posé.
const SPIDER := {
	"hips": [Vector3(0.115, 0.40, -0.27), Vector3(0.150, 0.40, -0.18), Vector3(0.150, 0.40, -0.08), Vector3(0.120, 0.40, 0.02)],
	"yaw": [0.98, 0.36, -0.25, -0.92], "reach": [0.98, 0.84, 0.80, 1.04], "size": [1.06, 0.95, 0.92, 1.12],
	"bones": [0.58, 0.56, 0.30], "lean": 0.07,
	"belly": Vector3(0.0, 0.45, 0.12), ## le ventre pivote ici
	"stride": 0.60, "duty": 0.60, "lift": 0.15, "ripple": 0.05,
	"bob": 0.012, "roll": 0.025, "belly_beat": 0.035, "belly_lag": 0.25,
	"rear": 0.44, "strike": 0.50, "hop": 0.10, ## morsure : elle se cabre, pattes avant levées, puis frappe
}
const LEGS := 8

var _wings: Array[Node3D] = []
var _hands: Array[Node3D] = []
var _thighs: Array[Node3D] = []
var _shins: Array[Node3D] = []
var _toes: Array[Node3D] = []
var _belly: Node3D
var _moving := 0.0
var _swing := 0.0 ## le ventre, en retard sur le corps


func _build(_name: String) -> void:
	_rig = Node3D.new()
	add_child(_rig)
	_head = Node3D.new() # ce qui mord : le corps entier
	_head.scale = Vector3.ONE * float(_shape.size)
	_head.position.y = float(_shape.fly)
	_rig.add_child(_head)
	_part(_head, "corps")
	if _shape.form == "bat":
		for side: float in [-1.0, 1.0]:
			var end := "g" if side < 0.0 else "d"
			var wing := _joint(_head, WING.shoulder * Vector3(side, 1, 1), "aile_" + end)
			_wings.append(wing)
			_hands.append(_joint(wing, WING.wrist * Vector3(side, 1, 1), "main_" + end))
	else:
		_belly = _joint(_head, SPIDER.belly, "ventre")
		for k in LEGS:
			var thigh := _joint(_head, Vector3.ZERO, "patte")
			var shin := _joint(thigh, Vector3(SPIDER.bones[0], 0, 0), "patte_bas")
			_thighs.append(thigh)
			_shins.append(shin)
			_toes.append(_joint(shin, Vector3(SPIDER.bones[1], 0, 0), "patte_pied"))
	_body = StaticBody3D.new()
	_body.collision_layer = FighterView.AIM_LAYER
	_body.collision_mask = 0
	var shape := CollisionShape3D.new()
	var box := BoxShape3D.new()
	box.size = Vector3(float(_shape.wide), float(_shape.deep), float(_shape.long))
	shape.shape = box
	shape.position.y = float(_shape.leg) + box.size.y * 0.5
	_body.add_child(shape)
	add_child(_body)


func _joint(parent: Node3D, at: Vector3, piece: String) -> Node3D:
	var node := Node3D.new()
	node.position = at
	parent.add_child(node)
	_part(node, piece)
	return node


func _animate(delta: float) -> void:
	var turn := angle_difference(_last_turn, rotation.y) / delta if delta > 0.0 else 0.0
	_last_turn = rotation.y
	_moving = lerpf(_moving, clampf(_speed, 0.0, 1.0), Smooth.share(0.12, delta))
	var rear := 0.0
	var strike := 0.0
	if _bite >= 0.0:
		_bite += delta
		var k := clampf(_bite / BITE_SECONDS, 0.0, 1.0)
		rear = smoothstep(0.0, 0.38, k) * (1.0 - smoothstep(0.38, 0.62, k))
		strike = smoothstep(0.38, 0.62, k) * (1.0 - smoothstep(0.66, 1.0, k))
		if _bite >= BITE_SECONDS:
			_bite = -1.0
	if _shape.form == "bat":
		_fly(delta, rear, strike)
	else:
		_crawl(delta, turn, rear, strike)
	if _hurt > 0.0:
		_hurt -= delta
		if _hurt <= 0.0:
			for m in _meshes:
				m.material_overlay = null


# --- Chauve-souris -----------------------------------------------------------

func _fly(delta: float, rear: float, strike: float) -> void:
	var w := WING
	var pace := clampf(_speed / 5.0, 0.0, 1.0)
	_phase += delta * float(w.rate) * (1.0 + float(w.hurry) * pace)
	_rig.position = Vector3(0, float(w.sway) * sin(_phase * 0.31) - float(w.bob) * sin(_phase), 0.12 * rear - float(w.dive) * strike)
	_rig.rotation = Vector3(-float(w.lean) * pace, 0, 0.06 * sin(_phase * 0.23))
	_head.rotation.x = float(w.rear) * rear - 0.25 * strike + 0.05 * cos(_phase)
	var up := float(w.rest) + float(w.beat) * sin(_phase) + 0.35 * rear - 0.30 * strike
	_spread(up, float(w.hand_rest) - float(w.hand_beat) * cos(_phase), cos(_phase))


## Pose les deux ailes. up : angle du bras ; bend : angle de la main ; way : +1 l'aile monte, -1 elle descend.
func _spread(up: float, bend: float, way: float) -> void:
	for k in 2:
		var side := -1.0 if k == 0 else 1.0
		_wings[k].rotation = Vector3(float(WING.twist) * way, side * float(WING.sweep) * -way, side * up)
		var axis: Vector3 = ((WING.fold - WING.wrist) * Vector3(side, 1, 1)).normalized()
		_hands[k].basis = Basis(axis, side * bend)


# --- Araignée ----------------------------------------------------------------

func _crawl(delta: float, turn: float, rear: float, strike: float) -> void:
	var s := SPIDER
	var size := float(_shape.size)
	_phase = fposmod(_phase + delta * TAU * _speed * float(s.duty) / (float(s.stride) * size), TAU * 64.0)
	_rig.position = Vector3(0, size * (float(s.bob) * sin(_phase * 2.0) * _moving + 0.006 * sin(_clock * 1.7) + float(s.hop) * rear),
			size * (0.10 * rear - float(s.strike) * strike))
	_rig.rotation = Vector3(0, 0, float(s.roll) * sin(_phase) * _moving)
	_head.rotation.x = float(s.rear) * rear - 0.16 * strike
	_swing = lerpf(_swing, clampf(turn * 0.12, -0.35, 0.35), Smooth.share(float(s.belly_lag), delta))
	_belly.rotation = Vector3(float(s.belly_beat) * (sin(_phase * 2.0 - 0.9) * _moving + 0.4 * sin(_clock * 1.7 - 0.6)) - 0.5 * float(s.rear) * rear + 0.20 * strike, -_swing, 0)
	for k in LEGS:
		@warning_ignore("integer_division")
		var row := k / 2
		var side := -1.0 if k % 2 == 0 else 1.0
		var out := Vector3(cos(s.yaw[row]) * side, 0, -sin(s.yaw[row]))
		var tip: Vector3 = (s.hips[row] * Vector3(side, 0, 1)) + out * float(s.reach[row])
		var beat := fposmod(_phase / TAU + 0.5 * ((row + k) % 2) + float(s.ripple) * row, 1.0)
		var ahead := 1.0 - 2.0 * beat / float(s.duty) # posé : le pied recule avec le sol
		var lift := 0.0
		if beat > float(s.duty): # levé : il repasse devant
			var q := (beat - float(s.duty)) / (1.0 - float(s.duty))
			ahead = -1.0 + 2.0 * smoothstep(0.0, 1.0, q)
			lift = sin(q * PI)
		tip += Vector3(0, lift * float(s.lift), -ahead * float(s.stride) * 0.5) * _moving
		var raised := rear if row == 0 else rear * 0.35 if row == 1 else 0.0
		tip = tip.lerp(Vector3(0.42 * side, 1.12, -0.86), raised)
		tip += Vector3(0, 0, -0.30 * strike) if row < 2 else Vector3.ZERO
		_step(k, tip * size, out, raised)


## Plie la patte k pour que sa pointe arrive en tip (repère de la bête). out : vers l'extérieur.
func _step(k: int, tip: Vector3, out: Vector3, raised: float) -> void:
	@warning_ignore("integer_division")
	var row := k / 2
	var side := -1.0 if k % 2 == 0 else 1.0
	var s := SPIDER
	var long := float(s.size[row])
	var size := float(_shape.size)
	var stand := (Vector3.UP * sqrt(maxf(pow(float(s.bones[2]) * long, 2.0) - pow(s.lean, 2.0), 0.0001)) - out * float(s.lean)) * size
	var into := (_rig.transform * _head.transform).affine_inverse()
	var hung := (-out * 0.55 - Vector3.UP * 0.75).normalized() * float(s.bones[2]) * long * size # levée : la pointe va devant
	_bend(k, s.hips[row] * Vector3(side, 1, 1), into * (tip + stand.lerp(hung, raised)), into * tip, long)


## hip, ankle, tip : repère du corps.
func _bend(k: int, hip: Vector3, ankle: Vector3, tip: Vector3, long: float) -> void:
	var a := float(SPIDER.bones[0]) * long
	var b := float(SPIDER.bones[1]) * long
	var to := ankle - hip
	var far := clampf(to.length(), absf(a - b) + 0.01, a + b - 0.004)
	var dir := to.normalized()
	var pole := (Vector3.UP - dir * dir.y).normalized()
	var open := acos(clampf((a * a + far * far - b * b) / (2.0 * a * far), -1.0, 1.0))
	var bend := PI - acos(clampf((a * a + b * b - far * far) / (2.0 * a * b), -1.0, 1.0))
	var x := dir * cos(open) + pole * sin(open)
	var y := pole * cos(open) - dir * sin(open)
	_thighs[k].transform = Transform3D(Basis(x, y, x.cross(y)).scaled_local(Vector3.ONE * long), hip)
	_shins[k].rotation.z = -bend
	var foot := (tip - ankle).normalized()
	_toes[k].rotation.z = wrapf(atan2(foot.dot(y), foot.dot(x)) + bend, -PI, PI)


# --- Mort --------------------------------------------------------------------

## La chauve-souris tombe, ailes molles ; l'araignée bascule sur le dos et replie ses pattes.
func _animate_death(_delta: float) -> void:
	var sink := maxf(_dead_time - (DEATH_SECONDS - 1.0), 0.0) * 0.9
	var size := float(_shape.size)
	if _shape.form == "bat":
		var fall := minf(_dead_time / 0.55, 1.0)
		_rig.position = Vector3(0, -(float(_shape.fly) - 0.16 * size) * fall * fall - sink, 0)
		_rig.rotation = Vector3(0, 0, 0.5 * fall)
		_spread(lerpf(0.9, 0.05, smoothstep(0.5, 1.0, fall)), lerpf(0.5, -0.35, smoothstep(0.6, 1.0, fall)), 0.0)
		return
	var k := smoothstep(0.0, 1.0, minf(_dead_time / 0.6, 1.0))
	_rig.rotation = Vector3(0, 0, k * PI)
	_rig.position = Vector3(0, size * (0.95 * k + 0.25 * sin(k * PI)) - sink, 0)
	var curl := smoothstep(0.25, 1.1, _dead_time)
	for n in LEGS:
		@warning_ignore("integer_division")
		var row := n / 2
		var side := -1.0 if n % 2 == 0 else 1.0
		var hip: Vector3 = SPIDER.hips[row] * Vector3(side, 1, 1)
		var out := Vector3(cos(SPIDER.yaw[row]) * side, 0, -sin(SPIDER.yaw[row]))
		var long := float(SPIDER.size[row])
		var tip := (hip + out * float(SPIDER.reach[row]) - Vector3.UP * 0.40).lerp(hip * Vector3(0.4, 1, 0.5) + out * 0.10 - Vector3.UP * 0.52, curl)
		var ankle := tip + (out * lerpf(-0.07, 0.24, curl) + Vector3.UP * lerpf(0.29, 0.14, curl)) * long
		_bend(n, hip, ankle, tip, long)


func _piece(part: String) -> ArrayMesh:
	var key := "%s/%s" % [_kind, part]
	if not _cache.has(key):
		var mesh: ArrayMesh = Body.piece("%s_%s" % [_shape.model, part]).duplicate()
		mesh.surface_set_material(0, Body.cave_paint(_shape))
		_cache[key] = mesh
	return _cache[key]
