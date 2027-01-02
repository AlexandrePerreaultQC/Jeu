extends RefCounted
## Génère une île à partir d'un numéro. Le même numéro et les mêmes réglages donnent
## toujours la même île.

const GroundStyle := preload("res://src/world/ground_style.gd")
const IslandData := preload("res://src/world/island_data.gd")
const HomeFamilies := preload("res://src/world/home_families.gd")
const Styles := preload("res://src/world/island_styles.gd")
const TownCatalog := preload("res://src/world/town_catalog.gd")
const TownPlan := preload("res://src/world/town_plan.gd")
const CoastPlan := preload("res://src/world/coast_plan.gd")
const HomeCatalog := preload("res://src/world/home_catalog.gd")
const BuildingPlan := preload("res://src/world/building_plan.gd")
const PlaceCatalog := preload("res://src/world/place_catalog.gd")
const DeckPlan := preload("res://src/world/deck_plan.gd")
const CratePlan := preload("res://src/world/crate_plan.gd")
const VillageDecor := preload("res://src/world/village_decor.gd")
const ChurchPlan := preload("res://src/world/church_plan.gd")
const CropPlan := preload("res://src/world/crop_plan.gd")
const Homes := preload("res://src/world/homes.gd")
const LairPlan := preload("res://src/world/lair_plan.gd")
const CavePlan := preload("res://src/world/cave_plan.gd")
const DragonPlan := preload("res://src/world/dragon_plan.gd")
const StartPlaces := preload("res://src/world/start_places.gd")
const Countryside := preload("res://src/world/countryside.gd")
const StablePlan := preload("res://src/world/stable_plan.gd")
const BridgeApproach := preload("res://src/world/bridge_approach.gd")
const BridgeCatalog := preload("res://src/world/bridge_catalog.gd")
const MatchSettings := preload("res://src/game/match_settings.gd")
const N := IslandData.N
const CELL := IslandData.CELL
const HALF := IslandData.HALF
const PEAK_CLEAR := 16.0 ## entre un lieu et la montagne du dragon : le raccord de son replat
const FAR := IslandData.FAR

const STEP := 4                       ## la grille grossière saute 4 points (16 m)
const CN := (N - 1) / STEP + 1
const ThroneHall := preload("res://src/world/throne_hall.gd")
const CASTLE_FLAT := 85.0
const SPAWN_COUNT := 50
const RIVER_DEPTH := 1.0
const BANK_SLOPE := 0.55
## Rives : autour de la ligne d'eau, le sol suit une seule pente sur plus d'une case, sinon la
## rive dessine les triangles du relief. Longueurs en mètres.
const RIVER_SHORE := 1.4      ## ligne d'eau, au-delà du bord du lit
const SHORE_SLOPE := 0.34
const LEVEE := {"top": 9.0, "slope": 0.6} ## berge basse : plate jusqu'à top (sinon l'eau d'un torrent en déborde), puis en talus
const SHORE_REACH := 4.5      ## largeur de cette pente douce, vers la terre
## Tracé : la grille grossière ne connaît que huit directions ; on l'assouplit, puis il ondule.
const RIVER_RELAX := 4        ## passes d'assouplissement
const MEANDER := {"reach": 3.6, "wave": 74.0, "wave_small": 31.0, "ends": 40.0}
const ROAD_GRADE_REACH := 14.0       ## demi-largeur adoucie autour d'une route
const ROAD_MAX_GRADE := 0.65         ## dénivelé par mètre entre deux points de route
# Dernière passe, qui garantit les chemins praticables (tests/roads_test.gd).
const ROAD_WALK_GRADE := 0.5         ## dénivelé par mètre entre deux points sous un chemin
const ROAD_WALK_REACH := 7.0         ## demi-largeur assurée (couvre les cases autour du chemin)
const ROAD_WALK_WIDE := 12.0         ## la même, pour rouvrir un village coupé (parois collées au chemin)
const ROAD_WALK_BANK := 4.5          ## m : plus près d'une rivière, c'est son lit (pont)
const LEVEL_REACH := 30.0            ## jusqu'où le replat d'un lieu peut changer le sol

## Par niveau : nombre de villages, rayon, bande de distance au rivage, nombre de maisons et
## leurs formes (HomeCatalog) : [sorte, poids au tirage, au moins tant par village, au plus].
const TIERS := {
	3: {"count": 3, "radius": 58.0, "from": 0.56, "to": 0.70, "houses": 16, "homes": [
			["estate", 2.0, 2, 3], ["manor_ell", 3.0, 2, 16], ["manor", 2.5, 2, 16],
			["house_ell_two", 1.0, 1, 3], ["tavern", 0.0, 0, 0]],
			# Une fois le village bâti, une de ses grandes demeures devient la taverne (la
			# première sorte trouvée, de préférence une qui en reste après le minimum) : elle
			# tient dans son emprise, le reste de l'île ne bouge pas.
			"convert": {"tavern": ["manor_ell", "estate"]}},
	2: {"count": 5, "radius": 52.0, "from": 0.30, "to": 0.50, "houses": 12, "homes": [
			["house", 3.0, 1, 12], ["house_long", 2.0, 1, 12], ["house_ell", 2.0, 1, 12],
			["house_two", 2.5, 1, 12], ["house_ell_two", 1.0, 1, 4]]},
	1: {"count": 7, "radius": 34.0, "from": 0.10, "to": 0.22, "houses": 7, "homes": [
			["hut", 4.0, 1, 7], ["hut_long", 4.0, 1, 7], ["hut_ell", 1.5, 1, 3]],
			"shore": [["tavern", 0.0, 1, 1]]}, # de plus quand le village touche la plage
}
## Placement des maisons : essais par village et par maison, espace entre deux maisons, devant
## une porte, autour du puits, d'une route, d'une rivière, sous le rempart, et distance à
## laquelle deux voisines évitent d'avoir la même forme.
const HOUSING := {"tries": 1800, "per_home": 90, "gap": 1.6, "porch_gap": 2.0, "terrace_gap": 4.0, "edge": 6.0, "well": 3.5,
		"mouth": 3.0, "road": 3.8, "river": 6.0, "wall": 2.5, "alike": 19.0}


## Buissons : un essai tous les `gap` mètres, chance selon le lieu, `group` au plus.
const STEEPEST_SEAT := {"rock": 1.2, "bush": 0.75} ## pente au-delà de laquelle il ne tient plus
const BUSHES := {"gap": 16.0, "group": 3, "anywhere": 0.10, "forest_edge": 0.24,
		"road": 0.34, "road_reach": 14.0, "village": 0.45, "village_reach": 16.0}

## Vrais bois : des taches rondes bien plus serrées que la forêt ordinaire, à hasard à part.
## « bands » : bande « inland » de chaque bois (0 rivage, 1 centre) ; leur nombre est celui
## des bois visés. « gap » : un essai tous les tant de mètres ; « chance » : part des essais
## qui donnent un arbre au cœur, et « edge » la part du rayon, au bord, où elle décroît.
const WOODS := {"bands": [[0.12, 0.30], [0.20, 0.40], [0.30, 0.55], [0.45, 0.70], [0.55, 0.85], [0.25, 0.60]],
		"radius": [60.0, 95.0], "gap": 6.0, "chance": 0.72, "edge": 0.3, "apart": 60.0,
		"village": 25.0, "tries": 400, "trunks": 3.0, "places": 40.0}

## Hautes herbes : un essai tous les `gap` mètres ; `group` touffes au plus, et plus
## souvent dans les prés (bruit au-dessus de `meadow_from`).
const GRASS_PATCHES := {"gap": 20.0, "group": 4, "anywhere": 0.07, "meadow": 0.45,
		"meadow_from": 0.20}

var d: IslandData
var rng := RandomNumberGenerator.new()
const GATE_CLEAR := 2.5 ## m : un chemin redressé ne s'approche pas plus d'un pilier de porte

var _levels := {}             ## point de grille -> altitude imposée par une maison
var _coarse_river := PackedByteArray()
var _size := 1.0              ## facteur du rayon de l'île (réglage « map_size »)
var _tell := Callable()


## stop : liste vide ; y mettre quelque chose, d'un autre fil, abandonne l'île (rend null).
## tell : reçoit en chemin la part faite, de 0 à 1 (selon la durée des étapes, tools/bench_load.gd).
static func generate(seed_value: int, settings := {}, stop := [], tell := Callable()) -> IslandData:
	var maker := new()
	maker._tell = tell
	return maker._run(seed_value, settings, stop)


func _run(seed_value: int, settings: Dictionary, stop: Array) -> IslandData:
	d = IslandData.new()
	d.seed_value = seed_value
	d.settings = MatchSettings.clean(settings)
	_size = MatchSettings.factor(d.settings, "map_size")
	rng.seed = hash(seed_value)
	_shape_terrain()
	_carve_rivers()
	_place_villages()
	TownPlan.citadel(self)
	_build_roads()
	_reached(0.07)
	if not stop.is_empty():
		return null
	TownPlan.shape(self)
	CoastPlan.shape(self)
	_place_castle()
	_place_houses()
	_place_gates()
	TownPlan.gate_bridges(d)
	_align_roads() # les portes ont pu dévier un chemin, et les douves ajouter des ponts
	_reached(0.10)
	_place_stairs() # après les portes : un pilier peut couper le chemin d'un escalier
	_place_places(false)
	_mark_blocked()
	_fix_shut_courtyards()
	_place_spawns()
	_reached(0.18)
	if not stop.is_empty():
		return null
	_grow_trees()
	_place_places(true) # après les départs et la forêt : ni l'un ni l'autre ne changent
	_mark_blocked()
	_clear_late_places()
	_grow_woods() # après les lieux : les bois les contournent
	CratePlan.place(d) # à part : son propre hasard, rien d'autre ne change
	_grow_bushes()
	_reached(0.27)
	_grow_grass()
	_reached(0.31)
	if not stop.is_empty():
		return null
	VillageDecor.place(d) # il évite tout le reste sans rien déplacer
	_clear_paved_plants() # après le décor : sans tirage, rien d'autre ne change
	_clear_gate_fronts()
	_reached(0.35)
	LairPlan.place(d) # en dernier, avec son propre hasard
	_reached(0.43)
	CavePlan.place(d)
	_reached(0.50)
	LairPlan.surround(d)
	if not stop.is_empty():
		return null
	_mark_blocked()
	if _size < 1.0:
		_drop_shut_homes()
	_ensure_roads() # ici aussi : aplanir un chemin après avoir mesuré les départs fausserait la mesure
	_reached(0.57)
	var ways := d.walk_obstacles()
	var next := d.walk_field(ways)
	_reached(0.61)
	var towns := d.villages.map(func(v: Dictionary) -> Vector2: return v.pos)
	if _open_ways(towns, next):
		ways = d.walk_obstacles()
		next = d.walk_field(ways)
	# Un gué trop raide ou une paroi collée au chemin coupe encore un village : on aplanit plus large.
	if towns.any(func(p: Vector2) -> bool: return next[d.index_at(p.x, p.y)] < 0):
		_ensure_roads(true)
		ways = d.walk_obstacles()
		next = d.walk_field(ways)
	var redone := DragonPlan.place(d) # sans tirage, loin des rivages : rien d'autre ne change
	_reached(0.73)
	if not redone.is_empty():
		ways = redone[0]
		next = redone[1]
	StartPlaces.place(self, ways, next) # tout à la fin : le reste de l'île ne change pas
	_reached(0.78)
	ChurchPlan.place(self) # après tout : sans tirage
	_reached(0.82)
	Countryside.place(self) # fermes et bosquets, dans la place qui reste, avec leur propre hasard
	_reached(0.91)
	StablePlan.place(self) # près des fermes et des villages, là où il reste de la place
	if not stop.is_empty():
		return null
	_mark_blocked()
	_reached(0.96)
	CropPlan.place(d)
	_ensure_roads()
	# Le relief refait des chemins a pu couper un passage voisin.
	_open_ways(towns + Array(d.spawns).map(func(s: Vector3) -> Vector2: return Vector2(s.x, s.z)), d.walk_field())
	_seat_decor() # tout à la fin, sur le relief définitif
	_dress_bridges()
	d.flood()
	_reached(1.0)
	return d


func _reached(share: float) -> void:
	if _tell.is_valid():
		_tell.call(share)


