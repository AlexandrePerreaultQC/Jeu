"""104. La taverne (« tavern ») : 13.7 x 10 m, murs de 4.3 m, pente 0.85, porte 2.0 x 2.7 au milieu ; fenêtres à x = ±2.33 et ±4.52 devant,
-4.52 et 3.42 derrière, z = 3.0 à gauche ; le foyer contre le mur de gauche. Dans le jeu elle garde partout ses couleurs, pour qu'on la reconnaisse
de loin : les trois choix ont la même grande chope pendue et une touche d'ocre.
python e104_taverne.py <dossier> [choix] [brouillon]"""
import sys

from noble import *  # noqa: F401,F403
from e90_puits import bordage_retourne
from e92_lanternes import brasero_1, lanterne_du_bourg, potence_dragon

W, D, H, P = 13.7, 10.0, 4.3, 0.85
A = W / 2
FOYER = (-6.35, -0.5)
X_ = (-4.52, -2.33, 2.33, 4.52)


def baies(c):
    out = [(c.avant, c.avant.s(x, 0), 1.10, 0.95, 'avant') for x in X_]
    out += [(c.arriere, c.arriere.s(x, 0), 1.10, 0.95, 'arriere') for x in (-4.52, 3.42)]
    return out + [(c.gauche, c.gauche.s(0, 3.0), 1.10, 0.95, 'gauche')]


# --- Ce qui dit « taverne » ----------------------------------------------------------------------------------------------------------

def luth(b, at, cou, face_, long=0.90, caisse_=((0.70, 0.52, 0.36), (0.44, 0.30, 0.22)), table=(0.95, 0.80, 0.55), mat='bois'):
    """Un luth (l'enseigne) : at, le milieu de sa caisse ; cou : où va son manche ; face_ : où regarde sa table."""
    cou, face_ = unit(cou), unit(np.asarray(face_, float) - unit(cou) * np.dot(face_, unit(cou)))
    side = np.cross(cou, face_)
    L = long * 0.52
    t = np.linspace(0, 1, 15)
    r = L * 0.36 * np.sin(np.pi * np.clip(t, 0.0, 1) ** 0.78) ** 0.62
    r[-1] = L * 0.06
    y = (t - 0.5) * L
    a = np.linspace(0, np.pi, 11)
    o = np.asarray(at, float)
    P_ = np.stack([o + cou * y[i] + np.outer(np.cos(a), side) * r[i] - np.outer(np.sin(a), face_) * r[i] * 0.86 for i in range(15)], 0)
    N = unit(P_ - (o + cou * y[:, None])[:, None])
    c = np.array([caisse_[j % 2] for j in range(11)])[None] * np.ones((15, 1, 1))
    uv = np.stack(np.broadcast_arrays(y[:, None], (a * L * 0.3)[None]), -1) / np.asarray(TILE[mat])
    grid(b, mat, P_, uv, c, N, False)
    grid(b, mat, P_, uv, c, N, True)
    T = np.vstack([o + cou * y[:, None] + side * r[:, None], (o + cou * y[:, None] - side * r[:, None])[::-1]]) + face_ * 0.004
    f = [(0, i, i + 1) for i in range(1, len(T) - 1)]
    v, f = np.array(T), np.array(f)
    b.add(mat, v, oriente(v, f, face_), np.stack([(v - o) @ cou, (v - o) @ side], 1) / np.asarray(TILE[mat]), table, np.broadcast_to(face_, v.shape))
    k = np.linspace(0, 2 * np.pi, 15)
    q = o + cou * L * 0.10 + face_ * 0.007 + np.outer(np.cos(k), cou) * L * 0.10 + np.outer(np.sin(k), side) * L * 0.10
    v = np.vstack([q.mean(0), q])
    b.add('lisse', v, oriente(v, np.array([(0, i, i + 1) for i in range(1, 15)]), face_), v[:, :2], (0.10, 0.07, 0.06), np.broadcast_to(face_, v.shape))
    tube(b, 'laiton', q, L * 0.012, 5, tint=OR, caps=False)
    m0, m1 = o + cou * L * 0.44 + face_ * 0.0, o + cou * (L * 0.5 + long * 0.36)
    poutre(b, 'chene', m0, m1, L * 0.13, L * 0.075, face_, (0.30, 0.26, 0.26), 0.005)
    bout = m1 - face_ * long * 0.17 + cou * long * 0.02
    poutre(b, 'chene', m1, bout, L * 0.12, L * 0.075, cou, (0.34, 0.29, 0.28), 0.005)
    for i in range(6):
        p = m1 + (bout - m1) * (0.18 + 0.14 * i)
        tube(b, 'chene', [p - side * L * 0.15, p + side * L * 0.15], L * 0.014, 5, tint=(0.52, 0.44, 0.38))
    poutre(b, 'chene', o - cou * L * 0.27 - side * L * 0.15 + face_ * 0.012, o - cou * L * 0.27 + side * L * 0.15 + face_ * 0.012, L * 0.05, 0.016, face_, (0.34, 0.29, 0.28), 0.003)
    for i in range(6):
        w = (i - 2.5) * L * 0.030
        tube(b, 'laiton', [o - cou * L * 0.27 + side * w * 1.2 + face_ * 0.024, m1 + side * w * 0.8 + face_ * L * 0.045], L * 0.005, 4, tint=(0.95, 0.93, 0.88))
    return b


def enseigne_chope(b, m, s, y, rng, saillie=1.35, k=1.0, fer=('forge', FER), bois=MIEL, cercle=('laiton', OR), n=0.0, lampe=True):
    """L'enseigne commune des tavernes : une chope géante qui mousse et un luth, pendus à leur potence."""
    a, z = m.at(s, y, n), m.at(s, y, n + saillie)
    poutre(b, fer[0], a, z, 0.045, 0.055, UP, fer[1], 0.006, rng)
    t = np.linspace(0, 1, 15)
    tube(b, fer[0], m.at(np.full(15, s), y - 0.62 * k * (1 - t) ** 1.0 * np.cos(t * 0.6) - 0.02, n + 0.02 + saillie * 0.72 * t ** 1.5), 0.016, 6, tint=fer[1])
    volute_ = np.linspace(0, 2.6 * np.pi, 26)
    r = 0.15 * k * (1 - 0.72 * volute_ / volute_[-1])
    tube(b, fer[0], m.at(np.full(26, s), y - 0.20 * k + np.cos(volute_) * r, n + saillie * 0.36 + np.sin(volute_) * r), 0.011, 5, tint=fer[1])
    boule(b, cercle[0], z + m.n * 0.03, 0.045, cercle[1], 10, 6)
    planche(b, fer[0], m.at(s, y - 0.75 * k, n + 0.01), m.at(s, y + 0.18, n + 0.01), 0.10, 0.02, m.n, fer[1], 0.004)
    c = Bag()
    chope(c, (0, 0, 0), 0.050, 0.125, 'chene', bois, cercle, 0.0, True, rng)
    q = m.at(s, y, n + saillie * 0.66)
    cap = math.degrees(math.atan2(-m.n[2], m.n[0]))
    b.merge(c, q - UP * 0.98 * k, cap, scale=5.4 * k)
    for x in (-0.16, 0.16):
        chaine(b, q + m.n * x * k + UP * 0.0, q + m.n * x * k * 1.2 - UP * 0.32 * k, 0.0, 0.05, 0.007, fer[0], fer[1])
    luth(b, q + m.d * 0.34 * k - UP * 0.72 * k - m.n * 0.02, unit(UP * 0.86 + m.n * 0.52), m.d, 1.08 * k)
    if lampe:
        b.lights.append([*(q + m.d * 0.7 - UP * 0.2), 'ffb45e', 5.0, 1.1])
    return b


