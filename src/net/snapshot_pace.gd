extends RefCounted
## Rend leur régularité aux instantanés : de combien chacun est en retard sur le plus rapide des
## derniers (gigue), et le retard d'affichage qui absorbe cette gigue et une perte.
## Interface : arrived() à chaque instantané, advance() à chaque pas ; lire late et delay.

const NetRules := preload("res://src/net/net_rules.gd")

var late := 0.0  ## retard du dernier instantané, en secondes (0 au mieux)
var delay := 0.0 ## retard d'affichage conseillé

var _clock := 0.0
var _news: Array[Vector2] = [] ## (heure d'arrivée, arrivée moins heure de l'hôte)
var _last := 0.0     ## heure de l'hôte au dernier instantané
var _gap := 0.0      ## temps de partie entre deux instantanés, au plus court
var _jitter := 0.0


func _init(start: float) -> void:
	delay = start


func arrived(time: float) -> void:
	var gap := time - _last
	_last = time
	if gap > 0.001:
		# Une perte allonge l'écart, un envoi pressé le raccourcit : la valeur suit doucement.
		_gap = gap if _gap == 0.0 else lerpf(_gap, minf(gap, _gap * 2.0), 0.1)
	_news.append(Vector2(_clock, _clock - time))
	while _clock - _news[0].x > NetRules.PACE_WINDOW:
		_news.pop_front()
	var best := INF
	for one in _news:
		best = minf(best, one.y)
	late = clampf(_clock - time - best, 0.0, NetRules.DELAY_MAX)
	_jitter = maxf(_jitter, late)


func advance(delta: float) -> void:
	_clock += delta
	if _gap == 0.0:
		return
	_jitter = maxf(_jitter - NetRules.PACE_FORGET * delta, 0.0)
	var wanted := clampf(_gap * (1 + NetRules.PACE_LOST) + _jitter + NetRules.PACE_MARGIN,
			NetRules.DELAY_MIN, NetRules.DELAY_MAX)
	delay = move_toward(delay, wanted,
			delta * (NetRules.PACE_UP if wanted > delay else NetRules.PACE_DOWN))