## Le style des ponts et ce qui se dresse sur leurs côtés : portails, tourelles, pieux. Sans tirage.
func _dress_bridges() -> void:
	BridgeCatalog.dress(d)
	for bridge in d.bridges:
		for solid: Array in BridgeCatalog.solids(bridge):
			var at: Vector2 = Vector2(bridge.pos.x, bridge.pos.z) + (solid[0] as Vector2).rotated(-bridge.rot)
			_add_building(BridgeCatalog.SOLID, at, bridge.rot, solid[1], bridge.pos.y, 0.5)


## Un lieu (« spots ») que des troncs ou des rochers coupent du château : on retire ceux qui
## bordent le plus court chemin, jusqu'au terrain déjà relié. Vrai si un arbre est tombé. Sans tirage.
func _open_ways(spots: Array, next: PackedInt32Array) -> bool:
	var shut := spots.filter(func(p: Vector2) -> bool: return next[d.index_at(p.x, p.y)] < 0)
	if shut.is_empty():
		return false
	var trees := d.trees
	d.trees = []
	var bare := d.walk_field()
	d.trees = trees
	for spot: Vector2 in shut:
		var c := d.index_at(spot.x, spot.y)
		while bare[c] >= 0 and bare[c] != c and next[c] < 0:
			var a := d.cell_pos(c)
			var b := d.cell_pos(bare[c])
			d.trees = d.trees.filter(func(t: Dictionary) -> bool:
				var p := Vector2(t.pos.x, t.pos.z)
				return Geometry2D.get_closest_point_to_segment(p, a, b).distance_to(p) >= d.tree_gap(t))
			c = bare[c]
	return d.trees.size() < trees.size()


## Les chemins sont toujours praticables : quoi qu'aient fait les étapes précédentes (rives,
## montagnes, aplanissements, adoucissement inachevé), aucun dénivelé sous un chemin ne
## dépasse ROAD_WALK_GRADE. Le sol des bâtiments, du château et le lit des rivières ne
## bougent pas, sauf aux gués si « reopen » (et plus large). Sans tirage.
func _ensure_roads(reopen := false) -> void:
	var fixed := PackedByteArray()
	fixed.resize(N * N)
	for b in d.buildings:
		var reach := Vector2(b.size.x, b.size.z).length() * 0.5 + 1.0
		var at := Vector2(b.pos.x, b.pos.z)
		for iz in range(maxi(ceili((at.y - reach + HALF) / CELL), 0), mini(floori((at.y + reach + HALF) / CELL), N - 1) + 1):
			for ix in range(maxi(ceili((at.x - reach + HALF) / CELL), 0), mini(floori((at.x + reach + HALF) / CELL), N - 1) + 1):
				if Vector2(ix * CELL - HALF, iz * CELL - HALF).distance_to(at) <= reach:
					fixed[iz * N + ix] = 1
	var under := PackedByteArray()
	under.resize(N * N)
	var cells := PackedInt32Array()
	var reach_max := ROAD_WALK_WIDE if reopen else ROAD_WALK_REACH
	for i in N * N:
		if d.road_dist[i] < reach_max and (reopen or d.river_dist[i] >= ROAD_WALK_BANK):
			under[i] = 1
			if fixed[i] == 0 and d.cell_pos(i).length() > CASTLE_FLAT:
				cells.append(i)
	var movable := PackedByteArray()
	movable.resize(N * N)
	for i in cells:
		movable[i] = 1
	for pass_i in 400:
		var changed := false
		for i in cells:
			for o: int in [1, -1, N, -N, N + 1, N - 1, -N + 1, -N - 1]:
				var j := i + o
				if under[j] == 0:
					continue
				var most := ROAD_WALK_GRADE * CELL * (1.0 if absi(o) == 1 or absi(o) == N else 1.41421)
				var excess := absf(d.heights[i] - d.heights[j]) - most
				if excess <= 0.05:
					continue
				var move := excess * signf(d.heights[j] - d.heights[i])
				if movable[j] == 1:
					move *= 0.5
					d.heights[j] -= move
				d.heights[i] += move
				changed = true
		if not changed:
			break


## Rien ne flotte : arbres, rochers, buissons et herbes descendent jusqu'au point le plus bas
## de leur assise (IslandData.FOOTING). Sur une paroi à pic, un rocher ou un buisson ne tiendrait
## pas : on le retire. Sans tirage.
func _seat_decor() -> void:
	var holds := func(item: Dictionary, kind: String) -> bool:
		return d.slope_at(item.pos.x, item.pos.z) <= STEEPEST_SEAT.get(kind, INF)
	d.trees = d.trees.filter(func(t: Dictionary) -> bool: return holds.call(t, t.kind))
	d.bushes = d.bushes.filter(holds.bind("bush"))
	# Sur le sable ne poussent que des palmiers : un chêne ou un sapin planté là en devient un
	# (même tronc, même place).
	for tree: Dictionary in d.trees:
		if tree.kind in ["oak", "pine"] and _on_sand(tree.pos):
			tree.kind = "palm"
	# Les restes autour des repaires sont posés avant la montagne du dragon et les derniers chemins.
	for b: Dictionary in d.buildings:
		if b.get("clue", false):
			b.pos.y = d.low_ground(b.pos.x, b.pos.z, maxf(b.size.x, b.size.z) * 0.5)
	for list: Array in [d.trees, d.bushes, d.grass]:
		for item: Dictionary in list:
			var kind: String = "bush" if is_same(list, d.bushes) else ("grass" if is_same(list, d.grass) else item.kind)
			var foot: Array = IslandData.FOOTING[kind]
			var p: Vector3 = item.pos
			var most: float = d.low_ground(p.x, p.z, float(foot[0]) * item.scale) + float(foot[1]) * item.scale
			if p.y > most:
				item.pos.y = most


## Un des quatre coins de la case sous p est-il peint en sable ?
func _on_sand(p: Vector3) -> bool:
	var corner := int(clampf((p.z + HALF) / CELL, 0.0, N - 2)) * N + int(clampf((p.x + HALF) / CELL, 0.0, N - 2))
	for i: int in [corner, corner + 1, corner + N, corner + N + 1]:
		var at := d.cell_pos(i)
		if d.heights[i] < GroundStyle.SHORE_HEIGHT and d.inland[i] < GroundStyle.shore_at(at, GroundStyle.grain(at)):
			return true
	return false


func _noise(offset: int, period: float, octaves := 1) -> FastNoiseLite:
	var n := FastNoiseLite.new()
	n.seed = (hash(d.seed_value) + offset * 7919) & 0x7fffffff
	n.noise_type = FastNoiseLite.TYPE_SIMPLEX_SMOOTH
	n.frequency = 1.0 / period
	n.fractal_type = FastNoiseLite.FRACTAL_FBM if octaves > 1 else FastNoiseLite.FRACTAL_NONE
	n.fractal_octaves = octaves
	return n


# --- Relief -----------------------------------------------------------------

func _shape_terrain() -> void:
	var total := N * N
	d.heights.resize(total)
	d.inland.resize(total)
	d.river_dist.resize(total)
	d.river_dist.fill(FAR)
	d.road_dist.resize(total)
	d.road_dist.fill(FAR)
	d.blocked.resize(total)
	var coast := _noise(1, 1.0, 3)
	var detail := _noise(2, 130.0, 2)
	var hills := _noise(3, 210.0, 3)
	var ranges := _noise(4, 560.0)
	var ridges := _noise(5, 300.0, 3)
	d.castle_y = 50.0
	for iz in N:
		var z := iz * CELL - HALF
		for ix in N:
			var x := ix * CELL - HALF
			var r := sqrt(x * x + z * z)
			var inv := 1.0 / maxf(r, 1.0)
			var shore := (850.0 + 150.0 * coast.get_noise_2d(x * inv, z * inv)) * _size
			var e := (shore - r) / shore + 0.03 * detail.get_noise_2d(x, z)
			var h: float
			if e <= 0.0:
				h = maxf(e * 130.0, -16.0)
			elif e < 0.07:
				h = e / 0.07 * 3.0
			else:
				var up := (e - 0.07) / 0.93
				h = 3.0 + 36.0 * up
				h += hills.get_noise_2d(x, z) * 14.0 * minf(up * 5.0, 1.0)
				var belt := smoothstep(0.16, 0.40, e) * (1.0 - smoothstep(0.62, 0.82, e))
				if belt > 0.0:
					var mask := smoothstep(-0.02, 0.42, ranges.get_noise_2d(x, z))
					var ridge := 1.0 - absf(ridges.get_noise_2d(x, z)) * 1.5
					h += belt * mask * (25.0 + 95.0 * ridge * ridge)
				h = maxf(h, 2.2)
			if r < 210.0:
				h = lerpf(d.castle_y, h, smoothstep(CASTLE_FLAT, 210.0, r))
			d.heights[iz * N + ix] = h
			d.inland[iz * N + ix] = e


# --- Rivières ---------------------------------------------------------------

func _coarse_to_fine(c: int) -> int:
	@warning_ignore("integer_division")
	return (c / CN) * STEP * N + (c % CN) * STEP


func _coarse_pos(c: int) -> Vector2:
	return d.cell_pos(_coarse_to_fine(c))


func _coarse_neighbours(c: int) -> PackedInt32Array:
	var out := PackedInt32Array()
	var cx := c % CN
	@warning_ignore("integer_division")
	var cz := c / CN
	for dz in range(-1, 2):
		for dx in range(-1, 2):
			var x := cx + dx
			var z := cz + dz
			if (dx != 0 or dz != 0) and x >= 0 and z >= 0 and x < CN and z < CN:
				out.append(z * CN + x)
	return out


## Remonte depuis la mer par ordre d'altitude : chaque case connaît alors
## sa voisine en aval, et tout chemin finit à la mer.
func _drainage() -> PackedInt32Array:
	var down := PackedInt32Array()
	down.resize(CN * CN)
	down.fill(-1)
	var buckets: Array[Array] = []
	for i in 1200:
		buckets.append([])
	for c in CN * CN:
		if d.heights[_coarse_to_fine(c)] < -3.0:
			down[c] = c
			buckets[0].append(c)
	for b in buckets.size():
		var bucket: Array = buckets[b]
		var k := 0
		while k < bucket.size():
			var c: int = bucket[k]
			k += 1
			for n in _coarse_neighbours(c):
				if down[n] == -1:
					down[n] = c
					var h := d.heights[_coarse_to_fine(n)]
					buckets[clampi(int((h + 3.0) * 5.0), b, 1199)].append(n)
	return down


func _carve_rivers() -> void:
	var down := _drainage()
	_coarse_river.resize(CN * CN)
	var level := {}
	var sources: Array[Vector2] = []
	var paths: Array[PackedInt32Array] = []
	for attempt in 600:
		if sources.size() >= 6:
			break
		var a := rng.randf() * TAU
		var p := Vector2.from_angle(a) * rng.randf_range(260.0, 560.0 * _size)
		var i := d.index_at(p.x, p.y)
		if d.heights[i] < (38.0 if attempt < 300 else 18.0):
			continue
		if sources.any(func(s: Vector2) -> bool: return s.distance_to(p) < 260.0 * _size):
			continue
		var c := roundi((p.y + HALF) / (CELL * STEP)) * CN + roundi((p.x + HALF) / (CELL * STEP))
		var path := PackedInt32Array()
		var near_castle := false
		while true:
			path.append(c)
			near_castle = near_castle or _coarse_pos(c).length() < 200.0
			if down[c] == c:
				break
			c = down[c]
		if near_castle or path.size() < 14:
			continue
		sources.append(p)
		paths.append(path)
		# La surface ne remonte jamais vers l'aval.
		var surface := INF
		for pc in path:
			surface = minf(surface, d.heights[_coarse_to_fine(pc)] - 0.6)
			surface = maxf(minf(surface, level.get(pc, INF)), 0.05)
			level[pc] = surface
	var nearest_surface := PackedFloat32Array()
	nearest_surface.resize(N * N)
	for path in paths:
		var pts := PackedVector3Array()
		for c in path:
			var p := _coarse_pos(c)
			pts.append(Vector3(p.x, level[c], p.y))
			if _coarse_river[c] == 1:
				pts[-1] = _confluence(pts[-1])
				break
			_coarse_river[c] = 1
		var line := _smooth(_wander(pts))
		_ease_surface(line)
		var width := rng.randf_range(8.0, 12.0)
		d.rivers.append({"points": line, "width": width})
		for k in line.size() - 1:
			_stamp_river(line[k], line[k + 1], width * 0.5, nearest_surface)
	for i in N * N:
		var dist := d.river_dist[i]
		if dist >= 60.0:
			continue
		var water := nearest_surface[i]
		var out := dist - RIVER_SHORE
		var bank := water + maxf(out * SHORE_SLOPE, -RIVER_DEPTH) \
				+ maxf(out - SHORE_REACH, 0.0) * (BANK_SLOPE - SHORE_SLOPE)
		var h := minf(d.heights[i], bank)
		# Une berge basse retient l'eau quand le terrain voisin est plus bas.
		# Vers le dehors elle redescend en talus : un mur de terre couperait le passage à pied.
		if d.heights[i] > -0.5:
			h = maxf(h, minf(water + 0.4 - maxf(dist - LEVEE.top, 0.0) * LEVEE.slope, bank))
		d.heights[i] = h


