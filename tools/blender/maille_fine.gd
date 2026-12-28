extends RefCounted
## Range une maille très détaillée (les bêtes de tools/concepts/ia/betes, poil compris) : sommets
## arrondis pour peser peu dans le téléchargement, et formes de plus en plus simples pour le
## lointain. Appelé par graver.gd pour les familles de FINE.

const LEVELS := 4095.0          ## crans d'une position sur chaque côté de la boîte de la pièce : moins de 0,7 mm
const NORMAL := 1.0 / 32.0      ## arrondi d'une normale
const UV := 1.0 / 2048.0        ## et d'un point de l'image
## Morceau détaché d'au plus tant de triangles : une mèche, une plume, un clou.
const LOOSE := 14
## Formes lointaines. seen : distance (m) où la forme prend la place de la précédente (écran de SCREEN
## points, réglage ordinaire) ; keep : part des triangles de chaque morceau.
## Mèches, et morceaux plus fins que « thin » (m) : loose, la part gardée telle quelle ; flat, jusqu'où
## les suivantes restent, en losange (_measured) ; les autres disparaissent. Le poil d'une bête peut
## disparaître, il couvre un corps de sa couleur ; une barbe, des cheveux, un collet de plumes font la
## silhouette d'une personne : ils restent. gone : ce qui est plus mince (m) et trop long pour un
## losange (les fils d'un filet) disparaît. cell : un morceau que Godot simplifie mal (trop de coutures)
## réunit ses points voisins, par cases de ce côté (m), plus petites qu'un point de l'écran à cette distance.
## sheet, s'il y est : la part gardée d'un tapis (SHEET), posé à un centimètre du dos ; ce qui se cache dessous
## ne se dessine plus : simplifiée, la peau le percerait.
const BEASTS := [
	{"seen": 8.0, "keep": 0.55, "sheet": 1.0, "loose": 0.50, "flat": 0.50, "thin": 0.0, "gone": 0.0, "cell": 0.0},
	{"seen": 20.0, "keep": 0.24, "sheet": 1.0, "loose": 0.16, "flat": 0.16, "thin": 0.0, "gone": 0.0, "cell": 0.018},
	{"seen": 45.0, "keep": 0.08, "sheet": 0.24, "loose": 0.0, "flat": 0.0, "thin": 0.0, "gone": 0.0, "cell": 0.045},
]
const PEOPLE := [
	{"seen": 8.0, "keep": 0.55, "loose": 0.50, "flat": 1.0, "thin": 0.0, "gone": 0.0, "cell": 0.0},
	{"seen": 20.0, "keep": 0.24, "loose": 0.0, "flat": 1.0, "thin": 0.025, "gone": 0.0, "cell": 0.018},
	{"seen": 45.0, "keep": 0.08, "loose": 0.0, "flat": 0.6, "thin": 0.06, "gone": 0.008, "cell": 0.045},
]
const SCREEN := 1920.0
const VIEW := 2.73              ## largeur vue à 1 m par la caméra du jeu (m)
const ANGLES := Vector2(60.0, 25.0) ## réunion et coupure des normales, en degrés
const CLUMSY := 1.5            ## forme de Godot trop lourde : au-delà de tant de fois la part voulue
const CLOSED := 0.3            ## faces qui s'annulent : sous cette part, un morceau est fermé, sinon c'est une lame
## Un tapis, une housse : un morceau plus grand que « area » (m²), ouvert ou plus mince en moyenne que
## « thick » (m). Il cache ce qui se trouve dessous à moins de « over », ou affleure de « out » (m).
const SHEET := {"area": 0.5, "thick": 0.05, "over": 0.05, "out": 0.004}
const CENTIMETRES := 100.0      ## Godot ne voit pas les triangles trop petits


## arrays : la maille indexée d'une pièce ; far : ses formes lointaines (BEASTS, PEOPLE ou aucune). Rend
## celle du jeu, sa surface nommée « material ».
static func build(arrays: Array, material: String, far: Array) -> ArrayMesh:
	arrays = _ordered(_rounded(arrays))
	var mesh := ArrayMesh.new()
	mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays, [], lods(arrays, far),
			Mesh.ARRAY_FLAG_COMPRESS_ATTRIBUTES)
	mesh.surface_set_name(0, material)
	return mesh


