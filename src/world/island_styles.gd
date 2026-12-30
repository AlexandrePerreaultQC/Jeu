extends RefCounted
## Quel style d'objets va où sur l'île (choix d'Alexandre, 29 décembre 2026) : tout ce qui touche la plage, les
## secteurs riches, le château, et le reste. Des données et des mesures seulement, aucun nœud de scène ; rien ici ne
## change les règles : l'affichage s'en sert pour choisir ses modèles (view/prop_looks.gd).

const IslandData := preload("res://src/world/island_data.gd")

## fer des brumes ; guilde des hauts bourgs ; os, corne et mer ; château.
enum {MIST = 1, GUILD = 2, SEA = 3, CASTLE = 4}

const SHORE := 0.08     ## « inland » sous lequel on touche la plage (0 : le rivage, 1 : le centre)
const RICH := 3         ## niveau à partir duquel un village ou un secteur est riche ; pauvres et moyens vont ensemble
const AROUND := 30.0    ## un objet à moins de ça (m) du bord d'un village est à lui (village_decor.gd)
const MOAT := 12.0      ## de même pour le château
const RIM := 16         ## points essayés sur le bord d'un village pour savoir s'il touche la plage
const BEASTS_SHARE := 0.25 ## d'une sorte de bêtes, part des groupes qui prennent une variante qu'aucun lieu ne leur donne


## Le style de l'endroit : celui du village qui l'entoure, sinon celui du secteur.
static func at(data: IslandData, x: float, z: float) -> int:
	if maxf(absf(x), absf(z)) < IslandData.CASTLE_HALF + MOAT:
		return CASTLE
	for k in data.villages.size():
		var village: Dictionary = data.villages[k]
		if (village.pos as Vector2).distance_to(Vector2(x, z)) < float(village.radius) + AROUND:
			return of_village(data, k)
	if data.inland[data.index_at(x, z)] < SHORE:
		return SEA
	for shore in data.shores:
		if Vector2(shore.x, shore.y).distance_to(Vector2(x, z)) < shore.z:
			return SEA
	return GUILD if data.zone_tier(x, z) >= RICH else MIST


static func of_village(data: IslandData, k: int) -> int:
	var village: Dictionary = data.villages[k]
	if village.has("coast"):
		return SEA
	for i in RIM:
		var p: Vector2 = village.pos + Vector2.from_angle(TAU * i / RIM) * float(village.radius)
		if data.inland[data.index_at(p.x, p.y)] < SHORE:
			return SEA
	return GUILD if int(village.tier) >= RICH else MIST


## La variante des bêtes de chacun de ces endroits (un troupeau, une volée, un banc) : celle du lieu ; au château, celle des
## hauts bourgs. Alexandre a gardé les trois de chaque sorte : si aucun de ces lieux n'en donne une (les mouettes ne
## vivent qu'au rivage), les endroits les plus proches de là où elle règne la prennent.
static func of_beasts(data: IslandData, spots: PackedVector2Array) -> PackedInt32Array:
	var out := PackedInt32Array()
	for p in spots:
		var style := at(data, p.x, p.y)
		out.append(GUILD if style == CASTLE else style)
	if spots.size() < GUILD + 1: # trop peu pour trois variantes : chacun celle de son lieu
		return out
	var share := maxi(roundi(spots.size() * BEASTS_SHARE), 1)
	for style: int in [SEA, GUILD, MIST]:
		if out.has(style):
			continue
		var away := _away(data, style, spots)
		var order := range(spots.size())
		order.sort_custom(func(a: int, b: int) -> bool: return away[a] < away[b] or (away[a] == away[b] and a < b))
		var left := share
		for k: int in order:
			if left > 0 and away[k] < INF and out.count(out[k]) > share:
				out[k] = style
				left -= 1
	return out


## De chaque endroit, à quel point il est loin de là où règne ce style ; INF : nulle part sur cette île.
static func _away(data: IslandData, style: int, spots: PackedVector2Array) -> PackedFloat32Array:
	var out := PackedFloat32Array()
	if style == SEA:
		for p in spots:
			out.append(data.inland[data.index_at(p.x, p.y)])
		return out
	var homes := PackedVector2Array([Vector2.ZERO] if style == GUILD else []) # le château, au milieu de l'île
	for k in data.villages.size():
		if of_village(data, k) == style:
			homes.append(data.villages[k].pos)
	for p in spots:
		var least := INF
		for home in homes:
			least = minf(least, p.distance_to(home))
		out.append(least)
	return out
