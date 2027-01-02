extends Node3D
## La mer, les rivières et l'écume des piles de pont. La profondeur est lue dans la carte des
## hauteurs de l'île : rien à demander au rendu. set_sky() accorde les reflets au ciel.

const IslandData := preload("res://src/world/island_data.gd")
const Decor := preload("res://src/view/decor.gd")
const Settings := preload("res://src/view/water_settings.gd")
const SeaShader := preload("res://shaders/sea.gdshader")
const RiverShader := preload("res://shaders/river.gdshader")
const MouthShader := preload("res://shaders/river_mouth.gdshader")
const WakeShader := preload("res://shaders/wake.gdshader")

const SEA_HALF := 20000.0 ## jusqu'à l'horizon
const WAKE_LIFT := 0.035

var _materials: Array[ShaderMaterial] = [] ## mer, rivières et sillages : accordés au ciel


## detail : vagues animées, rides de pluie et écume des piles (pas en affichage léger).
func setup(data: IslandData, detail: bool) -> void:
	var image := Image.create_from_data(IslandData.N, IslandData.N, false, Image.FORMAT_RF,
			data.heights.to_byte_array())
	var heights := ImageTexture.create_from_image(image)
	var sea_material := _water_material(SeaShader, Settings.SEA, heights, detail)
	sea_material.render_priority = -2 # avant les rivières, elles-mêmes avant le reste de transparent
	var sea := sea_mesh()
	sea.surface_set_material(0, sea_material)
	_add(sea, "Mer")
	var river_material := _water_material(MouthShader, Settings.RIVER, heights, detail)
	river_material.render_priority = -1
	var own := {}
	for river in data.rivers:
		var mesh := _river_mesh(data, river)
		if mesh != null:
			var material := river_material
			if river.has("water"): # douve, canal : sa propre eau
				if not own.has(river.water):
					own[river.water] = _water_material(RiverShader, Settings.RIVER.merged(river.water, true), heights, detail)
				material = own[river.water]
			mesh.surface_set_material(0, material)
			_add(mesh, "Riviere")
	if detail:
		_build_wakes(data)


## sky : horizon, top (Color), dir (vers l'astre), color (Color), glint (0 à 1), rain (0 à 1),
## night (0 à 1).
func set_sky(sky: Dictionary) -> void:
	for material in _materials:
		material.set_shader_parameter("sky_horizon", sky.horizon)
		material.set_shader_parameter("sky_top", sky.top)
		material.set_shader_parameter("glint_dir", sky.dir)
		material.set_shader_parameter("glint_color", sky.color)
		material.set_shader_parameter("glint", sky.glint)
		material.set_shader_parameter("rain", sky.rain)
		material.set_shader_parameter("night", sky.night)


func _water_material(shader: Shader, settings: Dictionary, heights: Texture2D, detail: bool) -> ShaderMaterial:
	var material := ShaderMaterial.new()
	material.shader = shader
	for group: Dictionary in [Settings.COMMON, settings]:
		for key: String in group:
			material.set_shader_parameter(key, group[key])
	Decor.dress(material, Decor.BLADES)
	material.set_shader_parameter("height_map", heights)
	material.set_shader_parameter("half_size", IslandData.HALF)
	material.set_shader_parameter("grid_cell", IslandData.CELL)
	material.set_shader_parameter("detail", detail)
	_materials.append(material)
	return material


func _add(mesh: Mesh, label: String) -> void:
	var node := MeshInstance3D.new()
	node.name = label
	node.mesh = mesh
	node.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(node)


# --- Mer ----------------------------------------------------------------------

