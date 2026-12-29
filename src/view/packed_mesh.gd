extends RefCounted
## Une maille tassée pour peser peu dans le téléchargement : deux à trois fois moins qu'une ressource
## ordinaire. Chaque mesure est rangée à part (toutes les hauteurs, puis toutes les largeurs…), en
## écarts avec le sommet d'avant : de petits nombres, que la compression réduit bien mieux. Écrite par
## tools/blender/graver.gd, dépliée une fois par body_parts.gd : environ 1 ms pour mille sommets.

const DATA := "maille"          ## nom de la donnée dans la ressource
const PLACE := 4095             ## crans d'une position sur chaque côté de la boîte de la pièce
const TURN := 127               ## crans d'une normale (deux mesures, Vector3.octahedron_encode)
const SPOT := 4095              ## crans d'un point de l'image
const KEYS := ["x", "y", "z", "normal_u", "normal_v", "u", "v", "r", "g", "b", "a"]
const AWAY := "away"            ## mesure de plus, facultative : UV2.x de 0 à 1, en 255 crans (site_model.gd)


## mesh : une seule surface. Les sommets doivent déjà suivre l'ordre des triangles (maille_fine.gd).
static func pack(mesh: ArrayMesh) -> Resource:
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
	var step := (box.size / PLACE).maxf(0.0000001)
	var grain := (frame.size / SPOT).maxf(0.0000001)
	var columns := {}
	for key: String in KEYS:
		var values := PackedInt32Array()
		values.resize(at.size())
		columns[key] = values
	for i in at.size():
		var p := ((at[i] - box.position) / step).round()
		var n := (normals[i].octahedron_encode() * TURN).round()
		var q := ((uvs[i] - frame.position) / grain).round()
		var c := colors[i]
		var line := [p.x, p.y, p.z, n.x, n.y, q.x, q.y, c.r8, c.g8, c.b8, c.a8]
		for k in KEYS.size():
			columns[KEYS[k]][i] = int(line[k])
	var out := {"count": at.size(), "box": AABB(box.position, step), "frame": Rect2(frame.position, grain),
			"name": mesh.surface_get_name(0), "index": _squeeze(arrays[Mesh.ARRAY_INDEX])}
	for key: String in KEYS:
		out[key] = _squeeze(columns[key])
	if arrays[Mesh.ARRAY_TEX_UV2] != null:
		var away := PackedInt32Array()
		for second: Vector2 in arrays[Mesh.ARRAY_TEX_UV2]:
			away.append(roundi(second.x * 255.0))
		out[AWAY] = _squeeze(away)
	var far := {}
	for lod: Array in shapes(mesh):
		far[lod[0]] = _squeeze(lod[1])
	out["far"] = far
	var file := Resource.new()
	file.set_meta(DATA, out)
	return file


## Change la couleur des sommets d'une maille déjà tassée, sans toucher au reste.
static func recolor(file: Resource, colors: PackedColorArray) -> void:
	var data: Dictionary = file.get_meta(DATA)
	var columns: Array[PackedInt32Array] = [PackedInt32Array(), PackedInt32Array(), PackedInt32Array(), PackedInt32Array()]
	for color in colors:
		columns[0].append(color.r8)
		columns[1].append(color.g8)
		columns[2].append(color.b8)
		columns[3].append(color.a8)
	for k in 4:
		data[["r", "g", "b", "a"][k]] = _squeeze(columns[k])


static func unpack(file: Resource) -> ArrayMesh:
	return build(spread(file))


