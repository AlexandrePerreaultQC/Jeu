extends RefCounted
## Description complète d'une île, sans aucun nœud de scène.
## Le serveur, les bots et les tests lisent ces données ; l'affichage en est dérivé.

const Language := preload("res://src/text/language.gd")
const MatchSettings := preload("res://src/game/match_settings.gd")
const TownCatalog := preload("res://src/world/town_catalog.gd")
const PeakGround := preload("res://src/world/peak_ground.gd")

const N := 513            ## points par côté de la grille
const CELL := 4.0         ## mètres entre deux points
const HALF := (N - 1) * CELL * 0.5
const CASTLE_HALF := 55.0 ## demi-côté de l'enceinte du château
const TURRET_RADIUS := 4.0 ## tourelles rondes aux quatre coins du donjon
const TURRET_RISE := 9.0   ## leur mur dépasse le donjon d'autant
const MAX_WALK_SLOPE := 0.9 ## pente (tangente) franchissable à pied, environ 42 degrés
const MAX_FACE_SLOPE := 1.05 ## plus forte pente d'un triangle longé ou traversé (le personnage cale à 48 degrés)
const WATER_SHORE := 3.0     ## la rivière mouille jusqu'à tant de mètres de son lit (là où le sol est plus bas qu'elle)
const MAX_WADE := 1.4     ## profondeur d'eau où l'on marche encore
const FAR := 1000.0
## Les huit pas d'une case à sa voisine (les quatre droits d'abord), et leur bit dans les pas coupés.
const STEPS := [1, -1, N, -N, N + 1, N - 1, -N + 1, -N - 1]
const STEP_BITS := [1, 1, 2, 2, 4, 8, 8, 4]
## Rayons de collision à l'échelle 1, et largeur d'un demi-pont (garde-corps).
const TRUNK_RADIUS := 0.38
const ROCK_RADIUS := 1.25
## Ce qui est planté dans « trees » : [rayon de collision, hauteur du cylindre] à l'échelle 1.
const TRUNKS := {"oak": [TRUNK_RADIUS, 4.0], "pine": [TRUNK_RADIUS, 4.0], "palm": [TRUNK_RADIUS, 4.0],
		"rock": [ROCK_RADIUS, 2.0], "giant": [1.55, 10.0], "snag": [0.26, 4.0], "maple": [TRUNK_RADIUS, 4.0],
		"birch": [0.24, 4.0], "apple": [0.34, 3.0], "standing_stone": [0.7, 3.6], "crystal": [0.9, 2.4],
		"haystack": [1.3, 2.0]}
const BRIDGE_HALF_WIDTH := 3.0
const WELL_OFFSET := Vector2(5.5, 5.5) ## du centre d'un village à son puits
const BUSH_RADIUS := 1.6   ## feuillage à l'échelle 1
const GRASS_RADIUS := 2.0  ## touffe de hautes herbes à l'échelle 1
## Comment pose le décor planté, à l'échelle 1 : [rayon de son assise (m), de combien son
## pied peut rester au-dessus du point le plus bas de cette assise sans rien montrer].
const FOOTING := {"oak": [0.45, 0.0], "pine": [0.4, 0.0], "palm": [0.4, 0.0], "rock": [1.1, 0.1],
		"bush": [1.0, 0.0], "grass": [1.0, 0.0], "giant": [2.4, 0.0], "snag": [0.3, 0.0], "maple": [0.45, 0.0],
		"birch": [0.3, 0.0], "apple": [0.4, 0.0], "standing_stone": [0.6, 0.0], "crystal": [0.8, 0.0],
		"haystack": [1.2, 0.0]}
const CROP_RADIUS := 1.35  ## touffe de culture à l'échelle 1 ; elles se recouvrent
const BODY_CLEARANCE := 0.85 ## rayon du personnage (0,35) plus l'écart qu'il prend en suivant le chemin
const SLOPE_DRIFT := 0.6     ## écart de plus autour d'un tronc, par unité de pente : on y glisse contre lui

