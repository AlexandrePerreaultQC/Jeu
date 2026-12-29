extends RefCounted
## Ce que l'image d'une personne ne dit pas (src/creatures/folk.gd) : les lumières qu'elle porte, ses
## armes à elle et la longueur de ses bras. Un modèle = une entrée ; sans entrée, une personne sans
## lumière, qui tient les armes du jeu.

const Catalog := preload("res://src/creatures/creature_catalog.gd")
const Folk := preload("res://src/creatures/folk.gd")

## lights : vraies lumières, comme dans breed_looks.gd. piece : « torse », « bassin », « tete »,
## « bras_d », « bras_g », « arme » ou « ecu » ; at : place dans le repère de cette pièce (m) ;
## range : portée (m) ; flicker : une flamme, qui danse.
## weapons : arme de rules.gd -> sa pièce à elle ; les autres sont celles du jeu. « "" » à la place
## d'une pièce : rien en main, elle est sculptée avec le corps (le luth d'un musicien). « fists » : ce
## que tient sa main droite quand elle n'a pas d'arme ; left : ce que tient la gauche. Comment ces deux
## mains se tiennent : bearing.gd.
## arrow, bowstring : la flèche de son arc et la couleur de sa corde.
## packs : arme -> une pièce de plus à son buste quand elle la porte (body_parts.gd) : le carquois.
## shield : son bouclier, toujours porté, même quand elle n'en a pas selon le jeu : seule l'image
## change ; « "" » : elle n'en montre jamais.
## back : la profondeur de son dos, où pend ce bouclier quand il lui faut ses deux mains (m).
## arms : coude sous l'épaule et poignée sous le coude, pour qui n'a pas les bras d'un humain.
const LOOKS := {
	"pauvre_pecheur": {"left": "pauvre_pecheur_objet_g"},
	"pauvre_fagots": {"weapons": {"fists": "pauvre_fagots_objet"}},
	"pauvre_veteran": {"weapons": {"fists": "pauvre_veteran_objet"}, "left": "pauvre_veteran_objet_g"},
	"musicien_vielle": {"weapons": {"lute": "musicien_vielle_objet"}}, # la manivelle, qui tourne avec sa main
	"musicien_harpe": {"weapons": {"lute": ""}},
	"musicien_luth": {"weapons": {"lute": ""}},
	"habitue_bucheron": {"weapons": {"fists": "habitue_bucheron_objet"}},
	"habitue_tricheuse": {"weapons": {"fists": "habitue_tricheuse_objet"}, "left": "habitue_tricheuse_objet_g"},
	"habitue_pipe": {"weapons": {"fists": "habitue_pipe_objet"}, "left": "habitue_pipe_objet_g"},
	"artisan_pierre": {"weapons": {"fists": "artisan_pierre_objet"}, "left": "artisan_pierre_objet_g"},
	"artisan_souliers": {"weapons": {"fists": "artisan_souliers_objet"}, "left": "artisan_souliers_objet_g"},
	"bourgeois_notaire": {"weapons": {"fists": "bourgeois_notaire_objet"}, "left": "bourgeois_notaire_objet_g"},
	"bourgeois_armatrice": {"weapons": {"fists": "bourgeois_armatrice_objet"}, "left": "bourgeois_armatrice_objet_g"},
	"bourgeois_elegant": {"weapons": {"fists": "bourgeois_elegant_objet"}},
	"colporteur_oiseleur": {"weapons": {"fists": "colporteur_oiseleur_objet"}, "left": "colporteur_oiseleur_objet_g"},
	"colporteur_herboriste": {"weapons": {"fists": "colporteur_herboriste_objet"}, "left": "colporteur_herboriste_objet_g"},
	"marchand_epices": {"weapons": {"fists": "marchand_epices_objet"}},
	"marchand_fourrures": {"weapons": {"fists": "marchand_fourrures_objet"}},
	"marchand_soies": {"weapons": {"fists": "marchand_soies_objet"}, "left": "marchand_soies_objet_g"},
	"milicien_sergent": {"weapons": {"spear": "milicien_sergent_objet"}},
	"milicien_recrue": {"weapons": {"spear": "milicien_recrue_objet"}, "shield": "milicien_recrue_ecu", "back": 0.20, "packs": {"bow": "carquois"}},
	"soldat_sentinelle": {"weapons": {"sword": "soldat_sentinelle_objet"}, "shield": "soldat_sentinelle_ecu"},
	"soldat_arbaletrier": {"weapons": {"crossbow": "soldat_arbaletrier_objet"}, "shield": ""}, # son pavois est sculpté dans son dos
	"garde_braises": {"weapons": {"sword": "garde_braises_arme"}, "shield": "garde_braises_ecu", "lights": [
			{"piece": "tete", "at": Vector3(0.0, 1.95, -0.15), "color": Color(1.0, 0.55, 0.18), "energy": 1.3, "range": 3.2, "flicker": true}, # la cage de son casque
			{"piece": "torse", "at": Vector3(0.0, 1.18, -0.45), "color": Color(1.0, 0.48, 0.14), "energy": 0.8, "range": 2.2, "flicker": true}]}, # la grille de son plastron
	"garde_routier": {"weapons": {"spear": "garde_routier_arme"}, "lights": [ # la lanterne de sa lance
			{"piece": "arme", "at": Vector3(0.06, 0.0, -0.955), "color": Color(1.0, 0.66, 0.30), "energy": 1.3, "range": 4.0, "flicker": true}]},
	"seigneur_noir": {"weapons": {"lordblade": "seigneur_noir_arme"}, "lights": [ # les fenêtres de sa cuirasse
			{"piece": "torse", "at": Vector3(0.0, 1.16, -0.55), "color": Color(1.0, 0.78, 0.34), "energy": 1.15, "range": 3.2}]},
	"bandit_embusque": {"weapons": {"axe": "bandit_embusque_arme"}, "lights": [ # son pot de braises
			{"piece": "bassin", "at": Vector3(0.19, 0.95, -0.34), "color": Color(1.0, 0.50, 0.16), "energy": 1.1, "range": 2.6, "flicker": true}]},
	"bandit_gibet": {"weapons": {"axe": "bandit_gibet_arme"}, "lights": [ # son fer rouge
			{"piece": "bassin", "at": Vector3(0.25, 0.55, -0.32), "color": Color(1.0, 0.46, 0.14), "energy": 1.05, "range": 2.4}]},
	"chef_ronce": {"weapons": {"sword": "chef_ronce_arme"}, "shield": "chef_ronce_ecu", "lights": [ # ses roses de braise
			{"piece": "tete", "at": Vector3(0.0, 1.86, -0.34), "color": Color(1.0, 0.48, 0.20), "energy": 0.9, "range": 2.6},
			{"piece": "ecu", "at": Vector3(0.0, 0.0, -0.26), "color": Color(1.0, 0.46, 0.18), "energy": 0.7, "range": 2.0}]},
	"chef_suaire": {"weapons": {"sword": "chef_suaire_arme"}, "shield": "chef_suaire_ecu", "lights": [ # les cierges de ses épaules
			{"piece": "bras_d", "at": Vector3(0.10, 0.27, -0.20), "color": Color(1.0, 0.66, 0.28), "energy": 0.9, "range": 2.6, "flicker": true},
			{"piece": "bras_g", "at": Vector3(-0.10, 0.27, -0.20), "color": Color(1.0, 0.66, 0.28), "energy": 0.9, "range": 2.6, "flicker": true}]},
	"naufrageur_feux": {"weapons": {"dagger": "naufrageur_feux_arme"}, "lights": [ # les feux d'un navire : rouge à bâbord, vert à tribord, blanc derrière
			{"piece": "torse", "at": Vector3(-0.32, 1.60, -0.24), "color": Color(1.0, 0.16, 0.10), "energy": 1.1, "range": 2.4},
			{"piece": "torse", "at": Vector3(0.32, 1.60, -0.24), "color": Color(0.16, 1.0, 0.34), "energy": 1.1, "range": 2.4},
			{"piece": "bassin", "at": Vector3(0.0, 0.81, 0.42), "color": Color(1.0, 0.72, 0.42), "energy": 0.65, "range": 1.8}]},
	"naufrageur_cloche": {"weapons": {"dagger": "naufrageur_cloche_arme"}, "lights": [ # la méduse de sa bouteille
			{"piece": "torse", "at": Vector3(0.0, 1.13, -0.48), "color": Color(0.20, 0.95, 0.90), "energy": 1.05, "range": 2.4}]},
	"naufrageur_requins": {"weapons": {"dagger": "naufrageur_requins_arme"}, "lights": [ # sa conque
			{"piece": "bassin", "at": Vector3(0.31, 0.80, -0.38), "color": Color(1.0, 0.52, 0.18), "energy": 1.1, "range": 2.6, "flicker": true}]},
	"maitre_baudroie": {"weapons": {"cutlass": "maitre_baudroie_arme"}, "lights": [ # le leurre de sa capuche, l'aquarium de son ventre
			{"piece": "tete", "at": Vector3(0.0, 1.86, -0.52), "color": Color(0.30, 0.72, 1.0), "energy": 1.45, "range": 3.0},
			{"piece": "torse", "at": Vector3(0.0, 1.17, -0.52), "color": Color(0.25, 0.75, 1.0), "energy": 0.7, "range": 1.9}]},
	"maitre_baleinier": {"weapons": {"cutlass": "maitre_baleinier_arme"}, "lights": [ # le feu de Saint-Elme de ses côtes de baleine
			{"piece": "torse", "at": Vector3(0.0, 2.05, -0.28), "color": Color(0.52, 0.42, 1.0), "energy": 1.45, "range": 3.2, "flicker": true}]},
	"gobelin_houppe": {"weapons": {"dagger": "gobelin_houppe_arme"}, "arms": GOBLIN, "lights": [ # la râpe-lanterne de son épaule
			{"piece": "torse", "at": Vector3(-0.38, 1.70, -0.20), "color": Color(1.0, 0.64, 0.26), "energy": 1.15, "range": 2.8, "flicker": true}]},
	"gobelin_couteaux": {"weapons": {"dagger": "gobelin_couteaux_arme"}, "arms": GOBLIN, "lights": [
			{"piece": "torse", "at": Vector3(-0.38, 1.70, -0.20), "color": Color(1.0, 0.64, 0.26), "energy": 1.15, "range": 2.8, "flicker": true}]},
	"gobelin_champignons": {"weapons": {"dagger": "gobelin_champignons_arme"}, "arms": GOBLIN, "lights": [ # les lamelles de son chapeau, le jardin de son dos
			{"piece": "tete", "at": Vector3(0.0, 1.48, -0.56), "color": Color(0.30, 1.0, 0.86), "energy": 0.9, "range": 2.0},
			{"piece": "torse", "at": Vector3(0.0, 1.52, 0.52), "color": Color(0.30, 1.0, 0.86), "energy": 0.8, "range": 2.0}]},
	"gobelin_fourchettes": {"weapons": {"bow": "gobelin_fourchettes_arme", "dagger": "gobelin_houppe_arme"}, "arrow": "gobelin_fourchettes_arme_fleche", "bowstring": Color(0.47, 0.38, 0.27), "arms": GOBLIN, "lights": [ # la chandelle de son chapeau
			{"piece": "tete", "at": Vector3(0.024, 1.94, -0.22), "color": Color(1.0, 0.66, 0.28), "energy": 1.15, "range": 2.8, "flicker": true}]},
	"roi_casserole": {"weapons": {"mace": "roi_casserole_arme"}, "shield": "roi_casserole_ecu", "arms": GOBLIN, "lights": [ # sa couronne de bougies, sa bassinoire, les braises de son couvercle
			{"piece": "tete", "at": Vector3(0.0, 1.95, -0.36), "color": Color(1.0, 0.66, 0.28), "energy": 1.25, "range": 2.8, "flicker": true},
			{"piece": "arme", "at": Vector3(0.0, 0.0, -0.852), "color": Color(1.0, 0.50, 0.18), "energy": 0.7, "range": 2.0, "flicker": true},
			{"piece": "ecu", "at": Vector3(0.0, -0.12, -0.24), "color": Color(1.0, 0.42, 0.14), "energy": 0.7, "range": 1.9, "flicker": true}]},
	"vieille_amanite": {"weapons": {"mace": "vieille_amanite_arme"}, "shield": "vieille_amanite_ecu", "arms": GOBLIN, "lights": [ # les lamelles de son chapeau, la morille de son bâton, ses fioles
			{"piece": "tete", "at": Vector3(0.0, 1.46, -0.60), "color": Color(0.30, 1.0, 0.86), "energy": 1.0, "range": 2.2},
			{"piece": "arme", "at": Vector3(0.0, 0.0, -0.854), "color": Color(0.30, 1.0, 0.86), "energy": 0.9, "range": 2.2},
			{"piece": "bassin", "at": Vector3(0.0, 0.78, -0.48), "color": Color(0.30, 1.0, 0.86), "energy": 0.6, "range": 1.6}]},
}
## Les bras des gobelins, plus longs que ceux des humains.
const GOBLIN := {"elbow": Vector3(0.0, -0.28, 0.0), "hand": Vector3(0.0, -0.33, -0.02)}


static func of(model: String) -> Dictionary:
	return LOOKS.get(model, {})


## Les armes de rules.gd avec lesquelles on peut voir cette apparence, la sienne d'abord : tout ce qui a une
## image à préparer, à essayer ou à photographier. Une bête : ses crocs ou ses griffes.
static func arms(kind: String, breed: int) -> Array[String]:
	var stats: Dictionary = Catalog.KINDS[kind]
	var line := Folk.entry(kind, breed)
	var own := of(line.get("model", ""))
	var out: Array[String] = [line.get("weapon", stats.get("archer", stats.get("weapon", "fists")))]
	for weapon: String in own.get("weapons", {}).keys() + own.get("packs", {}).keys():
		if not weapon in out:
			out.append(weapon)
	return out
