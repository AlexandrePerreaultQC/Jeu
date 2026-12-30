extends RefCounted
## Une maille tassée pour peser peu dans le téléchargement : trois à quatre fois moins qu'une ressource
## ordinaire. Chaque mesure est rangée à part (toutes les hauteurs, puis toutes les largeurs…), en écarts :
## de petits nombres, que la compression réduit bien mieux.
## - Une place n'est écrite qu'une fois : les sommets qui la partagent (coutures, arêtes vives) y renvoient.
## - Les autres mesures : écart avec le sommet d'avant, ou avec le dernier sommet de la même place, au plus court.
## - Les triangles : en éventails autour de leur plus grand sommet, chacun commençant où finit le précédent.
##
## Interface : pack(mesh) range, spread(file) déplie sans rien demander à l'affichage, build(parts) en fait une
## maille ; unpack(file) fait les deux. repack(file) range mieux une maille déjà tassée (tools/blender/tasser.gd),
## aussi à l'ancienne : ce format-là se lit encore. Écrite par tools/blender/graver.gd et graver_lieu.gd, dépliée
## une fois par body_parts.gd et site_model.gd : environ 0,6 ms pour mille sommets.

const Weave := preload("res://src/view/weave.gd")

const DATA := "maille"          ## nom de la donnée dans la ressource
const PLACE := 4095             ## crans d'une position sur chaque côté de la boîte de la pièce, au moins
const TURN := 127               ## crans d'une normale (deux mesures, Vector3.octahedron_encode)
const SPOT := 4095              ## crans d'un point de l'image
const WHERE := ["x", "y", "z"]  ## mesures d'une place ; les autres, d'un sommet
const KEYS := ["normal_u", "normal_v", "u", "v", "r", "g", "b", "a"]
const AWAY := "away"            ## mesure de plus, facultative : UV2.x de 0 à 1, en 255 crans (site_model.gd)
## Une suite de nombres : tels quels, en écarts avec celui d'avant ou avec celui de la même place, tous pareils.
enum {PLAIN, STEP, TWIN, SAME}
## Pour déplier vite, les mesures d'un sommet vont quatre par quatre dans des entiers de 64 bits, 16 bits chacune :
## une seule addition ajoute les quatre écarts. Cela vaut tant que chaque écart, signe replié, tient dans ses 16 bits.
const WORDS := [["normal_u", "normal_v", "u", "v"], ["r", "g", "b", "a"], [AWAY]]
const SHARE := 16
const MASK := 0xFFFF
const SIGNS := 0x0001000100010001 ## le dernier bit de chacune des quatre
const SIZES := 0x7FFF7FFF7FFF7FFF ## les quinze autres, descendus d'un cran
const FARTHEST := 32767           ## crans au plus d'une position, pour que ses écarts y tiennent

static var _ways := _all_ways() ## la direction de chaque normale possible, rang : normal_u + normal_v * (TURN + 1)


## mesh : une seule surface. Les sommets doivent déjà suivre l'ordre des triangles (maille_fine.gd).
## finest : le cran d'une position ne dépasse pas cette longueur (m), même dans une très grande boîte.
static func pack(mesh: ArrayMesh, finest := INF) -> Resource:
	var arrays := mesh.surface_get_arrays(0)
	var at: PackedVector3Array = arrays[Mesh.ARRAY_VERTEX]
	var normals: PackedVector3Array = arrays[Mesh.ARRAY_NORMAL]
	var uvs: PackedVector2Array = arrays[Mesh.ARRAY_TEX_UV]
	var colors: PackedColorArray = arrays[Mesh.ARRAY_COLOR]
	var box := AABB(at[0], Vector3.ZERO)
	var frame := Rect2(uvs[0], Vector2.ZERO)
	for i in at.size():
		box = box.expand(at[i])
		frame = frame.expand(uvs[i])
	var step := (box.size / PLACE).clampf(0.0000001, finest).max(box.size / FARTHEST)
	var grain := (frame.size / SPOT).maxf(0.0000001)
	var columns := {}
	for key: String in WHERE + KEYS:
		var values := PackedInt32Array()
		values.resize(at.size())
		columns[key] = values
	for i in at.size():
		var p := ((at[i] - box.position) / step).round()
		var n := (normals[i].octahedron_encode() * TURN).round()
		var q := ((uvs[i] - frame.position) / grain).round()
		var c := colors[i]
		var line := [p.x, p.y, p.z, n.x, n.y, q.x, q.y, c.r8, c.g8, c.b8, c.a8]
		for k in line.size():
			columns[(WHERE + KEYS)[k]][i] = int(line[k])
	if arrays[Mesh.ARRAY_TEX_UV2] != null:
		var away := PackedInt32Array()
		for second: Vector2 in arrays[Mesh.ARRAY_TEX_UV2]:
			away.append(roundi(second.x * 255.0))
		columns[AWAY] = away
	var far := {}
	for lod: Array in shapes(mesh):
		far[lod[0]] = lod[1]
	var file := Resource.new()
	file.set_meta(DATA, _close({"columns": columns, "place": PackedInt32Array(), "index": arrays[Mesh.ARRAY_INDEX], "far": far,
			"box": AABB(box.position, step), "frame": Rect2(frame.position, grain), "name": mesh.surface_get_name(0)}))
	return file