var seed_value := 0
var settings := MatchSettings.defaults() ## réglages de la partie (match_settings.gd)
var heights := PackedFloat32Array()
var inland := PackedFloat32Array()     ## 0 au rivage, 1 au centre, négatif en mer
var river_dist := PackedFloat32Array() ## distance au bord du lit de rivière
var road_dist := PackedFloat32Array()
var blocked := PackedByteArray()       ## 1 : case pleine ; 2 : bâtiment où l'on entre (détail dans homes.gd)
var castle_y := 0.0
var water := PackedFloat32Array() ## surface de l'eau par case (0 : la mer), voir flood()
var rivers: Array[Dictionary] = []     ## {points: PackedVector3Array (y = surface), width}
var roads: Array[PackedVector2Array] = []
var villages: Array[Dictionary] = []   ## {pos: Vector2, y, tier: 1..3, radius}
var buildings: Array[Dictionary] = []  ## {kind, pos: Vector3, rot, size: Vector3, tint}, et village (indice) pour une maison
var places: Array[Dictionary] = []  ## lieux isolés {kind, pos: Vector2, rot, building (indice du bâtiment principal)}
var lairs: Array[Dictionary] = []    ## repaires des mini-boss {kind, spec (LAIRS), boss (clé de KINDS), pos: Vector2, y, radius, clear, rot} (lair_plan.gd)
var caves: Array[Dictionary] = []    ## grottes, comme les repaires, avec tier : niveau du secteur (cave_plan.gd)
var mountains: Array[Dictionary] = [] ## repaires et grottes creusés dans une montagne (massif.gd)
var stables: Array[Dictionary] = [] ## écuries (stable_plan.gd) : {pos, rot, building}
var rock_cells := {}                 ## case -> la montagne qui en peint le sol
var caps := {}                       ## case creusée -> altitude de la montagne au-dessus (carte, versants)
var dragon := {}                     ## la montagne du Dragon de brume (dragon_plan.gd), {} sans elle
var peak: PeakGround = null          ## son sol exact, là où la grille de 4 m est trop grossière
var peak_box := Rect2()              ## où l'on y regarde
var sunk := {}                       ## case -> de combien le terrain dessiné y passe sous le sol (m) : marches, dalles
var bridges: Array[Dictionary] = []    ## {pos: Vector3, rot, length}
var trees: Array[Dictionary] = []      ## {kind, pos: Vector3, rot, scale}
var groves: Array[Dictionary] = []     ## bosquets {kind, pos: Vector2, radius, y, water (marais)} (countryside.gd)
var shores: Array[Vector3] = []        ## (x, z, rayon) : bâti comme au rivage, plus loin de la plage (countryside.gd)
var details: Array[Dictionary] = []    ## décor sans collision : clôtures {kind, points}, planches {kind, pos, rot}
var bushes: Array[Dictionary] = []     ## {pos: Vector3, rot, scale} ; on s'y cache, sans collision
var grass: Array[Dictionary] = []      ## hautes herbes {pos, rot, scale} ; on s'y cache accroupi
var crops: Array[Dictionary] = []      ## cultures des champs {kind, field (son champ dans buildings), pos, rot, scale} ; on s'y cache debout (crop_plan.gd)
var spawns := PackedVector3Array()
var churches: Array[Dictionary] = [] ## {pos, y, rot, altar: Vector2 (parvis), village} (church_plan.gd)


## Le puits d'un village, avec sa cloche.
static func well_of(village: Dictionary) -> Vector2:
	return village.get("well", (village.pos as Vector2) + WELL_OFFSET)


func index_at(x: float, z: float) -> int:
	var ix := clampi(roundi((x + HALF) / CELL), 0, N - 1)
	var iz := clampi(roundi((z + HALF) / CELL), 0, N - 1)
	return iz * N + ix


func cell_pos(i: int) -> Vector2:
	@warning_ignore("integer_division")
	return Vector2((i % N) * CELL - HALF, (i / N) * CELL - HALF)


func height_at(x: float, z: float) -> float:
	if peak_box.has_point(Vector2(x, z)):
		var fine := peak.height_at(x, z)
		if fine > PeakGround.NONE:
			return fine
	var fx := clampf((x + HALF) / CELL, 0.0, N - 1.001)
	var fz := clampf((z + HALF) / CELL, 0.0, N - 1.001)
	var i := int(fz) * N + int(fx)
	var tx := fx - int(fx)
	var tz := fz - int(fz)
	return lerpf(lerpf(heights[i], heights[i + 1], tx),
			lerpf(heights[i + N], heights[i + N + 1], tx), tz)


