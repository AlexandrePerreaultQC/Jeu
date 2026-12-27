"""Têtes humaines sculptées : un seul patron (crâne, arcades, paupières, nez à narines, lèvres,
oreilles, cou) réglé par des traits nommés, pour donner à chacun un vrai visage.

Repère local de la tête (Local) : x à droite du modèle, y en haut, f devant, en mètres d'un homme
réel ; ECHELLE l'agrandit un peu, comme les têtes du jeu. Les yeux sont à y = 0.
"""
import math

import numpy as np

import opus_anatomie as A
import opus_atours as K
import opus_lib as L
import opus_matieres as M
import opus_peinture as T
from atelier import STEP

F = np.float32
ORIGIN = (0.0, 1.632, 0.004)

# Les traits d'un visage ordinaire ; chaque personnage ne donne que ceux qui changent.
TRAITS = dict(
    femme=False, echelle=1.14, largeur=1.0, longueur=1.0,
    machoire=1.0, menton=1.0, galoche=0.0,          # largeur de mâchoire, taille et avancée du menton
    pommettes=1.0, joues=0.0,                       # joues : creuses (< 0) ou pleines (> 0)
    arcade=1.0, front=0.0,                          # saillie des arcades ; front fuyant (> 0)
    nez=1.0, nez_large=1.0, bosse=0.0, crochu=0.0, casse=0.0,
    oeil=0.97, ecart=1.0, ouvert=0.41, pente=0.02, tombe=0.10, poches=0.35, froncement=0.0,
    levres=1.0, bouche=1.0, sourire=0.0, bee=0.0,   # sourire (> 0) ou moue (< 0) ; bouche entrouverte
    oreilles=1.0, rides=0.35, cou=1.0, gras=0.0, regard=(0.05, -0.05),
)


