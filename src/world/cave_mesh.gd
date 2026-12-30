extends RefCounted
## Dessin d'une caverne creusée (massif.gd) : la voûte et son sommet de roche, la galerie et
## sa bouche dans la falaise, les braseros. Tout est en coordonnées du monde.

const IslandData := preload("res://src/world/island_data.gd")
const Massif := preload("res://src/world/massif.gd")
const MeshBuilder := preload("res://src/world/mesh_builder.gd")

const Style := preload("res://src/world/ground_style.gd")
const Surface := preload("res://src/view/surface_settings.gd")

const ROCK := Color(0.37, 0.35, 0.34, Surface.RAW_ROCK)
const MOSS := Color(0.28, 0.34, 0.21, Surface.RAW_ROCK)
const TREE_SIZE := 0.75 ## taille des sapins semés sur la montagne
const TREE_SINK := 0.5  ## m : leur pied descend dans la roche en pente
const TREE_SLOPE := 1.0 ## la face la plus raide où il en pousse
const TREE_FOOT := 1.0  ## m : le rayon du pied d'un sapin de taille 1 ; il tient en entier sur sa face
const VAULT_BUMP := 1.6 ## m : les bosses du plafond montent d'autant
const NEEDLE_SINK := 3.0 ## m : les aiguilles de la pointe s'enfoncent d'autant
const NEEDLE_ROOT := 11.0 ## m : et leur pied continue dessous, du côté où la pente descend plus vite que lui
const WOOD := Color(0.30, 0.20, 0.12)
const FLAME := Color(1.0, 0.55, 0.12)
const CaveNetMesh := preload("res://src/world/cave_net_mesh.gd")
const LairMesh := preload("res://src/world/lair_mesh.gd")
const TORCH_UP := 2.6    ## m : hauteur des torches de la paroi au-dessus du sol de la salle
const TORCH_REACH := 30.0 ## m : jusqu'où chercher la paroi
const FIRE_LIGHT := Color(1.0, 0.58, 0.24)
const FIRE_RANGE := 22.0
const FIRE_ENERGY := 2.6
const FIRE_SEEN := 260.0 ## m : plus loin, la lueur s'éteint (pas la flamme)
const BRAZIER_RADIUS := 1.1 ## son cercle de pierres
const BRAZIER_STEP := 0.25  ## dénivelé toléré sous lui

const ARCH := 2.5    ## la voûte de la galerie monte d'autant au milieu
const SEGMENTS := 40
## Le dehors : la pente décide (roche, mousse, neige) ; les aiguilles, toujours de roche.
const BY_SLOPE: Array[int] = [0, 0, 0, 0]
const ALL_ROCK: Array[int] = [0, 0, 0, 255]
const BIG_CAP := 29.0 ## la voûte du troll : les aiguilles d'un sommet plus petit rapetissent d'autant


## Pose la roche et rend ses triangles, pour la collision qui retient la caméra. mb : l'intérieur ;
## crust : le dehors, peint par le shader du sol comme la montagne ; trees : ses sapins.
static func build(mb: MeshBuilder, crust: MeshBuilder, data: IslandData, lair: Dictionary, spec: Dictionary,
		trees: Array[Dictionary]) -> PackedVector3Array:
	var massif: Dictionary = spec.massif
	var rng := RandomNumberGenerator.new()
	rng.seed = int(float(lair.rot) * 1000000.0) + 7
	var from := mb.verts.size()
	var origin := Vector3(lair.pos.x, lair.y, lair.pos.y)
	_vault(mb, rng, massif, origin, lair.rot)
	_summit(crust, rng, data, massif, origin, lair.rot, lair.peak, trees)
	for way: Vector2 in Massif.entries(lair):
		var out := Vector3(way.x, 0, way.y)
		_gallery(mb, crust, rng, data, massif, origin, out, Vector3(-out.z, 0, out.x))
	crust.set_layers(PackedByteArray(BY_SLOPE))
	return mb.verts.slice(from) + crust.verts


