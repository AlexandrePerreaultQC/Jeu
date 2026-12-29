extends SceneTree
## Articulations souples (src/view/soft_joints.gd) : ce que chaque os tient, d'un côté comme de
## l'autre, et le tissu qui pend, poussé par les jambes sans jamais les suivre à l'envers.
## godot --headless --path . -s tests/joints_test.gd

const SoftJoints := preload("res://src/view/soft_joints.gd")
const Body := preload("res://src/view/body_parts.gd")
const ErrorCounter := preload("res://tests/error_counter.gd")

const BENDS := "res://shaders/body_bend.gdshaderinc" ## ce qui plie les corps, à l'écran
const STILL := 0.12 ## debout, une jupe ne s'écarte pas plus de l'aplomb (rad)
const PUSHED := 0.4 ## une cuisse levée écarte son panneau d'au moins cet angle (rad)
const THICK := 0.08 ## rayon d'une cuisse d'essai (m)
const KNEE_ROOM := 0.075 ## d'un genou levé au tissu qui le couvre, au moins (m)

var _errors := ErrorCounter.new()
var _checks := 0
var _failures := 0


func _initialize() -> void:
	OS.add_logger(_errors)
	_test_neck()
	_test_limbs()
	_test_hard()
	_test_belt()
	_test_waist()
	_test_load()
	_test_facets()
	_test_skirt()
	_test_thighs()
	_test_scabbard()
	print("RÉSUMÉ : %d vérification(s), %d échec(s), %d erreur(s) de script" % [_checks, _failures, _errors.count])
	quit(0 if _checks > 0 and _failures == 0 and _errors.count == 0 else 1)


func _check(ok: bool, what: String) -> void:
	_checks += 1
	if not ok:
		_failures += 1
		print("ÉCHEC : ", what)


## Les parts de ces points, réunis en un seul morceau.
func _parts(piece: String, points: Array[Vector3], material := "laine", joints := SoftJoints.HUMAN) -> PackedVector2Array:
	var arrays := []
	arrays.resize(Mesh.ARRAY_MAX)
	arrays[Mesh.ARRAY_VERTEX] = PackedVector3Array(points)
	var index := PackedInt32Array()
	for i in range(2, points.size()):
		index.append_array([0, i - 1, i])
	arrays[Mesh.ARRAY_INDEX] = index
	return SoftJoints.weights(arrays, piece, material, joints)


## Les nombres d'une ligne de body_bend.gdshaderinc, que les réglages d'ici doivent suivre.
func _numbers(shader: String, line: String) -> Array:
	var found := RegEx.create_from_string(line).search(shader)
	return Array(found.strings).slice(1).map(func(number: String) -> float: return number.to_float()) if found != null else []


## La gorge et le bas d'une barbe restent au buste, le visage suit la tête, et l'on passe sans à-coup.
func _test_neck() -> void:
	var points: Array[Vector3] = []
	for k in 40:
		points.append(Vector3(0, 1.62 - 0.01 * k, -0.08))
	var parts := _parts("habitant_tete", points)
	_check(parts[0].x == 0.0 and parts[9].x == 0.0, "le menton suit toute la tête")
	_check(parts[25].x == 1.0 and parts[39].x == 1.0, "le bas de la gorge et de la barbe reste au buste")
	for k in 39:
		_check(parts[k + 1].x >= parts[k].x and parts[k + 1].x - parts[k].x < 0.2, "le cou plie sans à-coup")


## Un membre gauche plie comme le droit, et une manche est tenue par le buste à l'épaule, libre au coude.
func _test_limbs() -> void:
	for limb: String in ["bras", "avant_bras", "cuisse", "tibia", "poing"]:
		var right: Array[Vector3] = []
		var left: Array[Vector3] = []
		for k in 30:
			var at := Vector3(0.05 * sin(k), 0.10 - 0.016 * k, 0.05 * cos(k))
			right.append(at)
			left.append(Vector3(-at.x, at.y, at.z))
		_check(_parts(limb + "_d", right) == _parts(limb + "_g", left), "%s : même pli des deux côtés" % limb)
	var sleeve := _parts("bras_d", [Vector3(-0.09, 0.06, 0), Vector3(0.0, -0.10, 0), Vector3(0.0, -0.32, 0)])
	_check(sleeve[0].x > 0.9 and sleeve[2].x < 0.1, "la manche est cousue au buste, puis suit le bras")
	_check(sleeve[1].y < 0.05 and sleeve[2].y > 0.8, "passé le coude, elle suit l'avant-bras")


