extends Node3D
## La vie ambiante, chez le joueur seulement : oiseaux qui s'envolent quand on les approche,
## fumée des cheminées, papillons et lucioles. Rien n'a de collision, rien n'est une cible et
## rien n'entre dans la partie. Ne lit que ce que le client reçoit déjà (MatchClient), comme
## match_view.gd. Réglages : wildlife_catalog.gd et display_settings.gd (docs/vie-ambiante.md).
##
## Les lieux ne dépendent que du numéro de l'île. Un MultiMesh par forme, seulement autour
## de la caméra.

const VillageLife := preload("res://src/view/village_life.gd")
const IslandData := preload("res://src/world/island_data.gd")
const MatchClient := preload("res://src/net/match_client.gd")
const MeshBuilder := preload("res://src/world/mesh_builder.gd")
const BuildingPlan := preload("res://src/world/building_plan.gd")
const HomeCatalog := preload("res://src/world/home_catalog.gd")
const Decor := preload("res://src/view/decor.gd")
const RoofPlan := preload("res://src/world/roof_plan.gd")
const Catalog := preload("res://src/view/wildlife_catalog.gd")
const DisplaySettings := preload("res://src/view/display_settings.gd")
const LightPlan := preload("res://src/view/light_plan.gd")
const VillageFlags := preload("res://src/view/village_flags.gd")

const NEAR_EVERY := 0.5 ## secondes entre deux recherches de ce qui est proche
const SMOKE_EVERY := 1.0 / 30.0 ## secondes entre deux mouvements de la fumée, lente
const THREAT_EVERY := 0.1      ## et entre deux recherches de ce qui dérange les oiseaux
const HASH := 32.0      ## côté des cases où sont rangés les lieux des insectes

signal took_off(pos: Vector3, kind: String) ## un groupe d'oiseaux s'envole (le son)

## Les groupes d'oiseaux : {kind, spots: Array[{centre, perches, radius}], spot, target, air, t, span,
## from, centre, rest, flights, pos, head (cap de chaque oiseau)}.
var groups: Array[Dictionary] = []
var chimneys := PackedVector3Array() ## haut de chaque cheminée qui fume
var campfires := PackedVector3Array() ## feux de camp (leur fumée traîne même éteints)
var counts := {"birds": 0, "smoke": 0, "butterflies": 0, "fireflies": 0, "fish": 0} ## dessinés
var smoke_strength := 0.0

var _data: IslandData
var _client: MatchClient
var _player: Node3D
var _sky: Node ## la vue « ambience », qui porte sky_now
var _display: Dictionary = DisplaySettings.PRESETS[DisplaySettings.DEFAULT]
var _plans := {}       ## numéro de bâtiment -> BuildingPlan
var _footprints := {}  ## case -> Array[{inv, half}] : on ne pose pas d'oiseau dans un mur
var _fields: Array[Dictionary] = [] ## les champs, parmi les bâtiments
var _grass := {}       ## case -> Array[Vector3]
var _glows := {}       ## case -> Array[Vector3]
var _near_grass: Array[Vector3] = []
var _near_glows: Array[Vector3] = []
var _near_chimneys: Array[Vector3] = []
var _bodies := {}      ## sorte d'oiseau -> MultiMeshInstance3D
var _wings: Array[MultiMeshInstance3D] = [] ## droites, gauches
var _smoke: MultiMeshInstance3D
var _embers: MultiMeshInstance3D
var _fish: MultiMeshInstance3D
var _schools := {}     ## case -> Array[{pos (y = surface), seed}]
var _near_schools: Array = []
var _scared := {}      ## numéro de banc -> temps restant de fuite
var _flags: Node3D
var _near_fires: Array[Vector3] = []
var _butterflies: MultiMeshInstance3D
var _fireflies: MultiMeshInstance3D
var _clock := 0.0
var _near_wait := 0.0
var _smoke_wait := 0.0
var _threat_wait := 0.0
var _near_threats: Array[Vector4] = [] ## ce qui dérange les oiseaux, à la dernière recherche


func setup(data: IslandData, client: MatchClient, player: Node3D, sky: Node = null,
		display: Dictionary = {}) -> void:
	_data = data
	_client = client
	_player = player
	_sky = sky
	if not display.is_empty():
		_display = display
	physics_interpolation_mode = Node.PHYSICS_INTERPOLATION_MODE_OFF
	var rng := RandomNumberGenerator.new()
	rng.seed = hash([data.seed_value, "vie"])
	_place_houses(rng)
	_place_birds(rng)
	_place_insects(rng)
	_place_fish()
	_place_campfires()
	_build_nodes()
	_flags = VillageFlags.new()
	add_child(_flags)
	_flags.setup(data)
	var yards := VillageLife.new() # poules, chiens et linge des cours
	add_child(yards)
	yards.setup(data, client, player, _display)


func _process(delta: float) -> void:
	if _data == null:
		return
	var camera := get_viewport().get_camera_3d()
	if camera == null:
		return
	var sky: Dictionary = {}
	if is_instance_valid(_sky):
		sky = _sky.get("sky_now")
	update(delta, camera.global_position, sky)


## Une image : eye est la caméra, sky un état de weather.gd (heure, nuit, pluie).
func update(delta: float, eye: Vector3, sky: Dictionary) -> void:
	_clock += delta
	_near_wait -= delta
	if _near_wait <= 0.0:
		_near_wait = NEAR_EVERY
		_find_near(eye)
	var hour: float = sky.get("hour", 12.0)
	var night: float = sky.get("night", 0.0)
	var rain: float = sky.get("rain", 0.0)
	_update_birds(delta, eye, night)
	_smoke_wait -= delta
	if _smoke_wait <= 0.0:
		_smoke_wait = SMOKE_EVERY
		_update_smoke(hour, night, rain)
		_update_embers(night, rain)
	_update_fish(delta)
	_flags.set_wind(float(sky.get("cloud", 0.0)), rain)
	_update_butterflies(night, rain)
	_update_fireflies(night, rain)


