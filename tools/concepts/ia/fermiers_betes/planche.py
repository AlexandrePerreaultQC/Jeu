"""Photographie les animaux proposés (photo.gd, dans la copie du jeu de copie.py), puis monte la planche d'un élément.

python planche.py 134|135|136 <dossier des modèles> <dossier de la planche> [choix,…] [brouillon] [monter]
« monter » : refaire la planche sans refaire les photos. Une rangée : (hauteur, [photo…]) ; une photo : les clés de photo.gd,
plus « large » (sa part de la rangée) et « dit » (la légende écrite dessus).
"""
import importlib.util
import json
import os
import sys
from concurrent.futures import ThreadPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

from PIL import Image, ImageDraw  # noqa: E402

from tirer import tirer  # noqa: E402

_spec = importlib.util.spec_from_file_location('planche_armes', os.path.join(HERE, '../armes/planche.py'))
A = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(A)                                          # mêmes polices, mêmes teintes que les autres planches
WIDE, GAP = 2240, 6
HEAD, LINE = 104, 62
AUJOURDHUI = "aujourd'hui dans le jeu"
HOTES = {1: 'farmer', 2: 'burgher', 3: 'pauper'}                      # qui pose à côté des bêtes : fermier, bourgeois, pêcheur pauvre


def bete(card, at=(0, 0, 0), cap=0, pose='repos', **more):
    return dict(fiche=card, at=list(at), cap=cap, pose=pose, **more)


def vive(kind, card, at=(0, 0, 0), cap=0, **more):
    return dict(sorte=kind, fiche=card, at=list(at), cap=cap, **more)


# --- 134 : le mouton -------------------------------------------------------------------------------------------------------------

def mouton(k, card):
    c = card('%d' % k)
    flock = [vive('sheep', c, (-.95, 0, .60), 40, acte='graze', secondes=3.0, id=1), vive('sheep', c, (.92, 0, .20), -30, acte='look', secondes=3.0, regard=.5, id=2),
             vive('sheep', c, (-.62, 0, -1.60), 64, allure=.9, phase=.2, secondes=2, id=3), vive('sheep', c, (1.84, 0, .62), -58, acte='graze', secondes=4.4, echelle=.55, id=4), vive('sheep', c, (2.42, 0, -.55), -76, acte='rest', secondes=2, id=5)]
    return [
        (600, [dict(scene=4, cap=30, plongee=9, animaux=[bete(c)], marge=1.06, large=1.12),
               dict(scene=4, cap=20, plongee=5, animaux=[bete(c)], look=[0, .90 if k == 3 else .845, .58], half=.29 if k == 3 else .245, large=1.0),
               dict(scene=4, cap=206, plongee=15, animaux=[bete(c)], marge=1.06, large=1.0)]),
        (540, [dict(scene=2, cap=4, plongee=9, vivants=flock, gens=[[HOTES[k], -2.05, -.10, 58, 1, '']], look=[.18, .80, 0], half=1.12, large=2.0, dit='au pré, avec un agneau'),
               dict(scene=2, cap=0, plongee=9, vivants=[vive('sheep', c, (-.70, 0, .05), 38, acte='look', secondes=3, id=2)], jeu=[['sheep', .72, 0, 0, -38]], look=[0, .60, 0], half=.83, large=1.12, dit='à droite : ' + AUJOURDHUI)]),
    ]


# --- 135 : les poules et les chiens --------------------------------------------------------------------------------------------------

