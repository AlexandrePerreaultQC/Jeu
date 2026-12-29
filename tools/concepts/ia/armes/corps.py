"""Le corps d'essai des armures proposées (67 à 72) : un homme en tunique de laine, aux articulations du jeu, bâti avec
la bibliothèque des habitants. Il n'est pas une proposition : le corps du joueur est l'élément 73.
python corps.py <dossier> [brouillon] [bas]   (bas : en chaussettes, pour essayer des bottes) ; écrit corps.glb, corps.png, corps.json, et surfaces.pkl : les volumes de ce qu'il
porte, où les armures se posent (Mannequin)."""
import os
import pickle
import sys
from types import SimpleNamespace

sys.path[:0] = [os.path.dirname(os.path.abspath(__file__))]
from forge import *  # noqa: F401,F403
import arsenal as W  # noqa: E402
import chaussures as C  # noqa: E402
import coiffes as Q  # noqa: E402
import visage as V  # noqa: E402

FACE = {'age': 0.34, 'fat': -0.05, 'jaw': 2.5, 'chin': 1.0, 'chin_wide': 14, 'nose': 1.02, 'hump': 0.8, 'brow': 1.12, 'frown': 0.20, 'cheekbone': 1.12, 'smile': 0.02, 'squint': 0.12, 'mouth': 25, 'neck': 1.06, 'fold': 0.30, 'bag': 0.25}
BRUN = ((52, 38, 28), (92, 68, 48), (134, 104, 74))


def bati(out, draft, bas=False):
    h = B.Habitant('corps', {'muscle': 0.50, 'fat': 0.0, 'shoulders': 12, 'limb': 1.0}, FACE, 'mat', 301, draft)
    hd = h.head
    h.visage(red=0.6, tired=0.15, dirt=0.08, beard=0.8, beard_color=(78, 58, 44), brows=(62, 46, 34), brow_size=1.25, look=(0.0, 0.0), eyes=dict(iris=((86, 104, 112), (48, 60, 68), (118, 112, 88)), red=0.12))
    Q.beard(h, 'barbe', BRUN, thick=5, edge=[-74, -66, -60, -46, -30, -10], length=0.022, gap=0.0118, size=0.0088, low=-122, mustache=1.0, droop=0.5, lips=(12.5, 16.5), seed=6, tris=520)
    avant = list(h.pieces['tete'])
    Q.hair(h, 'cheveux', BRUN, line=[(-120, -108), (-60, -100), (-10, -66), (14, -24), (34, 30), (56, 46), (90, 54)], thick=8, length=0.056, gap=0.0145, size=0.0105, curl=0.004, sway=0.5, gravity=0.30, tris=900)
    h.pieces['cheveux'] = [ob for ob in h.pieces['tete'] if ob not in avant]
    h.pieces['tete'] = avant
    h.hands('poing', 'poing', bar=0.0145, bar_left=0.0130, red=0.7, veins=0.4, dirt=0.15)

    tunique = h.wear(1.500, 0.610, belt=(0.960, 0.022), neck=E.neckline(-0.030, 0.012), fabric='laine', ease=0.09, stretch=1.02, flare=0.095, m=132, seed=302)
    h.garment(tunique, 'laine_tunique', (1500, 1600), 0.965, 'tunique', hem=0.016, collar=0.014, hem_mat='laine_galon', collar_mat='laine_galon')
    h.tuck(tunique)
    manche = h.arm_cloth((0.080, 0.075, 0.069, 0.063, 0.047), 'laine', to=-0.455, ease=0.09, stretch=1.08, seed=33)
    serre = W.cinch(manche, -0.070, -0.196, 0.0540, 0.0420, EL)
    h.sleeve(manche, 'laine_tunique', (820, 620), cuff=0.016, cuff_mat='laine_galon')
    braie = h.leg_cloth((0.094, 0.089, 0.080, 0.073, 0.060), 'laine', to=-0.578 if bas else -0.640, ease=0.10, stretch=1.08)
    h.trousers(braie, 'laine_braie', (420, 460), cuff=0.0)
    if bas:
        f = C.field('botte', 0.200, step=0.0021 * h.step)
        C.foot_sock(h, 'laine_bas', 0.0350, instep=False)
        C.foot_sock(h, 'laine_bas', 0.0350, 'tibia_d', instep=False)
    else:
        f = C.shoe(h, 'cuir_botte', 'botte', 0.200, (860, 440), width=1.00, loose=0.003, cuff=0.0, heel=0.006)
        C.laces(h, f, 'lacet', count=4)
    env = h.envelope([tunique])
    h.belt(env, 0.960, 0.036, 'cuir_ceinture', buckle={'mat': 'metal_boucle', 'x': 0.0}, thick=0.0055)

    h.recipes['laine_tunique'] = lambda t: Mt.cloth(t, (92, 90, 84), (70, 68, 64), 'serge', 0.0030, wear=0.45, dirt=0.30, dirt_at=Mt.low(0.60, 0.80), nap=0.4, seed=303)
    h.recipes['laine_galon'] = lambda t: Mt.cloth(t, (58, 56, 54), (44, 42, 42), 'serge', 0.0026, wear=0.4, seed=304)
    h.recipes['laine_braie'] = lambda t: Mt.cloth(t, (62, 56, 50), (48, 44, 40), 'serge', 0.0030, wear=0.5, dirt=0.4, seed=305)
    h.recipes['laine_bas'] = lambda t: Mt.cloth(t, (70, 66, 60), (54, 50, 46), 'serge', 0.0026, wear=0.5, dirt=0.4, seed=306)
    h.recipes['cuir_botte'] = lambda t: Mt.boot(t, (42, 32, 26), (92, 68, 48), 4, mud=0.35, ground=C.GROUND)
    h.recipes['cuir_ceinture'] = lambda t: Mt.leather(t, (48, 34, 25), (100, 70, 46), 0.036, stitch=0.0, seed=8)
    h.recipes['metal_boucle'] = lambda t: Mt.metal(t, (92, 88, 82), (176, 170, 160), 11, polish=0.55, amount=0.25)
    h.cord_swatch('lacet', (48, 36, 28), (116, 88, 60))
    pickle.dump({'env': (env.ax, env.d), 'manche': (np.asarray(manche.axis, float), np.asarray(manche.P, float)), 'braie': (np.asarray(braie.axis, float), np.asarray(braie.P, float)),
                 'botte': (f.ax, f.d), 'corps': (hd.field.ax, hd.field.d), 'face': (h.face, h.b, float(hd.scale))}, open(os.path.join(os.path.dirname(out), 'surfaces.pkl'), 'wb'), protocol=4)
    h.finish(out, "Corps d'essai", '')