## Note la surface de l'eau de chaque case : la mer, les rivières et les mares des marais.
func flood() -> void:
	water.resize(N * N)
	water.fill(0.0)
	for river in rivers:
		var points: PackedVector3Array = river.points
		var reach: float = float(river.width) * 0.5 + WATER_SHORE
		for k in points.size() - 1:
			var a := Vector2(points[k].x, points[k].z)
			var b := Vector2(points[k + 1].x, points[k + 1].z)
			var low := a.min(b) - Vector2.ONE * reach
			var high := a.max(b) + Vector2.ONE * reach
			for iz in range(maxi(ceili((low.y + HALF) / CELL), 0), mini(floori((high.y + HALF) / CELL), N - 1) + 1):
				for ix in range(maxi(ceili((low.x + HALF) / CELL), 0), mini(floori((high.x + HALF) / CELL), N - 1) + 1):
					var i := iz * N + ix
					var p := cell_pos(i)
					var near := Geometry2D.get_closest_point_to_segment(p, a, b)
					if p.distance_to(near) <= reach:
						var share := a.distance_to(near) / maxf(a.distance_to(b), 0.001)
						water[i] = maxf(water[i], lerpf(points[k].y, points[k + 1].y, share))
	for grove in groves:
		if not grove.has("water"):
			continue
		var around := int(ceili(float(grove.radius) / CELL))
		var centre := index_at(grove.pos.x, grove.pos.y)
		for dz in range(-around, around + 1):
			for dx in range(-around, around + 1):
				var i := clampi(centre + dz * N + dx, 0, N * N - 1)
				if cell_pos(i).distance_to(grove.pos) <= float(grove.radius):
					water[i] = maxf(water[i], float(grove.water))


## Mètres d'eau au-dessus de pieds posés en « pos » (0 au sec, sur un pont ou en l'air).
func water_depth(pos: Vector3) -> float:
	var surface: float = water[index_at(pos.x, pos.z)] if not water.is_empty() else 0.0
	return maxf(surface - pos.y, 0.0)


## Hauteur du relief tel que la physique le voit (HeightMapShape3D : deux triangles par case).
## Sur une case tordue, height_at, lissée, peut passer plusieurs mètres dessous.
func surface_at(x: float, z: float) -> float:
	if peak_box.has_point(Vector2(x, z)):
		var fine := peak.surface_at(x, z)
		if fine > PeakGround.NONE:
			return fine
	var fx := clampf((x + HALF) / CELL, 0.0, N - 1.001)
	var fz := clampf((z + HALF) / CELL, 0.0, N - 1.001)
	var i := int(fz) * N + int(fx)
	var tx := fx - int(fx)
	var tz := fz - int(fz)
	if tx + tz <= 1.0:
		return heights[i] + (heights[i + 1] - heights[i]) * tx + (heights[i + N] - heights[i]) * tz
	return heights[i + N + 1] + (heights[i + N] - heights[i + N + 1]) * (1.0 - tx) \
			+ (heights[i + 1] - heights[i + N + 1]) * (1.0 - tz)


## Le relief à dessiner : celui où l'on marche, plus bas sous les marches et les dalles d'un modèle.
func drawn_heights() -> PackedFloat32Array:
	if sunk.is_empty():
		return heights
	var out := heights.duplicate()
	for i: int in sunk:
		out[i] -= sunk[i]
	return out


## Le relief qui arrête, percé (NAN) là où le sol exact le remplace.
func solid_heights() -> PackedFloat32Array:
	var out := heights.duplicate()
	if peak != null:
		for iz in range(ceili((peak_box.position.y + HALF) / CELL), floori((peak_box.end.y + HALF) / CELL) + 1):
			for ix in range(ceili((peak_box.position.x + HALF) / CELL), floori((peak_box.end.x + HALF) / CELL) + 1):
				if peak.within(ix * CELL - HALF, iz * CELL - HALF):
					out[iz * N + ix] = NAN
	return out


## Le sol le plus bas sous une assise ronde : ce qui est posé là ne laisse aucun vide dessous.
func low_ground(x: float, z: float, radius: float) -> float:
	var low := height_at(x, z)
	for k in 16:
		var a := k * TAU / 16.0
		low = minf(low, height_at(x + cos(a) * radius, z + sin(a) * radius))
	return low


func slope_at(x: float, z: float) -> float:
	var dx := height_at(x + CELL, z) - height_at(x - CELL, z)
	var dz := height_at(x, z + CELL) - height_at(x, z - CELL)
	return Vector2(dx, dz).length() / (2.0 * CELL)