## Range les mêmes nombres au format et au degré de compression du moment. Rend faux, sans toucher à la maille, si
## elle n'y gagne rien.
static func repack(file: Resource) -> bool:
	var data: Dictionary = file.get_meta(DATA)
	var fresh := data.duplicate()
	if data.has("index"):
		fresh = _close(_open_old(data))
	else:
		fresh.bytes = _raw(data).compress(FileAccess.COMPRESSION_ZSTD)
	if var_to_bytes(fresh).size() >= var_to_bytes(data).size():
		return false
	file.set_meta(DATA, fresh)
	return true


## Change la couleur des sommets d'une maille déjà tassée, sans toucher au reste.
static func recolor(file: Resource, colors: PackedColorArray) -> void:
	var data: Dictionary = file.get_meta(DATA)
	var numbers := _open_old(data) if data.has("index") else _in_columns(_open(data))
	for key: String in ["r", "g", "b", "a"]:
		var values := PackedInt32Array()
		for color in colors:
			values.append(roundi(color[key] * 255.0))
		numbers.columns[key] = values
	file.set_meta(DATA, _close(numbers))


static func unpack(file: Resource) -> ArrayMesh:
	return build(spread(file))


## La longue moitié de unpack(), sans rien demander à l'affichage : elle peut se faire sur un autre cœur.
static func spread(file: Resource) -> Dictionary:
	var data: Dictionary = file.get_meta(DATA)
	var numbers := _in_words(_open_old(data)) if data.has("index") else _open(data)
	var place: PackedInt32Array = numbers.place
	var first: PackedInt64Array = numbers.words[0]
	var count := first.size()
	var spots := Transform3D(Basis.from_scale(numbers.box.size), numbers.box.position) \
			* _dyed(numbers.spots, Image.FORMAT_RGBA16I, 1, Vector2i(0, 1), Image.FORMAT_RGBF).to_vector3_array()
	var at := PackedVector3Array()
	var normals := PackedVector3Array()
	at.resize(count)
	normals.resize(count)
	var ways := _ways
	for i in count:
		at[i] = spots[place[i]]
		var way := first[i]
		normals[i] = ways[(way & TURN) + (way >> SHARE & TURN) * (TURN + 1)]
	var frame: Rect2 = numbers.frame
	var arrays := []
	arrays.resize(Mesh.ARRAY_MAX)
	arrays[Mesh.ARRAY_VERTEX] = at
	arrays[Mesh.ARRAY_NORMAL] = normals
	arrays[Mesh.ARRAY_TEX_UV] = Transform2D(Vector2(frame.size.x, 0.0), Vector2(0.0, frame.size.y), frame.position) \
			* _dyed(first, Image.FORMAT_RG16I, 2, Vector2i(1, 1), Image.FORMAT_RGF).to_vector2_array()
	var bytes := _dyed(numbers.words[1], Image.FORMAT_RG8, 4, Vector2i(0, 4), Image.FORMAT_R8)
	arrays[Mesh.ARRAY_COLOR] = Weave.dyed(bytes, count, Image.FORMAT_RGBA8, 1, Vector2i(0, 1), Image.FORMAT_RGBAF).to_color_array()
	if not numbers.words[2].is_empty():
		arrays[Mesh.ARRAY_TEX_UV2] = Transform2D(Vector2(1.0 / 255.0, 0.0), Vector2.ZERO, Vector2.ZERO) \
				* _dyed(numbers.words[2], Image.FORMAT_R16I, 4, Vector2i(0, 1), Image.FORMAT_RGF).to_vector2_array()
	arrays[Mesh.ARRAY_INDEX] = numbers.index
	return {"arrays": arrays, "lods": numbers.far, "name": numbers.name}


