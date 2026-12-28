extends "res://src/view/animal_view.gd"
## Les monstres des grottes, articulés (modèles 32 à 34). La chauve-souris abaisse l'aile ouverte et la
## remonte plus vite, main repliée ; elle se redresse pour planer sur place, s'incline dans les virages.
## Chaque patte d'araignée a trois os, avance à son tour et garde son pied où il s'est posé, même quand
## elle tourne ; le ventre, lourd, suit avec du retard. Pour celles dont la forme (AnimalView.SHAPES) a
## une clé « form » ; size : échelle ; fly : hauteur de vol (m).
## tools/concepts/ia/betes/grottes.py lit les mesures de WING et de SPIDER ici pour sculpter les pièces :
## après un changement, le relancer. Repère d'une pièce : mètres avant « size », -z devant.

const Spring := preload("res://src/view/spring.gd")
const Steps := preload("res://src/view/spider_steps.gd")

## Aile droite (la gauche est son miroir). shoulder : épaule ; wrist, fold : poignet et pointe du
## cinquième doigt, repère de l'aile : la main plie autour de cette ligne. Angles en radians.
const WING := {
	"shoulder": Vector3(0.10, 0.06, 0.0), "wrist": Vector3(0.40, 0.05, -0.21), "fold": Vector3(0.56, -0.04, 0.33),
	"rate": 2.15, "hurry": 0.30, "fast": 5.0, ## battements par seconde, part de plus en pleine vitesse (m/s)
	"down": 0.57, ## part du battement où l'aile s'abaisse
	"rest": 0.15, "beat": 0.74, ## bras : angle moyen, battement
	"hand": [0.26, -0.92], "late": 0.45, ## main : relevée par l'air quand l'aile s'abaisse, repliée quand elle remonte ; retard
	"twist": 0.18, "sweep": 0.20, ## l'aile tourne et avance en s'abaissant
	"bob": 0.055, "nose": 0.05, ## corps : il monte et bascule à contretemps des ailes (m, rad)
	"wander": [0.12, 0.10], ## vol hésitant : en hauteur, de côté (m)
	"pitch": [0.52, -0.16], ## corps redressé sur place, couché en pleine vitesse
	"bank": 0.30, "bank_most": 0.65, "brake": 0.035, ## elle s'incline dans les virages, se cabre pour freiner
	"glide": {"every": [2.5, 6.0], "seconds": 0.55, "arm": 0.24, "hand": 0.08}, ## en vol, elle plane un instant, ailes tendues
	"dive": 0.45, "rear": 0.40, ## morsure : bond en avant (m), corps cabré
	"hit": {"fall": 2.6, "tilt": 5.5}, ## coup reçu : elle tombe (m/s) et bascule (rad/s)
	## mort : chute (m/s²), ailes soulevées [bras, main], corps qui bascule ; au sol, à cette hauteur (m avant
	## « size »), ailes étalées [bras, main], couchée sur un côté, derniers battements (s)
	"dead": {"pull": 9.0, "up": [1.05, 0.75], "tumble": [-0.75, 1.3], "floor": 0.17, "flat": [-0.10, -0.06],
			"side": 0.32, "twitch": [0.95, 1.45]},
}
## Pattes, de l'avant vers l'arrière. hips : hanche droite ; yaw : ouverture vers l'avant ; reach :
## de la hanche au pied, au sol ; size : échelle ; bones : cuisse, jambe, pied ; lean : la pointe du
## pied est plus loin que la cheville. Les pas (spider_steps.gd), en mètres et m/s avant « size » : duty,
## part du tour où le pied est posé ; stride, chemin du pied au sol, au pas et à la vitesse « fast » ;
## gather, en course les pattes extrêmes se ramènent (part) ; ripple, d'une rangée à l'autre, avance du pas.
const SPIDER := {
	"hips": [Vector3(0.115, 0.40, -0.27), Vector3(0.150, 0.40, -0.18), Vector3(0.150, 0.40, -0.08), Vector3(0.120, 0.40, 0.02)],
	"yaw": [0.98, 0.36, -0.25, -0.92], "reach": [0.98, 0.84, 0.80, 1.04], "size": [1.06, 0.95, 0.92, 1.12],
	"bones": [0.58, 0.56, 0.30], "lean": 0.07,
	"belly": Vector3(0.0, 0.45, 0.12), ## le ventre pivote ici
	"stride": [0.50, 0.70], "fast": 5.0, "gather": 0.16, "duty": 0.58, "lift": 0.17, "ripple": 0.07,
	"going": [0.35, 0.20], ## elle marche dès que ses pieds vont à cette vitesse, s'arrête sous la seconde
	"restep": {"off": 0.07, "seconds": 0.17, "lift": 0.09, "stray": 0.05, "every": [0.5, 2.6]}, ## à l'arrêt, une patte se replace
	"tap": {"share": 0.22, "count": [4, 8], "rate": 4.0, "lift": 0.17, "reach": 0.13}, ## elle tâte le sol devant elle
	"bob": 0.014, "roll": 0.030, "low": 0.05, "tilt": 0.012, "bank": 0.05, ## corps : bas en course, penché quand il part, freine ou tourne
	"belly_beat": 0.045, "belly_drag": [0.10, 0.055], "belly_loose": [7.5, 0.55], ## ventre : il bat, traîne [quand le corps monte, tourne] ; ressort
	"rear": 0.44, "strike": 0.50, "hop": 0.10, ## morsure : elle se cabre, pattes avant levées, puis frappe
	"hit": {"drop": 3.2, "back": 2.0, "splay": 1.6}, ## coup reçu : corps qui s'écrase et recule (m/s), pattes écartées
	## mort (s) : elle s'affaisse, se retourne d'un spasme, replie ses pattes l'une après l'autre, tressaille
	"dead": {"buckle": 0.18, "sink": 0.24, "flip": 0.50, "hop": 0.30, "curl": [0.30, 0.75], "late": 0.40, "twitch": [1.75, 2.3, 3.1]},
}
const PUSH := 30.0     ## m/s² : départ ou arrêt le plus brusque que le corps ressent
const STILL := 4.0     ## s : une fois morte, elle ne bouge plus après
const BACK_SPAN := 0.9 ## m, avant « size » : du haut de la tête au haut du ventre
const LEGS := Steps.LEGS

