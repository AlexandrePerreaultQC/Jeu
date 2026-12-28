extends RefCounted
## Formes des bourgs et des hautes villes (town_catalog.gd) : beffroi, toits des tours et des
## portes, murs et escaliers des terrasses, quais des canaux. « look » : couleurs « walls » d'un
## style, avec leurs matières (look()). Affichage seul : les collisions sont dans island_view.gd.

const MeshBuilder := preload("res://src/world/mesh_builder.gd")
const Surface := preload("res://src/view/surface_settings.gd")
const Catalog := preload("res://src/world/town_catalog.gd")
const LairMesh := preload("res://src/world/lair_mesh.gd")
const CastleDress := preload("res://src/world/castle_dress.gd")

const GOLD := Color(0.95, 0.74, 0.24)
const GLASS := Color(0.16, 0.19, 0.24)
const WOOD := Color(0.29, 0.18, 0.10)
const PAVING := Color(0.60, 0.57, 0.52, Surface.STONE)
const DEEP := 4.0           ## la maçonnerie descend d'autant sous le sol
const TURRET := {"from": 4.6, "radius": 1.75, "top": 8.8, "roof": 4.2} ## échauguette d'une porte
const TOWER_ROOF := {"posts": 2.9, "rise": 6.0, "over": 0.9}
const QUAY_STEP := 0.24     ## hauteur des gradins d'un quai
## Couleurs d'une pierre sans style.
const PLAIN := {"stone": Color(0.52, 0.50, 0.49, Surface.STONE), "dark": Color(0.36, 0.34, 0.34),
		"roof": Color(0.30, 0.24, 0.30), "banner": Color(0.70, 0.13, 0.13)}


## Les couleurs « walls » d'un style, avec leur matière dans l'alpha.
static func look(walls: Dictionary) -> Dictionary:
	return {"stone": Color(walls.stone, Surface.STONE), "dark": Color(walls.dark, Surface.STONE),
			"roof": Color(walls.roof, Surface.TILES), "banner": walls.banner,
			"rock": Color(walls.get("rock", LairMesh.ROCK), Surface.RAW_ROCK)}


static func flag(mb: MeshBuilder, xf: Transform3D, base: Vector3, height: float, color: Color) -> void:
	mb.box(xf, base + Vector3(-0.06, 0, -0.06), base + Vector3(0.06, height, 0.06), WOOD)
	var a := base + Vector3(0.06, height, 0)
	var b := base + Vector3(0.06, height - 0.9, 0)
	var c := base + Vector3(1.7, height - 0.45, 0)
	mb.tri(xf * a, xf * b, xf * c, color)
	mb.tri(xf * a, xf * c, xf * b, color)


## Bannière à deux pointes sur une face +z.
static func banner(mb: MeshBuilder, xf: Transform3D, x: float, top: float, z: float, wide: float, high: float,
		color: Color) -> void:
	var w := wide * 0.5
	var low := top - high
	mb.box(xf, Vector3(x - w - 0.1, top, z - 0.05), Vector3(x + w + 0.1, top + 0.1, z + 0.12), WOOD)
	for part: Array in [[-w, 0.0], [0.0, w]]:
		var x0: float = x + part[0]
		var x1: float = x + part[1]
		var y0 := low if part[0] < 0.0 else low + wide * 0.45
		var y1 := low + wide * 0.45 if part[0] < 0.0 else low
		mb.quad(xf * Vector3(x0, y0, z + 0.08), xf * Vector3(x1, y1, z + 0.08), xf * Vector3(x1, top, z + 0.08),
				xf * Vector3(x0, top, z + 0.08), color)


## Toit pointu à pans, avec son avant-toit et son dessous.
static func spire(mb: MeshBuilder, xf: Transform3D, at: Vector3, radius: float, rise: float, sides: int, roof: Color,
		turn := 0.0) -> void:
	mb.cone(xf, at - Vector3(0, 0.25, 0), radius * 0.94, radius, 0.25, sides, roof.darkened(0.35), turn)
	mb.cone(xf, at, radius, radius * 0.62, rise * 0.26, sides, roof, turn)
	mb.cone(xf, at + Vector3(0, rise * 0.26, 0), radius * 0.62, 0.0, rise * 0.74, sides, roof, turn)


