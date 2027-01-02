extends RefCounted
## Réglages de l'eau (water_view.gd, shaders/sea, river, wake). Affichage seul : le niveau
## de la mer, les rivières et la nage sont ceux de la simulation. Chaque clé est le nom d'un
## uniform : en ajouter une ici suffit à régler le shader. Longueurs en mètres.

## Communs à la mer et aux rivières.
const COMMON := {
	"foam_color": Color(0.93, 0.97, 0.97),
	"foam_cell": 0.85,       # taille des éclats d'écume (mer et rivières ont la leur)
	"foam_night": Color(0.72, 0.70, 0.64), # la nuit : gris tiède, pour ne pas virer au bleu vif
	"rain_ripple": 0.55,     # force des rides de pluie
	"detail_near": 45.0,     # au-delà, les vagues s'aplanissent peu à peu…
	"detail_far": 270.0,     # … et disparaissent
	"glint_sharp": 420.0,    # reflet de l'astre : plus grand = plus serré
	"glint_power": 0.9,
	"glint_path": 0.8,       # colonne de reflets vers l'astre, jusqu'à l'horizon
	"reflect_min": 0.04,     # part du ciel reflétée vue de dessus
	"reflect_max": 0.42,     # et au ras de l'eau
	"ripple_cell": 1.1,      # rides de pluie : une par case
	"ripple_range": 45.0,
}

const SEA := {
	"shallow": Color(0.34, 0.70, 0.65),
	"middle": Color(0.09, 0.44, 0.54),
	"deep": Color(0.04, 0.20, 0.34),
	"middle_depth": 2.8,     # profondeur de la couleur du milieu
	"deep_depth": 11.0,
	"wave_size": 2.6,
	"wave_slope": 0.26,      # vagues dessinées par la lumière : la surface ne bouge pas
	"wave_tone": 0.32,       # crêtes plus claires, creux plus sombres
	"wave_speed": 1.0,
	"foam_edge": 0.26,       # profondeur sous laquelle le bord est blanc
	"surf_depth": 1.1,       # les rouleaux naissent à cette profondeur…
	"surf_gap": 0.85,        # … à cet écart de profondeur les uns des autres
	"surf_speed": 0.20,
	"foam_cell": 0.55,
	"far_tilt": 0.12,        # pente gardée par les vagues au loin
	"patch_tone": 0.07,      # grandes plaques de houle
	"foam_jitter": 0.2,      # bord d'écume déchiqueté…
	"foam_breathe": 0.07,    # … et qui respire
	"roll_width": 0.34,      # épaisseur d'un rouleau
	"roll_strength": 0.85,
	"alpha_near": 0.55,      # opacité au bord…
	"alpha_deep": 0.97,      # … et au large
	"alpha_depth": 10.0,
	"foam_alpha": 0.92,
	# Finesse du tampon de profondeur (distance² / ce nombre = mètres) : plus petit = la mer
	# s'efface plus au large du rivage vu de loin.
	"depth_step": 840000.0,
}

const SEA_CELL := 64.0       ## côté d'une case de la mer autour de l'île (water_view.gd, sea_mesh)…
const SEA_GROWTH := 1.6      ## … et de combien chacune dépasse la précédente au large

const RIVER := {
	"shallow": Color(0.33, 0.52, 0.47),
	"deep": Color(0.08, 0.29, 0.36),
	"full_depth": 0.95,
	"wave_size": 1.3,
	"wave_slope": 0.26,
	"wave_tone": 0.30,
	"flow_speed": 1.7,       # mètres par seconde
	"foam_edge": 0.05,
	"streaks": 0.36,         # part de l'eau que couvrent les filets d'écume
	"streak_tone": 0.34,
	"rapids": 0.35,          # part d'éclats d'écume dans les fortes pentes (0 : filets seuls)
	"mouth_shallow": Color(0.44, 0.64, 0.55), # la mer sur le sable, vue par transparence…
	"mouth_deep": Color(0.20, 0.49, 0.51),    # … et à cette profondeur
	"mouth_depth": 1.8,
	"mouth_height": Vector2(0.05, 0.9),       # hauteurs entre lesquelles la rivière en prend la couleur
	"foam_cell": 0.45,
	"far_tilt": 0.15,
	"foam_jitter": 0.22,
	"foam_opacity": 0.75,
	"lane_size": Vector2(0.42, 4.2), # un filet : largeur, longueur
	"steep_streaks": 0.25,   # filets ajoutés en eau vive
	"rain_ripple": 0.6,
	"mouth_fade": 0.4,       # profondeur de mer à partir de laquelle la rivière peut s'y fondre
	"source_length": 45.0,   # à la source, le filet s'élargit sur cette distance…
	"source_half": 0.5,      # … depuis cette demi-largeur…
	"wide_half": 9.0,        # … jusqu'à celle-ci (plus large que le lit : sans effet ensuite)
}

## Écume autour des piles de pont.
const WAKE := {
	"foam_color": Color(0.93, 0.97, 0.97),
	"foam_cell": 0.35,
	"flow_speed": 1.7,
	"foam_night": Color(0.72, 0.70, 0.64),
	"rim_width": 0.14,       # contour autour de la pile…
	"rim_ragged": 0.26,      # … et sa part irrégulière
	"trail_start": 0.1,      # écart des deux traînes au bout de la pile…
	"trail_spread": 0.24,    # … puis par mètre vers l'aval
	"trail_width": 0.22,
	"churn_level": 0.62,     # remous entre les traînes : plus grand = plus rare
	"churn_fade": 0.12,
	"opacity": 0.85,
	"fade_start": 2.0,       # en mètres derrière la pile ; fin : WAKE_DOWN
}

const PIER_AT := 0.55        ## place des piles, en part de la demi-longueur du pont
const PIER_HALF := 0.3       ## demi-épaisseur d'une pile
const WAKE_SIDE := 1.5       ## l'écume déborde d'autant sur les côtés…
const WAKE_UP := 0.9         ## … en amont…
const WAKE_DOWN := 4.5       ## … et traîne d'autant en aval
const WAKE_CELL := 0.4       ## la nappe est découpée en cases de cette taille
const WAKE_MIN_DEPTH := 0.02 ## pas d'écume sur moins d'eau que ça
const WAKE_TOLERANCE := 0.04 ## case retirée si elle s'écarte autant de la surface
const WAKE_UNDER_DECK := 0.25 ## ni si près du tablier
const RIVER_MARGIN := 2.4    ## le ruban s'enfonce d'autant dans les berges
