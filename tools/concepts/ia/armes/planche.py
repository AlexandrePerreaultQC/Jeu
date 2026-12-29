"""Photographie les trois choix d'un élément dans le moteur du jeu, puis monte sa planche : pour chaque choix, l'objet
entier, deux gros plans, l'autre côté et l'objet en main ; en haut à droite, ce que le jeu montre aujourd'hui.
python planche.py <script eNN_nom> <dossier des modèles> <dossier des planches> [choix,…] [brouillon]
Le script de l'élément dit ses vues : VUES = {'pose', 'jeu', 'main', 'pres': [(regard, demi-hauteur, tours)…], …} ;
'autre' : les tours d'une seconde vue entière, à côté de la première."""
import importlib
import json
import os
import subprocess
import sys

from PIL import Image, ImageDraw, ImageFilter, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
GAME = os.path.abspath(os.path.join(HERE, '../../../..'))
FONT = '/usr/share/fonts/truetype/dejavu/DejaVuSans%s.ttf'
INK, SOFT, PAPER, BAND, TONE, OLD = (236, 232, 222), (190, 188, 180), (24, 26, 30), (38, 41, 47), (196, 106, 62), (110, 110, 116)
WIDE, CELL, GAP = 2240, 548, 16


def font(size, bold=True):
    return ImageFont.truetype(FONT % ('-Bold' if bold else ''), size)


def fitted(draw, text, width, size, bold=True):
    while size > 14 and draw.textlength(text, font=font(size, bold)) > width:
        size -= 1
    return font(size, bold)


def backdrop(size, seed=0):
    """Fond de studio : ardoise un peu plus claire au milieu."""
    w, h = size
    small = Image.new('RGB', (64, 64))
    px = small.load()
    for y in range(64):
        for x in range(64):
            d = min(((x / 63 - 0.5) ** 2 + (y / 63 - 0.45) ** 2) ** 0.5 * 1.5, 1)
            k = 1 - d ** 1.6
            px[x, y] = (int(30 + 42 * k), int(34 + 45 * k), int(41 + 49 * k))
    return small.resize((w, h), Image.BICUBIC)


def laid(path, size):
    """Une photo sans fond, posée sur l'ardoise avec son ombre."""
    im = Image.open(path).convert('RGBA').resize(size, Image.LANCZOS)
    back = backdrop(size)
    alpha = im.getchannel('A')
    shade = Image.new('L', size, 0)
    shade.paste(alpha, (int(size[1] * 0.012) + 4, int(size[1] * 0.018) + 6))
    shade = shade.filter(ImageFilter.GaussianBlur(max(size[1] * 0.018, 6))).point(lambda v: int(v * 0.55))
    back.paste((10, 11, 14), (0, 0), shade)
    rgb = Image.composite(im.convert('RGB'), back, alpha)
    return rgb


def rangees(mod, k):
    """Les rangées d'images d'un choix quand l'élément les décrit lui-même : VUES['rangs'] = [(hauteur, [photo…]), …] ;
    une photo : les clés de photo.gd, plus 'large' (sa part de la rangée) ;
    « {k} » y devient le numéro du choix."""
    v = {**mod.VUES, **mod.CHOIX['choix'][k].get('vues', {})}
    out = []
    for i, (tall, row) in enumerate(v['rangs']):
        total = sum(p.get('large', 1.0) for p in row)
        room, x = WIDE - GAP * (len(row) - 1), 0
        for j, p in enumerate(row):
            wide = int(round(room * p.get('large', 1.0) / total)) if j < len(row) - 1 else WIDE - x
            out.append((i, x, wide, tall, 'r%d_%d' % (i, j), p))
            x += wide + GAP
    return out


