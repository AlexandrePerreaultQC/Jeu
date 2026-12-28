extends RefCounted
## Un boss peut exister en plusieurs versions (creature_catalog.gd) : laquelle attend sur cette
## île. Tirée de son numéro, avec son propre hasard : une version de plus ne déplace rien d'autre.


## place : le lieu qui l'abrite ; versions : ses clés de KINDS.
static func pick(seed_value: int, place: String, versions: Array) -> String:
	var rng := RandomNumberGenerator.new()
	rng.seed = hash([seed_value, "boss", place])
	return versions[rng.randi_range(0, versions.size() - 1)]
