extends RefCounted
## Salles à thème d'un repaire creusé, selon le boss qui l'habite cette partie (les trolls).
## Que des données ; lair_room.gd les pose, ambience.gd assombrit. Un boss sans entrée garde
## la salle ordinaire (braseros et torches). Dans une salle à thème, ils sont remplacés par
## « lights » : moins de lumières qu'avant, rien n'est ajouté au coût.
##
## ambient, color, haze : la lumière d'ambiance et l'air de la salle (plus sombres qu'ailleurs).
## Les places sont en mètres depuis le milieu de la salle : [vers l'entrée, hauteur, en travers].
## lights : [place, couleur, force, portée, vacille]. water, planks, candles (grappes de
## bougies), window (vitrail au fond : distance du milieu) : le décor.

const ROOMS := {
	"troll_epaves": {
		"ambient": 0.09, "color": Color(0.36, 0.52, 0.70), "haze": Color(0.012, 0.045, 0.06),
		"moon": [Color(0.45, 0.75, 0.95), 7.0],
		"lights": [ # deux lanternes échouées, deux lueurs d'eau
				[[-8.0, 1.4, 10.0], Color(1.0, 0.66, 0.34), 2.6, 12.0, true],
				[[9.0, 1.4, -11.0], Color(1.0, 0.66, 0.34), 2.0, 10.0, true],
				[[-13.0, 0.7, -8.0], Color(0.05, 0.75, 0.62), 2.6, 14.0, false],
				[[5.0, 2.0, 14.0], Color(0.12, 0.38, 0.95), 2.2, 13.0, false]],
		"water": {"radius": 19.5, "color": Color(0.015, 0.070, 0.090, 0.55)},
		"planks": 26,
	},
	"troll_clochers": {
		"ambient": 0.07, "color": Color(0.50, 0.42, 0.66), "haze": Color(0.04, 0.02, 0.032),
		"moon": [Color(0.62, 0.55, 1.0), 6.0],
		"lights": [ # deux grappes de bougies, le rouge et le bleu du vitrail
				[[-6.0, 0.9, 13.0], Color(1.0, 0.62, 0.28), 2.6, 11.0, true],
				[[4.0, 0.9, -14.0], Color(1.0, 0.62, 0.28), 2.4, 11.0, true],
				[[-15.0, 3.6, 3.5], Color(0.95, 0.18, 0.12), 2.6, 13.0, false],
				[[-15.0, 3.6, -3.5], Color(0.20, 0.35, 1.0), 2.8, 13.0, false]],
		"candles": [[-6.0, 13.0], [4.0, -14.0], [-14.0, 8.5], [-14.0, -8.5], [9.0, 13.0]],
		"window": 17.7,
	},
}
## Le rai tombé de la voûte sur le milieu de la salle : hauteur et ouverture du faisceau.
const MOON := {"height": 12.0, "range": 18.0, "angle": 34.0}
const SEEN := 70.0        ## m : plus loin, les lumières de la salle s'éteignent
const FLICKER := 0.18     ## part de la force qui vacille