def ferme(k, card):
    d, h = card('%d-chien' % k), card('%d-poule' % k)
    yard = [bete(h, (-.44, 0, .36), 40, 'picore'), bete(h, (.16, 0, .06), -52, 'marche'), bete(h, (.52, 0, .46), -78, 'repos'), bete(h, (.84, 0, -.25), 66, 'cherche'), bete(h, (1.20, 0, .30), -24, 'couve'), bete(h, (-.10, 0, -.62), 84, 'repos')]
    return [
        (560, [dict(scene=4, cap=30, plongee=8, vivants=[vive('dog', d, acte='look', secondes=3, regard=.25)], look=[0, .43, 0], half=.54, large=1.1, dit=d),
               dict(scene=4, cap=24, plongee=4, animaux=[bete(d)], look=[0, .655, .50], half=.195, large=1.0),
               dict(scene=4, cap=72, plongee=6, vivants=[vive('dog', d, allure=2.6, phase=.30, secondes=2)], look=[0, .43, .07], half=.58, large=1.1, dit='au trot')]),
        (560, [dict(scene=4, cap=48, plongee=8, animaux=[bete(h)], look=[0, .265, -.005], half=.285, large=1.0, dit=h),
               dict(scene=4, cap=52, plongee=4, animaux=[bete(h)], look=[0, .415, .145], half=.105, large=1.0),
               dict(scene=4, cap=20, plongee=12, animaux=[bete(h, (-.24, 0, .10), 62, 'picore'), bete(h, (.25, 0, -.10), -150, 'repos')], look=[.01, .275, 0], half=.355, large=1.1, dit='elle picore ; de dos')]),
        (580, [dict(scene=1, cap=0, plongee=9, vivants=[vive('dog', d, (-1.14, 0, .16), 28, acte='sit', secondes=4, regard=.2, id=1), vive('dog', d, (1.92, 0, -.75), -70, allure=2.4, phase=.30, secondes=2, id=2)], animaux=yard, gens=[[HOTES[k], -1.96, -.25, 46, 1, '']],
                    look=[.05, .86, 0], half=1.03, large=2.0, dit='dans une cour'),
               dict(scene=1, cap=0, plongee=9, vivants=[vive('dog', d, (-.74, 0, -.20), 34, acte='look', secondes=3)], animaux=[bete(h, (-.20, 0, .42), 40)], jeu=[['dog', .92, 0, -.20, -34, k], ['hen', .32, 0, .42, -40, 0]], look=[.08, .45, 0], half=.83, large=1.12, dit='à droite : ' + AUJOURDHUI)]),
    ]


# --- 136 : les oiseaux et les poissons --------------------------------------------------------------------------------------------------

SIZE = {'mouette': .56, 'corneille': .46, 'moineau': .24, 'pigeon': .36}


VOLS = {                                                              # pose, cap et plongée de l'appareil, [tangage, roulis], point visé [travers, haut] et demi-cadre (en tailles d'oiseau)
    'mouette': ('plane', 26, 24, (0, 14), (.15, .44), .87), 'corneille': ('haut', 32, -6, (10, 0), (.10, .66), .70), 'moineau': ('bas', 50, 16, (4, 0), (.10, .22), .64), 'pigeon': ('plat', -30, -24, (0, -12), (-.30, .42), .76)}
QUEUES = {(2, 'corneille'): (.10, 1.10), (3, 'mouette'): (.03, 1.03), (2, 'pigeon'): (.04, 1.22)}      # longue queue : on recule vers elle, et on élargit


