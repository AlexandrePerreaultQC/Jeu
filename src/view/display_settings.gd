extends RefCounted
## Qualité d'affichage, choisie sur l'écran de départ (ou « -- --affichage=leger »).
## Un profil = une entrée. « normal » est l'aspect du jeu ; les autres allègent le
## dessin pour un PC modeste, sans rien changer aux règles ni à ce qui cache un joueur.
## Ils peuvent donc baisser les ombres et « scale », jamais les distances du décor
## (« tree_ », « bush_ », « grass_ ») sous celles de « normal » : l'arbre lointain n'a
## pas de tronc, le buisson lointain est plus petit et l'herbe lointaine plus claire,
## on verrait au travers un joueur que les autres ne voient pas (view_test le refuse).

const LocalFile := preload("res://src/game/local_file.gd")

const PATH := "user://display.json"
const MAX_BYTES := 1024
const DEFAULT := "normal"
## Le joueur peut-il couper les ombres ? Non : sans elles, un adversaire à l'ombre d'un mur
## ressort nettement plus (docs/beaute.md). À false, le bouton « Ombres » est caché,
## « --ombres=non » et le choix enregistré sont ignorés.
const ALLOW_NO_SHADOWS := false
## Choix des ombres, à part du profil : « auto » suit la clé « shadows » du profil.
const AUTO := "auto"
const ON := "oui"
const OFF := "non"