## Les formes lointaines d'une maille : taille à l'écran -> triangles. Chaque morceau est simplifié à
## part : sur la pièce entière, Godot ôterait pour y arriver des morceaux entiers (une tête, un chapeau).
static func lods(arrays: Array, shapes: Array) -> Dictionary:
	var index: PackedInt32Array = arrays[Mesh.ARRAY_INDEX]
	var at: PackedVector3Array = arrays[Mesh.ARRAY_VERTEX]
	var pieces: Array = _pieces(arrays).map(func(piece: PackedInt32Array) -> Dictionary: return _measured(at, piece)) if not shapes.is_empty() else []
	for piece: Dictionary in pieces:
		piece["simple"] = _simpler(arrays, piece.whole) if not piece.loose else []
	var patches := _patches(at.size(), index)
	var hidden := _hidden(arrays, pieces) if not shapes.is_empty() and shapes[0].has("sheet") else PackedByteArray()
	var out := {}
	for far: Dictionary in shapes:
		var kept := PackedInt32Array()
		var strand := 0
		for piece: Dictionary in pieces:
			if piece.loose or maxf(piece.wide, piece.bow) < float(far.thin):
				var rank := fposmod(strand * 0.6180339, 1.0) # réparties partout, toujours les mêmes d'une forme à la suivante
				strand += 1
				if rank < float(far.loose):
					kept.append_array(piece.whole)
				elif rank < float(far.flat):
					kept.append_array(piece.flat)
			elif piece.wide >= float(far.gone):
				var wish: float = piece.whole.size() * float(far.get("sheet", far.keep) if piece.sheet else far.keep)
				var shape := _nearest(piece.whole, piece.simple, wish)
				if shape.size() > wish * CLUMSY and float(far.cell) > 0.0:
					var clumped := _clumped(at, piece.whole, patches, far.cell)
					shape = clumped if clumped.size() < shape.size() else shape
				kept.append_array(_seen(shape, hidden))
		if kept.size() > 0 and kept.size() < index.size():
			out[float(far.seen) * VIEW / SCREEN] = kept
	return out


## De chaque sommet, 1 s'il est caché sous un tapis : en partant de lui vers le dehors, on en rencontre un
## aussitôt. Le tapis de selle se cache ainsi sous les quartiers de la selle, qui en sont un aussi. Vide : aucun.
static func _hidden(arrays: Array, pieces: Array) -> PackedByteArray:
	var at: PackedVector3Array = arrays[Mesh.ARRAY_VERTEX]
	var out_of: PackedVector3Array = arrays[Mesh.ARRAY_NORMAL]
	var out := PackedByteArray()
	for sheet: Dictionary in pieces:
		if not sheet.sheet:
			continue
		out.resize(at.size())
		var faces := PackedVector3Array()
		for i: int in sheet.whole:
			faces.append(at[i] * CENTIMETRES)
		var solid := TriangleMesh.new()
		solid.create_from_faces(faces)
		for piece: Dictionary in pieces:
			if is_same(piece, sheet):
				continue
			for i: int in piece.whole:
				if out[i] == 0 and not solid.intersect_segment((at[i] - out_of[i] * float(SHEET.out)) * CENTIMETRES,
						(at[i] + out_of[i] * float(SHEET.over)) * CENTIMETRES).is_empty():
					out[i] = 1
	return out


## Une forme sans ses triangles tout à fait cachés.
static func _seen(shape: PackedInt32Array, hidden: PackedByteArray) -> PackedInt32Array:
	if hidden.is_empty():
		return shape
	var out := PackedInt32Array()
	for t in range(0, shape.size(), 3):
		if hidden[shape[t]] + hidden[shape[t + 1]] + hidden[shape[t + 2]] < 3:
			out.append_array(shape.slice(t, t + 3))
	return out


## Du morceau ou de ses formes, la plus proche de ce nombre de points.
static func _nearest(piece: PackedInt32Array, shapes: Array, wish: float) -> PackedInt32Array:
	var best := piece
	for shape: PackedInt32Array in shapes:
		if absf(shape.size() - wish) < absf(best.size() - wish):
			best = shape
	return best


## De chaque sommet, le morceau de l'image où il se trouve (son premier sommet).
static func _patches(count: int, index: PackedInt32Array) -> PackedInt32Array:
	var root := PackedInt32Array(range(count))
	for t in range(0, index.size(), 3):
		var a := _top(root, index[t])
		root[_top(root, index[t + 1])] = a
		root[_top(root, index[t + 2])] = a
	for i in count:
		root[i] = _top(root, i)
	return root


