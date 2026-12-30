extends RefCounted
## Les leçons de l'entraînement : des données seulement. Ajouter, retirer ou déplacer une
## leçon, c'est modifier une entrée. Mode d'emploi : docs/entrainement.md.
##
## Une leçon : key, title, text (deux lignes au plus), keys (les touches à montrer, en {action} de controls.gd),
## goals (liste de [condition, combien, libellé] ; les conditions sont dans course.gd),
## mark (ce que désigne le repère), puis la mise en place, toute facultative :
##   gear      ce que porte le joueur (remplace GEAR) ;
##   needs     ce qu'il faut garder pour finir, [sorte, objet, quantité] : perdu, jeté ou
##             consommé, la leçon se remet en place ;
##   wanted_ok true : être recherché fait partie de la leçon (sinon elle recommence) ;
##   caught    le mot affiché quand elle recommence parce qu'on est recherché ;
##   point     endroit à rejoindre ;
##   dummy     l'adversaire d'exercice {at, behaviour: "still" ou "spar", weapon, shield} ;
##   horse     {kind, at} ;                   merchant  {at, deals} ;
##   villager  {kind, at, watch, pace, strength} : watch « away » tourne le dos au joueur ;
##   loot      {at, item} : un objet qui appartient au village ;
##   chest     contenu du coffre d'exercice ; cover  true : montrer un buisson.
##
## Les parcours (COURSES) disent quelles leçons on joue, dans quel ordre. Une carte (CARDS)
## est une leçon sans but : on la passe avec la touche « suivante ».
## Les positions « at » sont des Vector2(droite, devant) en mètres depuis le milieu du
## terrain, « devant » allant vers le village.

## Le joueur au début d'une leçon qui ne dit rien d'autre.
const GEAR := {"weapons": ["sword", ""], "shield": 1, "armor": 0, "arrows": 0,
		"supplies": {}, "hp": 100.0}
## Où l'on se tient au départ, et où l'on revient après une chute.
const STATION := Vector2(0, -10)
const HOLD := 2.0          ## secondes d'affichage de la réussite avant la leçon suivante
const FAR := 45.0          ## plus loin du terrain que cela, on est ramené au départ
const RELOAD := 20         ## flèches rendues tant que la leçon en donne
const OPEN_GAP := 2.0      ## l'objet à voler se pose à cette distance au moins des cachettes
const HOLD_STILL := 5.0    ## un personnage d'exercice reste en place (s, renouvelé à chaque tic)

## Le corps de l'adversaire d'exercice (fighter_view.gd, setup) : l'homme de paille, un modèle d'une seule pièce de
## assets/decor/corps, et la couleur de sa silhouette quand il est très loin.
const DUMMY_BODY := {"model": "mannequin", "tunic": Color(0.62, 0.50, 0.32)}

## Réglages de certaines conditions.
const REACHED := 2.5       ## « reach » : distance du repère (m)
const GALLOP_SPEED := 7.0  ## « gallop » : vitesse en selle (m/s)
const ESCAPE_GAP := 30.0   ## « escape » : distance du garde (m)
const SPAR_EVERY := 2.4    ## l'adversaire frappe toutes les … secondes
const SPAR_FIRST := 2.0    ## et pas avant … secondes au début de la leçon
const SPAR_NOTICE := 14.0  ## il n'avance que si l'on est à moins de … m
const SPAR_STRENGTH := 0.5 ## part de ses dégâts
const SPAR_CLOSE := 0.6    ## il avance jusqu'à sa portée moins … m
const SPAR_PACE := 0.7     ## à cette part de la marche

