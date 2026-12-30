"""138. La couronne : ce que tout le monde voit flotter au-dessus de celui qui l'a prise. Un cercle de 22 cm de rayon, 9 cm de haut, 23 avec ses
pointes, l'origine au milieu de sa base ; son devant vers -z. Une seule pièce : « couronne ».
python e138_couronne.py <dossier> [choix] [brouillon]"""
import sys

from atelier_divers import *  # noqa: F401,F403

R, BANDE = 0.220, 0.090
PERLE = (0.86, 0.835, 0.80)


def dehors(a):
    return np.array((math.sin(a), 0.0, math.cos(a)))


def cercle(b, mat, tint, r=R, y0=0.0, y1=BANDE, epais=0.008, n=48, bord=0.0025):
    """Le bandeau : face du dehors, tranches rabattues, face du dedans."""
    c = teinte(tint)
    ruban_rond(b, mat, [(r - bord, y0), (r, y0 + bord), (r, y1 - bord), (r - bord, y1)], n, c)
    ruban_rond(b, mat, [(r - bord, y1), (r - epais, y1), (r - epais, y0), (r - bord, y0)], n, c * 0.62)


# --- 138.1 ----------------------------------------------------------------------------------------------------------

def corbeaux(e):
    b, rng = e.partie('couronne'), e.rng
    cercle(b, 'acier_noir', 0.95)
    frise_autour(b, 1, 'tresse', lambda y: R, 0.021, 0.069, 1.0, 48, 0.0012)
    for y, g in ((0.010, 0.0088), (0.080, 0.0088)):
        barre_torse(b, 'acier_noir', R + 0.001, y, g, 22, np.array((1.35, 1.35, 1.38)))
    # les plumes forgées, une longue, une courte ; celles des côtés se couchent vers l'arrière, chacune dans une douille à braise
    n = 22
    for k in range(n):
        a = TAU * k / n
        if k in (0, 1, n - 1):
            continue                                                                          # la place du corbeau
        o = dehors(a)
        long_ = k % 2 == 0
        s = 1 if a < math.pi else -1
        fuite = abs(math.sin(a)) * 0.16
        haut = (0.158 if long_ else 0.122) * (1.0 + 0.04 * math.cos(a))
        plume_d_acier(b, o * (R + 0.001) + Y * 0.086, unit(Y + np.cross(Y, o) * s * fuite), o, haut, 0.047 if long_ else 0.040, rng, 0.25 if long_ else 0.36, 0.08, s, 2 if long_ else 1)
        if long_:
            boule(b, 'braise', o * (R + 0.0080) + Y * 0.0865, 0.0066, 1.0, 7, 5)
        tournage(b, 'argent_vieux', [(0.0072, 0.004), (0.0062, 0.012), (0.0052, 0.020), (0.0066, 0.023), (0.0044, 0.026)], o * (R + 0.001) + Y * 0.082, Y, 7, 1.0)
    # les braises, tenues par quatre griffes
    for k in range(6):
        a = TAU * k / 6
        o = dehors(a)
        gros = k == 0
        r = 0.027 if gros else 0.0185
        cabochon(b, 'braise', o * (R + 0.002) + Y * 0.045, o, r, 0.62, 1.0, 1.0, 14, 4, serti=('argent_vieux', 0.80, 0.34))
        for q in range(4):
            w = TAU * (q + 0.5) / 4
            m = face(o)
            p = m @ np.array((math.cos(w), math.sin(w), 0.0))
            at = o * (R + 0.002) + Y * 0.045
            tube(b, 'acier_noir', [at + p * r * 1.42 + o * 0.001, at + p * r * 1.22 + o * r * 0.46, at + p * r * 0.80 + o * r * 0.70], (0.0052, 0.0042, 0.0012), 5, 5, tint=0.95, caps=False)
    # le corbeau qui prend son vol, la grosse braise entre ses serres
    sculpture(b, 'envol', 'argent_vieux', (0, 0.080, R + 0.010), Z, Y, 0.1, (0.66, 0.66, 0.69), 5200, taille=0.98, creux=0.30, grain=0.5)
    for s in (-1, 1):
        rivet(b, np.array((s * 0.0112, 0.080 + 0.0762 * 0.98, R + 0.010 + 0.0502 * 0.98)), (s, 0.1, 0.25), 0.0034, 'braise', 1.0, 0.8, 7)
    b.halos.append([0, 0.10, 0, 'ff7a30', 0.55])
    b.lights.append([0, 0.09, R + 0.12, 'ff6a26', 1.6, 0.8])
    e.pose, e.force, e.moins = False, 0.66, 0.30
    retourner(e)


