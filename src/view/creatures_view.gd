extends Node3D
## Affiche les animaux et les habitants connus du client. Ne lit que MatchClient.

const MatchClient := preload("res://src/net/match_client.gd")
const Catalog := preload("res://src/creatures/creature_catalog.gd")
const AnimalView := preload("res://src/view/animal_view.gd")
const ResidentView := preload("res://src/view/resident_view.gd")
const BossView := preload("res://src/view/boss_view.gd")
const Cosmetics := preload("res://src/game/cosmetics.gd")

const GRACE := 0.25 ## avant de retirer un disparu : le message de mort peut suivre

var _client: MatchClient
var _views := {}    ## numéro -> AnimalView ou ResidentView
var _missing := {}  ## numéro -> secondes d'absence


func setup(client: MatchClient) -> void:
	_client = client
	client.fighter_attacked.connect(func(id: int, weapon: String) -> void: _tell(id, "play_attack", [weapon]))
	client.fighter_hurt.connect(func(id: int, _by: int, _amount: float) -> void: _tell(id, "play_hurt", []))
	client.fighter_blocked.connect(func(id: int, _by: int, parry: bool, broken: bool) -> void:
		_tell(id, "play_block", [parry, broken]))
	client.creature_slain.connect(_on_slain)
	client.boss_warned.connect(func(id: int, move: String, zones: Array, seconds: float) -> void:
		_tell(id, "play_warn", [move, zones, seconds]))


## Montée, une bête porte la robe choisie par son cavalier.
func _coat(id: int, info: Dictionary) -> void:
	if _views[id] is AnimalView:
		var rider: int = info.get("rider", 0)
		_views[id].set_coat("naturelle" if rider == 0 else
				Cosmetics.decode(_client.looks.get(rider, "")).horse)


func _drop(id: int) -> void:
	if _views.has(id):
		_views[id].queue_free()
		_views.erase(id)


func _tell(id: int, method: String, args: Array) -> void:
	if _views.has(id):
		_views[id].callv(method, args)


func _on_slain(id: int, _by: int, _kind: String) -> void:
	_tell(id, "play_death", []) # la vue se supprime seule
	_views.erase(id)
	_missing.erase(id)


func _process(delta: float) -> void:
	if _client == null:
		return
	for id: int in _client.creatures:
		var info: Dictionary = _client.creatures[id]
		_missing.erase(id)
		if info.get("rider", 0) == _client.my_id and _client.my_id != 0:
			_drop(id) # la monture du joueur est dessinée avec lui
			continue
		if _views.has(id):
			_views[id].apply(info)
			_coat(id, info)
			continue
		var view: Node3D = BossView.new() if Catalog.KINDS[info.kind].has("moves") \
				else ResidentView.new() if Catalog.is_resident(info.kind) else AnimalView.new()
		view.delay = _client.view_delay
		add_child(view)
		view.setup(info)
		_views[id] = view
		_coat(id, info)
	for id: int in _views.keys():
		if _client.creatures.has(id):
			continue
		_missing[id] = float(_missing.get(id, 0.0)) + delta
		if _missing[id] >= GRACE:
			_views[id].queue_free()
			_views.erase(id)
			_missing.erase(id)
