extends "res://src/view/keyed.gd"
## Comment une personne se couche, dort et se relève : un genou au sol, assise appuyée sur ses mains,
## puis étendue sur le dos, en chien de fusil sur le côté, ou assise en tailleur. Se relever, c'est
## refaire le même chemin à l'envers, plus vite s'il y a urgence. make_room() avant de se coucher,
## advance() à chaque image, puis fill() pose tout cela sur la pose qu'elle aurait debout. Apparence
## seule : le serveur dit qui dort, et où.

const Collapse := preload("res://src/view/collapse.gd")
const Footing := preload("res://src/view/footing.gd")

const SECONDS := 3.3   ## de debout à endormi
const DOWNED := 0.5    ## plus loin que cela, ses genoux ne la portent plus : tuée là, elle finit de se coucher
const LETS_GO := [1.0, 1.5] ## entre ces instants, elle pose à côté d'elle ce qu'elle tenait
## Le même chemin, tant de fois plus vite : pour se relever, ou s'enfuir d'un bond (à cette vitesse, run, en m/s),
## et quand la mort la prend là.
const PACE := {"rise": 1.4, "rush": 6.0, "run": 2.5, "slump": 2.6}
const BREATH := 4.4    ## secondes par souffle
const LOAD := 0.2      ## m : le dos plus chargé que cela (un fagot, des cages), elle dort sur le côté
const TURNS := [0.0, 0.6, -0.6, 1.2, -1.2, 1.9, -1.9, 2.5, -2.5, PI] ## les côtés où elle peut s'étendre, le plus proche d'abord (rad)
const LOW := 0.3       ## m : à cette hauteur, rien ne doit gêner son corps
## Ceux qui ont leur façon de dormir ; les autres, une sur deux, sur le dos ou sur le côté.
const HABITS := {"marchand_epices": "seat"} # son éventaire au cou, il ne peut pas s'étendre

## Se mettre à terre, commun à tous. Les grandeurs : celles de collapse.gd, plus turns, les pieds (comme
## foot_turn dans body_pose.gd), et limp, de 0 à 1 (en x).
const DOWN := {
	"waist": [[0.80, Vector3(0.0, 0.60, 0.02)], [1.50, Vector3(0.02, 0.20, 0.22)]],
	"hips": [[0.80, Vector3(-0.06, 0.0, 0.0)], [1.50, Vector3(0.45, 0.0, 0.02)]],
	"chest": [[0.80, Vector3(-0.36, 0.05, 0.02)], [1.50, Vector3(0.66, -0.06, -0.02)]],
	"head": [[0.80, Vector3(-0.55, 0.0, 0.0)], [1.50, Vector3(0.14, -0.08, 0.0)]],
	"hands": [
		[[0.80, Vector3(-0.15, 1.03, -0.37)], [1.50, Vector3(-0.41, 0.99, 0.33)]],
		[[0.80, Vector3(0.38, 0.92, -0.14)], [1.45, Vector3(0.38, 1.01, 0.35)]]],
	"elbows": [
		[[0.80, Vector3(-0.8, -0.5, 0.5)], [1.50, Vector3(-0.7, 0.0, 0.8)]],
		[[0.80, Vector3(0.8, -0.3, 0.6)], [1.45, Vector3(0.7, 0.0, 0.8)]]],
	"feet": [
		[[0.70, Vector3(-0.13, 0.0, -0.38)], [1.50, Vector3(-0.15, 0.0, -0.40)]],
		[[0.80, Vector3(0.13, 0.155, 0.42)], [1.16, Vector3(0.29, 0.06, 0.04)], [1.55, Vector3(0.17, 0.0, -0.48)]]],
	"turns": [
		[[0.70, Vector3(0.0, 0.06, 0.0)], [1.50, Vector3(0.0, 0.12, 0.0)]],
		[[0.80, Vector3(-1.15, -0.05, 0.0)], [1.16, Vector3(-0.30, -0.30, 0.0)], [1.55, Vector3(0.05, -0.16, 0.0)]]],
	"knees": [
		[[0.70, Vector3(-0.2, 0.3, -1.0)], [1.50, Vector3(-0.35, 1.0, -0.4)]],
		[[0.80, Vector3(0.15, -0.6, -0.8)], [1.16, Vector3(0.7, 0.6, -0.6)], [1.55, Vector3(0.35, 1.0, -0.4)]]],
	"limp": [[1.50, Vector3.ZERO]],
}

