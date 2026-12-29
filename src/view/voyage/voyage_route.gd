extends RefCounted
## La route du navire autour d'une île : une boucle lisse, toujours en eau profonde, l'île à
## tribord. Aucun nœud : se calcule et se vérifie sans affichage.

const IslandData := preload("res://src/world/island_data.gd")
const Settings := preload("res://src/view/voyage/voyage_settings.gd")

const STEP := 4.0 ## m, en cherchant la côte depuis le large

var length := 0.0
var _points := PackedVector2Array()
var _marks := PackedFloat32Array() ## distance parcourue à chaque point


func _init(data: IslandData) -> void:
	var count := Settings.DIRECTIONS
	var coast := PackedFloat32Array()
	for k in count:
		coast.append(_coast(data, Vector2.from_angle(TAU * k / count)))
	# Au large de la pointe la plus avancée du voisinage, puis arrondi.
	var wide := PackedFloat32Array()
	for k in count:
		var most := 0.0
		for j in range(-Settings.SMOOTH, Settings.SMOOTH + 1):
			most = maxf(most, coast[posmod(k + j, count)])
		wide.append(most)
	for k in count:
		var sum := 0.0
		for j in range(-Settings.SMOOTH, Settings.SMOOTH + 1):
			sum += wide[posmod(k + j, count)]
		var radius := sum / (2 * Settings.SMOOTH + 1) + Settings.OFFSHORE
		_points.append(Vector2.from_angle(TAU * k / count) * radius)
	for k in count:
		_marks.append(length)
		length += _points[k].distance_to(_points[(k + 1) % count])


## Distance du centre à la dernière eau trop peu profonde de cette direction.
static func _coast(data: IslandData, way: Vector2) -> float:
	var r := IslandData.HALF
	while r > 0.0 and data.height_at(way.x * r, way.y * r) < -Settings.DRAFT:
		r -= STEP
	return r


## La distance à parcourir pour être au large de cet endroit, dans la direction du centre.
func abreast(place: Vector3) -> float:
	var part := fposmod(Vector2(place.x, place.z).angle(), TAU) / TAU * _points.size()
	var k := int(part) % _points.size()
	return _marks[k] + _points[k].distance_to(_points[(k + 1) % _points.size()]) * (part - floorf(part))


## Où est le navire après cette distance (m) : posé sur l'eau, la proue vers la suite.
func at(distance: float) -> Transform3D:
	var here := _point(distance)
	var ahead := _point(distance + 12.0) - _point(distance - 12.0)
	return Transform3D(Basis.looking_at(Vector3(ahead.x, 0, ahead.y)), Vector3(here.x, 0, here.y))


func _point(distance: float) -> Vector2:
	var way := fposmod(distance, length)
	var k := maxi(_marks.bsearch(way, false) - 1, 0)
	var next := (k + 1) % _points.size()
	var span := _points[k].distance_to(_points[next])
	return _points[k].lerp(_points[next], (way - _marks[k]) / span)
