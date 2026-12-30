extends Node3D
## L'arme qu'un boss lance au bout de son cordage : elle quitte sa main, file jusqu'au bout de la zone,
## s'y abat, puis il la hale à lui en la traînant au sol. boss_view.gd la lance (cast) et lui montre sa
## main à chaque image (carry). Comme pour ce que lancent les autres attaques (zone_things.gd), l'impact
## tombe au milieu du vol. Apparence seule.

const Dust := preload("res://src/view/dust.gd")

const LOB := 0.015         ## son vol monte de cette part de sa longueur : tendu, à hauteur de ceux qu'elle frappe
const DIVE := -0.22        ## rad : elle s'abat la tête un peu plus basse
const TURNED := 0.35       ## part du vol pour passer de la pose de sa main à celle du vol
const CAUGHT := 0.68       ## à cette part du retour, elle quitte le sol pour sa main
const RUTS := 2.0          ## traînée, elle lève un nuage tous les tant de mètres
## La corde : morceaux, épaisseur (m), teinte ; slack : part de sa longueur dont elle pend, en vol puis tirée.
const ROPE := {"parts": 18, "thick": 0.07, "color": Color(0.45, 0.34, 0.21), "slack": [0.045, 0.012]}

static var _piece: CylinderMesh ## un morceau de corde, gardé pour toute la séance

var _how := {}             ## « flies » du geste (boss_gestures.gd) : out, vol ; stay, plantée ; back, retour (s)
var _gone := INF           ## secondes depuis l'impact, négatif avant
var _from := Transform3D.IDENTITY
var _end := Transform3D.IDENTITY ## où elle s'abat
var _tail := 0.0           ## de sa poignée au bout où la corde est nouée (m, taille 1)
var _head := Vector3.ZERO  ## son autre bout, dans son repère (m, taille 1)
var _bed := 0.0            ## hauteur du sol là-bas
var _landed := false
var _dragged := 0.0
var _rope: MultiMeshInstance3D


## Dans « seconds », elle s'abattra, tête la première, en « tip » (au sol, dans le monde). reach, tail :
## de sa poignée à ses deux bouts (m, taille 1) ; thick : ce qu'elle a sous son axe.
func cast(how: Dictionary, seconds: float, from: Vector3, tip: Vector3, size: float, reach: float, tail: float, thick: float) -> void:
	_how = how
	_gone = -seconds
	_landed = false
	_dragged = 0.0
	_tail = tail
	_head = Vector3(0, 0, -reach)
	_bed = tip.y
	var way := (tip - from) * Vector3(1, 0, 1)
	var basis := Basis.looking_at(way.normalized() if way.length() > 0.01 else Vector3.FORWARD) * Basis(Vector3.RIGHT, DIVE)
	_end = Transform3D(basis * Basis.from_scale(Vector3.ONE * size), Vector3.ZERO)
	_end.origin = tip + Vector3.UP * thick * size - _end.basis * Vector3(0, 0, -reach)


## dead : pas encore lancée, elle reste à son poing ; en vol, elle finit de tomber ; au sol, elle y reste.
func advance(delta: float, dead := false) -> void:
	if dead and not flying():
		return
	if dead:
		var fallen := 0.5 * float(_how.out) + float(_how.stay)
		if _gone < fallen + CAUGHT * float(_how.back):
			_gone = maxf(_gone, minf(_gone + delta, fallen))
			return
	_gone += delta


## Elle est hors de sa main.
func flying() -> bool:
	return not _how.is_empty() and _gone > -0.5 * float(_how.out) and _gone < 0.5 * float(_how.out) + float(_how.stay) + float(_how.back)


## La place de l'arme (dans le monde), quand sa main la tiendrait en « hand » ; tend la corde entre les deux.
func carry(hand: Transform3D) -> Transform3D:
	var out := flying()
	if out and _rope == null:
		_twist()
	if _rope != null:
		_rope.visible = out
	if not out:
		_from = hand
		return hand
	var half := 0.5 * float(_how.out)
	var now := _end
	var slack: float = ROPE.slack[0]
	if _gone < half: # elle file
		var u := (_gone + half) / float(_how.out)
		now = _from.interpolate_with(_end, smoothstep(0.0, TURNED, u))
		now.origin = _from.origin.lerp(_end.origin, u) + Vector3.UP * LOB * _from.origin.distance_to(_end.origin) * 4.0 * u * (1.0 - u)
		# Une grande massue qui pivote pointerait plus loin que là où elle s'abat (un rocher) : elle recule d'autant.
		var way := ((_end * _head - _end.origin) * Vector3(1, 0, 1)).normalized()
		now.origin -= way * maxf((now * _head - _end * _head).dot(way), 0.0)
	elif not _landed:
		_landed = true
		Dust.burst(self, Vector3(_end.origin.x, _bed, _end.origin.z), _end.basis.get_scale().x, 0.7)
	var back := (_gone - half - float(_how.stay)) / float(_how.back)
	if back > 0.0: # il la hale, puis elle remonte dans sa main
		var v := smoothstep(0.0, 1.0, back)
		var up := smoothstep(CAUGHT, 1.0, back)
		now = _end.interpolate_with(hand, up)
		now.origin = _end.origin.lerp(hand.origin, v)
		now.origin.y = lerpf(_end.origin.y, hand.origin.y, up)
		slack = ROPE.slack[1]
		var path := v * _end.origin.distance_to(hand.origin)
		if up <= 0.0 and path > _dragged:
			_dragged += RUTS
			Dust.puff(self, Vector3(now.origin.x, _bed, now.origin.z), 0.6)
	_stretch(hand.origin, now * Vector3(0, 0, _tail), slack)
	return now


## Tend la corde de « a » à « b », qui pend un peu.
func _stretch(a: Vector3, b: Vector3, slack: float) -> void:
	var parts := int(ROPE.parts)
	var sag := slack * a.distance_to(b)
	var was := a
	for k in parts:
		var u := (k + 1.0) / parts
		var to := a.lerp(b, u) + Vector3.DOWN * sag * 4.0 * u * (1.0 - u)
		to.y = maxf(to.y, minf(_bed + float(ROPE.thick), b.y))
		var along := to - was
		var turn := Basis(Quaternion(Vector3.UP, along.normalized())) if along.length() > 0.001 else Basis.IDENTITY
		_rope.multimesh.set_instance_transform(k, Transform3D(turn.scaled_local(Vector3(ROPE.thick, along.length(), ROPE.thick)), (was + to) * 0.5))
		was = to


func _twist() -> void:
	_rope = MultiMeshInstance3D.new()
	_rope.top_level = true
	_rope.multimesh = MultiMesh.new()
	_rope.multimesh.transform_format = MultiMesh.TRANSFORM_3D
	_rope.multimesh.mesh = _strand()
	_rope.multimesh.instance_count = int(ROPE.parts)
	add_child(_rope)


## Un morceau de corde et sa matière, les mêmes pour toutes.
static func _strand() -> Mesh:
	if _piece == null:
		_piece = CylinderMesh.new()
		_piece.top_radius = 1.0
		_piece.bottom_radius = 1.0
		_piece.height = 1.0
		_piece.radial_segments = 6
		_piece.rings = 1
		var paint := StandardMaterial3D.new()
		paint.albedo_color = ROPE.color
		_piece.material = paint
	return _piece


## Une corde tendue en « at », pour que la première d'une partie n'arrête pas l'image (warmup.gd).
static func sample(parent: Node3D, at: Vector3) -> void:
	var one := new()
	parent.add_child(one)
	one._twist()
	one._stretch(at, at + Vector3.RIGHT, 0.0)
