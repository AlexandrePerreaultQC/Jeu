extends RefCounted
## Journal du jeu : les étapes de la connexion à un serveur, reprises par le rapport de bogue
## (docs/bogues.md). Jamais d'adresse, de code de groupe ni de nom de joueur. Aucun texte
## d'ici n'est affiché.

const DIAL := "liaison %d : connexion (port %d, empreinte %s)"
const BAD_ADDRESS := "liaison refusée : adresse invalide"
const KNOWN := "déjà connue"
const FIRST := "à découvrir"
const OTHER_PAIR := "liaison %d : pas de réponse (%s), essai du port %d"
const CERTIFICATE := "liaison %d : certificat du serveur reçu"
const RETRY := "liaison %d : liaison chiffrée recommencée (%d)"
const HELLO := "liaison %d : liaison ouverte, présentation envoyée (protocole %d)"
const STATE := "liaison %d : état « %s »"
const GAME := "liaison %d : partie reçue"
const NOTE := "liaison %d : avis du serveur « %s »"
const MOVED := "liaison %d : le serveur passe à une nouvelle version (%s)"
const SHUTDOWN := "liaison %d : le serveur annonce son arrêt"
const REFUSED := "liaison %d : refusé par le serveur (%s ; protocole de ce jeu : %d)"
const CHANGED := "liaison %d : ÉCHEC, l'identité du serveur a changé"
const CUT := "liaison %d : COUPURE après connexion (état « %s »)"
const NEVER := "liaison %d : ÉCHEC de connexion : %s"
const CLOSED := "liaison %d : fermée par le jeu (état « %s »)"
const SEARCH := "recherche : %d serveur(s) à essayer"
const SILENT := "liaison %d : abandonnée, aucune réponse à temps"
const NO_SERVER := "recherche : aucun serveur ouvert (%s)"
const SHOWN := "écran d'échec : %s"


static func step(text: String) -> void:
	print(_stamped(text))


## En erreur : le journal est alors écrit sur le disque aussitôt, pour le rapport.
static func failure(text: String) -> void:
	printerr(_stamped(text))


static func _stamped(text: String) -> String:
	return "Réseau %s %s" % [Time.get_time_string_from_system(), text]