class Visage:
    """Volume de la tête et du cou, avec ses repères : yeux, sourcils, bouche, mâchoire..."""

    def __init__(self, step=0.0015, grow=0.0, **traits):
        t = dict(TRAITS)
        unknown = set(traits) - set(t)
        if unknown:
            raise ValueError('traits inconnus : %s' % unknown)
        t.update(traits)
        self.t = t
        s = t['echelle']
        fine, wide = step * STEP, 0.0040 * STEP
        g = 0.150 + grow
        o = ORIGIN
        self.f = f = L.Field(L.ticks(-g, g, wide, (-0.086 * s, 0.086 * s, fine)),
                             L.ticks(o[1] - 0.235, o[1] + 0.185 + grow, wide, (o[1] - 0.122 * s, o[1] + 0.046 * s, fine)),
                             L.ticks(o[2] - 0.185 - grow, o[2] + 0.150 + grow, wide, (o[2] - 0.140 * s, o[2] - 0.030 * s, fine)))
        self.hd = hd = A.Local(f, o, 0.0, s)
        self._bones(hd, t)
        self._eyes(hd, t)
        self._nose(hd, t)
        self._mouth(hd, t)
        self._ears(hd, t)
        self._neck(hd, t)
        self._lines(hd, t)

    # --- sculpture ---------------------------------------------------------------

    def _bones(self, h, t):
        w, lg = t['largeur'], t['longueur']
        fem = 1.0 if t['femme'] else 0.0
        low = lambda y: y * lg
        # crâne : boîte ronde, front, occiput, côtés jusqu'aux oreilles
        h.ell((0, 0.039, -0.006), (0.0740 * w, 0.0670, 0.0930), 0.010)
        h.ell((0, 0.026, -0.045), (0.0660 * w, 0.0560, 0.0555), 0.020)
        h.ell((0, -0.004, -0.012), (0.0705 * w, 0.0560, 0.0620), 0.024)
        h.ell((0, 0.044, 0.048 - 0.006 * t['front']), (0.0585 * w, 0.0470, 0.0455), 0.022)
        # masse du visage, puis mâchoire en fer à cheval et menton
        h.ell((0, low(-0.034), 0.042), (0.0560 * w * (0.95 if fem else 1.0), 0.0700 * lg, 0.0490), 0.020)
        j = t['machoire'] * (0.86 if fem else 1.0) * w
        h.path([(-0.0500 * j, low(-0.024), -0.004), (-0.0455 * j, low(-0.066), 0.010), (-0.0325 * j, low(-0.0935), 0.050), (0, low(-0.1005), 0.0745),
                (0.0325 * j, low(-0.0935), 0.050), (0.0455 * j, low(-0.066), 0.010), (0.0500 * j, low(-0.024), -0.004)],
               [0.0125, 0.0140, 0.0145, 0.0150, 0.0145, 0.0140, 0.0125], 0.020, 34)
        h.ell((0.0445 * j, low(-0.0470), 0.0230), (0.0140, 0.0370 * lg, 0.0270), 0.020, both=True)                          # masséter
        h.ell((0, low(-0.0950), 0.0330), (0.0300 * j, 0.0190, 0.0420), 0.022)                                             # dessous du menton
        m = t['menton'] * (0.84 if fem else 1.0)
        h.ell((0, low(-0.1000), 0.0840 + 0.010 * t['galoche']), (0.0195 * m, 0.0145 * m, 0.0145), 0.014)
        h.ell((0.0080 * m, low(-0.1030), 0.0915 + 0.010 * t['galoche']), (0.0090 * m, 0.0078 * m, 0.0065), 0.009, both=True)
        # pommettes et arcades des joues, puis joues pleines ou creuses
        p = t['pommettes']
        h.ell((0.0455 * w, low(-0.0240), 0.0590), (0.0185, 0.0125, 0.0225), 0.020, (0.0, 0.62, 0.20), both=True)
        h.ell((0.0530 * w, low(-0.0165), 0.0330), (0.0105 + 0.003 * p, 0.0100, 0.0330), 0.020, (0.05, 0.20, 0.08), both=True)
        h.ell((0.0320, low(-0.0215), 0.0690), (0.0200, 0.0110, 0.0190), 0.014, (0.0, 0.35, 0.10), both=True)                # sous l'œil
        if p > 1:
            h.ell((0.0480 * w, low(-0.0240), 0.0665), (0.0105 * p, 0.0085, 0.0100 * p), 0.018, (0.0, 0.6, 0.2), both=True)
        full = 0.012 + 0.0095 * max(t['joues'], -0.9) + (0.003 if fem else 0)
        h.ell((0.0340 * w, low(-0.0560), 0.0600), (0.0200, 0.0280, 0.0150 + full), 0.020, (0, 0.35, 0), both=True)
        if t['joues'] < 0:
            h.ell((0.0620 * w, low(-0.0540), 0.0600), (0.0140, 0.0210, 0.0210), 0.030, (0, 0.35, 0.1), 'cut', both=True)
        h.ell((0.0890 * w, 0.0230, 0.0560), (0.0180, 0.0300, 0.0300), 0.028, None, 'cut', both=True)                        # tempes
        # arcades : fortes chez l'homme, douces chez la femme
        a = t['arcade'] * (0.45 if fem else 1.0)
        rise = 0.004 * t['froncement']
        h.path([(-0.0530 * w, 0.0090, 0.0640), (-0.0375, 0.0190, 0.0830), (-0.0190, 0.0165 - rise, 0.0930), (0, 0.0130 - rise, 0.0940), (0.0190, 0.0165 - rise, 0.0930), (0.0375, 0.0190, 0.0830), (0.0530 * w, 0.0090, 0.0640)],
               [0.0050, 0.0060 + 0.0016 * a, 0.0064 + 0.0020 * a, 0.0060 + 0.0014 * a, 0.0064 + 0.0020 * a, 0.0060 + 0.0016 * a, 0.0050], 0.014, 34)
        if t['gras']:
            g = t['gras']
            h.path([(-0.046, low(-0.080), 0.018), (-0.028, low(-0.112), 0.046), (0, low(-0.120), 0.060), (0.028, low(-0.112), 0.046), (0.046, low(-0.080), 0.018)], [0.016 * g, 0.021 * g, 0.022 * g, 0.021 * g, 0.016 * g], 0.022, 26)
            h.ell((0.046 * w, low(-0.060), 0.034), (0.020 * g, 0.026 * g, 0.030 * g), 0.024, both=True)

    def _eyes(self, h, t):
        r = 0.0128 * t['oeil'] * (1.06 if t['femme'] else 1.0)
        x, f0 = 0.0322 * t['ecart'], 0.0750
        self.eye = (x, 0.0, f0, r)
        h.ell((x - 0.0010, 0.0015, 0.0990), (0.0200, 0.0115, 0.0130), 0.012, (0, 0.10, -0.06), 'cut', both=True)   # orbites
        h.ell((0.0145, -0.0015, 0.1010), (0.0060, 0.0095, 0.0105), 0.009, None, 'cut', both=True)                    # coin interne
        slant, wide, tall, drop = t['pente'], 1.08, t['ouvert'], t['tombe']
        lid = 0.0030
        h.ell((x, 0.0, f0), (r + lid * 0.9, r + lid * 0.7, r + lid * 0.72), 0.011, both=True)
        h.ell((x, -r * drop, f0 + r * 0.95), (r * wide, r * tall, r * 0.85), 0.0025, (0, 0, slant), 'cut', both=True)
        h.ell((x, 0.0, f0), (r + 0.0010,) * 3, 0.0015, None, 'cut', both=True)
        up, low = [], []
        for k in range(9):
            a = math.pi * k / 8
            px, py = math.cos(a) * r * wide, math.sin(a) * r * tall * 1.16
            for sign, out in ((1, up), (-1, low)):
                qx = px * math.cos(slant) - sign * py * math.sin(slant)
                qy = px * math.sin(slant) + sign * py * math.cos(slant) - r * drop
                qf = math.sqrt(max((r + lid * (0.62 if sign > 0 else 0.40)) ** 2 - qx * qx - qy * qy, 1e-5))
                out.append((x + qx, qy, f0 + qf))
        h.path(up, [lid * 0.30, lid * 0.66, lid * 0.78, lid * 0.68, lid * 0.30], 0.0045, 18, both=True)
        h.path(low, [lid * 0.25, lid * 0.44, lid * 0.50, lid * 0.44, lid * 0.25], 0.0050, 18, both=True)
        # pli de la paupière du haut, et poche dessous
        h.stroke([(x - 0.0135, 0.0060, 0.0920), (x - 0.004, 0.0108, 0.0945), (x + 0.0080, 0.0100, 0.0890), (x + 0.0160, 0.0035, 0.0800)], 0.0028, 0.0021, 0.0004, 0.6, both=True)
        b = t['poches']
        if b:
            h.stroke([(x - 0.0135, -0.0085, 0.0900), (x - 0.002, -0.0150, 0.0905), (x + 0.0110, -0.0130, 0.0835)], 0.0044, 0.0015 * b, 0.0009 * b, 0.75, both=True)
        self.lash = [(px, py, pf + 0.0014) for px, py, pf in up]

    def _nose(self, h, t):
        n, w, c = t['nez'], t['nez_large'] * (0.88 if t['femme'] else 1.0), 0.0050 * t['casse']
        hook, hump = t['crochu'], t['bosse']
        out = lambda f: 0.0900 + (f - 0.0900) * n
        tip_y, tip_f = -0.0405 - 0.0055 * hook, out(0.1165 + 0.001 * hook)
        h.path([(0, 0.0095, 0.0915), (0.3 * c, -0.0030, out(0.0965 + 0.002 * hump)), (c, -0.0150, out(0.1035 + 0.0050 * hump)), (0.6 * c, -0.0270, out(0.1100 + 0.0022 * hump)), (0, tip_y + 0.003, tip_f)],
               [0.0062, 0.0062 * w, 0.0070 * w, 0.0080 * w, 0.0092 * w], 0.0075, 30)
        h.ell((0, -0.0300, out(0.0930)), (0.0140 * w, 0.0190, 0.0130), 0.010)                                          # pyramide
        h.ell((0, tip_y, tip_f), (0.0098 * w, 0.0088, 0.0095), 0.006)                                                     # bout
        h.ell((0.0128 * w, -0.0445, out(0.1025)), (0.0068 * w, 0.0074, 0.0100), 0.0050, (0.10, 0.25, 0.12), both=True)     # ailes
        h.ell((0, -0.0490, out(0.1045)), (0.0036, 0.0050, 0.0105), 0.004)                                                 # cloison
        h.path([(0.0062 * w, -0.0550, out(0.1095)), (0.0076 * w, -0.0490, out(0.1040)), (0.0080 * w, -0.0445, out(0.0990))], [0.0034, 0.0037, 0.0026], 0.0018, 8, 'cut', both=True)
        h.stroke([(0.0165 * w, -0.0345, out(0.0975)), (0.0198 * w, -0.0430, out(0.0965)), (0.0180 * w, -0.0510, out(0.0945))], 0.0036, 0.0016, 0.0003, 0.7, both=True)
        self.nose = (0, tip_y, tip_f)

    def _face(self, x, y, out=0.0):
        """Le point du visage (repère local) vu de devant en (x, y), avancé de out."""
        p = self.f.cast(self.hd.at(x, y, 0.16), self.hd.R @ np.array([0, 0, 1.0]))
        f = float((self.hd.R.T @ (p - self.hd.o))[2]) / -self.hd.s
        return (x, y, f + out)

    def _mouth(self, h, t):
        w, l, s, o = t['bouche'], t['levres'] * (1.18 if t['femme'] else 1.0), 0.0045 * t['sourire'], t['bee']
        lg = t['longueur']
        y = -0.0735 * lg
        h.ell((0, y + 0.006, 0.0790), (0.0310, 0.0250, 0.0225), 0.018)                                                   # museau
        h.path([(0, -0.0560, 0.1080), (0, y + 0.0110, 0.1078)], [0.0022, 0.0030], 0.006, 8, 'cut')                        # sillon du nez
        self.mouth = y
        c, gap = 0.0255 * w, 0.0070 * o
        up = [(-c, s, -0.0008), (-0.0150 * w, 0.0034 + 0.3 * s, 0.0006), (-0.0055 * w, 0.0060, 0.0014), (0, 0.0049, 0.0010), (0.0055 * w, 0.0060, 0.0014), (0.0150 * w, 0.0034 + 0.3 * s, 0.0006), (c, s, -0.0008)]
        lo = [(-c, -0.0010 + s, -0.0008), (-0.0140 * w, -0.0052 - gap, 0.0002), (0, -0.0068 - gap, 0.0012), (0.0140 * w, -0.0052 - gap, 0.0002), (c, -0.0010 + s, -0.0008)]
        slit = [(-c * 1.02, 0.0002 + s, 0.0006), (-0.0130 * w, -0.0004 + 0.2 * s, 0.0034), (0, -0.0010, 0.0046), (0.0130 * w, -0.0004 + 0.2 * s, 0.0034), (c * 1.02, 0.0002 + s, 0.0006)]
        up, lo, slit = ([self._face(px, y + dy, df) for px, dy, df in line] for line in (up, lo, slit))
        h.path(up, [0.0006, 0.0019 * l, 0.0027 * l, 0.0025 * l, 0.0027 * l, 0.0019 * l, 0.0006], 0.0050, 34)
        h.path(lo, [0.0006, 0.0025 * l, 0.0035 * l, 0.0025 * l, 0.0006], 0.0050, 34)
        self.lips = [up, lo]
        if o:
            h.ell((0, y - 0.0010 - gap * 0.5, 0.0940), (0.0205 * w, 0.0018 + gap * 0.62, 0.0215), 0.0020, None, 'cut')
        self.slit = slit
        if not o:
            h.path(slit, [0.0004, 0.0009, 0.0011, 0.0009, 0.0004], 0.0014, 34, 'cut')
        h.stroke([(-0.0160, y - 0.0160, 0.0970), (0, y - 0.0180, 0.1000), (0.0160, y - 0.0160, 0.0970)], 0.0085, 0.0017, 0.0, 0.8)
        h.stroke([(c * 1.08, y + 0.0020 + s, 0.0860), (c * 1.16, y - 0.0025 + s, 0.0820), (c * 1.14, y - 0.0090, 0.0820)], 0.0042, 0.0005 + 0.0006 * t['rides'], 0.0, 0.8, both=True)

    def _ears(self, h, t):
        o, w = t['oreilles'], t['largeur']
        x = 0.0690 * w
        e = A.Local(self.f, self.hd.at(x, -0.0170, -0.0060), 0.0, t['echelle'], 0.40, -0.10)   # le pavillon s'ouvre vers l'arrière
        g = A.Local(self.f, self.hd.at(-x, -0.0170, -0.0060), 0.0, t['echelle'], -0.40, 0.10)
        for side, l in ((1, e), (-1, g)):
            X = lambda v: side * v
            l.ell((X(0.0010), 0.0, -0.0030), (0.0058, 0.0290 * o, 0.0165 * o), 0.0060)
            rim = [(X(0.0050 + 0.0022 * math.sin(a)), 0.0020 + 0.0268 * o * math.sin(a), -0.0035 - 0.0165 * o * math.cos(a + 0.12)) for a in np.linspace(-0.55, 4.05, 13)]
            rim = [(px, py, pf) for px, py, pf in rim]
            l.path(rim, [0.0022, 0.0029, 0.0032, 0.0033, 0.0033, 0.0032, 0.0031, 0.0030, 0.0029, 0.0027, 0.0025, 0.0022], 0.0022, 30)
            l.ell((X(0.0085), 0.0005, 0.0010), (0.0068, 0.0135 * o, 0.0075 * o), 0.0030, None, 'cut')
            l.path([(X(0.0052), 0.0170 * o, -0.0070), (X(0.0064), 0.0050, -0.0095), (X(0.0052), -0.0095, -0.0065)], [0.0020, 0.0025, 0.0024], 0.0022, 10)   # anthélix
            l.ell((X(0.0040), 0.0005, 0.0105), (0.0028, 0.0050, 0.0036), 0.0030)                                                                            # tragus
            l.ell((X(0.0020), -0.0275 * o, 0.0025), (0.0046, 0.0075 * o, 0.0070), 0.0050)                                                                   # lobe
        self.ear = (x, -0.0170, -0.0060)

    def _neck(self, h, t):
        c = t['cou'] * (0.84 if t['femme'] else 1.0)
        h.path([(0, -0.045, -0.018), (0, -0.105, -0.021), (0, -0.160, -0.030), (0, -0.205, -0.036)], [0.0480 * c, 0.0480 * c, 0.0530 * c, 0.0660 * c], 0.024, 14)
        h.path([(0.0560, -0.0460, -0.0230), (0.0400 * c, -0.1000, 0.0020), (0.0130, -0.1640, 0.0200)], [0.0090, 0.0095, 0.0070], 0.014, 14, both=True)
        if not t['femme']:
            h.ell((0, -0.1340, 0.0215 * c), (0.0100, 0.0135, 0.0095), 0.014)

    def _lines(self, h, t):
        r, fr = t['rides'], t['froncement']
        lg = t['longueur']
        soft = 0.35 if t['femme'] else 1.0
        deep = (0.0004 + 0.0018 * r) * soft
        h.stroke([(0.0190, -0.0390, 0.0960), (0.0268, -0.0540 * lg, 0.0890), (0.0310, -0.0720 * lg, 0.0800)], 0.0068, deep, 0.0007 * r * soft, 0.75, both=True)   # sillon des joues
        if r > 0.45:
            for k, y in enumerate((0.036, 0.047, 0.058)):
                h.stroke([(x * 0.040, y - 0.006 * x * x + 0.0012 * math.sin(5 * x + k), 0.09) for x in np.linspace(-1, 1, 9)], 0.0036, 0.0010 * r, 0.0004 * r, 0.8, wobble=0.0012, seed=k)
            for k in range(3):   # patte d'oie
                h.stroke([(0.0480, 0.0010 - 0.0035 * k, 0.0790), (0.0545, 0.0035 - 0.0070 * k, 0.0700), (0.0590, 0.0050 - 0.0100 * k, 0.0600)], 0.0028, 0.0009 * r, 0.0003 * r, 0.8, both=True)
            h.stroke([(0.0230, -0.0190, 0.0930), (0.0330, -0.0255, 0.0880), (0.0440, -0.0270, 0.0780)], 0.0044, 0.0009 * r, 0.0003, 0.8, both=True)
        if r > 0.6:
            for k in range(2):
                h.stroke([(0.0480, -0.0420 * lg - 0.004 * k, 0.0720), (0.0500 + 0.002 * k, -0.0600 * lg, 0.0640), (0.0460 + 0.003 * k, -0.0800 * lg, 0.0560)], 0.0046, 0.0012 * r, 0.0004, 0.8, both=True)
        f = max(fr, 0.6 * r)
        if f > 0.15:   # lion entre les sourcils
            h.stroke([(0.0062, 0.0070, 0.0975), (0.0078, 0.0160, 0.0990), (0.0068, 0.0250, 0.0960)], 0.0038, 0.0019 * f, 0.0006 * f, 0.7, both=True)
            h.stroke([(-0.0075, 0.0040, 0.0960), (0, 0.0058, 0.0985), (0.0075, 0.0040, 0.0960)], 0.0034, 0.0011 * f, 0.0004 * f, 0.7)

    # --- pièces ---------------------------------------------------------------------

    def skin(self, name='peau_tete', mat='chair', tris=5200, cut=1.440, detail=None):
        """La maille de la tête, plus serrée sur le visage ; cut : bas du cou."""
        o, s = np.array(ORIGIN), self.t['echelle']

        def weight(p):
            q = (p - o) / s
            face = (np.abs(q[:, 0]) < 0.062) & (q[:, 1] < 0.036) & (q[:, 1] > -0.120) & (q[:, 2] < -0.045)
            core = (np.abs(q[:, 0]) < 0.052) & (q[:, 1] < 0.026) & (q[:, 1] > -0.088) & (q[:, 2] < -0.070)
            ear = (np.abs(q[:, 0]) > 0.070) & (q[:, 1] < 0.022) & (q[:, 1] > -0.060) & (np.abs(q[:, 2] - 0.006) < 0.03)
            return np.where(core, 0.10, np.where(face, 0.22, np.where(ear, 0.30, 1.0)))
        ob = self.f.object(name, mat, tris, weight, factor=0.0012, detail=detail)
        L.cull(ob, lambda p: p[:, 1] < cut)
        return ob

    def eyes(self, bag, mat='oeil'):
        x, y, f, r = self.eye
        s = self.t['echelle']
        gx, gy = self.t['regard']
        for side in (-1, 1):
            A.eyeball(bag, mat, self.hd.at(side * x, y, f), np.array([side * 0.035 + gx, gy, -1.0]), r * s, rings=8, sides=18)

    def lashes(self, bag, mat='cil', thick=0.0011):
        s = self.t['echelle']
        for side in (-1, 1):
            P = [self.hd.at(side * x, y, f) for x, y, f in self.lash]
            L.tube(bag, mat, P, [thick * 0.3 * s, thick * s, thick * 1.3 * s, thick * s, thick * 0.3 * s], 4, n=9)

    def at(self, x, y, f):
        return self.hd.at(x, y, f)

    def on(self, points, n=0, offset=0.0):
        """Points locaux posés sur la peau (n : ligne lissée)."""
        P = [self.hd.at(*p) for p in points]
        return self.f.line(P, n, offset) if n else self.f.settle(P, offset)