# --- 138.2 ----------------------------------------------------------------------------------------------------------

def tourelle(b, at, haut, r, o, rng):
    """Une tour d'orfèvre, crénelée, une perle à la place du toit."""
    t = Bag()
    prof = np.array([(1.34, 0.0), (1.34, 0.045), (1.05, 0.10), (0.94, 0.58), (1.04, 0.62), (1.34, 0.72), (1.34, 0.80), (1.06, 0.80), (1.02, 0.74), (0.0, 0.74)]) * (r, haut)
    tournage(t, 'or_royal', prof, cotes=14, tint=1.0)
    for k in range(7):
        a = TAU * (k + 0.5) / 7
        d = dehors(a)
        block(t, 'or_royal', d * r * 1.20 + Y * haut * 0.855, (r * 0.62, haut * 0.13, r * 0.30), 1.0, turn(math.degrees(a)), 0.0012)
    for k in range(4):                                                                        # les baies, éclairées de rouge
        a = TAU * k / 4 + math.atan2(o[0], o[2])
        d = dehors(a)
        m = face(d)
        for y, h, w in ((0.40, 0.155, 0.28),):
            q = np.array([(-w, -h), (w, -h), (w, h * 0.45), (0, h * 1.15), (-w, h * 0.45)]) * (r, haut)
            v = np.stack([q[:, 0], q[:, 1], 0 * q[:, 0]], 1) @ m.T + d * (r * 1.02) + Y * haut * y
            t.add('rubis', v, [(0, 1, 2), (0, 2, 3), (0, 3, 4)], q / 0.14 + 0.3, 1.0, np.repeat(d[None], 5, 0))
            tube(t, 'or_royal', np.vstack([v, v[:1]]) + d * 0.0006, 0.0014, 4, up=np.repeat(d[None], 6, 0), tint=1.0, caps=False)
    boule(t, 'nacre', (0, haut * 0.98, 0), r * 0.98, PERLE, 14, 9)
    lean = unit(Y + o * 0.16)
    return b.merge(t, at, matrix=vers(lean, o))


