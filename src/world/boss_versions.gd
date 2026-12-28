extends RefCounted
## Un boss peut exister en plusieurs versions (creature_catalog.gd) : laquelle attend sur cette
## île. Tirée de son numéro, avec son propre hasard : une version de plus ne déplace rien d'autre.

const IslandData := preload("res://src/world/island_data.gd")
const Lairs := preload("res://src/world/lair_catalog.gd")
const Dragons := preload("res://src/world/dragon_catalog.gd")


## place : le lieu qui l'abrite ; versions : ses clés de KINDS.
static func pick(seed_value: int, place: String, versions: Array) -> String:
	var rng := RandomNumberGenerator.new()
	rng.seed = hash([seed_value, "boss", place])
	return versions[rng.randi_range(0, versions.size() - 1)]


## Les boss qui ne vivent pas sur cette île : inutile d'y préparer leurs modèles (view/warmup.gd).
static func absent(d: IslandData) -> Array[String]:
	var here := d.lairs.map(func(lair: Dictionary) -> String: return lair.boss)
	here.append(d.dragon.get("kind", ""))
	var known: Array = Dragons.KINDS.duplicate()
	for lair: Dictionary in Lairs.LAIRS.values():
		known.append_array(lair.bosses)
	var out: Array[String] = []
	out.assign(known.filter(func(kind: String) -> bool: return kind not in here))
	return out
