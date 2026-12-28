extends Node3D
## Ce qu'une attaque de boss fait voir dans une de ses zones : un menhir tombe, des ronces
## poussent, une lame file, un pin s'abat. zone_marks.gd en met une dans chaque zone annoncée et lui
## donne l'heure ; apparence seule. Ajouter une chose : une entrée dans THINGS.
##
## L'attaque nomme la chose et la façon dont elle vient (creatures/boss_catalog.gd) : « falls » du
## ciel, « rises » du sol, « shoots » file le long du couloir ou s'ouvre avec le cône, « rolls » y
## roule, « topples » s'y abat comme un arbre. Les formes viennent des modèles des boss (tools/concepts/ia/projectiles.py) :
## debout sur leur pied, hautes de 1 m.

const Body := preload("res://src/view/body_parts.gd")
const Decor := preload("res://src/view/decor.gd")
const MeshBuilder := preload("res://src/world/mesh_builder.gd")
const LightWall := preload("res://shaders/light_wall.gdshader")

const WAYS: Array[String] = ["falls", "rises", "shoots", "rolls", "topples"]

## piece : sa forme ; paint : son image (celle de sa famille) ; along : où va sa pointe dans sa pièce
## (en haut) ; ou flames ou spark : [couleur du pied (ou du cœur), de la pointe], une flamme ou une
## étoile faite ici ; ou wall : un mur de lumière (shaders/light_wall.gdshader), haut de « tall ».
## tall : sa hauteur, au hasard entre deux (m), ou share : tant de fois le rayon de sa zone (wide :
## c'est sa largeur). Combien : spread, dans un rond, [[combien, à cette part du rayon]] ; every,
## dans un couloir ou un cône, une tous les tant de mètres ; pack, tant côte à côte en l'air.
## lean : penchée d'au plus tant (degrés) ; flip : la pointe en bas ; sunk : part plantée dans le
## sol ; lift : elle flotte à tant du sol (m) ; slant : elle tombe de biais (m de côté par m de haut) ;
## tumble : elle culbute en tombant (rad/s) ; spin : elle tourne sur elle-même (rad/s) ; bob : elle
## flotte de bas en haut (m) ; flicker : elle danse comme une flamme ; grow : elle grandit et
## rapetisse, au lieu de sortir du sol et d'y rentrer ; sweep : elle court le long du couloir en tant
## de secondes ; laid : elle est couchée le long du couloir ; seconds : son vol dure tant ; stream :
## elles partent l'une après l'autre, en tant de secondes ; swell : elle grossit en s'éloignant ;
## back : elle revient vers le boss.
## stay : reste tant après l'impact (s), si la zone ne dure pas ; dust : nuage de l'impact (m).
## shoots, rises… : ce qui change quand elle vient de cette façon ; lane : ce qui la remplace, sorti
## du sol, dans un couloir de la même attaque.
## held : dans les mains d'un boss qui la lance (boss_view.gd) : sa taille (m), et lying : en travers.
const THINGS := {
	# --- À tous ---
	"rock": {"piece": "rocher_lance", "paint": "monstres", "share": 0.85, "tumble": 5.0, "sunk": 0.15, "dust": 1.6},
	"fire": {"flames": [Color(1.0, 0.86, 0.34), Color(1.0, 0.30, 0.04)], "tall": [1.7, 2.3], "flicker": true, "grow": true,
			"spread": [[1, 0.0], [2, 0.45]], "stay": 0.7},
	"frost": {"piece": "dragon_roi_glace", "share": 0.75, "flip": true, "sunk": 0.25, "lean": 10.0, "dust": 0.8, "stay": 0.6},
	"jet": {"flames": [Color(1.0, 0.90, 0.46), Color(1.0, 0.26, 0.03)], "tall": [2.2, 3.0], "pack": 16, "lift": 1.1,
			"seconds": 0.6, "stream": 0.55, "swell": true, "spin": 3.0},
	"spear": {"piece": "lance", "paint": "armes", "along": Vector3.FORWARD, "tall": [2.6, 2.8], "flip": true, "sunk": 0.16,
			"lean": 14.0, "dust": 0.6},
	# --- Porteur de menhirs ---
	"menhir": {"piece": "sorcier_menhirs_menhir", "share": 1.15, "lean": 8.0, "sunk": 0.10, "dust": 2.4, "stay": 1.1,
			"held": 1.9, "lying": true},
	"stone": {"piece": "sorcier_menhirs_pierre", "tall": [1.7, 2.6], "every": 1.45, "lean": 9.0, "sunk": 0.08, "dust": 0.9},
	"rune": {"piece": "sorcier_menhirs_rune", "share": 1.75, "wide": true, "lift": 0.12, "spin": 0.5, "bob": 0.06, "grow": true},
	# --- Sorcier-corbeau ---
	"raven": {"piece": "sorcier_corbeau_corbeau", "tall": [0.9, 1.2], "pack": 3, "flip": true, "slant": 0.8, "stay": 0.0,
			"shoots": {"pack": 7, "lift": 1.2, "seconds": 0.5}},
	"feather": {"piece": "sorcier_corbeau_plume", "tall": [1.0, 1.4], "pack": 3, "lift": 1.1, "spin": 9.0, "seconds": 0.32},
	"wisp": {"flames": [Color(0.92, 1.0, 0.80), Color(0.10, 0.85, 0.32)], "tall": [0.8, 1.3], "spread": [[3, 0.5]], "lift": 0.55,
			"bob": 0.22, "spin": 1.2, "flicker": true, "grow": true},
	"soul": {"flames": [Color(0.92, 1.0, 0.80), Color(0.10, 0.85, 0.32)], "tall": [0.9, 1.5], "pack": 11, "lift": 1.2,
			"seconds": 0.7, "stream": 0.7, "spin": 4.0, "back": true},
	# --- Le Gisant ---
	"slab": {"piece": "chevalier_gisant_tombe", "share": 1.3, "lean": 6.0, "sunk": 0.07, "dust": 2.6, "stay": 1.3,
			"held": 2.0, "lying": true},
	"grave": {"piece": "chevalier_gisant_tombe", "tall": [1.9, 2.5], "every": 1.35, "lean": 7.0, "sunk": 0.06, "dust": 0.9},
	"glass": {"piece": "chevalier_gisant_eclat", "tall": [1.2, 1.4], "lift": 1.1, "spin": 7.0},
	"ray": {"wall": {"low": Color(0.18, 0.30, 1.0), "middle": Color(0.58, 0.22, 1.0), "high": Color(1.0, 0.22, 0.30), "panes": 2.2},
			"tall": [4.6, 4.6]},
	# --- Chevalier aux ronces ---
	"bramble": {"piece": "chevalier_ronces_ronce", "tall": [1.2, 1.9], "spread": [[1, 0.0], [5, 0.62]], "lean": 12.0, "grow": true},
	"rose": {"piece": "chevalier_ronces_rose", "share": 1.3, "wide": true, "lift": 0.05, "grow": true},
	"petal": {"piece": "chevalier_ronces_petale", "tall": [0.55, 0.85], "pack": 9, "lift": 1.1, "spin": 8.0,
			"seconds": 0.5, "stream": 0.2},
	"vine": {"piece": "chevalier_ronces_liane", "tall": [1.5, 1.9], "every": 1.0, "lift": 0.35, "lean": 14.0, "laid": true,
			"sweep": 0.16, "grow": true, "stay": 0.4},
	# --- Armure aux neuf épées ---
	"blade": {"piece": "epee_neuvieme_lame", "tall": [2.2, 2.5], "flip": true, "sunk": 0.20, "lean": 12.0, "dust": 0.5,
			"shoots": {"tall": [2.0, 2.1], "lift": 1.1, "dust": 0.0}},
	"cold_flame": {"flames": [Color(0.80, 1.0, 1.0), Color(0.05, 0.55, 0.85)], "tall": [1.3, 2.0], "flicker": true,
			"grow": true, "spread": [[1, 0.0], [4, 0.6]]},
	# --- Idole d'obsidienne ---
	"obsidian": {"piece": "golem_obsidienne_obsidienne", "tall": [1.7, 2.5], "every": 1.6, "spread": [[1, 0.0], [3, 0.6]],
			"lean": 8.0, "dust": 0.8, "shoots": {"piece": "golem_obsidienne_lame", "tall": [1.8, 2.1], "lift": 1.2, "spin": 10.0, "dust": 0.0}},
	"crag": {"piece": "golem_obsidienne_obsidienne", "share": 1.15, "flip": true, "sunk": 0.2, "lean": 12.0, "tumble": 3.0, "dust": 1.8,
			"stay": 1.0, "held": 1.7},
	# --- Vieux Roi des glaces ---
	"harpoon": {"piece": "dragon_roi_harpon", "tall": [4.0, 4.6], "flip": true, "sunk": 0.12, "lean": 16.0, "slant": 0.5,
			"dust": 1.0, "stay": 1.2},
	"ice": {"piece": "dragon_roi_glace", "tall": [1.9, 3.0], "every": 1.7, "lean": 10.0, "dust": 0.8},
	"frostbed": {"piece": "dragon_roi_glace", "tall": [0.5, 1.1], "spread": [[2, 0.12], [7, 0.72]], "lean": 26.0, "grow": true},
	# --- Dragon des aurores ---
	"star": {"spark": [Color(1.0, 1.0, 0.92), Color(0.16, 0.92, 0.78)], "tall": [2.3, 2.8], "lift": 0.35, "tumble": 9.0, "spin": 2.0, "bob": 0.12,
			"grow": true, "stay": 1.5, "lane": {"wall": {"low": Color(0.55, 1.0, 0.85), "middle": Color(0.35, 0.85, 1.0),
			"high": Color(0.75, 0.55, 1.0)}, "tall": [2.4, 2.4], "stay": 0.6}},
	"glimmer": {"flames": [Color(0.42, 1.0, 0.62), Color(0.40, 0.22, 1.0)], "tall": [2.2, 3.4], "spread": [[1, 0.0], [3, 0.55]],
			"spin": 1.2, "flicker": true, "grow": true},
	"curtain": {"wall": {"low": Color(0.12, 1.0, 0.55), "middle": Color(0.10, 0.65, 0.95), "high": Color(0.62, 0.22, 1.0), "sway": 0.35},
			"tall": [7.0, 7.0], "stay": 1.0},
	# --- Dormeur sous la colline ---
	"boulder": {"piece": "rocher_lance", "paint": "monstres", "share": 0.95, "tumble": 4.0, "sunk": 0.15, "dust": 2.0, "stay": 1.0},
	"pine": {"piece": "dragon_colline_pin", "dust": 2.4, "stay": 1.4},
	"runestone": {"piece": "dragon_colline_stele", "tall": [2.8, 3.3], "lean": 6.0, "sunk": 0.08, "dust": 1.2},
	"root": {"piece": "dragon_colline_racine", "tall": [1.3, 2.1], "every": 1.25, "lean": 12.0, "sweep": 0.22, "dust": 0.6},
}
const FALL_SECONDS := 0.45   ## une chute dure tant, et finit à l'impact
const FALL_HEIGHT := 14.0
const RISE_SECONDS := 0.16   ## ce qui sort du sol finit de sortir à l'impact
const RISE_OVER := 0.14      ## il dépasse un instant sa hauteur, de cette part
const SHOOT_SECONDS := 0.24  ## le long du couloir ; l'impact est au milieu du trajet
const ROLL_SECONDS := 0.60
const ROLL_LEAD := 0.25      ## elle en a déjà parcouru cette part à l'impact
const TOPPLE_SECONDS := 0.70 ## l'arbre s'abat en tant de secondes
const SPROUT_SECONDS := 0.30 ## … après être sorti du sol en tant de secondes
const LEAVE_SECONDS := 0.45  ## tout rentre dans le sol
const STAY := 0.8            ## reste tant après l'impact, sans « stay » ni zone qui dure
const RING_EVERY := 2.4      ## dans un anneau, une chose tous les tant de mètres
const CONE_EVERY := 2.0      ## dans un cône, un rang tous les tant de mètres
const DUST := {"color": Color(0.66, 0.58, 0.46, 0.7), "puffs": 7, "seconds": 0.9}