## La nappe, en petites cases autour de l'île et de plus en plus grandes au large. D'un seul carré de 40 km, une
## carte graphique calculait sa profondeur trop grossièrement : la mer passait devant puis derrière le sable à
## chaque image, et la plage clignotait.
static func sea_mesh() -> ArrayMesh:
	var lines := PackedFloat32Array()
	var at := 0.0
	var step := Settings.SEA_CELL
	while at < SEA_HALF:
		lines.append(at)
		if at > IslandData.HALF:
			step *= Settings.SEA_GROWTH
		at += step
	lines.append(SEA_HALF)
	var axis := lines.duplicate()
	for k in range(1, lines.size()):
		axis.insert(0, -lines[k])
	var n := axis.size()
	var arrays := []
	arrays.resize(Mesh.ARRAY_MAX)
	var points := PackedVector3Array()
	var normals := PackedVector3Array()
	var index := PackedInt32Array()
	for z in axis:
		for x in axis:
			points.append(Vector3(x, 0, z))
			normals.append(Vector3.UP)
	for r in n - 1:
		for c in n - 1:
			var i := r * n + c
			index.append_array([i, i + 1, i + n + 1, i, i + n + 1, i + n])
	arrays[Mesh.ARRAY_VERTEX] = points
	arrays[Mesh.ARRAY_NORMAL] = normals
	arrays[Mesh.ARRAY_INDEX] = index
	var mesh := ArrayMesh.new()
	mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays)
	return mesh


# --- Rivières ----------------------------------------------------------------

## UV : (écart au milieu, distance depuis la source) en mètres ; UV2 : sens du courant ;
## couleur rouge : pente (eau vive).
static func _river_mesh(data: IslandData, river: Dictionary) -> ArrayMesh:
	var ribbon := river_ribbon(data, river)
	if ribbon.size() < 6:
		return null
	var half: float = river.width * 0.5 + Settings.RIVER_MARGIN
	@warning_ignore("integer_division")
	var rows := ribbon.size() / 3
	var along := PackedFloat32Array([0.0])
	for k in range(1, rows):
		along.append(along[k - 1] + ribbon[k * 3 + 1].distance_to(ribbon[k * 3 - 2]))
	var verts := PackedVector3Array()
	var normals := PackedVector3Array()
	var uv := PackedVector2Array()
	var uv2 := PackedVector2Array()
	var colors := PackedColorArray()
	var index := PackedInt32Array()
	for k in rows:
		var before := ribbon[maxi(k - 1, 0) * 3 + 1]
		var after := ribbon[mini(k + 1, rows - 1) * 3 + 1]
		var t := after - before
		var run := maxf(Vector2(t.x, t.z).length(), 0.01)
		var flow := Vector2(t.x, t.z) / run
		var steep := clampf(absf(t.y) / run * 3.0 - 0.15, 0.0, 1.0)
		for s in 3:
			verts.append(ribbon[k * 3 + s])
			normals.append(Vector3.UP)
			uv.append(Vector2((s - 1) * half, along[k]))
			uv2.append(flow)
			colors.append(Color(steep, 0, 0))
	for k in rows - 1:
		for s in 2:
			var a := k * 3 + s
			# Sens horaire vu de dessus : la face visible.
			index.append_array([a, a + 3, a + 4, a, a + 4, a + 1])
	var arrays := []
	arrays.resize(Mesh.ARRAY_MAX)
	arrays[Mesh.ARRAY_VERTEX] = verts
	arrays[Mesh.ARRAY_NORMAL] = normals
	arrays[Mesh.ARRAY_TEX_UV] = uv
	arrays[Mesh.ARRAY_TEX_UV2] = uv2
	arrays[Mesh.ARRAY_COLOR] = colors
	arrays[Mesh.ARRAY_INDEX] = index
	var mesh := ArrayMesh.new()
	mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays)
	return mesh


## Trois points par tranche (rive gauche, milieu, rive droite), tous les 2 m environ.
## Une rive plus basse que la surface est rabattue sur le sol pour que l'eau ne flotte
## jamais ; dans les fortes pentes, le milieu épouse le sol pour ne pas y disparaître.
static func river_ribbon(island: IslandData, river: Dictionary) -> PackedVector3Array:
	var pts: PackedVector3Array = river.points
	var half: float = river.width * 0.5 + Settings.RIVER_MARGIN
	var out := PackedVector3Array()
	for k in pts.size() - 1:
		for part in 3:
			var p := pts[k].lerp(pts[k + 1], part / 3.0)
			if p.y < 0.2 and island.height_at(p.x, p.z) < -1.5:
				return out
			var before := pts[maxi(k - 1, 0)].lerp(pts[k], part / 3.0)
			var after := pts[k + 1].lerp(pts[mini(k + 2, pts.size() - 1)], part / 3.0)
			var t := after - before
			var side := Vector3(t.z, 0, -t.x).normalized()
			for s: float in [-1.0, 0.0, 1.0]:
				var q := p + side * half * s
				var ground := _surface_height(island, q.x, q.z)
				q.y = maxf(p.y, ground + 0.12) if s == 0.0 else minf(p.y, maxf(ground - 0.1, -0.1))
				out.append(q)
	return out


