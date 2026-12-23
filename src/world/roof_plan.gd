extends RefCounted
## Toits praticables : les pans à deux pentes des maisons, débords compris, tels qu'on les
## voit. Une seule description pour le sol de la simulation (decks.gd), les flèches
## (homes.gd) et la collision (island_view.gd). Repère du bâtiment. Aucun nœud de scène.

const HomeCatalog := preload("res://src/world/home_catalog.gd")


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