static var _meshes := {}     ## forme -> [maillage, transformation qui la met debout, haute de 1 m]
static var _dust_paint: StandardMaterial3D

var _look := {}
var _way := ""
var _zone := {}
var _clock := 0.0
var _over := 0.0             ## elle s'en va tant de secondes après l'impact
var _many: MultiMeshInstance3D
var _wall: ShaderMaterial
var _upright := Transform3D.IDENTITY
var _spots: Array[Dictionary] = [] ## chaque exemplaire : at, turn, lean, tall, late
var _puffs: MultiMeshInstance3D
var _busy := 0.0             ## secondes après l'impact où elle bouge encore
var _still := false          ## plus rien ne bouge jusqu'à son départ


## La façon dont l'attaque fait venir sa chose, « » si elle n'en a pas.
static func way_of(move: Dictionary) -> String:
	for way in WAYS:
		if move.has(way):
			return way
	return ""


## La chose qu'un boss tient au-dessus de sa tête avant de la lancer : {mesh, paint, at, lying}.
static func held(move: Dictionary) -> Dictionary:
	var name: String = move.get(way_of(move), "rock") if way_of(move) != "" else "rock"
	var look: Dictionary = THINGS[name if THINGS[name].has("held") else "rock"]
	var form := _form(look)
	var size := float(look.get("held", 1.0))
	var turn := Basis(Vector3.BACK, PI * 0.5) if look.get("lying", false) else Basis.IDENTITY
	return {"mesh": form[0], "paint": _paint(look),
			"at": Transform3D(turn.scaled(Vector3.ONE * size), turn * Vector3(0, -0.5 * size, 0)) * (form[1] as Transform3D)}