var _wings: Array[Node3D] = []
var _hands: Array[Node3D] = []
var _thighs: Array[Node3D] = []
var _shins: Array[Node3D] = []
var _toes: Array[Node3D] = []
var _belly: Node3D
var _steps: Steps            ## les pas de l'araignée
var _going := 0.0            ## vitesse montrée (m/s)
var _slope := Vector3.ZERO   ## relief sous l'araignée, adouci
var _fall_line := Vector3.ZERO ## le même, comme il est (footing.gd)
var _glide := 0.0            ## 1 quand la chauve-souris plane
var _glide_in := 3.0
var _was_high := 0.0
var _side := 1.0             ## côté où elle tombe
var _fell := Transform3D.IDENTITY ## où était la tête (chauve-souris) quand elle est morte
var _pitch := Vector2.ZERO   ## ressorts (spring.gd) : valeur, vitesse
var _roll := Vector2.ZERO
var _drop := Vector2.ZERO
var _back := Vector2.ZERO
var _splay := Vector2.ZERO
var _sag := Vector2.ZERO     ## le ventre : tangage, lacet
var _swing := Vector2.ZERO
var _rng := RandomNumberGenerator.new()


func _build(_name: String) -> void:
	_rng.seed = int(_phase * 7919.0) + 41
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
		var homes: Array[Vector3] = []
		for k in LEGS:
			var thigh := _joint(_head, Vector3.ZERO, "patte")
			var shin := _joint(thigh, Vector3(SPIDER.bones[0], 0, 0), "patte_bas")
			_thighs.append(thigh)
			_shins.append(shin)
			_toes.append(_joint(shin, Vector3(SPIDER.bones[1], 0, 0), "patte_pied"))
			homes.append(_hip(k) * Vector3(1, 0, 1) + _out(k) * float(SPIDER.reach[_row(k)]))
		_steps = Steps.new()
		_steps.start(SPIDER, homes, _phase)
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