## Un morceau dont les points d'une même case n'en font plus qu'un, sans jamais relier deux endroits de l'image.
static func _clumped(at: PackedVector3Array, piece: PackedInt32Array, patches: PackedInt32Array, cell: float) -> PackedInt32Array:
	var middle := {} # case -> somme de ses points, et combien
	for i in piece:
		var box := Vector3i((at[i] / cell).floor())
		var sum: Vector4 = middle.get(box, Vector4.ZERO)
		middle[box] = sum + Vector4(at[i].x, at[i].y, at[i].z, 1.0)
	var chief := {} # case et endroit de l'image -> le sommet le plus près de ce milieu
	for i in piece:
		var box := Vector3i((at[i] / cell).floor())
		var sum: Vector4 = middle[box]
		var center := Vector3(sum.x, sum.y, sum.z) / sum.w
		var key := Vector4i(box.x, box.y, box.z, patches[i])
		if not chief.has(key) or at[i].distance_squared_to(center) < at[chief[key]].distance_squared_to(center):
			chief[key] = i
	var out := PackedInt32Array()
	var seen := {}
	for t in range(0, piece.size(), 3):
		var corners: Array[int] = []
		for i in piece.slice(t, t + 3):
			var box := Vector3i((at[i] / cell).floor())
			corners.append(chief[Vector4i(box.x, box.y, box.z, patches[i])])
		if at[corners[0]] == at[corners[1]] or at[corners[1]] == at[corners[2]] or at[corners[0]] == at[corners[2]]:
			continue
		var first := corners.find(corners.min())
		var key := Vector3i(corners[first], corners[(first + 1) % 3], corners[(first + 2) % 3])
		if not seen.has(key):
			seen[key] = true
			out.append_array(PackedInt32Array([key.x, key.y, key.z]))
	return out


## Nombre de triangles de la maille, puis de chaque forme lointaine.
static func counts(mesh: ArrayMesh) -> Array[int]:
	var out: Array[int] = [mesh.surface_get_array_index_len(0) / 3]
	var small := mesh.surface_get_array_len(0) <= 65536
	for lod: Variant in (mesh.get("_surfaces") as Array)[0].get("lods", []):
		if lod is PackedByteArray:
			out.append((lod as PackedByteArray).size() / (6 if small else 12))
	return out


static func _rounded(arrays: Array) -> Array:
	var vertices: PackedVector3Array = arrays[Mesh.ARRAY_VERTEX]
	var normals: PackedVector3Array = arrays[Mesh.ARRAY_NORMAL]
	var uvs: PackedVector2Array = arrays[Mesh.ARRAY_TEX_UV]
	var box := AABB(vertices[0], Vector3.ZERO)
	for v in vertices:
		box = box.expand(v)
	var step := (box.size / LEVELS).maxf(0.000001)
	for i in vertices.size():
		vertices[i] = box.position + ((vertices[i] - box.position) / step).round() * step
		normals[i] = normals[i].snappedf(NORMAL).normalized()
		uvs[i] = uvs[i].snappedf(UV)
	var out := arrays.duplicate()
	out[Mesh.ARRAY_VERTEX] = vertices
	out[Mesh.ARRAY_NORMAL] = normals
	out[Mesh.ARRAY_TEX_UV] = uvs
	out[Mesh.ARRAY_TANGENT] = null
	return out


## Sommets devenus pareils réunis, faces écrasées ôtées, sommets rangés dans l'ordre où les
## triangles s'en servent : la carte graphique et la compression y gagnent toutes les deux.
static func _ordered(arrays: Array) -> Array:
	var st := SurfaceTool.new()
	st.create_from_arrays(arrays)
	st.deindex()
	st.index()
	st.optimize_indices_for_cache()
	var from := st.commit_to_arrays()
	var place := {}
	var order := PackedInt32Array()
	var index := PackedInt32Array()
	var old: PackedInt32Array = from[Mesh.ARRAY_INDEX]
	var at: PackedVector3Array = from[Mesh.ARRAY_VERTEX]
	for t in range(0, old.size(), 3):
		if at[old[t]] == at[old[t + 1]] or at[old[t + 1]] == at[old[t + 2]] or at[old[t]] == at[old[t + 2]]:
			continue
		for i in old.slice(t, t + 3):
			if not place.has(i):
				place[i] = order.size()
				order.append(i)
			index.append(place[i])
	var out := []
	out.resize(Mesh.ARRAY_MAX)
	for key: int in [Mesh.ARRAY_VERTEX, Mesh.ARRAY_NORMAL, Mesh.ARRAY_TEX_UV, Mesh.ARRAY_COLOR]:
		var values: Variant = from[key].duplicate()
		values.resize(order.size())
		for i in order.size():
			values[i] = from[key][order[i]]
		out[key] = values
	out[Mesh.ARRAY_INDEX] = index
	return out


