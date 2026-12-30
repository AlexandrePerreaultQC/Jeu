extends RefCounted
## Un morceau de sol posé à même le relief dessiné : ses faces sont celles du terrain, coupées au bord. Rien n'y entre dans la
## pente ni ne flotte au-dessus, si mince que soit l'écart. Aucun nœud : se calcule aussi sur un autre cœur.
##
## Interface : lay(data, at, edge, lift) rend les tableaux d'une maille autour de « at » (son point d'image : les mètres autour
## d'« at », à plat) ; blob(radius, waves) fait un bord inégal.

const IslandData := preload("res://src/world/island_data.gd")

const TURNS := 48 ## points d'un bord


## Un bord autour de l'origine. waves : [lobes sur un tour, part du rayon, décalage].
static func blob(radius: float, waves := []) -> PackedVector2Array:
	var out := PackedVector2Array()
	for k in TURNS:
		var a := k * TAU / TURNS
		var far := 1.0
		for wave: Array in waves:
			far += float(wave[1]) * sin(a * float(wave[0]) + float(wave[2]))
		out.append(Vector2.from_angle(a) * radius * far)
	return out


## edge : le bord, autour de « at » ; lift : de combien au-dessus du relief (m).
static func lay(data: IslandData, at: Vector3, edge: PackedVector2Array, lift: float) -> Array:
	var points := PackedVector3Array()
	var normals := PackedVector3Array()
	var spots := PackedVector2Array()
	var index := PackedInt32Array()
	var centre := Vector2(at.x, at.z)
	var box := Rect2(edge[0], Vector2.ZERO)
	for p in edge:
		box = box.expand(p)
	var half := Vector2.ONE * IslandData.HALF
	var from := Vector2i(((box.position + centre + half) / IslandData.CELL).floor())
	var to := Vector2i(((box.end + centre + half) / IslandData.CELL).ceil())
	for iz in range(from.y, to.y):
		for ix in range(from.x, to.x):
			var corner := Vector2(ix, iz) * IslandData.CELL - half - centre
			var a := corner + Vector2(IslandData.CELL, 0.0)
			var b := corner + Vector2(0.0, IslandData.CELL)
			for face: PackedVector2Array in [PackedVector2Array([corner, a, b]), PackedVector2Array([corner + Vector2.ONE * IslandData.CELL, b, a])]:
				for piece in Geometry2D.intersect_polygons(face, edge):
					var first := points.size()
					for p in piece:
						points.append(Vector3(p.x, data.surface_at(at.x + p.x, at.z + p.y) - at.y + lift, p.y))
						spots.append(p)
						normals.append(Vector3.UP)
					var corners := Geometry2D.triangulate_polygon(piece)
					for k in range(0, corners.size(), 3):
						var way := (points[first + corners[k + 2]] - points[first + corners[k]]).cross(points[first + corners[k + 1]] - points[first + corners[k]])
						var up := way.y > 0.0
						index.append_array([first + corners[k], first + corners[k + (1 if up else 2)], first + corners[k + (2 if up else 1)]])
						if way.length_squared() > 1e-8:
							for c in 3:
								normals[first + corners[k + c]] = (way if up else -way).normalized()
	var out := []
	out.resize(Mesh.ARRAY_MAX)
	out[Mesh.ARRAY_VERTEX] = points
	out[Mesh.ARRAY_NORMAL] = normals
	out[Mesh.ARRAY_TEX_UV] = spots
	out[Mesh.ARRAY_INDEX] = index
	return out


static func mesh(arrays: Array) -> ArrayMesh:
	var out := ArrayMesh.new()
	out.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays)
	return out