## Échauguette au sommet d'un pilier de porte : en encorbellement, au-dessus du passage.
static func gate_turret(mb: MeshBuilder, xf: Transform3D, size: Vector3, look: Dictionary) -> void:
	var r: float = TURRET.radius
	var low: float = TURRET.from
	var top: float = TURRET.top
	mb.cone(xf, Vector3(0, low - 1.2, 0), size.x * 0.5, r, 1.2, 8, look.dark)
	mb.cone(xf, Vector3(0, low, 0), r, r, top - low, 8, look.stone)
	mb.cone(xf, Vector3(0, top - 0.5, 0), r + 0.18, r + 0.18, 0.3, 8, look.dark)
	spire(mb, xf, Vector3(0, top, 0), r + 0.55, TURRET.roof, 8, look.roof)
	flag(mb, xf, Vector3(0, top + float(TURRET.roof) - 0.3, 0), 1.9, look.banner)
	for turn: float in [0.0, PI]:
		var face := xf * Transform3D(Basis(Vector3.UP, turn), Vector3.ZERO)
		banner(mb, face, 0.0, top - 0.8, r * 0.93, 1.1, 3.0, look.banner)
	for turn: float in [PI * 0.5, -PI * 0.5]:
		var face := xf * Transform3D(Basis(Vector3.UP, turn), Vector3.ZERO)
		mb.box(face, Vector3(-0.14, 6.2, r * 0.8), Vector3(0.14, 7.5, r * 0.93 + 0.03), GLASS)


## Le toit d'une tour de rempart, sur ses poteaux : la plateforme reste ouverte dessous.
static func tower_roof(mb: MeshBuilder, xf: Transform3D, size: Vector3, look: Dictionary) -> void:
	var h := size.x * 0.5
	var y: float = size.y + float(TOWER_ROOF.posts)
	for x: float in [-h, h - 0.3]:
		for z: float in [-h, h - 0.3]:
			mb.box(xf, Vector3(x, size.y, z), Vector3(x + 0.3, y, z + 0.3), WOOD)
	for z: float in [-h, h - 0.3]:
		mb.box(xf, Vector3(-h, y - 0.3, z), Vector3(h, y, z + 0.3), WOOD)
	spire(mb, xf, Vector3(0, y, 0), h * sqrt(2.0) + float(TOWER_ROOF.over), TOWER_ROOF.rise, 4, look.roof, PI * 0.25)
	flag(mb, xf, Vector3(0, y + float(TOWER_ROOF.rise) - 0.4, 0), 2.4, look.banner)


