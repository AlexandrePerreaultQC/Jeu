"""70. Les bottes de niveau 1 : les bottes du marcheur, celles du guet, les peaux de phoque.
python e70_bottes_cuir.py <dossier> [choix] [brouillon]   (pièces : botte, pied ; voir bottes.py)"""
from bottes import *  # noqa: F401,F403



def marcheur(e):
    """Cuir de bœuf souple, lanières croisées, revers de loup, clous de fer sous la semelle."""
    b = Botte(-0.150, loose=0.0050, heel=0.005)
    b.etoffe(e, 'cuir_botte')
    b.plaque(e, 'pied', 'bout', 'cuir_bout', BOUT(0.112), 0.0020, 220)
    fourrure(e, 'botte', 'revers', b.anneau(-0.160, 0.0040, 34), 0.0135, tons=BRUNE, way=(0, -1.0, 0), closed=True, rows=(-0.7, 0.0, 0.7, 1.4, 2.1), back=1, teeth=0.0090, long=2.3, seed=3, ton='brune')
    bag = L.Kitbag()
    b.lacet(bag, 'cuir_laniere', -0.312, -0.190, 2.0, r=0.0027, flat=2.6)
    for y in (-0.317, -0.187):
        courroie(bag, 'cuir_laniere', b.tige, y, 0.0062, 0.0036, 20)
    for y in (-0.281, -0.221):                                                 # les nœuds aux croisements, devant
        K.ball(bag, 'cuir_laniere', b.tige(y, 0.0, 0.0050), 0.0064, Z, 4, 8, 0.8)
    e.add('botte', bag, 'lanieres', 60)
    bag = L.Kitbag()
    b.bride(bag, 'cuir_laniere', -0.036, 0.0180, 1.42)
    for s in (-1, 1):                                                          # l'anneau de la cheville et la bride du talon
        anneau(bag, 'metal_fer', b.tige(-0.352, s * 1.45, 0.0042), X * s, 0.0112, 0.0021, 14, 5)
    K.strap(bag, 'cuir_laniere', b.f, [b.tige(-0.352, q) for q in np.linspace(1.55, math.tau - 1.55, 7)], 0.0160, 0.0034, 0.0006, 16, smooth=3)
    for p, d in b.semelle(0.0055, 18, 0.0002):
        K.dome(bag, 'metal_fer', p, d, 0.0034, 0.6, 6, 1)
    e.add('pied', bag, 'brides', 50)
    e.recipes.update({'cuir_botte': cousu('brun', 4, 0.40, DEVANT, 0.9), 'cuir_bout': cousu(((32, 26, 21), (72, 57, 44)), 5, 0.45), 'cuir_laniere': cuir_gras(((32, 25, 20), (78, 60, 46)), 6, 0.3), 'metal_fer': fer_noir(7, 0.12, k=0.62)})


def guet(e):
    """Cuir brun ciré, revers de basane à créneaux, deux courroies à boucle de laiton, talon empilé."""
    b = Botte(-0.150, loose=0.0018, heel=0.012, sole=0.012, bumps=0.8, profil=(PROFIL[0], tuple(r + 0.0022 * k for r, k in zip(PROFIL[1], (0, 0, 0, 0.3, 0.7, 1, 1)))))
    b.etoffe(e, 'cuir_botte')

    def revers(X, Y_, Z_):
        a = np.arctan2(X - F(AXE[0]), -(Z_ - F(AXE[2])))
        dent_ = (np.abs(((a / math.tau * 9) % 1) - 0.5) < 0.27).astype(F)
        return F(-0.196) - F(0.010) * dent_ - Y_
    b.plaque(e, 'botte', 'revers', 'cuir_revers', revers, 0.0050, 620, 0.0008)
    b.plaque(e, 'pied', 'bout', 'cuir_bout', BOUT(0.116), 0.0018, 220)
    b.plaque(e, 'pied', 'contrefort', 'cuir_bout', TALON(), 0.0018, 180)
    bag = L.Kitbag()
    for y, a in ((-0.238, 1.25), (-0.298, 1.25)):
        courroie(bag, 'cuir_courroie', b.tige, y, 0.0082, 0.0034, 22)
        b.boucler(bag, 'metal_laiton', y, a)
        n_ = np.array([math.sin(a), 0, -math.cos(a)])
        for k in (0.20, 0.34, 0.48):
            K.dome(bag, 'metal_laiton', b.tige(y, a - k - 0.12, 0.0050), n_, 0.0024, 0.5, 6, 1)
        G = np.array([[b.tige(y + dy, a - 0.62 + dq, 0.0056) for dq in (-0.10, 0.0, 0.10)] for dy in (0.0062, -0.0062)])
        coque(bag, 'cuir_courroie', G, thick=0.0026, dedans=AXE + Y * y)
    e.add('botte', bag, 'courroies', 45)
    bag = L.Kitbag()
    b.bride(bag, 'cuir_courroie', -0.030)
    K.buckle(bag, 'metal_laiton', b.dessus(-0.030, 0.72, 0.0062), L.unit(np.array([math.sin(0.72), math.cos(0.72), 0])), Z, 0.026, 0.024, 0.0024)
    for p, d in b.semelle(0.0062, 22, 0.0001):
        K.dome(bag, 'metal_laiton', p, d, 0.0023, 0.55, 6, 1)
    e.add('pied', bag, 'bride', 45)
    e.recipes.update({'cuir_botte': cousu('marron', 14, 0.20, COTES), 'cuir_revers': cuir_gras('basane', 15, 0.5), 'cuir_bout': cousu(((28, 17, 13), (68, 40, 28)), 16, 0.22), 'cuir_courroie': cuir_gras('rouge', 17, 0.3), 'metal_laiton': metal('laiton', 18)})


