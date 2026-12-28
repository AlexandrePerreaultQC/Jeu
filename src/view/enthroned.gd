extends "res://src/view/keyed.gd"
## Le seigneur sur son trône (world/throne_hall.gd, SEAT), et comment il s'en lève : il se penche, pousse
## sur l'accoudoir, se dresse, puis marche jusqu'où il se tient. Le serveur, lui, l'avance dès son réveil :
## « lag » dit de combien son corps est en retard sur sa place, et il le rattrape d'un bon pas.
## advance() à chaque image, puis fill() pose tout cela sur la pose qu'il aurait debout. Apparence seule.

const SECONDS := 0.80 ## de assis à debout
const STRIDES := 0.30 ## à ces secondes d'être debout, il fait son premier pas
## Tout en mètres de son corps (il est plus grand que nature) : back, où il se dresse, derrière la place
## que lui donne le serveur ; most, son pas le plus vif (m/s) ; push, comme il s'élance (m/s²) ; brake,
## comme il ralentit en y arrivant.
const PACE := {"back": 0.28, "most": 4.6, "push": 12.0, "brake": 6.0}
const BREATH := {"every": 4.8, "chest": 0.014, "gaze": 0.10, "wander": 17.0} ## son souffle, et son regard qui erre

## De debout (0) à assis (SECONDS), dans le repère du modèle, mains comprises : la gauche tient l'accoudoir,
## la droite son épée dressée, le pommeau sur la cuisse.
const SEATED := {
	"waist": [[0.28, Vector3(0.0, 0.79, 0.07)], [0.54, Vector3(0.0, 0.60, 0.36)], [0.80, Vector3(0.0, 0.545, 0.53)]],
	"hips": [[0.28, Vector3(-0.22, 0.0, 0.0)], [0.54, Vector3(-0.30, 0.0, 0.0)], [0.80, Vector3(0.08, 0.0, 0.0)]],
	"chest": [[0.28, Vector3(-0.40, 0.06, 0.0)], [0.54, Vector3(-0.52, 0.04, 0.0)], [0.80, Vector3(0.13, -0.05, -0.03)]],
	"head": [[0.28, Vector3(-0.06, 0.0, 0.0)], [0.54, Vector3(-0.10, 0.0, 0.0)], [0.80, Vector3(-0.13, 0.03, 0.02)]],
	"hands": [
		[[0.28, Vector3(-0.42, 0.84, 0.08)], [0.50, Vector3(-0.47, 0.79, 0.24)], [0.80, Vector3(-0.47, 0.79, 0.27)]],
		[[0.28, Vector3(0.40, 0.86, -0.22)], [0.54, Vector3(0.32, 0.70, 0.02)], [0.80, Vector3(0.25, 0.635, 0.20)]]],
	"elbows": [
		[[0.28, Vector3(-0.7, -0.1, 0.8)], [0.80, Vector3(-0.55, -0.75, 0.5)]],
		[[0.28, Vector3(0.7, -0.3, 0.8)], [0.80, Vector3(0.8, -0.2, 0.6)]]],
	"feet": [
		[[0.28, Vector3(-0.16, 0.0, 0.0)], [0.80, Vector3(-0.18, 0.0, -0.02)]],
		[[0.28, Vector3(0.15, 0.0, 0.10)], [0.80, Vector3(0.16, 0.0, 0.10)]]],
	"turns": [
		[[0.28, Vector3(0.0, 0.20, 0.0)], [0.80, Vector3(0.0, 0.24, 0.0)]],
		[[0.28, Vector3(0.0, -0.20, 0.0)], [0.80, Vector3(0.0, -0.24, 0.0)]]],
	"knees": [[[0.28, Vector3(-0.25, 0.3, -1.0)], [0.80, Vector3(-0.28, 0.8, -0.8)]], [[0.28, Vector3(0.25, 0.3, -1.0)], [0.80, Vector3(0.28, 0.8, -0.8)]]],
	"blade": Vector3(0.20, 0.97, 0.10), "flat": Vector3(1.0, -0.2, 0.0), ## vers où pointe l'épée, et son plat
	"cape": Vector3(0.0, -0.75, 0.66), ## vers où elle tombe : elle traîne sur le siège derrière lui
}