## Le beffroi : une salle de pierre et sa tour à horloge (+z), flèche au-dessus.
static func belfry(mb: MeshBuilder, glow: MeshBuilder, xf: Transform3D, s: Vector3, depth: float, look: Dictionary) -> void:
	var hx := s.x * 0.5
	var hz := s.z * 0.5
	var t: float = Catalog.BELFRY_TOWER.side * 0.5
	var high: float = Catalog.BELFRY_TOWER.height
	var back := hz - t * 2.0
	mb.box(xf, Vector3(-hx, -depth, -hz), Vector3(hx, s.y - 2.2, back), look.stone)
	mb.box(xf, Vector3(-hx - 0.12, -depth, -hz - 0.12), Vector3(hx + 0.12, 0.8, back), look.dark)
	var nave := xf * Transform3D(Basis(Vector3.UP, PI * 0.5), Vector3(0, 0, (back - hz) * 0.5))
	mb.gable(nave, (hz + back) * 0.5, hx, s.y - 2.2, 3.4, look.roof, look.stone, 0.35)
	var tower := xf * Transform3D(Basis.IDENTITY, Vector3(0, 0, hz - t))
	mb.box(tower, Vector3(-t, -depth, -t), Vector3(t, high, t), look.stone)
	mb.box(tower, Vector3(-t - 0.2, -depth, -t - 0.2), Vector3(t + 0.2, 1.1, t + 0.2), look.dark)
	for y: float in [s.y, high - 0.6]:
		mb.box(tower, Vector3(-t - 0.2, y, -t - 0.2), Vector3(t + 0.2, y + 0.4, t + 0.2), look.dark)
	spire(mb, tower, Vector3(0, high, 0), t * sqrt(2.0) + 0.6, Catalog.BELFRY_TOWER.spire, 4, look.roof, PI * 0.25)
	flag(mb, tower, Vector3(0, high + float(Catalog.BELFRY_TOWER.spire) - 0.4, 0), 2.2, look.banner)
	for side in 4:
		var face := tower * Transform3D(Basis(Vector3.UP, side * PI * 0.5), Vector3.ZERO)
		CastleDress.quoins(mb, face, t, t, 1.1, high - 0.7, look.dark)
		# L'horloge, éclairée comme les lanternes, et les ouïes des cloches.
		var clock: float = Catalog.BELFRY_TOWER.clock
		var dial := face * Transform3D(Basis(Vector3.RIGHT, PI * 0.5), Vector3(0, clock, t))
		mb.cone(dial, Vector3.ZERO, 1.25, 1.25, 0.12, 14, look.dark)
		glow.cone(dial, Vector3(0, 0.1, 0), 1.05, 1.05, 0.06, 14, GOLD)
		mb.box(face, Vector3(-0.06, clock, t + 0.16), Vector3(0.06, clock + 0.85, t + 0.2), WOOD)
		mb.box(face, Vector3(-0.06, clock - 0.06, t + 0.16), Vector3(0.6, clock + 0.06, t + 0.2), WOOD)
		if side != 2:
			mb.box(face, Vector3(-0.35, s.y + 1.0, t - 0.1), Vector3(0.35, s.y + 2.6, t + 0.05), GLASS)
			mb.box(face, Vector3(-0.55, s.y + 0.75, t - 0.1), Vector3(0.55, s.y + 1.0, t + 0.2), look.dark)
	# La porte et ses bannières.
	mb.box(xf, Vector3(-0.95, 0, hz), Vector3(0.95, 2.9, hz + 0.1), Color(WOOD, Surface.PLANKS))
	for x: float in [-1.25, 0.95]:
		mb.box(xf, Vector3(x, 0, hz), Vector3(x + 0.3, 3.2, hz + 0.24), look.dark)
	mb.box(xf, Vector3(-1.4, 2.9, hz), Vector3(1.4, 3.3, hz + 0.28), look.dark)
	for x: float in [-1.75, 1.75]:
		banner(mb, xf, x, 6.6, hz, 0.9, 3.0, look.banner)
	for x: float in [-1.0, 1.0]:
		var side := xf * Transform3D(Basis(Vector3.UP, x * PI * 0.5), Vector3(0, 0, (back - hz) * 0.5))
		CastleDress.slit(mb, side, 0.0, 1.8, hx, look.dark)


## Mur de soutènement : plein sous le bord d'une terrasse, dallé dessus.
static func terrace_wall(mb: MeshBuilder, xf: Transform3D, s: Vector3, look: Dictionary) -> void:
	var h := s * 0.5
	mb.box(xf, Vector3(-h.x, -DEEP, -h.z), Vector3(h.x, s.y - 0.2, h.z), look.stone)
	mb.box(xf, Vector3(-h.x, s.y - 0.2, -h.z), Vector3(h.x, s.y + 0.02, h.z), PAVING.darkened(0.08))
	if s.x > CastleDress.BUTTRESS.every:
		CastleDress.buttresses(mb, xf, h.x, h.z, s.y, DEEP, look.dark)


## Le parapet, du pied du mur à ses créneaux : seul le haut se voit derrière le mur.
static func terrace_rail(mb: MeshBuilder, xf: Transform3D, s: Vector3, look: Dictionary) -> void:
	var h := s * 0.5
	mb.box(xf, Vector3(-h.x, -DEEP, -h.z), Vector3(h.x, 0.7, h.z + 0.14), look.dark)
	mb.box(xf, Vector3(-h.x, 0.7, -h.z), Vector3(h.x, s.y - 0.25, h.z + 0.02), look.stone)
	mb.box(xf, Vector3(-h.x, s.y - Catalog.RAIL - 0.35, -h.z), Vector3(h.x, s.y - Catalog.RAIL - 0.05, h.z + 0.14), look.dark)
	var teeth := maxi(int(s.x / 1.6), 1)
	for k in teeth:
		var x := -h.x + (k + 0.5) * s.x / teeth
		mb.box(xf, Vector3(x - 0.4, s.y - 0.25, -h.z), Vector3(x + 0.4, s.y + 0.2, h.z + 0.02), look.stone)