## Distance au lit et altitude de l'eau autour d'un tronçon, de a vers b.
func _stamp_river(a: Vector3, b: Vector3, half_width: float, nearest_surface: PackedFloat32Array) -> void:
	const REACH := 60.0
	var x0 := maxi(ceili((minf(a.x, b.x) - REACH + HALF) / CELL), 0)
	var x1 := mini(floori((maxf(a.x, b.x) + REACH + HALF) / CELL), N - 1)
	var z0 := maxi(ceili((minf(a.z, b.z) - REACH + HALF) / CELL), 0)
	var z1 := mini(floori((maxf(a.z, b.z) + REACH + HALF) / CELL), N - 1)
	var run := Vector2(b.x - a.x, b.z - a.z)
	var step := run / maxf(run.length_squared(), 0.0001)
	for iz in range(z0, z1 + 1):
		var dz := iz * CELL - HALF - a.z
		for ix in range(x0, x1 + 1):
			var dx := ix * CELL - HALF - a.x
			var t := clampf(dx * step.x + dz * step.y, 0.0, 1.0)
			var ex := dx - run.x * t
			var ez := dz - run.y * t
			var dist := sqrt(ex * ex + ez * ez) - half_width
			var i := iz * N + ix
			if dist < d.river_dist[i]:
				d.river_dist[i] = dist
				nearest_surface[i] = lerpf(a.y, b.y, t)


## Le point le plus proche sur une rivière déjà tracée : l'affluent s'y jette.
func _confluence(p: Vector3) -> Vector3:
	var best := p
	var nearest := INF
	for river in d.rivers:
		for q: Vector3 in river.points:
			var dist := Vector2(q.x - p.x, q.z - p.z).length()
			if dist < nearest:
				nearest = dist
				best = Vector3(q.x, minf(p.y, q.y), q.z)
	return best


## Assouplit un tracé venu de la grille, puis le fait onduler ; source et embouchure restent.
## Ne tire rien au hasard principal : le reste de l'île ne change pas.
func _wander(pts: PackedVector3Array) -> PackedVector3Array:
	for pass_i in RIVER_RELAX:
		var before := pts.duplicate()
		for k in range(1, pts.size() - 1):
			var mid := (before[k - 1] + before[k + 1]) * 0.5
			pts[k] = Vector3(lerpf(before[k].x, mid.x, 0.6), before[k].y, lerpf(before[k].z, mid.z, 0.6))
	var along := PackedFloat32Array([0.0])
	for k in range(1, pts.size()):
		along.append(along[k - 1] + Vector2(pts[k].x - pts[k - 1].x, pts[k].z - pts[k - 1].z).length())
	var phase := pts[0].x * 0.13 + pts[0].z * 0.07
	var out := pts.duplicate()
	for k in range(1, pts.size() - 1):
		var side := Vector2(pts[k + 1].z - pts[k - 1].z, pts[k - 1].x - pts[k + 1].x).normalized()
		var push := sin(along[k] / float(MEANDER.wave) * TAU + phase) * 0.7 \
				+ sin(along[k] / float(MEANDER.wave_small) * TAU + phase * 2.3) * 0.3
		push *= float(MEANDER.reach) * minf(minf(along[k], along[-1] - along[k]) / float(MEANDER.ends), 1.0)
		out[k] += Vector3(side.x, 0, side.y) * push
		# Le tracé a quitté le creux de la vallée : l'eau reste dans le sol, sans jamais remonter.
		out[k].y = maxf(minf(out[k - 1].y, minf(out[k].y, d.height_at(out[k].x, out[k].z) - 0.6)), out[-1].y)
	return out


## Adoucit les marches de la surface en ne faisant que l'abaisser : elle ne monte
## jamais au-dessus du terrain et reste toujours descendante.
func _ease_surface(line: PackedVector3Array) -> void:
	for pass_i in 8:
		var before := line.duplicate()
		for i in range(1, line.size() - 1):
			line[i].y = minf(before[i].y,
					before[i - 1].y * 0.25 + before[i].y * 0.5 + before[i + 1].y * 0.25)


## Arrondit une ligne brisée puis la découpe en pas d'environ 6 m.
func _smooth(pts: PackedVector3Array) -> PackedVector3Array:
	for pass_i in 2:
		if pts.size() < 3:
			break
		var out := PackedVector3Array([pts[0]])
		for i in pts.size() - 1:
			out.append(pts[i].lerp(pts[i + 1], 0.25))
			out.append(pts[i].lerp(pts[i + 1], 0.75))
		out.append(pts[-1])
		pts = out
	var res := PackedVector3Array([pts[0]])
	for p in pts:
		if Vector2(p.x - res[-1].x, p.z - res[-1].z).length() >= 6.0:
			res.append(p)
	if res[-1] != pts[-1]:
		res.append(pts[-1])
	return res


# --- Villages ---------------------------------------------------------------

func _place_villages() -> void:
	for tier: int in [3, 2, 1]:
		var t: Dictionary = TIERS[tier]
		for k in int(t.count):
			var site := _find_site(t)
			if site == Vector2.INF:
				continue
			site = site.snapped(Vector2.ONE * CELL) # terrasses et canaux suivent la grille
			_flatten(site, t.radius, tier)
			d.villages.append({"pos": site, "y": d.height_at(site.x, site.y),
					"tier": tier, "radius": t.radius})
		if tier == 1:
			CoastPlan.place(d) # à la place de deux hameaux : leur tirage reste le même
		TownPlan.settle(self, tier)


func _find_site(t: Dictionary) -> Vector2:
	var best := Vector2.INF
	var best_score := INF
	var found := 0
	var radius: float = t.radius
	for attempt in 1500:
		if found >= 24:
			break
		var p := Vector2.from_angle(rng.randf() * TAU) * rng.randf_range(200.0, 900.0 * _size)
		var i := d.index_at(p.x, p.y)
		if d.inland[i] < t.from or d.inland[i] > t.to or d.river_dist[i] < radius + 12.0:
			continue
		if p.length() < 175.0 + radius:
			continue
		var crowded := false
		for v in d.villages:
			var gap: float = p.distance_to(v.pos) - radius - v.radius
			if gap < (120.0 if attempt < 900 else 45.0):
				crowded = true
				break
		if crowded:
			continue
		found += 1
		var lo := INF
		var hi := -INF
		for s in 12:
			var q := p + Vector2.from_angle(s * TAU / 12.0) * radius * (1.0 if s % 2 == 0 else 1.6)
			var h := d.height_at(q.x, q.y)
			lo = minf(lo, h)
			hi = maxf(hi, h)
		var score := hi - lo + (100.0 if lo < 1.5 else 0.0)
		if score < best_score:
			best_score = score
			best = p
	return best


func _flatten(p: Vector2, radius: float, tier: int) -> void:
	var sum := 0.0
	for s in 16:
		var q := p + Vector2.from_angle(s * TAU / 16.0) * radius * 0.6
		sum += d.height_at(q.x, q.y)
	var target := maxf(sum / 16.0, 2.6 + tier * 0.4)
	var reach := radius * 2.1
	_for_cells(p, reach, func(i: int, dist: float) -> void:
		var w := 1.0 - smoothstep(radius * 1.05, reach, dist)
		w *= smoothstep(4.0, 16.0, d.river_dist[i])
		d.heights[i] = lerpf(d.heights[i], target, w))


func _for_cells(p: Vector2, reach: float, action: Callable) -> void:
	for iz in range(maxi(ceili((p.y - reach + HALF) / CELL), 0),
			mini(floori((p.y + reach + HALF) / CELL), N - 1) + 1):
		for ix in range(maxi(ceili((p.x - reach + HALF) / CELL), 0),
				mini(floori((p.x + reach + HALF) / CELL), N - 1) + 1):
			var dist := Vector2(ix * CELL - HALF, iz * CELL - HALF).distance_to(p)
			if dist <= reach:
				action.call(iz * N + ix, dist)


# --- Routes -----------------------------------------------------------------

## Plus court chemin depuis le château, en évitant pentes et rivières.
func _road_tree() -> PackedInt32Array:
	var prev := PackedInt32Array()
	prev.resize(CN * CN)
	prev.fill(-1)
	var cost := PackedFloat32Array()
	cost.resize(CN * CN)
	cost.fill(INF)
	var buckets: Array[Array] = []
	for i in 4000:
		buckets.append([])
	var shut := {} # on ne traverse pas un village côtier : la route s'arrête à son entrée
	for v in d.villages:
		if v.has("coast"):
			for i in CoastPlan.core_cells(v):
				shut[i] = true
	for g in d.gate_fronts():
		var c := roundi((g.y + HALF) / 16.0) * CN + roundi((g.x + HALF) / 16.0)
		cost[c] = 0.0
		prev[c] = c
		buckets[0].append(c)
	for b in buckets.size():
		var bucket: Array = buckets[b]
		var k := 0
		while k < bucket.size():
			var c: int = bucket[k]
			k += 1
			if int(cost[c] / 4.0) < b:
				continue
			var fc := _coarse_to_fine(c)
			var pc := d.cell_pos(fc)
			for n in _coarse_neighbours(c):
				var fn := _coarse_to_fine(n)
				var pn := d.cell_pos(fn)
				if d.heights[fn] < 1.0 and d.river_dist[fn] > 0.0:
					continue
				if maxf(absf(pn.x), absf(pn.y)) < IslandData.CASTLE_HALF + 6.0 or TownPlan.off_bridge(pn) \
						or shut.has(fn):
					continue
				var run := pc.distance_to(pn)
				var slope := absf(d.heights[fn] - d.heights[fc]) / run
				var step := run * (1.0 + 40.0 * slope * slope)
				if d.river_dist[fn] < 6.0:
					step += 70.0
				var total := cost[c] + step
				if total < cost[n]:
					cost[n] = total
					prev[n] = c
					buckets[clampi(int(total / 4.0), b, 3999)].append(n)
	return prev


func _build_roads() -> void:
	var prev := _road_tree()
	var used := {}
	var road_y := PackedFloat32Array()
	road_y.resize(N * N)
	var lines: Array[PackedVector3Array] = []
	for v in d.villages:
		var gate: Vector2 = v.get("gate", v.pos)
		var c := roundi((gate.y + HALF) / 16.0) * CN + roundi((gate.x + HALF) / 16.0)
		if prev[c] == -1:
			continue
		var pts := PackedVector3Array([Vector3(gate.x, v.y, gate.y)])
		while true:
			var p := _coarse_pos(c)
			pts.append(Vector3(p.x, d.height_at(p.x, p.y), p.y))
			if used.has(c) or prev[c] == c:
				break
			used[c] = true
			c = prev[c]
		var line := _smooth(pts)
		var raw := PackedVector2Array()
		for p in line:
			raw.append(Vector2(p.x, p.z))
		_find_bridges(raw)
		lines.append(line)
	# Tous les ponts connus : chaque chemin les prend dans leur axe, puis façonne le terrain.
	for straight in lines:
		var line := BridgeApproach.align(straight, d.bridges, d.height_at)
		var flat := PackedVector2Array()
		for p in line:
			flat.append(Vector2(p.x, p.z))
		d.roads.append(flat)
		for k in line.size() - 1:
			for s in 2:
				var p := line[k].lerp(line[k + 1], s * 0.5)
				_stamp_road(p, road_y)
	for i in N * N:
		var dist := d.road_dist[i]
		if dist >= 24.0 or d.river_dist[i] < 9.0:
			continue
		var give := maxf(dist - 3.0, 0.0) * 0.5
		d.heights[i] = clampf(d.heights[i], road_y[i] - give, road_y[i] + give)
	_grade_roads()


