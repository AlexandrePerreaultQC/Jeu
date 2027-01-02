extends RefCounted
## Réglages du serveur de recherche de partie (docs/serveur.md). Que des données.

const BOTS_AFTER_S := 30.0    ## attente avant que les places vides commencent à se remplir
const START_AFTER_S := 90.0   ## départ au plus tard ; la salle est alors complétée
const RAMP_MARGIN_S := 5.0    ## la salle finit de se remplir un peu avant le départ
const BOT_JITTER := Vector2(0.3, 1.7) ## irrégularité entre deux arrivées
const MAX_ROOMS := 1          ## parties en même temps (un tic coûte 3 à 13 ms, 20 tics/s)
const MAX_PLAYERS := 100      ## joueurs connectés en même temps
const ROOMS_PER_ADDRESS := 2  ## salles différentes occupées depuis une même adresse
## « --par-adresse=N » (essai depuis un seul PC ou une box) : borne de N. Au-delà de
## net_rules.PER_ADDRESS, les quotas ADDRESS_* et CONNECTS_PER_MINUTE grandissent d'autant.
const PER_ADDRESS_MAX := 64
const CONNECTS_PER_MINUTE := 40 ## nouvelles connexions d'une même adresse
const ADDRESS_RATE := 240.0   ## messages par seconde, toutes connexions d'une adresse
const ADDRESS_BURST := 600.0
const IDLE_MS := 1800000      ## sans recherche ni partie : déconnecté
const MATCH_MAX_S := 2700.0   ## une partie bloquée libère sa salle
const ROOMS_PER_ADDRESS_FULL := 1 ## dernière salle libre ou serveur plein : une par adresse
const IDLE_MATCH_S := 180.0   ## vivant sans bouger ni agir : ne retient plus la salle si on attend
const IDLE_AIM_RAD := 0.02    ## visée tournée d'au moins cet angle : le joueur est là
const PURGE_MS := 60000       ## ménage des tables tenues par adresse
const BIND_IP := "0.0.0.0"    ## IPv4 seulement : en IPv6, une machine a des milliards d'adresses
const BOT_DAMAGE := 100       ## % : ici, les bots frappent comme les joueurs (sinon on les devine)

const CODE_LENGTH := 6        ## code de groupe : 30 bits, tirés par Crypto
const CODE_LETTERS := "ABCDEFGHJKLMNPQRSTUVWXYZ23456789" ## 32 signes, sans 0 O 1 I
const BAD_JOINS := 10         ## codes faux d'une même adresse avant blocage (net_rules.BLOCK_MS)

## Mise à jour du serveur par les données seules (docs/serveur.md). Coupée par « --sans-maj ».
const AUTO_UPDATE := true
const UPDATE_CHECK_S := 120.0    ## entre deux lectures de l'annonce
const SUCCESSOR_TIMEOUT_S := 60.0 ## la nouvelle version doit écouter avant ; sinon abandonnée

## Journal du serveur : au-delà, les lignes sont comptées puis omises (environ 25 Mo par jour
## au pire).
const LOG_RATE := 3.0     ## lignes par seconde
const LOG_BURST := 1000.0 ## d'avance : une soirée qui démarre d'un coup
const LOG_ADDRESS_RATE := 0.2  ## avis, refus, groupes et salles d'une même adresse, par seconde
const LOG_ADDRESS_BURST := 20.0 ## d'avance ; le reste du débit va aux arrivées et aux parties
## Jeu : lignes « Réseau » au plus par liaison, quoi qu'envoie le serveur ; les dernières
## sont gardées aux échecs.
const LINK_LOG_LINES := 60
const LINK_LOG_FAILURES := 10
const LINK_STATES: Array[String] = ["home", "queued", "room", "starting"]
const LOG_QUIET_S := 5    ## en partie, silence à partir duquel un départ est une coupure probable

## Côté joueur : sans réponse sur un port, essayer l'autre paire (puis revenir, plus long).
const FALLBACK_MS: Array[int] = [4000, 8000]

const UPNP_RENEW_S := 18000.0 ## la box referme au bout de 6 h : redemander avant
const STATUS_S := 300.0       ## ligne d'état dans la console