## Puis s'étendre, chacun à sa façon. breath : ce que son souffle ajoute à l'angle du buste (rad).
## reach : jusqu'où va son corps au sol (x, z ; m), la place qu'il lui faut entre les meubles.
const WAYS := {
	# Sur le dos, une main au ventre, un genou en l'air, la tête tournée.
	"back": {
		"waist": [[2.20, Vector3(0.01, 0.145, 0.15)], [2.90, Vector3(0.0, 0.125, 0.10)]],
		"hips": [[2.20, Vector3(1.15, 0.0, 0.02)], [2.80, Vector3(LYING, 0.0, 0.0)]],
		"chest": [[2.20, Vector3(1.05, -0.12, -0.04)], [2.90, Vector3(LYING, 0.0, 0.0)]],
		"head": [[2.20, Vector3(0.74, -0.06, 0.0)], [2.90, Vector3(LYING, 0.10, 0.0)], [3.30, Vector3(LYING, 0.42, 0.0)]],
		"hands": [
			[[2.15, Vector3(-0.50, 1.02, 0.16)], [2.90, Vector3(-0.52, 0.93, 0.08)]],
			[[2.20, Vector3(0.44, 1.08, 0.10)], [3.05, Vector3(0.03, 1.08, -0.20)]]],
		"elbows": [[[2.20, Vector3(-1.0, -0.2, 0.3)]], [[2.20, Vector3(1.0, -0.3, 0.4)], [3.05, Vector3(0.9, -0.4, 0.35)]]],
		"feet": [
			[[2.20, Vector3(-0.15, 0.0, -0.60)], [2.90, Vector3(-0.17, 0.015, -0.76)]],
			[[2.20, Vector3(0.17, 0.0, -0.46)], [2.90, Vector3(0.18, 0.0, -0.42)]]],
		"turns": [
			[[2.20, Vector3(0.40, 0.20, 0.0)], [2.90, Vector3(0.99, 0.43, 0.0)]],
			[[2.90, Vector3(0.0, -0.14, 0.0)]]],
		"knees": [[[2.90, Vector3(-0.6, 1.0, 0.0)]], [[2.90, Vector3(0.22, 1.0, 0.0)]]],
		"limp": [[2.90, Vector3.ZERO]],
		"breath": Vector3(0.022, 0.0, 0.0),
		"reach": [Vector2(0.0, 1.05), Vector2(-0.18, -0.88), Vector2(0.20, -0.60), Vector2(-0.55, 0.40), Vector2(0.50, 0.40)]},
	# En chien de fusil sur le côté droit : il s'accoude, bascule, une main sous la joue, l'autre à la hanche.
	"side": {
		"waist": [[2.20, Vector3(0.01, 0.235, 0.18)], [2.90, Vector3(0.02, 0.21, 0.14)]],
		"hips": [[2.20, Vector3(0.36, -0.45, -1.04)], [2.90, Vector3(0.09, -0.95, -1.50)]],
		"chest": [[2.20, Vector3(0.28, -0.39, -0.68)], [2.90, Vector3(0.50, -0.51, -1.00)]],
		"head": [[2.20, Vector3(0.14, -0.44, -0.60)], [2.95, Vector3(0.17, -0.60, -1.90)]],
		"hands": [
			[[2.20, Vector3(-0.14, 1.055, -0.26)], [2.95, Vector3(-0.155, 0.93, -0.17)]],
			[[2.20, Vector3(0.50, 1.11, -0.17)], [2.55, Vector3(0.55, 1.46, -0.20)], [2.95, Vector3(0.32, 1.51, -0.05)]]],
		"elbows": [[[2.90, Vector3(-0.7, 0.4, -0.2)]], [[2.20, Vector3(0.50, -0.35, 0.90)], [2.55, Vector3(0.0, -0.80, -0.55)], [2.95, Vector3(0.4, -0.5, -0.8)]]],
		"feet": [
			[[2.20, Vector3(0.0, 0.02, -0.43)], [2.95, Vector3(0.02, 0.083, -0.374)]],
			[[2.20, Vector3(0.12, 0.0, -0.46)], [2.95, Vector3(0.05, 0.0, -0.434)]]],
		"turns": [[[2.90, Vector3(-0.35, 0.0, 0.0)]], [[2.90, Vector3(-0.40, 0.0, 0.0)]]],
		"knees": [[[2.20, Vector3(0.6, 0.9, -0.2)], [2.90, Vector3(1.0, -0.20, 0.1)]], [[2.20, Vector3(0.9, 0.5, -0.2)], [2.90, Vector3(1.0, 0.0, 0.1)]]],
		"limp": [[2.20, Vector3.ZERO], [2.90, Vector3.RIGHT]],
		"breath": Vector3(0.022, 0.0, 0.0),
		"reach": [Vector2(0.72, 0.78), Vector2(0.05, -0.62), Vector2(0.45, -0.30), Vector2(-0.10, 0.45)]},
	# Assis en tailleur, la tête qui tombe.
	"seat": {
		"waist": [[2.40, Vector3(0.0, 0.20, 0.16)]],
		"hips": [[2.40, Vector3(0.12, 0.0, 0.0)]],
		"chest": [[2.40, Vector3(-0.16, 0.0, 0.0)]],
		"head": [[2.40, Vector3(-0.35, 0.0, 0.0)], [3.30, Vector3(-0.78, 0.06, 0.10)]],
		"hands": [[[2.40, Vector3(-0.224, 1.034, -0.414)]], [[2.40, Vector3(0.20, 1.00, -0.36)]]],
		"elbows": [[[2.40, Vector3(-0.95, -0.35, 0.45)]], [[2.40, Vector3(0.95, -0.35, 0.45)]]],
		"feet": [[[2.40, Vector3(0.10, 0.0, -0.14)]], [[2.40, Vector3(-0.08, 0.0, -0.32)]]],
		"turns": [[[2.40, Vector3(0.0, 0.9, 0.9)]], [[2.40, Vector3(0.0, -0.9, -0.9)]]],
		"knees": [[[2.40, Vector3(-1.0, 0.25, -0.3)]], [[2.40, Vector3(1.0, 0.25, -0.3)]]],
		"limp": [[2.40, Vector3.ZERO]],
		"breath": Vector3(0.022, 0.0, 0.0),
		"reach": [Vector2(0.0, 0.40), Vector2(0.0, -0.55), Vector2(-0.45, -0.20), Vector2(0.45, -0.20)]},
}

