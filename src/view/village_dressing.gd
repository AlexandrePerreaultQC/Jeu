extends Node3D
## Le sol des bourgs et de la cour : terre battue ou dalles devant les portes, brins de
## paille, allées et tapis de la cour, bannières plaquées aux remparts. Affichage seul et sans
## collision : tout est plat (ou collé à un mur, hors de portée), rien ne cache personne.
## Le décor plein est ailleurs (village_decor.gd).

const IslandData := preload("res://src/world/island_data.gd")
const BuildingPlan := preload("res://src/world/building_plan.gd")
const MeshBuilder := preload("res://src/world/mesh_builder.gd")

const CHUNK := 64.0
const LIFT := 0.035        ## du sol aux aplats
const EARTH := Color(0.50, 0.36, 0.22)
const FLAG := Color(0.64, 0.60, 0.53)
const STRAW := Color(0.88, 0.72, 0.30)
const CARPET := Color(0.62, 0.09, 0.08)
const GOLD := Color(0.93, 0.72, 0.22)
const LANE_HALF := 2.2     ## demi-largeur d'une allée de la cour
const LANE_FROM := 22.5    ## du centre : pied des murs de la salle du trône
const LANE_TO := 51.5      ## du centre : sous les portes
const BANNER_AT: Array[float] = [15.0, 31.0, 47.0] ## du milieu d'un rempart, entre les meurtrières

var _data: IslandData
var _chunks := {} ## Vector2i -> MeshBuilder
var _rng := RandomNumberGenerator.new()


## reach : au-delà, le sol des bourgs n'est plus dessiné en détail (display_settings.gd).
func setup(data: IslandData, material: Material, reach: float) -> void:
	_data = data
	_chunks.clear()
	_rng.seed = hash([data.seed_value, "dressing"])
	for b in data.buildings:
		if b.has("village") and BuildingPlan.enterable(b.kind) and not data.villages[b.village].has("coast"):
			_doorstep(b, data.villages[b.village].tier)
		elif b.kind == "hay":
			_straw(Vector2(b.pos.x, b.pos.z))
	_court()
	for key: Vector2i in _chunks:
		var mb: MeshBuilder = _chunks[key]
		var centre := Vector3((key.x + 0.5) * CHUNK, mb.verts[0].y, (key.y + 0.5) * CHUNK)
		for i in mb.verts.size():
			mb.verts[i] -= centre
		var node := MeshInstance3D.new()
		node.mesh = mb.mesh(material)
		node.position = centre
		node.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		node.visibility_range_end = reach
		add_child(node)


func _chunk(p: Vector2) -> MeshBuilder:
	var key := Vector2i(floori(p.x / CHUNK), floori(p.y / CHUNK))
	if not _chunks.has(key):
		_chunks[key] = MeshBuilder.new()
	return _chunks[key]


func _ground(p: Vector2, lift := LIFT) -> Vector3:
	return Vector3(p.x, _data.height_at(p.x, p.y) + lift, p.y)


## Aplat à quatre coins qui suit le sol, face au ciel.
func _patch(mb: MeshBuilder, a: Vector2, b: Vector2, c: Vector2, d: Vector2, color: Color, lift := LIFT) -> void:
	if (b - a).cross(c - a) > 0.0:
		mb.quad(_ground(a, lift), _ground(d, lift), _ground(c, lift), _ground(b, lift), color)
	else:
		mb.quad(_ground(a, lift), _ground(b, lift), _ground(c, lift), _ground(d, lift), color)


## Devant la porte : terre battue chez les pauvres, dalles chez les riches.
func _doorstep(b: Dictionary, tier: int) -> void:
	var plan := BuildingPlan.make(b)
	var at := Vector2(b.pos.x, b.pos.z)
	var front: float = plan.door_z
	var door: float = plan.door_x
	var world := func(x: float, z: float) -> Vector2:
		return at + Vector2(door + x, front + z).rotated(-b.rot)
	var mb := _chunk(at)
	if tier == 3:
		for row in 4:
			for k in 3:
				var x := (k - 1.5) * 0.75 + (row % 2) * 0.2
				var z := 0.5 + row * 0.62
				_patch(mb, world.call(x, z), world.call(x + 0.69, z), world.call(x + 0.69, z + 0.56),
						world.call(x, z + 0.56), FLAG.darkened(_rng.randf_range(0.0, 0.2)))
		return
	const SIDES := 11
	var ring: Array[Vector2] = []
	for k in SIDES:
		var a := k * TAU / SIDES
		ring.append(world.call(cos(a) * _rng.randf_range(0.9, 1.5), 1.35 + sin(a) * _rng.randf_range(0.9, 1.6)))
	var middle: Vector2 = world.call(0.0, 1.35)
	var earth := EARTH.darkened(_rng.randf_range(0.0, 0.12))
	for k in SIDES:
		var p := ring[k]
		var q := ring[(k + 1) % SIDES]
		if (p - middle).cross(q - middle) > 0.0:
			mb.tri(_ground(middle), _ground(q), _ground(p), earth)
		else:
			mb.tri(_ground(middle), _ground(p), _ground(q), earth)
	if tier == 1:
		_straw(world.call(_rng.randf_range(-1.0, 1.0), 2.0), 10)


