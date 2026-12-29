extends RefCounted
## Le vent de la montée du dragon. Des rafales descendent du sommet le long de la corniche : chacune se
## lève (on la voit et on l'entend venir), souffle (elle emporte vers le bas qui n'est pas à l'abri), puis
## retombe : c'est le moment d'avancer. L'abri est derrière les colonnes du sentier, du côté aval.
##
## Tout se calcule d'après l'heure de la partie et l'endroit : le serveur, les joueurs, les joueurs
## automatiques, l'image et le son en tirent chacun la même chose, sans rien s'envoyer. Aucun nœud de scène.
## Réglages : WIND, dragon_catalog.gd ; les colonnes : COLUMNS, dragon_layouts.gd (faites avec les modèles) ;
## dessin : view/wind_view.gd, qui refait ce calcul dans shaders/dragon_wind.gdshaderinc.
##
## Un endroit du sentier se dit « where » : (s, across), comme le rend DragonPlan.locate().

const Catalog := preload("res://src/world/dragon_catalog.gd")
const DragonPlan := preload("res://src/world/dragon_plan.gd")
const Layouts := preload("res://src/world/dragon_layouts.gd")

const WIND := Catalog.WIND
const RANK_STEP := 0.617   ## d'une rafale à la suivante, leur durée change sans se répéter
const NOWHERE := Vector2(-1.0, 0.0)
const HEAR_STEP := 6.0     ## pour savoir où elle passe au plus près de l'oreille (m de sentier)
const SHOWN := 0.5         ## elle n'emporte que là où l'œil la voit : au moins cette part de sa force


## [rang de la rafale, secondes depuis qu'elle s'est levée] à « s » mètres du plateau.
static func gust(s: float, time: float) -> Vector2:
	var here := time - s / float(WIND.front)
	var rank := floorf(here / float(WIND.every))
	return Vector2(rank, here - rank * float(WIND.every))


## Combien de temps souffle la rafale de ce rang (s).
static func blow_seconds(dragon: Dictionary, rank: float) -> float:
	return lerpf(WIND.blow[0], WIND.blow[1], fposmod(rank * RANK_STEP + float(dragon.gusts), 1.0))


## Force du vent hors des abris, pour l'œil et l'oreille : 0 (rien) à 1 (la rafale).
static func strength(dragon: Dictionary, s: float, time: float) -> float:
	return maxf(maxf(_swell(s, time) * float(WIND.swell), pressure(dragon, s, time)), float(WIND.breeze)) * _reach(s)


## Où elle en est quand elle se lève : 0 à 1, puis plus rien dès qu'elle emporte.
static func _swell(s: float, time: float) -> float:
	var now := gust(s, time)
	return smoothstep(0.0, float(WIND.rise), now.y) if now.y < float(WIND.rise) + float(WIND.snap) else 0.0


## La part de cette force qui emporte : 0 tant que la rafale se lève.
static func pressure(dragon: Dictionary, s: float, time: float) -> float:
	var now := gust(s, time)
	var blowing := now.y - float(WIND.rise)
	var over := blowing - blow_seconds(dragon, now.x)
	return clampf(blowing / float(WIND.snap), 0.0, 1.0) * (1.0 - clampf(over / float(WIND.fall), 0.0, 1.0))


## Elle naît au bord du plateau et meurt avant la porte.
static func _reach(s: float) -> float:
	return smoothstep(float(WIND.from), float(WIND.from) + float(WIND.soft), s) \
			* (1.0 - smoothstep(float(WIND.to) - float(WIND.soft), float(WIND.to), s))


## Y a-t-il ici assez de vent pour emporter quelqu'un ?
static func blows(s: float) -> bool:
	return _reach(s) >= SHOWN


## Secondes avant que le vent emporte ici ; 0 : il emporte déjà.
static func wait(dragon: Dictionary, s: float, time: float) -> float:
	if not blows(s):
		return INF
	var now := gust(s, time)
	if now.y < float(WIND.rise):
		return float(WIND.rise) - now.y
	if now.y < float(WIND.rise) + blow_seconds(dragon, now.x) + float(WIND.fall):
		return 0.0
	return float(WIND.every) - now.y + float(WIND.rise)


