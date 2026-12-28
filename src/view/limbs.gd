extends RefCounted
## Bras et jambes à deux os : où plier le coude ou le genou pour que la main ou le pied
## arrive au point voulu. Calcul seul, sans nœud.

const SLACK := 0.004 ## un membre ne se tend jamais tout à fait (m)


## Os du haut et pli de l'articulation pour aller de « root » à « target ». a, b : longueurs ;
## pole : côté où pointe le coude ou le genou ; way : 1 pour un bras (l'avant-bras revient vers
## l'avant), -1 pour une jambe. Rend [Basis du haut, pli en radians, toujours positif].
static func solve(root: Vector3, target: Vector3, a: float, b: float, pole: Vector3, way: float) -> Array:
	var to := target - root
	var far := to.length()
	var dir := to / far if far > 0.0001 else Vector3.DOWN
	var reach := clampf(far, absf(a - b) + SLACK, a + b - SLACK)
	var cos_root := clampf((a * a + reach * reach - b * b) / (2.0 * a * reach), -1.0, 1.0)
	var sin_root := sqrt(1.0 - cos_root * cos_root)
	var bend := PI - acos(clampf((a * a + b * b - reach * reach) / (2.0 * a * b), -1.0, 1.0))
	var side := pole - dir * pole.dot(dir)
	if side.length_squared() < 0.0001:
		side = Vector3(0, dir.z, -dir.y) if absf(dir.x) < 0.9 else Vector3.UP
		side -= dir * side.dot(dir)
	side = side.normalized()
	var upper := dir * cos_root + side * sin_root
	var z := (side * cos_root - dir * sin_root) * way
	return [Basis((-upper).cross(z), -upper, z), bend]


## Chemin d'un pied en l'air, à plat : de a à b, en partant et en arrivant à la vitesse « along » (chemin
## par pas), pour qu'il quitte et touche le sol sans à-coup. s : part du pas, 0 à 1.
static func swing(a: Vector3, b: Vector3, along: Vector3, s: float) -> Vector3:
	var s2 := s * s
	var s3 := s2 * s
	return a * (2.0 * s3 - 3.0 * s2 + 1.0) + b * (3.0 * s2 - 2.0 * s3) + along * (2.0 * s3 - 3.0 * s2 + s)