static func _dyed(words: PackedInt64Array, from: Image.Format, wide: int, part: Vector2i, into: Image.Format) -> PackedByteArray:
	return Weave.dyed(words.to_byte_array(), words.size(), from, wide, part, into)


static func _all_ways() -> PackedVector3Array:
	var out := PackedVector3Array()
	var turn := 1.0 / TURN
	for v in TURN + 1:
		for u in TURN + 1:
			out.append(Vector3.octahedron_decode(Vector2(u, v) * turn))
	return out


## La même pièce vue dans un miroir : un membre gauche tiré du droit. parts : ce que rend spread().
static func mirrored(parts: Dictionary) -> Dictionary:
	var arrays: Array = parts.arrays.duplicate()
	for kind: int in [Mesh.ARRAY_VERTEX, Mesh.ARRAY_NORMAL]:
		var values: PackedVector3Array = arrays[kind]
		for i in values.size():
			values[i].x = -values[i].x
		arrays[kind] = values
	arrays[Mesh.ARRAY_INDEX] = _turned(arrays[Mesh.ARRAY_INDEX])
	var lods := {}
	for size: float in parts.lods:
		lods[size] = _turned(parts.lods[size])
	return {"arrays": arrays, "lods": lods, "name": parts.name}


## La même pièce, plus grande ou plus petite. parts : ce que rend spread(), changé sur place.
static func resized(parts: Dictionary, size: float) -> Dictionary:
	if size == 1.0:
		return parts
	parts.arrays[Mesh.ARRAY_VERTEX] = Transform3D(Basis.from_scale(Vector3.ONE * size), Vector3.ZERO) * (parts.arrays[Mesh.ARRAY_VERTEX] as PackedVector3Array)
	var lods := {}
	for detail: float in parts.lods:
		lods[detail * size] = parts.lods[detail]
	parts.lods = lods
	return parts


## Les mêmes triangles, parcourus dans l'autre sens.
static func _turned(index: PackedInt32Array) -> PackedInt32Array:
	var out := index.duplicate()
	for t in range(0, out.size(), 3):
		out[t] = index[t + 1]
		out[t + 1] = index[t]
	return out


## parts : ce que rend spread().
static func build(parts: Dictionary) -> ArrayMesh:
	var mesh := ArrayMesh.new()
	mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, parts.arrays, [], parts.lods, Mesh.ARRAY_FLAG_COMPRESS_ATTRIBUTES)
	mesh.surface_set_name(0, parts.name)
	return mesh


## Des nombres à ce qu'on enregistre. numbers : {columns: mesure -> ses nombres, place: sommet -> sa place (vide :
## chacun la sienne), index, far: taille d'un détail (m) -> triangles, box et frame : coin et cran, name}.
static func _close(numbers: Dictionary) -> Dictionary:
	var columns: Dictionary = numbers.columns
	var count: int = columns.normal_u.size()
	var place: PackedInt32Array = numbers.place
	var known := {}                    # place -> son rang, dans l'ordre où elles viennent
	var back := PackedInt32Array()     # pour chaque sommet, 0 : une nouvelle place ; sinon, de combien reculer
	var twin := PackedInt32Array()     # et le dernier sommet de la même place (-1 : aucun)
	var latest := PackedInt32Array()   # place -> son dernier sommet
	var spots := [PackedInt32Array(), PackedInt32Array(), PackedInt32Array()]
	for i in count:
		var k := i if place.is_empty() else place[i]
		var p := Vector3i(columns.x[k], columns.y[k], columns.z[k])
		if known.has(p):
			back.append(known.size() - known[p])
			twin.append(latest[known[p]])
			latest[known[p]] = i
		else:
			known[p] = known.size()
			back.append(0)
			twin.append(-1)
			latest.append(i)
			for axis in 3:
				spots[axis].append(p[axis])
	var rows: Array[Array] = [[PLAIN, back]]
	for axis in 3:
		rows.append(_shorter(spots[axis], PackedInt32Array()))
	for key: String in KEYS + ([AWAY] if columns.has(AWAY) else []):
		rows.append(_shorter(columns[key], twin))
	for index: PackedInt32Array in [numbers.index] + numbers.far.values():
		for part in _fans(index):
			rows.append([PLAIN, part])
	var head := PackedInt32Array([rows.size()])
	var body := PackedByteArray()
	for row in rows:
		var values: PackedInt32Array = row[1]
		if row[0] == SAME:
			head.append_array([values.size(), values[0], SAME])
			continue
		var planes := _planes(values)
		head.append_array([values.size(), planes, row[0]])
		body.append_array(_unwoven(values, planes))
	var bytes := head.to_byte_array() + body
	return {"size": bytes.size(), "bytes": bytes.compress(FileAccess.COMPRESSION_ZSTD),
			"far": numbers.far.keys(), "box": numbers.box, "frame": numbers.frame, "name": numbers.name}


