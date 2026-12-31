extends RefCounted
## Ce que le contrôle avant livraison regarde, et à partir de quand il dit non (docs/controle.md).
## Ajouter une vérification = ajouter une ligne ici.

const RELEASE_BRANCH := "origin/claude/project-thread-1x8vre" ## version jugée si aucune n'est demandée
const FIRST_REFERENCE := "4cf36667" ## 0.9.1, en ligne : sert tant qu'aucune version n'a été acceptée

## Les bogues signalés et l'essai (nom dans tools/test.sh) qui empêche leur retour.
const REPORTED := {
	"Les textures bougent sur les murs ; végétation blanche": "shaders",
	"Les objets se créent devant nous (trous vus de loin)": "lointain",
	"La plage clignote à l'arrivée en bateau": "water",
	"Les vitraux d'église tout rouges de loin": "lointain",
	"Escalier sans rampe": "stairs",
	"Vidéo d'intro abîmée ou qui clignote": "intro",
	"Les grands boss s'accroupissent en partant": "gestes",
	"Saut trop haut, déplacements": "allure",
	"On traverse les passerelles des marais, escaliers": "stairs",
	"Arbres ou maisons posés dans le vide ou enfoncés": "sol",
	"Objets ou bâtiments les uns dans les autres": "emprises",
	"Dragon qui traverse la montagne": "dragon",
}

## Lieux photographiés (noms de tools/capture_beauty.gd).
const SHOTS := ["plage", "plage_cote", "riviere_pont", "foret", "montagne", "montagne_haut",
	"village1", "village2", "village3", "interieur", "combat", "animal_bear", "animal_militia",
	"cheval", "crepuscule", "nuit", "pluie", "brouillard", "chateau", "chateau_cour", "brume_zone"]
const SEED := 1
const PHOTO_SIZE := "1920x1080"
const TIMED_FRAMES := 300         ## images chronométrées par lieu

const PIXEL_CHANGED := 0.12       ## écart d'une couleur (0 à 1) à partir duquel un point a changé
const PHOTO_CHANGED := 3.0        ## % de points changés à partir duquel la photo est à regarder
const WHITE_MORE := 3.0           ## points blancs : hausse (en points de %) qui refuse la version
const SLOWER := 1.20              ## image médiane plus lente de 20 % : refus
const SLOWER_MARGIN := 1.0        ## ms tolérées en plus (bruit de la machine)
const FRAME_LIMIT := 16.7         ## ms : sous 60 images par seconde, refus

## Vitesse des 20 parties de l'essai « parties » : jugée contre la version d'avant, mesurée juste après.
## Pour chaque mesure : [ce qu'on lit dans la sortie, fois plus qu'avant tolérées, marge en plus, unité].
const BATCH_MATCHES := 20
const BATCH_SPEED := {
	"calcul moyen du serveur": ["tic ([0-9.]+) ms \\(", 1.20, 0.3, "ms"],
	"pire calcul du serveur": ["([0-9.]+) ms au pire", 1.50, 3.0, "ms"],
	"partie la plus longue à calculer": ["plus lente ([0-9.]+) s", 1.30, 3.0, "s"],
}

const HUNT_MATCHES := 10
## Anomalies de partie qui refusent la version dès la première.
const HUNT_FATAL := ["erreur de script", "partie sans fin", "place impossible", "vie impossible",
	"mort sans rang", "rangs en double", "sans rang à la fin", "compte des vivants"]
## Les autres (coincés…) se comptent dans les deux versions : refus si la nouvelle en a bien plus.
const HUNT_MORE := 1.5            ## fois plus qu'avant
const HUNT_MARGIN := 3.0          ## anomalies de plus tolérées par partie (le hasard des parties)