## Tourelles du donjon : {pos: Vector2 (centre), top: altitude du haut du mur}.
func keep_turrets() -> Array[Dictionary]:
	var found: Array[Dictionary] = []
	for b in buildings:
		if b.kind != "castle_keep":
			continue
		for x: float in [-0.5, 0.5]:
			for z: float in [-0.5, 0.5]:
				var at: Vector3 = Transform3D(Basis(Vector3.UP, b.rot), b.pos) \
						* Vector3(x * b.size.x, 0.0, z * b.size.z)
				found.append({"pos": Vector2(at.x, at.z), "top": b.pos.y + b.size.y + TURRET_RISE,
						"radius": TURRET_RADIUS})
	return found


## Toutes les tours rondes du château : donjon, coins, et deux par porte. Mêmes clés.
func round_towers() -> Array[Dictionary]:
	var found := keep_turrets()
	var spec: Dictionary = TownCatalog.CITADEL.towers
	for b in buildings:
		var at := Vector2(b.pos.x, b.pos.z)
		if b.kind == "castle_tower":
			found.append({"pos": at, "top": b.pos.y + b.size.y, "radius": b.size.x * 0.5})
		elif b.kind == "castle_gate":
			for x: float in [-spec.gate.x, spec.gate.x]:
				found.append({"pos": at + Vector2(x, 0).rotated(-b.rot), "top": b.pos.y + float(spec.gate.top),
						"radius": spec.gate.radius})
	return found


## Points devant les quatre portes du château, à l'extérieur.
func gate_fronts() -> PackedVector2Array:
	var d := CASTLE_HALF + 10.0
	return PackedVector2Array([Vector2(0, d), Vector2(d, 0), Vector2(0, -d), Vector2(-d, 0)])


## Niveau de butin du secteur, comme les villages : 1 côte, 2 arrière-pays, 3 hautes terres.
func zone_tier(x: float, z: float) -> int:
	var e := inland[index_at(x, z)]
	return 1 if e < 0.27 else (2 if e < 0.55 else 3)


func zone_name(x: float, z: float) -> String:
	var e := inland[index_at(x, z)]
	if maxf(absf(x), absf(z)) < CASTLE_HALF + 25.0:
		return Language.t("Château")
	if e < 0.0:
		return Language.t("Mer")
	if e < 0.08:
		return Language.t("Plage")
	if e < 0.27:
		return Language.t("Côte")
	if e < 0.55:
		return Language.t("Arrière-pays")
	return Language.t("Hautes terres")


## Remplit, pour chaque case, la case suivante sur le chemin à pied vers le château.
## -1 : inaccessible. Une porte pointe vers elle-même. `ways` : walk_obstacles() déjà calculé.
## `until` : s'arrêter dès que toutes ces cases sont atteintes (le reste du champ est alors incomplet).
func walk_field(ways: Array = [], until: Array[int] = []) -> PackedInt32Array:
	var next := PackedInt32Array()
	next.resize(N * N)
	next.fill(-1)
	if ways.is_empty():
		ways = walk_obstacles()
	var queue := PackedInt32Array()
	for g in gate_fronts():
		var start := index_at(g.x, g.y)
		next[start] = start
		queue.append(start)
	# Les critères de _can_step, déroulés ici : la génération de l'île fait plusieurs de ces
	# parcours, et l'appel de fonction par voisine en doublait presque le temps.
	var steep: PackedByteArray = ways[0]
	var closed: PackedByteArray = ways[1]
	var flat := MAX_WALK_SLOPE * CELL
	var slant := MAX_WALK_SLOPE * (CELL * 1.41421)
	var waiting := until.size()
	var head := 0
	while head < queue.size():
		var c := queue[head]
		head += 1
		var cx := c % N
		if cx == 0 or cx == N - 1 or c < N or c >= N * (N - 1):
			continue
		var hc := heights[c]
		for k in 8:
			var o: int = STEPS[k]
			var n := c + o
			if next[n] != -1 or blocked[n] != 0:
				continue
			var hn := heights[n]
			if hn < -MAX_WADE or absf(hn - hc) > (flat if k < 4 else slant):
				continue
			if steep[n] & 1 or steep[n - 1] or steep[n - N] or steep[n - N - 1] & 2:
				continue
			var bit: int = STEP_BITS[k]
			if closed[mini(c, n) - (1 if bit == 8 else 0)] & bit:
				continue
			if k >= 4:
				var dx := 1 if (o == N + 1 or o == -N + 1) else -1
				if blocked[c + dx] != 0 or blocked[c + o - dx] != 0:
					continue
			next[n] = c
			queue.append(n)
			if waiting > 0 and n in until:
				waiting -= 1
				if waiting == 0:
					return next
	return next


