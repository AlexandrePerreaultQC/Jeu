extends RefCounted
## Réglages du jeu en réseau (docs/reseau.md). Que des données.

const PROTOCOL := 48            ## à augmenter quand les messages ou les îles changent
const DEFAULT_PORT := 7777
## Serveur de recherche : deux paires de ports (7777/7778 et 7779/7780), pour qu'une nouvelle
## version démarre à côté de l'ancienne (docs/serveur.md). Écart entre les deux paires.
const PAIR_OFFSET := 2
const PAIRS_SINCE := 27 ## premier protocole qui comprend « allez sur l'autre paire »
const MAX_PLAYERS := 16        ## humains, hôte compris ; les places restantes : des bots
## Places ENet en plus : refuser poliment, et surtout absorber les demandes de connexion
## jamais achevées, qu'ENet garde jusqu'à 30 s sans les signaler au jeu (4095 au plus).
const SPARE := 1000
const MAX_WAITING := 32         ## reliés mais pas encore présentés ; au-delà, le plus ancien part
const PER_ADDRESS := 8         ## connexions au plus depuis une même adresse
const CHANNELS := 4            ## canaux ENet par liaison (le jeu en utilise 3)

## Partie par Internet (docs/reseau.md).
const CODE_VERSION := 1        ## forme du code d'invitation (invite.gd)
const SECRET_BYTES := 5        ## secret du code : 40 bits
const PRINT_BYTES := 8         ## empreinte du certificat gardée dans le code : 64 bits
const KEY_BITS := 2048
const CERT_NAME := "jeu-ile"   ## nom du certificat fabriqué à chaque salle
const CERT_PORT_OFFSET := 1    ## le certificat (public) est servi sur le port suivant
const CERT_REQUEST := 1200     ## octets d'une demande, au moins autant que la réponse
const CERT_PER_SECOND := 200   ## réponses par seconde, toutes adresses (recharge continue)
const CERT_BURST := 50          ## réponses d'avance, toutes adresses
const CERT_PER_ADDRESS := 10    ## réponses au plus par seconde à une même adresse
const CERT_PER_PREFIX := 30     ## et à un même préfixe (/24 en IPv4, /64 en IPv6)
const CERT_PENDING := 256       ## demandeurs en file entre deux images (64 Kio chacun au plus)
const CERT_RETRY_MS := 400     ## entre deux demandes (un paquet peut se perdre)
const RETRY_MS := 500          ## pause avant de recommencer un chiffrement
const CONNECT_MS := 20000      ## pour joindre l'hôte avant d'abandonner
const ATTEMPT_MS := 6000       ## un chiffrement qui n'aboutit pas est recommencé (paquets perdus)
const CLOSE_MS := 700          ## attente, au plus, des accusés de réception à la fermeture
const BAD_CODES := 5           ## mauvais secrets d'une même adresse avant de la bloquer
const BLOCK_MS := 300000       ## durée du blocage
const RADMIN_PREFIX := "26."   ## adresses données par Radmin VPN
const UPNP_WAIT_MS := 2000     ## attente de la réponse de la box
const UPNP_LEASE_S := 21600    ## la box referme d'elle-même le port au bout de 6 h
const UPNP_NAME := "Battle royale sur l'ile"

## Débit et à-coups.
const COMPRESS_OVER := 256     ## octets : au-delà, un message de l'hôte est comprimé
const MAX_UNPACKED := 1 << 21  ## octets, au plus, après décompression
## Instantanés (wire.gd) : jamais « fiables » en cours de partie, un paquet perdu retiendrait les
## suivants le temps d'un renvoi. Trop gros pour un paquet, ils partent en morceaux.
const PIECE_BYTES := 1100      ## octets d'un morceau, au plus (tient dans un paquet, même par un VPN)
const MAX_PIECES := 16         ## morceaux d'un instantané ; au-delà, envoi fiable
## Tics entre deux instantanés chez un joueur qui héberge : [invités au plus, tics]. À chaque
## tic, une nouvelle perdue ne se voit pas ; à beaucoup, le débit montant de l'hôte compte d'abord.
const HOSTED_SNAPSHOTS := [[4, 1], [MAX_PLAYERS, 2]]

## Entre deux mesures du temps de réponse. ENet n'en fait plus dès que la ligne sert : il garde
## celui de l'entrée ou d'un gel, et renvoie un événement perdu des secondes trop tard.
const PING_MS := 250

## Un invité figé (il bâtit l'île, son ordinateur est chargé) ne lit plus : des instantanés sans
## renvoi rempliraient sa réception, et les messages importants se perdraient avec. Sans signe
## de lui depuis « QUIET_MS », il n'en part plus ; le premier signe les fait reprendre.
const SIGN_MS := 100           ## l'invité qui n'a rien à envoyer fait signe aussi souvent
const QUIET_MS := 400

## Lissage chez l'invité (snapshot_pace.gd), en secondes.
const PACE_WINDOW := 2.0       ## durée sur laquelle on cherche l'instantané le moins en retard
const PACE_LOST := 1           ## instantanés perdus de suite que le retard d'affichage absorbe
const PACE_MARGIN := 0.02      ## en plus : l'arrondi aux images de l'hôte et de l'invité
const PACE_FORGET := 0.02      ## retard oublié par seconde quand la ligne redevient calme
const PACE_UP := 0.2           ## vitesse à laquelle le retard d'affichage grandit, par seconde
const PACE_DOWN := 0.02        ## et diminue (lentement : cela presse un peu la marche des autres)
const DELAY_MIN := 0.12
const DELAY_MAX := 0.3
const GUESS_SECONDS := 1.0     ## un geste montré d'avance (bow_guess.gd) attend la réponse aussi longtemps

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
const TIMEOUT_MIN_MS := 30000  ## silence : un pair est tenu pour parti entre ces deux bornes (large,
const TIMEOUT_MAX_MS := 60000  ## un petit ordinateur se fige encore quelques secondes en entrant dans l'île)
const END_SECONDS := 25.0      ## après la victoire, retour automatique à la salle

const NAME_MAX := 16           ## caractères d'un nom
const NAME_DEFAULT := "Joueur"
## Débuts de noms réservés au jeu (on ne se fait pas passer pour un autre).
const NAME_RESERVED: Array[String] = ["combattant", "vous", "votre allié", "hôte"]

## Pourquoi le serveur refuse (textes à l'écran).
const REFUSALS := {
	"full": "La salle est pleine",
	"server_full": "Le serveur est plein : réessayez plus tard",
	"kicked": "L'hôte vous a retiré de la salle",
	"running": "Une partie est déjà en cours : réessayez à la fin",
	"version": "Version différente : mettez le jeu à jour, ou demandez à l'hôte de le faire",
	"code": "Code d'invitation refusé : demandez à l'hôte le code de cette salle",
	"blocked": "Trop de codes refusés : attendez 5 minutes avant de réessayer, " \
			+ "avec le code de la salle actuelle",
}
