extends Node3D
## Affiche les animaux et les habitants connus du client. Ne lit que MatchClient.

const MatchClient := preload("res://src/net/match_client.gd")
const Catalog := preload("res://src/creatures/creature_catalog.gd")
const AnimalView := preload("res://src/view/animal_view.gd")
const CaveBeastView := preload("res://src/view/cave_beast_view.gd")
const FighterView := preload("res://src/view/fighter_view.gd")
const ResidentView := preload("res://src/view/resident_view.gd")
const BossView := preload("res://src/view/boss_view.gd")
const CartView := preload("res://src/view/cart_view.gd")
const DragonView := preload("res://src/view/dragon_view.gd")
const ZoneMarks := preload("res://src/view/zone_marks.gd")
const Footing := preload("res://src/view/footing.gd")
const IslandData := preload("res://src/world/island_data.gd")
const Cosmetics := preload("res://src/game/cosmetics.gd")
const Sounds := preload("res://src/audio/sound_catalog.gd")

## Vue d'une créature dont le catalogue nomme la sienne (« view »).
const VIEWS := {"dragon": DragonView}
const GRACE := 0.25 ## avant de retirer un disparu : le message de mort peut suivre

var _client: MatchClient
var _data: IslandData
var _mounts := {}  ## cavalier -> sa monture (ids)
var _views := {}    ## numéro -> AnimalView ou ResidentView
var _missing := {}  ## numéro -> secondes d'absence
var _applied := {}  ## numéro -> dernier état montré


## data : l'île, pour que les zones d'attaque suivent son relief.
func setup(client: MatchClient, data: IslandData = null) -> void:
	_client = client
	_data = data
	ZoneMarks.ground = data.height_at if data != null else Callable()
	Footing.ground = data.surface_at if data != null else Callable()
	Footing.water = data.water_depth if data != null else Callable()
	client.fighter_attacked.connect(func(id: int, weapon: String) -> void: _tell(id, "play_attack", [weapon]))
	client.fighter_hurt.connect(func(id: int, _by: int, _amount: float) -> void:
		if person(id) == null: # une personne recule selon d'où vient le coup : match_view.gd le sait
			_tell(id, "play_hurt", []))
	client.fighter_blocked.connect(func(id: int, _by: int, parry: bool, broken: bool) -> void:
		_tell(id, "play_block", [parry, broken]))
	client.creature_slain.connect(_on_slain)
	client.boss_warned.connect(func(id: int, move: String, zones: Array, seconds: float) -> void:
		_tell(id, "play_warn", [move, zones, seconds]))
	client.boss_rested.connect(func(id: int, seconds: float, spent: bool) -> void:
		_tell(id, "play_rest", [seconds, spent]))
	client.dragon_news.connect(func(what: String, _info: Dictionary) -> void:
		if Sounds.VOICE_NEWS.has(what):
			_tell(client.dragon.get("c", {}).get("id", 0), "say", [Sounds.VOICE_NEWS[what]]))


## Montée, une bête porte la robe choisie par son cavalier.
func _coat(id: int, info: Dictionary) -> void:
	if _views[id] is AnimalView:
		var rider: int = info.get("rider", 0)
		_views[id].set_coat("naturelle" if rider == 0 else
				Cosmetics.decode(_client.looks.get(rider, "")).horse)


## Ce que fait la selle du cavalier « rider » (animal_view.gd, seat()), vide s'il est à pied
## ou si sa monture n'est pas affichée.
func seat_of(rider: int) -> Dictionary:
	var view: Variant = _views.get(_mounts.get(rider, 0))
	return view.seat() if view is AnimalView else {}


## La tête d'un habitant affiché, INF s'il ne l'est pas.
func head_of(id: int) -> Vector3:
	var view: Variant = _views.get(id)
	return view.head() if view is ResidentView else Vector3.INF


## Cet habitant travaille à ce poste (work_view.gd).
func work(id: int, place: String, yaw: float, clock: float, mark: Vector3) -> void:
	if _views.get(id) is ResidentView:
		_views[id].work(place, yaw, clock, mark)


## Cet habitant est à cet endroit, tant qu'on le lui redit (work_view.gd).
func be_in(id: int, place: String) -> void:
	if _views.get(id) is ResidentView:
		_views[id].be_in(place)


## Cet habitant se tourne vers ce point, tant qu'on le lui redit.
func look_toward(id: int, point: Vector3) -> void:
	var view: Variant = _views.get(id)
	if view is ResidentView:
		view.look_toward(point)


## La vue d'une sorte de créature, encore vide (setup).
## Où est assis le passager de la charrette « id » (cart_view.gd), vide si elle n'est pas en vue.
func passenger_place(id: int) -> Dictionary:
	var view: Variant = _views.get(id)
	return view.passenger_place() if view is CartView else {}


static func make(kind: String) -> Node3D:
	var entry: Dictionary = Catalog.KINDS[kind]
	return CartView.new() if entry.has("cart") \
			else BossView.new() if entry.has("figure") \
			else VIEWS[entry.view].new() if entry.has("view") \
			else ResidentView.new() if Catalog.is_resident(kind) \
			else CaveBeastView.new() if AnimalView.SHAPES[kind].has("form") else AnimalView.new()


## La personne affichée sous ce numéro, ou rien.
func person(id: int) -> FighterView:
	return _views.get(id) as FighterView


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
		if info.get("rider", 0) != 0:
			_mounts[info.rider] = id
		if info.get("rider", 0) == _client.my_id and _client.my_id != 0:
			_drop(id) # la monture du joueur est dessinée avec lui
			continue
		if _views.has(id):
			_views[id].delay = _client.view_delay
			if not is_same(info, _applied.get(id)): # le même instantané sert à plusieurs images
				_views[id].apply(info)
				_applied[id] = info
				_coat(id, info)
			continue
		var view := make(info.kind)
		view.delay = _client.view_delay
		if view is CartView:
			view.style = CartView.style_of(_data, _client.convoy_from, info.pos)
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
