extends RefCounted
## Les feux d'un lieu au modèle d'un seul tenant, dessinés d'un coup : ses flammes (site_view.gd) et, pour une
## pièce à part (site_part.gd), ses halos et ses lueurs au sol, qui ne suivent pas l'heure. Les listes sont celles
## du modèle : SiteModel.fires().
##
## Interface : flames(parent, list), halos(parent, list), pools(parent, list, places).

const LightSettings := preload("res://src/view/light_settings.gd")
const LightPlan := preload("res://src/view/light_plan.gd")
const Settings := preload("res://src/view/site_settings.gd")
const FireShader := preload("res://shaders/site_fire.gdshader")
const HaloShader := preload("res://shaders/light_halo.gdshader")
const SurfaceShader := preload("res://shaders/light_surface.gdshader")

const CELL := 48.0          ## les feux d'un même carré ne font qu'un objet (m)

static var _paints := {}    ## une matière par sorte, pour tous


## Un objet par carré de CELL mètres où il y a du feu. list : [x, y, z, taille, 1 s'il est bleu].
static func flames(parent: Node3D, list: Array) -> Array[MultiMeshInstance3D]:
	var cells := {}
	for f: Array in list:
		var seed_value := fposmod(float(f[0]) * 1.7 + float(f[2]) * 2.3, 40.0)
		cells.get_or_add(Vector2i(floori(f[0] / CELL), floori(f[2] / CELL)), []).append([Transform3D(Basis.IDENTITY, _at(f)),
				Color.WHITE, Color(f[3], seed_value, f[4] if f.size() > 4 else 0.0, 0.0)])
	var made: Array[MultiMeshInstance3D] = []
	for items: Array in cells.values():
		var node := _many(parent, "feu", FireShader, 1.0, items)
		node.visibility_range_end = float(Settings.FLAME.reach) + CELL * 0.7
		node.extra_cull_margin = float(Settings.FLAME.high) * 2.0 # son shader le dresse et le tourne
		made.append(node)
	return made


## list : [x, y, z, couleur, rayon].
static func halos(parent: Node3D, list: Array) -> Array[MultiMeshInstance3D]:
	var made: Array[MultiMeshInstance3D] = []
	var items := []
	for h: Array in list:
		items.append([Transform3D(Basis.from_scale(Vector3.ONE * float(h[4])), _at(h)),
				Color(Color(String(h[3])), LightSettings.HALOS.site.color.a), _always(h, LightSettings.HALOS.site.flicker)])
	if not items.is_empty():
		made.append(_many(parent, "halo", HaloShader, 2.0, items))
	return made


## list : [x, y, z, couleur, rayon, force] ; places : où se pose chacune dans parent (repère à plat, z vers le haut).
static func pools(parent: Node3D, list: Array, places: Array[Transform3D]) -> Array[MultiMeshInstance3D]:
	var made: Array[MultiMeshInstance3D] = []
	var items := []
	for k in list.size():
		var p: Array = list[k]
		items.append([places[k].scaled_local(Vector3.ONE * float(p[4])), Color(Color(String(p[3])), p[5]), _always(p, LightSettings.POOLS.site.flicker)])
	if not items.is_empty():
		made.append(_many(parent, "lueur", SurfaceShader, 2.0, items))
	return made


static func _at(f: Array) -> Vector3:
	return Vector3(f[0], f[1], f[2])


## À toute heure, vacillant à son propre pas.
static func _always(f: Array, flicker: float) -> Color:
	return Color(LightPlan.ALWAYS.x, LightPlan.ALWAYS.y, fposmod(float(f[0]) + float(f[2]) * 1.7, TAU), flicker)


static func _many(parent: Node3D, sort: String, shader: Shader, side: float, items: Array) -> MultiMeshInstance3D:
	if not _paints.has(sort):
		var paint := ShaderMaterial.new()
		paint.shader = shader
		paint.render_priority = 2 if sort == "feu" else 0
		_paints[sort] = paint
	var quad := QuadMesh.new()
	quad.size = Vector2.ONE * side
	var many := MultiMesh.new()
	many.transform_format = MultiMesh.TRANSFORM_3D
	many.use_colors = true
	many.use_custom_data = true
	many.mesh = quad
	many.instance_count = items.size()
	for k in items.size():
		many.set_instance_transform(k, items[k][0])
		many.set_instance_color(k, items[k][1])
		many.set_instance_custom_data(k, items[k][2])
	var node := MultiMeshInstance3D.new()
	node.multimesh = many
	node.material_override = _paints[sort]
	node.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	parent.add_child(node)
	return node
