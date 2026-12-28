extends RefCounted
## Range une maille très détaillée (les bêtes de tools/concepts/ia/betes, poil compris) : sommets
## arrondis pour peser peu dans le téléchargement, et formes de plus en plus simples pour le
## lointain. Appelé par graver.gd pour les familles de FINE.

const LEVELS := 4095.0          ## crans d'une position sur chaque côté de la boîte de la pièce : moins de 0,7 mm
const NORMAL := 1.0 / 32.0      ## arrondi d'une normale
const UV := 1.0 / 2048.0        ## et d'un point de l'image
## Morceau détaché d'au plus tant de triangles : une mèche, un clou. Au loin il disparaît, alors que
## le reste se simplifie.
const LOOSE := 14
## Formes lointaines. seen : distance (m) où la forme prend la place de la précédente (écran de
## SCREEN points, réglage ordinaire) ; keep : part des triangles du corps ; loose : part des mèches.
const FAR := [
	{"seen": 8.0, "keep": 0.55, "loose": 0.50},
	{"seen": 20.0, "keep": 0.24, "loose": 0.16},
	{"seen": 45.0, "keep": 0.08, "loose": 0.0},
]
const SCREEN := 1920.0
const VIEW := 2.73              ## largeur vue à 1 m par la caméra du jeu (m)
const ANGLES := Vector2(60.0, 25.0) ## réunion et coupure des normales, en degrés


## arrays : la maille indexée d'une pièce ; far : avec ses formes lointaines. Rend celle du jeu, sa
## surface nommée « material ».
static func build(arrays: Array, material: String, far := true) -> ArrayMesh:
	arrays = _ordered(_rounded(arrays))
	var mesh := ArrayMesh.new()
	mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays, [], _lods(arrays) if far else {},
			Mesh.ARRAY_FLAG_COMPRESS_ATTRIBUTES)
	mesh.surface_set_name(0, material)
	return mesh


static func _lods(arrays: Array) -> Dictionary:
	var index: PackedInt32Array = arrays[Mesh.ARRAY_INDEX]
	var parts := _parts(arrays)
	var lods := {}
	var simple := _simpler(arrays, parts.body)
	for far: Dictionary in FAR:
		var body: PackedInt32Array = parts.body
		for shape: PackedInt32Array in simple: # la plus proche de la part voulue
			if absf(shape.size() - parts.body.size() * float(far.keep)) < absf(body.size() - parts.body.size() * float(far.keep)):
				body = shape
		var out := body.duplicate()
		for k in parts.loose.size(): # réparties sur toute la bête, toujours les mêmes d'une forme à la suivante
			if fposmod(k * 0.6180339, 1.0) < float(far.loose):
				out.append_array(parts.loose[k])
		if out.size() > 0 and out.size() < index.size():
			lods[float(far.seen) * VIEW / SCREEN] = out
	return lods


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


## Sépare les triangles : ceux du corps, et chaque petit morceau détaché.
static func _parts(arrays: Array) -> Dictionary:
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
	var body := PackedInt32Array()
	var loose: Array[PackedInt32Array] = []
	for piece: PackedInt32Array in pieces.values():
		if piece.size() <= LOOSE * 3:
			loose.append(piece)
		else:
			body.append_array(piece)
	return {"body": body, "loose": loose}


static func _top(root: PackedInt32Array, i: int) -> int:
	while root[i] != i:
		root[i] = root[root[i]]
		i = root[i]
	return i


## Les formes de plus en plus simples du corps, avec les sommets de la maille.
static func _simpler(arrays: Array, body: PackedInt32Array) -> Array[PackedInt32Array]:
	var out: Array[PackedInt32Array] = []
	if body.is_empty():
		return out
	var solid := arrays.duplicate()
	solid[Mesh.ARRAY_INDEX] = body
	var work := ImporterMesh.new()
	work.add_surface(Mesh.PRIMITIVE_TRIANGLES, solid)
	work.generate_lods(ANGLES.x, ANGLES.y, [])
	var count: int = (arrays[Mesh.ARRAY_VERTEX] as PackedVector3Array).size()
	for k in work.get_surface_lod_count(0):
		var index := work.get_surface_lod_indices(0, k)
		for i in index:
			if i >= count: # sommet ajouté par Godot : cette forme ne peut pas se servir des nôtres
				return out
		out.append(index)
	return out
