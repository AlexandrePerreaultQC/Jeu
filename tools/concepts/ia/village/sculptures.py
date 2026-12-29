"""Petites sculptures du décor (têtes de dragon, de loup, corbeau perché, queue de baleine) : taillées une fois dans un volume,
allégées, puis gardées en réserve ; atelier.py les pose à la taille et à la place voulues.

Repère : x vers l'avant (le museau), y en haut, z sur le côté ; à l'échelle 1, une tête mesure 7 à 8 cm.
"""
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
RESERVE = os.environ.get('SCULPTURES', '/tmp/sculptures')


def _forge():
    sys.path.insert(0, os.path.join(HERE, '../armes'))
    import forge
    return forge


def _dragon(f, g):
    f.drake(g, (0, 0, 0), (1, 0, 0), (0, 0, 1), (0, 1, 0), 1.0, 0.050)


def _loup(f, g):
    f.loup(g, (0, 0, 0), (1, 0, 0), (0, 0, 1), (0, 1, 0), 1.0, 0.040)


def _corbeau(f, g):
    """Un corbeau posé, ailes repliées, la tête un peu tournée : 12 cm du bec à la queue, les pattes en y = 0."""
    Z = (0.0, 0.0, 1.0)
    g.path([(-0.030, 0.034, 0), (0.000, 0.040, 0), (0.024, 0.054, 0)], [0.0150, 0.0215, 0.0165], 0.008, 20)
    g.path([(0.022, 0.052, 0), (0.034, 0.071, 0), (0.038, 0.080, 0)], [0.0145, 0.0125, 0.0118], 0.008, 14)
    g.ell((0.040, 0.0815, 0.001), (0.0138, 0.0118, 0.0112), 0.005)
    g.path([(0.049, 0.0815, 0.001), (0.062, 0.0800, 0.002), (0.0735, 0.0735, 0.003)], [0.0070, 0.0052, 0.0012], 0.0022, 14, flat=(Z, 0.72))
    g.path([(0.049, 0.0765, 0.001), (0.060, 0.0745, 0.002), (0.0680, 0.0722, 0.003)], [0.0042, 0.0030, 0.0010], 0.0014, 12, flat=(Z, 0.72))
    for s in (-1, 1):
        g.ell((0.0465, 0.0845, 0.001 + s * 0.0098), (0.0030, 0.0030, 0.0022), 0.0006)
        g.path([(0.018, 0.056, s * 0.0135), (-0.006, 0.047, s * 0.0205), (-0.040, 0.033, s * 0.0140), (-0.068, 0.023, s * 0.0050)], [0.0100, 0.0135, 0.0095, 0.0020], 0.0030, 26, flat=((0.0, 0.25, float(s)), 0.40))
        for k in range(4):                                                                          # les rémiges, en escalier
            y = 0.040 - 0.0062 * k
            g.path([(-0.010, y + 0.006, s * 0.0215), (-0.036, y - 0.002, s * 0.0185), (-0.060 - 0.004 * (3 - k), y - 0.0105 + 0.0016 * k, s * 0.0085)], [0.0040, 0.0036, 0.0010], 0.0010, 18, flat=((0.0, 0.25, float(s)), 0.55))
        g.path([(0.004, 0.026, s * 0.0085), (0.007, 0.010, s * 0.0100), (0.008, 0.001, s * 0.0100)], [0.0062, 0.0024, 0.0022], 0.0020, 12)
        for a in (-26, 6, 38, 180):
            q = math.radians(a)
            g.path([(0.008, 0.002, s * 0.0100), (0.008 + 0.0085 * math.cos(q), 0.0024, s * 0.0100 + 0.0085 * math.sin(q) * s), (0.008 + 0.0135 * math.cos(q), 0.0005, s * 0.0100 + 0.0135 * math.sin(q) * s)], [0.0020, 0.0019, 0.0006], 0.0008, 8)
    g.path([(-0.026, 0.030, 0), (-0.062, 0.020, 0), (-0.094, 0.012, 0)], [0.0100, 0.0125, 0.0120], 0.004, 18, flat=((0.10, 1.0, 0.0), 0.30))
    for k in range(5):                                                                              # le jabot en bataille
        g.path([(0.030, 0.066 - 0.0046 * k, 0.004 * ((k % 2) * 2 - 1)), (0.0395, 0.0585 - 0.0050 * k, 0.005 * ((k % 2) * 2 - 1))], [0.0044, 0.0008], 0.0010, 10)