## Dessous de la salle : des facettes sombres et des stalactites.
static func _vault(mb: MeshBuilder, rng: RandomNumberGenerator, massif: Dictionary, origin: Vector3,
		turn: float) -> void:
	var cap: float = massif.cap
	var grid := []
	for r: float in [0.0, 0.22, 0.42, 0.62, 0.82, 1.0]:
		var ring := PackedVector3Array()
		for k in SEGMENTS:
			var a := turn + k * TAU / SEGMENTS
			var low: float = float(massif.ceiling) - float(massif.drop) * r * r + (rng.randf_range(0.0, VAULT_BUMP) if r > 0.0 else 0.0)
			ring.append(origin + Vector3(cos(a) * r * cap, low, sin(a) * r * cap))
		grid.append(ring)
	_strip(mb, rng, grid, ROCK.darkened(0.45), false)
	for k in 46:
		var a := rng.randf() * TAU
		var r := sqrt(rng.randf()) * cap * 0.85
		var low: float = float(massif.ceiling) - float(massif.drop) * pow(r / cap, 2.0) + 0.5
		var long := rng.randf_range(1.0, 2.6)
		mb.cone(Transform3D.IDENTITY, origin + Vector3(cos(a) * r, low - long, sin(a) * r), 0.0,
				rng.randf_range(0.25, 0.75), long + 0.4, 5, ROCK.darkened(rng.randf_range(0.25, 0.45)))


## Le sommet qui recouvre la salle, des bords de la paroi jusqu'à la pointe, avec ses pins.
static func _summit(mb: MeshBuilder, rng: RandomNumberGenerator, data: IslandData, massif: Dictionary,
		origin: Vector3, turn: float, peak: float, trees: Array[Dictionary]) -> void:
	var reach: float = float(massif.cap) + Massif.TOP_RIM
	var shares := [0.0, 0.18, 0.38, 0.58, 0.78, 0.92, 1.0]
	var edges := PackedFloat32Array()
	for k in SEGMENTS:
		var a := turn + k * TAU / SEGMENTS
		var h := data.height_at(origin.x + cos(a) * reach, origin.z + sin(a) * reach)
		edges.append(maxf(h - origin.y, float(massif.height) - 6.0) - 1.5)
	var grid := []
	var back := -Vector3(cos(turn), 0, sin(turn)) * float(massif.lean)
	for share: float in shares:
		var ring := PackedVector3Array()
		for k in SEGMENTS:
			var a := turn + k * TAU / SEGMENTS
			# Des arêtes descendent de la pointe, qui penche vers le fond.
			var ridge := sin(k * TAU * 4.0 / SEGMENTS + 1.3) * 5.0 * (1.0 - share) * share * 4.0 * 0.6
			var top := lerpf(peak - 4.0, edges[k], pow(share, 1.15)) + ridge
			if share > 0.0 and share < 1.0:
				top += rng.randf_range(-2.6, 3.2)
			var r: float = share * reach
			ring.append(origin + Vector3(cos(a) * r, clampf(top, float(massif.ceiling) + 3.0, peak),
					sin(a) * r) + back * pow(1.0 - share, 1.5))
		grid.append(ring)
	_strip(mb, rng, grid, ROCK, true)
	mb.set_layers(PackedByteArray(BY_SLOPE))
	# Des aiguilles autour de la pointe : une crête, pas un dôme.
	var share_size := float(massif.cap) / BIG_CAP
	for k in 9:
		var ring := rng.randi_range(0, 2)
		var foot: Vector3 = (grid[ring] as PackedVector3Array)[(k * SEGMENTS / 9 + rng.randi_range(0, 3)) % SEGMENTS]
		var tall := (rng.randf_range(7.0, 14.0) - ring * 2.0) * share_size
		var wide := rng.randf_range(3.5, 6.0) * share_size
		var shade := Style.ROCK.lightened(rng.randf_range(-0.05, 0.12))
		var face := rng.randf() * TAU
		var root := NEEDLE_ROOT * share_size
		foot.y -= NEEDLE_SINK
		mb.cone(Transform3D.IDENTITY, foot, wide, 0.0, tall, 5, shade, face)
		mb.cone(Transform3D.IDENTITY, foot + Vector3.DOWN * root, wide * 1.3, wide, root, 5, shade, face)
	mb.set_layers(PackedByteArray(ALL_ROCK))
	var taken := {}
	for k in 80:
		var ring := rng.randi_range(2, shares.size() - 3)
		var spoke := rng.randi_range(0, SEGMENTS - 1)
		var fir := {"kind": "pine", "scale": rng.randf_range(0.8, 1.4) * TREE_SIZE, "rot": rng.randf_range(0.0, TAU)}
		if _root(fir, grid, ring, spoke, taken):
			trees.append(fir)