def table_tonneau(b, at, rng, tint, fam=1, cercles='fer', chopes=2, bougie_=True):
    """Un tonneau debout qui sert de table, deux tabourets, des chopes."""
    at = np.asarray(at, float)
    b.merge(tonneau(0.34, 0.92, 18, 'chene', tint, cercles, rng), at, rng.uniform(0, 90))
    a0 = rng.uniform(0, 6.28)
    for i in range(chopes):
        a = a0 + i * 2.4
        chope(b, at + (0.20 * math.cos(a), 0.92, 0.20 * math.sin(a)), 0.050, 0.125, 'chene', MIEL, yaw=math.degrees(-a), rng=rng)
    if bougie_:
        bougie(b, at + (0, 0.92, 0), 0.13, lumiere=False)
    for i in range(2):
        a = a0 + 1.2 + i * 2.7
        o = at + (0.82 * math.cos(a), 0, 0.82 * math.sin(a))
        tournage(b, 'chene', [(0.0, 0.47), (0.175, 0.47), (0.18, 0.455), (0.17, 0.42), (0.0, 0.42)][::-1], o, UP, 14, np.asarray(teinte(tint)) * 1.1)
        for j in range(3):
            w = a + j * 2.094
            d = np.array((math.cos(w), 0, math.sin(w)))
            tube(b, 'chene', [o + d * 0.10 + UP * 0.43, o + d * 0.19], (0.020, 0.024), 6, tint=np.asarray(teinte(tint)) * 0.95)
    return b


def banc(b, a, z, rng, tint, h=0.46, large=0.32):
    a, z = np.asarray(a, float), np.asarray(z, float)
    d = unit(z - a)
    poutre(b, 'chene', a + UP * (h - 0.03), z + UP * (h - 0.03), large, 0.06, UP, tints(rng, tint, 0.05), 0.012, rng)
    for q in (a + d * 0.28, z - d * 0.28):
        poutre(b, 'chene', q, q + UP * (h - 0.05), 0.07, large * 0.86, d, tints(rng, np.asarray(teinte(tint)) * 0.92, 0.05), 0.010, rng)
    return b


# --- 1. La halle des brumes ------------------------------------------------------------------------------------------------------------