static func terrace_turret(mb: MeshBuilder, glow: MeshBuilder, xf: Transform3D, s: Vector3, look: Dictionary) -> void:
	var r := s.x * 0.5
	mb.cone(xf, Vector3(0, -DEEP, 0), r, r, DEEP + s.y, 10, look.stone)
	mb.cone(xf, Vector3(0, -DEEP, 0), r + 0.2, r + 0.2, DEEP + 0.7, 10, look.dark)
	mb.cone(xf, Vector3(0, s.y - 0.35, 0), r + 0.18, r + 0.18, 0.3, 10, look.dark)
	for k in 5:
		var at := xf * Transform3D(Basis(Vector3.UP, (k + 0.5) * TAU / 5.0), Vector3.ZERO)
		mb.box(at, Vector3(-0.7, s.y - 0.05, r - 0.55), Vector3(0.7, s.y + 0.6, r), look.stone)
	mb.cone(xf, Vector3(0, s.y, 0), 0.3, 0.6, 1.0, 6, look.dark)
	glow.cone(xf, Vector3(0, s.y + 1.0, 0), 0.5, 0.0, 0.9, 6, Color(1.0, 0.62, 0.18))


## Une volée de marches posée sur le sol en pente. stair : {pos, rot, low, high, rise} : elle
## monte de z = low à z = high, dans le repère du village.
static func stairs(mb: MeshBuilder, stair: Dictionary, look: Dictionary) -> void:
	var xf := Transform3D(Basis(Vector3.UP, stair.rot), stair.pos)
	var count := roundi(float(stair.rise) / Catalog.STAIR_STEP)
	var run: float = (float(stair.low) - float(stair.high)) / count
	const HALF := Catalog.STAIR_HALF
	for k in count:
		var z: float = float(stair.low) - k * run
		var y: float = (k + 1) * float(stair.rise) / count
		mb.box(xf, Vector3(-HALF, y - 0.8, z - run), Vector3(HALF, y - 0.05, z), look.dark)
		mb.box(xf, Vector3(-HALF, y - 0.05, z - run), Vector3(HALF, y + 0.02, z + 0.04), PAVING.lightened(0.12))


## Les gradins de pierre d'un canal, tout le long de l'eau : on en ressort partout.
static func quays(mb: MeshBuilder, canal: Dictionary, look: Dictionary) -> void:
	const CELL := 4.0
	var half: float = floorf(float(canal.half) / CELL) * CELL # le dernier rang creusé
	var deep: float = canal.deep
	var count := ceili(deep / QUAY_STEP)
	var middle := Transform3D(Basis.IDENTITY, canal.pos)
	# Chaque marche fait le tour du bassin : deux longueurs, deux bouts.
	for k in count:
		var y := -k * deep / count + 0.02
		var wide := CELL * 1.5 - k * CELL / count       # demi-largeur en haut de la marche
		var long := half + CELL - k * CELL / count
		var tread := CELL / count
		var color: Color = (look.stone as Color).lightened(0.12) if k == 0 else (look.stone as Color).darkened(0.03 * k)
		var over := 0.5 if k == 0 else 0.0              # la margelle mord sur le quai
		for s: float in [-1.0, 1.0]:
			mb.box(middle, Vector3(minf(s * (wide + over), s * (wide - tread)), y - 0.6, -long - over),
					Vector3(maxf(s * (wide + over), s * (wide - tread)), y, long + over), color)
			mb.box(middle, Vector3(-wide, y - 0.6, minf(s * (long + over), s * (long - tread))),
					Vector3(wide, y, maxf(s * (long + over), s * (long - tread))), color)


# --- Citadelle ------------------------------------------------------------------

