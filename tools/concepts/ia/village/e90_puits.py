"""90. Le puits du village et sa cloche d'alarme : l'anneau de pierre (rayon 1.2), le toit (2.6 x 1.6, faîte à 3 m), le campanile (faîte à 4.55 m) et sa hampe (6.35 m).
Trois parties : « puits », « cloche » (se balance autour de x, l'axe à 3.90 m) et « fanion » (aux couleurs du village).
python e90_puits.py <dossier> [choix] [brouillon]"""
import sys

from atelier import *  # noqa: F401,F403
from objets import *  # noqa: F401,F403

AXE, FAITE, HAMPE = 3.90, 2.98, 6.35


def pans(b, large, demi, haut, bas, rangs, mat, tint, rng, dessous, taille=0.165, epais=0.018, forme='droit', mousse=0.0, planches=4, **k):
    """Un toit à deux pentes, le faîte le long de x : la couverture dehors, des voliges dessous."""
    for s in (1, -1):
        g, d = -s * large, s * large
        bardeaux(b, ((g, haut, s * 0.012), (d, haut, s * 0.012)), ((g, bas, s * demi), (d, bas, s * demi)), rangs, mat, tint, rng, taille, epais, forme=forme, mousse=mousse, **k)
        n = unit((0, demi, s * (haut - bas)))
        for q in range(planches):
            t = (q + 0.5) / planches
            at = np.array((0, haut + (bas - haut) * t, s * demi * t)) - n * 0.012
            planche(b, 'chene', at + (large * 0.985 * -s, 0, 0), at + (large * 0.985 * s, 0, 0), np.hypot(demi, haut - bas) / planches * 0.985, 0.020, n, tints(rng, np.asarray(dessous) * 0.72, 0.06), 0.003, rng)


