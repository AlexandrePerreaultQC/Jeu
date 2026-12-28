extends Node3D
## Chaque effet des pouvoirs une fois, tous visibles au même moment : la carte graphique
## prépare leurs couleurs derrière l'écran de chargement (warmup.gd), pas au premier Dash.
## Tout sort de LOOKS et de BURSTS : un pouvoir ajouté y passe sans rien changer ici.

const Looks := preload("res://src/powers/power_looks.gd")
const AltarView := preload("res://src/view/powers/altar_view.gd")
const BearerView := preload("res://src/view/powers/bearer_view.gd")
const BurstView := preload("res://src/view/powers/burst_view.gd")
const FireView := preload("res://src/view/powers/fire_view.gd")
const Ghosts := preload("res://src/view/powers/ghosts.gd")
const BodyRig := preload("res://src/view/body_rig.gd")

const MOMENT := 0.3 ## secondes après leur départ : les ailes sont ouvertes, les lueurs parues
const SPEED := 1.0  ## la boule de feu reste devant la caméra (m/s)


## at : où les montrer, dans le monde.
func setup(at: Vector3) -> void:
	top_level = true # les effets d'une partie parlent en places du monde
	global_transform = Transform3D.IDENTITY
	var level := func(_x: float, _z: float) -> float: return at.y
	var rig := BodyRig.new()
	add_child(rig)
	rig.build()
	rig.position = at
	var ghosts := Ghosts.new()
	add_child(ghosts)
	for key: String in Looks.LOOKS:
		if Looks.LOOKS[key].has("altar"):
			var altar := AltarView.new()
			add_child(altar)
			altar.setup(key, at, level)
			altar.pray(0.5, at + Vector3.UP)
			altar.advance(MOMENT, true, at)
		var bearer := BearerView.new()
		add_child(bearer)
		var held := key if Looks.LOOKS[key].has("aura") else ""
		for step in 2: # la première image des rubans ne fait que poser leur départ
			bearer.show_state({"key": held, "runs": [key], "cast": true}, at + Vector3.RIGHT * 0.2 * step, rig, true, MOMENT)
		if Looks.LOOKS[key].has("ghosts"):
			ghosts.drop(at, Vector3.FORWARD, key)
			ghosts.glaze(rig, key, MOMENT * 4.0)
	ghosts.advance(MOMENT * 0.5)
	for kind: String in Looks.BURSTS:
		var burst := BurstView.new()
		add_child(burst)
		burst.pop(kind, Looks.LOOKS.keys()[0], at, level)
		burst.advance(MOMENT)
	var ball := FireView.new()
	add_child(ball)
	ball.fly(at + Vector3.UP, Vector3.RIGHT, SPEED)
	ball.advance(MOMENT)