## Combien de piliers et de battants de porte ce tracé serre de trop près.
func _posts_crowded(road: PackedVector2Array) -> int:
	var count := 0
	for b: Dictionary in d.buildings:
		if not (b.kind as String).begins_with("gate_"):
			continue
		var at := Vector2(b.pos.x, b.pos.z)
		for k in road.size() - 1:
			if Geometry2D.get_closest_point_to_segment(at, road[k], road[k + 1]).distance_to(at) < GATE_CLEAR:
				count += 1
				break
	return count


## Redresse les tracés aux ponts après coup, et la distance au chemin avec eux.
func _align_roads() -> void:
	for n in d.roads.size():
		var line := PackedVector3Array()
		for p: Vector2 in d.roads[n]:
			line.append(Vector3(p.x, 0, p.y))
		var straight := BridgeApproach.align(line, d.bridges, d.height_at)
		var flat := PackedVector2Array()
		for p in straight:
			flat.append(Vector2(p.x, p.z))
		if flat == d.roads[n] or _posts_crowded(flat) > _posts_crowded(d.roads[n]):
			continue # jamais dans un pilier de porte : ce chemin garde son tracé
		d.roads[n] = flat
		for bridge: Dictionary in d.bridges:
			var centre := Vector2(bridge.pos.x, bridge.pos.z)
			if Array(flat).any(func(p: Vector2) -> bool: return p.distance_to(centre) < 30.0):
				_repaint_roads(centre)


## Adoucit les routes à flanc de montagne : entre deux points voisins proches
## d'une route, le dénivelé en trop est partagé (déblai en haut, remblai en bas).
func _grade_roads() -> void:
	var movable := PackedByteArray()
	movable.resize(N * N)
	var cells := PackedInt32Array()
	for i in N * N:
		if d.road_dist[i] < ROAD_GRADE_REACH and d.river_dist[i] >= 9.0 \
				and d.cell_pos(i).length() > CASTLE_FLAT:
			movable[i] = 1
			cells.append(i)
	var max_step := ROAD_MAX_GRADE * CELL
	for pass_i in 24:
		var changed := false
		for i in cells:
			for o: int in [1, -1, N, -N]:
				var j := i + o
				var excess := absf(d.heights[i] - d.heights[j]) - max_step
				if excess <= 0.08:
					continue
				var move := excess * signf(d.heights[j] - d.heights[i])
				if movable[j] == 1:
					move *= 0.5
					d.heights[j] -= move
				d.heights[i] += move
				changed = true
		if not changed:
			break


func _stamp_road(p: Vector3, road_y: PackedFloat32Array) -> void:
	const REACH := 24.0
	for iz in range(maxi(ceili((p.z - REACH + HALF) / CELL), 0),
			mini(floori((p.z + REACH + HALF) / CELL), N - 1) + 1):
		var dz := iz * CELL - HALF - p.z
		for ix in range(maxi(ceili((p.x - REACH + HALF) / CELL), 0),
				mini(floori((p.x + REACH + HALF) / CELL), N - 1) + 1):
			var dx := ix * CELL - HALF - p.x
			var dist := sqrt(dx * dx + dz * dz)
			var i := iz * N + ix
			if dist < d.road_dist[i]:
				d.road_dist[i] = dist
				road_y[i] = p.y


## Un pont à chaque endroit où la route traverse l'eau.
func _find_bridges(road: PackedVector2Array) -> void:
	for k in road.size() - 1:
		var a := road[k]
		var b := road[k + 1]
		for river in d.rivers:
			var line: PackedVector3Array = river.points
			for m in line.size() - 1:
				var hit: Variant = Geometry2D.segment_intersects_segment(a, b,
						Vector2(line[m].x, line[m].z), Vector2(line[m + 1].x, line[m + 1].z))
				if hit == null:
					continue
				var p: Vector2 = hit
				if d.bridges.any(func(o: Dictionary) -> bool:
						return Vector2(o.pos.x, o.pos.z).distance_to(p) < 20.0):
					continue
				# Le pont coupe la rivière à angle droit : la travée reste courte.
				var flow := Vector2(line[m + 1].x - line[m].x, line[m + 1].z - line[m].z)
				d.bridges.append({"pos": Vector3(p.x, line[m].y + 0.9, p.y),
						"rot": -flow.orthogonal().angle(), "length": river.width + 9.0})


# --- Château et maisons -----------------------------------------------------

## tint : NAN pour le tirer du hasard principal.
func _add_building(kind: String, p: Vector2, rot: float, size: Vector3, y := NAN, tint := NAN) -> void:
	d.buildings.append({"kind": kind, "rot": rot, "size": size,
			"tint": rng.randf() if is_nan(tint) else tint,
			"pos": Vector3(p.x, d.height_at(p.x, p.y) if is_nan(y) else y, p.y)})
	var look := HomeFamilies.look_outside(d, kind, p.x, p.y)
	if not look.is_empty():
		d.buildings[-1].look = look


func _place_castle() -> void:
	var half := IslandData.CASTLE_HALF
	var y := d.castle_y
	for side in 4:
		var rot := side * PI * 0.5
		var out := Vector2(0, 1).rotated(-rot)
		var along := Vector2(1, 0).rotated(-rot)
		var wing := half - 7.0
		for s: float in [-1.0, 1.0]:
			_add_building("castle_wall", out * half + along * s * (7.0 + wing * 0.5), rot,
					Vector3(wing, 11, 4), y)
		_add_building("castle_gate", out * half, rot, Vector3(14, 14, 6), y)
		var corner: Dictionary = TownCatalog.CITADEL.towers.corner
		_add_building("castle_tower", (out + along) * half, rot,
				Vector3(corner.radius * 2.0, corner.top, corner.radius * 2.0), y)
	_add_building("castle_keep", Vector2.ZERO, 0.0,
			Vector3(ThroneHall.OUTER * 2.0, ThroneHall.HEIGHT, ThroneHall.OUTER * 2.0), y)
	TownPlan.dress_citadel(self)


func _place_houses() -> void:
	for index in d.villages.size():
		var v := d.villages[index]
		if v.has("coast"):
			CoastPlan.build(self, index)
			continue
		var tier: int = v.tier
		var centre: Vector2 = v.pos
		var radius: float = v.radius
		_add_building("well", centre + IslandData.WELL_OFFSET, 0.0, Vector3(2.4, 2.4, 2.4))
		if TownCatalog.WORKS.has(tier):
			_place_town_wall(index, centre, radius)
		_place_homes(index, tier, centre, radius)
		if tier == 1:
			_place_fields(centre, radius)


## Les maisons d'un village : d'abord les formes exigées, les plus grandes en tête, puis au
## tirage. La porte regarde le centre et personne ne bâtit devant.
func _place_homes(index: int, tier: int, centre: Vector2, radius: float) -> void:
	var well := centre + IslandData.WELL_OFFSET
	var style := TownCatalog.of(d.villages[index])
	var taken := TownPlan.belfry(self, index, d.villages[index])
	var walls := TownPlan.terrace_areas(d, index)
	var table := home_table(d, index)
	var queue: Array[String] = []
	for line: Array in table:
		for k in int(line[2]):
			queue.append(line[0])
	queue.sort_custom(func(a: String, b: String) -> bool: return _ground_area(a) > _ground_area(b))
	var homes: Array[Dictionary] = [] # {kind, c, half, rot}
	var porches: Array[Vector2] = []
	var tally := {}
	var slot := ""
	var tries := 0
	for attempt in int(HOUSING.tries):
		if homes.size() >= int(TIERS[tier].houses):
			break
		if slot == "" or tries > int(HOUSING.per_home):
			slot = queue.pop_front() if slot == "" and not queue.is_empty() else _pick_home(table, tally)
			tries = 0
		tries += 1
		var p := Vector2.ZERO
		var size := Vector3.ZERO
		var turn := 0.0
		if style.is_empty():
			p = centre + Vector2.from_angle(rng.randf() * TAU) * rng.randf_range(12.0, radius * 0.84)
			turn = atan2(centre.x - p.x, centre.y - p.y)
		else:
			size = _home_size(slot)
			var site := TownPlan.home_site(rng, d.villages[index], size)
			if site.is_empty():
				continue
			p = site.c
			turn = site.rot
			if p.distance_to(centre) > radius - float(HOUSING.edge): # son butin compte dans le village
				continue
		# Pas la forme de la plus proche voisine.
		var kind := slot
		var closest := float(HOUSING.alike)
		var alike := ""
		for other in homes:
			if p.distance_to(other.c) < closest:
				closest = p.distance_to(other.c)
				alike = other.kind
		if kind == alike:
			if not style.is_empty(): # la place dépend de la taille : à l'essai suivant
				slot = _pick_home(table, tally, alike)
				continue
			kind = _pick_home(table, tally, alike)
		if style.is_empty():
			size = _home_size(kind)
		var area := {"kind": kind, "c": p, "half": Vector2(size.x, size.z) * 0.5, "rot": turn}
		# Du moins cher au plus cher : le terrain n'est lu que pour une place libre.
		if _point_gap(area, well) < float(HOUSING.well) \
				or taken.any(func(o: Dictionary) -> bool: return not _apart(area, o, HOUSING.gap)) \
				or homes.any(func(o: Dictionary) -> bool: return not _apart(area, o, HOUSING.gap)) \
				or porches.any(func(q: Vector2) -> bool: return _point_gap(area, q) < float(HOUSING.porch_gap)):
			continue
		if TownCatalog.WORKS.has(tier) and _corners_of(area).any(func(q: Vector2) -> bool:
				return q.distance_to(centre) > radius - float(HOUSING.wall)):
			continue
		if not _clear_ground(area):
			continue
		var door := BuildingPlan.door_of(kind, size)
		var porch := p + Vector2(door.x, door.y + BuildingPlan.PORCH).rotated(-turn)
		if porch.distance_to(well) < 4.0 \
				or (homes + taken).any(func(o: Dictionary) -> bool: return _point_gap(o, porch) < float(HOUSING.porch_gap)) \
				or walls.any(func(o: Dictionary) -> bool: return _point_gap(o, porch) < float(HOUSING.terrace_gap)):
			continue
		# Devant une cour, l'entrée de la cour reste libre aussi.
		var mouth := p + Vector2(door.x, size.z * 0.5 + float(HOUSING.mouth)).rotated(-turn)
		var yard: bool = size.z * 0.5 - door.y > 1.0
		if yard and homes.any(func(o: Dictionary) -> bool: return _point_gap(o, mouth) < float(HOUSING.porch_gap)):
			continue
		if not _level_site(p, size, turn):
			continue
		homes.append(area)
		porches.append(porch)
		if yard:
			porches.append(mouth)
		tally[kind] = int(tally.get(kind, 0)) + 1
		slot = ""
		_add_building(kind, p, turn, size)
		d.buildings[-1].village = index
	_convert_homes(index, tier)
	for b in d.buildings:
		if b.get("village", -1) == index and BuildingPlan.enterable(b.kind):
			var look := HomeFamilies.look(b.kind, HomeFamilies.of_home(d, index, b.kind))
			b.look = look if b.kind in TownCatalog.OWN_LOOK else (style.get("home", {}) as Dictionary).merged(look)


## Les formes de maisons d'un village : celles de son style, sinon de son niveau (TIERS) ; de plus, au rivage, celles de « shore ».
static func home_table(data: IslandData, index: int) -> Array:
	var village := data.villages[index]
	var table: Array = TownCatalog.of(village).get("homes", TIERS[village.tier].homes)
	var shore: Array = TIERS[village.tier].get("shore", [])
	return table if shore.is_empty() or Styles.of_village(data, index) != Styles.SEA else table + shore


func _home_size(kind: String) -> Vector3:
	var shape: Dictionary = HomeCatalog.HOMES[kind]
	var size: Vector3 = shape.size_min
	for axis in 3:
		size[axis] = rng.randf_range(shape.size_min[axis], shape.size_max[axis])
	return size