# --- Lieux ------------------------------------------------------------------------

func _place_houses(rng: RandomNumberGenerator) -> void:
	for k in _data.buildings.size():
		var b := _data.buildings[k]
		var xf := Transform3D(Basis(Vector3.UP, b.rot), b.pos)
		if b.kind == "field":
			_fields.append(b)
		else:
			var key := _key(b.pos.x, b.pos.z)
			for dx in range(-1, 2):
				for dz in range(-1, 2):
					_footprints.get_or_add(key + Vector2i(dx, dz), []).append(
							{"inv": xf.affine_inverse(), "half": Vector2(b.size.x, b.size.z) * 0.5 + Vector2.ONE * 0.6})
		if not b.has("village") or not BuildingPlan.enterable(b.kind) or HomeCatalog.HOMES[b.kind].get("made", false):
			continue # un toit fait par un modèle a sa propre fumée (site_view.gd)
		var plan := BuildingPlan.make(b)
		_plans[k] = plan
		var parts := RoofPlan.chimney(plan, b.size.y)
		# [conduit, chapeau] par âtre : la fumée sort du chapeau.
		for i in range(1, parts.size(), 2):
			if rng.randf() < float(Catalog.SMOKE.share):
				var cap: AABB = parts[i]
				chimneys.append(xf * Vector3(cap.get_center().x, cap.end.y, cap.get_center().z))


func _place_birds(rng: RandomNumberGenerator) -> void:
	for kind: String in Catalog.BIRDS:
		var entry: Dictionary = Catalog.BIRDS[kind]
		var beaches: int = entry.get("beaches", 0)
		for k in beaches:
			var around := (k + rng.randf() * 0.8) * TAU / beaches
			var spots: Array[Dictionary] = []
			var seats := rng.randi_range(entry.flock[0], entry.flock[1])
			for attempt in Catalog.SPOTS * 4:
				var hop := 0.0 if spots.is_empty() else rng.randf_range(-1.0, 1.0) * float(Catalog.SPOT_HOP[1])
				_add_spot(spots, _ground_spot(rng, _shore(around + hop / (IslandData.HALF * 0.8)), seats, entry.spread, entry.size))
				if spots.size() >= Catalog.SPOTS:
					break
			_add_group(kind, spots)
		for v_index in _data.villages.size():
			var v := _data.villages[v_index]
			if not v.tier in entry.get("tiers", []):
				continue
			for k in int(entry.get("per_village", 0)):
				var start: Vector2 = v.pos + Vector2.from_angle(rng.randf() * TAU) * rng.randf() * float(v.radius)
				_add_group(kind, _land_spots(rng, entry, start, v_index))
		for b in _fields:
			for k in int(entry.get("per_field", 0)):
				_add_group(kind, _land_spots(rng, entry, Vector2(b.pos.x, b.pos.z), -1))


## Des perchoirs autour d'un point : au sol et sur les faîtes des maisons de ce village.
func _land_spots(rng: RandomNumberGenerator, entry: Dictionary, start: Vector2,
		village: int) -> Array[Dictionary]:
	var spots: Array[Dictionary] = []
	var seats := rng.randi_range(entry.flock[0], entry.flock[1])
	var roofs: Array[int] = []
	for k: int in _plans:
		var b := _data.buildings[k]
		if (b.village == village if village >= 0 else Vector2(b.pos.x, b.pos.z).distance_to(start) < Catalog.FIELD_ROOF_REACH) \
				and not (_plans[k].ridges as Array).is_empty():
			roofs.append(k)
	for attempt in Catalog.SPOTS * 8:
		var spot := {}
		if not roofs.is_empty() and rng.randf() < float(entry.roof):
			spot = _roof_spot(rng, roofs[rng.randi() % roofs.size()], seats, entry.size)
		else:
			var at := start
			if not spots.is_empty() or attempt > 0:
				at += Vector2.from_angle(rng.randf() * TAU) \
						* rng.randf_range(Catalog.SPOT_HOP[0], Catalog.SPOT_HOP[1])
			spot = _ground_spot(rng, at, seats, entry.spread, entry.size)
		_add_spot(spots, spot)
		if spots.size() >= Catalog.SPOTS:
			break
	return spots


func _add_spot(spots: Array[Dictionary], spot: Dictionary) -> void:
	if spot.is_empty():
		return
	for other in spots:
		if (other.centre as Vector3).distance_to(spot.centre) < Catalog.SPOT_MIN_GAP:
			return
	spots.append(spot)


func _add_group(kind: String, spots: Array[Dictionary]) -> void:
	if spots.is_empty():
		return
	var heads := PackedFloat32Array()
	for k in spots[0].perches.size():
		heads.append(fposmod(k * 2.4 + groups.size(), TAU))
	groups.append({"kind": kind, "spots": spots, "spot": 0, "target": 0, "air": false, "t": 0.0,
			"span": 0.0, "from": PackedVector3Array(), "centre": spots[0].centre, "rest": 0.0,
			"flights": 0, "pos": (spots[0].perches as PackedVector3Array).duplicate(), "head": heads})


## La première terre ferme en venant de la mer dans cette direction.
func _shore(angle: float) -> Vector2:
	var dir := Vector2.from_angle(angle)
	var reach := IslandData.HALF - 8.0
	while reach > 0.0:
		var p := dir * reach
		if _data.height_at(p.x, p.y) > 0.5:
			return dir * (reach - 3.0)
		reach -= 3.0
	return Vector2.ZERO


func _ground_ok(p: Vector2) -> bool:
	if _data.height_at(p.x, p.y) < 0.15:
		return false
	var i := _data.index_at(p.x, p.y)
	if _data.blocked[i] != 0 or _data.river_dist[i] < 0.5:
		return false
	for f: Dictionary in _footprints.get(_key(p.x, p.y), []):
		var local: Vector3 = f.inv * Vector3(p.x, 0, p.y)
		if absf(local.x) <= f.half.x and absf(local.z) <= f.half.y:
			return false
	return true


