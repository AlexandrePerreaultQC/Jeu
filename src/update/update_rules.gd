extends RefCounted
## Mise à jour automatique (docs/mise-a-jour.md) : où regarder et à qui se fier. Aucun nœud.

## Adresse de l'annonce, sur le site du jeu. Vide : le jeu ne regarde nulle part.
const FEED_URL := "https://alexandreperreaultqc.github.io/Jeu/annonce.json"
## Clé publique (PEM) de celui qui publie. Sans elle, aucune mise à jour n'est acceptée.
const PUBLIC_KEY := """-----BEGIN PUBLIC KEY-----
MIIBojANBgkqhkiG9w0BAQEFAAOCAY8AMIIBigKCAYEArL4gVu3rtoxRO53FC2xe
NaKxmQr4USFHe7HfKTZc2Fi90tZ3zfBF+IXc2KJ+68oxA4kskXY0sJTyjmpA3+ii
Bdr6Q7s6soCLgWHx9KYuVAdMf4OgYqI1eutezOIH7FHxtwHF/+Vh0e2pEtx1occP
JyV1YdnqAJKwNwapIt4RuU39Kv/nZXAQ3gI0xIqbeJ0jLf0rdMPKFFmtN3zItuvV
gFzJX6owLWAm9DEBctdIVJ6bTsSyLJsvhrX4O6HcbPc6+rAgEZO3gAT/vvM1vTxW
Hxv1X2dO8lCqt4D9qew0s578mrFSeRH4/KmNjcQ2HgIolXLNGcWiBUTo1wO/XM2/
1gqhsoGqpfSq5quhOTfJInz1lG4PpKzAMxUCh/4BnBBY0X/cSqrSVWRy/Y/Rrw7D
wqwTLjyIqMGiStm27UcDdPR9F9h8VeI7vyGlKhKaagXEjTb4dqJskeZ+HzAMZz7Y
rBxBGeXA+hi7nDCj6Purwk4wUoUQ7/X/KpBh12fAz+rVAgMBAAE=
-----END PUBLIC KEY-----
"""

const SIGNATURE_SUFFIX := ".sig"      ## « annonce.json.sig » : signature RSA de l'annonce
const FEED_MAX := 8192                ## octets
const SIGNATURE_MAX := 1024
const PACKAGE_MAX := 400 * 1024 * 1024
const FEED_TIMEOUT := 8.0             ## secondes ; sans réponse, on joue sans rien dire
const REDIRECTS := 5                  ## GitHub renvoie ses téléchargements ailleurs
const NOTES_MAX := 300                ## signes de nouveautés affichés
const NEW_SUFFIX := ".nouveau"
const OLD_SUFFIX := ".ancien"