## Change la sorte d'une maison du village (TIERS « convert ») sans déplacer quoi que ce soit :
## la nouvelle emprise tient dans l'ancienne. Son hasard est à part.
func _convert_homes(index: int, tier: int) -> void:
	var town := TownCatalog.of(d.villages[index])
	var table := home_table(d, index)
	var minimum := {}
	for line: Array in table:
		minimum[line[0]] = int(line[2])
	var wishes: Dictionary = town.get("convert", TIERS[tier].get("convert", {}))
	for kind: String in wishes:
		var mine := d.buildings.filter(func(b: Dictionary) -> bool: return b.get("village", -1) == index)
		var host := {}
		var best := -1000
		for old: String in wishes[kind]:
			var same := mine.filter(func(b: Dictionary) -> bool: return b.kind == old)
			var spare: int = same.size() - int(minimum.get(old, 0))
			if not same.is_empty() and spare > best:
				best = spare
				host = same[-1]
		if host.is_empty():
			continue
		var own := RandomNumberGenerator.new()
		own.seed = hash([d.seed_value, index, kind])
		var style: Dictionary = HomeCatalog.HOMES[kind]
		var size: Vector3 = style.size_min
		for axis in 3:
			var most: float = style.size_max[axis] if axis == 1 else minf(style.size_max[axis], host.size[axis])
			size[axis] = own.randf_range(minf(style.size_min[axis], most), most)
		host.kind = kind
		host.size = size


## Une forme au poids, parmi celles qui n'ont pas atteint leur maximum (hors « avoid »).
func _pick_home(table: Array, tally: Dictionary, avoid := "") -> String:
	var open := table.filter(func(line: Array) -> bool:
			return line[0] != avoid and int(tally.get(line[0], 0)) < int(line[3]))
	var total := 0.0
	for line: Array in open:
		total += line[1]
	var r := rng.randf() * total
	for line: Array in open:
		r -= line[1]
		if r < 0.0:
			return line[0]
	return table[0][0] if open.is_empty() else open[-1][0]


static func _ground_area(kind: String) -> float:
	var size: Vector3 = HomeCatalog.HOMES[kind].size_max
	return size.x * size.z


static func _corners_of(area: Dictionary) -> Array[Vector2]:
	var out: Array[Vector2] = []
	for corner: Vector2 in [Vector2(-1, -1), Vector2(1, -1), Vector2(1, 1), Vector2(-1, 1)]:
		out.append((area.c as Vector2) + (corner * (area.half as Vector2)).rotated(-area.rot))
	return out


## Distance d'un point à une emprise tournée.
static func _point_gap(area: Dictionary, p: Vector2) -> float:
	var local := (p - (area.c as Vector2)).rotated(area.rot)
	return (local.abs() - (area.half as Vector2)).max(Vector2.ZERO).length()


## Deux emprises tournées sont-elles à plus de « gap » l'une de l'autre (sur un de leurs axes) ?
static func _apart(a: Dictionary, b: Dictionary, gap: float) -> bool:
	var between: Vector2 = (b.c as Vector2) - (a.c as Vector2)
	if between.length() > (a.half as Vector2).length() + (b.half as Vector2).length() + gap:
		return true # trop loin pour se toucher, quel que soit leur sens
	for rot: float in [a.rot, b.rot]:
		for axis: Vector2 in [Vector2.RIGHT, Vector2.DOWN]:
			var n := axis.rotated(-rot)
			var reach := gap
			for area: Dictionary in [a, b]:
				reach += absf(n.dot(Vector2.RIGHT.rotated(-area.rot))) * area.half.x \
						+ absf(n.dot(Vector2.DOWN.rotated(-area.rot))) * area.half.y
			if absf(n.dot(between)) > reach:
				return true
	return false


## Ni route, ni rivière, ni eau sous toute l'emprise.
func _clear_ground(area: Dictionary) -> bool:
	var half: Vector2 = area.half
	var i := d.index_at(area.c.x, area.c.y)
	if d.road_dist[i] < minf(half.x, half.y) + 3.0:
		return false
	var steps := Vector2i((half * 2.0 / 2.5).ceil())
	for x in steps.x + 1:
		for z in steps.y + 1:
			var local := Vector2(float(x) / steps.x, float(z) / steps.y) * half * 2.0 - half
			var q: Vector2 = (area.c as Vector2) + local.rotated(-area.rot)
			var k := d.index_at(q.x, q.y)
			if d.road_dist[k] < float(HOUSING.road) or d.river_dist[k] < float(HOUSING.river) or d.heights[k] < 1.2:
				return false
	return true


func _place_town_wall(index: int, centre: Vector2, radius: float) -> void:
	const SIDES: int = DeckPlan.WALL.sides
	var doubles := _double_openings(centre, radius)
	var work: int = TownCatalog.WORKS[d.villages[index].tier]
	for s in SIDES:
		var a := (s + 0.5) * TAU / SIDES
		var p := centre + Vector2.from_angle(a) * radius
		var length := 2.0 * radius * tan(PI / SIDES) + 0.6
		var i := d.index_at(p.x, p.y)
		# Une ouverture par route, plus quatre passages fixes.
		if _wall_opens(p, length, s) and not doubles.has(s):
			continue
		var y: float = d.villages[index].y # un chemin de ronde de niveau
		_add_building("town_wall", p, PI * 0.5 - a, Vector3(length, DeckPlan.WALL.height, DeckPlan.WALL.thick), y)
		d.buildings[-1].merge({"ring": index, "town": index, "work": work, "side": s, "towered": s % 5 == 2, "stair": false})
		if s % 5 == 2:
			_add_building("town_tower", p, PI * 0.5 - a, 
					Vector3(DeckPlan.TOWER.side, DeckPlan.TOWER.height, DeckPlan.TOWER.side), y)
			d.buildings[-1].merge({"ring": index, "town": index, "work": work, "walk": DeckPlan.WALL.height})


func _wall_opens(p: Vector2, length: float, side: int) -> bool:
	var i := d.index_at(p.x, p.y)
	return d.road_dist[i] < length * 0.5 + 4.0 or side % 5 == 0 or d.river_dist[i] < 6.0


## Les pans à refermer, pour que deux portes ne se touchent jamais : ceux qu'aucune route ne
## traverse à côté d'une autre ouverture, et, quand deux chemins arrivent au même endroit, le
## second (son chemin rejoint alors la porte voisine).
func _double_openings(centre: Vector2, radius: float) -> Dictionary:
	const SIDES: int = DeckPlan.WALL.sides
	var half := radius * tan(PI / SIDES) + 0.3
	var open := {} # pan -> traversée des routes (_road_crossing)
	var out := {}
	for s in SIDES:
		var p := centre + Vector2.from_angle((s + 0.5) * TAU / SIDES) * radius
		if _wall_opens(p, half * 2.0, s) and d.river_dist[d.index_at(p.x, p.y)] >= 6.0:
			open[s] = _road_crossing(p, _along(s) * half)
	for s: int in open:
		var next := (s + 1) % SIDES
		if not open.has(next) or not _crossed(open[s]) or not _crossed(open[next]) or out.has(s) or out.has(next):
			continue
		var gate := centre + _outward(s) * radius + _along(s) * _arch_at(open[s], half)
		var other := centre + _outward(next) * radius
		if gate.distance_to(other + _along(next) * _arch_at(open[next], half)) < TOWN_GATE.apart:
			out[next] = true
			_reroute(centre, other - _along(next) * half, other + _along(next) * half, gate, _outward(s))
	for s: int in open:
		if _crossed(open[s]):
			continue
		for near: int in [posmod(s - 1, SIDES), (s + 1) % SIDES]:
			if open.has(near) and not out.has(near):
				out[s] = true
	for s: int in open: # chaque chemin passe droit au milieu de sa porte
		if _crossed(open[s]) and not out.has(s):
			var mid := centre + _outward(s) * radius
			var side := _along(s) * half
			_reroute(centre, mid - side, mid + side, mid + _along(s) * _arch_at(_road_crossing(mid, side), half), _outward(s))
	return out


static func _outward(side: int) -> Vector2:
	return Vector2.from_angle((side + 0.5) * TAU / int(DeckPlan.WALL.sides))


static func _along(side: int) -> Vector2:
	return _outward(side).orthogonal()


static func _crossed(crossing: Vector2) -> bool:
	return crossing.x <= crossing.y


## Où se dresse l'arche d'un pan, depuis son milieu : là où passent les routes, sans déborder.
static func _arch_at(crossing: Vector2, half: float) -> float:
	if not _crossed(crossing):
		return 0.0
	var width := maxf(TOWN_GATE.passage, crossing.y - crossing.x + 6.0)
	var room := maxf(half - width * 0.5 - (PlaceCatalog.PROPS.gate_post.size as Vector3).x, 0.0)
	return clampf((crossing.x + crossing.y) * 0.5, -room, room)


## Les routes qui traversaient le pan a-b passent par la porte « gate », et le sol suit.
func _reroute(centre: Vector2, a: Vector2, b: Vector2, gate: Vector2, out: Vector2) -> void:
	var ends := {} # les carrefours restent en place
	for road: PackedVector2Array in d.roads:
		ends[road[0]] = true
		ends[road[-1]] = true
	var moved: Array[Vector2] = []
	for n in d.roads.size():
		var road: PackedVector2Array = d.roads[n]
		var line := PackedVector2Array()
		var added := {} # rangs, dans « line », des points posés ici : un second passage retombe sur les mêmes places
		var hits: Array[Vector2] = []
		for k in road.size():
			line.append(road[k])
			if k == road.size() - 1:
				break
			var hit: Variant = Geometry2D.segment_intersects_segment(road[k], road[k + 1], a, b)
			if hit == null:
				continue
			hits.append(hit)
			var way: Array[Vector2] = [gate + out * TOWN_GATE.approach, gate, gate - out * TOWN_GATE.approach]
			if road[k].distance_to(centre) < road[k + 1].distance_to(centre):
				way.reverse()
			for p in way:
				added[line.size()] = true
				line.append(p)
		if hits.is_empty():
			continue
		moved.append_array(hits)
		var kept := PackedVector2Array()
		for k in line.size():
			var p := line[k]
			if added.has(k) or ends.has(p) \
					or not hits.any(func(h: Vector2) -> bool: return h.distance_to(p) < TOWN_GATE.approach):
				kept.append(p)
		d.roads[n] = kept
	for hit in moved:
		_repaint_roads(hit)


## Recalcule la distance au chemin autour d'un point, d'après les tracés.
func _repaint_roads(at: Vector2) -> void:
	const REACH := 48.0 # au-delà de tout ce qui a bougé, plus la portée d'un chemin
	const FULL := 24.0
	var lines: Array[PackedVector2Array] = []
	for road: PackedVector2Array in d.roads:
		for k in road.size() - 1:
			if Geometry2D.get_closest_point_to_segment(at, road[k], road[k + 1]).distance_to(at) < REACH + FULL:
				lines.append(PackedVector2Array([road[k], road[k + 1]]))
	_for_cells(at, REACH, func(i: int, _dist: float) -> void:
		var p := d.cell_pos(i)
		var nearest := FAR
		for line in lines:
			nearest = minf(nearest, Geometry2D.get_closest_point_to_segment(p, line[0], line[1]).distance_to(p))
		d.road_dist[i] = nearest if nearest <= FULL else FAR)


## Où les routes traversent un pan [mid - reach, mid + reach] : [plus petite, plus grande]
## distance au milieu ; (INF, -INF) si aucune.
func _road_crossing(mid: Vector2, reach: Vector2) -> Vector2:
	var out := Vector2(INF, -INF)
	for road: PackedVector2Array in d.roads:
		for k in road.size() - 1:
			var hit: Variant = Geometry2D.segment_intersects_segment(road[k], road[k + 1], mid - reach, mid + reach)
			if hit != null:
				var t := (hit as Vector2 - mid).dot(reach.normalized())
				out = Vector2(minf(out.x, t), maxf(out.y, t))
	return out


## Recherche du passage d'une porte : voisinage lu, décalages puis élargissements essayés.
const GATE_LANE := {"reach": 14.0, "shifts": [0.0, 1.0, -1.0, 2.0, -2.0, 3.0, -3.0], "widths": [0.0, 1.5, 3.0, 4.5]}
## Portes des villes : à chaque ouverture du rempart, deux piliers et une arche là où
## passe la route (au milieu sans route), deux battants ouverts vers le bourg et des courtines
## jusqu'au rempart. passage : largeur libre au moins ; clear : jeu voulu autour des maisons ;
## apart : deux portes plus proches n'en font qu'une ; approach : ligne droite de part et d'autre.
const TOWN_GATE := {"passage": 8.0, "clear": 0.3, "apart": 24.0, "approach": 8.0}
## Devant elles, rien ne pousse : de chaque côté du passage, dehors et dedans (m).
const GATE_FRONT := {"side": 2.5, "outside": 22.0, "inside": 8.0}


