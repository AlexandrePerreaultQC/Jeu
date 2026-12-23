extends RefCounted
## Réglages du jeu en réseau (docs/reseau.md). Que des données.

const PROTOCOL := 2            ## à augmenter quand les messages ou les îles changent
const DEFAULT_PORT := 7777
const MAX_PLAYERS := 16        ## humains, hôte compris ; les places restantes : des bots
const SPARE := 4               ## connexions en plus, le temps de refuser poliment
const PER_ADDRESS := 8         ## connexions au plus depuis une même adresse

## Ce qu'un client a le droit d'envoyer.
const MAX_PACKET := 1024       ## octets par message
const MAX_ENTRIES := 16        ## champs par message
const MAX_TEXT := 128          ## octets d'un texte
const RATE := 60.0             ## messages par seconde en régime (un joueur en envoie ~25)
const BURST := 150.0           ## rafale tolérée après un à-coup du réseau
const STRIKES := 40.0          ## messages refusés (illisibles ou en trop) avant expulsion
const FORGIVEN := 2.0          ## refus oubliés par seconde
const MAX_PER_POLL := 4000     ## messages traités au plus par image, tous pairs confondus

## Délais, en millisecondes.
const PROFILE_MS := 1000       ## entre deux changements de nom ou de tenue d'un même joueur
const ANNOUNCE_MS := 250       ## entre deux annonces de la salle : les changements sont groupés
const MAX_TICKS := 3           ## tics de partie rattrapés par image du serveur, au plus
const HELLO_MS := 8000         ## pour se présenter après la connexion
const READY_MS := 45000        ## pour générer l'île avant que la partie commence sans vous
const TIMEOUT_MIN_MS := 10000  ## silence : un pair est tenu pour parti entre ces deux bornes (large,
const TIMEOUT_MAX_MS := 30000  ## car bâtir la vue de l'île fige un ordinateur lent quelques secondes)
const END_SECONDS := 25.0      ## après la victoire, retour automatique à la salle

const NAME_MAX := 16           ## caractères d'un nom
const NAME_DEFAULT := "Joueur"
## Débuts de noms réservés au jeu (on ne se fait pas passer pour un autre).
const NAME_RESERVED: Array[String] = ["combattant", "vous", "votre allié", "hôte"]

## Pourquoi le serveur refuse (textes à l'écran).
const REFUSALS := {
	"full": "La salle est pleine",
	"kicked": "L'hôte vous a retiré de la salle",
	"running": "Une partie est déjà en cours : réessayez à la fin",
	"version": "Version du jeu différente de celle de l'hôte",
}
