extends "res://tools/capture_beauty.gd"
## Tournée de la lumière : mêmes cadrages à plusieurs heures et temps, pour comparer avant
## et après un changement du ciel. Ajoute une mesure de lisibilité : un adversaire posé à
## distance, avec puis sans lui, et l'écart de luminance des points qu'il couvre.
## Mêmes options que capture_beauty.gd (« --out=captures/apres »).

const RANGES := [25.0, 50.0]
const SIGHTS := {
	"midi": {"hour": 11.0},
	"soir": {"hour": 20.0},
	"nuit": {"hour": 0.5},
	"brume": {"hour": 8.0, "fog": 0.8, "cloud": 0.6},
}


func _tour() -> void:
	var tier2: Dictionary = _data.villages.filter(func(x: Dictionary) -> bool: return x.tier == 2)[0]
	var square := Vector3(tier2.pos.x, tier2.y, tier2.pos.y)
	var edge: Vector3 = square + Vector3(square.x, 0, square.z).normalized() * (tier2.radius + 14.0)
	var spot := _free_near(edge)
	await _view("midi", spot, square - spot, -0.12)
	await _view("dore", spot, _toward_sun(18.6), 0.02, {"hour": 18.6})
	await _view("couchant", spot, _toward_sun(19.4), 0.12, {"hour": 19.4})
	await _view("aube", spot, _toward_sun(6.0), 0.1, {"hour": 6.0})
	await _view("soir", spot, square - spot, -0.08, {"hour": Weather.DUSK})
	await _view("nuit", spot, square - spot, -0.12, {"hour": 0.5})
	await _view("ciel_nuit", spot, _toward_sun(0.5), 0.6, {"hour": 0.5, "cloud": 0.2})
	await _view("ciel_jour", spot, _toward_sun(10.0), 0.45, {"hour": 10.0, "cloud": 0.55})
	await _view("pluie", spot, square - spot, -0.12, {"rain": 1.0, "cloud": 1.0, "fog": 0.15})
	await _view("brouillard", spot, square - spot, -0.12, {"hour": 8.0, "fog": 0.8, "cloud": 0.6})
	var peak := _peak()
	var toward := Vector3(peak.x, 0, peak.z).normalized()
	var top := _ground(peak + toward * 25.0)
	await _view("panorama", top, toward.rotated(Vector3.UP, 0.5), -0.12)
	var shore: Vector3 = _data.spawns[7]
	await _view("lointain", shore, Vector3(-shore.x, 0, -shore.z), 0.05)
	if _wanted("lisible"):
		await _legibility()


## Cap (à plat) du soleil ou de la lune à cette heure, comme dans ambience.gd.
func _toward_sun(hour: float) -> Vector3:
	var turn := (hour - Weather.DAWN) / (Weather.DUSK - Weather.DAWN)
	if Weather.night_at_hour(hour) > 0.5:
		turn = fposmod(hour - Weather.DUSK, 24.0) / (24.0 - Weather.DUSK + Weather.DAWN)
	var side := lerpf(-1.9, 1.9, clampf(turn, 0.0, 1.0)) + 0.66
	return Vector3(sin(side), 0, cos(side))


func _legibility() -> void:
	var spot := _flat(0.3)
	var ahead := Vector3(-spot.x, 0, -spot.z).normalized()
	var foe: RefCounted = _sim.fighters[1]
	var keep := _only
	for sight: String in SIGHTS:
		for distance: float in RANGES:
			_only = PackedStringArray()
			var side := ahead.cross(Vector3.UP)
			var at := _ground(spot + ahead * distance + side * 1.5)
			var shot := "lisible_%s_%d" % [sight, int(distance)]
			foe.pos = at
			foe.heading = atan2(ahead.x, ahead.z)
			await _view(shot, spot, ahead, -0.08, SIGHTS[sight])
			var with := root.get_texture().get_image()
			var camera := root.get_camera_3d()
			# Le HUD agrandit la fenêtre logique : on revient aux points de l'image.
			var zoom := Vector2(with.get_size()) / root.get_visible_rect().size
			var low := camera.unproject_position(at + Vector3.UP * 0.1) * zoom
			var high := camera.unproject_position(at + Vector3.UP * 1.8) * zoom
			var height := low.y - high.y
			var area := Rect2i(int(low.x - height * 0.5), int(high.y - 2), int(height), int(height + 4))
			foe.pos = Vector3(900.0, 0.0, 900.0)
			await _view(shot + "_vide", spot, ahead, -0.08, SIGHTS[sight], false, false)
			var without := root.get_texture().get_image()
			var count := 0
			var sum := 0.0
			for y in range(area.position.y, area.end.y):
				for x in range(area.position.x, area.end.x):
					var d := absf(with.get_pixel(x, y).get_luminance() - without.get_pixel(x, y).get_luminance())
					if d > 0.012:
						count += 1
						sum += d
			print("LISIBLE %s à %d m : %d points, écart moyen %.3f" % [sight, int(distance), count,
					sum / maxi(count, 1)])
	_only = keep