## Plante un sapin (« pos », « slope » : la pente, montée par mètre vers x et vers z) au milieu d'une face du sommet, jamais sur une
## arête : la première, en tournant depuis cette case de la trame, qui n'est ni trop raide, ni trop étroite, ni déjà prise. Faux s'il n'y
## en a plus.
static func _root(fir: Dictionary, grid: Array, ring: int, spoke: int, taken: Dictionary) -> bool:
	for k in SEGMENTS:
		for t: PackedVector3Array in _halves(grid, ring, (spoke + k) % SEGMENTS):
			var middle := (t[0] + t[1] + t[2]) / 3.0
			var up := (t[1] - t[0]).cross(t[2] - t[0])
			var slope := -Vector2(up.x, up.z) / up.y
			var room := up.length() / 3.0 / maxf(t[0].distance_to(t[1]), maxf(t[1].distance_to(t[2]), t[2].distance_to(t[0])))
			if slope.length() <= TREE_SLOPE and room >= TREE_FOOT * fir.scale and not taken.has(middle):
				taken[middle] = true
				fir.merge({"pos": middle + Vector3.DOWN * TREE_SINK, "slope": slope})
				return true
	return false


## Les deux faces d'une case entre deux anneaux de la trame.
static func _halves(grid: Array, ring: int, k: int) -> Array[PackedVector3Array]:
	var a: PackedVector3Array = grid[ring]
	var b: PackedVector3Array = grid[ring + 1]
	var n := (k + 1) % a.size()
	return [PackedVector3Array([a[k], a[n], b[n]]), PackedVector3Array([a[k], b[n], b[k]])]