def halle(e):
    b, v, t, rng = e.partie('murs'), e.partie('vitres'), e.partie('toit'), e.rng
    c = Corps(W, D, H, P)
    F, OC = np.asarray(FUME), np.array((0.80, 0.69, 0.50))
    BO = np.array((0.60, 0.62, 0.67))
    porte(b, c.avant, A, 2.0, 2.7, rng, ('chene', F * 0.98), ('chene', F), 0.36, ouverte=64, deux=True, ferrure=(FER, 'crosses'), mur_=('chene', F * 0.7), linteau=0.06, sors=0.09, profond=0.24, seuil=None)
    vol = dict(tint=F * 0.86, sorte='planches', ferrure=(FER, 'lance'), ouvert=165)
    for m, s, y, h, ou in baies(c):
        fenetre(b, m, s, y, 1.0, h, rng, ('chene', F), mur_=('chene', F * 0.7), volets=vol if ou == 'gauche' else None, linteau=0.10, plomb='carreaux', meneaux=(1, 0), vb=v, sors=0.07, plomb_pas=0.17)
    for m in c.murs:
        moellons(b, m.decale(0.07), 0, 0.62, rng, (0.54, 0.30), (0.62, 0.64, 0.68), profond=(0.03, 0.11), mousse=0.35)
        Ch.boarding(b, m.at, m.n, (lambda s, m=m: float(m.top(s)) - 0.02), m.long, m.trous, 'chene', BO, 0.29, 0.05, 0.008, rng, lambda s: 0.58, 0.0, True, spread=0.12)
        for y, nom in ((0.72, None), (2.62, 'runes'), (H - 0.13, 'corbeaux')):                                         # les lisses sculptées
            if m is c.avant and y < 2.7:
                for a_, z_ in ((-0.05, A - 1.36), (A + 1.36, W + 0.05)):
                    piece(b, m, (a_, y), (z_, y), 0.22, 0.20, F, rng, 0.09, c=0.02)
                    if nom:
                        frise(b, 1, nom, m.at(a_ + 0.25, y, 0.092), m.at(z_ - 0.05, y, 0.092), m.n, 0.16, GRAVE[1])
            else:
                piece(b, m, (-0.10, y), (m.long + 0.10, y), 0.24, 0.20, F, rng, 0.09, c=0.02)
                if nom:
                    frise(b, 1, nom, m.at(0.25, y, 0.092), m.at(m.long - 0.25, y, 0.092), m.n, 0.18, GRAVE[1])
    for m in (c.droite, c.gauche):
        for y in (5.95, 7.2):
            g = (y - H) / P
            piece(b, m, (g, y), (m.long - g, y), 0.20, 0.18, F, rng, 0.08, c=0.02)
        g = (5.95 - H) / P
        frise(b, 1, 'spirales', m.at(g + 0.3, 5.95, 0.082), m.at(m.long - g - 0.3, 5.95, 0.082), m.n, 0.15, GRAVE[1])
    # les poteaux ronds, sculptés de tresses, cerclés de fer
    pts = [(x, D / 2 + 0.05) for x in (-A, -3.43, 3.43, A)] + [(x, -D / 2 - 0.05) for x in (-A, -0.5, A)] + [(sx * (A + 0.05), z) for sx in (-1, 1) for z in (-1.6, 1.2 if sx > 0 else 1.0)]
    for i, (x, z) in enumerate(pts):
        tournage(b, 'chene', [(0.235, 0.55), (0.24, 0.8), (0.205, 1.8), (0.20, H + 0.05)], (x, 0, z), UP, 12, tints(rng, F * 1.0, 0.05), rng)
        if i < 4:
            o_ = Bag()
            frise_ronde(o_, 1, 'tresse', lambda y: 0.212, 1.40, 1.66, GRAVE[1], 24, 0.004)
            frise_ronde(o_, 1, 'spirales', lambda y: 0.208, 2.90, 3.12, GRAVE[1], 24, 0.004)
            b.merge(o_, (x, 0, z))
        for y in (0.92, 2.25, 3.55):
            tournage(b, 'forge', [(0.225, y), (0.232, y + 0.004), (0.232, y + 0.056), (0.222, y + 0.06)], (x, 0, z), UP, 14, FER)
    # le portail sculpté
    for sg in (-1, 1):
        s = A + sg * 1.18
        frise(b, 1, 'tresse', c.avant.at(s, 2.62, 0.092), c.avant.at(s, 0.14, 0.092), c.avant.n, 0.27, GRAVE[1])
    frise(b, 1, 'corbeaux', c.avant.at(A - 1.42, 2.90, 0.112), c.avant.at(A + 1.42, 2.90, 0.112), c.avant.n, 0.30, GRAVE[1])
    # les boucliers et les haches de la maison
    for i, x in enumerate((-5.62, -4.52, -3.43, -2.33, 2.33, 3.43, 4.52, 5.62)):
        a_, b2 = ((OC, SUIE), (SUIE, CENDRE), (CENDRE, SUIE), (SUIE, OC))[i % 4]
        q = c.avant.at(c.avant.s(x, 0), 3.42, 0.16 if abs(abs(x) - 3.43) > 0.1 else 0.36)
        bouclier_rond(b, q, unit(c.avant.n - UP * 0.10), 0.47, rng, a_, b2, quartiers=(4, 6, 2, 8)[i % 4])
    for x, i in ((-5.95, 0), (-3.43, 1), (3.43, 2), (5.95, 3)):
        a_, b2 = ((OC, SUIE), (OC * 0.95, CENDRE), (SUIE, OC), (OC, SUIE))[i]
        bouclier_rond(b, c.avant.at(c.avant.s(x, 0), 1.66, 0.14 if abs(x) > 5 else 0.34), unit(c.avant.n + UP * 0.06), 0.52, rng, a_, b2, quartiers=(6, 4, 8, 2)[i])
    # --- le toit d'écailles de bois et son lanterneau
    TOIT = np.array((0.47, 0.52, 0.60))
    y = couvrir(t, c, rng, 0.72, 0.78, 'chene', TOIT, 0.30, 0.24, 0.026, 'pointu', 0.16, 0.13, 0.014, bois=('chene', F), coule=0.12, vert=(0.72, 0.78, 0.58))
    faitieres(t, c, rng, y, 0.78, 0.13, 0.9, 'chene', TOIT * 0.9, 0.12, mortier=(0.3, 0.3, 0.32))
    for p, u, o, sz in rives(t, c, rng, y, 0.80, 0.72, 0.36, 0.07, 'chene', F * 1.05, (1, 'tresse', GRAVE[1]), 1.05):
        sculpture(t, 'dragon', 'chene', p - u * 0.14, unit(u + UP * 0.15), unit(np.cross(o, u) * (1 if np.dot(np.cross(o, u), UP) > 0 else -1)), 1.05, F * 1.12, 3000, sz * o[0] < 0)
    lc = Corps(4.4, 2.3, 0.92, 1.05, base=c.faite - 0.86)
    for m in lc.murs:
        Ch.boarding(t, m.at, m.n, (lambda s, m=m: float(m.top(s)) - 0.02), m.long, (), 'chene', BO * 0.95, 0.24, 0.05, 0.008, rng, lambda s: 0.0, 0.0, False, spread=0.12)
        if not m.pignon:                                                                                                  # les ouïes à fumée, éclairées du dedans
            for s in np.linspace(0.55, m.long - 0.55, 4):
                fenetre(t, m, s, 0.44, 0.62, 0.36, rng, ('chene', F), 0.0, 0.07, 0.05, (2, 0), 0.03, None, mur_=('chene', F * 0.7), vb=v, percer=False, n=0.04, appui=False)
        piece(t, m, (-0.08, lc.H - 0.07), (m.long + 0.08, lc.H - 0.07), 0.16, 0.16, F, rng, 0.08)
        for s in (0.0, m.long):
            piece(t, m, (s, 0), (s, lc.H), 0.16, 0.16, F, rng, 0.06)
    yl = couvrir(t, lc, rng, 0.34, 0.42, 'chene', TOIT, 0.26, 0.21, 0.024, 'pointu', 0.08, 0.13, 0.014, bois=('chene', F), coule=0.0, vert=(0.72, 0.78, 0.58))
    faitieres(t, lc, rng, yl, 0.42, 0.10, 0.7, 'chene', TOIT * 0.9, 0.0, mortier=(0.3, 0.3, 0.32))
    for p, u, o, sz in rives(t, lc, rng, yl, 0.44, 0.34, 0.22, 0.05, 'chene', F * 1.05, (1, 'entailles', GRAVE[1]), 0.42):
        sculpture(t, 'corbeau', 'chene', p - u * 0.06, unit(u * 0.4 + np.array((0, 0, -sz)) * 1.0 + UP * 0.1), UP, 0.46, F * 1.12, 900, sz * o[0] < 0)
    t.lights.append([0, lc.base + 0.6, 0, 'ff9a48', 7.0, 1.6])
    # --- le porche : quatre poteaux, une toiture en écailles, des dragons croisés
    cv = dict(mat='chene', tint=TOIT, rang=0.27, large=0.22, epais=0.024, forme='pointu', mousse=0.10, spread=0.13)
    bouts, yp = pignon_avant(t, c, 0, rng, 2.35, 2.05, 2.72, 1.18, cv, ('chene', F * 1.05), ('chene', F), 0.72, (1, 'tresse', GRAVE[1]), 0.28)
    for p, u, o, sg in bouts:
        sculpture(t, 'dragon', 'chene', p - u * 0.10, unit(u + UP * 0.12), unit(np.cross(o, u) * (1 if np.dot(np.cross(o, u), UP) > 0 else -1)), 0.74, F * 1.12, 2400, sg < 0)
    for sg in (-1, 1):
        for z in (D / 2 + 1.72, D / 2 + 0.24):
            if z > D / 2 + 1:
                tournage(b, 'chene', [(0.20, 0.10), (0.205, 0.3), (0.165, 1.5), (0.16, 3.15)], (sg * 1.72, 0, z), UP, 12, tints(rng, F * 1.02, 0.05), rng)
                block(b, 'roc', (sg * 1.72, 0.08, z), (0.56, 0.22, 0.56), (0.62, 0.64, 0.68), None, 0.05, 0.015, rng, 0.4)
                o_ = Bag()
                frise_ronde(o_, 1, 'tresse', lambda y: 0.178, 1.35, 1.62, GRAVE[1], 24, 0.004)
                frise_ronde(o_, 1, 'spirales', lambda y: 0.172, 2.30, 2.50, GRAVE[1], 24, 0.004)
                b.merge(o_, (sg * 1.72, 0, z))
        poutre(b, 'chene', (sg * 1.72, 3.22, D / 2), (sg * 1.72, 3.22, D / 2 + 1.98), 0.18, 0.20, UP, F, 0.02, rng, bouts=1)
        potence_dragon(b_ := Bag(), rng)
        b.merge(b_, c.avant.at(A + sg * 1.62, 2.20, 0.05), scale=0.95)
    poutre(b, 'chene', (-2.05, 3.42, D / 2 + 1.72), (2.05, 3.42, D / 2 + 1.72), 0.20, 0.24, UP, F * 1.05, 0.02, rng, bouts=1)
    frise(b, 1, 'runes', (-1.9, 3.42, D / 2 + 1.823), (1.9, 3.42, D / 2 + 1.823), Z, 0.19, GRAVE[1])
    poutre(b, 'chene', (0, 3.5, D / 2 + 1.72), (0, yp - 0.05, D / 2 + 1.72), 0.18, 0.18, Z, F, 0.02, rng)
    zp, hp = D / 2 + 1.66, yp - 3.52                                                                                      # le fronton peint d'ocre, derrière les bois
    f_ = Mur((-hp / 1.18, 3.52, zp), (hp / 1.18, 3.52, zp), 0.0, 1.18)
    Ch.boarding(b, f_.at, f_.n, (lambda s: float(f_.top(s)) - 0.10), f_.long, (), 'ocre', (0.80, 0.84, 0.88), 0.20, 0.04, 0.006, rng, lambda s: 0.0, 0.0, False, spread=0.07)
    signe(b, 1, 'corbeau', f_.at(f_.long / 2 - 0.92, 0.42, 0.03), Z, 0.46, UP, SUIE)
    signe(b, 1, 'corbeau', f_.at(f_.long / 2 + 0.92, 0.42, 0.03), Z, 0.46, UP, SUIE)
    bois_de_cerf(b, (0, 4.18, D / 2 + 1.86), 1.25)
    enseigne_chope(b, c.avant, A + 3.43, 3.05, rng, 1.55, 1.0, bois=OC, n=0.24)
    # --- la cheminée, les feux, les tonneaux
    cheminee(t, (FOYER[0], 5.6, FOYER[1]), 9.55, 1.10, 1.25, rng, 'moellon', (0.62, 0.64, 0.68), mousse=0.2)
    for sg in (-1, 1):
        o_ = Bag()
        brasero_1(o_, rng)
        b.merge(o_, (sg * 2.95, 0, D / 2 + 2.25), scale=1.0)
    table_tonneau(b, (-5.1, 0, D / 2 + 1.75), rng, F * 1.1)
    banc(b, (-5.75, 0, D / 2 + 0.55), (-3.55, 0, D / 2 + 0.55), rng, F * 1.15)
    for x, z, k in ((4.35, 0.62, 1.0), (5.12, 0.70, 0.95), (4.75, 1.32, 0.9)):
        b.merge(tonneau(0.33 * k, 0.92 * k, 18, 'chene', F * 1.1, 'fer', rng), (x, 0, D / 2 + z))
    dalles(b, [(0.0, D / 2 + 0.8, 2.6, 0.9), (0.3, D / 2 + 1.75, 2.2, 0.8), (-0.4, D / 2 + 2.65, 1.7, 0.8), (0.5, D / 2 + 3.4, 1.3, 0.6)], rng, (0.62, 0.64, 0.68))
    herbes_au_pied(b, c, rng, 110, (0, 0, 6, 1), (0.24, 0.55), (0.78, 0.92, 0.80), [(0, D / 2 + 0.5, 2.4)])
    dedans(b, c, rng, murs=(0.40, 0.36, 0.33), plancher=('chene', F), haut=H - 0.1, ou=(-3.0, 1.2, 0.4), force=2.6)


