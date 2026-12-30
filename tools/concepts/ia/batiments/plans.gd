extends SceneTree
## Écrit les plans des maisons du jeu (building_plan.gd, deck_plan.gd) pour l'atelier qui les bâtit (maisons.py) :
## murs, portes, fenêtres, toits, cheminée, escalier et meubles, aux mesures de la simulation.
## godot --headless --path . -s tools/concepts/ia/batiments/plans.gd -- --out=<fichier.json> [--kinds=hut,house…]
## Sans --kinds : toutes les maisons qui ont un toit.

const HomeCatalog := preload("res://src/world/home_catalog.gd")
const BuildingPlan := preload("res://src/world/building_plan.gd")
const HomeFamilies := preload("res://src/world/home_families.gd")
const RoofPlan := preload("res://src/world/roof_plan.gd")
const DeckPlan := preload("res://src/world/deck_plan.gd")


func _init() -> void:
	var path := ""
	var kinds := PackedStringArray()
	for arg in OS.get_cmdline_user_args():
		if arg.begins_with("--out="):
			path = arg.trim_prefix("--out=")
		elif arg.begins_with("--kinds="):
			kinds = arg.trim_prefix("--kinds=").split(",")
	var out := {}
	for kind: String in HomeCatalog.HOMES:
		var spec: Dictionary = HomeCatalog.HOMES[kind]
		if spec.has("roof") and not spec.get("made", false) and (kinds.is_empty() or kind in kinds):
			for family: int in HomeFamilies.LOOKS:
				out["%s_%d" % [kind, family]] = _plan(kind, spec, HomeFamilies.look(kind, family))
	var file := FileAccess.open(path, FileAccess.WRITE)
	file.store_string(JSON.stringify(_plain(out), " "))
	file.close()
	print("%d plans dans %s" % [out.size(), path])
	quit()


func _plan(kind: String, spec: Dictionary, look: Dictionary) -> Dictionary:
	var b := {"kind": kind, "size": (spec.size_min + spec.size_max) * 0.5, "tint": 0.5, "look": look}
	var plan := BuildingPlan.make(b)
	var decks := DeckPlan.make(b)
	var out := {"size": b.size, "floor": BuildingPlan.FLOOR, "chimney": RoofPlan.chimney(plan, b.size.y), "post": spec.post, "thick": HomeCatalog.style_of(b).get("thick", 0.0), "parts": HomeFamilies.parts(b),
			"decks": {"floors": decks.get("floors", []), "ramps": decks.get("ramps", []), "rails": decks.get("rails", [])}}
	for key: String in ["door_x", "door_z", "door_w", "door_h", "wall", "split", "rise", "overhang", "hearth_side", "wings", "faces", "roof",
			"gables", "ridges", "furniture", "above", "stage"]:
		if plan.has(key):
			out[key] = plan[key]
	return out


## Les mêmes valeurs en listes de nombres : un rectangle devient [x0, z0, x1, z1], une boîte [x0, y0, z0, x1, y1, z1].
func _plain(value: Variant) -> Variant:
	match typeof(value):
		TYPE_VECTOR2: return [value.x, value.y]
		TYPE_VECTOR3: return [value.x, value.y, value.z]
		TYPE_RECT2: return [value.position.x, value.position.y, value.end.x, value.end.y]
		TYPE_AABB: return [value.position.x, value.position.y, value.position.z, value.end.x, value.end.y, value.end.z]
		TYPE_DICTIONARY:
			var out := {}
			for key: Variant in value:
				out[str(key)] = _plain(value[key])
			return out
		TYPE_ARRAY, TYPE_PACKED_VECTOR2_ARRAY, TYPE_PACKED_VECTOR3_ARRAY, TYPE_PACKED_FLOAT32_ARRAY:
			var out := []
			for item: Variant in value:
				out.append(_plain(item))
			return out
	return value
