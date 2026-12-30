extends RefCounted
## Formes des hautes villes (town_catalog.gd) : murs, tourelles et escaliers des terrasses, quais des canaux. « look » : couleurs « walls » d'un
## style, avec leurs matières (look()). Affichage seul : les collisions sont dans island_view.gd.

const MeshBuilder := preload("res://src/world/mesh_builder.gd")
const Surface := preload("res://src/view/surface_settings.gd")
const Catalog := preload("res://src/world/town_catalog.gd")
const LairMesh := preload("res://src/world/lair_mesh.gd")

const WOOD := Color(0.29, 0.18, 0.10)
const PAVING := Color(0.60, 0.57, 0.52, Surface.STONE)
const DEEP := 4.0           ## la maçonnerie descend d'autant sous le sol
const BUTTRESS := {"every": 11.0, "half": 0.75, "foot": 0.5, "top": 0.2, "rise": 0.74} ## contreforts ; foot, top : saillie ; rise : part du mur
const QUAY_STEP := 0.24     ## hauteur des gradins d'un quai
## Couleurs d'une pierre sans style.
const PLAIN := {"stone": Color(0.52, 0.50, 0.49, Surface.STONE), "dark": Color(0.36, 0.34, 0.34),
		"roof": Color(0.30, 0.24, 0.30), "banner": Color(0.70, 0.13, 0.13)}


## Les couleurs « walls » d'un style, avec leur matière dans l'alpha.
static func look(walls: Dictionary) -> Dictionary:
	return {"stone": Color(walls.stone, Surface.STONE), "dark": Color(walls.dark, Surface.STONE),
			"roof": Color(walls.roof, Surface.TILES), "banner": walls.banner,
			"rock": Color(walls.get("rock", LairMesh.ROCK), Surface.RAW_ROCK)}


## Toit pointu à pans, avec son avant-toit et son dessous.
static func spire(mb: MeshBuilder, xf: Transform3D, at: Vector3, radius: float, rise: float, sides: int, roof: Color,
		turn := 0.0) -> void:
	mb.cone(xf, at - Vector3(0, 0.25, 0), radius * 0.94, radius, 0.25, sides, roof.darkened(0.35), turn)
	mb.cone(xf, at, radius, radius * 0.62, rise * 0.26, sides, roof, turn)
	mb.cone(xf, at + Vector3(0, rise * 0.26, 0), radius * 0.62, 0.0, rise * 0.74, sides, roof, turn)


## Mur de soutènement : plein sous le bord d'une terrasse, dallé dessus.
static func terrace_wall(mb: MeshBuilder, xf: Transform3D, s: Vector3, look: Dictionary) -> void:
	var h := s * 0.5
	mb.box(xf, Vector3(-h.x, -DEEP, -h.z), Vector3(h.x, s.y - 0.2, h.z), look.stone)
	mb.box(xf, Vector3(-h.x, s.y - 0.2, -h.z), Vector3(h.x, s.y + 0.02, h.z), PAVING.darkened(0.08))
	if s.x > BUTTRESS.every:
		buttresses(mb, xf, h.x, h.z, s.y, DEEP, look.dark)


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


## Des contreforts sur la face +z d'un mur : « z » est sa surface.
static func buttresses(mb: MeshBuilder, xf: Transform3D, half: float, z: float, wall: float, depth: float, color: Color) -> void:
	var count := maxi(int(half * 2.0 / float(BUTTRESS.every)), 1)
	var top: float = wall * BUTTRESS.rise
	for k in count + 1:
		var x := -half + 1.2 + k * (half * 2.0 - 2.4) / count
		mb.hexa(xf, _slab(x, BUTTRESS.half, -depth, z - 0.2, z + float(BUTTRESS.foot)),
				_slab(x, BUTTRESS.half, top, z - 0.2, z + float(BUTTRESS.top)), color)
		mb.hexa(xf, _slab(x, float(BUTTRESS.half) + 0.1, top, z - 0.2, z + float(BUTTRESS.top) + 0.12),
				_slab(x, float(BUTTRESS.half) + 0.1, top + 0.5, z - 0.2, z + 0.02), color.darkened(0.15))


static func _slab(x: float, half: float, y: float, z0: float, z1: float) -> Array:
	return [Vector3(x - half, y, z0), Vector3(x + half, y, z0), Vector3(x + half, y, z1), Vector3(x - half, y, z1)]
