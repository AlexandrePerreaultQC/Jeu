extends RefCounted
## Des mesures de plusieurs octets rangées par rang : tous leurs premiers octets, puis tous leurs deuxièmes… La
## compression les réduit bien mieux ainsi. Pour les mailles (packed_mesh.gd) et les grandes images (decor.gd).
## Une boucle serait trop lente : ces octets passent pour ceux d'une image, un rang par colonne, et ce sont les
## copies de rectangles du moteur qui les déplacent, trente fois plus vite.


## Des mesures qui se suivent, de « size » octets chacune -> rang par rang.
static func apart(bytes: PackedByteArray, size: int) -> PackedByteArray:
	var out := PackedByteArray()
	var count := bytes.size() / size
	if count == 0:
		return out
	var cloth := Image.create_from_data(size, count, false, Image.FORMAT_R8, bytes)
	for rank in size:
		out.append_array(cloth.get_region(Rect2i(rank, 0, 1, count)).get_data())
	return out


## L'inverse, pour « count » mesures. Des rangs manquent à la fin : ils sont nuls.
static func together(bytes: PackedByteArray, count: int, size: int) -> PackedByteArray:
	var threads := {}
	for rank in bytes.size() / maxi(count, 1):
		threads[rank] = count * rank
	return woven(bytes, threads, count, size)


## Pareil, quand ces rangs sont éparpillés : threads dit où commence chacun dans bytes.
static func woven(bytes: PackedByteArray, threads: Dictionary, count: int, size: int) -> PackedByteArray:
	if count == 0:
		return PackedByteArray()
	var cloth := Image.create_empty(size, count, false, Image.FORMAT_R8)
	for rank: int in threads:
		var from: int = threads[rank]
		var thread := Image.create_from_data(1, count, false, Image.FORMAT_R8, bytes.slice(from, from + count))
		cloth.blit_rect(thread, Rect2i(0, 0, 1, count), Vector2i(rank, 0))
	return cloth.get_data()


## « count » mesures qui se suivent, changées d'un format de l'image en un autre : des entiers en nombres à virgule,
## par exemple. wide : pixels de chaque mesure au format « from » ; part : le premier à garder, et combien.
static func dyed(bytes: PackedByteArray, count: int, from: Image.Format, wide: int, part: Vector2i,
		into: Image.Format) -> PackedByteArray:
	if count == 0:
		return PackedByteArray()
	var cloth := Image.create_from_data(wide, count, false, from, bytes)
	if part.y < wide:
		cloth = cloth.get_region(Rect2i(part.x, 0, part.y, count))
	cloth.convert(into)
	return cloth.get_data()
