extends RefCounted
## Fluidité vue par un joueur automatique (« --fluidite ») : où le jeu afficherait les autres
## combattants, image par image, par la vue du jeu elle-même (fighter_view.gd, hors de la scène,
## menée à la main comme match_view.gd puis _process le feraient). Rien ne part sur le réseau.
## Interface : frame(client, delta) après client.update() ; lines() pour le bilan ; close().

const AutoRules := preload("res://src/autoplay/auto_rules.gd")
const MatchClient := preload("res://src/net/match_client.gd")
const FighterView := preload("res://src/view/fighter_view.gd")
const MatchView := preload("res://src/view/match_view.gd")
const Smooth := preload("res://src/view/smooth.gd")

class Seen:
	var view: FighterView
	var news := {}                ## dernier état reçu
	var speeds: Array[Vector2] = [] ## (heure de la vue, vitesse reçue)
	var missing := 0.0

var moving := 0   ## images d'un combattant qui se déplace
var still := 0    ## dont : à l'arrêt à l'écran
var jumps := 0    ## dont : un bond
var gaps: Array[float] = [] ## secondes entre deux états reçus
var delays: Array[float] = [] ## tampon d'interpolation, à chaque image
var frames := 0
var time := 0.0   ## secondes mesurées
var _seen := {}   ## id -> Seen
var _match := 0
var _state := 0.0 ## heure de partie du dernier état
var _state_at := 0
var _played := 0.0


func frame(client: MatchClient, delta: float) -> void:
	if client == null or client.time <= 0.0 or client.winner_id != 0 \
			or client.match_seed != _match:
		_match = client.match_seed if client != null else 0
		close()
		return
	_played += delta
	var measure := _played >= AutoRules.FLUID_SETTLE_S # entrée en partie : à-coups de chargement
	if client.time != _state:
		var now := Time.get_ticks_usec()
		if measure and _state_at > 0:
			gaps.append((now - _state_at) / 1e6)
		_state = client.time
		_state_at = now
	if measure:
		frames += 1
		time += delta
		delays.append(client.view_delay)
	for id: int in client.fighters:
		if id == client.my_id:
			continue
		var info: Dictionary = client.fighters[id]
		var one: Seen = _seen.get(id)
		var fresh := false
		var born := one == null
		if born:
			one = Seen.new()
			one.view = FighterView.new()
			one.view.delay = client.view_delay
			one.view.setup(info)
			_seen[id] = one
		fresh = not is_same(info, one.news)
		one.news = info
		one.missing = 0.0
		one.view.delay = client.view_delay
		if not born:
			one.view.apply(info)
		if fresh:
			one.speeds.append(Vector2(Smooth.stamp(one.view._clock - float(info.get("late", 0.0))),
					info.get("speed", 0.0)))
	for id: int in _seen.keys():
		var one: Seen = _seen[id]
		var here: bool = client.fighters.has(id)
		if not here:
			one.missing += delta
			if one.missing >= MatchView.GRACE:
				one.view.free()
				_seen.erase(id)
				continue
		var view := one.view
		var before := view.position
		view._clock += delta
		view._interpolate(delta)
		var shown := view._clock - view.delay # l'instant montré à cette image
		while one.speeds.size() > 2 and one.speeds[1].x <= shown:
			one.speeds.pop_front()
		if not measure or not here or one.speeds.size() < 2 or one.speeds[0].x > shown:
			continue
		# Il se déplace si les états reçus autour de l'instant montré le disent (le dernier
		# seul, quand le suivant manque).
		var a := one.speeds[0].y
		var b := one.speeds[1].y
		if one.speeds[1].x <= shown:
			a = b
		if minf(a, b) < AutoRules.FLUID_MOVING:
			continue
		var step := Vector2(view.position.x - before.x, view.position.z - before.z).length()
		moving += 1
		if step < minf(a, b) * delta * AutoRules.FLUID_STILL:
			still += 1
		elif step > maxf(maxf(a, b) * delta * AutoRules.FLUID_JUMP, AutoRules.FLUID_JUMP_MIN):
			jumps += 1


func lines() -> Array[String]:
	var sorted := gaps.duplicate()
	sorted.sort()
	var at := func(part: float) -> int:
		return 0 if sorted.is_empty() else roundi(sorted[int(part * (sorted.size() - 1))] * 1000.0)
	var mean := 0.0
	for d in delays:
		mean += d / delays.size()
	return ["Fluidité (un joueur, %d s, %.0f images/s) : %d images de combattants en mouvement"
					% [int(time), frames / maxf(time, 0.001), moving],
			"  à l'arrêt : %.2f %% ; bonds : %.2f %%"
					% [100.0 * still / maxi(moving, 1), 100.0 * jumps / maxi(moving, 1)],
			"  écart entre états reçus : médiane %d ms, p99 %d ms, max %d ms (%d écarts)"
					% [at.call(0.5), at.call(0.99), at.call(1.0), sorted.size()],
			"  tampon d'interpolation : %d ms (moyenne %d, au plus %d)"
					% [roundi((delays[-1] if not delays.is_empty() else 0.0) * 1000.0),
					roundi(mean * 1000.0), roundi((delays.max() if not delays.is_empty() else 0.0) * 1000.0)]]


## Fin de partie : les vues sont rendues, les mesures gardées.
func close() -> void:
	for one: Seen in _seen.values():
		one.view.free()
	_seen.clear()
	_state_at = 0
	_played = 0.0
