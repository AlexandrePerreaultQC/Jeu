"""Prépare les vraies photos de matières (domaine public, docs/credits.md) pour le jeu.
python photos.py <dossier des photos> <dossier de sortie>

Même rangement que textures.py : la clarté dans le rouge (autour de TONE : le jeu garde ses
couleurs), le relief dans le vert et le bleu (pente en x et en y). En plus, l'alpha dit si le
point est plus chaud (clair) ou plus froid (sombre) que la moyenne : mousse, rouille, terre."""
import sys
import numpy as np
from PIL import Image

FROM, OUT = sys.argv[1:3]
SIZE = 1024
TONE = 0.5

# Nom dans le jeu : warm (écart type de la chaleur) ; photo ; contraste (écart type de la clarté) ; relief (écart type de la
# pente) ; flat : part des grandes taches effacée, pour que la répétition ne se voie pas ;
# turn : quarts de tour ; tone : clarté moyenne si ce n'est pas TONE.
MATTERS = {
    'herbe_sol': {'warm': 0.05, 'photo': 233, 'contrast': 0.135, 'relief': 0.12, 'flat': 0.9},
    'terre': {'warm': 0.05, 'photo': 232, 'contrast': 0.095, 'relief': 0.09, 'flat': 0.9},
    'roche': {'warm': 0.065, 'photo': 209, 'contrast': 0.120, 'relief': 0.15, 'flat': 0.6},
    'pierre': {'warm': 0.04, 'photo': 219, 'contrast': 0.105, 'relief': 0.13, 'flat': 0.4, 'tone': 0.47},
    'bois': {'warm': 0.03, 'photo': 237, 'contrast': 0.115, 'relief': 0.10, 'flat': 0.5},
    'enduit': {'warm': 0.018, 'photo': 217, 'contrast': 0.075, 'relief': 0.09, 'flat': 0.6},
    'tuiles': {'warm': 0.05, 'photo': 220, 'contrast': 0.125, 'relief': 0.14, 'flat': 0.6, 'tone': 0.44},
}


def smooth(a, reach):
    """Flou sans raccord (l'image se répète)."""
    f = np.fft.rfft2(a)
    y, x = np.fft.fftfreq(a.shape[0])[:, None], np.fft.rfftfreq(a.shape[1])[None]
    return np.fft.irfft2(f * np.exp(-2 * (np.pi * reach) ** 2 * (x * x + y * y)), a.shape)


def level(a, spread, mean):
    """Même moyenne et même contraste d'une matière à l'autre, sans pixels brûlés."""
    a = (a - a.mean()) / a.std()
    return mean + np.tanh(a / 2.6) * 2.6 * spread


def read(name):
    im = Image.open(f'{FROM}/{name}.jpg').convert('RGB').resize((SIZE, SIZE), Image.LANCZOS)
    return np.asarray(im, 'float32') / 255


for name, how in MATTERS.items():
    photo, slope = read(how['photo']), read(f"{how['photo']}_norm") * 2 - 1
    light = photo @ np.array([0.30, 0.59, 0.11], 'float32')
    light = light - how['flat'] * (smooth(light, 90) - light.mean())
    tone = level(light, how['contrast'], how.get('tone', TONE))
    warm = (photo[..., 0] - photo[..., 2]) / (photo.sum(-1) + 0.15)
    warm = level(smooth(warm - 0.5 * smooth(warm, 90), 2), how['warm'], 0.5)
    up = np.clip(slope[..., 2], 0.25, 1)
    x, y = slope[..., 0] / up, -slope[..., 1] / up
    force = how['relief'] / np.sqrt((x.var() + y.var()) / 2)
    out = np.stack([tone, 0.5 + x * force, 0.5 + y * force, warm], -1)
    out = np.rot90(out, how.get('turn', 0))
    Image.fromarray((np.clip(out, 0, 1) * 255).astype('uint8'), 'RGBA').save(f'{OUT}/{name}.png')
    print(name, [round(float(v), 3) for v in out.reshape(-1, 4).std(0)])

# L'écorce garde ses couleurs de photo, ramenées aux teintes du jeu ; le relief, lui, est
# ombré dans l'image (les troncs n'ont pas de carte de relief).
BARK = {'photo': 234, 'colour': (0.33, 0.27, 0.21), 'spread': 0.10, 'size': 512}
photo, slope = read(BARK['photo']), read(f"{BARK['photo']}_norm") * 2 - 1
light = photo @ np.array([0.30, 0.59, 0.11], 'float32') + 0.12 * slope[..., 1]
light = level(light - 0.8 * (smooth(light, 120) - light.mean()), BARK['spread'], 0)
own = photo / (photo.mean(-1, keepdims=True) + 0.05)
own = 1 + (own / own.mean((0, 1)) - 1) * 0.4
out = np.rot90((np.array(BARK['colour']) * own) * (1 + light[..., None] / 0.27))
im = Image.fromarray((np.clip(out, 0, 1) * 255).astype('uint8'), 'RGB')
im.resize((BARK['size'], BARK['size']), Image.LANCZOS).save(f'{OUT}/ecorce.png')