## zone : celle de boss_moves.zones_for ; ground : hauteur du sol à (en travers, devant), dans le
## repère de la zone.
func setup(move: Dictionary, zone: Dictionary, ground: Callable) -> void:
	_way = way_of(move)
	_zone = zone
	_look = (THINGS[move[_way]] as Dictionary).duplicate()
	_look.merge(_look.get(_way, {}), true)
	if zone.shape == "line" and _look.has("lane"):
		_look.merge(_look.lane, true)
		_way = "rises"
	_over = maxf(float(zone.get("linger", 0.0)), float(_look.get("stay", STAY)))
	_busy = maxf(ROLL_SECONDS, float(_look.get("seconds", 0.0))) + float(_look.get("sweep", 0.0)) + float(_look.get("stream", 0.0))
	var rng := RandomNumberGenerator.new()
	rng.seed = hash(zone.pos) # la même chose chez tous les joueurs
	for p: Vector2 in _places(rng):
		_spots.append({"at": Vector3(p.x, ground.call(p.x, p.y), p.y), "turn": rng.randf() * TAU,
				"lean": deg_to_rad(float(_look.get("lean", 0.0))) * rng.randf_range(0.2, 1.0),
				"tall": _tall(rng), "late": -p.y / maxf(float(zone.length), 1.0) if zone.shape == "line" else rng.randf() * 0.2,
				"aim": deg_to_rad(float(zone.angle)) * rng.randf_range(-0.85, 0.85) if zone.shape == "cone" else 0.0,
				"start": rng.randf() * float(_look.get("stream", 0.0))})
	if _look.has("wall"):
		_build_wall()
	else:
		_build_many()
	visible = false