## Galerie d'entrée : sa voûte, le dos de roche au-dessus et la face de la falaise, percée.
static func _gallery(mb: MeshBuilder, crust: MeshBuilder, rng: RandomNumberGenerator, data: IslandData, massif: Dictionary,
		origin: Vector3, dir: Vector3, side: Vector3) -> void:
	var bank := float(massif.bank) + 2.0
	var acrosses := [-bank, -8.5, -6.0, -3.0, 0.0, 3.0, 6.0, 8.5, bank]
	var alongs: Array = range(5).map(func(k: int) -> float: return lerpf(massif.floor, massif.mouth, k / 4.0))
	var under := []
	var over := []
	for along: float in alongs:
		var low := PackedVector3Array()
		var high := PackedVector3Array()
		var walls: Array[float] = []
		for s: float in [-1.0, 1.0]:
			var q := origin + dir * along + side * s * (bank + 1.0)
			walls.append(maxf(data.height_at(q.x, q.z) - origin.y, float(massif.tunnel) + 3.0))
		for across: float in acrosses:
			var t := across / bank
			var arch: float = float(massif.tunnel) + ARCH * (1.0 - t * t) + rng.randf_range(0.0, 0.7)
			var top: float = lerpf(walls[0], walls[1], t * 0.5 + 0.5) + 2.5 * (1.0 - t * t) + rng.randf_range(-1.0, 1.0)
			low.append(origin + dir * along + side * across + Vector3.UP * arch)
			high.append(origin + dir * along + side * across + Vector3.UP * maxf(top, arch + 1.5))
		under.append(low)
		over.append(high)
	_strip(mb, rng, under, ROCK.darkened(0.4), false, false)
	_strip(crust, rng, over, ROCK, true, false)
	# La face : en bas l'ouverture, sur les côtés des piliers jusqu'au sol.
	var front: PackedVector3Array = under[-1]
	var crest: PackedVector3Array = over[-1]
	var rows: Array[Array] = [[], [], [], []] # des Array : un Packed passé par « as » est copié
	for k in acrosses.size():
		var low: Vector3 = front[k]
		if absf(acrosses[k]) >= 8.0:
			low.y = origin.y - 1.0
		var span: float = crest[k].y - low.y
		var shares := [0.0, 0.3, 0.65, 1.0]
		for row in 4:
			var bulge := rng.randf_range(-0.2, 1.4) if row == 1 or row == 2 else 0.0
			rows[row].append(Vector3(low.x, low.y + span * shares[row], low.z) + dir * bulge)
	for row in 3:
		for k in acrosses.size() - 1:
			var shade := ROCK.darkened(rng.randf_range(-0.08, 0.22))
			_facing(crust, rows[row][k], rows[row][k + 1], rows[row + 1][k + 1], dir, shade)
			_facing(crust, rows[row][k], rows[row + 1][k + 1], rows[row + 1][k], dir, shade.darkened(0.05))
			# Son revers, vu de la galerie : sans lui, on verrait le ciel à travers les piliers.
			_facing(mb, rows[row][k], rows[row][k + 1], rows[row + 1][k + 1], -dir, ROCK.darkened(0.4))
			_facing(mb, rows[row][k], rows[row + 1][k + 1], rows[row + 1][k], -dir, ROCK.darkened(0.45))
	# Dents de pierre au bord de la bouche.
	for k in range(1, acrosses.size() - 1):
		var long := rng.randf_range(0.5, 1.5)
		mb.cone(Transform3D.IDENTITY, front[k] - Vector3.UP * long - dir * 0.3, 0.0, 0.55, long + 0.3, 5,
				ROCK.darkened(0.2))


## Un triangle vu du côté « out ».
static func _facing(mb: MeshBuilder, a: Vector3, b: Vector3, c: Vector3, out: Vector3, color: Color) -> void:
	if (b - a).cross(c - a).dot(out) >= 0.0:
		mb.tri(a, b, c, color)
	else:
		mb.tri(a, c, b, color)


## Relie des rangées de points. up : vu du dessus, sinon du dessous ; closed : en anneau.
static func _strip(mb: MeshBuilder, rng: RandomNumberGenerator, grid: Array, color: Color, up: bool,
		closed := true) -> void:
	var out := Vector3.UP if up else Vector3.DOWN
	for i in grid.size() - 1:
		var count: int = grid[i].size()
		for k in (count if closed else count - 1):
			for t: PackedVector3Array in _halves(grid, i, k):
				if t[0].is_equal_approx(t[1]) or t[1].is_equal_approx(t[2]):
					continue
				var shade := color.darkened(rng.randf_range(-0.07, 0.14))
				var flat := absf((t[1] - t[0]).cross(t[2] - t[0]).normalized().y)
				if up and flat > 0.82 and rng.randf() < 0.7:
					shade = MOSS.darkened(rng.randf_range(-0.05, 0.15))
				_facing(mb, t[0], t[1], t[2], out, shade)


## Places des braseros au sol. Là où le sol n'est pas plat sous lui (parois d'une galerie),
## le brasero est ramené vers l'axe : ni flamme ni pierre en l'air.
static func fires(data: IslandData, lair: Dictionary, spec: Dictionary) -> PackedVector3Array:
	if lair.has("net"): # les torches d'un réseau (cave_net_mesh.gd)
		return lair.net.torches
	var out := PackedVector3Array()
	var dir := Vector2.from_angle(lair.rot)
	for at: Array in spec.fires:
		var p := Vector2.ZERO
		var low := 0.0
		for k in 9:
			p = lair.pos + dir * float(at[0]) + dir.orthogonal() * float(at[1]) * (1.0 - k * 0.1)
			low = data.low_ground(p.x, p.y, BRAZIER_RADIUS)
			if data.height_at(p.x, p.y) - low <= BRAZIER_STEP:
				break
		out.append(Vector3(p.x, low, p.y))
	return out


