extends RefCounted
## Cultures des champs : ce qui y pousse et où. Assez hautes et serrées pour cacher un homme
## debout (« crops » dans sim_ground.gd). Sans tirage : le reste de l'île ne change pas.

const IslandData := preload("res://src/world/island_data.gd")

const GAP := 1.5            ## mètres entre deux touffes
const EDGE := 0.6           ## bord du champ laissé nu
const THICK := 2.0          ## mètres de culture qui bouchent la vue
## Ce qui peut pousser, et sa hauteur (m). Leurs modèles : CROPS dans view/nature_looks.gd.
const CROPS := {
	"wheat": {"height": 1.9},
	"rye": {"height": 2.1},
	"barley": {"height": 1.9},
	"hemp": {"height": 2.2},
}


## Ce qui pousse dans le champ « index » (indice de bâtiment).
static func sort_of(d: IslandData, index: int) -> String:
	return CROPS.keys()[posmod(hash([d.seed_value, "culture", index]), CROPS.size())]


## Remplit d.crops ; à appeler quand tout le reste est posé.
static func place(d: IslandData) -> void:
	d.crops.clear()
	for index in d.buildings.size():
		var b: Dictionary = d.buildings[index]
		if b.kind != "field":
			continue
		var sort: String = b.get("crop", sort_of(d, index))
		var across := maxi(int((b.size.x - EDGE * 2.0) / GAP), 1)
		var along := maxi(int((b.size.z - EDGE * 2.0) / GAP), 1)
		for ix in across:
			for iz in along:
				var roll := fposmod(ix * 0.618 + iz * 0.383 + index * 0.27, 1.0)
				var local := Vector2((ix + 0.5 - across * 0.5) * GAP + (roll - 0.5) * 0.3,
						(iz + 0.5 - along * 0.5) * GAP)
				var p: Vector2 = Vector2(b.pos.x, b.pos.z) + local.rotated(-b.rot)
				var i := d.index_at(p.x, p.y)
				if d.blocked[i] != 0 or d.rock_cells.has(i):
					continue
				d.crops.append({"kind": sort, "field": index, "pos": Vector3(p.x, d.height_at(p.x, p.y), p.y),
						"rot": b.rot + floorf(roll * 4.0) * PI * 0.5, "scale": 0.94 + 0.12 * roll})