class Volume(L.Field):
    """Un volume déjà rempli, relu."""

    def __init__(self, ax, d):
        self.ax, self.d = ax, d


class Mannequin:
    """Ce que porte le corps d'essai, pour y poser une armure. env : buste et tunique (repère du modèle) ; bras, tibia,
    cuisse(y, angle, écart) : la surface des manches (repère de l'épaule), des chausses (genou ; hanche) ; manche : les
    points de la manche (rang, colonne, 3) ; tete : son volume ; hd : le repère de la tête en mm (hd.at(x, y, avant), hd.local)."""

    def __init__(self, path):
        q = pickle.load(open(path, 'rb'))
        self.env, self.tete, self.botte = Volume(*q['env']), Volume(*q['corps']), Volume(*q['botte'])
        cloth = lambda k: SimpleNamespace(axis=q[k][0], P=q[k][1])
        self.manche = q['manche'][1]
        self.bras, self.cuisse, self.tibia = W.on_cloth(cloth('manche'), 0.0), W.on_cloth(cloth('braie'), 0.0), W.on_cloth(cloth('braie'), KN)
        self.hd = Repere(q['face'][2])


class Repere:
    """Le repère de la tête : x vers sa droite, y vers le haut, f vers l'avant, en mm, l'origine entre les yeux."""

    def __init__(self, scale, origin=(0.0, 1.668, 0.012)):
        self.scale, self.origin = scale, np.asarray(origin, float)

    def at(self, x, y, f):
        return self.origin + np.array([x, y, -f], float) / 1000 * self.scale

    def pts(self, points):
        p = np.asarray(points, float).reshape(-1, 3)
        return self.origin + p * [1, 1, -1] / 1000 * self.scale

    def local(self, P_):
        q = (np.asarray(P_, float) - self.origin) / self.scale * 1000
        return q[:, 0], q[:, 1], -q[:, 2]


if __name__ == '__main__':
    os.makedirs(sys.argv[1], exist_ok=True)
    bati(os.path.join(sys.argv[1], 'corps'), 'brouillon' in sys.argv, 'bas' in sys.argv)