def plan(mod, models, shots, choices, scale):
    v, c = mod.VUES, mod.CHOIX
    out = []
    if 'rangs' in v:
        n = c['numero']
        for k in choices:
            for _, _, wide, tall, name, p in rangees(mod, k):
                base = {} if 'jeu' in p or 'decor' in p or isinstance(p.get('sol'), str) or 'personne' in p and 'porte' not in p else {'glb': os.path.join(models, '%s-%d.glb' % (n, k)), 'png': os.path.join(models, '%s-%d.png' % (n, k))}
                p = {q: x.replace('{k}', str(k)) if isinstance(x, str) else x for q, x in p.items()}
                if p.get('sol') is True:
                    p['sol'] = v['jeu']['sol']
                out.append({**base, 'out': os.path.join(shots, '%s-%d_%s.png' % (n, k, name)), 'size': [wide * scale, tall * scale], **p})
        if v.get('jeu'):
            now = v['jeu'] if isinstance(v['jeu'], dict) else {'jeu': v['jeu'], 'marge': 1.06, 'pose': v.get('pose', 'plat')}
            out.append({'out': os.path.join(shots, '%s-actuel.png' % n), 'size': [760 * scale, 190 * scale], **now})
        return out
    tall = v.get('haut', 330)
    n = c['numero']
    for k in choices:
        one = {**v, **c['choix'][k].get('vues', {})}
        base = {'glb': os.path.join(models, '%s-%d.glb' % (n, k)), 'png': os.path.join(models, '%s-%d.png' % (n, k)), **({'corde': one['corde']} if one.get('corde') else {})}
        name = lambda s: os.path.join(shots, '%s-%d_%s.png' % (n, k, s))
        pose = one.get('pose', 'plat')
        # une pièce ramassée (arbalète, bouclier) se montre deux fois côte à côte ; une pièce longue, une seule fois
        whole = [('entier', one.get('tour', [0, 0, 0]))] + ([('entier2', one['autre'])] if 'autre' in one else [])
        for shot, turn in whole:
            out.append({**base, 'out': name(shot), 'size': [WIDE // len(whole) * scale, tall * scale], 'pose': pose, 'turn': turn, 'marge': one.get('marge', 1.10)})
        for q, (look, half, turn) in enumerate(one['pres']):
            out.append({**base, 'out': name('pres%d' % (q + 1)), 'size': [CELL * scale, CELL * scale], 'pose': pose, 'turn': turn, 'look': look, 'half': half})
        hand = dict(one['main'])
        out.append({**base, 'out': name('main'), 'size': [CELL * scale, CELL * scale], **hand})
    if v.get('jeu'):
        out.append({'out': os.path.join(shots, '%s-actuel.png' % n), 'size': [760 * scale, 190 * scale], 'pose': v.get('pose', 'plat'), 'marge': 1.06, 'jeu': v['jeu'], 'turn': v.get('tour', [0, 0, 0])})
    return out


def shoot(photos, where):
    path = os.path.join(where, 'plan.json')
    json.dump({'photos': photos}, open(path, 'w'))
    run = subprocess.run(['xvfb-run', '-a', 'godot', '--audio-driver', 'Dummy', '--rendering-driver', 'opengl3', '--path', GAME, '-s', 'tools/concepts/ia/armes/photo.gd', '--', path],
                         capture_output=True, text=True, timeout=400)
    bad = [l for l in (run.stdout + run.stderr).splitlines() if 'ERROR' in l or 'at:' in l]
    missing = [p['out'] for p in photos if not os.path.exists(p['out'])]
    if missing or bad:
        print('\n'.join(bad[:12]), '\nmanque :', missing)


def board(mod, shots, dest, choices, scale=1):
    v, c = mod.VUES, mod.CHOIX
    n, tall = c['numero'], v.get('haut', 330)
    head, line = 104, 62
    row = line + (sum(h + GAP for h, _ in v['rangs']) if 'rangs' in v else tall + GAP + CELL + GAP)
    sheet = Image.new('RGB', (WIDE, head + row * len(choices)), PAPER)
    draw = ImageDraw.Draw(sheet)
    title = '%d. %s : trois choix' % (n, c['element'])
    draw.text((28, head // 2), title, font=fitted(draw, title, 1300, 50), fill=INK, anchor='lm')
    now = os.path.join(shots, '%s-actuel.png' % n)
    if os.path.exists(now):
        w, h = 372, 93
        draw.text((WIDE - w - 24, head // 2), "dans le jeu aujourd'hui", font=font(24, False), fill=SOFT, anchor='rm')
        sheet.paste(laid(now, (w, h)), (WIDE - w - 6, 5))
    y = head
    for k in choices:
        one = c['choix'][k]
        draw.rectangle((0, y, WIDE, y + line), fill=BAND)
        draw.rectangle((0, y, 132, y + line), fill=TONE)
        draw.text((66, y + line // 2), '%d.%d' % (n, k), font=font(34), fill=(255, 255, 255), anchor='mm')
        f = font(31)
        draw.text((152, y + line // 2), one['titre'], font=f, fill=INK, anchor='lm')
        x = 152 + draw.textlength(one['titre'], font=f) + 24
        draw.text((x, y + line // 2), one['texte'], font=fitted(draw, one['texte'], WIDE - x - 18, 25, False), fill=SOFT, anchor='lm')
        y += line
        if 'rangs' in v:
            last = 0
            for i, x, wide, high, name, p in rangees(mod, k):
                if i != last:
                    y, last = y + v['rangs'][last][0] + GAP, i
                path = os.path.join(shots, '%s-%d_%s.png' % (n, k, name))
                scene = 'fond' not in p and any(q in p for q in ('main', 'bouclier', 'porte', 'sol'))
                sheet.paste(Image.open(path).convert('RGB').resize((wide, high), Image.LANCZOS) if scene else laid(path, (wide, high)), (x, y))
            y += v['rangs'][last][0] + GAP
            continue
        whole = ['entier'] + (['entier2'] if 'autre' in {**v, **one.get('vues', {})} else [])
        for q, view in enumerate(whole):
            wide = (WIDE - GAP * (len(whole) - 1)) // len(whole)
            sheet.paste(laid(os.path.join(shots, '%s-%d_%s.png' % (n, k, view)), (WIDE // len(whole), tall)).crop((0, 0, wide, tall)), (q * (wide + GAP), y))
        y += tall + GAP
        views = ['pres%d' % (q + 1) for q in range(len(one.get('vues', {}).get('pres', v['pres'])))] + ['main']
        for q, view in enumerate(views):
            path = os.path.join(shots, '%s-%d_%s.png' % (n, k, view))
            at = (q * (CELL + GAP), y)
            if view == 'main':
                sheet.paste(Image.open(path).convert('RGB').resize((CELL, CELL), Image.LANCZOS), at)
            else:
                sheet.paste(laid(path, (CELL, CELL)), at)
        y += CELL + GAP
    os.makedirs(dest, exist_ok=True)
    path = os.path.join(dest, '%s-choix.jpg' % n)
    sheet.save(path, quality=90)
    print(path, sheet.size)
    return path


def main(argv):
    sys.path.insert(0, HERE)
    choices = [int(k) for k in argv[4].split(',')] if len(argv) > 4 and argv[4][0].isdigit() else [1, 2, 3]
    scale = 1 if 'brouillon' in argv else 2
    mod = importlib.import_module(argv[1])
    models, dest = os.path.abspath(argv[2]), os.path.abspath(argv[3])
    shots = os.path.join(models, 'photos')
    os.makedirs(shots, exist_ok=True)
    shoot(plan(mod, models, shots, choices, scale), shots)
    board(mod, shots, dest, choices)


if __name__ == '__main__':
    main(sys.argv)
