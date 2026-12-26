extends RefCounted
## Assemble des maillages facettés à couleurs par sommet.
## Les triangles sont donnés dans le sens antihoraire vus de dehors ;
## ils sont retournés ici car Godot attend le sens horaire.

var verts := PackedVector3Array()
var normals := PackedVector3Array()
var colors := PackedColorArray()
var uvs := PackedVector2Array() ## facultatif : envoyé seulement s'il couvre tous les sommets
var layers := PackedByteArray() ## de même, quatre octets par sommet (CUSTOM0 du shader)


func append(other: RefCounted) -> void:
	verts.append_array(other.verts)
	normals.append_array(other.normals)
	colors.append_array(other.colors)
	uvs.append_array(other.uvs)
	layers.append_array(other.layers)


func is_empty() -> bool:
	return verts.is_empty()


func tri(a: Vector3, b: Vector3, c: Vector3, color: Color) -> void:
	var n := (b - a).cross(c - a).normalized()
	verts.append(a)
	verts.append(c)
	verts.append(b)
	for k in 3:
		normals.append(n)
		colors.append(color)


## Même triangle avec une couleur par coin (normale toujours facettée).
func shaded_tri(a: Vector3, b: Vector3, c: Vector3, ca: Color, cb: Color, cc: Color) -> void:
	var n := (b - a).cross(c - a).normalized()
	verts.append(a)
	verts.append(c)
	verts.append(b)
	colors.append(ca)
	colors.append(cc)
	colors.append(cb)
	for k in 3:
		normals.append(n)


func quad(a: Vector3, b: Vector3, c: Vector3, d: Vector3, color: Color) -> void:
	tri(a, b, c, color)
	tri(a, c, d, color)


## Volume à huit coins : quatre en bas (b) puis quatre en haut (t), dans le même ordre
## (-x-z, +x-z, +x+z, -x+z).
func hexa(xf: Transform3D, b: Array, t: Array, color: Color) -> void:
	var p: Array[Vector3] = []
	for v: Vector3 in b:
		p.append(xf * v)
	for v: Vector3 in t:
		p.append(xf * v)
	quad(p[4], p[7], p[6], p[5], color) # dessus
	quad(p[0], p[1], p[2], p[3], color) # dessous
	quad(p[3], p[2], p[6], p[7], color) # +z
	quad(p[1], p[0], p[4], p[5], color) # -z
	quad(p[2], p[1], p[5], p[6], color) # +x
	quad(p[0], p[3], p[7], p[4], color) # -x


## Boîte posée entre les coins lo et hi, dans le repère xf.
func box(xf: Transform3D, lo: Vector3, hi: Vector3, color: Color) -> void:
	hexa(xf, [Vector3(lo.x, lo.y, lo.z), Vector3(hi.x, lo.y, lo.z), Vector3(hi.x, lo.y, hi.z), Vector3(lo.x, lo.y, hi.z)],
			[Vector3(lo.x, hi.y, lo.z), Vector3(hi.x, hi.y, lo.z), Vector3(hi.x, hi.y, hi.z), Vector3(lo.x, hi.y, hi.z)], color)


## Toit à deux pans, faîte le long de x. y = base, rise = hauteur.
func gable(xf: Transform3D, hx: float, hz: float, y: float, rise: float, roof: Color, wall: Color, over := 0.45) -> void:
	var ox := hx + over
	var oz := hz + over
	var low := y - over * rise / hz
	var a := xf * Vector3(-ox, low, oz)
	var b := xf * Vector3(ox, low, oz)
	var c := xf * Vector3(ox, y + rise, 0)
	var d := xf * Vector3(-ox, y + rise, 0)
	var e := xf * Vector3(-ox, low, -oz)
	var f := xf * Vector3(ox, low, -oz)
	quad(a, b, c, d, roof)
	quad(f, e, d, c, roof.darkened(0.08))
	# Dessous des débords.
	quad(d, c, b, a, roof.darkened(0.4))
	quad(c, d, e, f, roof.darkened(0.4))
	# Pignons.
	tri(xf * Vector3(hx, y, hz), xf * Vector3(hx, y, -hz), xf * Vector3(hx, y + rise, 0), wall)
	tri(xf * Vector3(-hx, y, -hz), xf * Vector3(-hx, y, hz), xf * Vector3(-hx, y + rise, 0), wall)


## Tronc de cône vertical à n côtés ; r1 = 0 donne un cône.
func cone(xf: Transform3D, centre: Vector3, r0: float, r1: float, h: float, n: int, color: Color, turn := 0.0) -> void:
	var top := centre + Vector3(0, h, 0)
	for k in n:
		var a0 := turn + k * TAU / n
		var a1 := turn + (k + 1) * TAU / n
		var u := Vector3(cos(a0), 0, -sin(a0))
		var v := Vector3(cos(a1), 0, -sin(a1))
		if r1 <= 0.0:
			tri(xf * (centre + u * r0), xf * (centre + v * r0), xf * top, color)
		else:
			quad(xf * (centre + u * r0), xf * (centre + v * r0), xf * (top + v * r1), xf * (top + u * r1), color)
			tri(xf * top, xf * (top + u * r1), xf * (top + v * r1), color)
		tri(xf * centre, xf * (centre + v * r0), xf * (centre + u * r0), color.darkened(0.25))