## Hauteur exacte des triangles affichés (diagonale 10-01).
static func _surface_height(island: IslandData, x: float, z: float) -> float:
	var n := IslandData.N
	var fx := clampf((x + IslandData.HALF) / IslandData.CELL, 0.0, n - 1.001)
	var fz := clampf((z + IslandData.HALF) / IslandData.CELL, 0.0, n - 1.001)
	var i := int(fz) * n + int(fx)
	var tx := fx - int(fx)
	var tz := fz - int(fz)
	var h := island.heights
	if tx + tz <= 1.0:
		return h[i] + (h[i + 1] - h[i]) * tx + (h[i + n] - h[i]) * tz
	return h[i + n + 1] + (h[i + n] - h[i + n + 1]) * (1.0 - tx) + (h[i + 1] - h[i + n + 1]) * (1.0 - tz)


# --- Piles de pont -----------------------------------------------------------

## Une nappe d'écume par pile qui trempe : contour et sillage vers l'aval, en un seul maillage.
func _build_wakes(data: IslandData) -> void:
	var wakes := wake_triangles(data)
	var points: PackedVector3Array = wakes.points
	if points.is_empty():
		return
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	for k in points.size():
		st.set_normal(Vector3.UP)
		st.set_uv(wakes.uvs[k])
		st.set_uv2(Vector2(Settings.PIER_HALF, wakes.half_length))
		st.add_vertex(points[k])
	var material := ShaderMaterial.new()
	material.shader = WakeShader
	material.render_priority = 1
	Decor.dress(material, Decor.BLADES)
	for key: String in Settings.WAKE:
		material.set_shader_parameter(key, Settings.WAKE[key])
	material.set_shader_parameter("trail_length", Settings.WAKE_DOWN)
	_materials.append(material)
	var mesh := st.commit()
	mesh.surface_set_material(0, material)
	_add(mesh, "Sillages")


## Les triangles de l'écume : « points » (trois par triangle), « uvs » (travers, aval) et
## « half_length » (demi-longueur d'une pile). La nappe est découpée en petites cases dont
## chaque sommet est posé sur le ruban de la rivière ; là où le sol sort de l'eau, où le
## ruban s'arrête ou se casse, et près du tablier, il n'y a pas d'écume.
static func wake_triangles(data: IslandData) -> Dictionary:
	var points := PackedVector3Array()
	var uvs := PackedVector2Array()
	var half_length := IslandData.BRIDGE_HALF_WIDTH - 0.2
	var reach := Settings.PIER_HALF + Settings.WAKE_SIDE
	var front := -half_length - Settings.WAKE_UP
	var back := half_length + Settings.WAKE_DOWN
	var columns := ceili(reach * 2.0 / Settings.WAKE_CELL)
	var rows := ceili((back - front) / Settings.WAKE_CELL)
	var ribbons: Array[PackedVector3Array] = []
	for river: Dictionary in data.rivers:
		ribbons.append(river_ribbon(data, river))
	for bridge: Dictionary in data.bridges:
		var xf := Transform3D(Basis(Vector3.UP, bridge.rot), bridge.pos)
		var flow := _flow_at(data, bridge.pos)
		# Les piles sont des voiles dans le sens du courant (axe z du pont).
		var down := xf.basis.z
		if down.x * flow.x + down.z * flow.z < 0.0:
			down = -down
		var side := xf.basis.x
		var near := _triangles_near(ribbons, bridge.pos, float(bridge.length) * 0.5 + back + reach)
		var ceiling: float = bridge.pos.y - Settings.WAKE_UNDER_DECK
		for end: float in [-1.0, 1.0]:
			var at: Vector3 = xf * Vector3(end * float(bridge.length) * 0.5 * Settings.PIER_AT, 0, 0)
			var grid: Array[Vector3] = []
			var grid_uv: Array[Vector2] = []
			for r in rows + 1:
				for c in columns + 1:
					var q := Vector2(lerpf(-reach, reach, c / float(columns)), lerpf(front, back, r / float(rows)))
					var p := at + side * q.x + down * q.y
					p.y = _wake_height(data, near, p.x, p.z, ceiling)
					grid.append(p)
					grid_uv.append(q)
			for r in rows:
				for c in columns:
					var i := r * (columns + 1) + c
					for tri: Array in [[i, i + 1, i + columns + 2], [i, i + columns + 2, i + columns + 1]]:
						if _wake_fits(data, near, ceiling, grid[tri[0]], grid[tri[1]], grid[tri[2]]):
							for k: int in tri:
								points.append(grid[k])
								uvs.append(grid_uv[k])
	return {"points": points, "uvs": uvs, "half_length": half_length}