## La longue moitié de unpack(), sans rien demander à l'affichage : elle peut se faire sur un autre cœur.
static func spread(file: Resource) -> Dictionary:
	var data: Dictionary = file.get_meta(DATA)
	var count: int = data.count
	var c: Array[PackedInt32Array] = []
	for key: String in KEYS:
		c.append(_spread(data[key], count))
	var at := PackedVector3Array()
	var normals := PackedVector3Array()
	var uvs := PackedVector2Array()
	var colors := PackedColorArray()
	at.resize(count)
	normals.resize(count)
	uvs.resize(count)
	colors.resize(count)
	var x := c[0]
	var y := c[1]
	var z := c[2]
	var from: Vector3 = data.box.position
	var step: Vector3 = data.box.size
	for i in count:
		at[i] = from + Vector3(x[i], y[i], z[i]) * step
	x = c[3]
	y = c[4]
	var turn := 1.0 / TURN
	for i in count:
		normals[i] = Vector3.octahedron_decode(Vector2(x[i], y[i]) * turn)
	x = c[5]
	y = c[6]
	var corner: Vector2 = data.frame.position
	var grain: Vector2 = data.frame.size
	for i in count:
		uvs[i] = corner + Vector2(x[i], y[i]) * grain
	if [7, 8, 9, 10].all(func(k: int) -> bool: return data[KEYS[k]] is int):
		colors.fill(Color8(data.r, data.g, data.b, data.a))
	else:
		x = c[7]
		y = c[8]
		z = c[9]
		var w := c[10]
		for i in count:
			colors[i] = Color8(x[i], y[i], z[i], w[i])
	var arrays := []
	arrays.resize(Mesh.ARRAY_MAX)
	arrays[Mesh.ARRAY_VERTEX] = at
	arrays[Mesh.ARRAY_NORMAL] = normals
	arrays[Mesh.ARRAY_TEX_UV] = uvs
	arrays[Mesh.ARRAY_COLOR] = colors
	if data.has(AWAY):
		x = _spread(data[AWAY], count)
		var seconds := PackedVector2Array()
		seconds.resize(count)
		for i in count:
			seconds[i] = Vector2(x[i] / 255.0, 0.0)
		arrays[Mesh.ARRAY_TEX_UV2] = seconds
	arrays[Mesh.ARRAY_INDEX] = _spread(data.index)
	var lods := {}
	for size: float in data.far:
		lods[size] = _spread(data.far[size])
	return {"arrays": arrays, "lods": lods, "name": data.name}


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


## Des entiers -> leurs écarts, signe replié sur le dernier bit (0, -1, 1, -2… deviennent 0, 1, 2, 3…),
## octets faibles puis octets forts (jusqu'à trois par écart), comprimés. Tous pareils : juste ce nombre.
static func _squeeze(values: PackedInt32Array) -> Variant:
	var count := values.size()
	if count > 0 and values.count(values[0]) == count:
		return values[0] if count > 3 else _bytes(values)
	return _bytes(values)


static func _bytes(values: PackedInt32Array) -> PackedByteArray:
	var count := values.size()
	var gaps := PackedInt32Array()
	gaps.resize(count)
	var last := 0
	var largest := 0
	for i in count:
		var gap := values[i] - last
		last = values[i]
		gaps[i] = gap * 2 if gap >= 0 else -gap * 2 - 1
		largest = maxi(largest, gaps[i])
	var planes := 1 if largest < 0x100 else 2 if largest < 0x10000 else 3
	var bytes := PackedByteArray()
	bytes.resize(count * planes)
	for plane in planes:
		for i in count:
			bytes[count * plane + i] = (gaps[i] >> (8 * plane)) & 0xff
	var out := PackedByteArray()
	out.resize(8)
	out.encode_u32(0, count)
	out.encode_u32(4, planes)
	return out + bytes.compress(FileAccess.COMPRESSION_ZSTD)


## L'inverse de _squeeze. count : nombre d'entiers, quand ils peuvent être tous pareils.
static func _spread(small: Variant, count := 0) -> PackedInt32Array:
	var out := PackedInt32Array()
	if small is int:
		out.resize(count)
		out.fill(small)
		return out
	count = (small as PackedByteArray).decode_u32(0)
	var planes: int = small.decode_u32(4)
	var bytes: PackedByteArray = small.slice(8).decompress(count * planes, FileAccess.COMPRESSION_ZSTD)
	out.resize(count)
	var last := 0
	if planes == 1:
		for i in count:
			var gap := bytes[i]
			last += (gap >> 1) ^ -(gap & 1)
			out[i] = last
		return out
	var high := bytes.slice(count, count * 2)
	for i in count:
		var gap := bytes[i] | high[i] << 8
		if planes == 3:
			gap |= bytes[count * 2 + i] << 16
		last += (gap >> 1) ^ -(gap & 1)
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