def oeil(iris=(92, 116, 128), rim=(38, 48, 58), white=(172, 162, 152), tired=0.3):
    """Recette d'un œil humain : iris fibreux cerclé, pupille, reflet, ombre de la paupière."""
    iris, rim, white = (np.asarray(k, F) for k in (iris, rim, white))

    def paint(t):
        a, th = t.S, t.V * math.tau
        x, y = a * np.cos(th), a * np.sin(th)
        c = L.mix(white, white * np.array([0.93, 0.74, 0.68], F), L.step(0.33, 0.72, a) * (0.4 + 0.6 * tired))
        red = L.step(0.88, 0.97, L.ridges(np.stack([x * 6, y * 6, x * 0], 1).astype(F), 1.0, 2, 4)) * L.step(0.36, 0.60, a)
        c = L.mix(c, (176, 70, 56), red * (0.2 + 0.6 * tired))
        fib = L.gnoise(np.stack([np.cos(th) * 8, np.sin(th) * 8, a * 5], 1).astype(F), 5)
        ir = L.mix(iris * 1.05, iris * 0.58, L.step(0.10, 0.32, a + 0.05 * fib)) * (0.90 + 0.36 * fib)[:, None]
        ir = L.mix(ir, np.minimum(iris * 1.4 + 14, 255), L.step(0.09, 0.03, np.abs(a - 0.19)) * L.step(-0.1, 0.5, fib) * 0.4)
        c = L.mix(c, ir, L.step(0.335, 0.305, a))
        c = L.mix(c, rim, L.step(0.045, 0.0, np.abs(a - 0.316)) * 0.85)
        c = L.mix(c, (8, 7, 8), L.step(0.150, 0.122, a))
        c = c * (1 - 0.68 * L.step(0.04, 0.38, y))[:, None]
        c = c * (1 - 0.45 * L.step(0.36, 0.70, np.abs(x)))[:, None]
        shine = L.step(0.066, 0.040, np.sqrt((x + 0.10) ** 2 + (y - 0.11) ** 2))
        c = L.mix(c, (255, 252, 244), shine * 0.95)
        return L.mix(c, (190, 200, 210), L.step(0.07, 0.03, np.sqrt((x - 0.12) ** 2 + (y + 0.13) ** 2)) * 0.35), np.zeros(len(t), F)
    return paint


