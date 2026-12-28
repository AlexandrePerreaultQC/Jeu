extends RefCounted
## Les membres d'un dragon : leurs mesures, comment ils plient (shaders/dragon.gdshader), et quel angle
## donner à une aile ou à une patte pour que le poignet ou le pied arrive au point voulu. Calcul seul.
## Repère du corps : -Z devant, sol à y = 0, en mètres à la taille 1. L'aile gauche est le miroir de la droite.

const DragonShader := preload("res://shaders/dragon.gdshader")

## neck, tail : [attache, tronçons, longueur d'un tronçon, rapetissement d'un tronçon au suivant]. elbow,
## wrist : vus de l'épaule ; fingers : du poignet au bout des doigts, ouverts puis refermés (m) ; knee : de la
## hanche ; ankle : du genou ; sole : la cheville au-dessus du sol ; claw : le poignet posé au-dessus du sol ;
## jaw, mouth : vus de la nuque.
const SHAPE := {"size": 1.25,
		"neck": [Vector3(0, 2.72, -2.15), 3, 1.0, 0.93], "jaw": Vector3(0, -0.14, -0.18), "mouth": Vector3(0, -0.1, -1.3),
		"tail": [Vector3(0, 2.02, 2.55), 6, 1.1, 0.84],
		"shoulder": Vector3(0.78, 2.72, -1.05), "elbow": Vector3(1.45, 0.0, 0.35), "wrist": Vector3(3.3, 0.10, -0.5), "claw": 0.20, "fingers": [4.4, 1.2],
		"hip": Vector3(0.55, 2.10, 1.15), "knee": Vector3(0, -1.0, -0.45), "ankle": Vector3(0, -0.85, 0.27), "sole": 0.27}
## Comment plie chaque pièce : [son genre dans le shader, son articulation, demi-largeur du pli].
const BENDS := {
	"cou": [1, Vector3(0, 0, -1.0), 0.45], "queue": [1, Vector3(0, 0, 1.1), 0.45],
	"aile": [2, Vector3(3.3, 0.10, -0.5), 0.35], "main": [3, Vector3.ZERO, 0.0],
	"jarret": [4, Vector3(0, -0.85, 0.27), 0.12], "corps": [5, Vector3(0, 2.3, -0.4), 0.0],
}
const TAUT := 0.985 ## une aile ou une patte ne se tend jamais tout à fait (part)


## Donne à cette pièce la matière qui plie comme elle : une copie, les autres gardent la leur.
static func dress(node: MeshInstance3D, piece: String, side := 1.0) -> void:
	if not BENDS.has(piece):
		return
	var paint: ShaderMaterial = node.material_override.duplicate()
	paint.shader = DragonShader
	paint.set_shader_parameter("piece", BENDS[piece][0])
	paint.set_shader_parameter("joint", BENDS[piece][1])
	paint.set_shader_parameter("blend", BENDS[piece][2])
	paint.set_shader_parameter("elbow", SHAPE.elbow)
	paint.set_shader_parameter("side", side)
	node.material_override = paint


## L'aile libre : levée, avancée, et tournée autour de son bras (bord d'attaque levé), en radians.
static func spread(lift: float, sweep: float, feather: float) -> Basis:
	return Basis(Vector3.UP, sweep) * Basis(Vector3.BACK, lift) * Basis(Vector3.RIGHT, feather)


## L'aile droite en appui : son poignet va en « to », vu de l'épaule, le coude en l'air. Rend [Basis de
## l'aile, pli du coude (rad, moins : l'avant-bras vers le bas)].
static func prop(to: Vector3) -> Array:
	var wrist: Vector3 = SHAPE.wrist
	var a: float = SHAPE.elbow.x
	var b := Vector2(wrist.x - a, wrist.y).length()
	var far := maxf(to.length(), 0.01)
	var way := to / far
	# La toile pend vers l'arrière, d'équerre avec le bras ; le poignet est un peu en avant de cette équerre.
	var lead := clampf(wrist.z / far, -0.9, 0.9)
	var back := (Vector3.BACK - way * way.z).normalized() * sqrt(1.0 - lead * lead) + way * lead
	var flat := to - back * wrist.z
	var reach := clampf(flat.length(), absf(a - b) + 0.01, (a + b) * TAUT)
	var line := flat.normalized()
	var open := acos(clampf((a * a + reach * reach - b * b) / (2.0 * a * reach), -1.0, 1.0))
	var arm := line * cos(open) + back.cross(line) * sin(open)
	var inside := acos(clampf((a * a + b * b - reach * reach) / (2.0 * a * b), -1.0, 1.0))
	return [Basis(arm, back.cross(arm), back), inside - PI - atan2(wrist.y, wrist.x - a)]