## Les torches sur les parois de la salle et de la galerie (massif « torches » de
## lair_catalog.gd : [départ vers l'entrée, en travers, direction en degrés]). La paroi est
## un bloc de l'enceinte s'il y en a un sur le chemin, sinon le relief : on marche jusqu'à ce
## qu'il monte à la hauteur voulue.
static func wall_torches(data: IslandData, lair: Dictionary, spec: Dictionary) -> Array:
	var out: Array = []
	var ring := ring_faces(data, lair)
	for t: Array in spec.massif.get("torches", []):
		var from := Massif.point(lair, Vector2(t[0], t[1]))
		var way := Vector2.from_angle(float(lair.rot) + deg_to_rad(float(t[2])))
		var y: float = float(lair.y) + TORCH_UP
		var way3 := Vector3(way.x, 0, way.y)
		var aim := Vector3(from.x, y, from.y) + way3 * (float(lair.radius) - 1.5)
		var block := CaveNetMesh._on_face(ring, aim, Vector3(-way.y, 0, way.x), -way3)
		if not block.is_empty():
			out.append(_torch(block.at, block.out))
			continue
		var near := 0.0
		var far := 0.0
		while far < TORCH_REACH and data.height_at(from.x + way.x * far, from.y + way.y * far) < y:
			near = far
			far += 0.25
		if far >= TORCH_REACH:
			continue
		for k in 8:
			var mid := (near + far) * 0.5
			if data.height_at(from.x + way.x * mid, from.y + way.y * mid) < y:
				near = mid
			else:
				far = mid
		var p := from + way * far
		out.append(_torch(Vector3(p.x, y, p.y), -way3))
	return out


static func _torch(at: Vector3, normal: Vector3) -> Dictionary:
	var mount := Transform3D(Basis.looking_at(-normal, Vector3.UP), at)
	return {"at": at, "out": normal, "flame": mount * (CaveNetMesh.WALL_TORCH.flame as Vector3), "entrance": false}


## Les triangles des blocs de l'enceinte, tels que home_mesh.gd les dessine.
static func ring_faces(data: IslandData, lair: Dictionary) -> PackedVector3Array:
	var mb := MeshBuilder.new()
	for b: Dictionary in data.buildings:
		if b.get("lair", false) and b.kind == "rockwall" \
				and Vector2(b.pos.x, b.pos.z).distance_to(lair.pos) < float(lair.radius) + 6.0:
			LairMesh.build(mb, Transform3D(Basis(Vector3.UP, b.rot), b.pos), b.kind, b.size, b.tint)
	return mb.verts


static func brazier(mb: MeshBuilder, glow: MeshBuilder, at: Vector3) -> void:
	var xf := Transform3D(Basis.IDENTITY, at)
	for k in 7:
		var a := k * TAU / 7.0
		mb.blob(at + Vector3(cos(a) * 0.9, 0.1, sin(a) * 0.9), Vector3(0.3, 0.22, 0.3), ROCK.lightened(0.05), 0.2, k)
	for k in 3:
		var lie := Transform3D(Basis(Vector3.UP, k * PI / 3.0), at + Vector3.UP * 0.1)
		mb.box(lie, Vector3(-0.75, 0, -0.1), Vector3(0.75, 0.2, 0.1), WOOD)
	glow.cone(xf, Vector3(0, 0.2, 0), 0.42, 0.0, 1.4, 6, FLAME)
	glow.cone(xf, Vector3(0.22, 0.2, 0.1), 0.24, 0.0, 0.9, 5, FLAME.lightened(0.2), 0.7)
	glow.cone(xf, Vector3(-0.16, 0.2, -0.12), 0.2, 0.0, 1.1, 4, Color(1.0, 0.82, 0.35), 1.9)
