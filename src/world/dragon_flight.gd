extends RefCounted
## Les vols du dragon au-dessus de son plateau : son arrivée du ciel et ses envols. Le serveur (game/dragon_quest.gd),
## les essais et les outils lisent le même chemin, écrit étape par étape dans dragon_catalog.gd (ARRIVE, FLIGHTS,
## DIVE). Rien de ce que porte la montagne ne doit s'y trouver : tests/flight_test.gd le mesure. Aucun nœud de scène.
##
## Interface : arrival() et outing(site, spot, heading) rendent un vol ; at(site, flight, t) dit où il est.
##
## Un vol : {seconds, keys, rain ([de, à], s), way (tours : tout son chemin est tourné d'autant), spot (d'où il part, vu
## du milieu du plateau), heading (son cap au départ)}.
## Une étape : [s, distance au milieu (m), hauteur (m), tours depuis turn0, part de « spot » qu'il garde].

const Catalog := preload("res://src/world/dragon_catalog.gd")

enum {TIME, FAR, HIGH, TURNS, KEEP}
const LOOK := 0.1 ## s : sa route se lit d'autant avant à autant après


## Il descend du lointain et plonge au milieu du plateau.
static func arrival() -> Dictionary:
	return {"seconds": Catalog.ARRIVE_SECONDS, "keys": _ending(Catalog.ARRIVE, Catalog.ARRIVE_SECONDS, Catalog.DIVE), "rain": [], "way": 0.0}


## Il quitte sa place, tourne au-dessus du plateau, puis revient s'y poser. Il part devant lui, ou du plus proche des
## côtés où la montagne le laisse passer (« ways »).
static func outing(site: Dictionary, spot: Vector2, heading: float) -> Dictionary:
	var plan: Dictionary = Catalog.FLIGHTS[site.layout]
	var way := (-heading - PI * 0.5 - float(site.turn0)) / TAU - float(plan.keys[0][TURNS])
	if int(plan.ways) > 0:
		way = roundf(way * int(plan.ways)) / int(plan.ways)
	return {"seconds": plan.seconds, "keys": _ending(plan.keys, plan.seconds, plan.land), "rain": plan.rain, "way": way,
			"spot": spot, "heading": heading}


## Les étapes, puis celles d'un atterrissage, dont les heures se comptent depuis la fin (négatives).
static func _ending(keys: Array, seconds: float, land: Array) -> Array:
	return keys + land.map(func(key: Array) -> Array: return [seconds + float(key[TIME])] + key.slice(1))


## Où il est « t » secondes après son départ : [position dans le monde, cap].
static func at(site: Dictionary, flight: Dictionary, t: float) -> Array:
	var now := clampf(t, 0.0, float(flight.seconds))
	var way := _place(site, flight, minf(now + LOOK, float(flight.seconds))) - _place(site, flight, maxf(now - LOOK, 0.0))
	# À la verticale il n'a pas de route : il garde le cap où ses ailes passent le plus au large.
	var pace := Vector2(way.x, way.z).length() / (2.0 * LOOK)
	var straight := float(site.turn0) + (Catalog.NARROW + float(flight.way)) * TAU
	var heading := lerp_angle(-straight - PI * 0.5, atan2(-way.x, -way.z), smoothstep(Catalog.ON_COURSE[0], Catalog.ON_COURSE[1], pace))
	if flight.has("heading"): # il part du cap qu'il avait au sol
		heading = lerp_angle(flight.heading, heading, smoothstep(0.0, Catalog.TURN_AWAY, now))
	return [_place(site, flight, now), heading]


static func _place(site: Dictionary, flight: Dictionary, t: float) -> Vector3:
	var k := 1
	while k < flight.keys.size() - 1 and t > float(flight.keys[k][TIME]):
		k += 1
	var a := float(site.turn0) + (_between(flight.keys, k, TURNS, t) + float(flight.way)) * TAU
	var far := _between(flight.keys, k, FAR, t)
	var spot: Vector2 = flight.get("spot", Vector2.ZERO) * _between(flight.keys, k, KEEP, t)
	return Vector3(site.pos.x + cos(a) * far + spot.x, float(site.y) + _between(flight.keys, k, HIGH, t), site.pos.y + sin(a) * far + spot.y)


## Une colonne des étapes à l'instant « t », entre la k-1-ième et la k-ième : sans à-coup, et sans jamais sortir de
## ce que disent les deux (cubique monotone de Fritsch et Carlson).
static func _between(keys: Array, k: int, column: int, t: float) -> float:
	var from: Array = keys[k - 1]
	var to: Array = keys[k]
	var span := float(to[TIME]) - float(from[TIME])
	var u := clampf((t - float(from[TIME])) / span, 0.0, 1.0)
	var a := float(from[column])
	var b := float(to[column])
	var into := _slope(keys, k - 1, column) * span
	var out := _slope(keys, k, column) * span
	var u2 := u * u
	var u3 := u2 * u
	return a * (2.0 * u3 - 3.0 * u2 + 1.0) + into * (u3 - 2.0 * u2 + u) + b * (3.0 * u2 - 2.0 * u3) + out * (u3 - u2)


## Sa vitesse en passant une étape : nulle si la colonne y change de sens.
static func _slope(keys: Array, k: int, column: int) -> float:
	if k == 0 or k == keys.size() - 1:
		var near := 1 if k == 0 else k
		return _rise(keys, near, column)
	var before := _rise(keys, k, column)
	var after := _rise(keys, k + 1, column)
	if before * after <= 0.0:
		return 0.0
	return 2.0 * before * after / (before + after)


static func _rise(keys: Array, k: int, column: int) -> float:
	return (float(keys[k][column]) - float(keys[k - 1][column])) / (float(keys[k][TIME]) - float(keys[k - 1][TIME]))