## Une boucle ne se tord pas : tout son métal prend les mêmes parts. Une cotte de mailles, si.
func _test_hard() -> void:
	var across: Array[Vector3] = [Vector3(0.16, 1.40, -0.1), Vector3(0.30, 1.42, -0.1), Vector3(0.30, 1.36, -0.1)]
	var brooch := _parts("torse", across, "metal_broche")
	_check(brooch[0] == brooch[1] and brooch[1] == brooch[2], "le métal ne se tord pas")
	var mail := _parts("torse", across, "metal_maille")
	_check(mail[0] != mail[1], "une cotte de mailles suit le bras")


## Sous la ceinture tout pend, de la même façon pour la jupe et le manteau qui la couvre.
func _test_belt() -> void:
	var front := Vector3(0.05, 0.60, -0.15)
	var back := Vector3(0.05, 0.60, 0.15)
	var belt := Vector3(0.05, 0.95, -0.15)
	var skirt := _parts("bas", [front, back, belt])
	var coat := _parts("torse", [front, back, Vector3(0.05, 1.10, -0.15)])
	_check(is_equal_approx(skirt[0].x, 0.30) and skirt[0].y < 0.05 and skirt[1].y > 0.95, "devant, derrière et de combien elle pend")
	_check(skirt[0] == coat[0] and skirt[1] == coat[1], "le manteau pend comme la jupe")
	_check(skirt[2].x == 0.0 and coat[2] == Vector2.ZERO, "à la ceinture et au-dessus, rien ne pend")
	var hem := _parts("torse", [Vector3(0.05, float(SoftJoints.SKIRT.top) - SoftJoints.HEM / 2.0, -0.15), front, back])
	_check(hem[0].x == 0.0 and hem[0].y > 0.5, "juste sous la ceinture, un sommet arrondi au-dessus ne partirait pas avec un bras")


## Une rotation du bassin au buste, partagée comme dans body_bend.gdshaderinc : de combien le bassin tient ce sommet.
func _held(parts: Vector2, turn: Quaternion, piece: String) -> Quaternion:
	var fall := parts.x
	var held := 1.0 - smoothstep(SoftJoints.WAIST.x, SoftJoints.WAIST.y, float(SoftJoints.SKIRT.top) - fall) if fall > 0.0 else parts.y
	# Le buste est posé dans la poitrine et rendu au bassin ; la jupe, l'inverse.
	return turn * Quaternion.IDENTITY.slerp(turn.inverse(), held) if piece == "torse" else Quaternion.IDENTITY.slerp(turn, 1.0 - held)


## À la taille, jupe et buste tournent ensemble à chaque hauteur : la ceinture ne s'ouvre pas, une cape ne croise
## pas la robe. Le ventre passe du bassin à la poitrine sans à-coup.
func _test_waist() -> void:
	var turn := Quaternion.from_euler(Vector3(-0.3, 0.4, 0.1))
	var points: Array[Vector3] = []
	for k in 45:
		points.append(Vector3(0.05, 1.14 - 0.01 * k, -0.15))
	var skirt := _parts("bas", points)
	var bust := _parts("torse", points)
	var before := turn
	for k in points.size():
		var turned := _held(bust[k], turn, "torse")
		_check(turned.angle_to(_held(skirt[k], turn, "bas")) < 0.01, "à %.2f m, la jupe et le buste tournent ensemble" % points[k].y)
		_check(turned.angle_to(before) < 0.12 * turn.get_angle(), "à %.2f m, la taille plie sans à-coup" % points[k].y)
		before = turned
	_check(_held(bust[0], turn, "torse").angle_to(turn) < 0.01, "au-dessus, c'est la poitrine")
	_check(before.angle_to(Quaternion.IDENTITY) < 0.01, "au-dessous, c'est le bassin")
	var shader := FileAccess.get_file_as_string(BENDS)
	var bend := _numbers(shader, "vec2 BEND = vec2\\(([0-9.]+), ([0-9.]+)\\)")
	var top := _numbers(shader, "float TOP = ([0-9.]+);")
	_check(bend.size() == 2 and Vector2(bend[0], bend[1]) == SoftJoints.WAIST and top == [float(SoftJoints.SKIRT.top)], "body_bend.gdshaderinc plie la taille aux mêmes hauteurs (%s, %s)" % [bend, top])
	var side := _numbers(shader, "vec2 SIDE = vec2\\(([0-9.]+), ([0-9.]+)\\)")
	_check(side.size() == 2 and Vector2(side[0], side[1]) == SoftJoints.SKIRT.back and _numbers(shader, "float HEM = ([0-9.]+);") == [SoftJoints.HEM],
			"body_bend.gdshaderinc retrouve les parts d'une étoffe comme soft_joints.gd les donne (%s)" % [side])


