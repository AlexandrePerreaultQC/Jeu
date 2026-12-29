extends Node3D
## Notre navire en début de partie : arrêté au large de la plage où l'on débarque, il attend le
## retour de sa barque, puis reprend sa route autour de l'île et disparaît au loin.
## Apparence seule : chacun ne voit que le sien, et rien ne s'y heurte.

const IslandData := preload("res://src/world/island_data.gd")
const BoatView := preload("res://src/view/boat_view.gd")
const Settings := preload("res://src/view/voyage/voyage_settings.gd")
const Route := preload("res://src/view/voyage/voyage_route.gd")
const ShipView := preload("res://src/view/voyage/ship_view.gd")

var ship: ShipView ## null : pas encore arrivé, ou reparti

var _route: Route
var _way := 0.0
var _boat: BoatView      ## la barque qui revient, null sinon
var _rowed := 0.0        ## secondes depuis que je suis à terre
var _back := 0.0         ## mètres reculés pour quitter le sable
var _sailed := -1.0      ## secondes depuis le retour de la barque, -1 avant


## Pendant le chargement : la route se calcule une seule fois.
func setup(data: IslandData) -> void:
	_route = Route.new(data)


## Le navire attend au large de cette plage.
func anchor(spot: Vector3) -> void:
	if ship == null:
		ship = ShipView.new(false)
		add_child(ship)
	_boat = null
	_sailed = -1.0
	_way = _route.abreast(spot)
	ship.transform = _route.at(_way)


## La barque, vide, doit revenir à bord.
func recall(boat: BoatView) -> void:
	_boat = boat
	_rowed = 0.0
	_back = 0.0


func rowing() -> bool:
	return _boat != null


func row(delta: float) -> void:
	_rowed += delta
	if _rowed < Settings.PUSH_OFF.wait:
		_boat.advance(delta, 0.0, true)
		return
	if _back < Settings.PUSH_OFF.back: # elle recule, la proue encore vers la plage
		var step: float = Settings.PUSH_OFF.speed * delta
		_back += step
		_boat.position += _boat.basis.z * step
		_boat.advance(delta, 0.0, false)
		return
	var way := ship.transform * Settings.ALONGSIDE - _boat.position
	way.y = 0.0
	if way.length() < Settings.ARRIVED or _rowed > Settings.ROW_LIMIT:
		_boat = null
		_sailed = 0.0
		return
	_boat.rotation.y = rotate_toward(_boat.rotation.y, atan2(-way.x, -way.z), Settings.ROW_TURN * delta)
	# Presque sur place tant que la proue n'est pas tournée vers le navire.
	var speed := Settings.ROW_SPEED * maxf(-_boat.basis.z.dot(way.normalized()), 0.1)
	_boat.position -= _boat.basis.z * speed * delta
	_boat.advance(delta, speed, false)


func advance(delta: float) -> void:
	if ship == null:
		return
	var pace := 0.0
	if _sailed >= 0.0:
		_sailed += delta
		pace = smoothstep(0.0, Settings.GATHER, _sailed - Settings.HOIST)
		_way += Settings.SPEED * pace * delta
		ship.transform = _route.at(_way)
		if _sailed > Settings.AWAY:
			ship.queue_free()
			ship = null
			return
	ship.advance(delta, pace)