## {centre, perches, radius} au sol autour d'un point ; {} s'il n'y a pas la place.
func _ground_spot(rng: RandomNumberGenerator, at: Vector2, seats: int, spread: float,
		gap: float) -> Dictionary:
	if not _ground_ok(at):
		return {}
	var perches := PackedVector3Array()
	for attempt in seats * Catalog.PERCH_TRIES:
		var p := at + Vector2.from_angle(rng.randf() * TAU) * sqrt(rng.randf()) * spread
		if _ground_ok(p) and _apart(perches, Vector3(p.x, 0.0, p.y), gap):
			perches.append(Vector3(p.x, _data.height_at(p.x, p.y) + _lift(p), p.y))
			if perches.size() >= seats:
				break
	if perches.size() < seats:
		return {}
	return _spot(Vector3(at.x, _data.height_at(at.x, at.y), at.y), perches)


## Aucun oiseau à moins de « gap » (à plat) d'un autre : ils ne s'emmêlent pas.
static func _apart(perches: PackedVector3Array, at: Vector3, gap: float) -> bool:
	for other in perches:
		if Vector2(other.x - at.x, other.z - at.z).length_squared() < gap * gap:
			return false
	return true


## Sur un champ, les oiseaux se posent sur les blés plutôt que dessous.
func _lift(p: Vector2) -> float:
	for b in _fields:
		if Vector2(b.pos.x, b.pos.z).distance_squared_to(p) < 120.0:
			var local := Transform3D(Basis(Vector3.UP, b.rot), b.pos).affine_inverse() * Vector3(p.x, b.pos.y, p.y)
			if absf(local.x) < b.size.x * 0.5 and absf(local.z) < b.size.z * 0.5:
				return Catalog.CROP_HEIGHT
	return 0.0


## {centre, perches, radius} en file sur un faîte, à l'écart de la cheminée.
func _roof_spot(rng: RandomNumberGenerator, index: int, seats: int, gap: float) -> Dictionary:
	var b := _data.buildings[index]
	var plan: Dictionary = _plans[index]
	var ridge: Dictionary = plan.ridges[rng.randi() % plan.ridges.size()]
	var xf := Transform3D(Basis(Vector3.UP, b.rot), b.pos)
	var parts := RoofPlan.chimney(plan, b.size.y)
	var lo := minf(ridge.from, ridge.to) + 0.3
	var hi := maxf(ridge.from, ridge.to) - 0.3
	var perches := PackedVector3Array()
	for attempt in seats * Catalog.PERCH_TRIES:
		var u := rng.randf_range(lo, hi)
		var local := Vector3(u, float(ridge.ridge) + 0.1, ridge.mid) if ridge.axis == 0 \
				else Vector3(ridge.mid, float(ridge.ridge) + 0.1, u)
		var clear := true
		for part in parts:
			clear = clear and not part.grow(0.3).has_point(local)
		# Sous un autre pan du toit (noue), l'oiseau serait dans les tuiles.
		var cover := RoofPlan.top(plan.roof, local.x, local.z)
		if clear and (is_nan(cover) or cover <= local.y) and _apart(perches, xf * local, gap):
			perches.append(xf * local)
			if perches.size() >= seats:
				break
	if perches.size() < seats:
		return {}
	var centre := Vector3.ZERO
	for p in perches:
		centre += p / perches.size()
	return _spot(centre, perches)


## « radius » : écart à plat entre le centre et le perchoir le plus lointain.
static func _spot(centre: Vector3, perches: PackedVector3Array) -> Dictionary:
	var radius := 0.0
	for p in perches:
		radius = maxf(radius, Vector2(p.x - centre.x, p.z - centre.z).length())
	return {"centre": centre, "perches": perches, "radius": radius}


func _place_insects(rng: RandomNumberGenerator) -> void:
	for k in range(0, _data.grass.size(), int(Catalog.BUTTERFLY.every)):
		var p: Vector3 = _data.grass[k].pos
		_grass.get_or_add(_key(p.x, p.z), []).append(p)
	for k in range(0, _data.bushes.size(), int(Catalog.FIREFLY.bush_every)):
		var p: Vector3 = _data.bushes[k].pos
		_glows.get_or_add(_key(p.x, p.z), []).append(p)
	for river in _data.rivers:
		var line: PackedVector3Array = river.points
		for k in range(1, line.size(), int(Catalog.FIREFLY.river_every)):
			var flow := line[k] - line[k - 1]
			var side := Vector3(-flow.z, 0, flow.x).normalized() * (float(river.width) * 0.5 + rng.randf_range(0.5, 3.0))
			var p := line[k] + side * (1.0 if rng.randf() < 0.5 else -1.0)
			p.y = maxf(_data.height_at(p.x, p.z), line[k].y)
			if p.y > 0.2:
				_glows.get_or_add(_key(p.x, p.z), []).append(p)


static func _key(x: float, z: float) -> Vector2i:
	return Vector2i(floori(x / HASH), floori(z / HASH))