def hauts_bourgs(e):
    b, rng = e.partie('couronne'), e.rng
    cercle(b, 'or_royal', 1.0)
    frise_autour(b, 2, 'quatrefeuilles', lambda y: R, 0.018, 0.070, 1.0, 48, 0.0010)
    for y, g in ((0.0165, 0.0032), (0.0715, 0.0032)):
        ruban_rond(b, 'or_royal', [(R, y - g), (R + g, y), (R, y + g)], 48, 1.0)
    for k in range(40):                                                                        # un rang de perles au pied
        a = TAU * (k + 0.5) / 40
        boule(b, 'nacre', dehors(a) * (R + 0.002) + Y * 0.0075, 0.0086, PERLE, 6, 4)
    ruban_rond(b, 'or_royal', [(R, 0.076), (R + 0.0065, 0.079), (R + 0.0078, 0.0865), (R + 0.0040, 0.093), (R - 0.004, 0.0935)], 48, 1.0)
    # le bonnet de velours, en douze côtes, un cordon d'or dans chaque creux
    A = np.linspace(0, TAU, 73)
    t = np.linspace(0, 1, 9)
    prof_r = (R - 0.012) * np.cos(t * np.pi / 2) ** 0.62
    prof_y = 0.050 + 0.128 * np.sin(t * np.pi / 2) ** 0.78 - 0.012 * t ** 6
    puff = 1 + 0.055 * (np.abs(np.sin(6 * A))[:, None] - 0.5) * np.sin(np.pi * np.clip(t * 1.02, 0, 1))[None]
    P = np.stack([np.sin(A)[:, None] * prof_r * puff, prof_y[None] + 0.010 * (np.abs(np.sin(6 * A))[:, None] - 0.5) * np.sin(np.pi * t)[None], np.cos(A)[:, None] * prof_r * puff], -1)
    shade = (0.62 + 0.46 * np.abs(np.sin(6 * A))[:, None] ** 0.7) * np.ones(9)[None]
    sheet_ronde(b, 'velours', P, np.clip(shade, 0, 1)[..., None] * np.ones(3))
    dessous = P * (0.985, 1, 0.985) - Y * 0.004
    sheet_ronde(b, 'velours', dessous[::-1], 1.0)
    for k in range(12):
        i = k * 6
        cord_ = P[i, :8] + unit(P[i, :8] - (0, 0.05, 0)) * 0.0024
        tube(b, 'or_royal', cord_, 0.0026, 5, tint=0.95, caps=False)
    top = float(prof_y[-1])
    tournage(b, 'or_royal', np.array([(1.0, 0.0), (1.1, 0.12), (0.8, 0.30), (0.45, 0.42), (0.55, 0.52), (0.0, 0.54)]) * (0.026, 0.030), (0, top - 0.002, 0), cotes=14)
    boule(b, 'nacre', (0, top + 0.024, 0), 0.0125, PERLE, 9, 6)
    # les pierres et les tours
    for k in range(6):
        a = TAU * k / 6
        o = dehors(a)
        gros = k == 0
        cabochon(b, 'rubis', o * (R + 0.001) + Y * 0.0445, o, 0.0205 if not gros else 0.0235, 0.60, 1.22 if not gros else 1.16, 1.0, 14, 4, serti=('or_royal', 1.0, 0.26), griffes=8)
        tourelle(b, o * (R + 0.001) + Y * 0.090, 0.104 if not gros else 0.118, 0.0195 if not gros else 0.0225, o, rng)
        a2 = a + TAU / 12
        o2 = dehors(a2)
        # entre deux tours : un arc brisé, trois lobes, une perle
        for s in (-1, 1):
            q = []
            for u in np.linspace(0, 1, 9):
                w = a2 + s * (TAU / 12 - 0.105) * (1 - u) ** 1.0 * (1 - 0.18 * math.sin(math.pi * u))
                q.append(dehors(w) * (R + 0.002 + 0.010 * u) + Y * (0.094 + 0.062 * u ** 0.62))
            tube(b, 'or_royal', q, (0.0044, 0.0038, 0.0034), 6, tint=1.0, caps=False)
        m = o2 * (R + 0.0075) + Y * 0.1235
        anneau(b, 'or_royal', m, o2, 0.0165, 0.0026, 1.0, 14, 5)
        tube(b, 'or_royal', [m + Y * 0.0165, m + Y * 0.030 + o2 * 0.002], 0.0024, 5, tint=1.0, caps=False)
        for s in (1, -1):
            cabochon(b, 'rubis', m, o2 * s, 0.0135, 0.55, 1.0, 1.0, 10, 3)
        for w in (0, 120, 240):
            q = math.radians(w + 90)
            boule(b, 'or_royal', m + (math.cos(q) * np.cross(Y, o2) + math.sin(q) * Y) * 0.0165, 0.0036, 1.0, 6, 4)
        tournage(b, 'or_royal', np.array([(0.5, 0.0), (1.0, 0.25), (0.45, 0.5), (0.6, 0.7), (0.0, 0.8)]) * (0.0105, 0.016), o2 * (R + 0.012) + Y * 0.152, unit(Y + o2 * 0.16), 8)
        boule(b, 'nacre', o2 * (R + 0.0155) + Y * 0.174, 0.0112, PERLE, 8, 6)
        cabochon(b, 'rubis', o2 * (R + 0.001) + Y * 0.0445, o2, 0.0100, 0.70, 1.0, 1.0, 10, 3, serti=('or_royal', 1.0, 0.36))
    b.halos.append([0, 0.10, 0, 'ffcf70', 0.42])
    e.pose, e.force, e.moins = False, 0.66, 0.30
    retourner(e)


# --- 138.3 ----------------------------------------------------------------------------------------------------------

