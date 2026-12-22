extends RefCounted
## Description complète d'une île, sans aucun nœud de scène.
## Le serveur, les bots et les tests lisent ces données ; l'affichage en est dérivé.

const N := 513            ## points par côté de la grille
const CELL := 4.0         ## mètres entre deux points
const HALF := (N - 1) * CELL * 0.5
const CASTLE_HALF := 55.0 ## demi-côté de l'enceinte du château
const MAX_WALK_SLOPE := 0.9 ## pente (tangente) franchissable à pied, environ 42 degrés
const MAX_WADE := 1.4     ## profondeur d'eau où l'on marche encore
const FAR := 1000.0

var seed_value := 0
var heights := PackedFloat32Array()
var inland := PackedFloat32Array()     ## 0 au rivage, 1 au centre, négatif en mer
var river_dist := PackedFloat32Array() ## distance au bord du lit de rivière
var road_dist := PackedFloat32Array()
var blocked := PackedByteArray()       ## 1 si un bâtiment occupe la case
var castle_y := 0.0
var rivers: Array[Dictionary] = []     ## {points: PackedVector3Array (y = surface), width}
var roads: Array[PackedVector2Array] = []
var villages: Array[Dictionary] = []   ## {pos: Vector2, y, tier: 1..3, radius}
var buildings: Array[Dictionary] = []  ## {kind, pos: Vector3, rot, size: Vector3, tint}
var bridges: Array[Dictionary] = []    ## {pos: Vector3, rot, length}
var trees: Array[Dictionary] = []      ## {kind, pos: Vector3, rot, scale}
var spawns := PackedVector3Array()


func index_at(x: float, z: float) -> int:
	var ix := clampi(roundi((x + HALF) / CELL), 0, N - 1)
	var iz := clampi(roundi((z + HALF) / CELL), 0, N - 1)
	return iz * N + ix


func cell_pos(i: int) -> Vector2:
	@warning_ignore("integer_division")
	return Vector2((i % N) * CELL - HALF, (i / N) * CELL - HALF)


func height_at(x: float, z: float) -> float:
	var fx := clampf((x + HALF) / CELL, 0.0, N - 1.001)
	var fz := clampf((z + HALF) / CELL, 0.0, N - 1.001)
	var i := int(fz) * N + int(fx)
	var tx := fx - int(fx)
	var tz := fz - int(fz)
	return lerpf(lerpf(heights[i], heights[i + 1], tx),
			lerpf(heights[i + N], heights[i + N + 1], tx), tz)


func slope_at(x: float, z: float) -> float:
	var dx := height_at(x + CELL, z) - height_at(x - CELL, z)
	var dz := height_at(x, z + CELL) - height_at(x, z - CELL)
	return Vector2(dx, dz).length() / (2.0 * CELL)


## Points devant les quatre portes du château, à l'extérieur.
func gate_fronts() -> PackedVector2Array:
	var d := CASTLE_HALF + 10.0
	return PackedVector2Array([Vector2(0, d), Vector2(d, 0), Vector2(0, -d), Vector2(-d, 0)])


func zone_name(x: float, z: float) -> String:
	var e := inland[index_at(x, z)]
	if maxf(absf(x), absf(z)) < CASTLE_HALF + 25.0:
		return "Château"
	if e < 0.0:
		return "Mer"
	if e < 0.08:
		return "Plage"
	if e < 0.27:
		return "Côte"
	if e < 0.55:
		return "Arrière-pays"
	return "Hautes terres"


## Remplit, pour chaque case, la case suivante sur le chemin à pied vers le château.
## -1 : inaccessible. Une porte pointe vers elle-même.
func walk_field() -> PackedInt32Array:
	var next := PackedInt32Array()
	next.resize(N * N)
	next.fill(-1)
	var queue := PackedInt32Array()
	for g in gate_fronts():
		var start := index_at(g.x, g.y)
		next[start] = start
		queue.append(start)
	var offsets := [1, -1, N, -N, N + 1, N - 1, -N + 1, -N - 1]
	var head := 0
	while head < queue.size():
		var c := queue[head]
		head += 1
		var hc := heights[c]
		var cx := c % N
		if cx == 0 or cx == N - 1 or c < N or c >= N * (N - 1):
			continue
		for k in 8:
			var o: int = offsets[k]
			var n := c + o
			if next[n] != -1 or blocked[n] == 1:
				continue
			var hn := heights[n]
			if hn < -MAX_WADE:
				continue
			var run := CELL if k < 4 else CELL * 1.41421
			if absf(hn - hc) > MAX_WALK_SLOPE * run:
				continue
			if k >= 4:
				# Pas de passage en diagonale entre deux coins de mur.
				var dx := 1 if (o == N + 1 or o == -N + 1) else -1
				if blocked[c + dx] == 1 or blocked[c + o - dx] == 1:
					continue
			next[n] = c
			queue.append(n)
	return next