func _place_gates() -> void:
	var walls := d.buildings.filter(func(b: Dictionary) -> bool: return b.kind == "town_wall")
	var standing := {}
	for b: Dictionary in walls:
		standing[[b.ring, b.side]] = true
	const SIDES: int = DeckPlan.WALL.sides
	var post: Vector3 = PlaceCatalog.PROPS.gate_post.size
	var leaf: Vector3 = PlaceCatalog.PROPS.gate_leaf.size
	var others := d.buildings.filter(func(b: Dictionary) -> bool: return b.kind != "field")
	for index in d.villages.size():
		var v := d.villages[index]
		if not TownCatalog.WORKS.has(v.tier):
			continue
		var centre: Vector2 = v.pos
		var radius: float = v.radius
		var y: float = v.y
		for side in SIDES:
			if standing.has([index, side]):
				continue
			var a := (side + 0.5) * TAU / SIDES
			var mid := centre + Vector2.from_angle(a) * radius
			if d.river_dist[d.index_at(mid.x, mid.y)] < 6.0:
				continue
			var rot := PI * 0.5 - a
			var along := Vector2(1, 0).rotated(-rot)
			var out := Vector2(0, 1).rotated(-rot)
			var half := radius * tan(PI / SIDES) + 0.3
			# La route traverse-t-elle ce pan, et où ?
			var crossing := _road_crossing(mid, along * half)
			var width: float = TOWN_GATE.passage
			if _crossed(crossing):
				width = maxf(width, crossing.y - crossing.x + 6.0)
			var at := _arch_at(crossing, half)
			if width * 0.5 + post.x > half + 0.5:
				continue # la route longe le pan : il reste ouvert
			var opening := _gate_opening(others, mid, rot, half, at, width, _crossed(crossing))
			at = opening.x
			width = opening.y
			for end: float in [-1.0, 1.0]:
				var edge := at + end * (width * 0.5 + post.x * 0.5)
				var piece := _gate_piece(others, index, "gate_post", mid + along * edge, rot, post, y)
				if piece.is_empty():
					continue
				if end < 0.0:
					piece.span = width
				_gate_piece(others, index, "gate_leaf", mid + along * (at + end * (width * 0.5 + leaf.x * 0.5))
						- out * (post.z * 0.5 + leaf.z * 0.5), rot, leaf, y)
				var from := at + end * (width * 0.5 + post.x)
				var length := half - end * from
				if length > 1.0:
					var wing: Vector3 = PlaceCatalog.PROPS.gate_wing.size
					_gate_piece(others, index, "gate_wing", mid + along * (from + end * length * 0.5), rot,
							Vector3(length, wing.y, wing.z), y)


## Milieu et largeur d'une porte dont le passage contient un chemin de cases libres : la grille
## de marche, de 4 m, peut manquer un passage de 5 m qui tombe entre deux rangs. On décale
## d'abord la porte (sauf sur une route), puis on l'élargit. Sans tirage.
func _gate_opening(others: Array, mid: Vector2, rot: float, half: float, at: float, width: float,
		on_road: bool) -> Vector2:
	var post: float = PlaceCatalog.PROPS.gate_post.size.x
	var near := others.filter(func(b: Dictionary) -> bool:
			return not b.kind.begins_with("town_") and Vector2(b.pos.x, b.pos.z).distance_to(mid) < 40.0)
	var full := {} # cases du voisinage prises par une maison
	_for_cells(mid, GATE_LANE.reach, func(i: int, _dist: float) -> void:
		for b: Dictionary in near:
			var local := (d.cell_pos(i) - Vector2(b.pos.x, b.pos.z)).rotated(b.rot)
			if absf(local.x) <= maxf(b.size.x * 0.5 + 0.6, 2.1) and absf(local.y) <= maxf(b.size.z * 0.5 + 0.6, 2.1):
				full[i] = true)
	for wider: float in GATE_LANE.widths:
		for shift: float in ([0.0] if on_road else GATE_LANE.shifts):
			var size := width + wider
			var room := half - size * 0.5 - post
			if room >= -0.5 and absf(at + shift) <= maxf(room, absf(at)) \
					and _lane_through(mid, rot, at + shift, size, full):
				return Vector2(at + shift, size)
	return Vector2(at, width)


## Va-t-on de dehors à dedans par des cases libres, entre les piliers et les battants ?
func _lane_through(mid: Vector2, rot: float, at: float, width: float, full: Dictionary) -> bool:
	var free := {}
	var queue: Array[int] = []
	_for_cells(mid, GATE_LANE.reach, func(i: int, _dist: float) -> void:
		var p := (d.cell_pos(i) - mid).rotated(rot)
		var side := absf(p.x - at) - width * 0.5
		var in_wall := absf(p.y) <= 2.1 and side >= -1.3 # mêmes marges que _mark_blocked
		var in_leaf := p.y <= -0.5 and p.y >= -5.3 and absf(side) <= 2.25
		if not in_wall and not in_leaf and not full.has(i):
			free[i] = p.y
			if p.y > 6.0:
				queue.append(i))
	var seen := {}
	while not queue.is_empty():
		var c: int = queue.pop_back()
		if seen.has(c):
			continue
		seen[c] = true
		if free[c] < -7.0:
			return true
		for dz in [-1, 0, 1]:
			for dx in [-1, 0, 1]:
				var n: int = c + dz * N + dx
				if free.has(n) and free.has(c + dx) and free.has(c + dz * N):
					queue.append(n)
	return false


## Pose une pièce de porte si elle ne traverse aucun bâtiment ; {} sinon. L'arche n'est
## tendue que si ses deux piliers tiennent.
func _gate_piece(others: Array, town: int, kind: String, p: Vector2, rot: float, size: Vector3, y: float) -> Dictionary:
	var mine := _footprint(p, rot, Vector2(size.x, size.z) * 0.5 - Vector2.ONE * 0.05)
	for o: Dictionary in others:
		var at := Vector2(o.pos.x, o.pos.z)
		if at.distance_to(p) > 40.0 or o.kind.begins_with("town_"):
			continue
		var grow: float = TOWN_GATE.clear
		if not Geometry2D.intersect_polygons(mine, _footprint(at, o.rot,
				Vector2(o.size.x, o.size.z) * 0.5 + Vector2.ONE * grow)).is_empty():
			return {}
	_add_building(kind, p, rot, size, y, 0.0)
	d.buildings[-1].merge({"town": town, "work": TownCatalog.WORKS[d.villages[town].tier]})
	return d.buildings[-1]


static func _footprint(p: Vector2, rot: float, half: Vector2) -> PackedVector2Array:
	var out := PackedVector2Array()
	for c: Vector2 in [Vector2(-1, -1), Vector2(1, -1), Vector2(1, 1), Vector2(-1, 1)]:
		out.append(p + (c * half).rotated(-rot))
	return out


func _place_fields(centre: Vector2, radius: float) -> void:
	var count := 0
	for attempt in 60:
		if count >= 3:
			return
		var p := centre + Vector2.from_angle(rng.randf() * TAU) * (radius + rng.randf_range(12.0, 24.0))
		var i := d.index_at(p.x, p.y)
		if d.slope_at(p.x, p.y) > 0.12 or d.heights[i] < 2.0 or d.road_dist[i] < 14.0 \
				or d.river_dist[i] < 16.0:
			continue
		if d.buildings.any(func(b: Dictionary) -> bool:
				return b.kind == "field" and Vector2(b.pos.x, b.pos.z).distance_to(p) < 24.0):
			continue
		count += 1
		_add_building("field", p, rng.randf() * TAU, Vector3(18, 0.3, 12))


## Un escalier à chaque bout d'un tronçon de rempart, là où aucune maison ne gêne. Après les
## maisons et sans hasard : elles ne bougent pas. Un pied qu'on ne peut pas rejoindre à pied
## est refusé, et une tour qu'aucun escalier ne dessert n'est pas bâtie.
func _place_stairs() -> void:
	var walls := d.buildings.filter(func(b: Dictionary) -> bool: return b.kind == "town_wall")
	if walls.is_empty():
		return
	var runs := _wall_runs(walls)
	var fits := walls.filter(_stair_fits)
	var before := d.blocked.duplicate()
	while true:
		_choose_stairs(walls, runs, fits)
		d.blocked = before.duplicate()
		_mark_blocked()
		var reach := d.walk_field()
		var cut := fits.filter(func(b: Dictionary) -> bool:
				if not b.stair:
					return false
				var entry: Vector2 = DeckPlan.STAIR.entry
				var at := Vector2(b.pos.x, b.pos.z) + entry.rotated(-b.rot)
				return reach[d.index_at(at.x, at.y)] < 0)
		if cut.is_empty():
			break
		fits = fits.filter(func(b: Dictionary) -> bool: return not cut.has(b))
	d.blocked = before
	for run: Array in runs:
		if run.any(func(b: Dictionary) -> bool: return b.stair):
			continue
		for b: Dictionary in run:
			if not b.towered:
				continue
			b.towered = false
			for k in range(d.buildings.size() - 1, -1, -1):
				if d.buildings[k].kind == "town_tower" and d.buildings[k].pos == b.pos:
					d.buildings.remove_at(k)


## Les tronçons d'un seul tenant de chaque enceinte : des listes de pans voisins.
func _wall_runs(walls: Array) -> Array:
	var rings := {} # village -> {côté -> pan}
	for b: Dictionary in walls:
		if not rings.has(b.ring):
			rings[b.ring] = {}
		rings[b.ring][b.side] = b
	var out := []
	var sides: int = DeckPlan.WALL.sides
	for ring: Dictionary in rings.values():
		var start := 0 # juste après une ouverture, s'il y en a une
		for s in sides:
			if not ring.has(s):
				start = s + 1
				break
		var run := []
		for k in sides:
			var s := (start + k) % sides
			if ring.has(s):
				run.append(ring[s])
			elif not run.is_empty():
				out.append(run)
				run = []
		if not run.is_empty():
			out.append(run)
	return out


## Désigne les escaliers parmi les pans possibles : deux par quart d'enceinte, puis un pour
## chaque tronçon à tour qui n'en a pas.
func _choose_stairs(walls: Array, runs: Array, fits: Array) -> void:
	var quarters := {} # [village, quart] -> pans possibles
	for b: Dictionary in walls:
		b.stair = false
	for b: Dictionary in fits:
		@warning_ignore("integer_division")
		var key := Vector2i(b.ring, b.side / (int(DeckPlan.WALL.sides) / 4))
		if not quarters.has(key):
			quarters[key] = []
		quarters[key].append(b)
	var chosen := []
	for free: Array in quarters.values():
		chosen.append_array([free[0], free[-1]])
	for b: Dictionary in chosen:
		b.stair = true
	for run: Array in runs:
		if not run.any(func(b: Dictionary) -> bool: return b.towered) \
				or run.any(func(b: Dictionary) -> bool: return b.stair):
			continue
		for b: Dictionary in run:
			if fits.has(b):
				b.stair = true
				chosen.append(b)
				break
	for b: Dictionary in chosen:
		_level_stair(Vector2(b.pos.x, b.pos.z), b.rot, b.pos.y)


func _stair_fits(b: Dictionary) -> bool:
	if b.towered:
		return false
	var p := Vector2(b.pos.x, b.pos.z)
	# Les seules maisons à moins de 20 m d'un des points, pour ne pas relire toute l'île à chacun.
	var near := d.buildings.filter(func(other: Dictionary) -> bool:
			return HomeCatalog.HOMES.has(other.kind) and p.distance_squared_to(Vector2(other.pos.x, other.pos.z)) < 1000.0)
	for x in range(-7, 6):
		for z in range(2, 9):
			var q := p + Vector2(x, -z).rotated(-b.rot)
			if d.river_dist[d.index_at(q.x, q.y)] < 4.0:
				return false
			for other: Dictionary in near:
				if q.distance_squared_to(Vector2(other.pos.x, other.pos.z)) > 400.0:
					continue
				var local := (q - Vector2(other.pos.x, other.pos.z)).rotated(other.rot)
				if absf(local.x) < other.size.x * 0.5 + 0.9 and absf(local.y) < other.size.z * 0.5 + 0.9:
					return false
	return true