def corbeaux(e):
    b, rng = e.partie('puits'), e.rng
    F = np.asarray(FUME)
    PIERRE = np.array((0.80, 0.80, 0.83))
    eau_du_puits(b, 0.84, 0.30, 0.88)
    assises_rondes(b, 0.82, 1.17, -0.08, 0.735, 4, 12, rng, 'roc', PIERRE, 0.034, 0.17, tilt=0.022, fruit=0.018, flou=0.010)
    assises_rondes(b, 0.80, 1.245, 0.735, 0.90, 1, 9, rng, 'roc', PIERRE * 1.08, 0.030, 0.07, tilt=0.006)
    tournage(b, 'forge', [(1.243, 0.775), (1.256, 0.778), (1.256, 0.868), (1.243, 0.871)], cotes=30, tint=FER)
    frise_ronde(b, 1, 'runes', lambda y: 1.257, 0.780, 0.866, GRAVE[1], 48, 0.002)
    # les montants, leurs sabots de fer, l'entrelacs gravé
    for s in (-1, 1):
        x = s * 1.03
        poutre(b, 'chene', (x, 0.90, 0), (x, 2.40, 0), 0.165, 0.165, Z, tints(rng, F, 0.05), 0.022, rng, 0.6)
        q = np.array([(-0.084, 0.084), (0.084, 0.084), (0.084, -0.084), (-0.084, -0.084), (-0.084, 0.084)])
        for y, w in ((0.965, 0.12), (2.05, 0.05)):
            bande(b, 'forge', np.stack([q[:, 0] + x, np.full(5, y), q[:, 1]], 1), unit(np.stack([q[:, 0], 0 * q[:, 0], q[:, 1]], 1)), w, 0.006, FER, caps=False)
        for z in (-1, 1):
            frise(b, 1, 'torsade', (x, 2.00, z * 0.0835), (x, 1.06, z * 0.0835), (0, 0, z), 0.115, GRAVE[1])
            poutre(b, 'chene', (x, 1.93, z * 0.07), (x, 2.33, z * 0.50), 0.085, 0.085, X, F * 0.95, 0.012, rng, courbe=0.03)
        poutre(b, 'chene', (x, 2.345, -0.80), (x, 2.345, 0.80), 0.135, 0.125, Y, F, 0.018, rng, bouts=1)
        for z in (-1, 1):
            poutre(b, 'chene', (x, 2.36, z * 0.74), (x, 2.93, z * 0.02), 0.095, 0.075, X, F * 0.92, 0.010, rng)
        poutre(b, 'chene', (x, 2.40, 0), (x, 2.90, 0), 0.10, 0.10, Z, F, 0.014, rng)
    for z in (-0.74, 0.74):
        poutre(b, 'chene', (-1.36, 2.405, z), (1.36, 2.405, z), 0.085, 0.085, Y, F * 0.95, 0.012, rng, bouts=1)
    pans(b, 1.42, 0.92, FAITE, 2.30, 7, 'chene', F * 1.03, rng, F, 0.165, 0.020, mousse=0.36)
    poutre(b, 'chene', (-1.46, FAITE + 0.020, 0), (1.46, FAITE + 0.020, 0), 0.115, 0.075, Y, F * 1.05, 0.020, rng, bouts=1)
    for s in (-1, 1):                                                                                      # planches de rive et têtes de dragon
        for z in (1, -1):
            a_, z_ = np.array((s * 1.43, 2.245, z * 0.985)), np.array((s * 1.43, FAITE + 0.030, 0))
            planche(b, 'chene', a_, z_, 0.135, 0.030, (s, 0, 0), F * 1.08, 0.006, rng)
            u = unit(z_ - a_)
            i0, i1 = a_ + u * 0.10, z_ - u * 0.14
            frise(b, 1, 'tresse', *((i0, i1) if s * z < 0 else (i1, i0)), (s, 0, 0), 0.085, GRAVE[1], retrait=0.0025)
        sculpture(b, 'dragon', 'chene', (s * 1.40, FAITE + 0.05, 0), (s, 0.45, 0), Y, 0.50, F * 1.10, 1700, s < 0)
        yeux(b, (s * 1.40, FAITE + 0.05, 0), (s, 0.45, 0), Y, 0.50, (0.80, 0.30, 0.08))
    # le treuil, sa manivelle, le seau qui pend et celui qu'on a posé
    bas = treuil(b, 1.66, 0.94, rng, 0.085, tint=F * 1.15, jusque=1.30)
    tube(b, 'forge', [(0.94, 1.66, 0), (1.24, 1.66, 0), (1.25, 1.66, 0.0), (1.25, 1.43, 0.12), (1.26, 1.42, 0.125), (1.44, 1.42, 0.125)], 0.016, 8, tint=FER)
    tournage(b, 'chene', [(0.012, 0), (0.026, 0.02), (0.022, 0.09), (0.027, 0.16), (0.012, 0.18)], (1.27, 1.42, 0.125), X, 9, F * 1.5)
    seau(b, bas - (0, 0.40, 0), 0.135, 0.24, 'chene', F * 1.05, ('forge', FER_CLAIR), rng, ('verre', (0.12, 0.17, 0.19)), 0.15)
    seau(b, (-0.46, 0.0, 1.50), 0.150, 0.27, 'chene', F * 0.95, ('forge', FER), rng, ('verre', (0.12, 0.17, 0.19)), 0.02)
    sculpture(b, 'corbeau', 'forge', (0.52, 0.90, 1.03), (-0.7, 0, 0.7), Y, 0.34, (0.30, 0.31, 0.35))
    sculpture(b, 'corbeau', 'forge', (-0.92, FAITE + 0.055, 0.0), (-0.5, 0, 0.9), Y, 0.32, (0.30, 0.31, 0.35))
    # le campanile
    for s in (-1, 1):
        x = s * 0.53
        poutre(b, 'chene', (x, 2.80, 0), (x, 4.16, 0), 0.125, 0.125, Z, tints(rng, F, 0.05), 0.016, rng, 0.6)
        for z in (-1, 1):
            poutre(b, 'chene', (x, 3.36, z * 0.03), (x, 2.70, z * 0.40), 0.070, 0.070, X, F * 0.95, 0.010, rng)
        poutre(b, 'chene', (x, 4.13, -0.42), (x, 4.13, 0.42), 0.085, 0.085, Y, F, 0.012, rng, bouts=1)
        frise(b, 1, 'torsade', (x, 3.78, 0.0640), (x, 3.10, 0.0640), Z, 0.085, GRAVE[1])
        bande(b, 'forge', [(x - 0.10, AXE - 0.045, 0.066), (x + 0.10, AXE - 0.045, 0.066)], Z, 0.05, 0.006, FER)
        sculpture(b, 'dragon', 'chene', (s * 0.78, 4.60, 0), (s, 0.5, 0), Y, 0.30, F * 1.10, 1200, s < 0)
    pans(b, 0.80, 0.53, 4.57, 4.10, 5, 'chene', F * 1.03, rng, F, 0.13, 0.016, mousse=0.30, planches=3)
    poutre(b, 'chene', (-0.82, 4.585, 0), (0.82, 4.585, 0), 0.085, 0.060, Y, F * 1.05, 0.014, rng, bouts=1)
    tube(b, 'chene', [(0, 4.55, 0), (0, HAMPE, 0)], (0.034, 0.022), 9, tint=F * 1.1, rng=rng)
    ligature(b, (0, 4.72, 0), Y, 0.034, 0.10, 0.011, 0.85)
    fer_de_lance(b, (0, HAMPE + 0.02, 0), Y, 0.30, 0.085, Z)
    cord(b, spline([(-0.66, 3.95, 0.05), (-0.70, 3.45, 0.22), (-0.74, 2.90, 0.36)], 9), 0.011, 6, 0.9)       # la corde du sonneur
    c = e.partie('cloche')
    cloche(c, AXE, 0.47, 0.335, 'forge', (0.50, 0.50, 0.52), (1, 'runes', GRAVE[1]), ('chene', F * 1.05, 0.88))
    f = e.partie('fanion')
    fanion(f, (0.02, HAMPE - 0.05, 0), (1, 0, 0.12), 1.60, 0.75, 1, 'corbeau', rng, 'brocart', (0.26, 0.29, 0.35), ARGENT, (19, 6))
    e.salir(0.25, 0.45, (0.66, 0.66, 0.60))