## Où est le poignet dans le repère de l'aile droite, coude plié d'autant.
static func wrist_at(bend: float) -> Vector3:
	var hinge := Vector3(SHAPE.elbow.x, 0, 0)
	return hinge + ((SHAPE.wrist as Vector3) - hinge).rotated(Vector3.BACK, bend)


## L'aile droite ouverte ne passe pas sous le sol : elle s'y couche, la main à plat. body : le corps (son
## miroir, pour l'aile gauche) ; ground : hauteur du sol ; bend : pli du coude ; hand : main relevée ; shut :
## doigts refermés (part). Rend [Basis de l'aile, main relevée].
static func laid(body: Transform3D, wing: Basis, bend: float, hand: float, shut: float, ground: float) -> Array:
	var down := ground + float(SHAPE.claw) - (body * (SHAPE.shoulder as Vector3)).y
	var wrist := body.basis * wing * wrist_at(bend)
	if wrist.y < down: # elle remonte autour de l'axe du corps, juste assez
		var along := body.basis.z * body.basis.z.dot(wrist)
		var circle := Vector2((wrist - along).y, body.basis.z.cross(wrist).y)
		wing = Basis(Vector3.BACK, circle.angle() - acos(clampf((down - along.y) / maxf(circle.length(), 0.01), -1.0, 1.0))) * wing
		wrist = body.basis * wing * wrist_at(bend)
	var fore := body.basis * wing * Basis(Vector3.BACK, bend)
	var slope := Vector2(fore.y.y, fore.x.y)
	var long := lerpf(SHAPE.fingers[0], SHAPE.fingers[1], shut) * maxf(slope.length(), 0.01)
	return [wing, maxf(hand, asin(clampf((down - wrist.y) / long, -1.0, 1.0)) - slope.angle())]


## Une patte : la cheville va en « to », vue de la hanche, le genou devant, du côté où le pied est tourné
## (yaw). Rend [Basis de la cuisse, pli du genou].
static func stand(to: Vector3, yaw := 0.0) -> Array:
	var thigh: Vector3 = SHAPE.knee
	var shin: Vector3 = SHAPE.ankle
	var a := thigh.length()
	var b := shin.length()
	var way := to.normalized()
	var reach := clampf(to.length(), absf(a - b) + 0.01, (a + b) * TAUT)
	var hinge := way.cross(Vector3.FORWARD.rotated(Vector3.UP, yaw)).normalized()
	var ahead := hinge.cross(way)
	var open := acos(clampf((a * a + reach * reach - b * b) / (2.0 * a * reach), -1.0, 1.0))
	var upper := way * cos(open) + ahead * sin(open)
	var lower := (way * reach - upper * a) / b
	var turned := _aimed(thigh, hinge, upper)
	var knee := (turned.inverse() * _aimed(shin, hinge, lower)).y
	return [turned, atan2(knee.z, knee.y)]


## La rotation qui couche l'os « bone » (repère de sa pièce, dans le plan y, z) selon « way », autour de « hinge ».
static func _aimed(bone: Vector3, hinge: Vector3, way: Vector3) -> Basis:
	var rest := bone.normalized()
	return Basis(hinge, way, hinge.cross(way)) * Basis(Vector3.RIGHT, rest, Vector3.RIGHT.cross(rest)).transposed()


## Le miroir, pour l'aile gauche.
static func mirrored(basis: Basis) -> Basis:
	var across := Vector3(-1, 1, 1)
	return Basis(-basis.x * across, basis.y * across, basis.z * across)