## left : secondes avant l'impact, négatif ensuite.
func run(left: float, delta: float) -> void:
	_clock += delta
	if left <= 0.0 and _puffs == null and _dusty():
		_build_dust()
	if _puffs != null:
		_blow(-left)
	if _wall != null:
		visible = left < RISE_SECONDS
		_wall.set_shader_parameter("power", _risen(left, 0.0) * (1.0 - _leaving(-left)))
		return
	var moving := _look.has("spin") or _look.has("bob") or _look.has("flicker")
	var settled := -left > _busy and -left < _over
	if _still and settled:
		return
	_still = settled and not moving
	var shown := false
	for k in _spots.size():
		var at := _place(_spots[k], left)
		shown = shown or at.basis.y != Vector3.ZERO
		_many.multimesh.set_instance_transform(k, at * _upright)
	visible = shown or _puffs != null


func finished(left: float) -> bool:
	return -left > maxf(_over + LEAVE_SECONDS, float(DUST.seconds) if _dusty() else 0.0)


func _dusty() -> bool:
	return float(_look.get("dust", 0.0)) > 0.0


# --- Où, combien -----------------------------------------------------------------------------------

func _tall(rng: RandomNumberGenerator) -> float:
	if _way == "topples":
		return _zone.length
	if _way == "rolls":
		return _zone.width
	if _look.has("share"):
		return float(_look.share) * (float(_zone.radius) if _zone.shape != "line" else float(_zone.width) * 0.5)
	return rng.randf_range(_look.tall[0], _look.tall[1])


