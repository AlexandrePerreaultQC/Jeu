"""Le film des gens dans une vraie partie : les plans bout à bout, avec le numéro et le nom de chacun.

python film_jeu.py <dossier des images> <film.mp4>
Images : tools/film_folk.gd ; montage : ../betes/film.py ; il faut ffmpeg."""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'betes'))
import film  # celui des bêtes, trouvé avant celui d'ici  # noqa: E402

# plan de film_folk.gd -> (numéros, légende)
PLANS = {
    'chateau': ('11.1, 12.1, 13.1', 'Le garde du château, le garde du convoi et le seigneur'),
    'bandits': ('14.1, 14.3, 15.1, 15.2', 'Les bandits et leurs deux chefs'),
    'naufrageurs': ('16.1, 16.2, 16.3, 17.2, 17.3', 'Les naufrageurs et leurs deux maîtres'),
    'casserole': ('18.1, 19.1, 20.1', 'Le clan du roi Casserole'),
    'amanite': ('18.2, 20.2', 'Le clan de la vieille Amanite'),
}

if __name__ == '__main__':
    film.film(sys.argv[1], sys.argv[2], PLANS)