## Brins épars, posés à plat.
func _straw(centre: Vector2, count := 36) -> void:
	var mb := _chunk(centre)
	for n in count:
		var p := centre + Vector2.from_angle(_rng.randf() * TAU) * _rng.randf_range(0.2, 2.2)
		var along := Vector2.from_angle(_rng.randf() * TAU) * _rng.randf_range(0.12, 0.28)
		var side := along.orthogonal().normalized() * 0.025
		_patch(mb, p - side, p + side, p + along + side, p + along - side,
				STRAW.darkened(_rng.randf_range(0.0, 0.25)), LIFT + 0.015)


## Allées dallées des portes au donjon, tapis devant sa porte et bannières.
func _court() -> void:
	var y := _data.castle_y
	for side in 4:
		var xf := Transform3D(Basis(Vector3.UP, side * PI * 0.5), Vector3(0, y, 0))
		var mb := _chunk(Vector2(0, 30).rotated(-side * PI * 0.5))
		var z := LANE_FROM
		while z < LANE_TO:
			var x := -LANE_HALF
			while x < LANE_HALF - 0.1:
				var w := minf(_rng.randf_range(0.8, 1.5), LANE_HALF - x)
				_slab(mb, xf, x, z, x + w - 0.07, z + 0.93, LIFT, FLAG.darkened(_rng.randf_range(0.04, 0.24)))
				x += w
			z += 1.0
		if side == 0: # la porte du donjon regarde vers +z
			# Jusqu'au seuil seulement : dedans, il cacherait les zones rouges des attaques.
			_slab(mb, xf, -1.4, 22.2, 1.4, 34.0, LIFT + 0.02, GOLD.darkened(0.2))
			_slab(mb, xf, -1.2, 22.2, 1.2, 33.8, LIFT + 0.03, CARPET)
		# Bannières sur la face intérieure du rempart et sur le donjon.
		var wall := xf * Transform3D(Basis(Vector3.UP, PI), Vector3(0, 0, IslandData.CASTLE_HALF - 2.0))
		for t: float in BANNER_AT:
			for s: float in [-1.0, 1.0]:
				_hanging(_chunk(Vector2(0, 30).rotated(-side * PI * 0.5)), wall, s * t, 9.6, 4.4, 0.3)
		var keep := xf * Transform3D(Basis.IDENTITY, Vector3(0, 0, 22.0))
		for x: float in [-7.0, 7.0]:
			_hanging(mb, keep, x, 9.0, 6.0, 0.2)


func _slab(mb: MeshBuilder, xf: Transform3D, x0: float, z0: float, x1: float, z1: float, lift: float,
		color: Color) -> void:
	mb.quad(xf * Vector3(x0, lift, z1), xf * Vector3(x1, lift, z1), xf * Vector3(x1, lift, z0),
			xf * Vector3(x0, lift, z0), color)


## Bannière à deux pointes pendue à un mur (repère : x le long, z vers le dehors).
func _hanging(mb: MeshBuilder, f: Transform3D, x: float, top: float, length: float, out: float) -> void:
	var w := length * 0.2
	var fork := top - length * 0.8
	var low := top - length
	mb.box(f, Vector3(x - w - 0.15, top, 0), Vector3(x + w + 0.15, top + 0.15, out + 0.05), GOLD.darkened(0.3))
	mb.quad(f * Vector3(x - w, fork, out), f * Vector3(x + w, fork, out), f * Vector3(x + w, top, out),
			f * Vector3(x - w, top, out), CARPET)
	mb.tri(f * Vector3(x - w, fork, out), f * Vector3(x - w, low, out), f * Vector3(x, fork, out), CARPET)
	mb.tri(f * Vector3(x, fork, out), f * Vector3(x + w, low, out), f * Vector3(x + w, fork, out), CARPET)
	var mid := top - length * 0.38
	var r := w * 0.55
	mb.quad(f * Vector3(x - r, mid, out + 0.02), f * Vector3(x, mid - r * 1.4, out + 0.02),
			f * Vector3(x + r, mid, out + 0.02), f * Vector3(x, mid + r * 1.4, out + 0.02), GOLD)