## Une hotte ne se défait pas : ce que porte la poitrine (« charge » du .json) y tient d'un bloc, jusque sous la ceinture.
func _test_load() -> void:
	var joints := SoftJoints.HUMAN.duplicate()
	joints.loads = [AABB(Vector3(-0.4, 0.7, 0.15), Vector3(0.8, 0.9, 0.5))]
	var shelf: Array[Vector3] = [Vector3(-0.15, 0.85, 0.2), Vector3(0.15, 0.95, 0.4), Vector3(0.15, 1.05, 0.2)]
	_check(_parts("torse", shelf, "laine", joints) == PackedVector2Array([Vector2.ZERO, Vector2.ZERO, Vector2.ZERO]), "la poitrine porte la hotte d'un bloc")
	_check(_parts("torse", shelf)[0].x > 0.0, "sans charge, une étoffe pend")
	_check(_parts("bas", shelf, "laine", joints) == _parts("bas", shelf), "la jupe n'en porte pas")


## Un grand pan de cape, deux facettes cousues sur la diagonale, est coupé assez fin pour plier, sans s'ouvrir.
func _test_facets() -> void:
	var sheet := Rect2(-0.2, 0.4, 0.4, 0.8) # de part et d'autre de la ceinture
	var arrays := []
	arrays.resize(Mesh.ARRAY_MAX)
	var points := PackedVector3Array()
	for corner: Vector2 in [Vector2(0, 0), Vector2(1, 1), Vector2(1, 0), Vector2(0, 0), Vector2(0, 1), Vector2(1, 1)]:
		points.append(Vector3(sheet.position.x + corner.x * sheet.size.x, sheet.position.y + corner.y * sheet.size.y, 0.3))
	arrays[Mesh.ARRAY_VERTEX] = points
	arrays[Mesh.ARRAY_NORMAL] = PackedVector3Array([Vector3.BACK, Vector3.BACK, Vector3.BACK, Vector3.BACK, Vector3.BACK, Vector3.BACK])
	arrays[Mesh.ARRAY_TEX_UV] = PackedVector2Array([Vector2.ZERO, Vector2.ONE, Vector2.RIGHT, Vector2.ZERO, Vector2.DOWN, Vector2.ONE])
	arrays[Mesh.ARRAY_INDEX] = PackedInt32Array([0, 1, 2, 3, 4, 5])
	_check(SoftJoints.refined(arrays, "torse", "metal_plaque") == arrays, "une plaque de métal reste d'un bloc")
	_check(SoftJoints.refined(arrays, "bras_d", "laine") == arrays, "une manche garde ses facettes")
	var fine := SoftJoints.refined(arrays, "torse", "laine")
	_check(arrays[Mesh.ARRAY_VERTEX].size() == 6, "la surface d'origine ne change pas")
	var at: PackedVector3Array = fine[Mesh.ARRAY_VERTEX]
	var index: PackedInt32Array = fine[Mesh.ARRAY_INDEX]
	var area := 0.0 # négative : les facettes de ce pan tournent toutes dans le même sens
	var longest := 0.0
	var used := {} # arête, par ses deux bouts -> de combien de facettes elle est le bord
	for t in range(0, index.size(), 3):
		var a := at[index[t]]
		area += (at[index[t + 1]] - a).cross(at[index[t + 2]] - a).z / 2.0
		for k in 3:
			var ends := [at[index[t + k]], at[index[t + (k + 1) % 3]]]
			ends.sort()
			used[ends] = int(used.get(ends, 0)) + 1
			if minf(ends[0].y, ends[1].y) < float(SoftJoints.SKIRT.top):
				longest = maxf(longest, (ends[0] as Vector3).distance_to(ends[1]))
	_check(longest > 0.0 and longest <= SoftJoints.CREASE, "ce qui pend a de petites facettes (%.3f m)" % longest)
	_check(is_equal_approx(-area, sheet.get_area()), "elles couvrent tout le pan, une seule fois et du bon côté (%.4f)" % area)
	for ends: Array in used:
		var middle: Vector3 = (ends[0] + ends[1]) / 2.0
		var inside := sheet.grow(-0.0001).has_point(Vector2(middle.x, middle.y))
		_check(used[ends] == (2 if inside else 1), "aucune fente entre deux facettes, même à la couture")


