extends Node
## Netteté automatique : quand la carte graphique ne suit plus, l'image 3D se calcule avec
## moins de points (l'interface reste nette), puis redevient nette dès que ça se calme.
## Ne se fie qu'au temps de la carte graphique : un processeur lent ne rend jamais flou.
## Une carte qui ne donne pas ce temps (0) garde la netteté du préréglage.

const DisplaySettings := preload("res://src/view/display_settings.gd")

const EVERY := 0.5 ## secondes entre deux décisions

const NAME := "Nettete"

var _base := 1.0  ## netteté du préréglage, jamais dépassée
var _share := 1.0 ## part de cette netteté en ce moment
var _wait := EVERY
var _sum := 0.0
var _count := 0


func setup(scale: float) -> void:
	name = NAME
	_base = scale


func _enter_tree() -> void: # à chaque fois : la vue passe parfois du navire à la partie
	RenderingServer.viewport_set_measure_render_time(get_viewport().get_viewport_rid(), true)
	_share = 1.0 # _exit_tree a rendu toute la netteté
	_wait = EVERY
	_sum = 0.0
	_count = 0


func _exit_tree() -> void:
	RenderingServer.viewport_set_measure_render_time(get_viewport().get_viewport_rid(), false)
	get_viewport().scaling_3d_scale = _base


func _process(delta: float) -> void:
	_sum += RenderingServer.viewport_get_measured_render_time_gpu(get_viewport().get_viewport_rid())
	_count += 1
	_wait -= delta
	if _wait > 0.0:
		return
	var share := next_share(_share, _sum / _count, Engine.max_fps)
	if share != _share:
		_share = share
		get_viewport().scaling_3d_scale = final_scale(_base, share)
	_wait = EVERY
	_sum = 0.0
	_count = 0


## Part suivante, un cran à la fois, selon le temps moyen de la carte graphique (ms).
## On ne remonte que si le cran du dessus tient aussi : la netteté n'oscille pas.
## cap : images par seconde au plus, choisies par le joueur (0 : illimitées).
static func next_share(share: float, gpu_ms: float, cap := 0) -> float:
	var s := DisplaySettings.SHARPNESS
	if cap > 0 and cap < s.pace: # il a choisi moins d'images : la carte a plus de temps
		gpu_ms *= float(cap) / s.pace
	if gpu_ms <= 0.0:
		return share
	if gpu_ms > s.slow_ms:
		return maxf(share - s.step, s.floor)
	var up := minf(share + s.step, 1.0)
	if gpu_ms * pow(up / share, 2.0) < s.easy_ms: # au pire, le temps suit le nombre de points
		return up
	return share


## Un préréglage déjà peu net ne devient pas illisible.
static func final_scale(base: float, share: float) -> float:
	return maxf(base * share, minf(base, DisplaySettings.SHARPNESS.least))