func _find_near(eye: Vector3) -> void:
	_near_grass = _nearest(_grass, eye, Catalog.BUTTERFLY.range,
			ceili(float(_display.butterflies) / Catalog.BUTTERFLY.per_site))
	_near_glows = _nearest(_glows, eye, Catalog.FIREFLY.range,
			ceili(float(_display.fireflies) / Catalog.FIREFLY.per_site))
	_near_schools.clear()
	var fish_reach: float = Catalog.FISH.range
	if int(_display.fish) > 0:
		for cx in range(floori((eye.x - fish_reach) / HASH), floori((eye.x + fish_reach) / HASH) + 1):
			for cz in range(floori((eye.z - fish_reach) / HASH), floori((eye.z + fish_reach) / HASH) + 1):
				for school: Dictionary in _schools.get(Vector2i(cx, cz), []):
					if (school.pos as Vector3).distance_squared_to(eye) < fish_reach * fish_reach:
						_near_schools.append(school)
		_near_schools.sort_custom(func(a: Dictionary, b: Dictionary) -> bool:
			return (a.pos as Vector3).distance_squared_to(eye) < (b.pos as Vector3).distance_squared_to(eye))
	_near_fires.clear()
	for fire in campfires:
		if fire.distance_squared_to(eye) < float(_display.smoke_range) ** 2:
			_near_fires.append(fire)
	_near_fires.sort_custom(func(a: Vector3, b: Vector3) -> bool:
		return a.distance_squared_to(eye) < b.distance_squared_to(eye))
	_near_fires.resize(mini(_near_fires.size(), int(_display.smoke_max)))
	var found: Array[Vector2] = [] # (distance, indice)
	var reach: float = _display.smoke_range
	for k in chimneys.size():
		var d := chimneys[k].distance_squared_to(eye)
		if d < reach * reach:
			found.append(Vector2(d, k))
	found.sort()
	_near_chimneys.clear()
	for k in mini(found.size(), int(_display.smoke_max)):
		_near_chimneys.append(chimneys[int(found[k].y)])


func _nearest(cells: Dictionary, eye: Vector3, reach: float, wanted: int) -> Array[Vector3]:
	var out: Array[Vector3] = []
	if wanted <= 0:
		return out
	var found: Array[Vector3] = []
	for cx in range(floori((eye.x - reach) / HASH), floori((eye.x + reach) / HASH) + 1):
		for cz in range(floori((eye.z - reach) / HASH), floori((eye.z + reach) / HASH) + 1):
			for p: Vector3 in cells.get(Vector2i(cx, cz), []):
				if p.distance_squared_to(eye) < reach * reach:
					found.append(p)
	found.sort_custom(func(a: Vector3, b: Vector3) -> bool:
		return a.distance_squared_to(eye) < b.distance_squared_to(eye))
	for k in mini(found.size(), wanted):
		out.append(found[k])
	return out


# --- Poissons et feux ------------------------------------------------------------

## Des bancs sur les hauts-fonds de la mer et dans les rivières.
func _place_fish() -> void:
	var rng := RandomNumberGenerator.new()
	rng.seed = hash([_data.seed_value, "poissons"])
	var set_up := Catalog.FISH
	for k in int(set_up.coast):
		var dir := Vector2.from_angle((k + rng.randf()) * TAU / int(set_up.coast))
		var reach := IslandData.HALF - 4.0
		while reach > 0.0: # en venant du large : le premier fond assez haut
			var p := dir * reach
			var depth := -_data.height_at(p.x, p.y)
			if depth <= float(set_up.depth[1]):
				if depth >= float(set_up.depth[0]):
					_add_school(Vector3(p.x, 0.0, p.y), rng.randf() * 100.0)
				break
			reach -= 2.0
	for river in _data.rivers:
		var line: PackedVector3Array = river.points
		for k in range(2, line.size(), int(set_up.river_every)):
			_add_school(line[k], rng.randf() * 100.0)


func _add_school(at: Vector3, seed_value: float) -> void:
	_schools.get_or_add(_key(at.x, at.z), []).append({"pos": at, "seed": seed_value})


func _place_campfires() -> void:
	for light: Dictionary in LightPlan.make(_data).fires:
		campfires.append(light.pos)
	for b: Dictionary in _data.buildings:
		if not BuildingPlan.enterable(b.kind):
			continue
		var xf := Transform3D(Basis(Vector3.UP, b.rot), b.pos)
		for item: Dictionary in BuildingPlan.make(b).furniture:
			if item.kind == "campfire":
				campfires.append(xf * (item.box as AABB).get_center())


func _update_fish(delta: float) -> void:
	var set_up := Catalog.FISH
	var mesh := _fish.multimesh
	var threats := _near_threats
	if _near_schools.is_empty():
		_show(_fish, 0)
		counts.fish = 0
		return
	var n := 0
	var most := int(_display.fish)
	for school: Dictionary in _near_schools:
		if n >= most:
			break
		var centre: Vector3 = school.pos
		var seed_k: float = school.seed
		var key := int(seed_k * 1000.0)
		var scare: float = _scared.get(key, 0.0)
		for t in threats:
			if Vector2(t.x - centre.x, t.z - centre.z).length() < float(set_up.flee) and absf(t.y - centre.y) < 3.0:
				scare = 3.0
		scare = maxf(scare - delta, 0.0)
		_scared[key] = scare
		var dart := minf(scare, 1.0)
		for i in int(set_up.per_site):
			if n >= most:
				break
			var t := _clock * float(set_up.speed) * (1.0 + 0.1 * i) + seed_k + i * 2.4 \
					+ dart * float(set_up.flee_speed) * sin(_clock * 3.0 + i)
			var spread := float(set_up.radius) * (0.4 + 0.15 * i) * (1.0 + dart * 1.6)
			var at := centre + Vector3(cos(t) * spread, -0.04, sin(t) * spread)
			var yaw := atan2(sin(t), -cos(t))
			var pitch := 0.0
			# Le premier du banc saute de temps en temps.
			if i == 0 and scare <= 0.0:
				var period := lerpf(set_up.jump[0], set_up.jump[1], fposmod(seed_k * 0.17, 1.0))
				var age := fposmod(_clock + seed_k, period)
				if age < 0.8:
					at.y = centre.y + sin(age / 0.8 * PI) * float(set_up.leap) - 0.05
					pitch = lerpf(0.9, -0.9, age / 0.8)
			var basis := Basis(Vector3.UP, yaw) * Basis(Vector3.RIGHT, pitch)
			mesh.set_instance_transform(n, Transform3D(basis.scaled_local(Vector3.ONE * float(set_up.size)), at))
			n += 1
	_show(_fish, n)
	counts.fish = n