## Les morceaux d'une maille, chacun ses triangles : ce qui se tient d'un seul tenant.
static func _pieces(arrays: Array) -> Array:
	var at: PackedVector3Array = arrays[Mesh.ARRAY_VERTEX]
	var index: PackedInt32Array = arrays[Mesh.ARRAY_INDEX]
	var same := {} # position -> premier sommet à cet endroit : une couture de l'image ne détache rien
	var root := PackedInt32Array()
	root.resize(at.size())
	for i in at.size():
		root[i] = same.get_or_add(at[i], i)
	for t in range(0, index.size(), 3):
		var a := _top(root, index[t])
		for i: int in [index[t + 1], index[t + 2]]:
			root[_top(root, i)] = a
	var pieces := {}
	for t in range(0, index.size(), 3):
		var top := _top(root, index[t])
		if not pieces.has(top):
			pieces[top] = PackedInt32Array()
		pieces[top].append_array(index.slice(t, t + 3))
	return pieces.values()


static func _top(root: PackedInt32Array, i: int) -> int:
	while root[i] != i:
		root[i] = root[root[i]]
		i = root[i]
	return i


## Les formes de plus en plus simples d'un morceau, avec les sommets de la maille.
static func _simpler(arrays: Array, piece: PackedInt32Array) -> Array[PackedInt32Array]:
	var place := {}
	var mine := PackedInt32Array() # les sommets de ce morceau
	var index := PackedInt32Array()
	for i in piece:
		if not place.has(i):
			place[i] = mine.size()
			mine.append(i)
		index.append(place[i])
	var alone := []
	alone.resize(Mesh.ARRAY_MAX)
	for key: int in [Mesh.ARRAY_VERTEX, Mesh.ARRAY_NORMAL, Mesh.ARRAY_TEX_UV, Mesh.ARRAY_COLOR]:
		var values: Variant = arrays[key].slice(0, 0)
		values.resize(mine.size())
		for k in mine.size():
			values[k] = arrays[key][mine[k]]
		alone[key] = values
	alone[Mesh.ARRAY_INDEX] = index
	var work := ImporterMesh.new()
	work.add_surface(Mesh.PRIMITIVE_TRIANGLES, alone)
	work.generate_lods(ANGLES.x, ANGLES.y, [])
	var out: Array[PackedInt32Array] = []
	for k in work.get_surface_lod_count(0):
		var shape := work.get_surface_lod_indices(0, k)
		for i in shape.size():
			if shape[i] >= mine.size(): # sommet ajouté par Godot : cette forme ne peut pas se servir des nôtres
				return out
			shape[i] = mine[shape[i]]
		out.append(shape)
	return out


static func _farthest(at: PackedVector3Array, piece: PackedInt32Array, from: int) -> int:
	var best := from
	for i in piece:
		if at[i].distance_squared_to(at[from]) > at[best].distance_squared_to(at[from]):
			best = i
	return best


## Un morceau et ses mesures. whole : ses triangles ; loose : c'est une mèche ; wide : sa largeur (m) ;
## bow : de combien il s'écarte de la droite qui joint ses bouts (m) ; flat : le même, réduit à un losange,
## ses deux bouts et ses deux flancs, vu des deux côtés s'il est fermé ; sheet : un tapis (SHEET).
static func _measured(at: PackedVector3Array, piece: PackedInt32Array) -> Dictionary:
	var a := _farthest(at, piece, piece[0])
	var b := _farthest(at, piece, a)
	var axis := (at[b] - at[a]).normalized()
	var c := a
	var side := Vector3.ZERO
	for i in piece:
		var off := (at[i] - at[a]).slide(axis)
		if off.length_squared() > side.length_squared():
			side = off
			c = i
	var d := a
	var least := -0.1 * side.length_squared()
	for i in piece:
		var off := (at[i] - at[a]).slide(axis).dot(side)
		if off < least:
			least = off
			d = i
	var facing := Vector3.ZERO
	var area := 0.0 # deux fois la sienne
	var room := 0.0 # six fois son volume
	for t in range(0, piece.size(), 3):
		var cross := (at[piece[t + 1]] - at[piece[t]]).cross(at[piece[t + 2]] - at[piece[t]])
		facing += cross
		area += cross.length()
		room += cross.dot(at[piece[t]] - at[a])
	var flat := PackedInt32Array([a, c, b] if d == a else [a, c, b, a, b, d])
	var back := flat.duplicate()
	back.reverse()
	if facing.length() < CLOSED * area:
		flat.append_array(back)
	elif facing.dot((at[c] - at[a]).cross(at[b] - at[a])) < 0.0:
		flat = back
	# L'épaisseur moyenne d'une feuille fermée est son volume sur la moitié de son aire.
	var sheet := area * 0.5 > float(SHEET.area) and (facing.length() >= CLOSED * area
			or absf(room) / 6.0 / (area * 0.25) < float(SHEET.thick))
	return {"whole": piece, "loose": piece.size() <= LOOSE * 3, "bow": side.length(), "sheet": sheet,
			"wide": area * 0.5 / maxf(PI * at[a].distance_to(at[b]), 0.0001), "flat": flat if flat.size() < piece.size() else piece}