## « shadows » : ombres du soleil par défaut, vrai dans tous les profils (voir
## ALLOW_NO_SHADOWS). Sans elles, ce rendu éclaire autrement : sky_settings.gd compense
## (« flat_* »). « msaa » : lissage des bords (Viewport.MSAA_*, « normal » suit
## project.godot). « shadow_splits » : 1 (une seule carte d'ombre) ou 2 ; « shadow_range » :
## portée des ombres ; « shadow_atlas » : côté en points de leur image (puissance de 2,
## 4096 est la valeur de Godot). Distances en mètres ; « scale » : part de la
## résolution à laquelle la 3D est calculée ; « facade_range » : au-delà, façades et toits unis ;
## « tree_near » : feuillage détaillé des arbres jusque-là au moins (0 : jamais ; même silhouette) ;
## « model_detail » : maisons, remparts et objets gardent leurs tuiles et leurs pierres tant de fois plus loin (prop_model.gd) ;
## « model_range » : chacun reste dessiné à part jusque-là au moins ; au-delà, ceux d'un même carré ne font qu'une maille grossière (prop_field.gd) ;
## « interior_range » : au-delà, ni lames de plancher, ni charpente, ni meubles ; « dressing_range » :
## au-delà, ni terre battue, ni dalles, ni bannières au sol des bourgs et de la cour.
## « fill_light » : lumière d'appoint sans ombre (sky_settings.gd).
## « surface_detail » : pierres, planches et tuiles des murs, taches et bords irréguliers
## du sol, petits détails en plus, arbres et touffes au vent ;
## « screen_effects » : ombre au pied des objets, rayons du soleil, éclat des clartés (screen_effects.gd) ;
## « water_detail » : facettes animées, rides de pluie et écume des piles (water_view.gd).
## Lumières du soir (lights_view.gd, ambience.gd) : « light_range » : portée des vitres, halos et
## torches ; « house_lamps », « hall_lamps », « outdoor_lights » : vraies lumières au plus (âtres,
## estrade de taverne, torches et braseros), aucune en léger ; « outdoor_light_range » : portée
## à laquelle une torche reçoit une vraie lumière ; « site_lamps » : lanternes d'un village côtier qui
## éclairent vraiment, au plus (site_view.gd) ; « carried_lights » : les lanternes et les runes
## des bêtes et des boss éclairent autour d'eux (breed_looks.gd, body_lights.gd). Sans cela, elles
## brillent sans éclairer.
## Vie ambiante (wildlife_view.gd) : « bird_range » : portée des oiseaux ; « bird_share » : part
## de chaque groupe qui est dessinée ; « *_max », « butterflies », « fireflies » : nombres au plus.
## « puff_share » : part des bouffées de brume du dragon ; moins nombreuses, elles sont plus
## opaques (mist_puffs.gd).
## « people_pictures » : part de leur côté que gardent les images peintes des personnes (decor.gd) ;
## à la moitié, elles prennent quatre fois moins de mémoire graphique ; « place_pictures » : de même
## pour les matières des villages côtiers et des objets du décor (site_model.gd), 49 et 60 Mo entières.
const PRESETS := {
	"normal": {"name": "normal", "shadows": true, "msaa": Viewport.MSAA_4X, "shadow_splits": 2, "shadow_range": 220.0, "shadow_atlas": 4096, "scale": 1.0,
			"facade_range": 300.0, "model_detail": 16.0, "model_range": 220.0, "fill_light": true, "water_detail": true, "surface_detail": true, "screen_effects": true, "interior_range": 120.0, "dressing_range": 300.0,
			"tree_near": 74.0, "bush_range": 420.0, "grass_range": 260.0,
			"light_range": 450.0, "house_lamps": 4, "hall_lamps": 1,
			"outdoor_lights": 3, "outdoor_light_range": 45.0, "site_lamps": 8, "carried_lights": true,
			"bird_range": 150.0, "bird_share": 1.0, "bird_max": 64, "smoke_range": 240.0,
			"smoke_max": 14, "butterflies": 48, "fireflies": 120, "fish": 40, "puff_share": 1.0, "people_pictures": 1.0, "place_pictures": 1.0,
			"yard_animals": true, "laundry": true},
	"leger": {"name": "léger (PC modeste)", "shadows": true, "msaa": Viewport.MSAA_4X, "shadow_splits": 1, "shadow_range": 70.0, "shadow_atlas": 4096, "scale": 0.75,
			"facade_range": 70.0, "model_detail": 1.0, "model_range": 75.0, "fill_light": false, "water_detail": false, "surface_detail": false, "screen_effects": false, "interior_range": 60.0, "dressing_range": 90.0,
			"tree_near": 14.0, "bush_range": 420.0, "grass_range": 260.0,
			"light_range": 220.0, "house_lamps": 0, "hall_lamps": 0,
			"outdoor_lights": 0, "outdoor_light_range": 0.0, "site_lamps": 0, "carried_lights": false,
			"bird_range": 100.0, "bird_share": 0.5, "bird_max": 24, "smoke_range": 120.0,
			"smoke_max": 6, "butterflies": 0, "fireflies": 0, "fish": 0, "puff_share": 0.5, "people_pictures": 0.5, "place_pictures": 0.5,
			"yard_animals": true, "laundry": true},
	# Proche des premiers graphiques : ni lissage, 3D à 60 % de la fenêtre, ombres courtes
	# sur une petite image (elle divise par deux leur coût).
	# Les oiseaux restent ceux de « leger » : leur envol signale qui approche.
	"minimal": {"name": "minimal (PC très faible)", "shadows": true, "msaa": Viewport.MSAA_DISABLED,
			"shadow_splits": 1, "shadow_range": 70.0, "shadow_atlas": 1024, "scale": 0.6,
			"facade_range": 40.0, "model_detail": 1.0, "model_range": 75.0, "fill_light": false, "water_detail": false, "surface_detail": false, "screen_effects": false, "interior_range": 60.0, "dressing_range": 60.0,
			"tree_near": 14.0, "bush_range": 420.0, "grass_range": 260.0,
			"light_range": 220.0, "house_lamps": 0, "hall_lamps": 0,
			"outdoor_lights": 0, "outdoor_light_range": 0.0, "site_lamps": 0, "carried_lights": false,
			"bird_range": 100.0, "bird_share": 0.5, "bird_max": 24, "smoke_range": 120.0,
			"smoke_max": 6, "butterflies": 0, "fireflies": 0, "fish": 0, "puff_share": 0.35, "people_pictures": 0.5, "place_pictures": 0.5,
			"yard_animals": false, "laundry": false},
}

## Suit ALLOW_NO_SHADOWS ; seuls les tests le changent, pour vérifier les deux cas.
## Netteté automatique (sharpness.gd). « slow_ms » : au-delà, la carte graphique ne tient plus
## 60 images par seconde ; « easy_ms » : en deçà, un cran plus net tiendrait encore ;
## les deux valent pour « pace » images par seconde et s'allongent si le joueur en a choisi moins.
## « floor » : part du préréglage jamais dépassée vers le bas ; « least » : idem pour l'image finale.
const SHARPNESS := {"slow_ms": 14.5, "easy_ms": 12.0, "pace": 60, "step": 0.1, "floor": 0.6, "least": 0.5}