func play_hurt() -> void:
	super()
	if dying:
		return
	if _shape.form == "bat":
		_drop.y -= float(WING.hit.fall)
		_roll.y += float(WING.hit.tilt) * (1.0 if _rng.randf() < 0.5 else -1.0)
	else:
		_drop.y -= float(SPIDER.hit.drop)
		_back.y += float(SPIDER.hit.back)
		_splay.y += float(SPIDER.hit.splay)


func play_death() -> void:
	super()
	_side = 1.0 if _rng.randf() < 0.5 else -1.0
	_fell = _head.transform


func _animate(delta: float) -> void:
	if delta <= 0.0:
		return
	var turn := _turning(delta)
	var gone := _travel(delta)
	var was := _going
	_going = lerpf(_going, Vector2(gone.x, gone.z).length() / delta, Smooth.share(0.16, delta))
	var rear := 0.0
	var strike := 0.0
	if _bite >= 0.0:
		_bite += delta
		var k := clampf(_bite / BITE_SECONDS, 0.0, 1.0)
		rear = smoothstep(0.0, 0.38, k) * (1.0 - smoothstep(0.38, 0.62, k))
		strike = smoothstep(0.38, 0.62, k) * (1.0 - smoothstep(0.66, 1.0, k))
		if _bite >= BITE_SECONDS:
			_bite = -1.0
	var push := clampf((_going - was) / delta, -PUSH, PUSH)
	if _shape.form == "bat":
		_fly(delta, turn, push, rear, strike)
	else:
		_crawl(delta, gone, turn, push, rear, strike)
	if _hurt > 0.0:
		_hurt -= delta
		if _hurt <= 0.0:
			Flash.light(_meshes, false)


# --- Chauve-souris -----------------------------------------------------------

func _fly(delta: float, turn: float, push: float, rear: float, strike: float) -> void:
	var w := WING
	var pace := clampf(_going / float(w.fast), 0.0, 1.0)
	_plan_glide(delta, pace, rear + strike)
	_phase = fposmod(_phase + delta * float(w.rate) * (1.0 + float(w.hurry) * maxf(pace, rear)) * (1.0 - 0.85 * _glide), 1024.0)
	# L'aile s'abaisse pendant la part « down » du battement et remonte plus vite.
	var beat := fposmod(_phase, 1.0)
	var down := float(w.down)
	var turned := TAU * (beat / down * 0.5 if beat < down else 0.5 + (beat - down) / (1.0 - down) * 0.5)
	var full := 1.0 - _glide
	var falls := sin(turned) * full # + : l'aile s'abaisse et porte
	var arm := lerpf(float(w.rest) + float(w.beat) * cos(turned), float(w.glide.arm), _glide)
	var hand := lerpf(lerpf(w.hand[1], w.hand[0], smoothstep(-1.0, 1.0, sin(turned - float(w.late)))), float(w.glide.hand), _glide)
	_pitch = Spring.pull(_pitch, lerpf(w.pitch[0], w.pitch[1], pace) - float(w.brake) * push, 9.0, 0.35, delta)
	_roll = Spring.pull(_roll, clampf(turn * float(w.bank), -float(w.bank_most), float(w.bank_most)) + 0.05 * sin(_clock * 1.3), 8.0, 0.4, delta)
	_drop = Spring.pull(_drop, 0.0, 6.5, 0.25, delta)
	var wander := Vector3(sin(_clock * 1.9) + sin(_clock * 3.1 + 1.0), sin(_clock * 2.3 + 2.0) + sin(_clock * 3.7), 0) * 0.5
	_head.position = Vector3(wander.x * float(w.wander[1]),
			float(_shape.fly) + wander.y * float(w.wander[0]) - float(w.bob) * falls + _drop.x - 0.10 * _glide,
			0.12 * rear - float(w.dive) * strike)
	_head.basis = Basis.from_euler(Vector3(_pitch.x + float(w.nose) * cos(turned) * full + float(w.rear) * rear - 0.25 * strike,
			0.0, _roll.x)).scaled(Vector3.ONE * float(_shape.size))
	_spread(arm + 0.35 * rear - 0.30 * strike, hand, falls)