# --- 2. L'auberge du Luth d'or -----------------------------------------------------------------------------------------------------------

def auberge(e):
    b, v, t, rng = e.partie('murs'), e.partie('vitres'), e.partie('toit'), e.rng
    c = Corps(W, D, H, P)
    BRUN, ROUGE = np.array((0.46, 0.42, 0.42)), np.array((0.52, 0.17, 0.135))
    OC, CR = np.array((0.93, 0.82, 0.62)), np.array((0.93, 0.89, 0.80))
    PI, TU = np.array((0.80, 0.78, 0.74)), np.array((0.56, 0.37, 0.32))
    porte(b, c.avant, A, 2.0, 2.7, rng, ('blanc', ROUGE), ('chene', BRUN), 0.24, 0.62, 64, 'planches', ((0.56, 0.52, 0.44), 'crosses'), mur_=('crepi', OC), deux=True, seuil=None)
    orne = lambda leaf, w, h: signe(leaf, 2, 'soleil', (w / 2, h / 2, 0.026), Z, min(w, h) * 0.60, UP, DORE)
    vol = dict(tint=ROUGE, mat='blanc', sorte='panneaux', ferrure=None, ouvert=172, decor=orne)
    fl = dict(tons=((0.98, 0.46, 0.42), (1.0, 0.98, 0.94), (0.96, 0.78, 0.44)), bac=('chene', MIEL))
    for m, s, y, h, ou in baies(c):
        fenetre(b, m, s, y, 1.0, h, rng, ('chene', BRUN), 0.16, 0.11, 0.055, (1, 0), plomb='losanges', volets=vol if ou != 'arriere' else None, fleurs=fl if ou != 'arriere' else None, mur_=('crepi', OC), linteau=0.02, vb=v)
    for m in c.murs:
        crepir(b, m, OC, rng=rng, y0=0.55, sale=0.28)
        appareiller(b, m.decale(0.07), 0, 0.58, rng, 0.29, (0.42, 0.80), 'taille', PI * 0.95, (0.0, 0.02), 0.020, 0.010, 0.05, mousse=0.10)
        for u in [(0, m.long)] if m is not c.avant else [(0, A - 1.26), (A + 1.26, W)]:
            poutre(b, 'taille', m.at(u[0], 0.60, 0.02), m.at(u[1], 0.60, 0.02), 0.20, 0.06, UP, PI * 1.08, 0.012, rng)
        P_ = appuyer(m, 1.15)
        mo = motifs(m, P_, ['x', '.', 'x'], ['.', '='], '/', 0.135)
        if m is c.avant:
            i = next(i for i in range(len(P_) - 1) if P_[i] < A < P_[i + 1])
            colombage(b, m, 0.62, 2.78, P_[:i + 1], mo[:i], rng, BRUN, 0.17, arc=0.08, sabliere=(0.16, 0.18))
            colombage(b, m, 0.62, 2.78, P_[i + 1:], mo[i + 1:], rng, BRUN, 0.17, arc=0.08, sabliere=(0.16, 0.18))
        else:
            colombage(b, m, 0.62, 2.78, P_, mo, rng, BRUN, 0.17, arc=0.08, sabliere=(0.16, 0.18))
        n = max(3, int(round(m.long / 1.15)))
        q = list(np.linspace(0.11, m.long - 0.11, n + 1))
        colombage(b, m, 2.86, H, q, [('^', 'v')[j % 2] for j in range(n)], rng, BRUN, 0.16, arc=0.10, sabliere=(0.18, 0.20))
    for m in (c.droite, c.gauche):
        colombage_pignon(b, m, H, rng, BRUN, entraits=(0.42, 0.72), montants=(-0.62, 0.62, -1.9, 1.9, -3.1, 3.1), arc=0.07)
        frise(b, 2, 'pampre', m.at(0.35, H - 0.10, 0.048), m.at(m.long - 0.35, H - 0.10, 0.048), m.n, 0.15, GRAVE[2])
        medaillon(b, m, m.long / 2, H + 1.05, 0.52, rng, 2, 'soleil', (0.50, 0.15, 0.12), (0.98, 0.80, 0.42), ('chene', BRUN), 0.05)
    # --- la galerie de tuiles au-dessus des fenêtres, ses lanternes
    cv = dict(tint=TU, rang=0.20, large=0.19, forme='ecaille', mousse=0.05)
    for s0, s1 in ((0.10, A - 1.95), (A + 1.95, W - 0.10)):
        appentis(t, c.avant, s0, s1, 2.58, 1.10, 0.52, rng, cv, ('chene', BRUN), 2.15)
        for s in (s0 + 0.55, s1 - 0.55):
            b.merge(lanterne_du_bourg(0.92, rng), c.avant.at(s, 2.50, 0.96))
    # --- le grand toit, le fronton de l'étage en saillie, deux lucarnes
    y = couvrir(t, c, rng, 0.55, 0.60, 'tuile', TU, 0.225, 0.20, 0.018, 'ecaille', 0.10, 0.10, 0.016, bois=('chene', BRUN), coule=0.08)
    faitieres(t, c, rng, y, 0.60, 0.14, 0.36, 'tuile', TU * 1.02, 0.08)
    rives(t, c, rng, y, 0.62, 0.55, 0.28, 0.055, 'chene', BRUN * 1.1, (2, 'pampre', GRAVE[2]))
    LW, LH, LP, SA = 4.7, 1.75, 1.02, 0.62

    def fronton(L, f):
        n = f.long
        for s_ in (0.98, n - 0.98):
            fenetre(L, f, s_, (f.haut - 1.02) * 0.62, 0.80, 1.02, rng, ('chene', BRUN), 0.012, 0.09, 0.05, (1, 0), 0.036, 'losanges', mur_=('crepi', OC), vb=v2, percer=False, n=0.035, plomb_pas=0.13)
        for s_ in (1.66, n - 1.66, 0.40, n - 0.40):
            piece(L, f, (s_, 0.1), (s_, f.haut), 0.13, 0.13, BRUN, rng, 0.05)
        piece(L, f, (0, 0.08), (n, 0.08), 0.20, 0.18, BRUN * 1.05, rng, 0.09)
        frise(L, 2, 'pampre', f.at(0.08, 0.08, 0.092), f.at(n - 0.08, 0.08, 0.092), f.n, 0.15, GRAVE[2])
        k = f.pignon * n / 2
        for a_, z_ in (((n / 2, f.haut), (n / 2, f.haut + k - 0.2)), ((n / 2 - 1.05, f.haut), (n / 2, f.haut + 1.05)), ((n / 2 + 1.05, f.haut), (n / 2, f.haut + 1.05)), ((n / 2 - 1.55, f.haut), (n / 2 - 1.55, f.haut + (n / 2 - 1.55) * f.pignon - 0.1)),
                       ((n / 2 + 1.55, f.haut), (n / 2 + 1.55, f.haut + (n / 2 - 1.55) * f.pignon - 0.1))):
            piece(L, f, a_, z_, 0.13, 0.12, BRUN, rng, 0.045)
        luth(L, f.at(n / 2 + 0.02, f.haut + 0.62, 0.11), unit(UP * 0.80 + f.d * 0.6), f.n, 1.35, table=(1.0, 0.84, 0.50))
    v2 = Bag()
    lucarne(t, v, c, 0, rng, LW, LH, 1, -SA, LP, ('crepi', OC), ('chene', BRUN), dict(mat='tuile', tint=TU, rang=0.21, large=0.19, forme='ecaille', mousse=0.05), (1.05, 1.10), 'losanges', (0.42, 0.42), 0.07, rive=('chene', BRUN * 1.1), fronton=fronton,
            volets=None)
    v.merge(v2)
    zf = D / 2 + SA
    yf = c.faite + 0.07 * math.hypot(1, P) - P * zf - 0.12
    f = Mur((-LW / 2, yf - 0.02, D / 2), (LW / 2, yf - 0.02, D / 2), 1)
    quad(t, 'chene', (-LW / 2, yf, D / 2 - 0.1), (LW / 2, yf, D / 2 - 0.1), (LW / 2, yf, zf), (-LW / 2, yf, zf), BRUN * 0.6, two=True)
    for s_ in np.linspace(0.14, LW - 0.14, 9):
        poutre(t, 'chene', f.at(s_, -0.08, -0.05), f.at(s_, -0.08, SA + 0.10), 0.13, 0.16, UP, tints(rng, BRUN, 0.05), 0.015, rng, bouts=1)
    for s_ in (0.16, 1.05, LW - 1.05, LW - 0.16):
        console(t, f, s_, -0.16, SA - 0.02, 0.72, rng, BRUN * 1.05, large=0.16)
    ytop = c.faite + 0.07 * math.hypot(1, P) - P * zf + LH + LP * LW / 2
    epi(t, (0, ytop + 0.10, zf + 0.30), 0.90, rng, 'or', 1.15)
    for x in (-4.6, 4.6):
        lucarne(t, v, c, x, rng, 1.45, 0.92, 1, 1.25, 1.05, ('crepi', OC), ('chene', BRUN), dict(mat='tuile', tint=TU, rang=0.18, large=0.17, forme='ecaille', mousse=0.05), (0.80, 0.80), 'losanges')
    for sx in (-1, 1):
        epi(t, (sx * (A + 0.62), y + 0.05, 0), 0.90, rng, 'or', 1.05)
    cheminee(t, (FOYER[0], 5.6, FOYER[1]), 10.0, 1.05, 1.30, rng, 'brique', chapeau='mitre', mitre=2)
    cheminee(t, (3.6, 6.4, -2.2), 9.6, 0.95, 0.70, rng, 'brique', chapeau='mitre', mitre=2)
    # --- l'enseigne, le grand foudre au-dessus de la porte, la terrasse
    enseigne_chope(b, c.avant, A + 1.62, 3.55, rng, 1.75, 1.05, ('forge', FER), OC * 0.95, n=0.05)
    fd = Bag()
    b.merge(fd.merge(tonneau(0.50, 0.95, 22, 'chene', MIEL, 'laiton', rng)), (-1.60, 3.30, D / 2 + 0.10), matrix=vers(Z))
    signe(b, 2, 'soleil', (-1.60, 3.30, D / 2 + 1.045), Z, 0.52, UP, (0.98, 0.80, 0.42), 0.006)
    console(b, c.avant, A - 1.60, 2.86, 0.90, 0.5, rng, BRUN, large=0.14)
    poutre(b, 'chene', (-2.05, 2.80, D / 2 + 0.55), (-1.15, 2.80, D / 2 + 0.55), 0.24, 0.10, UP, BRUN, 0.014, rng, bouts=1)
    for x, z in ((-4.9, 2.55), (-2.95, 3.15), (4.9, 2.6)):
        table_tonneau(b, (x, 0, D / 2 + z), rng, MIEL, 2, 'laiton')
    for x0, x1 in ((-5.4, -3.4), (3.4, 5.4)):
        banc(b, (x0, 0, D / 2 + 0.55), (x1, 0, D / 2 + 0.55), rng, MIEL)
    for sg in (-1, 1):
        q = np.array((sg * 6.3, 0, D / 2 + 3.7))
        poutre(b, 'chene', q, q + UP * 3.25, 0.13, 0.13, Z, BRUN, 0.015, rng)
        boule(b, 'laiton', q + UP * 3.33, 0.09, OR, 12, 7)
        block(b, 'taille', q + UP * 0.10, (0.36, 0.24, 0.36), PI, None, 0.03, 0.005, rng, 0.2)
        guirlande(b, q + UP * 3.15, (sg * 2.2, 3.78, D / 2 + SA + 0.1), 6, 0.42, rng, 2, 0.62, 1)
        topiaire(b, (sg * 1.75, 0, D / 2 + 1.05), rng, 1.05, 0.32)
    grimpante(b, c.avant, 0.45, 0.02, 2.5, rng, 0.8, 0.07, 'feuillu', (0, 2), (0.80, 0.98, 0.72), 34, (0.20, 0.32), fleurs=((0.94, 0.80, 0.52), 30))
    marches(b, D / 2, 2, 2.7, rng, 'taille', PI, 0.085, 0.45)
    herbes_au_pied(b, c, rng, 100, (4, 5, 7, 2, 6), (0.22, 0.44), (0.94, 1.0, 0.88), [(0, D / 2 + 0.5, 2.0)])
    dedans(b, c, rng, murs=(0.60, 0.50, 0.38), haut=H - 0.1, ou=(-3.0, 1.2, 0.4), force=2.6)