def marees(e):
    b, rng = e.partie('couronne'), e.rng
    n = 60
    ond = lambda a, r, h: (r * (1 + 0.006 * np.sin(5 * a + 1)), h + 0.0040 * np.sin(6 * a) * step(0.045, 0.09, h))
    ruban_rond(b, 'ivoire', [(R - 0.003, 0.0), (R, 0.003), (R + 0.001, 0.045), (R, 0.087), (R - 0.003, 0.090)], n, 1.0, ondule=ond)
    ruban_rond(b, 'ivoire', [(R - 0.003, 0.090), (R - 0.010, 0.089), (R - 0.010, 0.001), (R - 0.003, 0.0)], n, (0.70, 0.66, 0.60), ondule=ond)
    frise_autour(b, 3, 'vagues', lambda y: R + 0.0016, 0.022, 0.073, 1.0, 48, 0.0014, mat='gravure3')
    for y in (0.0065, 0.0165):                                                                  # deux tours de corde au pied
        a = np.linspace(math.pi, 3 * math.pi, 61)                                              # le raccord à l'arrière
        cord(b, np.stack([np.sin(a) * (R + 0.003), y + 0.0008 * np.sin(9 * a), np.cos(a) * (R + 0.003)], 1), 0.0062, 6, (0.95, 0.90, 0.80))
    a = np.linspace(math.pi, 3 * math.pi, 61)
    cord(b, np.stack([np.sin(a) * (R + 0.003), 0.0805 + 0.004 * np.sin(6 * a), np.cos(a) * (R + 0.003)], 1), 0.0048, 5, (0.95, 0.90, 0.80))
    for k in range(6):
        a = TAU * k / 6
        o, s = dehors(a), np.cross(Y, dehors(a))
        # une corne torse sur chaque sixième, sauf devant où s'ouvre la coquille
        if k:
            pied = o * (R - 0.004) + Y * 0.074
            pts = [pied, pied + Y * 0.060 + o * 0.008, pied + Y * 0.118 + o * 0.024 + s * 0.004, pied + Y * 0.168 + o * 0.050]
            torse(b, 'ivoire', pts, (0.0150, 0.0118, 0.0074, 0.0012), 3.4, 3, 0.26, np.array([(0.80, 0.70, 0.55), (0.97, 0.94, 0.88), (1.0, 1.0, 0.98)]), 26)
            tournage(b, 'laiton', [(0.0165, -0.010), (0.0190, -0.006), (0.0185, 0.004), (0.0160, 0.009)], pied + Y * 0.006, Y, 12, (0.86, 0.88, 0.96))
            tour_de_corde(b, [pied + Y * 0.020 + 0.0150 * (math.cos(w) * o + math.sin(w) * s) for w in np.linspace(0, TAU, 11)[:-1]], 0.0026, 2, (0.95, 0.90, 0.80), serre=(0, 0.0045, 0))
        # le corail entre deux
        a2 = a + TAU / 12
        o2 = dehors(a2)
        for q, (da, long_, r_) in enumerate(((0.0, 0.066, 0.0098), (-0.10, 0.040, 0.0070), (0.115, 0.036, 0.0066))):
            p = dehors(a2 + da) * (R - 0.005) + Y * 0.080
            branche_de_corail(b, p, Y + dehors(a2 + da) * 0.30 + np.cross(Y, o2) * da * 2.2, long_, r_, rng, 0 if q == 0 else 1, dehors=o2, fourches=3 if q == 0 else 2)
        cabochon(b, 'eau_marine', o2 * (R + 0.002) + Y * 0.0475, o2, 0.0180, 0.62, 0.92, 1.0, 14, 4, serti=('laiton', (0.86, 0.88, 0.96), 0.26))
        if k % 2:
            etoile(b, o * (R + 0.002) + Y * 0.0475, 0.0235, 17 * k, o, (0.70, 0.62, 0.50))
        elif k:
            coquille(b, o * (R + 0.002) + Y * 0.046, o, 0.042, Y, (1.0, 0.98, 0.94))
    # devant : une grande coquille ouverte, sa perle
    m_at = np.array((0, 0.128, R + 0.004))
    coquille(b, m_at, unit((0, -0.10, 1.0)), 0.150, Y, (1.0, 0.92, 0.86), fine=True)
    for s in (-1, 1):
        coquille(b, (s * 0.057, 0.060, R - 0.002), unit((s * 0.30, 0, 1.0)), 0.046, Y, (1.0, 0.96, 0.90))
    boule(b, 'nacre', (0, 0.088, R + 0.034), 0.0250, PERLE, 16, 11)
    tour_de_corde(b, [np.array((math.cos(w) * 0.0225, 0.0745 + 0.002 * math.sin(w), R + 0.0325 + math.sin(w) * 0.0215)) for w in np.linspace(0, TAU, 15)[:-1]], 0.0030, 2, (0.95, 0.90, 0.80), serre=(0, 0.0052, 0))
    b.halos.append([0, 0.10, 0, '9ff0dc', 0.50])
    e.pose, e.force, e.moins = False, 0.66, 0.30
    retourner(e)


