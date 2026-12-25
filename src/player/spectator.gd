extends Node
## Regarder la partie après la mort, chez le joueur : la caméra suit celui que le serveur
## désigne (client.watch) et les touches demandent le suivant ou le précédent. Sert aussi
## à suivre l'allié en duo (docs/apres-mort.md).

const MatchClient := preload("res://src/net/match_client.gd")
const Controls := preload("res://src/player/controls.gd")

const SMOOTH := 12.0 ## la caméra rejoint le combattant suivi (par seconde)
const JUMP := 15.0   ## au-delà, elle saute directement à lui
## Commandes et sens du changement de combattant.
const STEPS := {"attack": 1, "right": 1, "block": -1, "left": -1}

var _client: MatchClient
var _player: Node3D
var _hud: CanvasLayer
var _ghost := false


func setup(client: MatchClient, player: Node3D, hud: CanvasLayer) -> void:
	_client = client
	_player = player
	_hud = hud
	hud.watch_requested.connect(toggle)


## À chaque image physique, après la lecture des messages.
func follow(delta: float) -> void:
	if _client.me.alive:
		if _ghost: # revenu à l'église : le sol nous retient de nouveau
			_ghost = false
			_player.set_ghost(false)
		return
	if _client.watch.is_empty():
		_player.set_ghost(false) # plus personne à suivre : le sol nous retient de nouveau
		return
	var to: Vector3 = _client.watch.pos
	var near := _player.global_position.distance_to(to) < JUMP
	_ghost = true
	_player.set_ghost(true)
	_player.velocity = Vector3.ZERO
	_player.global_position = _player.global_position.lerp(to, minf(delta * SMOOTH, 1.0)) \
			if near else to
	if not near: # d'un bout à l'autre de l'île : sans traverser le paysage
		_player.reset_physics_interpolation()


## « Regarder la partie », puis aller et retour entre la partie et les résultats.
func toggle() -> void:
	if _client.me.alive or _client.winner_id != 0:
		return
	if _client.watch.is_empty():
		_client.request_watch(0)
		_hud.show_results = false
	elif int(_client.me.rank) > 0: # sinon mon équipe joue encore : pas de résultats
		_hud.show_results = not _hud.show_results
	if _hud.show_results:
		Input.mouse_mode = Input.MOUSE_MODE_VISIBLE
	else:
		Input.mouse_mode = Input.MOUSE_MODE_CAPTURED


func _unhandled_input(event: InputEvent) -> void:
	if _client == null or _client.me.alive or _client.winner_id != 0:
		return
	if Controls.hit(event, "watch"):
		if _hud.can_watch():
			toggle()
		return
	if event is InputEventMouseButton and Input.mouse_mode != Input.MOUSE_MODE_CAPTURED:
		return
	var step := 0
	for action: String in STEPS:
		if Controls.hit(event, action):
			step = STEPS[action]
			break
	if step != 0 and not _client.watch.is_empty() and not _hud.show_results:
		_client.request_watch(step)