func _update_embers(night: float, rain: float) -> void:
	var set_up := Catalog.EMBERS
	var puffs: int = Catalog.SMOKE.puffs
	var mesh := _embers.multimesh
	var strength := lerpf(set_up.day, set_up.night, night) * (1.0 - float(set_up.rain_cut) * rain)
	var color: Color = (Catalog.SMOKE.color as Color).lerp(Catalog.SMOKE.night_color, night)
	var n := 0
	for c in _near_fires:
		for k in puffs:
			var age := fposmod(_clock / float(Catalog.SMOKE.life) + float(k) / puffs + c.x * 0.137, 1.0)
			var sway := sin(_clock * 0.6 + k * 1.9 + c.z) * 0.25 * age
			var at := c + Vector3(float(Catalog.SMOKE.drift) * age * age + sway, 0.4 + float(Catalog.SMOKE.rise) * 1.2 * age, -sway)
			var size := lerpf(Catalog.SMOKE.size[0], Catalog.SMOKE.size[1], age) * float(set_up.size)
			mesh.set_instance_transform(n, Transform3D(Basis(Vector3.UP, k * 2.0 + age).scaled_local(
					Vector3.ONE * size), at))
			color.a = float(Catalog.SMOKE.alpha) * strength * (1.0 - age) * smoothstep(0.0, 0.12, age)
			mesh.set_instance_color(n, color)
			n += 1
	_show(_embers, n)


static func _fish_mesh() -> ArrayMesh:
	var mb := MeshBuilder.new()
	var back: Color = Catalog.FISH.color
	var belly: Color = Catalog.FISH.belly
	var nose := Vector3(0, 0, -0.5)
	var tail := Vector3(0, 0, 0.28)
	var up := Vector3(0, 0.13, -0.08)
	var down := Vector3(0, -0.11, -0.08)
	for side: float in [-1.0, 1.0]:
		var flank := Vector3(side * 0.09, 0, -0.1)
		mb.tri(nose, up, flank, back)
		mb.tri(flank, up, tail, back)
		mb.tri(nose, flank, down, belly)
		mb.tri(flank, tail, down, belly)
	mb.tri(tail, Vector3(0, 0.14, 0.52), Vector3(0, -0.14, 0.52), back)
	var material := _material(false, false)
	material.cull_mode = BaseMaterial3D.CULL_DISABLED
	return mb.mesh(material)


# --- Oiseaux ------------------------------------------------------------------------

## Ce qui peut déranger : (position des pieds, rayon). Rien que ce que le client a reçu :
## les combattants, les bêtes et les habitants de l'instantané, et moi.
func _threats() -> Array[Vector4]:
	var out: Array[Vector4] = []
	if _client != null:
		for id: int in _client.fighters:
			if id != _client.my_id:
				_threat_of(out, _client.fighters[id])
		for id: int in _client.creatures:
			_threat_of(out, _client.creatures[id])
	if is_instance_valid(_player) and _player.is_inside_tree() \
			and (_client == null or _client.me.alive):
		var velocity: Variant = _player.get("velocity")
		var speed := 0.0 if velocity == null else Vector2(velocity.x, velocity.z).length()
		_threat(out, _player.global_position, speed, _player.get("crouching") == true)
	return out


func _threat_of(out: Array[Vector4], info: Dictionary) -> void:
	_threat(out, info.pos, info.get("speed", 0.0), info.get("crouch", false))


func _threat(out: Array[Vector4], pos: Vector3, speed: float, crouch: bool) -> void:
	var set_up := Catalog.DISTURB
	var radius: float = set_up.quiet
	if not crouch and speed > float(set_up.quiet_speed):
		radius = set_up.run if speed >= float(set_up.run_speed) else set_up.walk
	out.append(Vector4(pos.x, pos.y, pos.z, radius))


## Le premier de ces dérangements qui touche ce perchoir ; faux sinon.
static func _disturbed(spot: Dictionary, threats: Array[Vector4]) -> bool:
	var centre: Vector3 = spot.centre
	for t in threats:
		var reach: float = t.w + spot.radius
		if absf(t.x - centre.x) > reach or absf(t.z - centre.z) > reach:
			continue
		for p: Vector3 in spot.perches:
			if Vector2(p.x - t.x, p.z - t.z).length_squared() < t.w * t.w \
					and absf(p.y - t.y) < float(Catalog.DISTURB.height):
				return true
	return false


## Le perchoir le plus loin de tout ce qui dérange (jamais celui qu'on quitte, s'il y en
## a d'autres) ; à égalité, au hasard de ce groupe.
func _refuge(group: Dictionary, index: int, threats: Array[Vector4]) -> int:
	var spots: Array = group.spots
	if spots.size() < 2:
		return 0
	var best := -1
	var best_score := -INF
	var first: int = hash([_data.seed_value, index, group.flights]) % spots.size()
	for k in spots.size():
		var s := (first + k) % spots.size()
		if s == group.spot:
			continue
		var at: Vector3 = spots[s].centre
		var score := Catalog.REFUGE_CLEAR
		for t in threats:
			score = minf(score, Vector2(at.x - t.x, at.z - t.z).length() - t.w)
		if score > best_score:
			best = s
			best_score = score
	return best


## Fait partir un groupe posé (index dans « groups »).
func _take_off(group: Dictionary, index: int, threats: Array[Vector4]) -> void:
	group.flights += 1
	group.air = true
	group.t = 0.0
	group.span = lerpf(Catalog.FLIGHT.time[0], Catalog.FLIGHT.time[1],
			fposmod(index * 0.618 + group.flights * 0.37, 1.0))
	group.from = (group.pos as PackedVector3Array).duplicate()
	group.centre = group.spots[group.spot].centre
	group.target = _refuge(group, index, threats)
	took_off.emit(group.centre, group.kind)


func _land(group: Dictionary) -> void:
	group.air = false
	group.spot = group.target
	group.rest = Catalog.FLIGHT.rest
	var perches: PackedVector3Array = group.spots[group.spot].perches
	group.pos = perches.duplicate()
	group.centre = group.spots[group.spot].centre