## Derrière une colonne ?
static func sheltered(where: Vector2) -> bool:
	for column: Array in Layouts.COLUMNS:
		var behind := where.x - float(column[0])
		if behind >= 0.0 and behind <= float(WIND.lee) \
				and absf(where.y - float(column[1])) <= Layouts.COLUMN.x * 0.5 + float(WIND.lee_side):
			return true
	return false


## Où se tenir derrière cette colonne : (s, across).
static func shelter(k: int) -> Vector2:
	return Vector2(float(Layouts.COLUMNS[k][0]) + Layouts.COLUMN.z * 0.5 + float(WIND.stand), Layouts.COLUMNS[k][1])


## Où se tient quelqu'un que le vent peut prendre : (s, across) ; NOWHERE s'il est à l'abri ou ailleurs.
static func exposed(dragon: Dictionary, p: Vector3) -> Vector2:
	if dragon.is_empty():
		return NOWHERE
	var at := Vector2(p.x, p.z)
	if at.distance_squared_to(dragon.pos) > pow(DragonPlan.path_reach(dragon), 2.0): # presque tous
		return NOWHERE
	var where := DragonPlan.locate(dragon, at)
	if not blows(where.x) or absf(where.y) > Catalog.RAMP_HALF + 1.0:
		return NOWHERE
	var above := p.y - DragonPlan.ramp_y(dragon, where.x)
	if above > float(WIND.high) or above < -DragonPlan.ON_PATH or sheltered(where):
		return NOWHERE
	return where


## Ce que la rafale fait à qui se tient là : vers où elle l'emporte (m/s, à plat). ZERO : rien.
static func push(dragon: Dictionary, p: Vector3, time: float) -> Vector3:
	var where := exposed(dragon, p)
	if where == NOWHERE:
		return Vector3.ZERO
	var speed := float(WIND.push) * pressure(dragon, where.x, time)
	if speed <= 0.0:
		return Vector3.ZERO
	var down := DragonPlan.along(dragon, where.x, where.y)
	return Vector3(down.x, 0.0, down.y) * speed


## Une rafale va-t-elle prendre qui se tient là, ou le tient-elle déjà ? De quoi le prévenir.
static func threatens(dragon: Dictionary, p: Vector3, time: float) -> bool:
	var where := exposed(dragon, p)
	return where != NOWHERE and wait(dragon, where.x, time) < float(WIND.rise)


## Ce qu'on en entend d'ici : (son souffle, son hurlement), de 0 à 1. Il hurle surtout en se levant.
static func heard(dragon: Dictionary, p: Vector3, time: float) -> Vector2:
	if dragon.is_empty() or Vector2(p.x, p.z).distance_to(dragon.pos) \
			> DragonPlan.path_reach(dragon) + float(WIND.hear[1]):
		return Vector2.ZERO
	var far := INF
	var s := 0.0
	var k: float = float(WIND.from) + float(WIND.soft)
	while k <= float(WIND.to) - float(WIND.soft):
		var on := DragonPlan.point(dragon, k, 0.0)
		var away := p.distance_to(Vector3(on.x, DragonPlan.ramp_y(dragon, k), on.y))
		if away < far:
			far = away
			s = k
		k += HEAR_STEP
	var near := 1.0 - smoothstep(float(WIND.hear[0]), float(WIND.hear[1]), far)
	if near > 0.0 and sheltered(DragonPlan.locate(dragon, Vector2(p.x, p.z))):
		near *= float(WIND.hear_lee)
	return Vector2(strength(dragon, s, time),
			maxf(_swell(s, time), pressure(dragon, s, time) * float(WIND.howl))) * near


## Ce que devient cette allure (m/s, à plat) dans la rafale : on ne remonte plus, on est emporté au moins
## aussi vite qu'elle pousse, mais on choisit encore de quel côté passer.
static func blown(pushed: Vector3, pace: Vector2) -> Vector2:
	var down := Vector2(pushed.x, pushed.z)
	var speed := down.length()
	if speed <= 0.0:
		return pace
	down /= speed
	var own := pace.dot(down)
	return pace + down * (maxf(own, speed) - own)
