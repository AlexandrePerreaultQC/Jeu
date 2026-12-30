extends RefCounted
## Mise à jour automatique (docs/mise-a-jour.md) : où regarder et à qui se fier. Aucun nœud.

## Adresse de l'annonce, sur le site du jeu. Vide : le jeu ne regarde nulle part.
const FEED_URL := "https://brume-nordique.github.io/annonce.json"
## Clé publique : dans le démarreur, qui vérifie les packs à chaque lancement.
const PUBLIC_KEY := preload("res://src/boot/boot.gd").PUBLIC_KEY

const SIGNATURE_SUFFIX := ".sig"      ## « annonce.json.sig » : signature RSA de l'annonce
const FEED_MAX := preload("res://src/boot/boot.gd").FEED_MAX ## octets
const SIGNATURE_MAX := preload("res://src/boot/boot.gd").SIGNATURE_MAX
const PACKAGE_MAX := 400 * 1024 * 1024
const FEED_TIMEOUT := 8.0             ## secondes ; sans réponse, on joue sans rien dire
const STALL_TIMEOUT := 30.0           ## secondes sans un octet : téléchargement abandonné
const REDIRECTS := 5                  ## GitHub renvoie ses téléchargements ailleurs
const NOTES_MAX := 300                ## signes de nouveautés affichés
const NEW_SUFFIX := ".nouveau"
const OLD_SUFFIX := ".ancien"
const LAUNCH_WATCH := 3.0             ## secondes à surveiller le programme neuf avant de lui laisser la place
const CHECK_EVERY := 600.0            ## secondes entre deux recherches pendant qu'on joue
const RESUME_S := 180                 ## au-delà, on ne reprend pas ce qu'on faisait
const REJOIN_EVERY_MS := 5000         ## redemander le groupe tant que les amis jouent encore
const REJOIN_TRIES := 120