func _update_birds(delta: float, eye: Vector3, night: float) -> void:
	var reach: float = _display.bird_range
	var active: Array[Vector2] = [] # (distance, indice)
	for k in groups.size():
		var group := groups[k]
		var d := (group.centre as Vector3).distance_squared_to(eye)
		if d < reach * reach:
			active.append(Vector2(d, k))
		elif group.air: # trop loin pour qu'on le voie : déjà reposé
			_land(group)
	active.sort()
	_threat_wait -= delta
	if _threat_wait <= 0.0:
		_threat_wait = THREAT_EVERY
		_near_threats = _threats() if not active.is_empty() or not _near_schools.is_empty() else ([] as Array[Vector4])
	var threats := _near_threats
	var drawn := {}
	for kind: String in _bodies:
		drawn[kind] = 0
	var total := 0
	var wings := 0
	for near in active:
		var k := int(near.y)
		var group := groups[k]
		var entry: Dictionary = Catalog.BIRDS[group.kind]
		_move(group, k, entry, delta, threats)
		var pos: PackedVector3Array = group.pos
		var share := clampi(ceili(pos.size() * float(_display.bird_share)), mini(2, pos.size()), pos.size())
		share = mini(share, int(_display.bird_max) - total)
		var body: MultiMesh = _bodies[group.kind].multimesh
		var size: float = entry.size
		# La nuit, les oiseaux posés restent ; on les voit seulement moins.
		var tone := Color.WHITE.darkened(night * 0.2)
		for i in share:
			var yaw: float = group.head[i]
			var tilt := 0.0
			if not group.air:
				# Picore de temps en temps, et se tourne par petits coups.
				var beat := _clock * 0.9 + i * 1.7 + k
				tilt = -0.7 * maxf(sin(beat * 2.3), 0.0) if sin(beat * 0.7) > 0.55 else 0.0
				yaw += 0.6 * floorf(sin(beat * 0.45) * 2.0)
			var turn := Basis(Vector3.UP, yaw) * Basis(Vector3.RIGHT, tilt)
			var at := pos[i]
			body.set_instance_transform(drawn[group.kind], Transform3D(turn.scaled_local(Vector3.ONE * size), at))
			body.set_instance_color(drawn[group.kind], tone)
			drawn[group.kind] += 1
			total += 1
			if not group.air:
				continue
			var cruise := smoothstep(0.0, 1.0, minf(group.t - 1.0, group.span - 2.0 - group.t))
			var amp := 1.0 - float(entry.glide) * cruise * (0.5 + 0.5 * sin(_clock * 0.8 + i * 2.0))
			var flap := 0.12 + sin(_clock * float(entry.flap) + i * 1.3) * 0.85 * amp
			var span := float(entry.span) * 0.5 - size * 0.12
			for side in 2:
				var s := 1.0 if side == 0 else -1.0
				var wing: MultiMesh = _wings[side].multimesh
				var roll := turn * Basis(Vector3.BACK, s * flap)
				wing.set_instance_transform(wings, Transform3D(roll.scaled_local(Vector3(span, size, size)),
						at + turn * Vector3(s * 0.12, 0.45, 0.0) * size))
				wing.set_instance_color(wings, (entry.wing as Color) * Color(tone, 1.0))
			wings += 1
	for kind: String in _bodies:
		_show(_bodies[kind], drawn[kind])
	for side in _wings:
		_show(side, wings)
	counts.birds = total


func _move(group: Dictionary, index: int, entry: Dictionary, delta: float,
		threats: Array[Vector4]) -> void:
	if not group.air:
		group.rest = maxf(group.rest - delta, 0.0)
		if group.rest <= 0.0 and _disturbed(group.spots[group.spot], threats):
			_take_off(group, index, threats)
		return
	var set_up := Catalog.FLIGHT
	var before: float = group.t
	group.t += delta
	# Avant de descendre, on regarde où l'on va : dérangé, on tourne encore.
	var commit: float = group.span - float(set_up.land)
	if before < commit and group.t >= commit \
			and _disturbed(group.spots[group.target], threats):
		var other := _refuge(group, index, threats)
		if _disturbed(group.spots[other], threats):
			group.span += float(set_up.wait)
		else:
			group.target = other
			group.span += float(set_up.wait)
	if group.t >= group.span:
		_land(group)
		return
	var goal: Vector3 = group.spots[group.target].centre
	var way: float = (group.centre as Vector3).distance_to(goal)
	var left := maxf(group.span - float(set_up.land) - group.t, 0.5)
	group.centre = (group.centre as Vector3).move_toward(goal, maxf(way / left, 2.0) * delta)
	var rise := smoothstep(0.0, set_up.rise, group.t)
	var land := smoothstep(group.span - float(set_up.land), group.span, group.t)
	var omega: float = float(entry.speed) / float(entry.orbit)
	var pos: PackedVector3Array = group.pos
	var perches: PackedVector3Array = group.spots[group.target].perches
	var from: PackedVector3Array = group.from
	for i in pos.size():
		var f := fposmod(i * 0.618, 1.0)
		var angle: float = index + i * 0.45 + f + group.t * omega
		var round_ := Vector3(cos(angle), 0, sin(angle)) * float(entry.orbit) * (0.7 + 0.45 * f)
		round_.y = lerpf(entry.height[0], entry.height[1], fposmod(i * 0.37, 1.0)) + sin(group.t * 1.3 + i) * 0.6
		var next := from[i % from.size()].lerp(group.centre + round_, rise).lerp(perches[i % perches.size()], land)
		var step := next - pos[i]
		if Vector2(step.x, step.z).length_squared() > 0.000001:
			group.head[i] = atan2(-step.x, -step.z)
		pos[i] = next
	group.pos = pos


# --- Fumée et insectes --------------------------------------------------------