## Aplanit le pied d'un escalier à la hauteur du rempart.
func _level_stair(p: Vector2, rot: float, y: float) -> void:
	var margin := CELL * 1.42
	_for_cells(p, 20.0, func(i: int, _dist: float) -> void:
		var local := (d.cell_pos(i) - p).rotated(rot)
		if local.x >= -6.5 - margin and local.x <= 4.0 + margin and local.y >= -8.5 - margin \
				and local.y <= margin and d.river_dist[i] >= 4.0 and not _levels.has(i): # sous une maison
			d.heights[i] = y)


## Aplanit le sol sous une maison et devant sa porte : le relief ne perce pas le plancher.
## Faux, sans rien changer, si une maison voisine a déjà fixé une autre altitude.
func _level_site(p: Vector2, size: Vector3, rot: float) -> bool:
	var y := d.height_at(p.x, p.y)
	var half := Vector2(size.x, size.z) * 0.5
	var margin := CELL * 1.42 # aussi les cases que la maison touche en biais
	var cells := PackedInt32Array()
	_for_cells(p, half.length() + 10.0, func(i: int, _dist: float) -> void:
		var local := (d.cell_pos(i) - p).rotated(rot)
		if absf(local.x) <= half.x + margin and local.y >= -half.y - margin \
				and local.y <= half.y + BuildingPlan.DOOR_OUT + margin:
			cells.append(i))
	for i in cells:
		if absf(_levels.get(i, y) - y) > 0.02:
			return false
	for i in cells:
		_levels[i] = _levels.get(i, y)
		d.heights[i] = _levels[i]
	return true


# --- Lieux isolés ----------------------------------------------------------

## Chalets, scieries, ruines... (place_catalog.gd). Un hasard à part : ces lieux ne déplacent
## ni les villages ni les départs. late : ceux placés après les départs et la forêt.
func _place_places(late: bool) -> void:
	var local := RandomNumberGenerator.new()
	local.seed = hash([d.seed_value, "late" if late else "places"])
	var forest := _noise(6, 170.0, 2) # le même bruit que les arbres
	for kind: String in PlaceCatalog.PLACES:
		var spec: Dictionary = PlaceCatalog.PLACES[kind]
		if spec.get("late", false) != late or spec.get("on_demand", false):
			continue
		var shore: bool = spec.get("shore", false)
		for k in int(spec.count):
			var zone: Array = spec.zones[k % spec.zones.size()]
			var best := Vector2.INF
			var best_score := -INF
			var found := 0
			for attempt in 1500:
				var p := _shore_point(local, spec) if shore else Vector2.from_angle(local.randf() * TAU) \
						* local.randf_range(spec.gap.castle, PlaceCatalog.FARTHEST)
				if not _place_fits(p, spec, zone):
					continue
				found += 1
				var score := forest.get_noise_2d(p.x, p.y) if spec.forest else 0.0
				if score > best_score:
					best_score = score
					best = p
				if found >= (16 if spec.forest else 1):
					break
			if best != Vector2.INF:
				_build_place(kind, spec, best, local)


## Un point de la plage, à quelques mètres de l'eau.
func _shore_point(local: RandomNumberGenerator, spec: Dictionary) -> Vector2:
	var dir := Vector2.from_angle(local.randf() * TAU)
	var r := HALF - 8.0
	while r > 300.0 and d.height_at(dir.x * r, dir.y * r) < spec.height[0]:
		r -= 2.0
	return dir * (r - local.randf_range(0.0, 8.0))


func _place_fits(p: Vector2, spec: Dictionary, zone: Array) -> bool:
	var gap: Dictionary = spec.gap
	var shore: bool = spec.get("shore", false)
	var i := d.index_at(p.x, p.y)
	if d.inland[i] < zone[0] or d.inland[i] > zone[1] or d.heights[i] < spec.height[0] or d.heights[i] > spec.height[1] \
			or d.river_dist[i] < gap.river or d.road_dist[i] < gap.road or p.length() < gap.castle:
		return false
	for v in d.villages:
		if p.distance_to(v.pos) < float(v.radius) + float(gap.village):
			return false
	for other in d.places:
		if p.distance_to(other.pos) < gap.place:
			return false
	if DragonPlan.covers(d, p, Vector2(spec.pad).length() * 0.5 + PEAK_CLEAR):
		return false
	if spec.get("late", false): # les départs sont déjà là
		for s in d.spawns:
			if Vector2(s.x, s.z).distance_to(p) < gap.spawn:
				return false
	else:
		# Les départs sont sur la plage, droit vers le large.
		var dir := p.normalized()
		var r := HALF - 8.0
		while r > 300.0 and d.height_at(dir.x * r, dir.y * r) < 1.0:
			r -= 4.0
		if r - p.length() < gap.spawn:
			return false
	# Terrain doux sur tout le replat et un peu autour (au bord de l'eau, un peu d'eau).
	var reach: float = Vector2(spec.pad).length() * 0.5 + 6.0
	var floor_y := -2.0 if shore else 1.5
	for ring: float in [0.0, 0.55, 1.0]:
		for s in 8:
			var q := p + Vector2.from_angle(s * TAU / 8.0) * reach * ring
			if d.slope_at(q.x, q.y) > spec.slope or d.height_at(q.x, q.y) < floor_y:
				return false
	return true


func _build_place(kind: String, spec: Dictionary, p: Vector2, local: RandomNumberGenerator) -> void:
	var turn := local.randf() * TAU
	if spec.get("shore", false): # la porte vers les terres, un peu de travers
		turn = atan2(-p.x, -p.y) + (turn / TAU - 0.5) * 0.9
	var pad: Vector2 = spec.pad
	if not _level_site(p, Vector3(pad.x, 0.0, pad.y), turn):
		return
	d.places.append({"kind": kind, "pos": p, "rot": turn, "building": d.buildings.size()})
	for line: Array in spec.buildings:
		var size: Vector3
		if PlaceCatalog.PROPS.has(line[0]):
			size = PlaceCatalog.PROPS[line[0]].size
		else:
			var style: Dictionary = HomeCatalog.HOMES[line[0]]
			size = style.size_min
			var share := local.randf()
			size = size.lerp(style.size_max, share)
		var at: Vector2 = p + (line[1] as Vector2).rotated(-turn)
		_add_building(line[0], at, turn + float(line[2]), size, NAN, local.randf())


func _in_place(p: Vector2) -> bool:
	for place in d.places:
		if p.distance_to(place.pos) < float(PlaceCatalog.PLACES[place.kind].clear):
			return true
	return false


## Les lieux tardifs retirent les arbres de leur clairière, et ceux qui restent tout près
## suivent le terrain aplani.
func _clear_late_places() -> void:
	var late := d.places.filter(func(p: Dictionary) -> bool:
			return PlaceCatalog.PLACES[p.kind].get("late", false))
	var kept: Array[Dictionary] = []
	for tree in d.trees:
		var at := Vector2(tree.pos.x, tree.pos.z)
		if _in_place(at):
			continue
		if late.any(func(p: Dictionary) -> bool: return at.distance_to(p.pos) < LEVEL_REACH):
			tree.pos.y = d.height_at(at.x, at.y) - 0.15
		kept.append(tree)
	d.trees = kept


func _mark_blocked() -> void:
	for b in d.buildings:
		if b.kind == "field" or PlaceCatalog.PROPS.get(b.kind, {}).get("flat", false):
			continue
		if b.kind == "castle_keep":
			_mark_hall()
			continue
		var solid := not (BuildingPlan.enterable(b.kind) or BuildingPlan.is_prop(b.kind))
		var p := Vector2(b.pos.x, b.pos.z)
		var half := Vector2(b.size.x, b.size.z) * 0.5 + Vector2(0.6, 0.6)
		_for_cells(p, half.length() + CELL, func(i: int, _dist: float) -> void:
			var local := (d.cell_pos(i) - p).rotated(b.rot)
			# Un mur mince entre deux points doit quand même bloquer la case la plus proche.
			if absf(local.x) <= maxf(half.x, 2.1) and absf(local.y) <= maxf(half.y, 2.1):
				if solid:
					d.blocked[i] = 1
				elif d.blocked[i] == 0:
					d.blocked[i] = 2)
	# Escaliers des remparts : les chemins à pied les contournent.
	var gap := IslandData.BODY_CLEARANCE
	for b in d.buildings:
		if not b.get("stair", false):
			continue
		var p := Vector2(b.pos.x, b.pos.z)
		var x0: float = DeckPlan.STAIR.x0
		var x1: float = x0 + DeckPlan.STAIR.run + DeckPlan.STAIR.landing
		var out: float = -b.size.z * 0.5 - DeckPlan.WALL.ledge - DeckPlan.STAIR.width
		_for_cells(p, 12.0, func(i: int, _dist: float) -> void:
			var local := (d.cell_pos(i) - p).rotated(b.rot)
			if local.x >= x0 - gap and local.x <= x1 + gap and local.y >= out - gap and local.y <= 0.0:
				d.blocked[i] = 1)
	# Tours rondes du château : toute case qui touche le disque est pleine.
	for turret in d.round_towers():
		var centre: Vector2 = turret.pos
		var reach: float = float(turret.radius) + CELL * 0.71
		_for_cells(centre, reach + CELL, func(i: int, _dist: float) -> void:
			if d.cell_pos(i).distance_to(centre) < reach:
				d.blocked[i] = 1)


## La salle du trône est creuse : seules les cases de ses murs (porte close comprise) sont
## pleines.
func _mark_hall() -> void:
	_for_cells(Vector2.ZERO, ThroneHall.OUTER * 1.5 + CELL, func(i: int, _dist: float) -> void:
		var p := d.cell_pos(i)
		var out := maxf(absf(p.x), absf(p.y))
		if out > ThroneHall.HALF and out < ThroneHall.OUTER + 0.6:
			d.blocked[i] = 1)


## Une maison à ailes dont la cour est enfermée par ses voisines n'aurait pas d'accès : elle
## devient la maison simple dont elle est tirée (« base »), plus petite, au même endroit.
func _fix_shut_courtyards() -> void:
	var winged := d.buildings.filter(func(b: Dictionary) -> bool:
			return BuildingPlan.enterable(b.kind) and HomeCatalog.HOMES[b.kind].has("wings") \
					and not HomeCatalog.HOMES[b.kind].get("made", false))
	if winged.is_empty():
		return
	var field := d.walk_field()
	var homes := Homes.new()
	homes.setup(d)
	var shrunk := false
	for home in homes.list:
		var b: Dictionary = d.buildings[home.index]
		if not winged.has(b) or homes.open_cell(d, home.outside, field) >= 0:
			continue
		b.kind = HomeCatalog.HOMES[b.kind].base
		b.size = HomeCatalog.HOMES[b.kind].size_min
		shrunk = true
	if shrunk: # les cases de l'ancienne emprise se libèrent
		for i in d.blocked.size():
			if d.blocked[i] == 2:
				d.blocked[i] = 0
		_mark_blocked()


## Sur une île réduite, plus serrée, une porte peut rester sans accès : la maison n'est
## pas bâtie. Jamais à la taille normale, qui ne change donc pas.
func _drop_shut_homes() -> void:
	var field := d.walk_field()
	var homes := Homes.new()
	homes.setup(d)
	var shut: Array[int] = []
	for home in homes.list:
		if home.village >= 0 and not HomeCatalog.HOMES[d.buildings[home.index].kind].get("made", false) \
				and (homes.open_cell(d, home.outside, field) < 0
				or not homes.walk_clear(home.outside, home.inside)):
			shut.append(home.index)
	if shut.is_empty():
		return
	shut.sort()
	shut.reverse()
	for index in shut:
		d.buildings.remove_at(index)
		for place in d.places:
			if place.building > index:
				place.building -= 1
	for i in d.blocked.size():
		if d.blocked[i] == 2:
			d.blocked[i] = 0
	_mark_blocked()


# --- Départs et végétation --------------------------------------------------

func _place_spawns() -> void:
	var turn := rng.randf() * TAU
	for k in SPAWN_COUNT:
		var base := turn + k * TAU / SPAWN_COUNT
		for attempt in 40:
			# Si une rivière ou un hameau occupe la plage, on se décale un peu.
			var a := base + (attempt % 2 * 2 - 1) * attempt * 0.0025
			var dir := Vector2.from_angle(a)
			var r := HALF - 8.0
			while r > 300.0 and d.height_at(dir.x * r, dir.y * r) < 1.0:
				r -= 2.0
			var p := dir * r
			var i := d.index_at(p.x, p.y)
			if attempt < 39 and (d.river_dist[i] < 8.0 or d.blocked[i] != 0
					or d.slope_at(p.x, p.y) > 0.5 or CoastPlan.covers(d, p, CoastPlan.Catalog.BEACH_CLEAR)):
				continue
			d.spawns.append(Vector3(p.x, d.height_at(p.x, p.y), p.y))
			break


