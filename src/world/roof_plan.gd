extends RefCounted
## Toits praticables : les pans à deux pentes des maisons, débords compris, tels qu'on les
## voit. Une seule description pour le sol de la simulation (decks.gd), les flèches
## (homes.gd) et la collision (island_view.gd). Repère du bâtiment. Aucun nœud de scène.

const HomeCatalog := preload("res://src/world/home_catalog.gd")


const SURFACE := "wood" ## bruit de pas sur un toit (clé de SoundCatalog.STEP_SURFACES)

## Conduit de l'âtre qui traverse le toit, et son chapeau : mêmes boîtes pour le dessin
## (home_mesh.gd) et la collision (deck_plan.gd).
const CHIMNEY := {
	"half": 0.38,       ## demi-largeur du conduit
	"over": 0.7,        ## dépassement au-dessus du faîte
	"cap": 0.16,        ## épaisseur du chapeau
	"cap_over": 0.08,   ## débord du chapeau
}


## [conduit, chapeau] d'après le plan du bâtiment (building_plan.gd) et la hauteur de ses
## murs ; vide sans âtre.
static func chimney(plan: Dictionary, height: float) -> Array[AABB]:
	var out: Array[AABB] = []
	for item: Dictionary in plan.furniture:
		if item.kind != "hearth":
			continue
		var box: AABB = item.box
		var c: Vector3 = plan.hearth
		var r: float = CHIMNEY.half
		var over: float = CHIMNEY.cap_over
		var top: float = height + float(plan.rise) + float(CHIMNEY.over)
		var at := Vector3(box.position.x + r, 0, c.z) if plan.hearth_side == 3 \
				else Vector3(c.x, 0, box.position.z + r)
		out.append(AABB(at + Vector3(-r, box.end.y, -r), Vector3(r * 2.0, top - box.end.y, r * 2.0)))
		out.append(AABB(at + Vector3(-r - over, top, -r - over),
				Vector3((r + over) * 2.0, CHIMNEY.cap, (r + over) * 2.0)))
	return out


## [{hx, hz : demi-emprise débords compris ; wx, wz : celle des murs ; ridge : hauteur du
## faîte ; slope : descente par mètre vers l'avant ou l'arrière}]. Vide sans toit.
## Un bâtiment à plusieurs toits en rendrait plusieurs.
static func panes(b: Dictionary) -> Array[Dictionary]:
	var out: Array[Dictionary] = []
	var style: Dictionary = HomeCatalog.HOMES.get(b.kind, {})
	if not style.has("roof"):
		return out
	var s: Vector3 = b.size
	var over: float = style.overhang
	var rise: float = s.z * 0.5 * float(style.roof)
	out.append({"hx": s.x * 0.5 + over, "hz": s.z * 0.5 + over, "wx": s.x * 0.5, "wz": s.z * 0.5,
			"ridge": s.y + rise, "slope": float(style.roof)})
	return out


static func height(pane: Dictionary, z: float) -> float:
	return float(pane.ridge) - float(pane.slope) * absf(z)


## Hauteur du bord du toit, au bout du débord.
static func eave(pane: Dictionary) -> float:
	return height(pane, pane.hz)