const LESSONS: Array[Dictionary] = [
	{"key": "move", "title": "Bouger et courir",
			"text": "Courez jusqu'au repère. Courir use l'endurance (barre jaune),\nqui revient dès qu'on souffle.",
			"keys": "{walk}  —  {run} : courir",
			"point": Vector2(0, 11), "mark": "point",
			"goals": [["run", 2.0, "Course (s)"], ["reach", 1, "Repère rejoint"]]},
	{"key": "attack", "title": "Attaquer",
			"text": "Approchez du mannequin et frappez-le trois fois.\nChaque coup coûte de l'endurance.",
			"keys": "{attack}",
			"dummy": {"at": Vector2(0, -2), "behaviour": "still"}, "mark": "dummy",
			"goals": [["hit", 3, "Coups portés"]]},
	{"key": "guard", "title": "Bloquer et parer",
			"text": "Tenez la garde face aux coups. Pour parer, baissez-la, puis levez-la juste\navant l'impact, un quart de seconde après le début du coup : il vacille.",
			"keys": "{block+} (maintenu)",
			"dummy": {"at": Vector2(0, -4), "behaviour": "spar", "weapon": "axe"}, "mark": "dummy",
			"goals": [["block", 2, "Coups bloqués"], ["parry", 1, "Parade"]]},
	{"key": "roll", "title": "Rouler",
			"text": "La roulade esquive : on est intouchable à son début.\nElle part dans la direction où l'on marche.",
			"keys": "{roll+}",
			"dummy": {"at": Vector2(0, -3), "behaviour": "spar", "weapon": "axe"}, "mark": "dummy",
			"goals": [["roll", 2, "Roulades"]]},
	{"key": "power", "title": "Utiliser un pouvoir",
			"text": "Sur l'île, des autels de brume donnent un pouvoir : priez-y sans bouger.\nVoici la boule de feu : lancez-en deux sur le mannequin.",
			"keys": "{power}",
			"gear": {"power": "fire"},
			"dummy": {"at": Vector2(0, 6), "behaviour": "still"}, "mark": "dummy",
			"goals": [["cast", 2, "Boules de feu"]]},
	{"key": "bow", "title": "Tirer à l'arc",
			"text": "Maintenez l'attaque pour bander, relâchez pour tirer.\nViser resserre la vue. Touchez la cible deux fois.",
			"keys": "{attack} maintenu  —  {block+} : viser",
			"gear": {"weapons": ["bow", ""], "arrows": 20}, "needs": [["weapon", "bow", 1]],
			"dummy": {"at": Vector2(0, 6), "behaviour": "still"}, "mark": "dummy",
			"goals": [["shot", 2, "Flèches au but"]]},
	{"key": "swap", "title": "Changer d'arme",
			"text": "Vous avez deux ensembles : épée et bouclier, ou arc.\nPassez de l'un à l'autre.",
			"keys": "{swap+}  —  {slot1} et {slot2}",
			"gear": {"weapons": ["sword", "bow"]},
			"needs": [["weapon", "sword", 1], ["weapon", "bow", 1]],
			"goals": [["swap", 2, "Changements"]]},
	{"key": "heal", "title": "Se soigner",
			"text": "Vous êtes blessé. Utilisez un bandage sans courir\nni être touché.",
			"keys": "{heal} (au mieux)  —  {use_bandage} : bandage",
			"gear": {"hp": 40.0, "supplies": {"bandage": 2}}, "needs": [["bandage", "", 1]],
			"goals": [["heal", 1, "Soin terminé"]]},
	{"key": "chest", "title": "Ouvrir un coffre",
			"text": "Entrez dans la maison au repère et ouvrez le coffre.\nChez les habitants, ce serait un vol.",
			"keys": "{interact}",
			"chest": [["arrows", "", 10], ["bandage", "", 1]], "mark": "chest",
			"goals": [["open", 1, "Coffre ouvert"]]},
	{"key": "horse", "title": "Monter à cheval",
			"text": "Mettez-vous en selle, puis galopez un moment.\nEn selle, on peut aussi tirer à l'arc.",
			"keys": "{mount} : monter, descendre  —  {run} : galop",
			"horse": {"kind": "horse", "at": Vector2(3, -3)}, "mark": "horse",
			"goals": [["gallop", 1.5, "Galop (s)"]]},
	{"key": "trade", "title": "Échanger avec un marchand",
			"text": "Approchez du colporteur, ouvrez son étal et échangez\nde la nourriture contre un bandage.",
			"keys": "{trade} : ouvrir l'étal  —  {deal1} : conclure",
			"gear": {"supplies": {"food": 2}}, "needs": [["food", "", 2]],
			"merchant": {"at": Vector2(-3, -2), "deals": [{"give": ["food", "", 2],
					"get": ["bandage", "", 1], "left": 3}]},
			"mark": "merchant",
			"goals": [["trade", 1, "Échange conclu"]]},
	{"key": "hide", "title": "S'accroupir et se cacher",
			"text": "Accroupi dans un buisson ou de hautes herbes, immobile,\non devient « Caché » (en bas à gauche).",
			"keys": "{crouch}",
			"cover": true, "mark": "cover",
			"goals": [["hide", 2.0, "Caché (s)"]]},
	{"key": "steal", "title": "Voler sans être vu",
			"text": "Ce pain est au fermier. Prenez-le dans son dos,\naccroupi : s'il vous voit, on recommence.",
			"keys": "{crouch} : s'accroupir  —  {interact} : prendre",
			"villager": {"kind": "farmer", "at": Vector2(0, 5), "watch": "away"},
			"loot": {"at": Vector2(0, 1), "item": ["food", "", 1]}, "mark": "loot",
			"caught": "Vu ! Les habitants vous ont repéré : on recommence.",
			"goals": [["steal", 1, "Vol discret"]]},
	{"key": "escape", "title": "Semer un garde",
			"text": "Volez sous les yeux du milicien, puis fuyez loin de lui\nou cachez-vous jusqu'à ce qu'il vous perde.",
			"keys": "{interact} : voler  —  {run} : fuir", "wanted_ok": true,
			"villager": {"kind": "militia", "at": Vector2(0, 6), "watch": "player",
					"pace": 0.6, "strength": 0.3},
			"loot": {"at": Vector2(0, 1), "item": ["food", "", 1]}, "mark": "loot",
			"goals": [["escape", 3.0, "Hors de portée (s)"]]},
]