## Un panneau, devant (forward 1) ou derrière (-1), pour une cuisse et un tibia à ces angles vers l'avant.
func _panel(thigh: float, shin: float, forward: float) -> Vector3:
	var hip := float(SoftJoints.SKIRT.top) - Body.HIP.y
	var knee := Vector2(sin(thigh), cos(thigh)) * -Body.KNEE.y
	var ankle := knee + Vector2(sin(shin), cos(shin)) * -Body.ANKLE.y
	return SoftJoints._panel(0.0, Vector2(knee.x * forward, hip + knee.y), Vector2(ankle.x * forward, hip + ankle.y))


## Un point du tissu vu de côté (vers le dehors, vers le bas), à cette distance sous la ceinture : comme
## sway(), dans body_bend.gdshaderinc.
func _cloth(panel: Vector3, fall: float, rounds: Vector2) -> Vector2:
	var high := fall * fall / (fall + rounds.x)
	var past := fall - panel.z
	var low := 0.5 * (past + sqrt(past * past + rounds.y * rounds.y) - sqrt(panel.z * panel.z + rounds.y * rounds.y) + panel.z)
	var before := Vector2(sin(panel.x), cos(panel.x) - 1.0)
	var after := Vector2(sin(panel.y), cos(panel.y) - 1.0)
	return Vector2(float(SoftJoints.SKIRT.out) + fall * tan(SoftJoints._flare(fall)), fall) + high * before + low * (after - before)


func _test_skirt() -> void:
	for forward: float in [1.0, -1.0]:
		var rest := _panel(0.0, 0.0, forward)
		_check(absf(rest.x) < STILL and absf(rest.y) < STILL, "debout, la jupe tombe droit (%.2f, %.2f)" % [rest.x, rest.y])
	var raised := [_panel(0.9, 0.0, 1.0), _panel(0.9, 0.0, -1.0)]
	_check(raised[0].x > PUSHED and raised[0].y < raised[0].x, "un genou levé pousse le devant, qui retombe après lui")
	_check(raised[1].x < STILL, "et ne tire pas le derrière dans la jambe")
	var read := _numbers(FileAccess.get_file_as_string(BENDS), "vec2 ROUND = vec2\\(([0-9.]+), ([0-9.]+)\\)")
	var rounds := Vector2(read[0], read[1]) if read.size() == 2 else Vector2.ZERO
	_check(is_equal_approx(rounds.x, SoftJoints.SKIRT.round), "l'arrondi à la ceinture est le même dans body_bend.gdshaderinc (%.3f)" % rounds.x)
	for stride: Array in [[0.5, 0.2], [0.9, 0.0], [1.35, -0.4]]: # le pas, le trot, la pleine course
		var panel := _panel(stride[0], stride[1], 1.0)
		var knee := Vector2(sin(stride[0]), cos(stride[0])) * -Body.KNEE.y + Vector2(0, float(SoftJoints.SKIRT.top) - Body.HIP.y)
		var nearest := Vector2.INF
		for k in range(1, 80):
			var way := _cloth(panel, 0.01 * k, rounds) - knee
			nearest = way if way.length() < nearest.length() else nearest
		_check(nearest.x > 0.0 and nearest.length() > KNEE_ROOM, "un genou levé reste sous l'étoffe (%.3f, %.3f)" % [nearest.x, nearest.y])
	_check(SoftJoints._drape(-PI / 2.0) < -0.2 and absf(SoftJoints._drape(PI / 2.0)) < STILL, "couché, l'étoffe se rabat sur les jambes et le sol l'arrête")
	var kicked := _panel(-0.3, -1.3, -1.0)
	_check(maxf(kicked.x, kicked.y) > PUSHED, "un talon levé pousse le derrière")
	var before := _panel(-0.6, -0.9, 1.0)
	for k in range(1, 61): # une foulée entière, sans saut d'une image à l'autre
		var now := _panel(-0.6 + 0.025 * k, -0.9 + 0.02 * k, 1.0)
		_check(now.is_finite() and absf(now.x - before.x) < 0.12 and absf(now.y - before.y) < 0.12, "la jupe suit la foulée sans à-coup")
		before = now


