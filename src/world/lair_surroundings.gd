extends RefCounted
## Les abords d'un repaire : on le devine avant de le voir. Le sol change peu à peu, les
## arbres s'éclaircissent puis meurent, et des restes traînent, plus serrés à l'approche.
## Réglages : « around » dans lair_catalog.gd. Aucun nœud de scène, hasard à part.

const IslandData := preload("res://src/world/island_data.gd")

const WOBBLE := 9.0      ## la limite ondule d'autant (m) : jamais un rond
const CLUE_GAP := 2.5    ## entre deux restes (m)
const PASSAGE := 11.0     ## demi-largeur laissée libre devant l'entrée d'une caverne (m)
const TILT := 0.4         ## dénivelé toléré sous un reste (m) : ni flottant, ni enterré


## Irrégularité de la limite au point p, de -1 à 1.
static func ripple(p: Vector2) -> float:
	return (sin(p.x * 0.11 + sin(p.y * 0.07) * 2.3) + sin(p.y * 0.13 - p.x * 0.05) * 0.8
			+ sin((p.x + p.y) * 0.29) * 0.45) / 2.25


## [couleur, force de 0 à 1] du sol abîmé au point p ; force nulle loin de tout repaire.
static func ground(d: IslandData, p: Vector2) -> Array:
	for lair: Dictionary in d.lairs:
		var around: Dictionary = lair.spec.get("around", {})
		if around.is_empty():
			continue
		var far: float = around.far
		var dist := p.distance_to(lair.pos)
		if dist > far + WOBBLE:
			continue
		var weight := 1.0 - smoothstep(float(around.near), far, dist + ripple(p) * WOBBLE)
		# Des plaques : par endroits la terre est à nu, ailleurs l'herbe tient encore.
		weight *= 0.75 + 0.45 * ripple(p * 2.7)
		return [around.ground, clampf(weight, 0.0, 1.0) * float(around.strength)]
	return [Color.BLACK, 0.0]


## Éclaircit la végétation : rien dans la salle, de plus en plus en s'en éloignant ; parmi
## les arbres qui disparaissent près d'elle, certains restent debout, morts.
static func thin(d: IslandData, lair: Dictionary, rng: RandomNumberGenerator) -> void:
	var around: Dictionary = lair.spec.around
	var centre: Vector2 = lair.pos
	var core := float(lair.radius) + float(around.core)
	var lists: Array = [d.trees, d.bushes, d.grass]
	for k in lists.size():
		var kept: Array[Dictionary] = []
		for item: Dictionary in lists[k]:
			var at := Vector2(item.pos.x, item.pos.z)
			var dist := at.distance_to(centre)
			if dist > float(around.far) + WOBBLE:
				kept.append(item)
				continue
			var shifted := dist + ripple(at) * WOBBLE
			# L'herbe et les buissons reviennent plus vite que les arbres.
			var full: float = float(around.far) if k == 0 else core + (float(around.far) - core) * 0.45
			if dist > core and rng.randf() < smoothstep(core, full, shifted):
				kept.append(item)
			elif k == 0 and dist > core and rng.randf() < float(around.dead) and not _passage(lair, at):
				_prop(d, rng, "deadtree", at, Vector3(1.0, rng.randf_range(3.5, 6.5), 1.0), lair.spec.theme)
		match k:
			0: d.trees = kept
			1: d.bushes = kept
			2: d.grass = kept


## Les restes semés autour : {kind, count, from, to (m), size, arc (degrés autour de
## l'entrée, 360 sans lui)}. Plus nombreux près du repaire.
static func scatter(d: IslandData, lair: Dictionary, rng: RandomNumberGenerator) -> void:
	var centre: Vector2 = lair.pos
	for clue: Dictionary in lair.spec.around.clues:
		var placed := 0
		for attempt in int(clue.count) * 8:
			if placed >= int(clue.count):
				break
			var arc := deg_to_rad(float(clue.get("arc", 360.0)))
			var angle := float(lair.rot) + rng.randf_range(-0.5, 0.5) * arc
			var dist := lerpf(float(clue.from), float(clue.to), pow(rng.randf(), 1.5))
			var at := centre + Vector2.from_angle(angle) * dist
			# Jamais moins haut qu'au catalogue : un muret qu'on escalade au saut serait refusé
			# par le serveur (claims_test.gd).
			var grown := rng.randf_range(0.7, 1.25)
			var size: Vector3 = (clue.size as Vector3) * Vector3(grown, maxf(grown, 1.0), grown)
			if not _free(d, at) or (clue.kind != "bones" and _passage(lair, at)) or _relief(d, at, maxf(size.x, size.z) * 0.5)[1] > TILT:
				continue
			_prop(d, rng, clue.kind, at, size, lair.spec.theme)
			placed += 1


## Sur le chemin de l'entrée d'une caverne : rien de haut ne doit l'encombrer.
static func _passage(lair: Dictionary, p: Vector2) -> bool:
	if not lair.spec.has("massif"):
		return false
	var axis := Vector2.from_angle(float(lair.rot))
	var to: Vector2 = p - (lair.pos as Vector2)
	return to.dot(axis) > 0.0 and absf(to.cross(axis)) < PASSAGE


static func _free(d: IslandData, p: Vector2) -> bool:
	var i := d.index_at(p.x, p.y)
	if d.height_at(p.x, p.y) < 1.5 or d.road_dist[i] < 4.0 or d.river_dist[i] < 4.0 or d.rock_cells.has(i):
		return false
	for cave: Dictionary in d.caves:
		if p.distance_to(cave.pos) < float(cave.clear):
			return false
	for b in d.buildings:
		var reach: float = maxf(b.size.x, b.size.z) * 0.5 + CLUE_GAP
		if Vector2(b.pos.x, b.pos.z).distance_squared_to(p) < reach * reach:
			return false
	return true


## [sol le plus bas, dénivelé] sous un objet de ce demi-côté, posé en p.
static func _relief(d: IslandData, p: Vector2, half: float) -> Array:
	var low := d.height_at(p.x, p.y)
	var high := low
	for k in 8:
		var q := p + Vector2.from_angle(k * TAU / 8.0) * half * 1.3
		var h := d.height_at(q.x, q.y)
		low = minf(low, h)
		high = maxf(high, h)
	return [low, high - low]


## Le sol le plus bas sous un objet : posé là, rien ne flotte.
static func footing(d: IslandData, p: Vector2, size: Vector3) -> float:
	return _relief(d, p, maxf(size.x, size.z) * 0.5)[0]


static func _prop(d: IslandData, rng: RandomNumberGenerator, kind: String, p: Vector2, size: Vector3, theme: String) -> void:
	d.buildings.append({"kind": kind, "rot": rng.randf() * TAU, "size": size, "tint": rng.randf(), "lair": true, "clue": true, "theme": theme,
			"pos": Vector3(p.x, footing(d, p, size), p.y)})
