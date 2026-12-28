extends RefCounted
## Le Dragon de brume : tout ce qui se règle sur sa montagne, son énigme et son vol.
## Lui-même : creature_catalog.gd ; ses attaques : creatures/boss_catalog.gd.

## Les dragons qui peuvent dormir sous la montagne : un seul par île (boss_versions.gd).
const KINDS: Array[String] = ["mist_dragon", "aurora_dragon", "hill_dragon"]

# --- La montagne (dragon_plan.gd) ---
const PLATEAU := 24.0        ## rayon (m) du plateau du sommet, où se livre le combat
const SUMMIT_RISE := 6.0     ## le sommet dépasse le plus haut relief de l'île d'autant
const CLIFF := 2.2           ## pente des falaises (tangente) : on ne les gravit pas
const MOAT := 24.0           ## la falaise descend au moins d'autant autour du plateau
const BLEND := 30.0          ## largeur du raccord au terrain au pied
const RUGGED := 5.0          ## irrégularité des falaises (m)
const RAMP_SLOPE := 0.72     ## pente du sentier (environ 36 degrés)
const RAMP_HALF := 7.0       ## demi-largeur de la corniche
const LANDING_EVERY := 58.0  ## un replat tous les tant de mètres de sentier
const LANDING_LENGTH := 10.0
const RAMP_MIN := 55.0       ## longueur de sentier voulue, au moins et au plus
const RAMP_MAX := 230.0
const DIRECTIONS := 16       ## départs essayés pour la corniche, dans chaque sens
const ROCKS := 6             ## rochers pour se couvrir sur le plateau, à cette distance du milieu
const ROCK_RING := 15.0
const ROCK_SIZE := Vector3(2.8, 3.0, 2.8)

# --- La montée glissante ---
const SLIDE_SPEED := 8.0     ## m/s vers le bas ; debout, on ne remonte jamais (dragon_plan.no_climb)
const SLIDE_HEIGHT := 1.6    ## au-dessus du sol : en l'air, on ne glisse pas
## Plaques de verglas : [part de la montée, écart au milieu du sentier (m), rayon]. Debout, on
## est emporté ; accroupi, on tient. Les petites se contournent ; les deux grandes barrent tout
## le sentier : il faut s'accroupir.
const ICE := [[0.13, 3.2, 3.6], [0.27, -3.0, 3.8], [0.45, 0.0, 7.5], [0.60, -3.2, 3.6],
		[0.83, 0.0, 7.5]]

# --- L'énigme des trois échos ---
## Les trois gardiens de pierre : la fresque les montre dans l'ordre à frapper.
const ECHOES := ["renard", "corbeau", "loup"]
const STATUE_BACK := 10.0    ## du pied du sentier au milieu de la placette (m)
const STATUE_DEEP := 6.0     ## les statues sont plus loin d'autant, face à la porte
const STATUE_SIDE := 6.5     ## écart entre deux statues
const STELE := [3.0, 9.5]    ## la stèle gravée : [au-delà du pied, écart au milieu du sentier]
const STATUE_RADIUS := 1.1   ## on frappe à cette distance du bord
const WAKE_KIND := "goblin"  ## ce qu'une erreur réveille
const WAKE_COUNT := 3
const WAKE_GROUP := 9500     ## numéro de leur bande (population.gd)
const WAKE_PAUSE := 25.0     ## s avant qu'une autre erreur en réveille d'autres
const WAKE_MAX := 3         ## réveils par partie, au plus ; aucun tant que les précédents vivent
const STRIKE_PAUSE := 0.4    ## s entre deux coups comptés sur la pierre ou l'œuf
const FRESCO_SIGHT := 90.0   ## la fresque n'est envoyée qu'à cette distance (m)

# --- L'œuf, l'arrivée et le vol (game/dragon_quest.gd) ---
## Au sol, il ne quitte jamais le plateau : ni marche, ni élan, ni bond ne le mènent au-delà
## de ce rayon (m) du milieu (tombé sur la corniche, il n'en remonterait pas).
const HOLD_RADIUS := PLATEAU - 1.5
const EGG_HITS := 3
const EGG_RADIUS := 1.4
const GROUP := 9600          ## numéro de bande du dragon (population.gd)
const GATE_HEAR := 260.0     ## la porte qui s'ouvre s'entend à cette distance (m)
const ECHO_HEAR := 70.0      ## un écho, juste ou faux
const ROAR_HEAR := 900.0     ## ses rugissements pendant le combat : presque toute l'île
const ROAR_EVERY := 9.0
## Son arrivée : il descend du ciel en tournant, de ARRIVE_FAR mètres et ARRIVE_HEIGHT de haut.
const ARRIVE_SECONDS := 10.0
const ARRIVE_HEIGHT := 80.0
const ARRIVE_FAR := 140.0
const ARRIVE_TURNS := 0.75
## Il reprend son vol sous ces parts de vie, tourne au-dessus du plateau en faisant pleuvoir
## le givre, puis se repose : c'est le moment de frapper.
const TAKEOFF_AT := [0.66, 0.33]
const FLIGHT_SECONDS := 11.0
const FLIGHT_HEIGHT := 14.0
const FLIGHT_CIRCLE := 19.0
const FLIGHT_RISE := 2.0     ## s pour monter et pour redescendre
const FLIGHT_SPIN := 0.9     ## rad/s
const RAIN := "dragon_rain"  ## attaque lancée du ciel (boss_catalog.gd), toutes les RAIN_EVERY s
const RAIN_EVERY := 2.6
const LANDING := "dragon_slam" ## attaque en se posant
const ICE_SLACK := 1.5       ## m de montée sur le verglas pardonnés à un joueur (délais du réseau)