const ROUND := 12            ## pans d'une tour ronde
const CROWN := {"high": 1.3, "out": 0.4} ## couronnement d'une tour, sous sa flèche
const FLAME := Color(1.0, 0.55, 0.16)
const CRYSTAL := Color(1.0, 0.16, 0.24)


## Tour ronde de pierre : pied évasé, ceinture, couronnement en encorbellement, meurtrières et
## haute flèche.
static func round_tower(mb: MeshBuilder, xf: Transform3D, at: Vector3, r: float, top: float, roof: float,
		depth: float, look: Dictionary) -> void:
	var out: float = CROWN.out
	var high: float = CROWN.high
	mb.cone(xf, at - Vector3(0, depth, 0), r, r, depth + top, ROUND, look.stone)
	mb.cone(xf, at - Vector3(0, depth, 0), r + 0.3, r + 0.3, depth + 0.9, ROUND, look.dark)
	mb.cone(xf, at + Vector3(0, 0.9, 0), r + 0.3, r, 0.6, ROUND, look.dark)
	mb.cone(xf, at + Vector3(0, top * 0.55, 0), r + 0.12, r + 0.12, 0.4, ROUND, look.dark)
	mb.cone(xf, at + Vector3(0, top - high - 0.8, 0), r, r + out, 0.8, ROUND, look.dark)
	mb.cone(xf, at + Vector3(0, top - high, 0), r + out, r + out, high, ROUND, look.stone)
	spire(mb, xf, at + Vector3(0, top, 0), r + out + 0.7, roof, ROUND, look.roof)
	flag(mb, xf, at + Vector3(0, top + roof - 0.4, 0), 2.6, look.banner)
	for k in 4:
		var face := xf * Transform3D(Basis(Vector3.UP, (k + 0.5) * PI * 0.5), at)
		for part: float in [0.28, 0.68]:
			CastleDress.slit(mb, face, 0.0, top * part, r * cos(PI / ROUND) + 0.02, look.dark)


## Le donjon : corps de logis à fenêtres rougeoyantes, tourelles en échauguette, haute tour.
static func donjon(mb: MeshBuilder, glow: MeshBuilder, xf: Transform3D, s: Vector3, depth: float,
		look: Dictionary, spec: Dictionary) -> void:
	var hx := s.x * 0.5
	var hz := s.z * 0.5
	mb.box(xf, Vector3(-hx, -depth, -hz), Vector3(hx, s.y, hz), look.stone)
	mb.box(xf, Vector3(-hx - 0.2, -depth, -hz - 0.2), Vector3(hx + 0.2, 1.2, hz + 0.2), look.dark)
	for y: float in [s.y * 0.5, s.y - 0.9]:
		mb.box(xf, Vector3(-hx - 0.25, y, -hz - 0.25), Vector3(hx + 0.25, y + 0.5, hz + 0.25), look.dark)
	mb.gable(xf, hx, hz, s.y, 5.5, look.roof, look.stone, 0.5)
	var spire_of: Dictionary = spec.donjon.spire
	round_tower(mb, xf, Vector3.ZERO, spire_of.radius, spire_of.top, spire_of.roof, 0.0, look)
	for turn: float in [0.0, PI]:
		var face := xf * Transform3D(Basis(Vector3.UP, turn), Vector3.ZERO)
		CastleDress.buttresses(mb, face, hx, hz, s.y, depth, look.dark)
		for x: float in [-7.0, -3.4, 3.4, 7.0]:
			for y: float in [s.y * 0.55, s.y * 0.77]:
				_window(mb, glow, face, Vector3(x, y, hz), 0.6, 2.4, look, spec.window)
		for x: float in [-1.6, 1.6]:
			_window(mb, glow, face, Vector3(x, s.y * 0.66, hz), 0.6, 3.4, look, spec.window)
		_window(mb, glow, face, Vector3(0, spire_of.top - 6.0, float(spire_of.radius) * cos(PI / ROUND)), 0.5, 2.4,
				look, spec.window)
	for x: float in [-hx, hx]:
		for z: float in [-hz, hz]: # échauguettes, portées par les angles
			var at := Vector3(x, s.y * 0.6, z)
			var high := s.y * (0.62 if x * z > 0.0 else 0.5)
			mb.cone(xf, at - Vector3(0, 2.6, 0), 0.2, 1.7, 2.6, 8, look.dark)
			mb.cone(xf, at, 1.7, 1.7, high, 8, look.stone)
			spire(mb, xf, at + Vector3(0, high, 0), 2.4, 7.5, 8, look.roof)


