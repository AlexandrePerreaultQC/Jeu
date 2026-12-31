extends RefCounted
## Sur quoi marche-t-on ici ? Une clé de SoundCatalog.STEP_SURFACES, d'après les données de
## l'île et ce que montre son relief (island_view.gd) ; dans un bâtiment, la donnée « floor »
## de HomeCatalog. Aucun nœud.

const IslandData := preload("res://src/world/island_data.gd")
const SimGround := preload("res://src/game/sim_ground.gd")
const HomeCatalog := preload("res://src/world/home_catalog.gd")
const RoofPlan := preload("res://src/world/roof_plan.gd")
const CratePlan := preload("res://src/world/crate_plan.gd")
const DeckPlan := preload("res://src/world/deck_plan.gd")
const BridgeCatalog := preload("res://src/world/bridge_catalog.gd")
const GroundStyle := preload("res://src/world/ground_style.gd")

const ROCK_HEIGHT := 82.0  ## au-delà : roche à nu
const ROCK_SLOPE := 0.86   ## pente (tangente) au-delà de laquelle l'herbe cède
const SNOW_HEIGHT := 104.0 ## la neige crisse comme le sable
const SAND_INLAND := 0.075
const SAND_HEIGHT := 4.5
## Pas sur ce qu'on escalade (matière du plan, deck_plan.gd) -> clé de STEP_SURFACES.
const CLIMBED := {"roof": RoofPlan.SURFACE, "crate": CratePlan.CRATES.floor, DeckPlan.MADE: "wood", "boardwalk": "wood"}

var ground := SimGround.new() ## la même géométrie que le serveur, sur ma propre île
var homes := ground.homes
var _data: IslandData
var _bridges: Array[Transform3D] = [] ## repères inversés


func setup(data: IslandData) -> void:
	_data = data
	ground.setup(data)
	_bridges.clear()
	for b in data.bridges:
		_bridges.append(Transform3D(Basis(Vector3.UP, b.rot), b.pos).affine_inverse())


## Sous un toit : le vent et la pluie s'y étouffent. Pas dans un lieu à ciel ouvert.
func indoors(pos: Vector3) -> bool:
	var home := homes.at(pos.x, pos.z)
	return not home.is_empty() and not home.plan.get("open", false) and pos.y < float(home.floor_y) + float(home.size.y)


## Un mur, un rempart ou une porte close entre ces deux points ? Le relief et le décor ne
## comptent pas.
func walled(from: Vector3, to: Vector3) -> bool:
	return ground.wall_between(from, to)


func at(pos: Vector3) -> String:
	for k in _bridges.size():
		var local := _bridges[k] * pos
		if absf(local.x) <= float(_data.bridges[k].length) * 0.5 + 2.0 \
				and absf(local.z) <= IslandData.BRIDGE_HALF_WIDTH and local.y > -0.8:
			return BridgeCatalog.KINDS[_data.bridges[k].style].floor
	var climbed := ground.decks.material(pos)
	if CLIMBED.has(climbed): # avant la maison : le toit est au-dessus de son emprise
		return CLIMBED[climbed]
	var home := homes.at(pos.x, pos.z)
	if not home.is_empty() and pos.y > float(home.floor_y) - 0.3:
		return HomeCatalog.HOMES[_data.buildings[home.index].kind].floor
	if ground.decks.raised(pos):
		return "stone" # remparts et tours
	var i := _data.index_at(pos.x, pos.z)
	var height := _data.height_at(pos.x, pos.z)
	if (height < -0.05 and pos.y < 0.2) or (_data.river_dist[i] <= 0.0 and pos.y < height + 1.0):
		return "water"
	if maxf(absf(pos.x), absf(pos.z)) < IslandData.CASTLE_HALF + 3.0:
		return "stone"
	for village in _data.villages: # pavés : la haute ville entière, la place du puits d'un bourg
		if GroundStyle.paved(village, Vector2(pos.x, pos.z)):
			return "stone"
	if height > SNOW_HEIGHT:
		return "sand"
	if _data.inland[i] < SAND_INLAND and height < SAND_HEIGHT:
		return "sand"
	if height > ROCK_HEIGHT or _data.slope_at(pos.x, pos.z) > ROCK_SLOPE:
		return "stone"
	return "grass"