var at := SECONDS ## où il en est, de 0 (debout) à SECONDS (assis)
var lag := 0.0    ## de combien son corps est derrière sa place (m de son corps)

var _stride := 0.0 ## à quelle allure il avance
var _clock := 0.0


## risen : la part déjà faite de son lever quand on le découvre.
func _init(risen: float) -> void:
	at = SECONDS * clampf(1.0 - risen * 2.0, 0.0, 1.0)
	lag = float(PACE.back) if risen <= 0.0 else 0.0


## wake : 0 endormi, 1 levé (creatures/boss_wake.gd) ; moved : ce que le serveur vient de l'avancer (m de son
## corps). Rend l'allure de son corps à lui (m/s).
func advance(delta: float, wake: float, moved: float) -> float:
	_clock += delta
	if wake <= 0.0:
		return 0.0
	at = maxf(at - delta, 0.0)
	lag += moved
	if at > STRIDES:
		return 0.0
	var want := minf(sqrt(2.0 * float(PACE.brake) * maxf(lag, 0.0)), float(PACE.most))
	if wake >= 1.0: # levé, il se bat déjà : il rattrape sa place même si elle s'éloigne
		want += maxf(moved, 0.0) / delta
	_stride = move_toward(_stride, want, float(PACE.push) * delta)
	lag = maxf(lag - _stride * delta, 0.0)
	return _stride


## Debout, à sa place : il n'y a plus rien à montrer.
func over() -> bool:
	return at <= 0.0 and lag < 0.02


## Assis, de 0 à 1.
func seated() -> float:
	return smoothstep(0.0, SECONDS, at)


## De combien le siège le descend et le recule, pour qui le voit de loin (m de son corps).
func sunk() -> Vector3:
	return (SEATED.waist[-1][1] - Body.WAIST) * seated() + Vector3(0, 0, lag)


## p : la pose qu'il aurait debout, puis la sienne.
func fill(p: BodyPose) -> void:
	if at <= 0.0:
		return
	var still := smoothstep(SECONDS * 0.6, SECONDS, at)
	var standing := BodyRig.trunk(p.hips_at, p.chest)
	p.hips_at = spot(SEATED.waist, Body.WAIST + p.hips_at, at) - Body.WAIST
	p.hips = spot(SEATED.hips, p.hips, at)
	p.chest = spot(SEATED.chest, p.chest, at) + Vector3(float(BREATH.chest) * sin(_clock * TAU / float(BREATH.every)) * still, 0, 0)
	p.head = spot(SEATED.head, p.head, at) + Vector3(0, float(BREATH.gaze) * sin(_clock * TAU / float(BREATH.wander)) * still, 0)
	var trunk := BodyRig.trunk(p.hips_at, p.chest)
	var back := trunk.affine_inverse()
	for i in 2:
		p.hands[i] = back * spot(SEATED.hands[i], standing * p.hands[i], at)
		p.poles[i] = spot(SEATED.elbows[i], p.poles[i], at)
		p.knees[i] = spot(SEATED.knees[i], knee(p, i), at)
		p.feet[i] = spot(SEATED.feet[i], p.feet[i], at)
		p.foot_turn[i] = spot(SEATED.turns[i], p.foot_turn[i], at)
	var k := seated()
	var upright := back.basis * Basis.looking_at(SEATED.blade, SEATED.flat)
	p.weapon = p.weapon.slerp(upright, k)
	p.fist_axis = p.fist_axis.lerp(-p.weapon.z, k)
	p.slide *= 1.0 - k
	p.grip_k *= 1.0 - k
	p.hang = p.hang.lerp(SEATED.cape, k)