## Le rangement le plus court de cette mesure : [SAME, STEP ou TWIN, ses nombres].
static func _shorter(values: PackedInt32Array, twin: PackedInt32Array) -> Array:
	if values.count(values[0]) == values.size():
		return [SAME, values]
	var steps := _steps(values)
	var shared := _steps(values, twin)
	var out := [TWIN, shared] if _weight(shared) < _weight(steps) else [STEP, steps]
	assert(_planes(out[1]) * 8 <= SHARE) # au-delà, elle déborderait sur sa voisine : voir WORDS
	return out


static func _weight(values: PackedInt32Array) -> int:
	return _unwoven(values, _planes(values)).compress(FileAccess.COMPRESSION_ZSTD).size()


## Octets qu'il faut au plus grand de ces nombres.
static func _planes(values: PackedInt32Array) -> int:
	var most := 0
	for value in values:
		most = maxi(most, value)
	return 1 if most < 0x100 else 2 if most < 0x10000 else 3


## L'inverse de _close, à ceci près que les mesures reviennent par mots (WORDS) : words, celles des sommets, et spots,
## les positions des places. _in_columns() les sépare.
static func _open(data: Dictionary) -> Dictionary:
	var bytes := _raw(data)
	var head := bytes.slice(4, 4 + bytes.decode_u32(0) * 12).to_int32_array()
	var from := 4 + head.size() * 4
	var rows: Array[Array] = [] # [combien de nombres, octets de chacun ou le nombre, sorte, où ils commencent]
	for r in range(0, head.size(), 3):
		rows.append([head[r], head[r + 1], head[r + 2], from])
		if head[r + 2] != SAME:
			from += head[r] * head[r + 1]
	var lists := 1 + (data.far as Array).size()
	var keys := WHERE + KEYS
	if rows.size() > 1 + keys.size() + 3 * lists:
		keys = keys + [AWAY]
	var named := {}
	for k in keys.size():
		named[keys[k]] = rows[1 + k]
	var where := _words(bytes, named, WHERE)
	var spots: PackedInt64Array = where[0]
	var last: int = where[1]
	for i in spots.size():
		var gap := spots[i]
		var signs := gap & SIGNS
		var high := signs << SHARE
		last += (gap >> 1 & SIZES ^ high - signs) - high
		spots[i] = last
	# Chaque sommet : sa place, et ses mesures d'après celles du sommet d'avant ou du dernier à la même place.
	var back := _woven(bytes, rows[0][3], rows[0][0], rows[0][1])
	var place := PackedInt32Array()
	var latest := PackedInt32Array()
	place.resize(back.size())
	latest.resize(spots.size())
	var a := _words(bytes, named, WORDS[0])
	var b := _words(bytes, named, WORDS[1])
	var c := _words(bytes, named, WORDS[2])
	var first: PackedInt64Array = a[0]
	var second: PackedInt64Array = b[0]
	var third: PackedInt64Array = c[0]
	var one: int = a[1]
	var two: int = b[1]
	var three: int = c[1]
	var twin_one: int = a[2]
	var twin_two: int = b[2]
	var twin_three: int = c[2]
	var own_one := ~twin_one
	var own_two := ~twin_two
	var own_three := ~twin_three
	var known := 0
	for i in back.size():
		var spot := known - back[i]
		if spot == known:
			known += 1
		else:
			var twin := latest[spot]
			one = one & own_one | first[twin] & twin_one
			two = two & own_two | second[twin] & twin_two
			three = three & own_three | third[twin] & twin_three
		latest[spot] = i
		place[i] = spot
		var gap := first[i]
		var signs := gap & SIGNS
		var high := signs << SHARE
		one += (gap >> 1 & SIZES ^ high - signs) - high
		first[i] = one
		gap = second[i]
		if gap != 0: # souvent, toutes les couleurs sont celles d'à côté
			signs = gap & SIGNS
			high = signs << SHARE
			two += (gap >> 1 & SIZES ^ high - signs) - high
		second[i] = two
		gap = third[i]
		if gap != 0:
			signs = gap & SIGNS
			high = signs << SHARE
			three += (gap >> 1 & SIZES ^ high - signs) - high
		third[i] = three
	var shapes: Array[PackedInt32Array] = []
	for r in range(1 + keys.size(), rows.size(), 3):
		var parts := rows.slice(r, r + 3).map(func(row: Array) -> PackedInt32Array: return _woven(bytes, row[3], row[0], row[1]))
		shapes.append(_triangles(parts[0], parts[1], parts[2]))
	var far := {}
	for k in range(1, lists):
		far[data.far[k - 1]] = shapes[k]
	return {"words": [first, second, third if AWAY in keys else PackedInt64Array()], "spots": spots, "place": place,
			"index": shapes[0], "far": far, "box": data.box, "frame": data.frame, "name": data.name}