## Fenêtre haute et pointue, éclairée de l'intérieur ; « at » : milieu de son appui.
static func _window(mb: MeshBuilder, glow: MeshBuilder, xf: Transform3D, at: Vector3, half: float, high: float,
		look: Dictionary, light: Color) -> void:
	var z := at.z + 0.05
	glow.quad(xf * Vector3(at.x - half, at.y, z), xf * Vector3(at.x + half, at.y, z),
			xf * Vector3(at.x + half, at.y + high, z), xf * Vector3(at.x - half, at.y + high, z), light)
	glow.tri(xf * Vector3(at.x - half, at.y + high, z), xf * Vector3(at.x + half, at.y + high, z),
			xf * Vector3(at.x, at.y + high + half * 1.5, z), light)
	mb.box(xf, Vector3(at.x - half - 0.25, at.y - 0.3, at.z - 0.05), Vector3(at.x + half + 0.25, at.y, at.z + 0.3), look.dark)
	mb.box(xf, Vector3(at.x - 0.05, at.y, at.z), Vector3(at.x + 0.05, at.y + high + half, at.z + 0.12), look.dark)
	for side: float in [-1.0, 1.0]:
		var x := at.x + side * (half + 0.12)
		mb.box(xf, Vector3(x - 0.12, at.y, at.z - 0.05), Vector3(x + 0.12, at.y + high + 0.2, at.z + 0.2), look.dark)


## Grand brasero de pierre : pied, vasque et flammes.
static func brazier(mb: MeshBuilder, glow: MeshBuilder, xf: Transform3D, s: Vector3, look: Dictionary) -> void:
	var r := s.x * 0.5
	mb.cone(xf, Vector3(0, -0.6, 0), r, r * 0.8, 0.9, 8, look.dark)
	mb.cone(xf, Vector3(0, 0.3, 0), r * 0.42, r * 0.42, s.y - 0.8, 8, look.stone)
	mb.cone(xf, Vector3(0, s.y - 0.55, 0), r * 0.45, r * 1.15, 0.55, 8, look.dark)
	glow.cone(xf, Vector3(0, s.y - 0.02, 0), r * 0.85, 0.0, 1.5, 6, FLAME)
	for k in 3:
		var way := Vector2.from_angle(k * TAU / 3.0) * r * 0.45
		glow.cone(xf, Vector3(way.x, s.y - 0.02, way.y), r * 0.4, 0.0, 0.9, 5, FLAME.lightened(0.25))


## Cristaux rouges jaillis des dalles, sur un socle de roche.
static func crystal(mb: MeshBuilder, glow: MeshBuilder, xf: Transform3D, s: Vector3, tint: float, look: Dictionary) -> void:
	var r := s.x * 0.5
	mb.cone(xf, Vector3(0, -0.5, 0), r, r * 0.7, 1.0, 7, look.dark, tint * TAU)
	for k in 5:
		var lean := 0.0 if k == 0 else 0.42
		var turn := tint * TAU + k * TAU / 4.0
		var way := Vector3(cos(turn), 0, sin(turn))
		var at := xf * Transform3D(Basis(way.cross(Vector3.UP).normalized(), -lean), way * (0.0 if k == 0 else r * 0.35))
		var high: float = s.y * (0.95 if k == 0 else 0.45 + 0.08 * k)
		var wide := 0.62 if k == 0 else 0.4
		var color := CRYSTAL.darkened(0.12 * (k % 3))
		glow.cone(at, Vector3(0, 0.2, 0), wide * 0.7, wide, high * 0.62, 6, color)
		glow.cone(at, Vector3(0, 0.2 + high * 0.62, 0), wide, 0.0, high * 0.38, 6, color.lightened(0.15))