def ailes(k, card):
    b = {n: card('%d-%s' % (k, n)) for n in ('mouette', 'corneille', 'moineau', 'pigeon', 'poisson')}

    def perched(n):
        z, (back, wide) = SIZE[n], QUEUES.get((k, n), (0, 1.0))
        return dict(scene=4, cap=44, plongee=8, animaux=[bete(b[n])], look=[0, .335 * wide * z, -back * z], half=.40 * wide * z, dit=b[n])

    def flying(n):
        z, (pose, cap, dive, lean, to, half) = SIZE[n], VOLS[n]
        return dict(scene=5, cap=cap, plongee=dive, animaux=[bete(b[n], (0, 1, 0), 0, pose, penche=lean)], look=[to[0] * z, 1 + to[1] * z, 0], half=half * z)
    gull, crow, small, dove, fish = (b[n] for n in ('mouette', 'corneille', 'moineau', 'pigeon', 'poisson'))
    school = [bete(fish, (-.44, -.12, .16), 62, 'gauche'), bete(fish, (.12, -.15, .24), 82), bete(fish, (.04, -.24, -.22), 50, 'droite'), bete(fish, (-.60, -.24, -.24), 74, 'gauche'), bete(fish, (.56, -.22, -.12), 66, 'droite')]
    beach = [bete(gull, (-.10, 0, .30), 34), bete(gull, (.46, 0, -.05), -46), bete(gull, (.98, 0, .22), 16), bete(gull, (.56, 1.12, -.60), -38, 'haut', penche=[8, 14]), bete(gull, (-.10, 1.66, -1.9), 62, 'plane', penche=[4, -16]), bete(gull, (1.30, 1.50, -2.4), -70, 'bas', penche=[0, 10])]
    yard = [bete(crow, (.92, 0, -.20), -58), bete(crow, (-.12, 0, -.35), 40), bete(dove, (.06, 0, .28), -30), bete(dove, (.52, 0, .12), 66), bete(small, (-.24, 0, .44), 62), bete(small, (.74, 0, .42), -24), bete(small, (.34, 0, .50), 120),
            bete(crow, (.70, 1.22, -1.0), -40, 'haut', penche=[6, 12]), bete(dove, (-.02, 1.52, -1.4), 52, 'plane', penche=[2, -12])]
    new = [bete(gull, (-.58, 0, -.55), 36), bete(crow, (-.24, 0, -.05), 36), bete(small, (-.18, 0, .42), 34), bete(dove, (-.56, 0, .30), 36), bete(fish, (-.42, .66, -.70), 70)]
    today = [['gull', .58, 0, -.55, -36, 0], ['crow', .24, 0, -.05, -36, 0], ['sparrow', .18, 0, .42, -34, 0], ['pigeon', .60, 0, .30, -36, 0], ['fish', .42, .66, -.70, -70, 0]]
    return [
        (450, [perched(n) for n in SIZE]),
        (410, [flying(n) for n in SIZE]),
        (440, [dict(scene=5, cap=76, plongee=6, animaux=[bete(fish, (0, .5, 0))], look=[0, .5, .012], half=.150, large=1.25, dit=fish),
               dict(scene=5, cap=58, plongee=4, animaux=[bete(fish, (0, .5, 0))], look=[0, .5, .125], half=.088, large=.9),
               dict(scene=6, cap=8, plongee=44, animaux=school, look=[-.02, -.12, 0], half=.43, large=1.45, dit="dans l'eau claire")]),
        (640, [dict(scene=3, cap=0, plongee=6, animaux=beach, gens=[[HOTES[k], -.86, -.30, 40, 1, '']], look=[.02, .98, 0], half=1.12, large=1.15, dit='sur la grève'),
               dict(scene=1, cap=0, plongee=8, animaux=yard, gens=[[HOTES[k], -.86, -.40, 40, 1, '']], look=[-.03, .93, 0], half=1.06, large=1.10, dit='dans une cour'),
               dict(scene=4, cap=0, plongee=22, animaux=new, jeu=today, look=[0, .30, 0], half=.66, large=1.20, dit='à droite : ' + AUJOURDHUI)]),
    ]


PLANCHES = {
    134: dict(script='e134_mouton', rangs=mouton, jeu=dict(scene=2, cap=20, plongee=8, jeu=[['sheep', 0, 0, 0, 20]], look=[0, .55, 0], half=.62)),
    135: dict(script='e135_poules_chiens', rangs=ferme, jeu=dict(scene=1, cap=20, plongee=9, jeu=[['dog', -.45, 0, 0, 20, 1], ['hen', .42, 0, .25, 10, 0]], look=[0, .42, 0], half=.52)),
    136: dict(script='e136_oiseaux_poissons', rangs=ailes, jeu=dict(scene=4, cap=10, plongee=9, jeu=[['gull', -.45, 0, 0, 20, 0], ['pigeon', .15, 0, .15, 10, 0], ['fish', .55, .35, 0, 80, 0]], look=[.02, .27, 0], half=.42)),
}
TEXTES = {                                                           # ce que dit le bandeau, quand un choix réunit plusieurs bêtes
    135: {1: 'le mâtin de garde et la poule des cendres', 2: "le chien du bourg et la poule dentelée d'or", 3: 'le chien des pêcheurs et la poule des grèves'},
    136: {1: 'goéland des brumes, corneille mantelée, moineau de suie, biset de la tour, perche des tourbières', 2: "mouette rieuse, pie des toits, chardonneret, pigeon messager, carpe d'or", 3: 'sterne des récifs, crave des falaises, bruant des sables, tourterelle des dunes, maquereau des hauts-fonds'},
}


def places(rows):
    """(rangée, x, large, haut, photo) pour chaque photo d'un choix."""
    out = []
    for i, (tall, row) in enumerate(rows):
        total, x = sum(p.get('large', 1.0) for p in row), 0
        room = WIDE - GAP * (len(row) - 1)
        for j, p in enumerate(row):
            wide = round(room * p.get('large', 1.0) / total) if j < len(row) - 1 else WIDE - x
            out.append((i, j, x, wide, tall, p))
            x += wide + GAP
    return out