## Les écarts de quatre mesures au plus : [par mots, un par sommet ; la valeur dont chacune part ; les bits de celles
## qui suivent le dernier sommet de la même place]. rows : mesure -> sa rangée. Une mesure absente reste nulle.
static func _words(bytes: PackedByteArray, rows: Dictionary, keys: Array) -> Array:
	var threads := {}
	var start := 0
	var twins := 0
	for k in keys.size():
		var row: Array = rows.get(keys[k], [0, 0, SAME, 0])
		if row[2] == SAME:
			start |= row[1] << SHARE * k
			continue
		for plane: int in row[1]:
			threads[2 * k + plane] = row[3] + plane * row[0]
		if row[2] == TWIN:
			twins |= MASK << SHARE * k
	var count: int = rows[WHERE[0]][0] if keys == WHERE else rows[KEYS[0]][0]
	return [Weave.woven(bytes, threads, count, 8).to_int64_array(), start, twins]


## Des nombres par mots -> par mesures, comme les veut _close.
static func _in_columns(numbers: Dictionary) -> Dictionary:
	var out := numbers.duplicate()
	out.columns = {}
	for k in 1 + WORDS.size():
		var words: PackedInt64Array = numbers.spots if k == 0 else numbers.words[k - 1]
		var keys: Array = WHERE if k == 0 else WORDS[k - 1]
		for lane in (0 if words.is_empty() else keys.size()):
			var values := PackedInt32Array()
			for word in words:
				values.append(word >> SHARE * lane & MASK)
			out.columns[keys[lane]] = values
	return out


## L'inverse. Une maille à l'ancienne n'a que des places à un seul sommet.
static func _in_words(numbers: Dictionary) -> Dictionary:
	var out := numbers.duplicate()
	out.words = []
	for keys: Array in [WHERE] + WORDS:
		var words := PackedInt64Array()
		for lane in keys.size():
			var values: PackedInt32Array = numbers.columns.get(keys[lane], PackedInt32Array())
			if lane == 0:
				words.resize(values.size())
				words.fill(0)
			for i in values.size():
				words[i] |= values[i] << SHARE * lane
		out.words.append(words)
	out.spots = out.words.pop_front()
	out.place = PackedInt32Array(range(out.spots.size()))
	return out


static func _raw(data: Dictionary) -> PackedByteArray:
	return (data.bytes as PackedByteArray).decompress(data.size, FileAccess.COMPRESSION_ZSTD)


## Des nombres rangés octet par octet redeviennent des entiers. planes : octets gardés de chacun.
static func _woven(bytes: PackedByteArray, from: int, count: int, planes: int) -> PackedInt32Array:
	return Weave.together(bytes.slice(from, from + count * planes), count, 4).to_int32_array()


static func _unwoven(values: PackedInt32Array, planes: int) -> PackedByteArray:
	return Weave.apart(values.to_byte_array(), 4).slice(0, values.size() * planes)


## Les écarts entre des nombres, signe replié sur le dernier bit : 0, -1, 1, -2… deviennent 0, 1, 2, 3… Avec celui
## d'avant, ou avec celui de rang twin[i] s'il y en a un.
static func _steps(values: PackedInt32Array, twin := PackedInt32Array()) -> PackedInt32Array:
	var out := PackedInt32Array()
	var last := 0
	for i in values.size():
		if not twin.is_empty() and twin[i] >= 0:
			last = values[twin[i]]
		var gap := values[i] - last
		out.append(gap * 2 if gap >= 0 else -gap * 2 - 1)
		last = values[i]
	return out


