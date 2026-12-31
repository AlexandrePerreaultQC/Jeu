extends RefCounted
## Ce qu'un bâtiment reçoit de modèles choisis (prop_looks.gd) : ses meubles, la lanterne de sa porte, les barres où l'on
## attache les chevaux, le brasero du château. Les règles ne connaissent d'un meuble que sa boîte (BuildingPlan) : son
## modèle l'emplit, tourné vers la pièce, répété s'il y a la place de plusieurs. Rien ici ne pose de nœud : island_view.gd
## les dessine, light_plan.gd allume leurs feux.
##
## Interface : drawn(kind) ; furniture(plan, item, style), outside(b, plan, style), pile(ramp, style) et brazier(b) rendent des
## [modèle, place], dans le repère du bâtiment ; hood(plan) dit jusqu'où monte la hotte de l'âtre.

const Styles := preload("res://src/world/island_styles.gd")
const HomeCatalog := preload("res://src/world/home_catalog.gd")
const CratePlan := preload("res://src/world/crate_plan.gd")
const StableCatalog := preload("res://src/world/stable_catalog.gd")
const PropLooks := preload("res://src/view/prop_looks.gd")
const PropModel := preload("res://src/view/prop_model.gd")

## Taille du modèle de chaque sorte (m) : x le long du mur, y, z vers la pièce.
## back : son origine est contre le mur, sinon en son milieu ; bed : sa longueur part du mur, chevet contre lui ;
## tall : ce qu'il occupe de haut (une hotte), à garder sous le plafond.
const MODELS := {
	"bed": {"size": Vector3(1.1, 0.55, 2.1), "back": true, "bed": true},
	"table": {"size": Vector3(1.4, 0.75, 0.9)},
	"bench": {"size": Vector3(1.4, 0.45, 0.35)},
	"shelf": {"size": Vector3(1.8, 1.9, 0.45), "back": true},
	"hearth": {"size": Vector3(1.5, 1.3, 0.8), "back": true, "tall": 3.07},
	"barrel": {"size": Vector3(0.7, 0.9, 0.7)},
	"crate": {"size": Vector3(0.9, 0.8, 0.9)},
	"trough": {"size": Vector3(1.84, 0.6, 0.6)},
	"counter": {"size": Vector3(3.4, 1.05, 0.6)},
	"stage": {"size": Vector3(3.4, 0.25, 1.4), "back": true, "tall": 2.8},
	"partition": {"size": Vector3(0.12, 1.4, 1.6), "back": true, "bed": true},
	"litter": {"size": Vector3(1.5, 0.35, 0.8), "back": true},
	"bales": {"size": Vector3(1.6, 0.6, 0.8), "back": true},
	"heap": {"size": Vector3(1.1, 1.0, 1.1)},
}
const STRETCH := 1.4    ## au-delà de cet étirement, le meuble se répète
const SLAB := 0.2       ## épaisseur du plafond (m)
## La lanterne : sa flamme est à cette distance du bord de la porte et sous son linteau (m).
const LANTERN := Vector2(0.32, 0.25)
const BRAZIER := 0.87   ## largeur du modèle du brasero (m) : agrandi jusqu'à emplir la boîte de celui du château


## Cette sorte de meuble a-t-elle un modèle ? Sinon home_mesh.gd la dessine.
static func drawn(kind: String) -> bool:
	return PropLooks.FURNITURE.has(kind)


## Ce qui se meuble dans ce bâtiment : les meubles du plan, et l'estrade d'une salle.
static func items(plan: Dictionary) -> Array[Dictionary]:
	var out: Array[Dictionary] = []
	out.assign(plan.furniture + plan.above)
	if plan.has("stage"): # toujours contre le mur du fond
		out.append({"kind": "stage", "box": plan.stage, "front": Vector3(0, 0, 1)})
	return out


