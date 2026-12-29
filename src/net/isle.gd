extends RefCounted
## L'île de la prochaine partie, annoncée dans la salle d'attente pour que chacun la génère pendant
## qu'il attend : {seed, size}. {} : pas annoncée (serveur plus ancien), on la génère au lancement.
## De tous les réglages, seule la taille de la carte change l'île (island_generator.gd).

const IslandData := preload("res://src/world/island_data.gd")
const MatchSettings := preload("res://src/game/match_settings.gd")

const LAST_SEED := 999999


static func of(seed_value: int, settings: Dictionary) -> Dictionary:
	return {"seed": seed_value, "size": MatchSettings.value(settings, "map_size")}


static func draw(rng: RandomNumberGenerator, settings: Dictionary) -> Dictionary:
	return of(rng.randi_range(1, LAST_SEED), settings)


## Ce qui arrive du réseau : types et bornes revérifiés, {} si c'est invalide.
static func clean(raw: Variant) -> Dictionary:
	if typeof(raw) != TYPE_DICTIONARY or typeof(raw.get("seed")) != TYPE_INT \
			or typeof(raw.get("size")) != TYPE_INT or raw.seed < 1 or raw.seed > LAST_SEED:
		return {}
	return of(raw.seed, MatchSettings.clean({"map_size": raw.size}))


## Les réglages qui suffisent à la générer.
static func settings(isle: Dictionary) -> Dictionary:
	return {"map_size": isle.size}


static func fits(data: IslandData, isle: Dictionary) -> bool:
	return data != null and not isle.is_empty() and of(data.seed_value, data.settings) == isle