def legende(sheet, x, y, high, text):
    """Une petite légende, en bas à gauche de la photo."""
    if text.endswith('.json'):
        text = json.load(open(text))['titre']
    draw = ImageDraw.Draw(sheet, 'RGBA')
    f = A.font(22)
    w = draw.textlength(text, font=f)
    draw.rectangle((x, y + high - 36, x + w + 24, y + high), fill=(20, 22, 26, 170))
    draw.text((x + 12, y + high - 18), text, font=f, fill=(238, 236, 228), anchor='lm')


def main(argv):
    n, models, dest = int(argv[1]), os.path.abspath(argv[2]), os.path.abspath(argv[3])
    choices = [int(k) for k in argv[4].split(',')] if len(argv) > 4 and argv[4][0].isdigit() else [1, 2, 3]
    scale = 1 if 'brouillon' in argv else 2
    p = PLANCHES[n]
    sys.argv = [sys.argv[0], models]
    import importlib
    mod = importlib.import_module(p['script'])
    one = mod.CHOIX
    shots = os.path.join(models, 'photos')
    os.makedirs(shots, exist_ok=True)
    card = lambda key: os.path.join(models, '%d-%s.json' % (n, key))
    rows = {k: p['rangs'](k, card) for k in choices}
    name = lambda k, i, j: os.path.join(shots, '%d-%d_r%d_%d.png' % (n, k, i, j))
    now = os.path.join(shots, '%d-actuel.png' % n)
    if 'monter' not in argv:
        photos = [dict({q: v for q, v in shot.items() if q not in ('large', 'dit')}, out=name(k, i, j), size=[wide * scale, tall * scale]) for k in choices for i, j, _, wide, tall, shot in places(rows[k])]
        photos.append(dict(p['jeu'], out=now, size=[380 * scale, 190 * scale]))
        parts = [[one for one in photos if os.path.basename(one['out']).startswith('%d-%d_' % (n, k))] for k in choices]   # un Godot par choix : deux n'écrivent jamais la même bête
        parts[0].append(photos[-1])
        with ThreadPoolExecutor(3) as pool:
            list(pool.map(lambda q: tirer(parts[q], plan=os.path.join(shots, 'plan%d.json' % q), by=7), range(len(parts))))
    tall = {k: LINE + sum(h + GAP for h, _ in rows[k]) for k in choices}
    sheet = Image.new('RGB', (WIDE, HEAD + sum(tall.values())), A.PAPER)
    draw = ImageDraw.Draw(sheet)
    title = '%d. %s : trois choix' % (n, one['element'])
    draw.text((28, HEAD // 2), title, font=A.fitted(draw, title, 1300, 50), fill=A.INK, anchor='lm')
    draw.text((WIDE - 196 - 24, HEAD // 2), AUJOURDHUI, font=A.font(24, False), fill=A.SOFT, anchor='rm')
    sheet.paste(Image.open(now).convert('RGB').resize((196, 98), Image.LANCZOS), (WIDE - 200, 3))
    y = HEAD
    for k in choices:
        titre, texte = one['choix'][k]['titre'], TEXTES.get(n, {}).get(k) or one['choix'][k]['texte']
        draw.rectangle((0, y, WIDE, y + LINE), fill=A.BAND)
        draw.rectangle((0, y, 132, y + LINE), fill=A.TONE)
        draw.text((66, y + LINE // 2), '%d.%d' % (n, k), font=A.font(34), fill=(255, 255, 255), anchor='mm')
        f = A.font(31)
        draw.text((152, y + LINE // 2), titre, font=f, fill=A.INK, anchor='lm')
        x = 152 + draw.textlength(titre, font=f) + 24
        draw.text((x, y + LINE // 2), texte, font=A.fitted(draw, texte, WIDE - x - 18, 25, False), fill=A.SOFT, anchor='lm')
        y += LINE
        tops = [y + sum(h + GAP for h, _ in rows[k][:i]) for i in range(len(rows[k]))]
        for i, j, x, wide, high, shot in places(rows[k]):
            sheet.paste(Image.open(name(k, i, j)).convert('RGB').resize((wide, high), Image.LANCZOS), (x, tops[i]))
            if shot.get('dit'):
                legende(sheet, x, tops[i], high, shot['dit'])
        y += tall[k] - LINE
    os.makedirs(dest, exist_ok=True)
    path = os.path.join(dest, '%d-choix.jpg' % n)
    sheet.save(path, quality=90)
    print(path, sheet.size)


if __name__ == '__main__':
    main(sys.argv)