## Des triangles -> trois suites de petits nombres : ce qu'il faut ajouter au plus grand sommet du triangle d'avant ;
## son premier sommet et le suivant, comptés depuis lui (ou, dans le même éventail, le premier depuis la fin d'avant).
static func _fans(index: PackedInt32Array) -> Array[PackedInt32Array]:
	var fans := {} # plus grand sommet -> les deux autres de chacun de ses triangles
	for t in range(0, index.size(), 3):
		var c := [index[t], index[t + 1], index[t + 2]]
		if c[0] == c[1] or c[1] == c[2] or c[2] == c[0]:
			continue # sans surface
		var top := c.find(c.max())
		fans.get_or_add(c[top], []).append(Vector2i(c[(top + 1) % 3], c[(top + 2) % 3]))
	var tops := fans.keys()
	tops.sort()
	var out: Array[PackedInt32Array] = [PackedInt32Array(), PackedInt32Array(), PackedInt32Array()]
	var before := -1
	for top: int in tops:
		var rest: Array = fans[top]
		var end := -1
		while not rest.is_empty():
			var next := -1
			for k in rest.size(): # celui qui commence où finit le précédent, sinon un début que nul ne précède
				if rest[k].x == end:
					next = k
					break
				if not rest.any(func(other: Vector2i) -> bool: return other.y == rest[k].x) and (next < 0 or rest[k].x > rest[next].x):
					next = k
			var side: Vector2i = rest.pop_at(maxi(next, 0))
			var gap := end - side.x
			out[0].append(top - before)
			out[1].append(top - 1 - side.x if top != before else gap * 2 if gap >= 0 else -gap * 2 - 1)
			out[2].append(top - 1 - side.y)
			end = side.y
			before = top
	return out


## L'inverse de _fans.
static func _triangles(gaps: PackedInt32Array, firsts: PackedInt32Array, seconds: PackedInt32Array) -> PackedInt32Array:
	var out := PackedInt32Array()
	out.resize(gaps.size() * 3)
	var low := -2 # le plus grand sommet du triangle d'avant, moins un
	var end := 0
	var k := 0
	for t in gaps.size():
		var gap := gaps[t]
		var first := firsts[t]
		if gap == 0:
			out[k] = end - ((first >> 1) ^ -(first & 1))
		else:
			low += gap
			out[k] = low - first
		end = low - seconds[t]
		out[k + 1] = end
		out[k + 2] = low + 1
		k += 3
	return out


## Le format d'avant le 29 décembre 2026 : une compression par mesure, tous les écarts avec le sommet d'avant.
static func _open_old(data: Dictionary) -> Dictionary:
	var columns := {}
	for key: String in WHERE + KEYS + ([AWAY] if data.has(AWAY) else []):
		columns[key] = _spread_old(data[key], data.count)
	var far := {}
	for size: float in data.far:
		far[size] = _spread_old(data.far[size], 0)
	return {"columns": columns, "place": PackedInt32Array(), "index": _spread_old(data.index, 0), "far": far,
			"box": data.box, "frame": data.frame, "name": data.name}


static func _spread_old(small: Variant, count: int) -> PackedInt32Array:
	var out := PackedInt32Array()
	if small is int:
		out.resize(count)
		out.fill(small)
		return out
	count = small.decode_u32(0)
	var planes: int = small.decode_u32(4)
	out = _woven(small.slice(8).decompress(count * planes, FileAccess.COMPRESSION_ZSTD), 0, count, planes)
	var last := 0
	for i in count:
		last += (out[i] >> 1) ^ -(out[i] & 1)
		out[i] = last
	return out


## Formes lointaines d'une maille : [taille d'un détail (m), ses indices], de la plus fine à la plus simple.
static func shapes(mesh: ArrayMesh) -> Array[Array]:
	var out: Array[Array] = []
	var small := mesh.surface_get_array_len(0) <= 65536
	var size := 0.0
	for part: Variant in (mesh.get("_surfaces") as Array)[0].get("lods", []):
		if part is PackedByteArray:
			var bytes: PackedByteArray = part
			var index := PackedInt32Array()
			@warning_ignore("integer_division")
			index.resize(bytes.size() / (2 if small else 4))
			for i in index.size():
				index[i] = bytes.decode_u16(i * 2) if small else bytes.decode_u32(i * 4)
			out.append([size, index])
		else:
			size = part
	return out
