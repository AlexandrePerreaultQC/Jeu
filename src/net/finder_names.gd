extends RefCounted
## Noms et tenues crédibles pour les places que personne n'occupe.

const FinderRules := preload("res://src/net/finder_rules.gd")
const NetRules := preload("res://src/net/net_rules.gd")
const Names := preload("res://src/net/names.gd")
const Cosmetics := preload("res://src/game/cosmetics.gd")

const DEFAULT_LOOK_SHARE := 0.3 ## bien des joueurs ne changent jamais de tenue


static func _pick(rng: RandomNumberGenerator, list: Array[String]) -> String:
	return list[rng.randi_range(0, list.size() - 1)]


## Un nom libre, dans un des styles qu'on voit chez les joueurs.
static func pick_name(rng: RandomNumberGenerator, taken: Array) -> String:
	var first := _pick(rng, FinderRules.FIRST_NAMES)
	var nick := _pick(rng, FinderRules.NICKNAMES)
	var number := str(rng.randi_range(2, 99))
	var out := first
	match rng.randi_range(0, 9):
		1:
			out = first.to_lower()
		2:
			out = first + number
		3:
			out = first.to_lower() + "_" + nick.to_lower()
		4:
			out = nick + _pick(rng, FinderRules.ADJECTIVES)
		5:
			out = nick + number
		6:
			out = "Le " + nick
		7:
			out = first + " " + FinderRules.SURNAME_INITIALS[rng.randi_range(0,
					FinderRules.SURNAME_INITIALS.length() - 1)] + "."
		8:
			out = nick.to_lower()
		9:
			out = NetRules.NAME_DEFAULT if rng.randf() < 0.5 else "x" + nick + "x"
	return Names.clean(out, taken)


static func look(rng: RandomNumberGenerator) -> String:
	if rng.randf() < DEFAULT_LOOK_SHARE:
		return Cosmetics.encode(Cosmetics.default_look())
	return Cosmetics.encode(Cosmetics.random_look(rng.randi(), rng.randi_range(1, 1000)))