# --- Peau --------------------------------------------------------------------------

SKINS = {
    'claire': ((152, 102, 82), (202, 152, 126)), 'rose': ((156, 96, 80), (204, 144, 122)), 'halee': ((122, 84, 66), (176, 130, 104)),
    'tannee': ((102, 69, 53), (152, 110, 86)), 'pale': ((146, 112, 100), (194, 164, 148)), 'grise': ((112, 101, 94), (162, 148, 136)),
    'brune': ((72, 46, 34), (118, 79, 56)),
}


def chair(v, skin='claire', seed=0, stubble=0.0, stubble_color=(70, 62, 62), brow=(62, 42, 30), brow_thick=1.0, ruddy=1.0, dirt=0.25,
          dirt_color=(74, 58, 46), freckles=0.0, scars=(), extra=None, age=None, scalp=None, lips=1.0, eye_shadow=0.0, brow_line=None):
    """Peau d'un visage : plages chaudes et froides, joues et nez rougis, barbe naissante, sourcils
    peints poil à poil, pores, rides fines, crasse. scars : (points locaux, largeur) ;
    scalp : (couleur, fonction(points locaux) -> 0..1) pour les cheveux ras."""
    low, high = SKINS[skin] if isinstance(skin, str) else skin
    low, high = np.asarray(low, F), np.asarray(high, F)
    hd, t0 = v.hd, v.t
    age = t0['rides'] if age is None else age
    o, s = np.asarray(hd.o, F), F(t0['echelle'])
    lg = t0['longueur']
    x0, _, _, r0 = v.eye
    fem = t0['femme']
    fine = []
    for side in (-1, 1):
        for k in range(4):
            fine.append((v.on([(side * (0.048 + 0.001 * k), 0.002 - 0.0035 * k, 0.079), (side * 0.0545, 0.0045 - 0.0070 * k, 0.070), (side * 0.0600, 0.0060 - 0.0105 * k, 0.058)], 10), 0.0013, 0.0005 * (0.3 + age)))
        for k in range(3):
            fine.append((v.on([(side * 0.021, -0.0120 - 0.0035 * k, 0.092), (side * 0.032, -0.0165 - 0.0035 * k, 0.091), (side * 0.044, -0.0140 - 0.0040 * k, 0.081)], 10), 0.0013, 0.0005 * (0.3 + age)))
        for k in range(5 if age > 0.7 else 0):
            fine.append((v.on([(side * (0.006 + 0.005 * k), v.mouth + 0.0085, 0.104), (side * (0.0065 + 0.0052 * k), v.mouth + 0.0140, 0.101)], 5), 0.0009, 0.0003 * (0.2 + age)))
    for k in range(5 if age > 0.25 else 0):
        fine.append((v.on([(x * 0.042, 0.034 + 0.0058 * k - 0.006 * x * x + 0.001 * math.sin(4 * x + k * 2), 0.09) for x in np.linspace(-1, 1, 7)], 16), 0.0014, 0.0006 * (0.2 + age)))
    lines = brow_line or ([(0.0140, 0.0165, 0.0985), (0.0245, 0.0215, 0.0960), (0.0365, 0.0245, 0.0870), (0.0510, 0.0165, 0.0700)] if fem else [(0.0125, 0.0125, 0.0985), (0.0230, 0.0195, 0.0960), (0.0360, 0.0225, 0.0870), (0.0500, 0.0150, 0.0700)])
    lines = [np.array([(side * x, y - (0.0035 * t0['froncement'] if x < 0.03 else 0), f) for x, y, f in lines]) for side in (-1, 1)]
    brows = [np.asarray(L.spline(b, 14), F) for b in lines]
    lipl = [np.asarray(L.spline(b, 24), F) for b in v.lips]

    def spot(c, q, center, radii, color, power, soft=0.6):
        d = np.sqrt((((q - np.asarray(center, F)) / np.asarray(radii, F)) ** 2).sum(1))
        return L.mix(c, color, L.step(1.0, 1 - soft, d) * power)

    def paint(t):
        P = t.P
        q = (P - o) / s
        q = np.stack([q[:, 0], q[:, 1], -q[:, 2]], 1)  # repère local : x, y, f
        n1 = L.pmap(lambda p: L.fbm(p, 14, 4, seed + 1), P)
        n2 = L.pmap(lambda p: L.fbm(p, 36, 3, seed + 2), P)
        n3 = L.pmap(lambda p: L.fbm(p, 95, 2, seed + 3), P)
        c = L.mix(low, high, np.clip(0.62 + 0.42 * n1 + 0.22 * n2, 0, 1))
        # chaud sur le milieu du visage, froid vers la mâchoire et les tempes
        warm, cold = np.array([1.05, 0.90, 0.84], F), np.array([0.88, 0.93, 0.98], F)
        mid = L.step(0.075, 0.020, np.abs(q[:, 1] + 0.022)) * L.step(0.02, 0.08, q[:, 2])
        c = c * L.mix((1, 1, 1), warm, mid * 0.75 * ruddy)
        c = c * L.mix((1, 1, 1), cold, L.step(-0.065, -0.100, q[:, 1]) * 0.55 + L.step(0.050, 0.074, np.abs(q[:, 0])) * L.step(-0.02, 0.03, q[:, 1]) * 0.35)
        blush = np.array([176, 84, 68], F) * (0.55 + 0.45 * high / 226)
        for side in (-1, 1):
            c = spot(c, q, (side * 0.045, -0.034 * lg, 0.074), (0.032, 0.026, 0.042), blush, 0.27 * ruddy, 0.95)
            c = spot(c, q, (side * 0.080, -0.018, -0.008), (0.018, 0.040, 0.030), blush, 0.50 * ruddy)
            c = spot(c, q, (side * x0, 0.0005, 0.088), (0.0205, 0.0115, 0.022), blush * 0.62, 0.42 + 0.3 * eye_shadow)
            c = spot(c, q, (side * x0, -0.0120, 0.088), (0.0180, 0.0085, 0.020), np.array([112, 74, 78], F), 0.30 + 0.25 * t0['poches'])
            if eye_shadow:
                c = spot(c, q, (side * x0, 0.004, 0.090), (0.027, 0.018, 0.030), np.array([36, 30, 32], F), 0.85 * eye_shadow, 0.5)
        c = spot(c, q, v.nose, (0.023, 0.020, 0.030), blush, 0.36 * ruddy, 0.9)
        c = spot(c, q, (0, 0.004, 0.10), (0.012, 0.018, 0.02), blush, 0.22)
        # lèvres
        d = np.minimum(L.seg_dist(q, lipl[0])[0], L.seg_dist(q, lipl[1])[0])
        lip = np.array([146, 84, 76], F) if not fem else np.array([150, 66, 64], F)
        lip = lip * (0.62 + 0.38 * high / 226) * (1 + 0.18 * n3)[:, None]
        u = np.abs(q[:, 0]) / (0.0255 * t0['bouche'])
        full = 0.0050 * t0['levres'] * np.sqrt(np.clip(1.06 - u * u, 0.02, 1))   # plus étroites vers les coins
        body = L.step(full, full * 0.55, d) * (q[:, 2] > 0.06)
        c = L.mix(c, lip, body * 0.72 * lips)
        crack = L.gnoise(np.stack([q[:, 0] * 900, q[:, 1] * 120, q[:, 2] * 0], 1).astype(F), 7) * body
        c = c * (1 - 0.10 * np.clip(crack, 0, 1))[:, None]
        slit = L.seg_dist(q, np.asarray(L.spline(v.slit, 26), F))[0]
        c = L.mix(c, (52, 24, 22), L.step(0.0021, 0.0009, slit) * 0.88)
        if t0['bee']:
            hole = np.sqrt((q[:, 0] / (0.0200 * t0['bouche'])) ** 2 + ((q[:, 1] - v.mouth + 0.0010 + 0.0035 * t0['bee']) / (0.0030 + 0.0042 * t0['bee'])) ** 2)
            c = L.mix(c, (44, 18, 18), L.step(1.05, 0.80, hole) * (q[:, 2] < 0.099) * (q[:, 2] > 0.05) * 0.9)
        h = 0.0002 * n3
        # pores, petites taches
        p1, _, pk = L.pmap(lambda p: L.cells(p, 420, seed + 4), P)
        pore = L.step(0.36, 0.10, p1) * (pk > 0.4) * t.fine(0.0015)
        zone = L.step(0.055, 0.015, np.abs(q[:, 0])) * L.step(0.02, -0.01, q[:, 1]) * L.step(-0.075, -0.045, q[:, 1])
        c = c * (1 - (0.05 + 0.10 * zone) * pore)[:, None]
        h = h - 0.00016 * pore
        if freckles:
            f1, _, fk = L.pmap(lambda p: L.cells(p, 190, seed + 5), P)
            w = L.step(0.34, 0.14, f1) * (fk > 0.45) * L.step(0.040, 0.010, np.abs(q[:, 1] + 0.026)) * L.step(0.02, 0.06, q[:, 2])
            c = L.mix(c, c * np.array([0.74, 0.58, 0.46], F), w * freckles)
        if age > 0.55:
            f1, _, fk = L.pmap(lambda p: L.cells(p, 58, seed + 6), P)
            c = L.mix(c, c * np.array([0.78, 0.68, 0.60], F), L.step(0.34 * fk, 0.34 * fk - 0.08, f1) * (fk > 0.72) * 0.55 * age)
        # barbe naissante : mâchoire, lèvre du haut, menton, cou
        if stubble or stubble_color is None:
            jaw = L.step(-0.036, -0.058, q[:, 1] + 0.30 * np.maximum(np.abs(q[:, 0]) - 0.030, 0) - 0.35 * np.maximum(np.abs(q[:, 0]) - 0.058, 0)) * L.step(-0.012, 0.010, q[:, 2]) * L.step(-0.165, -0.125, q[:, 1])
            lipz = L.step(0.0075, 0.0110, d)
            around = np.maximum(jaw, L.step(0.034, 0.024, np.abs(q[:, 0])) * L.step(-0.050, -0.056, q[:, 1]) * L.step(-0.09, -0.08, q[:, 1])) * lipz
            around = around * L.step(0.0075, 0.0095, np.abs(q[:, 0]) + 20 * np.maximum(-0.0565 - q[:, 1], 0) + 9 * (q[:, 1] > -0.0500))
            dots, _, dk = L.pmap(lambda p: L.cells(p, np.array([620, 420, 620], F), seed + 8), P)
            seen = t.fine(0.0013)
            grain = L.step(0.42, 0.12, dots) * seen + 0.16 * (1 - seen)
            c = L.mix(c, np.asarray(stubble_color, F) * 0.9, around * np.clip(0.42 + 0.20 * n2 + 0.75 * grain, 0, 1) * stubble)
            h = h + 0.00025 * grain * around * stubble
        # sourcils peints : poils couchés le long de la ligne
        for side, b in zip((-1, 1), brows):
            m = np.nonzero((np.abs(q[:, 1] - 0.018) < 0.020) & (q[:, 0] * side > 0.004) & (q[:, 2] > 0.045))[0]
            if len(m) == 0 or not brow_thick:
                continue
            dist, along = L.seg_dist(q[m], b)
            total = float(np.linalg.norm(np.diff(b, axis=0), axis=1).sum())
            u = along / total
            width = 0.0044 * brow_thick * (0.62 if fem else 1.0) * np.interp(u, [0, 0.10, 0.45, 0.85, 1.0], [0.55, 1.0, 0.95, 0.55, 0.10])
            hair = L.gnoise(np.stack([along * 210 + (q[m, 1] - 0.018) * 420, (q[m, 1] - 0.018) * 700 - along * 330, u * 0], 1).astype(F), 11 + side)
            w = L.step(width * 1.25, width * 0.55, dist + 0.0012 * hair) * np.clip(0.74 + 0.50 * hair, 0, 1)
            c[m] = L.mix(c[m], np.asarray(brow, F) * (1 + 0.25 * hair)[:, None], w * 0.94)
            h[m] += 0.0006 * w
        if scalp is not None:
            color, where = scalp
            g = L.pmap(lambda p: L.gnoise(p * np.array([520, 420, 520], F), seed + 12), P)
            w = where(q) * np.clip(0.78 + 0.4 * g + 0.25 * n2, 0, 1)
            c = L.mix(c, np.asarray(color, F) * (1 + 0.22 * g)[:, None], w)
        c, h = A.lines(t, c, h, fine, 0.90 - 0.16 * min(age, 1.0))
        for pts, width in scars:
            c, h = A.scar(t, c, h, v.on(pts, 18), width, (206, 158, 142), 0.0)
        # crasse, creux rougis, arêtes claires
        if dirt:
            w = L.step(0.05, 0.45, n1 * 0.7 + n2 * 0.5) * dirt
            c = L.mix(c, np.asarray(dirt_color, F), w * 0.55)
        c = c * L.mix((1, 1, 1), (0.70, 0.52, 0.48), L.step(-120, -900, t.C1) * 0.34 + L.step(-30, -200, t.C2) * 0.16)
        c = L.mix(c, np.minimum(c * 1.12 + 6, 255), L.step(90, 420, t.C1) * 0.22)
        if extra is not None:
            c, h = extra(t, q, c, h)
        return c, h
    return paint