## De temps en temps, en plein vol, elle cesse de battre et plane.
func _plan_glide(delta: float, pace: float, busy: float) -> void:
	var how: Dictionary = WING.glide
	_glide_in -= delta
	if _glide_in < -float(how.seconds) or pace < 0.6 or busy > 0.0 or _hurt > 0.0:
		_glide_in = _rng.randf_range(how.every[0], how.every[1])
	_glide = lerpf(_glide, 1.0 if _glide_in < 0.0 else 0.0, Smooth.share(0.17, delta))


## Pose les deux ailes. up : angle du bras ; bend : angle de la main ; falls : + l'aile s'abaisse, - elle
## remonte ; level : roulis du corps à compenser, pour des ailes étalées au sol.
func _spread(up: float, bend: float, falls: float, level := 0.0) -> void:
	for k in 2:
		var side := -1.0 if k == 0 else 1.0
		_wings[k].rotation = Vector3(-float(WING.twist) * falls, side * float(WING.sweep) * falls, side * up - level)
		var axis: Vector3 = ((WING.fold - WING.wrist) * Vector3(side, 1, 1)).normalized()
		_hands[k].basis = Basis(axis, side * bend)


# --- Araignée ----------------------------------------------------------------

static func _row(k: int) -> int:
	@warning_ignore("integer_division")
	return k / 2


static func _hip(k: int) -> Vector3:
	return SPIDER.hips[_row(k)] * Vector3(-1.0 if k % 2 == 0 else 1.0, 1, 1)


## Vers où pointe la patte k, à plat.
static func _out(k: int) -> Vector3:
	var yaw: float = SPIDER.yaw[_row(k)]
	return Vector3(cos(yaw) * (-1.0 if k % 2 == 0 else 1.0), 0, -sin(yaw))


func _crawl(delta: float, gone: Vector3, turn: float, push: float, rear: float, strike: float) -> void:
	var s := SPIDER
	var size := float(_shape.size)
	_steps.advance(delta, gone / size, turn)
	if position.distance_squared_to(_trod) > Footing.STRIDE * Footing.STRIDE:
		_trod = position
		_fall_line = Footing.under(self, size * 0.8, size * 0.8)
	_slope = _slope.lerp(_fall_line, Smooth.share(0.14, delta))
	var step := _steps.phase * TAU
	var moving := _steps.moving
	_drop = Spring.pull(_drop, 0.0, 15.0, 0.35, delta)
	_back = Spring.pull(_back, 0.0, 9.0, 0.1, delta)
	_splay = Spring.pull(_splay, 0.0, 9.0, 0.1, delta)
	_pitch = Spring.pull(_pitch, clampf(push * float(s.tilt), -0.14, 0.14), 11.0, 0.4, delta)
	_roll = Spring.pull(_roll, clampf(turn * float(s.bank), -0.2, 0.2), 9.0, 0.3, delta)
	var high := float(s.bob) * sin(step * 2.0) * moving + 0.006 * sin(_clock * 1.7) - float(s.low) * _steps.pace \
			+ float(s.hop) * rear + _drop.x
	# Tout ce qu'elle fait se passe dans le plan du sol : elle en épouse la pente.
	_rig.transform = Transform3D(Basis.from_euler(Vector3(-atan(_slope.y), 0, atan(_slope.x))), Vector3(0, _slope.z, 0))
	_head.position = Vector3(0, high, 0.10 * rear - float(s.strike) * strike + _back.x) * size
	_head.basis = Basis.from_euler(Vector3(float(s.rear) * rear - 0.16 * strike + _pitch.x, 0,
			_roll.x + float(s.roll) * sin(step) * moving)).scaled(Vector3.ONE * size)
	var heave := clampf((high - _was_high) / delta, -2.5, 2.5)
	_was_high = high
	_sag = Spring.pull(_sag, float(s.belly_beat) * (sin(step * 2.0 - 0.9) * moving + 0.4 * sin(_clock * 1.7 - 0.6))
			+ float(s.belly_drag[0]) * heave - 0.5 * float(s.rear) * rear + 0.20 * strike, s.belly_loose[0], s.belly_loose[1], delta)
	_swing = Spring.pull(_swing, clampf(-turn * float(s.belly_drag[1]), -0.3, 0.3) + 0.03 * sin(step) * moving,
			s.belly_loose[0], s.belly_loose[1], delta)
	_belly.rotation = Vector3(_sag.x, _swing.x, 0)
	for k in LEGS:
		var side := -1.0 if k % 2 == 0 else 1.0
		var row := _row(k)
		var raised := rear if row == 0 else rear * 0.35 if row == 1 else 0.0
		var tip := _steps.feet[k] + _out(k) * _splay.x
		tip = tip.lerp(Vector3(0.42 * side, 1.12, -0.86), raised)
		tip += Vector3(0, 0, -0.30 * strike) if row < 2 else Vector3.ZERO
		_step(k, tip * size, maxf(raised, clampf(tip.y / float(s.lift), 0.0, 1.0) * 0.25))