## Boule à vingt faces, éventuellement cabossée (jitter).
func blob(centre: Vector3, radius: Vector3, color: Color, jitter := 0.0, seed_value := 0) -> void:
	var t := (1.0 + sqrt(5.0)) * 0.5
	var raw := [Vector3(-1, t, 0), Vector3(1, t, 0), Vector3(-1, -t, 0), Vector3(1, -t, 0),
			Vector3(0, -1, t), Vector3(0, 1, t), Vector3(0, -1, -t), Vector3(0, 1, -t),
			Vector3(t, 0, -1), Vector3(t, 0, 1), Vector3(-t, 0, -1), Vector3(-t, 0, 1)]
	var r := RandomNumberGenerator.new()
	r.seed = seed_value
	var p: Array[Vector3] = []
	for v: Vector3 in raw:
		p.append(centre + v.normalized() * radius * (1.0 + r.randf_range(-jitter, jitter)))
	for f: Array in [[0, 11, 5], [0, 5, 1], [0, 1, 7], [0, 7, 10], [0, 10, 11], [1, 5, 9], [5, 11, 4],
			[11, 10, 2], [10, 7, 6], [7, 1, 8], [3, 9, 4], [3, 4, 2], [3, 2, 6], [3, 6, 8], [3, 8, 9],
			[4, 9, 5], [2, 4, 11], [6, 2, 10], [8, 6, 7], [9, 8, 1]]:
		tri(p[f[0]], p[f[1]], p[f[2]], color)


## lods : formes allégées pour le lointain (without_crumbs).
## Donne ces quatre octets (matières du sol) aux sommets posés depuis le dernier appel.
func set_layers(four: PackedByteArray) -> void:
	@warning_ignore("integer_division")
	for k in verts.size() - layers.size() / 4:
		layers.append_array(four)


## Efface les facettes : chaque point prend la normale moyenne des triangles qui s'y touchent.
func smooth() -> void:
	var sums := {}
	for i in range(0, verts.size(), 3):
		var push := (verts[i + 2] - verts[i]).cross(verts[i + 1] - verts[i]) # sa longueur : l'aire
		for k in 3:
			var at := verts[i + k].snappedf(0.01)
			sums[at] = (sums.get(at, Vector3.ZERO) as Vector3) + push
	for i in verts.size():
		var n: Vector3 = sums[verts[i].snappedf(0.01)]
		if n.length_squared() > 0.000001:
			normals[i] = n.normalized()


func mesh(material: Material, lods := {}) -> ArrayMesh:
	var arrays := []
	arrays.resize(Mesh.ARRAY_MAX)
	arrays[Mesh.ARRAY_VERTEX] = verts
	arrays[Mesh.ARRAY_NORMAL] = normals
	arrays[Mesh.ARRAY_COLOR] = colors
	if uvs.size() == verts.size():
		arrays[Mesh.ARRAY_TEX_UV] = uvs
	var format := 0
	if layers.size() == verts.size() * 4:
		arrays[Mesh.ARRAY_CUSTOM0] = layers
		format = Mesh.ARRAY_CUSTOM_RGBA8_UNORM << Mesh.ARRAY_FORMAT_CUSTOM0_SHIFT
	if not lods.is_empty():
		arrays[Mesh.ARRAY_INDEX] = PackedInt32Array(range(verts.size()))
	var m := ArrayMesh.new()
	m.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays, [], lods, format)
	m.surface_set_material(0, material)
	return m


## Pour chaque taille (m, croissantes), les sommets des triangles dont un côté au moins l'atteint.
## De loin, le moteur dessine la forme dont la taille tient dans un point de l'écran.
func without_crumbs(sizes: Array[float]) -> Dictionary:
	var kept: Array[PackedInt32Array] = []
	kept.resize(sizes.size())
	for i in range(0, verts.size(), 3):
		var a := verts[i]
		var b := verts[i + 1]
		var c := verts[i + 2]
		var side := maxf(a.distance_squared_to(b), maxf(b.distance_squared_to(c), c.distance_squared_to(a)))
		for k in sizes.size():
			if side < sizes[k] * sizes[k]:
				break
			kept[k].append(i)
			kept[k].append(i + 1)
			kept[k].append(i + 2)
	var out := {}
	for k in sizes.size():
		if not kept[k].is_empty() and kept[k].size() < verts.size():
			out[sizes[k]] = kept[k]
	return out
