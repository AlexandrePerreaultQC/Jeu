extends Node3D
## Les zones d'attaque annoncées au sol (boss_moves.zones_for), pour tout boss : la vue
## du boss appelle show_zones, le reste se fait tout seul.

const Moves := preload("res://src/creatures/boss_catalog.gd")
const MeshBuilder := preload("res://src/world/mesh_builder.gd")
const LootView := preload("res://src/view/loot_view.gd")

const WARN := Color(1.0, 0.16, 0.08, 0.22)
const FILL := Color(1.0, 0.24, 0.08, 0.36)
const FLASH := Color(1.0, 0.78, 0.35, 0.7)
const FLASH_SECONDS := 0.3
const FALL_SECONDS := 0.45   ## durée de la chute d'un rocher, d'une braise ou d'un javelot
const FALL_HEIGHT := 14.0
const CELL := 1.0            ## pas du maillage qui épouse le sol
const FILL_STEPS := 20       ## le remplissage est redessiné tant de fois pendant l'annonce
const ON_FLOOR := 0.3        ## zone posée plus haut que le relief : un plancher, elle reste plate

## Le relief de l'île (IslandData), posé par creatures_view.gd : sans lui les zones sont plates.
static var island: RefCounted

var _zones: Array[Dictionary] = [] ## {root, fill, line, falls, left, flash}


func busy() -> bool:
	return not _zones.is_empty()


func clear() -> void:
	for zone in _zones:
		zone.root.queue_free()
	_zones.clear()


func show_zones(move: String, zones: Array, seconds: float) -> void:
	var falls: String = Moves.MOVES[move].get("falls", "")
	for zone: Dictionary in zones:
		var root := Node3D.new()
		root.top_level = true
		add_child(root)
		var dir: Vector2 = zone.dir
		root.position = (zone.pos as Vector3) + Vector3.UP * 0.12
		root.rotation.y = atan2(-dir.x, -dir.y)
		var outline := _flat_mesh(zone, WARN)
		var fill := _flat_mesh(zone, FILL, 1.0 / FILL_STEPS)
		fill.position.y = 0.03
		root.add_child(outline)
		root.add_child(fill)
		var thing: MeshInstance3D = null
		if falls != "":
			thing = _falling(falls, float(zone.radius))
			root.add_child(thing)
		var due := seconds + float(zone.get("delay", 0.0)) # les vagues se remplissent à leur tour
		_zones.append({"root": root, "fill": fill, "outline": outline, "falls": thing, "left": due,
				"total": due, "flash": 0.0, "zone": zone, "step": 1})


func _process(delta: float) -> void:
	_animate_zones(delta)


func _animate_zones(delta: float) -> void:
	for zone: Dictionary in _zones.duplicate():
		if zone.flash > 0.0:
			zone.flash -= delta
			if zone.flash <= 0.0:
				zone.root.queue_free()
				_zones.erase(zone)
			continue
		zone.left -= delta
		var k := clampf(1.0 - float(zone.left) / float(zone.total), 0.02, 1.0)
		var fill: MeshInstance3D = zone.fill
		_grow(zone, k)
		var thing: MeshInstance3D = zone.falls
		if thing != null:
			thing.visible = zone.left < FALL_SECONDS
			thing.position.y = maxf(float(zone.left) / FALL_SECONDS, 0.0) * FALL_HEIGHT
		if zone.left <= 0.0:
			zone.flash = FLASH_SECONDS
			_grow(zone, 1.0)
			(fill.mesh.surface_get_material(0) as StandardMaterial3D).albedo_color = FLASH
			zone.outline.visible = false


static func _paint(color: Color) -> StandardMaterial3D:
	var mat := StandardMaterial3D.new()
	mat.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	mat.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	mat.cull_mode = BaseMaterial3D.CULL_DISABLED
	mat.albedo_color = color
	return mat


static func _grow(entry: Dictionary, share: float) -> void:
	var step := ceili(share * FILL_STEPS)
	if step == entry.step:
		return
	entry.step = step
	var fill: MeshInstance3D = entry.fill
	var fresh := _flat_mesh(entry.zone, FILL, float(step) / FILL_STEPS)
	fill.mesh = fresh.mesh
	fresh.free()