## Force de la fumée à cette heure : plus forte au matin et au soir, rabattue par la pluie.
static func smoke_at(hour: float, rain: float) -> float:
	var set_up := Catalog.SMOKE
	var out: float = set_up.base
	for peak: Array in [set_up.morning, set_up.evening]:
		var gap := absf(fposmod(hour - float(peak[0]) + 12.0, 24.0) - 12.0)
		out += float(peak[2]) * (1.0 - smoothstep(0.0, peak[1], gap))
	return clampf(out, 0.0, 1.0) * (1.0 - float(set_up.rain_cut) * clampf(rain, 0.0, 1.0))


func _update_smoke(hour: float, night: float, rain: float) -> void:
	var set_up := Catalog.SMOKE
	smoke_strength = smoke_at(hour, rain)
	var puffs: int = set_up.puffs
	var mesh := _smoke.multimesh
	var color: Color = (set_up.color as Color).lerp(set_up.night_color, night)
	var n := 0
	for c in _near_chimneys:
		for k in puffs:
			var age := fposmod(_clock / float(set_up.life) + float(k) / puffs + c.x * 0.137, 1.0)
			var sway := sin(_clock * 0.7 + k * 1.9 + c.z) * 0.18 * age
			var at := c + Vector3(float(set_up.drift) * age * age + sway, float(set_up.rise) * age,
					float(set_up.drift) * 0.45 * age * age - sway)
			var size := lerpf(set_up.size[0], set_up.size[1], age)
			mesh.set_instance_transform(n, Transform3D(Basis(Vector3.UP, k * 2.0 + age).scaled_local(
					Vector3.ONE * size), at))
			color.a = float(set_up.alpha) * smoke_strength * (1.0 - age) * smoothstep(0.0, 0.12, age)
			mesh.set_instance_color(n, color)
			n += 1
	_show(_smoke, n)
	counts.smoke = n


func _update_butterflies(night: float, rain: float) -> void:
	var set_up := Catalog.BUTTERFLY
	var fade := clampf(1.0 - night / float(set_up.max_night), 0.0, 1.0) \
			* clampf(1.0 - rain / float(set_up.max_rain), 0.0, 1.0)
	var mesh := _butterflies.multimesh
	var colors: Array = set_up.colors
	var n := 0
	for site: Vector3 in (_near_grass if fade > 0.0 else ([] as Array[Vector3])):
		for k in int(set_up.per_site):
			if n >= int(_display.butterflies):
				break
			var seed_k := site.x * 1.3 + site.z * 0.7 + k * 2.6
			var t := _clock * 0.6 + seed_k
			var at := site + Vector3(sin(t) + 0.4 * sin(t * 2.7), 0, cos(t * 0.8) + 0.4 * cos(t * 2.1)) * float(set_up.radius)
			at.y += lerpf(set_up.height[0], set_up.height[1], 0.5 + 0.5 * sin(t * 1.9 + k))
			var flap := 0.2 + 0.8 * absf(sin(_clock * float(set_up.flap) + seed_k))
			var yaw := atan2(-cos(t), sin(t * 0.8) * 0.8)
			var size := float(set_up.size) * fade
			mesh.set_instance_transform(n, Transform3D(Basis(Vector3.UP, yaw).scaled_local(
					Vector3(size * flap, size, size)), at))
			mesh.set_instance_color(n, colors[posmod(floori(seed_k), colors.size())])
			n += 1
	_show(_butterflies, n)
	counts.butterflies = n


func _update_fireflies(night: float, rain: float) -> void:
	var set_up := Catalog.FIREFLY
	var fade := smoothstep(set_up.min_night, 0.95, night) \
			* clampf(1.0 - rain / float(set_up.max_rain), 0.0, 1.0)
	var mesh := _fireflies.multimesh
	var n := 0
	for site: Vector3 in (_near_glows if fade > 0.0 else ([] as Array[Vector3])):
		for k in int(set_up.per_site):
			if n >= int(_display.fireflies):
				break
			var seed_k := site.x * 0.9 + site.z * 1.7 + k * 2.1
			var t := _clock * 0.35 + seed_k
			var at := site + Vector3(sin(t * 1.3) + 0.5 * sin(t * 3.1), 0, cos(t) + 0.5 * cos(t * 2.3)) * float(set_up.radius)
			at.y += lerpf(set_up.height[0], set_up.height[1], 0.5 + 0.5 * sin(t * 1.7 + k * 1.3))
			var blink := clampf(0.6 + 0.8 * sin(_clock * 1.8 + seed_k * 3.0), 0.0, 1.0)
			mesh.set_instance_transform(n, Transform3D(Basis.from_scale(
					Vector3.ONE * float(set_up.size) * fade * blink), at))
			n += 1
	_show(_fireflies, n)
	counts.fireflies = n


# --- Formes -------------------------------------------------------------------

static func _show(node: MultiMeshInstance3D, count: int) -> void:
	node.multimesh.visible_instance_count = count
	node.visible = count > 0


func _build_nodes() -> void:
	var birds: int = _display.bird_max
	var solid := _material(false, false)
	for kind: String in Catalog.BIRDS:
		_bodies[kind] = _multi(_body_mesh(Catalog.BIRDS[kind], solid), birds, true)
	for side: float in [1.0, -1.0]:
		_wings.append(_multi(_wing_mesh(side, solid), birds, true))
	_smoke = _multi(_puff_mesh(), int(_display.smoke_max) * int(Catalog.SMOKE.puffs), true)
	_embers = _multi(_puff_mesh(), int(_display.smoke_max) * int(Catalog.SMOKE.puffs), true)
	_fish = _multi(_fish_mesh(), int(_display.fish), false)
	_butterflies = _multi(_butterfly_mesh(), int(_display.butterflies), true)
	_fireflies = _multi(_firefly_mesh(), int(_display.fireflies), false)