# --- 3. Le Ventre de la baleine --------------------------------------------------------------------------------------------------------------

def os_courbe(b, pts, r, rng, plat=0.72, cotes=9, n=0, up=UP, tint=IVOIRE):
    return tube(b, 'os', pts, r, cotes, n, plat, up, tints(rng, tint, 0.035), rng, bump=0.05, seed=int(rng.integers(99)))


def crane_de_baleine(b, at, rng, k=1.0, yaw=0.0, pitch=0.0):
    """Le crâne d'une baleine franche, la gueule vers +x, la nuque à l'origine ; k = 1 : 3.4 m de long."""
    o = Bag()
    boulder(o, (0.42, 0.08, 0), (0.66, 0.46, 0.82), 7, 3, 'os', IVOIRE, cuts=5, rough=0.05, soft=0.9)
    boulder(o, (0.05, 0.02, 0), (0.34, 0.34, 0.42), 11, 2, 'os', IVOIRE, cuts=5, rough=0.05, soft=0.9)
    x = np.linspace(0.62, 3.30, 13)
    q = (x - 0.62) / 2.68
    haut = 0.30 + 0.42 * np.sin(np.pi * (0.10 + 0.72 * q)) - 0.78 * q ** 1.6
    os_courbe(o, np.stack([x, haut, 0 * x], 1), np.interp(q, (0, 0.3, 0.8, 1), (0.30, 0.20, 0.13, 0.07)), rng, 0.62, 11)
    for s in (-1, 1):
        os_courbe(o, np.stack([x, haut - 0.10 - 0.05 * np.sin(np.pi * q), s * (0.46 * (1 - q) ** 0.8 + 0.05)], 1), np.interp(q, (0, 0.5, 1), (0.16, 0.10, 0.055)), rng, 0.6)
        xm = np.linspace(0.25, 3.38, 15)                                                                                  # les deux branches de la mâchoire, arquées vers dehors
        w = (xm - 0.25) / 3.13
        os_courbe(o, np.stack([xm, -0.34 - 0.34 * np.sin(np.pi * w * 0.9) + 0.02 * w, s * (0.74 * (1 - w ** 2.6) + 0.42 * np.sin(np.pi * w) + 0.05)], 1), np.interp(w, (0, 0.12, 0.6, 1), (0.21, 0.15, 0.12, 0.09)), rng, 0.8, 10)
        boulder(o, (0.62, -0.06, s * 0.70), (0.17, 0.14, 0.10), 5, 2, 'lisse', (0.10, 0.09, 0.09), rough=0.02, soft=1.0)                      # l'orbite
        os_courbe(o, [(0.42, 0.16, s * 0.62), (0.62, 0.14, s * 0.84), (0.86, 0.02, s * 0.78)], (0.10, 0.09, 0.06), rng, 0.8, 8, 8)
        n = 34                                                                                                           # les fanons, une frange sombre
        for i in range(n):
            u = 0.10 + 0.84 * i / n
            xx = 0.62 + 2.68 * u
            y1 = float(np.interp(xx, x, haut)) - 0.16
            z1 = s * (0.46 * (1 - u) ** 0.8 + 0.05)
            L = (0.62 * math.sin(math.pi * (0.12 + 0.80 * u)) + 0.10)
            a, z_ = np.array((xx, y1, z1)), np.array((xx + 0.03, y1 - L, z1 + s * 0.16 * math.sin(math.pi * u)))
            d = np.array((0.032, 0, 0))
            c = np.asarray(tints(rng, (0.30, 0.27, 0.25), 0.14, 0.01))
            for sg in (1, -1):
                quad(o, 'basane', *( (z_ - d, z_ + d, a + d, a - d) if sg * s > 0 else (z_ + d, z_ - d, a - d, a + d)), c)
    return b.merge(o, at, yaw, pitch=0.0, roll=pitch, scale=k)