static func furniture(plan: Dictionary, item: Dictionary, style: int) -> Array[Array]:
	var out: Array[Array] = []
	var model: Dictionary = MODELS[item.kind]
	var box: AABB = item.box
	var front := _head(plan, box) if model.has("bed") else item.front as Vector3
	var along := Vector3.UP.cross(front)
	var wide := absf(along.dot(box.size))
	var deep := absf(front.dot(box.size))
	var size: Vector3 = model.size
	var count := maxi(ceili(wide / (size.x * STRETCH)), 1)
	var scale := Vector3(wide / count / size.x, _height(plan, box, model), deep / size.z)
	var foot := box.get_center()
	foot.y = box.position.y
	if model.has("back"):
		foot -= front * deep * 0.5
	for k in count:
		var at := foot + along * wide * ((k + 0.5) / count - 0.5)
		out.append([PropLooks.of(item.kind, style), Transform3D(Basis(along, Vector3.UP, front).scaled_local(scale), at)])
	return out


## Son étirement en hauteur : celui de sa boîte, moins si la hotte toucherait le plafond.
static func _height(plan: Dictionary, box: AABB, model: Dictionary) -> float:
	var scale := box.size.y / float(model.size.y)
	return minf(scale, (float(plan.split) - SLAB - box.position.y) / float(model.tall)) if model.has("tall") else scale


## Le haut de la hotte (m), d'où part le conduit de la cheminée (world/home_mesh.gd).
static func hood(plan: Dictionary) -> float:
	for item: Dictionary in plan.furniture:
		if item.kind == "hearth":
			return item.box.position.y + float(MODELS.hearth.tall) * _height(plan, item.box, MODELS.hearth)
	return 0.0


## Un lit part du mur le plus proche d'un de ses bouts.
static func _head(plan: Dictionary, box: AABB) -> Vector3:
	var middle := box.get_center()
	var way := Vector3(1, 0, 0) if box.size.x > box.size.z else Vector3(0, 0, 1)
	for wing: Dictionary in plan.wings:
		var room: Rect2 = wing.rect
		if room.has_point(Vector2(middle.x, middle.z)):
			var centre := Vector3(room.get_center().x, 0, room.get_center().y)
			return -way if way.dot(middle - centre) > 0.0 else way
	return way


## Ce qui se pose devant ses murs. Les lieux à ciel ouvert n'ont pas de porte ; un modèle d'un seul tenant
## (site_model.gd) a déjà ses lanternes.
static func outside(b: Dictionary, plan: Dictionary, style: int) -> Array[Array]:
	var out: Array[Array] = []
	var spec := HomeCatalog.style_of(b)
	if plan.get("open", false) or spec.get("made", false):
		return out
	if spec.get("lamp", true):
		out.append(_lantern(plan, style))
	if spec.get("hitch", false):
		for spot: Vector2 in StableCatalog.HITCH:
			out.append([PropLooks.of("hitch", style), Transform3D(Basis.IDENTITY, Vector3(spot.x, 0, spot.y))])
	return out


## Les caisses empilées contre la maison, pour monter sur son toit (world/crate_plan.gd).
static func pile(ramp: Dictionary, style: int) -> Array[Array]:
	var out: Array[Array] = []
	var size: Vector3 = MODELS.crate.size
	for crate: Dictionary in CratePlan.pile(ramp):
		var box: AABB = crate.box
		var turn := Basis(Vector3.UP, crate.turn * PI * 0.5)
		var wide := (turn.inverse() * box.size).abs()
		out.append([PropLooks.of("crate", style), Transform3D(turn.scaled_local(wide / size), box.get_center() - Vector3.UP * box.size.y * 0.5)])
	return out


static func brazier(b: Dictionary) -> Array:
	return [PropLooks.of("brazier", Styles.CASTLE), Transform3D(Basis.from_scale(Vector3.ONE * float(b.size.x) / BRAZIER), Vector3.ZERO)]


## La lanterne à droite de la porte, accrochée au mur : sa flamme garde sa place d'une famille à l'autre.
static func _lantern(plan: Dictionary, style: int) -> Array:
	var name := PropLooks.of("lantern", style)
	var flame: Array = PropModel.fires(name).halos[0]
	return [name, Transform3D(Basis.IDENTITY, Vector3(float(plan.door_x) + float(plan.door_w) * 0.5 + LANTERN.x - flame[0],
			float(plan.door_h) - LANTERN.y - flame[1], plan.door_z))]