## Leçons de texte seul : « goals » est vide.
const CARDS: Array[Dictionary] = [
	{"key": "goal", "title": "Le but de la partie",
			"text": "Soyez le dernier debout.\nLa brume se referme : surveillez la carte.\nLe château s'ouvre à la fin : le meilleur butin y est.",
			"keys": "{lesson_next} pour terminer", "goals": []},
]

const QUICK := "quick"
const FULL := "full"
## Les parcours. mode : la clé du choix à l'écran de départ ; menu : son bouton ;
## done, farewell : l'écran de fin ; lessons : des clés de LESSONS ou CARDS ; changes :
## les champs qu'une leçon remplace dans ce parcours ; next : les choix de l'écran de fin
## après les modes de jeu, des clés de parcours.
const COURSES := {
	"quick": {"mode": "tutorial", "menu": "Tutoriel (2 minutes)",
			"done": "Tutoriel terminé",
			"farewell": "Lancez une partie, ou continuez avec l'entraînement complet.",
			"lessons": ["move", "attack", "guard", "heal", "chest", "goal"],
			"changes": {"guard": {"title": "Bloquer",
					"text": "Tenez la garde face aux coups :\nbloquez-en deux.",
					"goals": [["block", 2, "Coups bloqués"]]}},
			"next": ["full"]},
	"full": {"mode": "training", "menu": "Entraînement complet",
			"done": "Entraînement terminé",
			"farewell": "Vous connaissez l'essentiel. Bonne partie !",
			"lessons": ["move", "attack", "guard", "roll", "power", "bow", "swap", "heal", "chest",
					"horse", "trade", "hide", "steal", "escape"],
			"changes": {}, "next": []},
}


## Les leçons d'un parcours, dans l'ordre, avec ce qu'il y change.
static func of(course: String) -> Array[Dictionary]:
	var spec: Dictionary = COURSES[course]
	var out: Array[Dictionary] = []
	for key: String in spec.lessons:
		for entry: Dictionary in LESSONS + CARDS:
			if entry.key == key:
				var change: Dictionary = spec.changes.get(key, {})
				out.append(entry if change.is_empty() else entry.merged(change, true))
	return out


## Le parcours que lance ce choix de l'écran de départ (« » : une partie ordinaire).
static func course_for(mode: String) -> String:
	for course: String in COURSES:
		if COURSES[course].mode == mode:
			return course
	return ""