def _queue(f, g):
    """Une queue de baleine dressée : le pied en y = 0, 12 cm de haut, 15 cm d'envergure sur z."""
    X = (1.0, 0.0, 0.0)
    g.path([(0, -0.004, 0), (0, 0.030, 0), (0, 0.066, 0), (0, 0.082, 0)], [0.0190, 0.0155, 0.0110, 0.0130], 0.004, 20)
    for s in (-1, 1):
        g.path([(0, 0.074, s * 0.004), (0.002, 0.092, s * 0.026), (0.006, 0.107, s * 0.052), (0.012, 0.104, s * 0.076)], [0.0150, 0.0185, 0.0130, 0.0016], 0.0050, 28, flat=(X, 0.42))
        g.path([(0.004, 0.081, s * 0.012), (0.007, 0.098, s * 0.040), (0.011, 0.103, s * 0.066)], [0.0022, 0.0020, 0.0008], 0.0020, 22)
    g.path([(-0.010, 0.124, 0), (0.0, 0.104, 0), (0.010, 0.124, 0)], [0.0062, 0.0040, 0.0062], 0.0030, 10, op='cut')


# nom : (sculpteur, coin bas, coin haut, pas)
VOLUMES = {'dragon': (_dragon, (-0.060, -0.042, -0.030), (0.072, 0.040, 0.030), 0.00105),
           'loup': (_loup, (-0.052, -0.046, -0.036), (0.066, 0.052, 0.036), 0.00115),
           'corbeau': (_corbeau, (-0.112, -0.006, -0.036), (0.084, 0.104, 0.036), 0.00115),
           'queue': (_queue, (-0.030, -0.010, -0.086), (0.030, 0.134, 0.086), 0.00125)}


def tailler(nom, triangles):
    """Rend (sommets, triangles, normales, clarté) d'une sculpture allégée ; clarté : creux sombres, bosses claires."""
    import numpy as np
    f = _forge()
    fn, lo, hi, pas = VOLUMES[nom]
    g = f.volume(lo, hi, pas)
    fn(f, g)
    ob = g.object(nom, 'bois', triangles)
    mesh = ob.data
    mesh.calc_loop_triangles()
    v = np.array([(p.co.x, p.co.z, -p.co.y) for p in mesh.vertices], float)                          # Blender a z en haut
    if np.abs(g.value(v)).max() > 4 * pas:
        raise ValueError('%s : la maille a quitté le volume' % nom)
    t = np.array([tuple(q.vertices) for q in mesh.loop_triangles], int)
    dedans = np.sum(np.cross(v[t[:, 1]] - v[t[:, 0]], v[t[:, 2]] - v[t[:, 0]]) * g.normal(v[t].mean(1), 0.002), 1) < 0
    t[dedans] = t[dedans][:, ::-1]
    n = g.normal(v, 0.0016)
    c = np.clip(g.curvature(v, 0.0022) * 0.0022, -1, 1)
    return v, t, n, np.clip(1.0 + np.where(c < 0, 1.55 * c, 0.75 * c), 0.30, 1.40)


def prendre(nom, triangles):
    import numpy as np
    path = os.path.join(RESERVE, '%s-%d.npz' % (nom, triangles))
    if not os.path.exists(path):
        os.makedirs(RESERVE, exist_ok=True)
        v, t, n, c = tailler(nom, triangles)
        np.savez(path + '.tmp.npz', v=v, t=t, n=n, c=c)
        os.replace(path + '.tmp.npz', path)
    d = np.load(path)
    return d['v'], d['t'], d['n'], d['c']


if __name__ == '__main__':
    for nom in sys.argv[2:] or VOLUMES:
        v, t, n, c = prendre(nom, int(sys.argv[1]))
        print(nom, len(v), len(t), v.min(0).round(3), v.max(0).round(3), c.min().round(2), c.max().round(2))
