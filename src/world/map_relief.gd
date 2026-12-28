extends RefCounted
## Sur la carte, une caverne n'est qu'une montagne : un sommet de roche et de neige couvre
## tout ce qu'elle a creusé. Seules ses portes se voient (ui/map_marks.gd). Rien ici ne
## touche au relief du jeu. Aucun nœud de scène.

const IslandData := preload("res://src/world/island_data.gd")

const N := IslandData.N

## summit : altitude (m) des sommets dessinés ; spread : le pied déborde d'autant de cases,
## pour la carrure d'une vraie montagne ; fade : largeur (cases) du flanc ; ridge : part des
## crêtes ; period : écart (m) entre deux crêtes.
const PEAK := {"summit": 118.0, "spread": 7, "fade": 16, "ridge": 0.3, "period": 110.0}


## Les altitudes à dessiner et les cases des cavernes. heights : celles de la carte, relevées
## sur place.
static func raise(d: IslandData, heights: PackedFloat32Array) -> Dictionary:
	var mass := d.rock_cells.duplicate()
	var edge: Array = mass.keys()
	for ring in int(PEAK.spread):
		var grown: Array[int] = []
		for i: int in edge:
			for n: int in [i - 1, i + 1, i - N, i + N]:
				# Jamais sur la mer ni la plage.
				if n >= 0 and n < N * N and not mass.has(n) and d.heights[n] > 2.5:
					mass[n] = true
					grown.append(n)
		edge = grown
	# La distance au bord de la montagne, en cases, de proche en proche.
	var depth := {}
	var front: Array[int] = []
	for i: int in mass:
		for n: int in [i - 1, i + 1, i - N, i + N]:
			if not mass.has(n):
				depth[i] = 1
				front.append(i)
				break
	while not front.is_empty():
		var next: Array[int] = []
		for i in front:
			for n: int in [i - 1, i + 1, i - N, i + N]:
				if mass.has(n) and not depth.has(n):
					depth[n] = int(depth[i]) + 1
					next.append(n)
		front = next
	var noise := FastNoiseLite.new()
	noise.seed = d.seed_value & 0x7fffffff
	noise.noise_type = FastNoiseLite.TYPE_SIMPLEX_SMOOTH
	noise.frequency = 1.0 / float(PEAK.period)
	noise.fractal_type = FastNoiseLite.FRACTAL_RIDGED
	noise.fractal_octaves = 2
	for i: int in depth:
		var lift := smoothstep(0.0, float(PEAK.fade), float(depth[i]))
		var ridge := 1.0 + float(PEAK.ridge) * clampf(noise.get_noise_2dv(d.cell_pos(i)), -1.0, 1.0)
		heights[i] = lerpf(heights[i], float(PEAK.summit) * ridge, lift)
	return depth