def baleine(e):
    b, v, t, rng = e.partie('murs'), e.partie('vitres'), e.partie('toit'), e.rng
    c = Corps(W, D, H, P)
    BL, SAR = np.array((0.94, 0.94, 0.91)), np.array((0.30, 0.44, 0.46))
    OC, GR = np.array((0.90, 0.82, 0.68)), np.array((0.66, 0.67, 0.69))
    porte(b, c.avant, A, 2.0, 2.7, rng, ('blanc', SAR), ('blanc', BL), 0.18, 0.40, 64, 'z', ((0.50, 0.58, 0.62), 'droit'), mur_=('blanc', BL), deux=True, seuil=None)
    vol = dict(tint=SAR, mat='blanc', sorte='z', ferrure=None, ouvert=168)
    for m, s, y, h, ou in baies(c):
        fenetre(b, m, s, y, 1.0, h, rng, ('blanc', BL), 0.14, 0.11, 0.06, (1, 1), volets=vol if ou != 'arriere' else None, mur_=('blanc', BL), linteau=0.06, vb=v)
    for m in c.murs:
        haut = float(m.top(m.long / 2))
        span = (lambda y, m=m: (0.0, m.long) if y <= m.haut or not m.pignon else ((y - m.haut) / m.pignon, m.long - (y - m.haut) / m.pignon))
        Ch.siding(b, m.at, m.n, span, haut, m.trous, 'blanc', OC, 0.185, rng, 0.022, 0.62, 0.06)
        moellons(b, m.decale(0.07), 0, 0.68, rng, (0.60, 0.32), GR, profond=(0.03, 0.11), mousse=0.25)
        for s in (0.09, m.long - 0.09):
            piece(b, m, (s, 0.64), (s, m.haut), 0.20, 0.10, BL, rng, 0.055, 'blanc')
        if m.pignon:
            piece(b, m, (0.0, H), (m.long, H), 0.22, 0.10, BL, rng, 0.06, 'blanc')
            frise(b, 3, 'vagues', m.at(0.1, H, 0.062), m.at(m.long - 0.1, H, 0.062), m.n, 0.16, (0.36, 0.56, 0.58))
            hublot(b, v, m, m.long / 2, H + 1.55, 0.48, rng, ('blanc', BL))
        else:
            piece(b, m, (0, m.haut - 0.10), (m.long, m.haut - 0.10), 0.20, 0.10, BL, rng, 0.055, 'blanc')
    # --- le toit de bardeaux délavés et la baleine couchée dessus
    TOIT = np.array((0.60, 0.67, 0.72))
    y = couvrir(t, c, rng, 0.55, 0.52, 'bois', TOIT, 0.26, 0.20, 0.020, 'droit', 0.10, 0.10, 0.012, bois=('blanc', BL * 0.8), coule=0.10, vert=(0.72, 0.80, 0.62))
    faitieres(t, c, rng, y, 0.52, 0.12, 0.8, 'bois', TOIT * 0.92, 0.10, mortier=(0.4, 0.42, 0.44))
    rives(t, c, rng, y, 0.54, 0.55, 0.30, 0.055, 'blanc', BL, (3, 'cordage', (0.96, 0.95, 0.88)))
    x0, x1 = 6.65, -8.9
    ech = lambda x: y + 0.20 - 0.10 * (1 - min(abs(x) / (A + 0.5), 1) ** 2) + 0.95 * max(0.0, (-6.6 - x) / 2.3) ** 1.6 + 0.10 * max(0.0, (x - 6.0) / 1.5)
    n = 41
    k_ = 1.0 - 0.74 * np.linspace(0, 1, n) ** 1.7                                                                            # l'écart suit la taille : pas de trou vers la queue
    xs = x0 + (x1 - x0) * np.concatenate([[0], np.cumsum((k_[1:] + k_[:-1]) / 2)]) / ((k_[1:] + k_[:-1]) / 2).sum()
    for i, x in enumerate(xs):                                                                                                # les vertèbres, de la nuque à la queue
        q = i / (n - 1)
        k = float(k_[i])
        d = unit((-0.05, ech(x - 0.05) - ech(x), 0))
        u = unit(np.cross(Z, d)) * (1 if np.cross(Z, d)[1] > 0 else -1)
        o = np.array((x, ech(x), 0))
        tournage(t, 'os', [(0.0, -0.15 * k), (0.185 * k, -0.15 * k), (0.15 * k, -0.06 * k), (0.15 * k, 0.06 * k), (0.185 * k, 0.15 * k), (0.0, 0.15 * k)], o, d, 11, tints(rng, IVOIRE, 0.05), rng)
        if q < 0.93:
            h_ = (0.50 * math.sin(math.pi * min(0.25 + q, 1.0)) + 0.10) * (1 if q > 0.05 else 0.6)
            poutre(t, 'os', o + u * 0.12 * k, o + u * (0.14 * k + h_) + d * 0.10, 0.055, 0.17 * k, d, tints(rng, IVOIRE, 0.05), 0.02, rng, scale=None)
            for s in (-1, 1):
                L = 0.52 * k
                poutre(t, 'os', o + Z * s * 0.13 * k, o + Z * s * (0.13 * k + L) - UP * 0.30 * L, 0.15 * k, 0.05, UP, tints(rng, IVOIRE, 0.05), 0.016, rng)
    for i in range(12):                                                                                                      # les côtes, posées sur les deux pans
        x = 5.45 - i * 0.80
        L = (D / 2 + 0.78) * (0.62 + 0.38 * math.sin(math.pi * min(1.0, 0.18 + i / 12)))
        if i < 1:
            L *= 0.9
        for s in (-1, 1):
            w = np.linspace(0, 1, 13)
            z = 0.12 + (L - 0.12) * np.sin(w * np.pi / 2) ** 0.92
            toit_ = c.faite + 0.09 - P * z - 0.10 * (1 - np.clip(np.abs(x) / A, 0, 1) ** 2) * (1 - z / (D / 2 + 0.55))
            yy = toit_ + 0.13 + 0.34 * np.sin(np.pi * w) ** 0.8 - 0.30 * np.maximum(0, (w - 0.86) / 0.14) ** 2 * (L > D / 2 + 0.3)
            xx = x + 0.62 * np.sin(np.pi * w ** 0.9) - 0.42 * w + rng.normal(0, 0.02)
            os_courbe(t, np.stack([xx, yy, s * z], 1), np.interp(w, (0, 0.1, 0.6, 1), (0.085, 0.105, 0.085, 0.045)), rng, 0.62, 8, 0, X)
        if i % 3 == 1:                                                                                                       # amarrées au faîte
            for s in (-1, 1):
                q = np.array([(x - 0.06, ech(x) + 0.05, s * 0.05), (x - 0.02, ech(x) - 0.10, s * 0.32), (x + 0.03, c.faite - P * 0.75 + 0.12, s * 0.75)])
                cord(t, spline(q, 9), 0.018, 5, 0.9)
    crane_de_baleine(t, (6.75, y + 0.38, 0), rng, 1.05, 0, -14)
    # --- le porche : une demi-barque retournée sur des côtes
    def S(u, f):
        u, f = np.broadcast_arrays(np.asarray(u, float), np.asarray(f, float))
        g = np.maximum(np.sin(np.clip(u, 0, 1) * np.pi), 0) ** 0.5 * 0.94 + 0.06
        g = g * np.interp(u, (0, 0.04, 0.96, 1.0), (0.10, 1, 1, 0.55))
        a = f * np.pi / 2
        x = 2.55 - 5.1 * u - 0.24 * np.cos(np.pi * u) * (1 - f)
        yb = 2.92 + 0.16 * np.abs(2 * u - 1) ** 2.2 + (1.02 - 0.14 * np.abs(2 * u - 1) ** 3) * np.sin(a) ** 0.92
        return np.stack([x, yb, 1.02 * g * np.cos(a) ** 0.80], -1)
    q = Bag()
    bordage_retourne(q, S, 8, ((0.24, 0.42, 0.45), BL, BL * 0.98, (0.70, 0.20, 0.15), BL, BL * 0.97, BL * 0.95, BL * 0.95), rng)
    quille = np.stack([S(u, 1.0) for u in np.linspace(0.0, 1.0, 15)]) + (0, 0.030, 0)
    prisme(q, 'bois', quille, pan(0.07, 0.13, 0.012), Z, np.asarray(DERIVE) * 0.92, None, rng)
    for s in (1, -1):
        prisme(q, 'blanc', np.stack([S(u, 0.0) for u in np.linspace(0.0, 1.0, 17)]) * (1, 1, s) + (0, 0, s * 0.014), pan(0.06, 0.06, 0.010), Y, SAR, None, rng)
    for u in (0.14, 0.28, 0.42, 0.58, 0.72, 0.86):
        r = np.stack([S(u, w) for w in np.linspace(0, 1, 7)])
        prisme(q, 'bois', np.concatenate([r, (r * (1, 1, -1))[::-1][1:]]) - (0, 0.05, 0), pan(0.045, 0.045, 0.006), X, np.asarray(DERIVE) * 0.85, None, rng)
    b.merge(q, (0, 0, D / 2 + 0.98))
    for sg in (-1, 1):
        for x, z, zz in ((1.62, 1.72, 1.86), (1.62, 0.12, 0.20)):
            u = np.linspace(0, 1, 11)
            if z > 1:
                os_courbe(b, np.stack([sg * (x + 0.30 * np.sin(np.pi * u)), -0.1 + 3.12 * u, np.full(11, D / 2 + z)], 1), (0.135, 0.105, 0.10, 0.085), rng, 0.78, 10, 0, X)
        ligature(b, (sg * 1.66, 2.86, D / 2 + 1.72), UP, 0.11, 0.16, 0.016)
        b.merge(lanterne(3, 1.35, rng), (sg * 1.25, 2.86, D / 2 + 1.80))
    enseigne_chope(b, c.avant, A + 3.43, 3.55, rng, 1.65, 1.0, ('laiton', BRONZE), OC, ('laiton', BRONZE), n=0.06)
    # --- à terre : filets, avirons, barils, casiers, une ancre
    m = c.avant
    P_ = np.stack([m.at(np.linspace(0.35, 3.25, 13), np.full(13, 3.86 - 0.42 * k / 7 * 1.6) - 0.20 * np.sin(np.linspace(0, np.pi * 2, 13)) ** 2 * (1 - k / 9), np.full(13, 0.13 + 0.012 * k)) for k in range(8)], 1)
    filet_jete(b, P_, (0.50, 0.60, 0.56), 0.85, (1, 4, 7, 10), rng)
    for s, yy, ton in ((0.85, 3.15, (0.44, 0.66, 0.60)), (1.8, 2.95, (0.40, 0.60, 0.66)), (2.75, 3.18, (0.56, 0.70, 0.56))):
        boule(b, 'verre', m.at(s, yy, 0.28), 0.14, ton, 14, 9)
        tour_de_corde(b, m.at(s + 0.145 * np.sin(np.linspace(0, 6.28, 14)), yy + 0.145 * np.cos(np.linspace(0, 6.28, 14)), np.full(14, 0.28)), 0.008)
    cheminee(t, (FOYER[0] + 0.1, 5.4, FOYER[1] - 1.5), 9.35, 0.95, 1.10, rng, 'chaux', BL * 0.92, 'plat')
    for z in (-0.28, 0.28):
        tournage(t, 'tuile', [(0.13, 0), (0.13, 0.05), (0.11, 0.08), (0.10, 0.38), (0.125, 0.42), (0.125, 0.47), (0.09, 0.47), (0.09, 0.2)], (FOYER[0] + 0.1, 9.45, FOYER[1] - 1.5 + z), Y, 12, (0.66, 0.40, 0.31), rng)
    table_tonneau(b, (-4.9, 0, D / 2 + 2.0), rng, DERIVE, 3, 'corde')
    table_tonneau(b, (-2.85, 0, D / 2 + 2.9), rng, DERIVE, 3, 'corde')
    banc(b, (-5.6, 0, D / 2 + 0.55), (-3.4, 0, D / 2 + 0.55), rng, DERIVE)
    for x, z, k in ((4.2, 0.70, 1.0), (4.95, 0.62, 0.92)):
        b.merge(tonneau(0.33 * k, 0.92 * k, 18, 'chene', DERIVE, 'corde', rng), (x, 0, D / 2 + z))
    nasse(b, (5.85, 0.30, D / 2 + 0.75), 0.85, 0.28, rng, 12)
    nasse(b, (5.80, 0.84, D / 2 + 0.70), 0.76, 0.26, rng, -10)
    from e103_manoir import ancre_marine
    ancre_marine(b, (3.15, 0.02, D / 2 + 0.58), rng, 1.75, -14, 8)
    q0, q1 = np.array((-6.6, 0, D / 2 + 3.9)), np.array((-1.72, 2.95, D / 2 + 1.85))
    os_courbe(b, np.stack([np.full(9, q0[0]) + 0.35 * np.sin(np.linspace(0, 3.14, 9)), np.linspace(-0.1, 3.3, 9), np.full(9, q0[2])], 1), (0.12, 0.09, 0.08, 0.05), rng, 0.8, 9, 0, Z)
    guirlande(b, (q0[0], 3.2, q0[2]), q1, 6, 0.40, rng, 3, 0.95, 1)
    dalles(b, [(0.0, D / 2 + 0.65, 2.5, 0.8), (0.3, D / 2 + 1.5, 2.1, 0.75), (-0.4, D / 2 + 2.4, 1.7, 0.8), (0.4, D / 2 + 3.2, 1.2, 0.6)], rng, (0.80, 0.82, 0.84))
    herbes_au_pied(b, c, rng, 100, (6, 7, 6), (0.26, 0.55), (0.96, 0.98, 0.86), [(0, D / 2 + 0.5, 2.2)])
    dedans(b, c, rng, murs=(0.60, 0.58, 0.50), plancher=('bois', DERIVE), haut=H - 0.1, ou=(-3.0, 1.2, 0.4), force=2.6)