## Les pieds des exemplaires, dans le repère de la zone (x en travers, y vers l'arrière).
func _places(rng: RandomNumberGenerator) -> Array[Vector2]:
	var out: Array[Vector2] = []
	if _look.has("wall"):
		return [Vector2.ZERO]
	if _zone.shape == "line":
		var side := float(_zone.width) * 0.5
		if _look.has("laid") or _way == "rises": # en rang
			var count := maxi(roundi(float(_zone.length) / float(_look.get("every", 1.5))), 1)
			for k in count:
				out.append(Vector2(rng.randf_range(-0.3, 0.3) * side, -(k + 0.5) * float(_zone.length) / count))
		elif _look.has("pack"): # en l'air : côte à côte, un peu décalées
			for k in int(_look.pack):
				out.append(Vector2(rng.randf_range(-0.8, 0.8) * side, rng.randf() * 1.6))
		else:
			out.append(Vector2.ZERO)
		return out
	var outer := float(_zone.radius)
	if _zone.shape == "cone":
		if _way == "shoots": # toutes de lui, chacune dans sa direction
			for k in int(_look.get("pack", 1)):
				out.append(Vector2.ZERO)
			return out
		var step := float(_look.get("every", CONE_EVERY))
		for k in floori(outer / step):
			var r := (k + 0.5 + rng.randf_range(-0.2, 0.2)) * step
			var half := deg_to_rad(float(_zone.angle)) * 0.8
			var across := maxi(roundi(2.0 * half * r / (step * 1.4)), 1)
			for i in across:
				out.append(Vector2.from_angle(-PI * 0.5 + half * ((i + rng.randf()) * 2.0 / across - 1.0)) * r)
		return out
	if float(_zone.inner) > 0.0:
		var r := (outer + float(_zone.inner)) * 0.5
		var around := maxi(roundi(TAU * r / RING_EVERY), 3)
		for k in around:
			out.append(Vector2.from_angle(TAU * (k + rng.randf() * 0.4) / around) * r)
		return out
	var turn := rng.randf() * TAU
	for ring: Array in _look.get("spread", [[int(_look.get("pack", 1)), 0.4 if _look.has("pack") else 0.0]]):
		for k in int(ring[0]):
			out.append(Vector2.from_angle(turn + TAU * k / float(ring[0]) + rng.randf() * 0.5)
					* outer * float(ring[1]) * rng.randf_range(0.85, 1.1))
	return out


# --- L'heure -----------------------------------------------------------------------------------------

## De 0 (sous le sol) à 1 (sortie), en dépassant un instant.
func _risen(left: float, late: float) -> float:
	var u := clampf(1.0 - (left + late) / RISE_SECONDS, 0.0, 1.0)
	return u * (1.0 + RISE_OVER * sin(u * PI))


func _leaving(gone: float) -> float:
	return clampf((gone - _over) / LEAVE_SECONDS, 0.0, 1.0)


