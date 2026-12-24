extends RefCounted
## La laisse des gardes de village : au-delà d'une distance de leur village, ils n'engagent
## plus, ne poursuivent plus et ne tirent plus. L'avis de recherche, lui, ne change pas.
## Valeurs : creature_catalog.gd (VILLAGE_LEASH). Qui n'est pas attaché n'est pas retenu.

const Fighter := preload("res://src/game/fighter.gd")
const Creature := preload("res://src/creatures/creature.gd")
const Catalog := preload("res://src/creatures/creature_catalog.gd")


## Attache ce garde à son village ({pos, radius}).
static func bind(c: Creature, village: Dictionary) -> void:
	c.ward = village.pos
	c.ward_reach = float(village.radius) + float(Catalog.VILLAGE_LEASH.beyond)


## La cible est-elle trop loin du village ? Qui n'est pas déjà son adversaire doit être
## un peu plus près (« slack »).
static func beyond(c: Creature, f: Fighter) -> bool:
	if c.ward == Vector2.INF:
		return false
	var limit := c.ward_reach - (0.0 if c.foe == f.id else float(Catalog.VILLAGE_LEASH.slack))
	return Vector2(f.pos.x, f.pos.z).distance_to(c.ward) > limit


## Peut-il s'en prendre à lui ? hit_back : celui-là vient de le frapper.
static func allows(c: Creature, f: Fighter, hit_back: bool) -> bool:
	return not beyond(c, f) \
			or (hit_back and c.pos.distance_to(f.pos) <= float(Catalog.VILLAGE_LEASH.contact))