## Ce que le shader apprend d'une étoffe posée sur ces cuisses (angles vers l'avant, puis vers le dehors), le
## bassin basculé ainsi : left, right (sens d'une cuisse, et jusqu'où elle écarte le tissu), sides, flat.
func _hung(hips: Basis, left: Vector2, right := Vector2.ZERO) -> Dictionary:
	var cloth := MeshInstance3D.new()
	var thighs: Array[Basis] = [Basis.from_euler(Vector3(left.x, 0, -left.y)), Basis.from_euler(Vector3(right.x, 0, right.y))]
	var feet: Array[Basis] = [Basis.IDENTITY, Basis.IDENTITY]
	SoftJoints.hang([cloth] as Array[MeshInstance3D], hips, thighs, thighs, feet, THICK)
	var told := {"left": cloth.get_instance_shader_parameter(SoftJoints.THIGHS[0]), "right": cloth.get_instance_shader_parameter(SoftJoints.THIGHS[1]),
			"sides": cloth.get_instance_shader_parameter(&"hang_sides"), "flat": cloth.get_instance_shader_parameter(&"hang_flat")}
	cloth.free()
	return told


## Une cuisse levée écarte le tissu qui la touche ; sur un corps couché sur le côté, il se pose sur les jambes.
func _test_thighs() -> void:
	var shader := FileAccess.get_file_as_string(BENDS)
	var hip := _numbers(shader, "vec3 HIP = vec3\\(([0-9.]+), ([0-9.]+), ([0-9.]+)\\)")
	var long := _numbers(shader, "float THIGH = ([0-9.]+);")
	_check(hip.size() == 3 and Vector3(hip[0], hip[1], hip[2]).is_equal_approx(Body.HIP) and long.size() == 1 and is_equal_approx(long[0], -Body.KNEE.y),
			"body_bend.gdshaderinc connaît la place et la longueur des cuisses (%s, %s)" % [hip, long])
	var shoulder := _numbers(shader, "vec2 SHOULDER = vec2\\(([0-9.]+), ([0-9.]+)\\)")
	_check(shoulder.size() == 2 and Vector2(shoulder[0], shoulder[1]).is_equal_approx(Vector2(Body.SHOULDER.x, Body.SHOULDER.y)),
			"et celle des épaules (%s)" % [shoulder])
	var tube := SurfaceTool.new()
	tube.begin(Mesh.PRIMITIVE_TRIANGLES)
	for k in 24:
		tube.add_vertex(Vector3(THICK * cos(k), -0.015 * k, THICK * sin(k)))
	_check(is_equal_approx(SoftJoints.girth(tube.commit()), THICK) and SoftJoints.girth(null) == 0.0, "l'épaisseur d'une cuisse se lit sur sa maille")
	var step := _hung(Basis.IDENTITY, Vector2(0.3, 0.0))
	_check(step.left.w == 0.0 and step.right.w == 0.0, "un pas laisse le tissu où il est")
	var bent := _hung(Basis.IDENTITY, Vector2(1.2, 0.6))
	_check(bent.left.w > THICK and bent.right.w == 0.0, "une cuisse levée l'écarte jusqu'à sa peau (%s)" % bent.left)
	_check(bent.left.x < -0.2 and bent.left.z < -0.5 and bent.sides.x < -0.2, "et l'emporte vers le côté avec elle (%s, %s)" % [bent.left, bent.sides])
	var flats: Array = [Basis.IDENTITY, Basis(Vector3.RIGHT, PI / 2.0), Basis(Vector3.BACK, PI / 2.0)].map(func(way: Basis) -> float: return _hung(way, Vector2.ZERO).flat)
	_check(flats[0] == 0.0 and flats[1] < 0.01 and flats[2] > 0.5, "l'étoffe ne se pose sur les jambes que couché sur le côté (%s)" % [flats])


## Un long fourreau suit d'un seul élan le pan de derrière, garnitures comprises ; une dague pend comme l'étoffe.
func _test_scabbard() -> void:
	var sheath: Array[Vector3] = [Vector3(-0.2, 0.89, -0.02), Vector3(-0.2, 0.55, 0.02), Vector3(-0.2, 0.20, 0.2)]
	var leather := _parts("bas", sheath, "cuir_fourreau_long")
	_check(leather == _parts("bas", sheath, "metal_fourreau_long"), "sa pointe de métal le suit exactement")
	_check(leather[0].y == 1.0 and leather[1].y == 1.0 and leather[2].y == 1.0 and is_equal_approx(leather[2].x, 0.70), "il pend derrière, sur toute sa longueur (%s)" % [leather])
	_check(_parts("bas", sheath, "cuir_fourreau") == _parts("bas", sheath), "une dague pend comme l'étoffe")
	_check(_numbers(FileAccess.get_file_as_string(BENDS), "float STIFF = ([0-9.]+);") == [SoftJoints.STIFF_MARK],
			"body_bend.gdshaderinc le reconnaît")