## Côté joueur.
const MODE_COLUMNS := 3       ## boutons de mode par ligne à l'écran de recherche
const DEFAULT_SERVER := ""    ## adresse proposée à la première recherche
const ADDRESS_FILE := "adresse_serveur.txt" ## à côté du jeu : remplace DEFAULT_SERVER
const PINS := "user://serveurs.json" ## empreinte retenue par serveur
const PINS_KEPT := 20

## Liste des serveurs officiels (docs/serveur.md), publiée à côté de l'annonce de mise à jour.
const LIST_FILE := "serveurs.json"
const LIST_FORMAT := 1
const LIST_MAX_BYTES := 4096
const LIST_MAX_SERVERS := 16
const LIST_NAME := "^[\\p{L}\\p{N} '()\\-]{1,32}\\z"  ## pas de point : aucune IP à l'écran
const LIST_PRINT := "^[0-9a-fA-F]{16}\\z"      ## NetRules.PRINT_BYTES, sans signe
const LIST_ADDRESS := "^[A-Za-z0-9]([A-Za-z0-9.\\-]{0,98}[A-Za-z0-9])?\\z"
const LIST_TIMEOUT := 5.0     ## secondes
const LIST_CACHE := "user://liste_serveurs.json"
const LIST_EMBEDDED := "res://src/net/serveurs_defaut.json"
## Facultatif, jamais commité (.gitignore) : l'adresse n'est montrée ni affichée (elle reste dans des fichiers internes du jeu).
const LIST_PRIVATE := "res://src/net/serveur_prive.json"
const LOCAL_ADDRESS := "127.0.0.1" ## essayé d'abord : une box peut refuser sa propre adresse
const PROBE_MS := 10000       ## sans réponse passé ce délai : fermé
const PROBE_GRACE_MS := 1500  ## après la première réponse, attente des mieux classés
const LOCAL_NAME := "Serveur sur ce PC"
const CUSTOM_NAME := "Adresse personnalisée"

## Messages non bloquants du serveur.
const NOTES := {
	"no_group": "Ce code de groupe n'existe pas : vérifiez-le auprès de votre ami",
	"blocked": "Trop de codes faux : attendez 5 minutes",
	"group_full": "Ce groupe est complet : créez-en un autre",
	"group_busy": "Ce groupe cherche déjà ou joue : réessayez dans un moment",
	"friend_busy": "Un ami du groupe est encore en partie : attendez qu'il finisse",
	"not_leader": "C'est le chef du groupe qui lance la recherche",
	"queued": "Serveur chargé : vous partirez dès qu'une place se libère",
	"too_big": "Groupe trop grand pour ce serveur : séparez-vous en plus petits groupes",
	"reclaimed": "Salle libérée pour les joueurs en attente",
}

## Noms tirés pour compléter les salles.
const SURNAME_INITIALS := "ABCDEFGHJKLMNPRSTV" ## « Prénom X. » : lettre au hasard
const FIRST_NAMES: Array[String] = ["Alex", "Sam", "Julie", "Max", "Léa", "Nico", "Sophie",
		"Tom", "Émilie", "Kevin", "Manu", "Chloé", "Seb", "Marie", "Hugo", "Sarah", "Félix",
		"Camille", "Jonathan", "Audrey", "Vincent", "Mélanie", "Olivier", "Noémie", "Gab",
		"Laurie", "Simon", "Catherine", "Dom", "Raph", "Zoé", "Mathieu", "Élodie", "Jérémie",
		"Amélie", "Will", "Karine", "Louis", "Anaïs", "PL", "Jade", "Xavier", "Rosalie", "Antoine"]
const NICKNAMES: Array[String] = ["Loup", "Renard", "Corbeau", "Sanglier", "Faucon", "Ours",
		"Lynx", "Hibou", "Castor", "Orignal", "Ninja", "Pirate", "Chevalier", "Viking",
		"Archer", "Patate", "Poutine", "Tornade", "Ombre", "Frimas", "Caillou", "Biscuit",
		"Pixel", "Grizzly", "Marmotte", "Brume", "Silex", "Bandit"]
const ADJECTIVES: Array[String] = ["Noir", "Rouge", "Gris", "Fou", "Zen", "Sauvage", "Masqué",
		"Vif", "Sournois", "Royal", "Perdu", "Givré"]