var at := 0.0    ## où elle en est, de 0 (debout) à SECONDS (endormie)
var turn := 0.0  ## de combien elle se tourne d'abord, pour avoir la place de s'étendre (rad)

var _habit := "" ## sa façon à elle (WAYS)
var _way := {}   ## DOWN, puis sa façon du moment
var _clock := 0.0
var _stood := BodyPose.new() ## la pose qu'elle aurait debout


## odd : ce qui change d'une personne à l'autre.
func _init(model: String, rig: BodyRig, odd: int) -> void:
	_mirror = 1.0 if odd % 2 == 0 else -1.0
	_clock = float(posmod(odd * 37, 100)) * 0.13
	_habit = HABITS.get(model, "side" if (odd / 2) % 2 == 0 or Collapse.thickness(rig, "back").y > LOAD else "back")
	_lie(_habit)


func _lie(way: String) -> void:
	_way = WAYS[way].duplicate()
	for part: String in DOWN:
		if part in ["hands", "elbows", "feet", "turns", "knees"]:
			_way[part] = [DOWN[part][0] + WAYS[way][part][0], DOWN[part][1] + WAYS[way][part][1]]
		else:
			_way[part] = DOWN[part] + WAYS[way][part]


## Choisit comment et de quel côté s'étendre, d'après les murs et les meubles : à sa façon si elle en a
## la place, sinon d'une autre qui en demande moins. person : elle, debout.
func make_room(person: Node3D) -> void:
	turn = 0.0
	if not person.is_inside_tree():
		return
	var least := INF
	for way: String in [_habit, "side", "seat"]:
		for angle: float in TURNS:
			var short := _short_of(person, way, angle)
			if short < least:
				least = short
				turn = angle
				_lie(way)
			if short <= 0.0:
				return