func _multi(mesh: Mesh, count: int, colors: bool) -> MultiMeshInstance3D:
	var mm := MultiMesh.new()
	mm.transform_format = MultiMesh.TRANSFORM_3D
	mm.use_colors = colors
	mm.mesh = mesh
	mm.instance_count = count
	mm.visible_instance_count = 0
	var node := MultiMeshInstance3D.new()
	node.multimesh = mm
	node.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	node.visible = false
	add_child(node)
	return node


static func _material(unshaded: bool, see_through: bool) -> StandardMaterial3D:
	var material := StandardMaterial3D.new()
	material.vertex_color_use_as_albedo = true
	material.vertex_color_is_srgb = true
	material.roughness = 1.0
	if unshaded:
		material.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	if see_through:
		material.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	return material


## Un oiseau posé, longueur 1, pattes à l'origine, tête vers -z, ailes repliées.
static func _body_mesh(entry: Dictionary, material: Material) -> ArrayMesh:
	var mb := MeshBuilder.new()
	var id := Transform3D.IDENTITY
	var coat: Color = entry.body
	var wing: Color = entry.wing
	mb.hexa(id, [Vector3(-0.11, 0.24, -0.24), Vector3(0.11, 0.24, -0.24), Vector3(0.06, 0.32, 0.28), Vector3(-0.06, 0.32, 0.28)],
			[Vector3(-0.16, 0.52, -0.22), Vector3(0.16, 0.52, -0.22), Vector3(0.09, 0.46, 0.28), Vector3(-0.09, 0.46, 0.28)], coat)
	mb.box(id, Vector3(-0.11, 0.46, -0.40), Vector3(0.11, 0.70, -0.18), coat.lightened(0.05))
	mb.hexa(id, [Vector3(-0.05, 0.53, -0.40), Vector3(0.05, 0.53, -0.40), Vector3(0.012, 0.53, -0.56), Vector3(-0.012, 0.53, -0.56)],
			[Vector3(-0.05, 0.61, -0.40), Vector3(0.05, 0.61, -0.40), Vector3(0.012, 0.55, -0.56), Vector3(-0.012, 0.55, -0.56)], entry.beak)
	mb.hexa(id, [Vector3(-0.07, 0.35, 0.26), Vector3(0.07, 0.35, 0.26), Vector3(0.12, 0.38, 0.56), Vector3(-0.12, 0.38, 0.56)],
			[Vector3(-0.07, 0.43, 0.26), Vector3(0.07, 0.43, 0.26), Vector3(0.12, 0.41, 0.56), Vector3(-0.12, 0.41, 0.56)], wing)
	for side: float in [-1.0, 1.0]:
		mb.box(id, Vector3(side * 0.15 - 0.03, 0.34, -0.14), Vector3(side * 0.15 + 0.03, 0.50, 0.30), wing)
		mb.box(id, Vector3(side * 0.12 - 0.025, 0.38, 0.28), Vector3(side * 0.12 + 0.025, 0.45, 0.46), wing.darkened(1.0 - float(entry.tip)))
		mb.box(id, Vector3(side * 0.07 - 0.018, 0.0, -0.02), Vector3(side * 0.07 + 0.018, 0.28, 0.02), entry.legs)
		mb.box(id, Vector3(side * 0.112 - 0.008, 0.58, -0.34), Vector3(side * 0.112 + 0.008, 0.63, -0.29), Color(0.05, 0.04, 0.04))
	return mb.mesh(material)


## Aile déployée d'un côté, longueur 1 ; le bout est plus sombre. La couleur de la sorte
## vient de l'instance.
static func _wing_mesh(side: float, material: Material) -> ArrayMesh:
	var mb := MeshBuilder.new()
	var front := [Vector3(0, 0, -0.20), Vector3(0.62, 0, -0.24), Vector3(1.0, 0, 0.02)]
	var back := [Vector3(0, 0, 0.22), Vector3(0.62, 0, 0.14), Vector3(1.0, 0, 0.14)]
	var mirror := Vector3(side, 1, 1)
	for k in 2:
		var shade := Color.WHITE if k == 0 else Color(0.34, 0.34, 0.34)
		var a: Vector3 = front[k] * mirror
		var b: Vector3 = front[k + 1] * mirror
		var c: Vector3 = back[k + 1] * mirror
		var d: Vector3 = back[k] * mirror
		mb.quad(a, b, c, d, shade)
		mb.quad(d, c, b, a, shade)
	return mb.mesh(material)


## Une bouffée : une image douce, toujours tournée vers la caméra.
static func _puff_mesh() -> QuadMesh:
	var material := _material(true, true)
	material.albedo_texture = Decor.picture("fumee")
	material.billboard_mode = BaseMaterial3D.BILLBOARD_ENABLED
	material.billboard_keep_scale = true
	material.cull_mode = BaseMaterial3D.CULL_DISABLED
	var mesh := QuadMesh.new()
	mesh.size = Vector2.ONE * 1.7
	mesh.material = material
	return mesh


## Deux ailes en losange, envergure 2.
static func _butterfly_mesh() -> ArrayMesh:
	var mb := MeshBuilder.new()
	for side: float in [-1.0, 1.0]:
		var root := Vector3.ZERO
		var top := Vector3(side, 0.45, -0.6)
		var mid := Vector3(side * 0.7, 0.2, 0.05)
		var low := Vector3(side * 0.7, 0.25, 0.65)
		mb.tri(root, top, mid, Color.WHITE)
		mb.tri(root, mid, low, Color(0.85, 0.85, 0.85))
	var material := _material(true, false)
	material.cull_mode = BaseMaterial3D.CULL_DISABLED
	return mb.mesh(material)


static func _firefly_mesh() -> ArrayMesh:
	var mb := MeshBuilder.new()
	mb.blob(Vector3.ZERO, Vector3.ONE, Color.WHITE)
	var material := _material(true, false)
	material.albedo_color = Catalog.FIREFLY.color
	material.disable_fog = true
	return mb.mesh(material)
