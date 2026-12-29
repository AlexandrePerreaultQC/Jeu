extends RefCounted
## Le sol exact de la montagne du dragon, tous les 50 cm : la corniche nette jusqu'au bord, les marches,
## la placette, le dessus des rochers. La grille de l'île, tous les 4 m, y est trop grossière. Relevé sur
## les modèles par tools/concepts/ia/lieux/plan_montagne.py ; au bord, il rejoint la grille.

const FILE := "res://assets/decor/lieux/sol_%s.res"
const NONE := -900.0 ## pas de sol exact ici : c'est la grille de l'île qui parle

var box: Rect2            ## ce qu'il couvre, sur l'île
var frame: Transform3D    ## du repère de la montagne à l'île (dragon_plan.gd)
var first: Vector2        ## premier point, dans le repère de la montagne
var step: float
var wide: int
var deep: int
var heights: PackedFloat32Array ## sous le plateau ; sous NONE : aucun sol exact

var _cos: int ## le quart de tour
var _sin: int


## peak : clé de PEAKS (dragon_layouts.gd) ; at : le milieu de son plateau, tourné d'un nombre entier de quarts de tour.
func _init(peak: String, at: Transform3D) -> void:
	var file: Resource = load(FILE % peak)
	first = file.get_meta("first")
	step = file.get_meta("step")
	wide = file.get_meta("wide")
	heights = file.get_meta("heights")
	@warning_ignore("integer_division")
	deep = heights.size() / wide
	frame = at
	_cos = roundi(at.basis.x.x)
	_sin = roundi(at.basis.z.x)
	var far := first + Vector2(wide - 1, deep - 1) * step
	var a := at * Vector3(first.x, 0.0, first.y)
	var b := at * Vector3(far.x, 0.0, far.y)
	box = Rect2(a.x, a.z, 0.0, 0.0).expand(Vector2(b.x, b.z))


## Y a-t-il un sol exact tout autour de ce point ? Faux sur le bord, où il rejoint la grille.
func within(x: float, z: float) -> bool:
	for side: Vector2 in [Vector2(1, 1), Vector2(-1, 1), Vector2(1, -1), Vector2(-1, -1)]:
		var p := Vector2(x, z) + side * step * 0.5
		if not box.has_point(p) or height_at(p.x, p.y) <= NONE:
			return false
	return true


## Ce sol pour la physique : un carré de side() points de côté, percé (NAN) là où il n'y en a pas.
func solid_heights() -> PackedFloat32Array:
	var out := PackedFloat32Array()
	for iz in side():
		for ix in side():
			var h := heights[iz * wide + ix] if ix < wide and iz < deep else NONE - 1.0
			out.append(h if h > NONE else NAN)
	return out


func side() -> int:
	return maxi(wide, deep)


## Le milieu de ce carré, dans l'île.
func centre() -> Transform3D:
	var half := (side() - 1) * step * 0.5
	return frame * Transform3D(Basis.IDENTITY, Vector3(first.x + half, 0.0, first.y + half))


## Lissée, comme IslandData.height_at ; pas plus que NONE s'il n'y a pas de sol exact ici.
func height_at(x: float, z: float) -> float:
	var dx := x - frame.origin.x
	var dz := z - frame.origin.z
	var fx := (dx * _cos - dz * _sin - first.x) / step
	var fz := (dx * _sin + dz * _cos - first.y) / step
	var i := clampi(int(fz), 0, deep - 2) * wide + clampi(int(fx), 0, wide - 2)
	var h00 := heights[i]
	var h10 := heights[i + 1]
	var h01 := heights[i + wide]
	var h11 := heights[i + wide + 1]
	if h00 < NONE or h10 < NONE or h01 < NONE or h11 < NONE:
		return NONE
	return frame.origin.y + lerpf(lerpf(h00, h10, fx - int(fx)), lerpf(h01, h11, fx - int(fx)), fz - int(fz))


## Telle que la physique la voit (deux triangles par carreau), comme IslandData.surface_at.
func surface_at(x: float, z: float) -> float:
	var dx := x - frame.origin.x
	var dz := z - frame.origin.z
	var fx := (dx * _cos - dz * _sin - first.x) / step
	var fz := (dx * _sin + dz * _cos - first.y) / step
	var i := clampi(int(fz), 0, deep - 2) * wide + clampi(int(fx), 0, wide - 2)
	var h00 := heights[i]
	var h10 := heights[i + 1]
	var h01 := heights[i + wide]
	var h11 := heights[i + wide + 1]
	if h00 < NONE or h10 < NONE or h01 < NONE or h11 < NONE:
		return NONE
	var tx := fx - int(fx)
	var tz := fz - int(fz)
	if tx + tz <= 1.0:
		return frame.origin.y + h00 + (h10 - h00) * tx + (h01 - h00) * tz
	return frame.origin.y + h11 + (h01 - h11) * (1.0 - tx) + (h10 - h11) * (1.0 - tz)