## Longueur (m) du plus court chemin à pied depuis les cases `starts`, INF au-delà de `limit`.
## `ways` : walk_obstacles(), à donner quand on demande plusieurs chemins sur la même île.
func walk_distances(starts: PackedInt32Array, limit := INF, ways: Array = []) -> PackedFloat32Array:
	if ways.is_empty():
		ways = walk_obstacles()
	var dist := PackedFloat32Array()
	dist.resize(N * N)
	dist.fill(INF)
	for c in starts:
		dist[c] = 0.0
	# File par tranches de CELL mètres, le plus petit pas : une tranche entamée ne change plus.
	var buckets: Array[PackedInt32Array] = [starts.duplicate(), PackedInt32Array(), PackedInt32Array()]
	var slice := 0
	var done := PackedByteArray()
	done.resize(N * N)
	while not (buckets[0].is_empty() and buckets[1].is_empty() and buckets[2].is_empty()):
		var current := buckets[0]
		buckets = [buckets[1], buckets[2], PackedInt32Array()]
		for c in current:
			if done[c] == 1 or _on_edge(c):
				continue
			done[c] = 1
			for k in 8:
				var n: int = c + STEPS[k]
				var total := dist[c] + (CELL if k < 4 else CELL * 1.41421)
				if total < dist[n] and total <= limit and _can_step(c, k, ways):
					dist[n] = total
					buckets[clampi(int(total / CELL) - slice - 1, 0, 2)].append(n)
		slice += 1
	return dist


## Ce qui gêne la marche : [faces trop raides, pas coupés].
func walk_obstacles() -> Array:
	return [_steep_faces(), _closed_steps()]


func _on_edge(c: int) -> bool:
	var cx := c % N
	return cx == 0 or cx == N - 1 or c < N or c >= N * (N - 1)


## Peut-on passer de la case c à sa voisine dans la direction STEPS[k] ?
func _can_step(c: int, k: int, ways: Array) -> bool:
	var o: int = STEPS[k]
	var n := c + o
	if blocked[n] != 0:
		return false
	var hn := heights[n]
	if hn < -MAX_WADE:
		return false
	var run := CELL if k < 4 else CELL * 1.41421
	if absf(hn - heights[c]) > MAX_WALK_SLOPE * run:
		return false
	# Aucun des six triangles autour de la case d'arrivée ne doit être trop raide :
	# le personnage les frôle en coupant les virages.
	var steep: PackedByteArray = ways[0]
	if steep[n] & 1 or steep[n - 1] or steep[n - N] or steep[n - N - 1] & 2:
		return false
	var bit: int = STEP_BITS[k]
	var closed: PackedByteArray = ways[1]
	if closed[mini(c, n) - (1 if bit == 8 else 0)] & bit:
		return false
	if k >= 4:
		# Pas de passage en diagonale entre deux coins de mur.
		var dx := 1 if (o == N + 1 or o == -N + 1) else -1
		if blocked[c + dx] != 0 or blocked[c + o - dx] != 0:
			return false
	return true


## Par case (indice de son coin -x -z) : bit 1 si le triangle 00-10-01 est trop
## raide pour y marcher, bit 2 pour le triangle 10-01-11. Ce sont les faces de la
## collision et de l'affichage (diagonale 10-01).
func _steep_faces() -> PackedByteArray:
	var steep := PackedByteArray()
	steep.resize(N * N)
	var limit := pow(MAX_FACE_SLOPE * CELL, 2.0)
	for iz in N - 1:
		for i in range(iz * N, iz * N + N - 1):
			var h00 := heights[i]
			var h10 := heights[i + 1]
			var h01 := heights[i + N]
			var h11 := heights[i + N + 1]
			var bits := 0
			if (h10 - h00) * (h10 - h00) + (h01 - h00) * (h01 - h00) > limit:
				bits = 1
			if (h11 - h01) * (h11 - h01) + (h11 - h10) * (h11 - h10) > limit:
				bits |= 2
			steep[i] = bits
	return steep


