extends RefCounted
## Les petits symboles de la carte pour les lieux creusés dans la roche.

const IslandData := preload("res://src/world/island_data.gd")
const Massif := preload("res://src/world/massif.gd")

## Une arche : demi-largeur et hauteur (pixels), pierre, creux et contour.
const ARCH := {"half": 4.5, "tall": 8.0, "rim": 2.0, "stone": Color(0.93, 0.87, 0.72),
		"hollow": Color(0.27, 0.20, 0.17), "edge": Color(0.10, 0.08, 0.07, 0.75)}


## Une arche à chaque entrée de grotte ou de caverne : la seule chose qui les distingue d'une
## montagne. place : du point de l'île (x, z) au point de « on » ; within : faux, pas de porte.
static func doors(on: Control, data: IslandData, place: Callable, within := func(_at: Vector2) -> bool: return true) -> void:
	for lair: Dictionary in data.mountains:
		for mouth: Vector2 in Massif.mouths(lair):
			var at: Vector2 = place.call(mouth) + Vector2(0, ARCH.tall * 0.5)
			if not within.call(at):
				continue
			var rim: float = ARCH.rim
			on.draw_colored_polygon(_arch(at + Vector2(0, 1.0), ARCH.half + rim + 1.0, ARCH.tall + rim + 2.0), ARCH.edge)
			on.draw_colored_polygon(_arch(at, ARCH.half + rim, ARCH.tall + rim), ARCH.stone)
			on.draw_colored_polygon(_arch(at, ARCH.half, ARCH.tall), ARCH.hollow)


## Les portes sur une carte entière de l'île, large de « side » pixels.
static func caves(on: Control, data: IslandData, side: float) -> void:
	doors(on, data, func(p: Vector2) -> Vector2:
		return (p + Vector2.ONE * IslandData.HALF) * side / (IslandData.HALF * 2.0))


static func _arch(foot: Vector2, half: float, tall: float) -> PackedVector2Array:
	var points := PackedVector2Array([foot + Vector2(half, 0), foot + Vector2(-half, 0)])
	for k in 9:
		var a := PI + k * PI / 8.0
		points.append(foot + Vector2(cos(a) * half, half - tall + sin(a) * half))
	return points