## Plie la patte k pour que sa pointe arrive en tip (repère de la bête). hung : 0 le pied porte, 1 il pend, pointe devant.
func _step(k: int, tip: Vector3, hung: float) -> void:
	var s := SPIDER
	var long := float(s.size[_row(k)])
	var size := float(_shape.size)
	var flat := (tip / size - _hip(k)) * Vector3(1, 0, 1)
	var out := flat.normalized() if flat.length() > 0.15 else _out(k)
	var foot := float(s.bones[2]) * long
	var stand := (Vector3.UP * sqrt(maxf(foot * foot - pow(s.lean, 2.0), 0.0001)) - out * float(s.lean)).normalized()
	var hang := (-out * 0.55 - Vector3.UP * 0.75).normalized()
	var into := _head.transform.affine_inverse()
	_bend(k, _hip(k), into * (tip + stand.lerp(hang, hung).normalized() * foot * size), into * tip, long)


## hip, ankle, tip : repère du corps ; toward : côté où pointe le genou.
func _bend(k: int, hip: Vector3, ankle: Vector3, tip: Vector3, long: float, toward := Vector3.UP) -> void:
	var a := float(SPIDER.bones[0]) * long
	var b := float(SPIDER.bones[1]) * long
	var to := ankle - hip
	var far := clampf(to.length(), absf(a - b) + 0.01, a + b - 0.004)
	var dir := to.normalized()
	var pole := (toward - dir * dir.dot(toward)).normalized()
	var open := acos(clampf((a * a + far * far - b * b) / (2.0 * a * far), -1.0, 1.0))
	var bend := PI - acos(clampf((a * a + b * b - far * far) / (2.0 * a * b), -1.0, 1.0))
	var x := dir * cos(open) + pole * sin(open)
	var y := pole * cos(open) - dir * sin(open)
	_thighs[k].transform = Transform3D(Basis(x, y, x.cross(y)).scaled_local(Vector3.ONE * long), hip)
	_shins[k].rotation.z = -bend
	var foot := (tip - ankle).normalized()
	_toes[k].rotation.z = wrapf(atan2(foot.dot(y), foot.dot(x)) + bend, -PI, PI)


# --- Mort --------------------------------------------------------------------

func _animate_death(delta: float) -> void:
	if _dead_time <= STILL:
		if _shape.form == "bat":
			_plummet()
		else:
			_curl_up()
	if _dead_time > DEATH_SECONDS - 1.0:
		_rig.position.y -= 0.9 * delta


## Un petit sursaut de 0 à 1 autour de chacun de ces instants.
func _twitch(times: Array) -> float:
	var most := 0.0
	for at: float in times:
		most = maxf(most, sin(PI * clampf((_dead_time - at) / 0.22, 0.0, 1.0)))
	return most


