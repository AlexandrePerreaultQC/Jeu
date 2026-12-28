extends RefCounted
## Ressort amorti : une valeur rejoint sa cible avec de l'élan, la dépasse un peu et revient. C'est ce
## qui donne du poids à une queue, une tête, une cape. Calcul exact, le même à toute cadence d'image.
## L'état est un Vector2 : la valeur, puis sa vitesse.


## quick : vivacité (rad/s, 4 lourd, 12 vif) ; loose : 0 aucun rebond, vers 1 il oscille longtemps.
static func pull(state: Vector2, to: float, quick: float, loose: float, delta: float) -> Vector2:
	var damp := clampf(1.0 - loose, 0.02, 0.999)
	var wave := quick * sqrt(1.0 - damp * damp)
	var fade := exp(-damp * quick * delta)
	var away := state.x - to
	var side := (state.y + damp * quick * away) / wave
	var c := cos(wave * delta)
	var s := sin(wave * delta)
	return Vector2(to + fade * (away * c + side * s),
			fade * (state.y * c - (damp * quick * side + wave * away) * s))