## La place d'un exemplaire à cette heure ; une base nulle : on ne le voit pas.
func _place(spot: Dictionary, left: float) -> Transform3D:
	var nothing := Transform3D(Basis.from_scale(Vector3.ZERO), spot.at)
	var tall: float = spot.tall
	var away := _leaving(-left)
	if away >= 1.0:
		return nothing
	var at: Vector3 = spot.at
	var turn := Basis(Vector3.UP, float(spot.turn) + _clock * float(_look.get("spin", 0.0)))
	var lean := Basis(Vector3.UP, float(spot.turn)) * Basis(Vector3.RIGHT, float(spot.lean)) * Basis(Vector3.UP, -float(spot.turn))
	var size := tall
	var sunk := float(_look.get("sunk", 0.0)) * tall
	if _look.get("grow", false):
		size *= 1.0 - away * away
	else:
		sunk += away * tall * 1.05
	var high := size
	if _look.get("flicker", false):
		high *= 1.0 + 0.14 * sin(_clock * 11.0 + float(spot.turn) * 5.0) + 0.07 * sin(_clock * 27.0 + float(spot.turn) * 9.0)
	at.y += float(_look.get("lift", 0.0)) + float(_look.get("bob", 0.0)) * sin(_clock * 2.4 + float(spot.turn))
	match _way:
		"falls":
			if left > FALL_SECONDS:
				return nothing
			var f := 1.0 - clampf(left / FALL_SECONDS, 0.0, 1.0)
			var up := FALL_HEIGHT * (1.0 - f * f)
			at += Vector3(float(_look.get("slant", 0.0)) * up, up, 0).rotated(Vector3.UP, float(spot.turn))
			if left > 0.0 and _look.has("slant"): # il pique dans le sens de sa chute
				lean = Basis(Vector3.UP, float(spot.turn)) * Basis(Vector3.BACK, -atan(float(_look.slant)))
				turn = Basis.IDENTITY
			if _look.has("tumble"):
				turn = Basis(Vector3(1, 0.3, 0.2).normalized(), maxf(left, 0.0) * float(_look.tumble)) * turn
		"rises":
			var late := float(spot.late) * float(_look.get("sweep", 0.0))
			var out := _risen(left, late)
			if out <= 0.0:
				return nothing
			if _look.get("grow", false):
				size *= out
				high *= out
			else:
				sunk += (1.0 - out) * tall
		"shoots":
			if _look.has("laid"): # elle court au ras du sol et reste
				var out := _risen(left, float(spot.late) * float(_look.sweep))
				if out <= 0.0:
					return nothing
				var lying := Basis(Vector3.RIGHT, -PI * 0.5) * Basis(Vector3.UP, float(spot.turn))
				return Transform3D((lean * lying).scaled_local(Vector3.ONE * size * out), at + Vector3(0, 0, tall * 0.5))
			var part := 0.5 - (left + float(spot.start)) / float(_look.get("seconds", SHOOT_SECONDS))
			if part <= 0.0 or part >= 1.0:
				return nothing
			if _look.get("back", false):
				part = 1.0 - part
			var toward := Basis(Vector3.UP, -float(spot.aim))
			at += toward * Vector3(0, 0, -part * maxf(float(_zone.length), float(_zone.radius)))
			var along := toward * Basis(Vector3.RIGHT, -PI * 0.5) * Basis(Vector3.UP, float(spot.turn) + _clock * float(_look.get("spin", 0.0)))
			return Transform3D(along.scaled_local(Vector3.ONE * tall * (0.25 + 0.75 * part if _look.get("swell", false) else 1.0)), at)
		"rolls":
			var part := clampf(ROLL_LEAD - left / ROLL_SECONDS, 0.0, 1.0)
			if part <= 0.0:
				return nothing
			var round := tall * 0.2
			var path := part * float(_zone.length)
			var rolled := Basis(Vector3.RIGHT, -path / round) * Basis(Vector3.BACK, -PI * 0.5)
			return Transform3D(rolled.scaled_local(Vector3.ONE * tall),
					Vector3(0, at.y + round * (1.0 - away * 2.5), -path) + rolled * Vector3(0, -0.5 * tall, 0))
		"topples":
			var out := clampf(1.0 - (left - TOPPLE_SECONDS) / SPROUT_SECONDS, 0.0, 1.0)
			if out <= 0.0:
				return nothing
			var k := clampf(1.0 - left / TOPPLE_SECONDS, 0.0, 1.0)
			var down := Basis(Vector3.RIGHT, -PI * 0.5 * k * k * k) * turn
			return Transform3D(down.scaled_local(Vector3.ONE * tall), at + Vector3.UP * (0.25 * k - (1.0 - out) * tall - away * tall * 0.2))
	var basis := lean * turn
	if _look.get("flip", false):
		basis = basis * Basis(Vector3.RIGHT, PI)
		at += basis * Vector3(0, -tall + sunk, 0)
	else:
		at -= basis * Vector3(0, sunk, 0)
	return Transform3D(basis.scaled_local(Vector3(size, high, size)), at)