## Rampe à un bout de pont (end = -1 ou 1) : x = longueur, y = dénivelé
## depuis le tablier jusqu'au sol.
func bridge_ramp(bridge: Dictionary, end: float) -> Vector2:
	var xf := Transform3D(Basis(Vector3.UP, bridge.rot), bridge.pos)
	var run := 3.0
	var rise := 0.0
	for attempt in 5:
		var p := xf * Vector3(end * (bridge.length * 0.5 + run), 0, 0)
		rise = height_at(p.x, p.z) - bridge.pos.y - 0.05
		if absf(rise) <= run * 0.5:
			break
		run += 2.0
	return Vector2(run, rise)


static func trunk_radius(kind: String) -> float:
	return TRUNKS[kind][0]


## À moins de cette distance (m) d'un tronc ou d'un rocher, aucun chemin ne passe.
func tree_gap(t: Dictionary) -> float:
	var radius: float = trunk_radius(t.kind) * snappedf(t.scale, 0.1)
	return radius + BODY_CLEARANCE + SLOPE_DRIFT * minf(slope_at(t.pos.x, t.pos.z), 1.0)


## Pas coupés par un tronc, un rocher ou un garde-corps de pont. Par case (indice
## de son coin -x -z) : bit 1 pour le pas vers +x, 2 vers +z, 4 pour la diagonale
## 00-11, 8 pour la diagonale 10-01.
func _closed_steps() -> PackedByteArray:
	var closed := PackedByteArray()
	closed.resize(N * N)
	for t in trees:
		var p := Vector2(t.pos.x, t.pos.z)
		closed = _close_near(closed, p, p, tree_gap(t))
	for cave in caves: # contre la paroi d'une galerie
		for c: Vector2i in cave.net.edges:
			var p: Vector2 = cave.pos + Vector2(c) * CELL
			closed = _close_near(closed, p, p, BODY_CLEARANCE)
	for b in bridges:
		var centre := Vector2(b.pos.x, b.pos.z)
		var along: Vector2 = Vector2.RIGHT.rotated(-b.rot) * (b.length * 0.5)
		var side: Vector2 = Vector2.DOWN.rotated(-b.rot) * (BRIDGE_HALF_WIDTH - 0.12)
		for s: float in [-1.0, 1.0]:
			closed = _close_near(closed, centre + side * s - along, centre + side * s + along, BODY_CLEARANCE)
		# Flancs des rampes, là où ils dépassent le sol de plus d'une petite marche.
		var out := along.normalized()
		for end: float in [-1.0, 1.0]:
			var ramp := bridge_ramp(b, end)
			for s: float in [-1.0, 1.0]:
				var edge := centre + out.orthogonal() * s * BRIDGE_HALF_WIDTH + along * end
				for k in ceili(ramp.x):
					var q := edge + out * end * (k + 0.5)
					var top: float = b.pos.y + ramp.y * (k + 0.5) / ramp.x
					if top - height_at(q.x, q.y) > 0.35:
						closed = _close_near(closed, q, q, BODY_CLEARANCE)
	return closed


## Ferme les pas qui passent à moins de `gap` du segment ab (un point si a = b).
func _close_near(closed: PackedByteArray, a: Vector2, b: Vector2, gap: float) -> PackedByteArray:
	var corner := Vector2.ONE * HALF
	var lo := (a.min(b) - Vector2.ONE * gap + corner) / CELL
	var hi := (a.max(b) + Vector2.ONE * gap + corner) / CELL
	const STARTS := [Vector2(0, 0), Vector2(0, 0), Vector2(0, 0), Vector2(1, 0)]
	const ENDS := [Vector2(1, 0), Vector2(0, 1), Vector2(1, 1), Vector2(0, 1)]
	for iz in range(maxi(floori(lo.y), 0), mini(floori(hi.y), N - 2) + 1):
		for ix in range(maxi(floori(lo.x), 0), mini(floori(hi.x), N - 2) + 1):
			var i := iz * N + ix
			var origin := Vector2(ix, iz) * CELL - corner
			for k in 4:
				var from: Vector2 = origin + STARTS[k] * CELL
				var to: Vector2 = origin + ENDS[k] * CELL
				var near: float
				if a == b:
					near = Geometry2D.get_closest_point_to_segment(a, from, to).distance_to(a)
				elif Geometry2D.segment_intersects_segment(a, b, from, to) != null:
					near = 0.0
				else:
					var pair := Geometry2D.get_closest_points_between_segments(a, b, from, to)
					near = pair[0].distance_to(pair[1])
				if near < gap:
					closed[i] |= 1 << k
	return closed
