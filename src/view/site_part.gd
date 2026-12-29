extends Node3D
## Une pièce à part d'un lieu au modèle d'un seul tenant (site_model.gd) : statue, porte, œuf, feu qui court… Ce
## qui luit sur elle, ses flammes, ses halos, ses lueurs au sol et sa lanterne s'éveillent ensemble. Elle tourne,
## s'étire et tremble autour du milieu de son pied. Affichage seul.
##
## Interface : setup(lieu, pièce, xf, sol) la pose ; wake l'éveille, run(from, reach) y fait courir un feu, sleep(éveil)
## la montre déjà là où il n'est pas encore, broken_at(part) la brise à cette part de sa hauteur, shake(force) la secoue, shift, turn et stretch la déplacent,
## la tournent et l'étirent, lamp() rend sa lanterne, tall() sa hauteur. follow(delta, nuit) à chaque image.

const SiteModel := preload("res://src/view/site_model.gd")
const SiteGlows := preload("res://src/view/site_glows.gd")
const Settings := preload("res://src/view/site_settings.gd")

const BY_DAY := 0.4         ## part de leur éclat que gardent en plein jour halos et lueurs
const LEAST := 0.01         ## un écart d'éveil plus petit ne se voit pas
const TREMBLE := Vector3(31.0, 0.0, 43.0) ## rad/s : elle tremble de travers, jamais en rond

var wake := 1.0             ## 0, éteinte ; 1, comme sur le modèle ; plus, réveillée
var shift := Vector3.ZERO   ## où elle a bougé, dans le repère de l'île
var turn := 0.0             ## de combien elle a tourné (radians)
var stretch := Vector3.ONE

var _home := Transform3D.IDENTITY
var _solids: Array[MeshInstance3D] = []
var _glows: Array[MultiMeshInstance3D] = []  ## halos et lueurs : pâles le jour
var _flames: Array[MultiMeshInstance3D] = []
var _lamp: Array = []                         ## [x, y, z, couleur, portée, force], dans son propre repère
var _box := AABB()
var _shaken := 0.0
var _clock := 0.0
var _told := [-1.0, -1.0]                     ## éveil déjà donné aux formes et aux halos


## xf : du repère du lieu à l'île. ground : Callable(Vector2) -> hauteur du sol, pour ses lueurs.
func setup(place: String, part: String, xf: Transform3D, ground := Callable()) -> void:
	name = part
	var body := Node3D.new()
	add_child(body)
	_solids = SiteModel.build(body, place, part)
	for k in _solids.size():
		var box := _solids[k].mesh.get_aabb()
		_box = box if k == 0 else _box.merge(box)
	var foot := Vector3(_box.get_center().x, _box.position.y, _box.get_center().z)
	body.position = -foot
	_home = xf * SiteModel.frame(place, part).translated_local(foot)
	transform = _home
	var fires := SiteModel.fires(place, part)
	_flames = SiteGlows.flames(body, fires.flames)
	_glows = SiteGlows.halos(body, fires.halos)
	if ground.is_valid() and not fires.pools.is_empty():
		var back := (_home.translated_local(-foot)).affine_inverse()
		var places: Array[Transform3D] = []
		for p: Array in fires.pools:
			places.append(back * lying(back.affine_inverse() * Vector3(p[0], p[1], p[2]), float(p[4]), ground))
		_glows.append_array(SiteGlows.pools(body, fires.pools, places))
	if not fires.lights.is_empty():
		_lamp = fires.lights[0]


## Une lueur ronde posée à plat sur le sol sous « at », penchée comme lui : le plan de la lueur, z vers le haut.
static func lying(at: Vector3, radius: float, ground: Callable) -> Transform3D:
	var reach := radius * 0.6
	var y := func(x: float, z: float) -> float: return ground.call(Vector2(at.x + x, at.z + z))
	var up := Vector3(y.call(-reach, 0.0) - y.call(reach, 0.0), reach * 2.0, y.call(0.0, -reach) - y.call(0.0, reach)).normalized()
	var side := Vector3.BACK.cross(up).normalized() if absf(up.x) < 0.9 else Vector3.UP.cross(up).normalized()
	var foot := Vector3(at.x, float(y.call(0.0, 0.0)), at.z) + up * float(Settings.POOL.lift)
	return Transform3D(Basis(side, up.cross(side), up), foot)


func tall() -> float:
	return _box.size.y


## Le milieu de son pied, dans l'île.
func foot() -> Vector3:
	return _home.origin


## Un feu la parcourt depuis ce point de l'île : il est rendu à « reach » mètres ; négatif : il est partout.
func run(from: Vector3, reach: float) -> void:
	var near := (_home.affine_inverse() * from) - (get_child(0) as Node3D).position
	for node in _solids:
		node.set_instance_shader_parameter("front", Vector4(near.x, near.y, near.z, reach))
	for node: MultiMeshInstance3D in _flames + _glows:
		node.set_instance_shader_parameter("front", Vector4(from.x, from.y, from.z, reach))


## Au repos et là où le feu n'est pas encore, elle garde cet éveil, au lieu de ne pas paraître.
func sleep(rest: float) -> void:
	wake = rest
	for node: GeometryInstance3D in _solids + _flames + _glows:
		node.set_instance_shader_parameter("dull", rest)


## De ce point de l'île à son coin le plus loin.
func farthest(from: Vector3) -> float:
	var near := (_home.affine_inverse() * from) - (get_child(0) as Node3D).position
	var far := 0.0
	for k in 8:
		far = maxf(far, _box.get_endpoint(k).distance_to(near))
	return far


## Brisée à cette part de sa hauteur ; on voit alors son dedans.
func broken_at(part: float) -> void:
	for node in _solids:
		node.set_instance_shader_parameter("broken", _box.position.y + _box.size.y * part)


## Elle tremble, de tant de mètres à son sommet, pour cette image et les suivantes ; 0 l'arrête.
func shake(force: float) -> void:
	_shaken = force


## [endroit dans l'île, couleur, portée, force], ou rien si elle n'éclaire pas.
func lamp() -> Array:
	if _lamp.is_empty() or not visible or wake <= LEAST:
		return []
	return [(get_child(0) as Node3D).global_transform * Vector3(_lamp[0], _lamp[1], _lamp[2]), Color(String(_lamp[3])), float(_lamp[4]),
			float(_lamp[5]) * wake]


## night : de 0 (jour) à 1 ; le jour, ses halos et ses lueurs pâlissent.
func follow(delta: float, night: float) -> void:
	_clock += delta
	var lean := Vector3(sin(_clock * TREMBLE.x), 0.0, sin(_clock * TREMBLE.z)) * _shaken / maxf(_box.size.y, 0.5)
	transform = Transform3D(Basis(Vector3.RIGHT, lean.x) * Basis(Vector3.BACK, lean.z) * Basis(Vector3.UP, turn) * _home.basis,
			_home.origin + shift).scaled_local(stretch)
	if absf(wake - float(_told[0])) > LEAST:
		_told[0] = wake
		for node: GeometryInstance3D in _solids + _flames:
			node.set_instance_shader_parameter("wake", wake)
	var glow := wake * lerpf(BY_DAY, 1.0, night)
	if absf(glow - float(_told[1])) > LEAST:
		_told[1] = glow
		for node in _glows:
			node.set_instance_shader_parameter("wake", glow)
			node.visible = glow > LEAST