def phoque_(e):
    """Peau de phoque cousue au tendon, le bout froncé, un bord de duvet, des cordes et des olives d'os."""
    b = Botte(-0.150, loose=0.0042, heel=0.0, sole=0.006, bumps=0.3, width=1.03)

    def fronces(P_, N_):
        x, y, z = P_[:, 0], P_[:, 1] - SOL, P_[:, 2]
        a = np.arctan2(x, -(z + 0.075))
        w = L.step(0.006, 0.014, y) * L.step(0.050, 0.030, y) * L.step(-0.050, -0.075, z)
        return (0.0024 * w * (np.abs(np.sin(a * 13)) ** 0.8 - 0.55)).astype(F)
    b.f.push(fronces)
    b.etoffe(e, 'cuir_phoque', 'cuir_pied', (620, 1200))
    fourrure(e, 'botte', 'duvet', b.anneau(-0.157, 0.0034, 34), 0.0105, tons=GIVRE, ton='givre', way=(0, -1.0, 0), closed=True, rows=(-0.6, 0.1, 0.8, 1.5), back=1, teeth=0.0080, long=2.0, seed=5)
    bag = L.Kitbag()
    b.cable(bag, 'corde', -0.182, 0.0036, 2, ref=K.CORD)
    b.cable(bag, 'corde', -0.306, 0.0038, 3, ref=K.CORD)
    for s in (-1, 1):                                                          # la croisée, du mollet à la cheville
        K.rope(bag, 'corde', [b.tige(y, s * q, 0.0032) for y, q in ((-0.190, 0.95), (-0.220, 0.50), (-0.250, 0.0), (-0.280, -0.50), (-0.304, -0.95))], 0.0030, 9, 5)
    K.ball(bag, 'corde', b.tige(-0.250, 0.0, 0.0070), 0.0066, Z, 5, 9)
    for s in (-1, 1):                                                          # les bouts, avec leurs olives d'os
        q = [b.tige(-0.186, 0.25 + 0.16 * s, 0.0060), b.tige(-0.205, 0.25 + 0.30 * s, 0.0070), b.tige(-0.224, 0.25 + 0.24 * s, 0.0070)]
        K.rope(bag, 'corde', q, 0.0022, 5, 5)
        O.lathe(bag, 'os_olive', q[-1] + Y * 0.004, -Y, [(0.0022, 0.0), (0.0058, 0.006), (0.0062, 0.012), (0.0040, 0.021), (0.0010, 0.024)], 8, X)
    e.add('botte', bag, 'cordes', 60)
    bag = L.Kitbag()
    for z in (-0.026, -0.036):
        K.rope(bag, 'corde', [b.dessus(z, q, 0.0028) for q in np.linspace(-1.95, 1.95, 11)], 0.0034, 13, 6)
    for i, (p, d) in enumerate(b.semelle(0.005, 16, 0.0004)):                   # des taquets d'os contre la glace
        if i % 2 == 0:
            CP.box(bag, 'os_olive', p - Y * 0.001, (0.0052, 0.0046, 0.0030), (np.cross(Y, d), Y, d))
    e.add('pied', bag, 'taquets', 50)
    peau, semelle_ = PHOQUE(24), cousu(((38, 31, 26), (82, 67, 53)), 25, 0.35)

    def bas(t):
        (c_, h), (c2, h2) = peau(t), semelle_(t)
        y, z = t.P[:, 1] - SOL, t.P[:, 2]
        bord_ = 0.052 - 0.012 * L.step(-0.07, -0.13, z)
        k = L.step(0.0010, -0.0010, y - bord_)
        c_ = L.mix(c_, c2, k)
        fil_ = L.step(0.0012, 0.0005, np.abs(y - bord_)) * (np.abs(((np.arctan2(t.P[:, 0], -(z + 0.05)) * 0.07) / 0.0060) % 1 - 0.5) < 0.32)
        c_ = c_ * (1 - 0.45 * L.step(0.0026, 0.0008, np.abs(y - bord_)))[:, None]
        return L.mix(c_, (176, 160, 126), fil_ * 0.9), h * (1 - k) + h2 * k
    e.recipes.update({'cuir_phoque': peau, 'cuir_pied': bas, 'os_olive': os_vieux(26)})
    e.cord('corde', (70, 56, 38), (142, 120, 86))


CHOIX = {'numero': 70, 'element': 'Les bottes de cuir (niveau 1)', 'choix': {
    1: {'titre': 'Les bottes du marcheur', 'texte': "Cuir souple, lanières croisées, revers de loup, clous de fer.", 'fait': marcheur},
    2: {'titre': 'Les bottes du guet', 'texte': "Cuir ciré, revers à créneaux, courroies rouges à boucles de laiton.", 'fait': guet},
    3: {'titre': 'Les bottes de phoque', 'texte': "Peau de phoque au bout froncé, bord de duvet, cordes et olives d'os.", 'fait': phoque_}}}

if __name__ == '__main__':
    sortir(CHOIX, sys.argv)