def main_nue(skin='claire', seed=0, dirt=0.35, dirt_color=(70, 54, 42), hairy=0.0, tattoo=None):
    """Peau d'une main ou d'un avant-bras : jointures rougies, veines, crasse au fond des plis."""
    low, high = SKINS[skin] if isinstance(skin, str) else skin
    low, high = np.asarray(low, F), np.asarray(high, F)

    def paint(t):
        n1 = L.pmap(lambda p: L.fbm(p, 26, 4, seed + 1), t.P)
        n2 = L.pmap(lambda p: L.fbm(p, 80, 3, seed + 2), t.P)
        c = L.mix(low, high, np.clip(0.60 + 0.42 * n1 + 0.22 * n2, 0, 1))
        c = L.mix(c, c * np.array([1.06, 0.80, 0.74], F), L.step(20, 160, t.C2) * 0.6)
        c, h = A.veins(t, c, 0.0002 * n2, seed + 3, 1.6, 0.6, (0.90, 0.92, 0.98), 0.0007)
        c = L.mix(c, dirt_color, L.step(-40, -300, t.C1) * (0.35 + 0.5 * dirt) + L.step(0.10, 0.45, n1) * dirt * 0.35)
        if tattoo is not None:
            c = tattoo(t, c)
        if hairy:
            g = L.pmap(lambda p: L.gnoise(p, seed + 6), np.stack([t.P[:, 0] * 420, t.P[:, 1] * 90, t.P[:, 2] * 420], 1).astype(F))
            c = c * (1 - hairy * 0.4 * L.step(0.35, 0.6, g) * t.fine(0.002))[:, None]
        c = L.mix(c, np.minimum(c * 1.14 + 6, 255), L.step(60, 320, t.C1) * 0.35)
        return c, h
    return paint