# --- Planche --------------------------------------------------------------------------------------------------------

CHOIX = {'numero': 138, 'element': 'La couronne', 'boite': (0.49, 0.235, 0.49), 'choix': {
    1: {'titre': 'La couronne des corbeaux', 'texte': 'un cercle de fer noir et d’argent tressé, des plumes forgées en guise de pointes, des braises tenues par des griffes, un corbeau qui s’envole', 'fait': corbeaux},
    2: {'titre': 'La couronne des hauts bourgs', 'texte': 'l’or d’un vrai roi : six tours crénelées coiffées de perles, des rubis, des arcs ajourés et un bonnet de velours rouge', 'fait': hauts_bourgs},
    3: {'titre': 'La couronne des marées', 'texte': 'un cercle d’ivoire gravé de vagues, des cornes torses et du corail rouge, une grande perle dans sa coquille, du verre de mer', 'fait': marees}}}

ROI = {'x': 0, 'z': 0, 'qui': 3, 'armure': 1, 'arme': 'sword', 'cap': 14}


def _roi(**k):
    return [{**ROI, **k}]


VUES = {
    'avant': (330, [
        {'decor': 'couronne', 'cap': 28, 'plongee': 14, 'marge': 1.16, 'large': 0.9, 'mot': 'seule'},
        {'vide': 1, 'scene': 2, 'joueurs': _roi(couronne='jeu'), 'look': [0, 1.83, 0], 'half': 0.60, 'cap': 0, 'plongee': 3, 'large': 1.1, 'mot': 'sur un joueur'},
        {'vide': 1, 'scene': 2, 'nuit': 1, 'joueurs': _roi(couronne='jeu'), 'look': [0, 1.83, 0], 'half': 0.60, 'cap': 0, 'plongee': 3, 'large': 1.1, 'mot': 'la nuit'},
        {'vide': 1, 'scene': 2, 'joueurs': _roi(couronne='jeu', taille=2.7), 'look': [0, 2.3, 0], 'half': 2.6, 'cap': 0, 'plongee': 4, 'large': 1.1, 'mot': 'de loin, elle grossit'}]),
    'rangs': [
        (620, [{'cap': 204, 'plongee': 13, 'marge': 1.05, 'large': 1.25}, {'vide': 1, 'scene': 2, 'joueurs': _roi(couronne='{modele}'), 'look': [0, 1.93, 0], 'half': 0.42, 'cap': 0, 'plongee': 3, 'large': 0.85}]),
        (400, [{'cap': 180, 'plongee': 5, 'look': [0, 0.105, -0.12], 'half': 0.125, 'large': 1.0},
               {'cap': 214, 'plongee': 40, 'marge': 1.06, 'large': 0.95},
               {'cap': 150, 'plongee': -24, 'marge': 1.06, 'large': 0.95},
               {'vide': 1, 'scene': 2, 'nuit': 1, 'joueurs': _roi(couronne='{modele}'), 'look': [0, 1.88, 0], 'half': 0.56, 'cap': 0, 'plongee': 3, 'large': 1.0},
               {'vide': 1, 'scene': 2, 'joueurs': _roi(couronne='{modele}', taille=2.7), 'look': [0, 2.3, 0], 'half': 2.6, 'cap': 0, 'plongee': 4, 'large': 0.85, 'mot': 'de loin'}])]}

if __name__ == '__main__':
    sortir(CHOIX, sys.argv)