static var no_shadows_allowed := ALLOW_NO_SHADOWS


static func clean(key: Variant) -> String:
	return key if typeof(key) == TYPE_STRING and PRESETS.has(key) else DEFAULT


## Le profil qui suit, dans l'ordre de PRESETS.
static func next(key: String) -> String:
	var keys := PRESETS.keys()
	return keys[(keys.find(clean(key)) + 1) % keys.size()]


static func clean_shadows(value: Variant) -> String:
	var allowed := [ON, OFF] if no_shadows_allowed else [ON]
	return value if typeof(value) == TYPE_STRING and value in allowed else AUTO


## Ombres à l'écran avec ce profil et ce choix.
static func has_shadows(key: String, shadows := AUTO) -> bool:
	if not no_shadows_allowed:
		return true
	var choice := clean_shadows(shadows)
	return PRESETS[clean(key)].shadows if choice == AUTO else choice == ON


## Le bouton « Ombres » : l'inverse de ce qu'on voit, et de nouveau « auto » si cela
## revient à l'habitude du profil.
static func toggle_shadows(key: String, shadows: String) -> String:
	var wanted := not has_shadows(key, shadows)
	if wanted == bool(PRESETS[clean(key)].shadows):
		return AUTO
	return ON if wanted else OFF


## Le profil tel qu'on le dessine, choix des ombres compris (island_view.display).
static func resolve(key: String, shadows := AUTO) -> Dictionary:
	var out: Dictionary = PRESETS[clean(key)].duplicate()
	out.shadows = has_shadows(key, shadows)
	return out


# --- Images par seconde -------------------------------------------------------

## Cadence d'affichage au plus (0 : illimitée), dans l'ordre du bouton. La simulation garde
## son pas ; l'affichage interpole (smooth.gd, player.gd).
const FRAME_CAPS: Array[int] = [30, 60, 120, 144, UNLIMITED]
const UNLIMITED := 0
const DEFAULT_CAP := UNLIMITED ## avec la synchro : le rythme de l'écran
const WAITING_FPS := 30        ## pendant qu'une île se prépare, devant un écran presque fixe


static func clean_cap(value: Variant) -> int:
	var number := typeof(value) == TYPE_INT or typeof(value) == TYPE_FLOAT
	return int(value) if number and value == floorf(value) and int(value) in FRAME_CAPS \
			else DEFAULT_CAP


static func next_cap(cap: int) -> int:
	return FRAME_CAPS[(FRAME_CAPS.find(clean_cap(cap)) + 1) % FRAME_CAPS.size()]


static func load_cap(path := PATH) -> int:
	return clean_cap(LocalFile.read(path, MAX_BYTES).get("fps"))


static func load_vsync(path := PATH) -> bool:
	var value: Variant = LocalFile.read(path, MAX_BYTES).get("vsync")
	return value if typeof(value) == TYPE_BOOL else true


static func save_frames(cap: int, vsync: bool, path := PATH) -> void:
	var data := LocalFile.read(path, MAX_BYTES)
	data.merge({"fps": clean_cap(cap), "vsync": vsync}, true)
	LocalFile.write(path, data)


static func apply_frames(cap: int, vsync: bool) -> void:
	Engine.max_fps = clean_cap(cap)
	DisplayServer.window_set_vsync_mode(
			DisplayServer.VSYNC_ENABLED if vsync else DisplayServer.VSYNC_DISABLED)


static func load_choice(path := PATH) -> String:
	return clean(LocalFile.read(path, MAX_BYTES).get("quality"))


static func load_shadows(path := PATH) -> String:
	return clean_shadows(LocalFile.read(path, MAX_BYTES).get("shadows"))


static func save_choice(key: String, path := PATH, shadows := AUTO) -> void:
	var data := LocalFile.read(path, MAX_BYTES) # les images par seconde restent
	data.merge({"quality": clean(key), "shadows": clean_shadows(shadows)}, true)
	LocalFile.write(path, data)
