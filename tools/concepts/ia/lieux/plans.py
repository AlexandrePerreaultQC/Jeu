"""Écrit les plans des villages côtiers que lit le jeu (src/world/coast_layouts.gd), d'après les .json de jeu.py.

    python plans.py <dossier des .json> <fichier .gd>
"""
import json
import os
import sys

NAMES = ('coques', 'baleine')
HEAD = '''extends RefCounted
## Plans des villages côtiers, tirés de leurs modèles. ÉCRIT PAR tools/concepts/ia/lieux/plans.py : ne pas modifier
## à la main, refaire le modèle (jeu.py) puis relancer plans.py. Ce qui se règle est dans coast_catalog.gd.
##
## Repère : le milieu du village en (0, 0), la mer vers +z ; mètres et degrés, hauteurs au-dessus de la mer.
## grid    : premier point (x0, z0), nombre de points en largeur et en profondeur, tous les 4 m
## heights : le relief, en centimètres ; roads : la distance au milieu du chemin, en décimètres
## homes   : maisons où l'on entre [sorte (home_catalog.gd), x, z, cap, taille]
## solids  : ce qui arrête, déjà dessiné par le modèle [x, z, cap, taille, bas]
## trees   : arbres plantés [sorte, x, z, cap, échelle] ; lanes : les chemins ; well : le puits

'''


def num(v, digits=2):
    s = ('%.*f' % (digits, v)).rstrip('0')
    s = s + '0' if s.endswith('.') else s
    return '0.0' if s == '-0.0' else s


def vec(*v):
    return 'Vector%d(%s)' % (len(v), ', '.join(num(a) for a in v))


def wrap(items, indent='\t\t\t', width=150):
    out, line = [], indent
    for item in items:
        if len(line) + len(item) + 2 > width:
            out.append(line.rstrip())
            line = indent
        line += item + ', '
    return '\n'.join(out + [line.rstrip()])


def village(j):
    cx, cz = j['centre']
    grid = j['grid']
    at = lambda q: (q['x'] - cx, q['z'] - cz)
    out = ['\t\t"grid": {"x0": %d, "z0": %d, "wide": %d, "deep": %d},' % (grid['x0'] - cx, grid['z0'] - cz, grid['wide'], grid['deep'])]
    out.append('\t\t"well": %s,' % vec(j['well'][0] - cx, j['well'][1] - cz))
    out.append('\t\t"lanes": [\n' + '\n'.join('\t\t\t[%s],' % ', '.join(vec(a - cx, b - cz) for a, b in lane) for lane in j['lanes']) + '\n\t\t],')
    out.append('\t\t"homes": [\n' + '\n'.join('\t\t\t["%s", %s, %s, %s, %s],' % (
        h['kind'] + ('_bare' if h.get('plain') else ''), num(at(h)[0]), num(at(h)[1]), num(h['yaw'], 1), vec(*h['size'])) for h in j['homes']) + '\n\t\t],')
    out.append('\t\t"solids": [\n' + wrap('[%s, %s, %s, %s, %s]' % (
        num(at(s)[0]), num(at(s)[1]), num(s['yaw'], 1), vec(*s['size']), num(s['y'])) for s in j['solids']) + '\n\t\t],')
    out.append('\t\t"trees": [\n' + wrap('["%s", %s, %s, %s, %s]' % (t[0], num(t[1] - cx), num(t[2] - cz), '%d.0' % round(t[3]), num(t[4])) for t in j['trees']) + '\n\t\t],')
    out.append('\t\t"heights": [\n' + wrap(str(round(v * 100)) for v in grid['h']) + '\n\t\t],')
    out.append('\t\t"roads": [\n' + wrap(str(round(v * 10)) for v in grid['road']) + '\n\t\t],')
    return '\n'.join(out)


def main(folder, path):
    text = HEAD + 'const LAYOUTS := {\n'
    for name in NAMES:
        text += '\t"%s": {\n%s\n\t},\n' % (name, village(json.load(open(os.path.join(folder, name + '.json')))))
    open(path, 'w').write(text + '}\n')


if __name__ == '__main__':
    main(*sys.argv[1:])