CHOIX = {'numero': 104, 'element': "La taverne", 'boite': (W + 1.6, 9.5, D + 1.6), 'choix': {
    1: {'titre': 'La halle des brumes', 'texte': "grande halle de bois noir, dragons croisés, boucliers, lanterneau à fumée, braseros", 'fait': halle},
    2: {'titre': "L'auberge du Luth d'or", 'texte': "torchis ocre et pans de bois, étage en saillie, galerie de tuiles, terrasse aux lanternes", 'fait': auberge},
    3: {'titre': 'Le Ventre de la baleine', 'texte': "planches ocre, une baleine entière en os couchée sur le toit, porche en barque retournée", 'fait': baleine}}}


def rang(scene=2, haut=4.3, demi=8.8, detail=((-1.2, 5.4, 4.6), 3.4, 24), porche=2.9, look_x=0.1, **k):
    vue = {'scene': scene, 'creux': [-A, A, -D / 2, D / 2], 'look': [look_x, haut, 0.3], 'lentille': 28, **k}
    gens = [['patron', 1.35, 8.4, 24, 1, ''], ['musician', -1.75, 9.3, 40, 2, ''], ['burgher', -4.2, 9.4, 200, 5, '']]
    return [(980, [{**vue, 'cap': 28, 'plongee': 6, 'half': demi, 'large': 1.28, 'gens': gens}, {**vue, 'cap': -146, 'plongee': 10, 'half': demi, 'large': 0.98}]),
            (660, [{**vue, 'look': [0.3, 2.35, D / 2 + 0.8], 'half': porche, 'cap': 14, 'plongee': 2, 'large': 0.92}, {**vue, 'look': list(detail[0]), 'half': detail[1], 'cap': detail[2], 'plongee': 4, 'large': 1.0},
                   {**vue, 'nuit': 1, 'cap': 24, 'plongee': 6, 'half': demi - 0.2, 'large': 1.22, 'gens': gens}])]


VUES = {'groupe_haut': 560, 'jeu': {'decor': 'maison:tavern', 'cap': 30, 'plongee': 10}, 'groupe': [('r0_0', 1.0)], 'rangs': rang()}
CHOIX['choix'][2]['vues'] = {'rangs': rang(detail=((3.3, 3.2, 6.2), 2.6, 30))}
CHOIX['choix'][3]['vues'] = {'rangs': rang(3, detail=((7.2, 8.2, 0.6), 3.1, 38), look_x=0.4)}

if __name__ == '__main__':
    sortir(CHOIX, sys.argv)
