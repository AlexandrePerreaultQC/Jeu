extends RefCounted
## Mise à jour automatique (docs/mise-a-jour.md) : où regarder et à qui se fier. Aucun nœud.

## Adresse de l'annonce, sur le site du jeu. Vide : le jeu ne regarde nulle part.
const FEED_URL := ""
## Clé publique (PEM) de celui qui publie. Sans elle, aucune mise à jour n'est acceptée.
const PUBLIC_KEY := ""

const SIGNATURE_SUFFIX := ".sig"      ## « annonce.json.sig » : signature RSA de l'annonce
const FEED_MAX := 8192                ## octets
const SIGNATURE_MAX := 1024
const PACKAGE_MAX := 400 * 1024 * 1024
const FEED_TIMEOUT := 8.0             ## secondes ; sans réponse, on joue sans rien dire
const REDIRECTS := 5                  ## GitHub renvoie ses téléchargements ailleurs
const NOTES_MAX := 300                ## signes de nouveautés affichés
const NEW_SUFFIX := ".nouveau"
const OLD_SUFFIX := ".ancien"