# --- Formes ------------------------------------------------------------------------------------------

## Sa forme, et ce qui la met debout sur l'origine, haute (ou large) de 1 m.
static func _form(look: Dictionary) -> Array:
	var key: String = look.get("piece", str(look.get("flames", look.get("spark", ""))))
	if not _meshes.has(key):
		var mesh: Mesh = Body.piece(look.piece) if look.has("piece") else _flames(look.flames) if look.has("flames") else _spark(look.spark)
		var along: Vector3 = look.get("along", Vector3.UP)
		var up := Basis(Quaternion(along, Vector3.UP)) if along != Vector3.UP else Basis.IDENTITY
		var box := Transform3D(up, Vector3.ZERO) * mesh.get_aabb()
		var size := maxf(box.size.x, box.size.z) if look.get("wide", false) else box.size.y
		var middle := box.get_center()
		_meshes[key] = [mesh, Transform3D(up.scaled(Vector3.ONE / size), Vector3(-middle.x, -box.position.y, -middle.z) / size)]
	return _meshes[key]


static func _paint(look: Dictionary) -> Material:
	if not look.has("piece"):
		return null # ses couleurs sont dans sa forme
	var piece: String = look.piece
	return Body.own_paint({}, look.get("paint", piece.left(piece.rfind("_"))))


func _build_many() -> void:
	var form := _form(_look)
	_upright = form[1]
	_many = MultiMeshInstance3D.new()
	_many.multimesh = MultiMesh.new()
	_many.multimesh.transform_format = MultiMesh.TRANSFORM_3D
	_many.multimesh.mesh = form[0]
	_many.multimesh.instance_count = _spots.size()
	_many.material_override = _paint(_look)
	if not _dusty(): # lueurs et brindilles : pas d'ombre
		_many.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	var reach := maxf(float(_zone.length), float(_zone.radius)) + FALL_HEIGHT * 1.5
	_many.custom_aabb = AABB(-Vector3.ONE * reach, Vector3.ONE * reach * 2.0)
	add_child(_many)


## Trois langues de feu, du pied clair à la pointe.
static func _flames(colors: Array) -> Mesh:
	var mb := MeshBuilder.new()
	for tongue: Array in [[Vector3.ZERO, 0.17, 1.0, 0.0], [Vector3(0.12, 0, 0.05), 0.10, 0.66, 0.9], [Vector3(-0.09, 0, -0.09), 0.11, 0.55, 2.2]]:
		var line: Array[Vector3] = []
		var wide: Array[float] = [0.55, 1.0, 0.72, 0.36, 0.0]
		for k in 5:
			var h := k / 4.0
			line.append(tongue[0] + Vector3(sin(h * 3.4 + tongue[3]) * 0.07 * h, h * tongue[2], cos(h * 2.7 + tongue[3]) * 0.06 * h))
		for k in 4:
			var a: Color = (colors[0] as Color).lerp(colors[1], k / 4.0)
			var b: Color = (colors[0] as Color).lerp(colors[1], (k + 1) / 4.0)
			for i in 6:
				var u := Vector3(cos(TAU * i / 6.0), 0, -sin(TAU * i / 6.0)) * float(tongue[1])
				var v := Vector3(cos(TAU * (i + 1) / 6.0), 0, -sin(TAU * (i + 1) / 6.0)) * float(tongue[1])
				mb.shaded_tri(line[k] + u * wide[k], line[k] + v * wide[k], line[k + 1] + v * wide[k + 1], a, a, b)
				mb.shaded_tri(line[k] + u * wide[k], line[k + 1] + v * wide[k + 1], line[k + 1] + u * wide[k + 1], a, b, b)
	return mb.mesh(_glow())


