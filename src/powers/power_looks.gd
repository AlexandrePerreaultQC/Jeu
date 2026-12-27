extends RefCounted
## Ce qu'on voit de chaque pouvoir : que des données, lues par src/view/powers/ et par
## l'affichage (src/ui/power_*.gd). Un pouvoir de plus = une entrée ici, une dans POWERS
## (power_rules.gd) et son icône dans icons.gd, qui sert aussi d'emblème sur l'autel.

const PowerRules := preload("res://src/powers/power_rules.gd")

## « core » : le cœur le plus clair ; « deep » : le bord sombre de la lueur. La teinte
## elle-même est « color » dans POWERS.
const LOOKS := {
	"dash": {"core": Color(0.90, 1.0, 1.0), "deep": Color(0.10, 0.34, 0.78)},
	"sprint": {"core": Color(1.0, 0.98, 0.80), "deep": Color(0.80, 0.42, 0.06)},
	"leap": {"core": Color(1.0, 0.90, 0.62), "deep": Color(0.70, 0.20, 0.05)},
	"fire": {"core": Color(1.0, 0.90, 0.52), "deep": Color(0.72, 0.09, 0.02)},
}


static func tint(key: String) -> Color:
	return PowerRules.POWERS[key].color


static func core(key: String) -> Color:
	return LOOKS[key].core


static func deep(key: String) -> Color:
	return LOOKS[key].deep


## La teinte pour un texte : assez claire pour se lire partout.
static func ink(key: String) -> Color:
	return tint(key).lerp(core(key), 0.45)