## Hauteur de l'écume en (x, z), ou -INF s'il n'y a pas d'eau libre à cet endroit.
static func _wake_height(data: IslandData, triangles: PackedVector3Array, x: float, z: float,
		ceiling: float) -> float:
	var water := surface_at(triangles, x, z)
	if water - _surface_height(data, x, z) < Settings.WAKE_MIN_DEPTH or water > ceiling:
		return -INF
	return water + WAKE_LIFT


## Le triangle reste posé sur l'eau : ses milieux sont vérifiés comme ses sommets.
static func _wake_fits(data: IslandData, triangles: PackedVector3Array, ceiling: float,
		a: Vector3, b: Vector3, c: Vector3) -> bool:
	if a.y == -INF or b.y == -INF or c.y == -INF:
		return false
	for p: Vector3 in [(a + b) * 0.5, (b + c) * 0.5, (c + a) * 0.5, (a + b + c) / 3.0]:
		if absf(_wake_height(data, triangles, p.x, p.z, ceiling) - p.y) > Settings.WAKE_TOLERANCE:
			return false
	return true


## Les triangles des rubans (trois points chacun) à moins de « radius » de p.
static func _triangles_near(ribbons: Array[PackedVector3Array], p: Vector3, radius: float) -> PackedVector3Array:
	var out := PackedVector3Array()
	for ribbon in ribbons:
		@warning_ignore("integer_division")
		for k in ribbon.size() / 3 - 1:
			var middle := ribbon[k * 3 + 1]
			if Vector2(middle.x - p.x, middle.z - p.z).length() > radius + 8.0:
				continue
			for s in 2:
				var a := k * 3 + s
				out.append_array([ribbon[a], ribbon[a + 3], ribbon[a + 4], ribbon[a], ribbon[a + 4], ribbon[a + 1]])
	return out


## Surface affichée de la rivière en (x, z) : le plus haut des triangles qui couvrent le
## point, -INF hors de l'eau.
static func surface_at(triangles: PackedVector3Array, x: float, z: float) -> float:
	var best := -INF
	var p := Vector2(x, z)
	for k in range(0, triangles.size(), 3):
		var a := Vector2(triangles[k].x, triangles[k].z)
		var ab := Vector2(triangles[k + 1].x, triangles[k + 1].z) - a
		var ac := Vector2(triangles[k + 2].x, triangles[k + 2].z) - a
		var area := ab.cross(ac)
		if absf(area) < 0.000001:
			continue
		var u := (p - a).cross(ac) / area
		var w := ab.cross(p - a) / area
		if u < -0.001 or w < -0.001 or u + w > 1.001:
			continue
		best = maxf(best, triangles[k].y + (triangles[k + 1].y - triangles[k].y) * u
				+ (triangles[k + 2].y - triangles[k].y) * w)
	return best


## Courant au plus près de p : (x, pente vers l'aval, z).
static func _flow_at(data: IslandData, p: Vector3) -> Vector3:
	var best := INF
	var flow := Vector3(0, 0, 1)
	for river: Dictionary in data.rivers:
		var line: PackedVector3Array = river.points
		for k in line.size() - 1:
			var d := Vector2(line[k].x - p.x, line[k].z - p.z).length_squared()
			if d < best:
				best = d
				var t := line[k + 1] - line[k]
				var run := maxf(Vector2(t.x, t.z).length(), 0.01)
				flow = Vector3(t.x / run, t.y / run, t.z / run)
	return flow