def bourg(e):
    b, rng = e.partie('puits'), e.rng
    M = np.asarray(MIEL)
    CREME, TUILE = np.array((0.88, 0.84, 0.76)), np.array((0.60, 0.345, 0.265))
    eau_du_puits(b, 0.84, 0.34, 0.86, tint=(0.52, 0.50, 0.46))
    k8 = np.arange(9) * np.pi / 4 + np.pi / 8
    huit = lambda r: np.stack([np.sin(k8) * r, np.cos(k8) * r], 1)                                             # x, z des huit angles
    from pierres import slabs
    for r0, r1, y0, y1, t in ((0.84, 1.34, -0.06, 0.10, 0.90), (0.84, 1.24, 0.10, 0.17, 0.98), (0.80, 1.31, 0.76, 0.90, 1.04)):
        A, B_ = huit(r0), huit(r1)
        slabs(b, np.stack([np.stack([A[i], B_[i], B_[i + 1], A[i + 1]]) for i in range(8)]), y1, y1 - y0, np.array([tints(rng, CREME * t, 0.05, 0.008) for _ in range(8)]), rng, 'taille', 0.022, 0.0035, 0.002)
    B_ = huit(1.18)
    for i in range(8):                                                                                      # huit panneaux : la frise, un emblème sur deux
        p, q = np.array((B_[i][0], 0, B_[i][1])), np.array((B_[i + 1][0], 0, B_[i + 1][1]))
        n = unit((p + q) * (1, 0, 1))
        u = unit(q - p) if np.dot(np.cross(q - p, Y), n) > 0 else unit(p - q)
        long = np.linalg.norm(q - p)
        m = (p + q) / 2
        block(b, 'taille', m - n * 0.13 + Y * 0.465, (long * 0.995, 0.60, 0.26), tints(rng, CREME * 0.98, 0.05), np.stack([u, Y, n], 1), 0.010)
        frise(b, 2, 'quatrefeuilles' if i % 2 else 'arcs', m - u * long * 0.42 + Y * 0.665, m + u * long * 0.42 + Y * 0.665, n, 0.13, GRAVE[2], retrait=0.003)
        if i % 2 == 0:
            w = m + Y * 0.375
            quad_cadre(b, 'laiton', [w - u * 0.30 - Y * 0.19 + n * 0.004, w + u * 0.30 - Y * 0.19 + n * 0.004, w + u * 0.30 + Y * 0.19 + n * 0.004, w - u * 0.30 + Y * 0.19 + n * 0.004], u, 0.0, 0.016, OR)
            signe(b, 2, ('tour', 'soleil', 'cles', 'balance')[i // 2], w, n, 0.33, tint=(0.50, 0.10, 0.08), retrait=0.004)
        tournage(b, 'taille', [(0.060, 0.17), (0.060, 0.22), (0.042, 0.25), (0.046, 0.46), (0.042, 0.68), (0.060, 0.71), (0.060, 0.76)], (p[0] * 1.012, 0, p[2] * 1.012), cotes=10, tint=CREME * 1.02)
    tournage(b, 'laiton', [(0.80, 0.895), (0.80, 0.915), (0.86, 0.915), (0.86, 0.895)], cotes=32, tint=OR)
    # deux colonnes tournées, l'architrave à merlons, le toit de tuiles à quatre pans
    for s in (-1, 1):
        x = s * 1.02
        tournage(b, 'chene', [(0.105, 0.90), (0.105, 0.99), (0.075, 1.02), (0.068, 1.10), (0.092, 1.32), (0.088, 1.52), (0.062, 1.98), (0.062, 2.04), (0.088, 2.08), (0.100, 2.17), (0.100, 2.24)], (x, 0, 0), cotes=16, tint=M, rng=rng)
        for y, r in ((1.055, 0.077), (1.52, 0.094), (2.01, 0.070)):
            tournage(b, 'laiton', [(r - 0.012, y - 0.022), (r, y - 0.018), (r, y + 0.018), (r - 0.012, y + 0.022)], (x, 0, 0), cotes=16, tint=OR)
        poutre(b, 'chene', (x, 2.30, -0.74), (x, 2.30, 0.74), 0.13, 0.12, Y, M * 0.95, 0.012, rng, bouts=1)
        for z in (-1, 1):
            poutre(b, 'chene', (x, 1.90, z * 0.07), (x, 2.26, z * 0.46), 0.075, 0.075, X, M * 0.92, 0.012, rng, courbe=0.05)
    for z in (-0.72, 0.72):
        poutre(b, 'chene', (-1.24, 2.345, z), (1.24, 2.345, z), 0.090, 0.150, Y, M, 0.010, rng, bouts=1)
        frise(b, 2, 'merlons', (-1.2 * np.sign(z), 2.345, z + np.sign(z) * 0.0455), (1.2 * np.sign(z), 2.345, z + np.sign(z) * 0.0455), (0, 0, np.sign(z)), 0.110, GRAVE[2])
    hx, hz, fx, y0, y1 = 1.40, 0.92, 0.50, 2.38, FAITE + 0.02
    for s in (1, -1):
        bardeaux(b, ((-s * fx, y1, 0.0), (s * fx, y1, 0.0)), ((-s * hx, y0, s * hz), (s * hx, y0, s * hz)), 8, 'tuile', TUILE, rng, 0.135, 0.018, forme='ecaille', spread=0.13, irregulier=0.25)
        bardeaux(b, ((s * fx, y1, s * 0.012), (s * fx, y1, -s * 0.012)), ((s * hx, y0, s * hz), (s * hx, y0, -s * hz)), 8, 'tuile', TUILE, rng, 0.135, 0.018, forme='ecaille', spread=0.13, irregulier=0.25)
        for z in (1, -1):                                                                                    # arêtiers de laiton
            tube(b, 'laiton', [(s * (hx + 0.01), y0 + 0.02, z * (hz + 0.01)), (s * fx, y1 + 0.022, 0)], 0.020, 8, tint=OR)
            sculpture_pomme(b, (s * (hx + 0.012), y0 + 0.01, z * (hz + 0.012)), 0.030)
    tube(b, 'laiton', [(-fx, y1 + 0.022, 0), (fx, y1 + 0.022, 0)], 0.026, 8, tint=OR)
    for k in range(9):                                                                                       # le plafond, peint
        z = -hz + (k + 0.5) * 2 * hz / 9
        planche(b, 'chene', (-hx, y0 - 0.004, z), (hx, y0 - 0.004, z), 2 * hz / 9 * 0.985, 0.018, -Y, tints(rng, M * 0.82, 0.05), 0.003, rng)
    # le treuil : une roue à poignées, une chaîne, un seau cerclé de laiton
    bas = treuil(b, 1.62, 0.93, rng, 0.080, tint=M, jusque=1.32, corde=0.95)
    o = Bag()
    tournage(o, 'chene', [(0.225, -0.018), (0.262, -0.018), (0.262, 0.018), (0.225, 0.018), (0.225, -0.018)], axe=Z, cotes=24, tint=M * 0.95, rng=rng)
    tournage(o, 'laiton', [(0.0, 0.035), (0.045, 0.032), (0.050, -0.03), (0.0, -0.034)][::-1], axe=Z, cotes=14, tint=OR)
    for k in range(8):
        d = np.array((np.sin(k * np.pi / 4), np.cos(k * np.pi / 4), 0))
        tournage(o, 'chene', [(0.012, 0.03), (0.016, 0.10), (0.012, 0.22), (0.013, 0.262), (0.020, 0.28), (0.017, 0.34), (0.022, 0.375), (0, 0.385)], axe=d, cotes=8, tint=M)
    b.merge(o, (1.24, 1.62, 0), matrix=np.stack([-Z, Y, X], 1))
    tournage(b, 'laiton', [(0.022, 0.90), (0.022, 1.24)], (0, 1.62, 0), X, 10, OR)
    seau(b, bas - (0, 0.42, 0), 0.140, 0.25, 'chene', M, ('laiton', OR), rng, ('verre', (0.12, 0.17, 0.19)), 0.15)
    seau(b, (0.55, 0.0, 1.55), 0.150, 0.27, 'chene', M * 0.95, ('laiton', OR), rng, ('verre', (0.12, 0.17, 0.19)), 0.02)
    chaine(b, (-0.70, 0.90, 0.66), (-0.82, 0.62, 1.02), 0.05, 0.030, 0.0036, 'laiton', OR)                      # le gobelet du passant
    gobelet(b, (-0.70, 0.905, 0.62), 0.040, 0.105, vin=(0.12, 0.17, 0.19))
    b.merge(panier(0.17, 0.15, rng, 1.2, True, 1.0, ('lisse', (0.20, 0.30, 0.12), 0.045)), (0.62, 0.905, 0.74))
    for k in range(44):                                                                                        # des fleurs rouges dans le panier du bord
        a, r = rng.uniform(0, 6.28), 0.165 * np.sqrt(rng.random())
        boule(b, 'lisse', (0.62 + np.sin(a) * r, 1.062 + 0.055 * (1 - r / 0.165) + rng.uniform(-0.01, 0.02), 0.74 + np.cos(a) * r), rng.uniform(0.016, 0.026), tints(rng, (0.78, 0.13, 0.10) if k % 4 else (0.95, 0.90, 0.80), 0.12), 7, 4, 0.7)
    # le clocheton : quatre colonnettes, un toit pointu, un soleil
    for x in (-0.53, 0.53):
        for z in (-0.33, 0.33):
            tournage(b, 'chene', [(0.052, 2.55), (0.052, 3.16), (0.036, 3.20), (0.046, 3.40), (0.034, 3.92), (0.052, 3.97), (0.052, 4.05)], (x, 0, z), cotes=12, tint=M, rng=rng)
            for y in (3.18, 3.94):
                tournage(b, 'laiton', [(0.040, y - 0.014), (0.050, y - 0.010), (0.050, y + 0.010), (0.040, y + 0.014)], (x, 0, z), cotes=12, tint=OR)
        poutre(b, 'chene', (x, AXE - 0.06, -0.36), (x, AXE - 0.06, 0.36), 0.075, 0.085, Y, M, 0.010, rng, bouts=1)
        poutre(b, 'chene', (x, 4.08, -0.42), (x, 4.08, 0.42), 0.090, 0.075, Y, M, 0.010, rng, bouts=1)
        poutre(b, 'chene', (x, 3.05, -0.36), (x, 3.05, 0.36), 0.060, 0.060, Y, M * 0.92, 0.008, rng)
    for z in (-0.33, 0.33):
        poutre(b, 'chene', (-0.62, 4.08, z), (0.62, 4.08, z), 0.080, 0.075, Y, M, 0.010, rng, bouts=1)
        poutre(b, 'chene', (-0.60, 3.05, z), (0.60, 3.05, z), 0.060, 0.060, Y, M * 0.92, 0.008, rng)
        frise(b, 2, 'arcs', (-0.60 * np.sign(z), 4.08, z + np.sign(z) * 0.041), (0.60 * np.sign(z), 4.08, z + np.sign(z) * 0.041), (0, 0, np.sign(z)), 0.066, GRAVE[2])
    for s in (1, -1):
        bardeaux(b, ((-s * 0.012, 4.86, 0), (s * 0.012, 4.86, 0)), ((-s * 0.80, 4.12, s * 0.54), (s * 0.80, 4.12, s * 0.54)), 8, 'tuile', TUILE, rng, 0.105, 0.015, forme='ecaille', spread=0.13, irregulier=0.25)
        bardeaux(b, ((s * 0.004, 4.86, s * 0.012), (s * 0.004, 4.86, -s * 0.012)), ((s * 0.80, 4.12, s * 0.54), (s * 0.80, 4.12, -s * 0.54)), 8, 'tuile', TUILE, rng, 0.105, 0.015, forme='ecaille', spread=0.13, irregulier=0.25)
        for z in (1, -1):
            tube(b, 'laiton', [(s * 0.81, 4.13, z * 0.55), (0, 4.875, 0)], 0.015, 7, tint=OR)
    planche(b, 'chene', (-0.78, 4.115, 0), (0.78, 4.115, 0), 1.04, 0.012, -Y, M * 0.80, 0.003, rng)
    tournage(b, 'laiton', [(0.075, 4.84), (0.055, 4.90), (0.030, 4.94), (0.070, 5.01), (0.070, 5.05), (0.026, 5.10), (0.020, HAMPE)], cotes=14, tint=OR)
    sculpture_pomme(b, (0, HAMPE, 0), 0.040)
    cord(b, spline([(-0.60, 3.92, 0.10), (-0.64, 3.40, 0.44), (-0.66, 3.02, 0.62)], 9), 0.011, 6, 0.9)
    c = e.partie('cloche')
    cloche(c, AXE, 0.47, 0.335, 'laiton', OR, (2, 'rosettes', GRAVE[2]), ('chene', (0.72, 0.20, 0.18), 0.90), ('laiton', VIEIL_OR))
    f = e.partie('fanion')
    fanion(f, (0.02, HAMPE - 0.06, 0), (1, 0, 0.12), 1.60, 0.75, 2, 'tour', rng, 'brocart', (0.50, 0.095, 0.080), DORE, (19, 6))
    e.salir(0.20, 0.30)


def naufrages(e):
    b, rng = e.partie('puits'), e.rng
    D = np.asarray(DERIVE)
    GALET = np.array((0.80, 0.83, 0.84))
    eau_du_puits(b, 0.84, 0.30, 0.86, tint=(0.44, 0.47, 0.48))
    # des galets roulés, une margelle de bois flotté nouée de cordes
    for k in range(5):
        y = 0.055 + 0.150 * k
        n = 17 - (k % 2)
        for i in range(n):
            a = (i + 0.5 * (k % 2) + rng.uniform(-0.14, 0.14)) * 2 * np.pi / n
            w = 2 * np.pi * 1.06 / n
            r = 1.045 + rng.uniform(-0.015, 0.020) - 0.010 * k
            block(b, 'roc', (np.sin(a) * r, y + rng.uniform(-0.012, 0.012), np.cos(a) * r), (w * rng.uniform(0.96, 1.10), 0.168 * rng.uniform(0.95, 1.12), 0.27), tints(rng, GALET * (0.86, 0.98, 0.90) if k == 0 else GALET, 0.16, 0.018), turn(np.degrees(a), rng.uniform(-7, 7), rng.uniform(-8, 8)), 0.062, 0.012, rng, 0.9)
    tournage(b, 'terre', [(0.98, -0.05), (1.09, -0.02), (1.10, 0.72), (0.98, 0.74)], cotes=28, tint=(0.52, 0.52, 0.50))
    from pierres import slabs, wedges
    P, _ = wedges((0.80, 1.235), (11,), rng)
    slabs(b, P, 0.895 + rng.uniform(-0.006, 0.006, len(P)), 0.115, np.array([tints(rng, D * 1.04, 0.10) for _ in range(len(P))]), rng, 'bois', 0.018, 0.006, 0.010)
    for y in (0.800, 0.852):
        a = np.linspace(0, 2 * np.pi, 49)
        cord(b, np.stack([np.sin(a) * 1.248, y + 0.006 * np.sin(5 * a), np.cos(a) * 1.248], 1), 0.021, 6, 0.95)
    # deux mâchoires de baleine portent le toit : une barque retournée
    for s in (-1, 1):
        for z in (-1, 1):
            p = spline([(s * 1.02, 0.78, z * 0.05), (s * 1.09, 1.25, z * 0.16), (s * 1.08, 1.85, z * 0.36), (s * 1.00, 2.42, z * 0.50)], 13)
            tube(b, 'os', p, (0.080, 0.066, 0.058, 0.046), 10, flat=0.78, tint=(0.95, 0.93, 0.87), rng=rng, bump=0.05, seed=int(5 + 3 * s + z))
        ligature(b, (s * 1.035, 0.99, 0), Y, 0.135, 0.13, 0.016, 0.95)
        poutre(b, 'bois', (s * 1.02, 2.33, -0.68), (s * 1.02, 2.33, 0.68), 0.115, 0.095, Y, D, 0.016, rng, bouts=2)
        for z in (-1, 1):
            ligature(b, (s * 1.015, 2.33, z * 0.47), Z, 0.082, 0.10, 0.013, 0.95)

    def S(t, f):
        t, f = np.broadcast_arrays(np.asarray(t, float), np.asarray(f, float))
        g = np.maximum(np.sin(np.clip(t, 0, 1) * np.pi), 0) ** 0.55 * 0.94 + 0.06
        g = g * np.interp(t, (0, 0.04, 0.96, 1.0), (0.10, 1, 1, 0.55))
        a = f * np.pi / 2
        x = 1.50 - 3.0 * t - 0.16 * np.cos(np.pi * t) * (1 - f)
        y = 2.30 - 0.12 * np.abs(2 * t - 1) ** 2.2 + (FAITE - 2.30 + 0.05 - 0.10 * np.abs(2 * t - 1) ** 3) * np.sin(a) ** 0.92 + 0.0 * f
        return np.stack([x, y, 0.86 * g * np.cos(a) ** 0.80], -1)
    bordage_retourne(b, S, 7, ((0.27, 0.45, 0.56), D * 1.02, D * 1.06, (0.90, 0.90, 0.88), D * 1.0, D * 1.04, D * 0.96), rng)
    quille = np.stack([S(t, 1.0) for t in np.linspace(0.0, 1.0, 15)]) + (0, 0.030, 0)
    prisme(b, 'bois', quille, pan(0.055, 0.105, 0.010), Z, D * 0.92, None, rng)
    prisme(b, 'bois', spline([quille[0] + (-0.02, -0.02, 0), S(0.0, 0.5) + (0.05, 0, 0), S(0.0, 0.0) + (0.03, -0.12, 0)], 9), pan(0.060, 0.085, 0.010), Z, D * 0.92, None, rng)
    for s in (1, -1):                                                                                     # la lisse, à l'égout
        p = np.stack([S(t, 0.0) for t in np.linspace(0.0, 1.0, 17)]) * (1, 1, s) + (0, 0.0, s * 0.012)
        prisme(b, 'bois', p, pan(0.050, 0.045, 0.008), Y, (0.90, 0.90, 0.88), None, rng)
    for t in (0.20, 0.36, 0.52, 0.68, 0.82):                                                                # les membrures, vues d'en dessous
        ff = np.linspace(0, 1, 7)
        r = np.stack([S(t, q) for q in ff])
        p = np.concatenate([r * (1, 1, 1), (r * (1, 1, -1))[::-1][1:]]) - (0, 0.045, 0)
        prisme(b, 'bois', p, pan(0.035, 0.035, 0.006), X, D * 0.85, None, rng)
    # un filet et ses flotteurs jetés sur la coque
    us = np.linspace(0.18, 0.56, 13)
    rows = []
    for q in np.linspace(0, 1, 9):
        f = np.interp(q, (0, 0.72, 1), (0.88, 0.02, 0.0))
        p = np.stack([S(t, f + 0.05 * np.sin(9 * t) * (q < 0.7)) for t in us])
        pend = 0.30 * max(q - 0.72, 0) / 0.28 * (1 + 0.25 * np.sin(np.linspace(0, 9, 13)))                 # sous la lisse, le filet pend
        rows.append(p + np.stack([0 * us, 0.020 - pend, 0 * us + 0.030 + 0.02 * q], 1))
    filet_jete(b, np.stack(rows, 1), flotteurs=(1, 4, 7, 10), rng=rng)
    # le treuil à bras, le seau, une nasse, une ancre appuyée, un crabe
    bas = treuil(b, 1.62, 0.92, rng, 0.080, 'bois', D, jusque=1.32)
    for k in range(4):
        d = np.array((0, np.cos(k * np.pi / 2 + 0.4), np.sin(k * np.pi / 2 + 0.4)))
        tube(b, 'bois', [(1.27, 1.62, 0) - d * 0.0, np.array((1.27, 1.62, 0)) + d * 0.38], (0.020, 0.016, 0.022), 7, 4, tint=tints(rng, D * 1.1, 0.06), rng=rng)
    tournage(b, 'bois', [(0.045, 0.86), (0.045, 1.20), (0.080, 1.21), (0.080, 1.33), (0.0, 1.33)], (0, 1.62, 0), X, 12, D * 0.95, rng)
    seau(b, bas - (0, 0.40, 0), 0.140, 0.24, 'bois', D, ('laiton', BRONZE), rng, ('verre', (0.12, 0.17, 0.19)), 0.15)
    seau(b, (0.50, 0.0, 1.52), 0.150, 0.27, 'bois', D * 0.96, ('laiton', BRONZE), rng, ('verre', (0.12, 0.17, 0.19)), 0.02)
    from e89_scierie import ancre
    ancre(b, (-0.98, 0.0, 1.12), 0.98, rng, (-36, -16, 5))
    crabe(b, (0.18, 0.906, 1.02), 0.15, 25)
    etoile(b, (-0.36, 0.905, 0.97), 0.085, 20, Y)
    for k in range(9):                                                                                     # algues et coquilles au pied
        a = rng.uniform(-0.9, 0.9)
        cartes(b, 'poils', [(np.sin(a) * 1.18, 0.12, np.cos(a) * 1.18)], (np.sin(a) * 0.6, -0.5, np.cos(a) * 0.6), (np.cos(a), 0, -np.sin(a)), 0.22, (0, 1, 2, 3), (0.20, 0.30, 0.20), rng, (np.sin(a), 0.4, np.cos(a)), 0.2, 1.6)
        coquille(b, (np.sin(a) * rng.uniform(1.30, 1.5), 0.02, np.cos(a) * rng.uniform(1.30, 1.5)), Y, rng.uniform(0.04, 0.07), None, tints(rng, (0.92, 0.82, 0.74), 0.1))
    # le mât : deux côtes en ogive, la cloche du bord, la vergue
    for s in (-1, 1):
        for z in (-0.13, 0.13):
            tube(b, 'os', spline([(s * 0.56, 2.76, z), (s * 0.60, 3.30, z), (s * 0.55, 3.90, z * 0.9), (s * 0.30, 4.34, z * 0.7), (0.0, 4.56, z * 0.4)], 15), (0.052, 0.050, 0.046, 0.040, 0.030), 9, flat=0.8, tint=(0.95, 0.93, 0.87), rng=rng, bump=0.05, seed=int(9 + 2 * s + 10 * z))
        ligature(b, (s * 0.575, AXE - 0.09, 0), Y, 0.125, 0.07, 0.013, 0.95)
        poutre(b, 'bois', (s * 0.57, AXE - 0.055, -0.16), (s * 0.57, AXE - 0.055, 0.16), 0.07, 0.05, Y, D, 0.010, rng)
        poutre(b, 'bois', (s * 0.56, 2.86, -0.24), (s * 0.56, 2.86, 0.24), 0.09, 0.08, Y, D * 0.95, 0.012, rng)
    ligature(b, (0, 4.55, 0), Y, 0.065, 0.16, 0.014, 0.95)
    tube(b, 'bois', [(0, 4.40, 0), (0, HAMPE, 0)], (0.038, 0.022), 9, tint=D, rng=rng)
    tournage(b, 'laiton', [(0.0, 0.0), (0.045, 0.01), (0.045, 0.035), (0, 0.05)], (0, HAMPE, 0), cotes=12, tint=BRONZE)
    poutre(b, 'bois', (-0.55, 5.02, 0.045), (0.55, 5.02, 0.045), 0.040, 0.040, Y, D, 0.010, rng, scale=None)
    ligature(b, (0, 5.02, 0.02), Y, 0.045, 0.06, 0.010, 0.95)
    for s in (-1, 1):
        cord(b, spline([(s * 0.53, 5.02, 0.045), (s * 0.20, 5.42, 0.02), (0, 5.72, 0)], 7), 0.008, 5, 0.9)
        b.merge(lanterne(3, 1.35, rng), (s * 0.50, 5.00, 0.045))
    cord(b, spline([(-0.66, 3.92, 0.10), (-0.70, 3.40, 0.50), (-0.70, 2.86, 0.72)], 9), 0.011, 6, 0.9)
    b.merge(lanterne(3, 1.7, rng), (1.02, 2.28, 0.62))
    c = e.partie('cloche')
    cloche(c, AXE, 0.47, 0.335, 'laiton', (0.60, 0.74, 0.80), (3, 'cordage', (0.62, 0.72, 0.72)), ('bois', D * 0.9, 0.96), ('forge', FER))
    f = e.partie('fanion')
    fanion(f, (0.02, HAMPE - 0.05, 0), (1, 0, 0.12), 1.60, 0.75, 3, 'baleine', rng, 'toile', (0.20, 0.36, 0.46), (0.94, 0.93, 0.88), (19, 6))
    e.salir(0.20, 0.35, (0.66, 0.66, 0.56))


def bordage_retourne(b, S, virures, teintes, rng):
    """Une coque la quille en l'air : bordage() la dessine à l'endroit, puis on la retourne."""
    o = Bag()
    haut = 6.0

    def D_(t, f):
        p = S(t, f)
        return p * (1, -1, 1) + (0, haut, 0)
    bordage(o, 'bois', D_, virures, teintes, rng, 22, 0.018, 1.4, (0.66, 0.67, 0.66))
    for mat, parts in o.mats.items():
        for v, f, uv, c, n in parts:
            b.add(mat, v * (1, -1, 1) + (0, haut, 0), f[:, ::-1], uv, c, n * (1, -1, 1))
    return b


CHOIX = {'numero': 90, 'element': "Le puits et sa cloche", 'boite': (2.6, 6.4, 2.6), 'choix': {
    1: {'titre': 'Le puits des corbeaux', 'texte': "margelle de runes, toit de bardeaux à têtes de dragon, cloche de fer noir", 'fait': corbeaux},
    2: {'titre': 'La fontaine du bourg', 'texte': "octogone sculpté aux quatre emblèmes, tuiles rouges, roue à poignées, clocheton doré", 'fait': bourg},
    3: {'titre': 'Le puits des naufragés', 'texte': "galets, mâchoires de baleine, barque retournée en guise de toit, cloche de bord", 'fait': naufrages}}}

VUES = {'jeu': {'decor': 'puits', 'cap': 28, 'plongee': 8}, 'groupe': [('r0_0', 1.0)], 'rangs': [
    (860, [{'cap': 28, 'plongee': 8, 'marge': 1.04, 'large': 0.72}, {'scene': 1, 'cap': -26, 'plongee': 5, 'look': [0.22, 2.22, 0], 'half': 2.36, 'gens': [['villager', 1.9, 1.1, -120, 3, ''], ['villager', -1.9, 0.9, 110, 6, '']], 'large': 1.28}]),
    (460, [{'cap': 24, 'plongee': 14, 'look': [0.0, 1.02, 0.4], 'half': 0.98, 'large': 1.0}, {'cap': 20, 'plongee': 4, 'look': [0.0, 3.84, 0], 'half': 0.92, 'large': 1.0},
           {'cap': -38, 'plongee': 38, 'look': [0.0, 1.0, 0.35], 'half': 0.86, 'large': 1.0}, {'cap': -150, 'plongee': 12, 'look': [0, 2.35, 0], 'half': 2.45, 'large': 0.8}])]}

if __name__ == '__main__':
    sortir(CHOIX, sys.argv)