## La zone au sol, origine au point de départ, pointée vers -Z, réduite à « share » (le
## remplissage). Chaque point est posé sur le relief : sur une pente, à plat, la zone
## s'enfonçait d'un côté et semblait ailleurs que là où elle touche.
static func _flat_mesh(zone: Dictionary, color: Color, share := 1.0) -> MeshInstance3D:
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	st.set_material(_paint(color))
	if zone.shape == "line":
		var w: float = zone.width * 0.5
		var far: float = zone.length * share
		var across := maxi(ceili(zone.width / CELL), 1)
		var along := maxi(ceili(far / CELL), 1)
		for i in across:
			for j in along:
				_quad(st, zone, func(u: float, v: float) -> Vector2:
						return Vector2(lerpf(-w, w, (i + u) / across), -far * (j + v) / along))
	else:
		var half: float = deg_to_rad(zone.angle) if zone.shape == "cone" else PI
		var outer: float = zone.radius * share
		var inner: float = zone.inner * share
		_sector(st, zone, -half, half, inner, outer)
		if zone.shape == "cone" and half < PI: # tout près, il touche aussi derrière et sur les côtés
			_sector(st, zone, half, TAU - half, 0.0, minf(Moves.CONE_NEAR, outer))
	var node := MeshInstance3D.new()
	node.mesh = st.commit()
	node.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	return node


static func _sector(st: SurfaceTool, zone: Dictionary, from: float, to: float, inner: float,
		outer: float) -> void:
	var turns := maxi(ceili(32.0 * (to - from) / TAU), 4)
	var rings := maxi(ceili((outer - inner) / CELL), 1)
	for k in turns:
		for r in rings:
			_quad(st, zone, func(u: float, v: float) -> Vector2:
					var a := lerpf(from, to, (k + u) / turns)
					return Vector2(sin(a), -cos(a)) * lerpf(inner, outer, (r + v) / rings))


## Un carreau : « at » donne le point local (x, z) aux coins (0 ou 1, 0 ou 1).
static func _quad(st: SurfaceTool, zone: Dictionary, at: Callable) -> void:
	for corner: Vector2 in [Vector2(0, 0), Vector2(1, 0), Vector2(1, 1), Vector2(0, 0),
			Vector2(1, 1), Vector2(0, 1)]:
		var p: Vector2 = at.call(corner.x, corner.y)
		st.add_vertex(Vector3(p.x, _rise(zone, p), p.y))


## De combien le sol monte ou descend, en ce point local, par rapport à l'origine de la zone.
static func _rise(zone: Dictionary, p: Vector2) -> float:
	if island == null:
		return 0.0
	var origin: Vector3 = zone.pos
	if origin.y - float(island.call("height_at", origin.x, origin.z)) > ON_FLOOR:
		return 0.0
	var dir: Vector2 = zone.dir
	var at := Vector2(origin.x, origin.z) - dir * p.y + Vector2(-dir.y, dir.x) * p.x
	return float(island.call("height_at", at.x, at.y)) - origin.y


func _falling(what: String, radius: float) -> MeshInstance3D:
	var mb := MeshBuilder.new()
	match what:
		"rock":
			mb.blob(Vector3(0, radius * 0.35, 0), Vector3.ONE * radius * 0.45, Color(0.38, 0.36, 0.34))
		"fire":
			mb.blob(Vector3(0, 0.8, 0), Vector3(0.7, 0.9, 0.7), Color(1.0, 0.45, 0.05))
			mb.blob(Vector3(0, 1.8, 0), Vector3(0.4, 0.7, 0.4), Color(1.0, 0.8, 0.2))
		"frost": # un glaçon du Dragon de brume
			mb.cone(Transform3D.IDENTITY, Vector3(0, 0.0, 0), 0.0, 0.34, 1.9, 6, Color(0.72, 0.9, 1.0))
		"spear":
			mb.box(Transform3D.IDENTITY, Vector3(-0.05, 0.3, -0.05), Vector3(0.05, 3.0, 0.05), LootView.WOOD)
			mb.cone(Transform3D.IDENTITY, Vector3(0, 0.0, 0), 0.0, 0.16, 0.4, 6, LootView.STEEL)
	var node := MeshInstance3D.new()
	node.mesh = mb.mesh(LootView.material())
	node.visible = false
	return node