## Ce qui manque de place à son corps, au pire endroit (m).
func _short_of(person: Node3D, way: String, angle: float) -> float:
	var from := person.global_position + Vector3.UP * LOW
	var space := person.get_world_3d().direct_space_state
	var worst := 0.0
	for spot_: Vector2 in WAYS[way].reach:
		var to := from + person.global_basis * Vector3(spot_.x * _mirror, 0, spot_.y).rotated(Vector3.UP, angle)
		var hit := space.intersect_ray(PhysicsRayQueryParameters3D.create(from, to, Footing.FLOORS))
		if not hit.is_empty():
			worst = maxf(worst, to.distance_to(hit.position))
	return worst


## Étendue au sol, de 0 à 1.
func lying() -> float:
	return smoothstep(DOWN.waist[-1][0], SECONDS - 0.4, at)


## Ce qu'elle tenait : 0 dans ses mains, 1 au sol.
func let_go() -> float:
	return smoothstep(LETS_GO[0], LETS_GO[1], at)


## asleep : elle dort, ou va dormir ; speed : à quelle vitesse elle s'en va (m/s).
func advance(delta: float, asleep: bool, speed: float) -> void:
	_clock += delta
	var rate := 1.0 if asleep else -lerpf(PACE.rise, PACE.rush, clampf(speed / float(PACE.run), 0.0, 1.0))
	at = clampf(at + delta * rate, 0.0, SECONDS)


## Tuée à terre : elle finit de s'affaisser, sans plus respirer.
func slump(p: BodyPose, delta: float) -> void:
	at = minf(at + delta * float(PACE.slump), SECONDS)
	p.copy(_stood)
	fill(p)


## p : la pose qu'elle aurait debout, puis la sienne.
func fill(p: BodyPose) -> void:
	if at <= 0.0:
		return
	_stood.copy(p)
	var flat := lying()
	p.hips_at = _mirrored(spot(_way.waist, _mirrored(Body.WAIST + p.hips_at), at)) - Body.WAIST
	p.hips = _turned(spot(_way.hips, _turned(p.hips), at))
	p.chest = _turned(spot(_way.chest, _turned(p.chest), at) + (_way.breath as Vector3) * sin(_clock * TAU / BREATH) * flat)
	p.head = _turned(spot(_way.head, _turned(p.head), at))
	p.hang = p.hang.lerp(Vector3.DOWN, flat)
	p.limp = spot(_way.limp, Vector3.RIGHT * p.limp, at).x
	var held := 1.0 - smoothstep(0.0, 0.5, at)
	p.grip_k *= held
	p.slide *= held
	p.empty = 1.0 - held
	var trunk := BodyRig.trunk(p.hips_at, p.chest)
	for i in 2:
		var k := _side(i)
		p.hands[i] = above(trunk, _mirrored(spot(_way.hands[k], _mirrored(p.hands[i]), at)))
		p.poles[i] = elbow_above(trunk, i, p.hands[i], _mirrored(spot(_way.elbows[k], _mirrored(p.poles[i]), at)))
		p.knees[i] = _mirrored(spot(_way.knees[k], _mirrored(knee(p, i)), at))
		p.feet[i] = _mirrored(spot(_way.feet[k], _mirrored(p.feet[i]), at))
		p.foot_turn[i] = _turned(spot(_way.turns[k], _turned(p.foot_turn[i]), at))