## La chauve-souris tombe comme une pierre, ailes soulevées par l'air ; au sol elle rebondit à peine, ses
## ailes s'étalent, et battent encore faiblement.
func _plummet() -> void:
	var how: Dictionary = WING.dead
	var size := float(_shape.size)
	var low := float(how.floor) * size
	var high := maxf(_fell.origin.y - low, 0.05)
	var lands := sqrt(2.0 * high / float(how.pull))
	var fall := minf(_dead_time / lands, 1.0)
	var after := maxf(_dead_time - lands, 0.0)
	var settle := 1.0 - exp(-after * 7.0)
	var y := low + high * (1.0 - fall * fall) + 0.07 * size * absf(sin(after * 9.0)) * exp(-after * 6.0)
	_head.position = Vector3(_fell.origin.x, y, _fell.origin.z)
	var turned := Basis.from_euler(Vector3(lerpf(float(how.tumble[0]) * fall, 0.0, settle), float(how.tumble[1]) * _side * minf(_dead_time / lands * 0.7 + 0.3 * settle, 1.0),
			_side * float(how.side) * lerpf(fall, 1.0, settle)))
	var from := _fell.basis.orthonormalized()
	_head.basis = from.slerp(turned, smoothstep(0.0, 0.5, fall)).scaled(Vector3.ONE * size)
	var weak := _twitch(how.twitch)
	_spread(lerpf(lerpf(float(WING.rest), how.up[0], smoothstep(0.0, 0.5, fall)), float(how.flat[0]) + 0.22 * weak, settle),
			lerpf(how.up[1] * fall, float(how.flat[1]) + 0.35 * weak, settle), 0.0, _side * float(how.side) * settle)


## L'araignée s'affaisse, se retourne d'un spasme et roule sur son dos ; ses pattes se replient l'une
## après l'autre et tressaillent encore.
func _curl_up() -> void:
	var how: Dictionary = SPIDER.dead
	var size := float(_shape.size)
	var slow := sqrt(size)
	var buckle := smoothstep(0.0, float(how.buckle) * slow, _dead_time)
	var over := clampf((_dead_time / slow - float(how.buckle)) / float(how.flip), 0.0, 1.0)
	var after := maxf(_dead_time / slow - float(how.buckle) - float(how.flip), 0.0)
	var angle := PI * smoothstep(0.0, 1.0, over) + 0.16 * sin(after * 9.0) * exp(-after * 4.0)
	# Sur le dos, elle repose sur le haut de la tête et du ventre.
	var tops := Vector2(_meshes[_pieces.find("corps")].get_aabb().end.y, SPIDER.belly.y + _meshes[_pieces.find("ventre")].get_aabb().end.y)
	var lean := atan2(tops.y - tops.x, BACK_SPAN)
	var flat := smoothstep(0.4, 1.0, over)
	var turned := Basis(Vector3.BACK, _side * angle) * Basis(Vector3.RIGHT, lean * flat)
	var rest := (tops.x + tops.y) * 0.5
	var high := lerpf(-float(how.sink) * buckle, rest, smoothstep(0.0, 0.85, over)) + float(how.hop) * sin(PI * over)
	_head.basis = turned.scaled(Vector3.ONE * size)
	_head.position = Vector3(_side * 0.25 * over, high, 0) * size
	_belly.rotation = Vector3(-0.12 * flat, 0, 0)
	var into := _head.transform.affine_inverse()
	var up := (into.basis * Vector3.UP).normalized()
	var weak := _twitch(how.twitch) * 0.30
	for k in LEGS:
		var hip := _hip(k)
		var out := _out(k)
		var late := float(how.late) * fposmod(k * 0.37, 1.0)
		var curl := smoothstep(float(how.curl[0]) + late, float(how.curl[0]) + float(how.curl[1]) + late, _dead_time / slow)
		curl *= 1.0 - weak * fposmod(k * 0.61, 1.0)
		var long := float(SPIDER.size[_row(k)])
		var spread := _steps.feet[k] + out * 0.10 * buckle
		var open := (into * (spread * size)).lerp(hip + out * 0.92 - Vector3.UP * (0.40 - 0.20 * over), smoothstep(0.0, 0.35, over))
		var tip := _above(open.lerp(hip * Vector3(0.4, 1, 0.5) + out * 0.10 - Vector3.UP * 0.52, curl), 0.0)
		var ankle := _above(tip + (out * lerpf(-0.07, 0.24, curl) + Vector3.UP * lerpf(0.29, 0.14, curl)) * long, 0.05)
		_bend(k, hip, ankle, tip, long, up.lerp(out, 0.6 * flat)) # les genoux fuient le sol, puis s'écartent


## Ce point du corps, ramené au-dessus du sol d'au moins « gap » (m).
func _above(p: Vector3, gap: float) -> Vector3:
	var at := _head.transform * p
	at.y = maxf(at.y, gap)
	return _head.transform.affine_inverse() * at