func _grow_trees() -> void:
	var forest := _noise(6, 170.0, 2)
	const GAP := 9.0
	var count := int(2.0 * HALF / GAP)
	for iz in count:
		for ix in count:
			var x := (ix + rng.randf()) * GAP - HALF
			var z := (iz + rng.randf()) * GAP - HALF
			var roll := rng.randf()
			var i := d.index_at(x, z)
			var h := d.heights[i]
			var e := d.inland[i]
			if h < 1.4 or d.blocked[i] != 0 or d.river_dist[i] < 4.0 or d.road_dist[i] < 5.5:
				continue
			if maxf(absf(x), absf(z)) < IslandData.CASTLE_HALF + 22.0:
				continue
			var kind := ""
			var slope := d.slope_at(x, z)
			if slope > 0.75 or h > 88.0:
				kind = "rock" if roll < 0.10 else ""
			elif e < 0.085:
				kind = "palm" if roll < 0.10 else ""
			else:
				var f := forest.get_noise_2d(x, z)
				if roll < clampf(0.05 + f * 2.2, 0.03, 0.72):
					kind = "pine" if h + rng.randf_range(-12.0, 12.0) > 42.0 else "oak"
				elif roll > 0.99:
					kind = "rock"
			if kind == "" or _in_village(Vector2(x, z)) or _in_place(Vector2(x, z)):
				continue
			# Les départs restent dégagés.
			if _near_spawn(Vector2(x, z)):
				continue
			d.trees.append({"kind": kind, "pos": Vector3(x, d.height_at(x, z) - 0.15, z),
					"rot": rng.randf() * TAU, "scale": rng.randf_range(0.75, 1.35)})


## Les bois (WOODS), après la forêt ordinaire, qui reste la même.
func _grow_woods() -> void:
	var local := RandomNumberGenerator.new()
	local.seed = hash([d.seed_value, "woods"])
	var woods: Array[Vector3] = [] # x, z, rayon
	for band: Array in WOODS.bands:
		var radius := local.randf_range(WOODS.radius[0], WOODS.radius[1])
		for attempt in int(WOODS.tries):
			var p := Vector2.from_angle(local.randf() * TAU) * local.randf_range(120.0, PlaceCatalog.FARTHEST)
			if _wood_fits(p, radius, band, woods):
				woods.append(Vector3(p.x, p.y, radius))
				break
	var gap: float = WOODS.gap
	# Les arbres déjà là, rangés par case : on ne plante pas un tronc contre un autre.
	var standing := {}
	for tree in d.trees:
		var at := Vector2(tree.pos.x, tree.pos.z)
		var key := Vector2i((at / float(WOODS.trunks)).floor())
		if not standing.has(key):
			standing[key] = PackedVector2Array()
		standing[key].append(at)
	# Une seule trame pour tous : deux bois voisins ne s'empilent pas.
	var taken := {}
	for wood in woods:
		var centre := Vector2(wood.x, wood.y)
		var first := Vector2i(floori((wood.x - wood.z) / gap), floori((wood.y - wood.z) / gap))
		var span := ceili(wood.z * 2.0 / gap) + 1
		for iz in span:
			for ix in span:
				var cell := first + Vector2i(ix, iz)
				var p := (Vector2(cell) + Vector2(local.randf(), local.randf())) * gap
				var roll := local.randf()
				var turn := local.randf() * TAU
				var size := local.randf_range(0.8, 1.4)
				var out: float = p.distance_to(centre) / wood.z
				if taken.has(cell) or out > 1.0 \
						or roll > float(WOODS.chance) * clampf((1.0 - out) / float(WOODS.edge), 0.0, 1.0):
					continue
				if _near_place(p, float(WOODS.places)) or not _tree_fits(p) or _trunk_near(p, standing):
					continue
				taken[cell] = true
				var h := d.height_at(p.x, p.y)
				d.trees.append({"kind": "pine" if h + local.randf_range(-12.0, 12.0) > 42.0 else "oak",
						"pos": Vector3(p.x, h - 0.15, p.y), "rot": turn, "scale": size})


func _wood_fits(p: Vector2, radius: float, band: Array, woods: Array[Vector3]) -> bool:
	var i := d.index_at(p.x, p.y)
	if d.inland[i] < band[0] or d.inland[i] > band[1] or d.heights[i] < 2.0 or d.heights[i] > 80.0 \
			or d.slope_at(p.x, p.y) > 0.4 or p.length() < IslandData.CASTLE_HALF + radius + 30.0:
		return false
	for v in d.villages:
		if p.distance_to(v.pos) < float(v.radius) + radius * 0.5 + float(WOODS.village):
			return false
	return woods.all(func(w: Vector3) -> bool:
			return p.distance_to(Vector2(w.x, w.y)) > radius + w.z + float(WOODS.apart))


## À moins de « margin » mètres de la clairière d'un lieu ?
func _near_place(p: Vector2, margin: float) -> bool:
	return d.places.any(func(place: Dictionary) -> bool:
			return p.distance_to(place.pos) < float(PlaceCatalog.PLACES[place.kind].clear) + margin)


## Un tronc à moins de WOODS.trunks mètres ?
func _trunk_near(p: Vector2, standing: Dictionary) -> bool:
	var reach: float = WOODS.trunks
	var cell := Vector2i((p / reach).floor())
	for dz in [-1, 0, 1]:
		for dx in [-1, 0, 1]:
			for at in standing.get(cell + Vector2i(dx, dz), PackedVector2Array()):
				if at.distance_squared_to(p) < reach * reach:
					return true
	return false


## Un arbre tient-il ici, avec les mêmes dégagements que la forêt ordinaire ?
func _tree_fits(p: Vector2) -> bool:
	var i := d.index_at(p.x, p.y)
	if d.heights[i] < 1.4 or d.heights[i] > 88.0 or d.inland[i] < 0.085 or d.blocked[i] != 0 \
			or d.river_dist[i] < 4.0 or d.road_dist[i] < 5.5 or d.slope_at(p.x, p.y) > 0.75:
		return false
	if maxf(absf(p.x), absf(p.y)) < IslandData.CASTLE_HALF + 22.0:
		return false
	return not (_in_village(p) or _in_place(p) or _near_spawn(p))


## Buissons où se cacher : par petits groupes, surtout en lisière de forêt, au bord des
## routes et autour des villages.
func _grow_bushes() -> void:
	var forest := _noise(6, 170.0, 2)
	var gap: float = BUSHES.gap
	var count := int(2.0 * HALF / gap)
	for iz in count:
		for ix in count:
			var p := Vector2(ix + rng.randf(), iz + rng.randf()) * gap - Vector2.ONE * HALF
			var roll := rng.randf()
			var turn := rng.randf() * TAU
			var i := d.index_at(p.x, p.y)
			if d.heights[i] < 2.0 or d.inland[i] < 0.08:
				continue
			var chance: float = BUSHES.anywhere
			if absf(forest.get_noise_2d(p.x, p.y)) < 0.10:
				chance = BUSHES.forest_edge
			if d.road_dist[i] < BUSHES.road_reach:
				chance = BUSHES.road
			for v in d.villages:
				if absf(p.distance_to(v.pos) - v.radius) < BUSHES.village_reach:
					chance = BUSHES.village
			if roll > chance:
				continue
			for k in 1 + int(roll / chance * BUSHES.group):
				var q := p + Vector2.from_angle(turn + k * 2.2) * (1.5 * k)
				var size := 0.9 + 0.35 * fposmod(turn * 3.7 + k * 0.41, 1.0)
				if _bush_fits(q, size):
					d.bushes.append({"pos": Vector3(q.x, d.height_at(q.x, q.y), q.y),
							"rot": turn + k, "scale": size})


func _bush_fits(p: Vector2, size: float) -> bool:
	var i := d.index_at(p.x, p.y)
	if d.heights[i] < 1.8 or d.heights[i] > 85.0 or d.blocked[i] != 0 or d.road_dist[i] < 5.5 \
			or d.river_dist[i] < 4.0 or d.slope_at(p.x, p.y) > 0.6:
		return false
	if maxf(absf(p.x), absf(p.y)) < IslandData.CASTLE_HALF + 14.0 or _near_spawn(p):
		return false
	for b in d.buildings:
		var gap := Vector2(b.size.x, b.size.z).length() * 0.5 + IslandData.BUSH_RADIUS * size + 0.5
		if Vector2(b.pos.x, b.pos.z).distance_squared_to(p) < gap * gap:
			return false
	return true


## Nappes de hautes herbes. Tirées après tout le reste : le reste de l'île ne change pas.
func _grow_grass() -> void:
	var meadow := _noise(7, 130.0, 2)
	var gap: float = GRASS_PATCHES.gap
	var count := int(2.0 * HALF / gap)
	for iz in count:
		for ix in count:
			var p := Vector2(ix + rng.randf(), iz + rng.randf()) * gap - Vector2.ONE * HALF
			var roll := rng.randf()
			var turn := rng.randf() * TAU
			var chance: float = GRASS_PATCHES.meadow \
					if meadow.get_noise_2d(p.x, p.y) > float(GRASS_PATCHES.meadow_from) \
					else GRASS_PATCHES.anywhere
			if roll > chance:
				continue
			for k in 1 + int(roll / chance * GRASS_PATCHES.group):
				var q := p + Vector2.from_angle(turn + k * 2.2) * (2.2 * sqrt(k))
				var size := 0.85 + 0.35 * fposmod(turn * 2.9 + k * 0.37, 1.0)
				if _grass_fits(q, size):
					d.grass.append({"pos": Vector3(q.x, d.height_at(q.x, q.y), q.y),
							"rot": turn + k, "scale": size})


func _grass_fits(p: Vector2, size: float) -> bool:
	var i := d.index_at(p.x, p.y)
	var radius := IslandData.GRASS_RADIUS * size
	if d.heights[i] < 1.8 or d.heights[i] > 80.0 or d.blocked[i] != 0 \
			or d.inland[i] < 0.09 \
			or d.road_dist[i] < radius + 2.0 or d.river_dist[i] < 3.0 or d.slope_at(p.x, p.y) > 0.5:
		return false
	if maxf(absf(p.x), absf(p.y)) < IslandData.CASTLE_HALF + 14.0 or _near_spawn(p):
		return false
	for b in d.buildings:
		var gap := Vector2(b.size.x, b.size.z).length() * 0.5 + radius
		if Vector2(b.pos.x, b.pos.z).distance_squared_to(p) < gap * gap:
			return false
	return true


## Ni buisson ni hautes herbes sur les pavés d'un bourg (les routes sont déjà évitées).
func _clear_paved_plants() -> void:
	for plants: Array in [d.bushes, d.grass]:
		var radius := IslandData.BUSH_RADIUS if is_same(plants, d.bushes) else IslandData.GRASS_RADIUS
		plants.assign(plants.filter(func(plant: Dictionary) -> bool:
				var p := Vector2(plant.pos.x, plant.pos.z)
				return not d.villages.any(func(v: Dictionary) -> bool:
						return GroundStyle.paved(v, p, radius * float(plant.scale)))))


## Ni arbre ni buisson devant une porte de ville : on la voit de loin et on y entre droit. Sans tirage.
func _clear_gate_fronts() -> void:
	var gates := d.buildings.filter(func(b: Dictionary) -> bool: return b.kind == "gate_post" and b.has("span"))
	for plants: Array in [d.trees, d.bushes]:
		plants.assign(plants.filter(func(plant: Dictionary) -> bool:
				return not gates.any(func(b: Dictionary) -> bool:
						var at := (Vector2(plant.pos.x - b.pos.x, plant.pos.z - b.pos.z)).rotated(b.rot)
						return absf(at.x - (b.size.x + b.span) * 0.5) < b.span * 0.5 + float(GATE_FRONT.side) \
								and at.y > -float(GATE_FRONT.inside) and at.y < float(GATE_FRONT.outside))))


func _near_spawn(p: Vector2) -> bool:
	for s in d.spawns:
		if Vector2(s.x, s.z).distance_squared_to(p) < 36.0:
			return true
	return false


func _in_village(p: Vector2) -> bool:
	for v in d.villages:
		if p.distance_to(v.pos) < v.radius + (28.0 if v.tier == 1 else 5.0):
			return true
	return false