## Une étoile : six longues pointes et huit courtes, claires au cœur.
static func _spark(colors: Array) -> Mesh:
	var mb := MeshBuilder.new()
	for x: float in [-1.0, 0.0, 1.0]:
		for y: float in [-1.0, 0.0, 1.0]:
			for z: float in [-1.0, 0.0, 1.0]:
				var way := Vector3(x, y, z)
				if way.length_squared() == 2.0 or way == Vector3.ZERO:
					continue
				var long := way.length_squared() == 1.0
				way = way.normalized()
				var side := way.cross(Vector3(0.31, 0.52, 0.79)).normalized()
				var up := side.cross(way)
				for i in 4:
					var a := (side * cos(TAU * i / 4.0) + up * sin(TAU * i / 4.0)) * 0.085
					var b := (side * cos(TAU * (i + 1) / 4.0) + up * sin(TAU * (i + 1) / 4.0)) * 0.085
					mb.shaded_tri(a, way * (0.5 if long else 0.2), b, colors[0], colors[1], colors[0])
	return mb.mesh(_glow())


static func _glow() -> StandardMaterial3D:
	var paint := StandardMaterial3D.new()
	paint.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	paint.vertex_color_use_as_albedo = true
	return paint


func _build_wall() -> void:
	var tall := float(_look.tall[0])
	var long := float(_zone.length)
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLE_STRIP)
	var steps := maxi(ceili(long / 0.8), 2)
	for k in steps + 1: # une bande debout le long du couloir
		for high: float in [0.0, 1.0]:
			st.set_uv(Vector2(k / float(steps), high))
			st.add_vertex(Vector3(0, float(_spots[0].at.y) + high * tall, -long * k / steps))
	_wall = ShaderMaterial.new()
	_wall.shader = LightWall
	for key: String in _look.wall:
		_wall.set_shader_parameter(key, _look.wall[key])
	_wall.set_shader_parameter("long", long)
	var node := MeshInstance3D.new()
	node.mesh = st.commit()
	node.material_override = _wall
	node.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	node.extra_cull_margin = 1.0
	add_child(node)


# --- Poussière de l'impact -------------------------------------------------------------------------

func _build_dust() -> void:
	if _dust_paint == null:
		_dust_paint = StandardMaterial3D.new()
		_dust_paint.shading_mode = BaseMaterial3D.SHADING_MODE_PER_VERTEX
		_dust_paint.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
		_dust_paint.billboard_mode = BaseMaterial3D.BILLBOARD_ENABLED
		_dust_paint.billboard_keep_scale = true
		_dust_paint.vertex_color_use_as_albedo = true
		_dust_paint.albedo_texture = Decor.picture("fumee")
	var quad := QuadMesh.new()
	quad.material = _dust_paint
	_puffs = MultiMeshInstance3D.new()
	_puffs.multimesh = MultiMesh.new()
	_puffs.multimesh.transform_format = MultiMesh.TRANSFORM_3D
	_puffs.multimesh.use_colors = true
	_puffs.multimesh.mesh = quad
	_puffs.multimesh.instance_count = int(DUST.puffs)
	_puffs.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	_puffs.custom_aabb = AABB(Vector3(-20, -2, -40), Vector3(40, 8, 60))
	add_child(_puffs)


## Les bouffées s'écartent du choc, gonflent et s'effacent ; dans un couloir, elles le bordent.
func _blow(gone: float) -> void:
	var k := clampf(gone / float(DUST.seconds), 0.0, 1.0)
	var out := 1.0 - (1.0 - k) * (1.0 - k)
	var size := float(_look.dust)
	var tint: Color = DUST.color
	tint.a *= minf(k / 0.08, 1.0) * (1.0 - k)
	_puffs.visible = k < 1.0
	var count := int(DUST.puffs)
	for i in count:
		var at: Vector3
		if _zone.shape == "line":
			var side := 1.0 if i % 2 == 0 else -1.0
			at = Vector3(side * float(_zone.width) * (0.15 + 0.5 * out), 0, -float(_zone.length) * (i + 0.5) / count)
		else:
			at = Vector3(1, 0, 0).rotated(Vector3.UP, TAU * i / count) * size * (0.35 + 0.65 * out)
		at.y = float(_spots[0].at.y) + size * (0.25 + 0.35 * out)
		_puffs.multimesh.set_instance_transform(i, Transform3D(Basis.from_scale(Vector3.ONE * size * lerpf(0.8, 1.9, out)), at))
		_puffs.multimesh.set_instance_color(i, tint)
