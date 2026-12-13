#!/usr/bin/env python3
"""
Boîtier mural pour matrice LED 16x16 (4 panneaux WS2812B 8x8) + 2 boutons arcade + ESP32 DevKit.
Génère les STL de chaque pièce. Toutes les cotes sont en mm et modifiables ci-dessous.

Repère d'assemblage : x = horizontal (0 au centre), y = vertical (0 en bas du boîtier),
z = profondeur (0 = face avant, vers le mur quand z augmente).

Usage : python3 boitier_matrice.py   (nécessite : pip install manifold3d trimesh numpy)
"""
import math
import numpy as np
import trimesh
from manifold3d import Manifold, CrossSection, JoinType

Q = 64  # qualité des cercles

# ------------------------------------------------------------------ PARAMÈTRES
# Matrice
N_LED       = 16          # LEDs par côté (2 x 8)
PAS_LED     = 8.125       # pas entre LEDs (panneau 65 mm / 8). Mesure le tien !
ECRAN       = N_LED * PAS_LED          # 130 mm
JEU_ECRAN   = 1.0         # jeu total autour de l'empilage diffuseur/grille/panneaux
EP_PCB      = 1.6         # épaisseur des panneaux LED
GRILLE_H    = 9.0         # hauteur de la grille (distance LED -> diffuseur)
GRILLE_EP   = 0.84        # épaisseur des cloisons (2 passes de buse 0.4)
GRILLE_CADRE = 1.2        # épaisseur du cadre extérieur de la grille
ENCOCHE_H   = 1.2         # encoche en pied de cloison pour les condensateurs CMS (0 = aucune)
DIFF_EP     = 0.6         # épaisseur du diffuseur (3 couches de 0.2 en PLA blanc)

# Boîtier
PAROI       = 2.4         # épaisseur des parois latérales
FACE        = 2.4         # épaisseur de la face avant
R_COIN      = 6.0         # rayon des arêtes verticales
MARGE_COTE  = 12.0        # marge entre l'écran et le bord extérieur
MARGE_HAUT  = 12.0
ZONE_BTN    = 58.0        # hauteur de la zone boutons sous l'écran
D_COQUE     = 42.0        # profondeur de la coque (sans le dos)
EP_DOS      = 3.0         # épaisseur du dos
LEVRE       = 1.5         # recouvrement de la fenêtre sur le diffuseur (par côté)
LEVRE_EP    = 1.0         # épaisseur de la lèvre devant le diffuseur (plus fin = meilleur angle de vue)
CHANF_ANGLE = 45.0        # angle du chanfrein de la fenêtre (depuis la normale) ; 45° s'imprime sans souci
CHANF_PROF  = None        # profondeur du chanfrein (None = toute la lèvre)

# Déco de façade incrustée (impression multicolore AMS, face contre le plateau)
DECO        = "table"     # "table" (façade 2 : table bleue, bord et ligne médiane blancs) ou None
DECO_EP     = 0.6         # épaisseur de l'incrustation (3 couches de 0.2)
DECO_TRAIT  = 1.0         # largeur des traits blancs

# Boutons arcade
BTN_TROU    = 30.0        # 30 mm pour boutons 30 mm (24 pour boutons 24 mm)
BTN_X       = 50.0        # entraxe / 2
BTN_Y       = ZONE_BTN / 2

# Vis dos -> coque
VIS_PILOTE  = 2.5         # avant-trou M3 autotaraudeuse (4.0 pour insert laiton M3)
VIS_PASSAGE = 3.4
BOSSAGE_D   = 8.0

# Fixation murale (trous de serrure)
KEY_X       = 50.0
KEY_TETE    = 9.0         # diamètre d'entrée (tête de vis jusqu'à ~8 mm)
KEY_TIGE    = 4.5         # largeur de la fente (vis Ø4 max)
KEY_COURSE  = 10.0

# Piliers presseurs (appuient au centre de chaque panneau)
PILIER_D    = 10.0
MOUSSE      = 2.0         # épaisseur de mousse/feutre collée au bout des piliers (0 = contact direct)

# ESP32 DevKit (38 broches : 55 x 28 ; 30 broches : ~51.5 x 28.4)
ESP_L       = 55.0
ESP_W       = 28.0
ESP_JEU     = 0.4
ESP_HAUT    = 16.0        # hauteur sous la carte (place pour les connecteurs Dupont)
ESP_Y_USB   = 48.0        # position (y) du bord côté USB

# Passage du câble
CABLE_L     = 14.0
CABLE_H     = 14.0

# ------------------------------------------------------------------ DÉRIVÉES
POCHE   = ECRAN + JEU_ECRAN                       # logement de l'empilage
W       = POCHE + 2 * MARGE_COTE
H       = ZONE_BTN + POCHE + MARGE_HAUT
YC      = ZONE_BTN + POCHE / 2                    # centre de l'écran
FENETRE = POCHE - 2 * LEVRE
EMPIL   = DIFF_EP + GRILLE_H + EP_PCB             # empilage derrière la face
Z_DOS_PANNEAU = LEVRE_EP + EMPIL                      # z de l'arrière des panneaux
GAP_PILIER = D_COQUE - Z_DOS_PANNEAU              # du dos (face intérieure) aux panneaux
BOSS_POS = [(sx * (W / 2 - PAROI - BOSSAGE_D / 2 + 0.5), y)
            for sx in (-1, 1)
            for y in (PAROI + BOSSAGE_D / 2 - 0.5, H - PAROI - BOSSAGE_D / 2 + 0.5)]
PILIERS = [(sx * ECRAN / 4, YC + sy * ECRAN / 4) for sx in (-1, 1) for sy in (-1, 1)]


# ------------------------------------------------------------------ OUTILS
def box(x0, x1, y0, y1, z0, z1):
    x0, x1 = sorted((x0, x1)); y0, y1 = sorted((y0, y1)); z0, z1 = sorted((z0, z1))
    return Manifold.cube((x1 - x0, y1 - y0, z1 - z0)).translate((x0, y0, z0))


def cyl(x, y, z0, z1, d, d2=None):
    return Manifold.cylinder(z1 - z0, d / 2, (d2 if d2 else d) / 2, Q).translate((x, y, z0))


def rrect(w, h, r):
    """rectangle à coins arrondis, centré en (0,0)"""
    return CrossSection.square((w - 2 * r, h - 2 * r), center=True).offset(r, JoinType.Round, quality=Q)


def contour(z0, z1, inset=0.0):
    r = max(R_COIN - inset, 0.5)
    return rrect(W - 2 * inset, H - 2 * inset, r).extrude(z1 - z0).translate((0, H / 2, z0))


def union(lst):
    return Manifold.batch_boolean(lst, __import__("manifold3d").OpType.Add)


# ------------------------------------------------------------------ COQUE AVANT
def coque():
    c = contour(0, D_COQUE) - contour(FACE, D_COQUE + 1, PAROI)
    # cadre de guidage de l'empilage
    guide = box(-POCHE / 2 - 1.6, POCHE / 2 + 1.6, YC - POCHE / 2 - 1.6, YC + POCHE / 2 + 1.6,
                FACE, LEVRE_EP + EMPIL - 0.4) - box(-POCHE / 2, POCHE / 2, YC - POCHE / 2, YC + POCHE / 2, 0, 99)
    c = c + guide
    # bossages de vis
    for x, y in BOSS_POS:
        c = c + cyl(x, y, FACE, D_COQUE, BOSSAGE_D)
        c = c - cyl(x, y, D_COQUE - 16, D_COQUE + 1, VIS_PILOTE)
    # logement du diffuseur : la lèvre devant lui ne fait que LEVRE_EP
    c = c - box(-POCHE / 2, POCHE / 2, YC - POCHE / 2, YC + POCHE / 2, LEVRE_EP, FACE + 0.01)
    c = c - fenetre_coupe(FENETRE / 2, YC)
    # trous des boutons
    for sx in (-1, 1):
        c = c - cyl(sx * BTN_X, BTN_Y, -1, FACE + 1, BTN_TROU)
    # passage du câble (encoche dans la paroi du bas, côté mur)
    c = c - box(-CABLE_L / 2, CABLE_L / 2, -1, PAROI + 1, D_COQUE - CABLE_H, D_COQUE + 1)
    return c


def fenetre_coupe(demi, yc, demi_y=None):
    """ouverture de la fenêtre + chanfrein côté visible (z=0 = face avant)"""
    demi_y = demi if demi_y is None else demi_y
    prof = LEVRE_EP if CHANF_PROF is None else min(CHANF_PROF, LEVRE_EP)
    e = prof * math.tan(math.radians(CHANF_ANGLE))
    trou = box(-demi, demi, yc - demi_y, yc + demi_y, -1, LEVRE_EP + 1)
    ch = Manifold.hull_points(np.array(
        [[sx * (demi + e), yc + sy * (demi_y + e), -0.01] for sx in (-1, 1) for sy in (-1, 1)] +
        [[sx * demi, yc + sy * demi_y, prof] for sx in (-1, 1) for sy in (-1, 1)]))
    return trou + ch


def deco_blanc():
    """traits blancs de la déco 'table' (profil 2D en coordonnées façade)"""
    t = DECO_TRAIT
    def anneau_rect(w, h, r, ep):
        return rrect(w, h, r) - rrect(w - 2 * ep, h - 2 * ep, max(r - ep, 0.3))
    bord = anneau_rect(W - 3.0, H - 3.0, R_COIN - 1.5, 2.0).translate((0, H / 2))
    m_cadre = 10.5                                   # axe du cadre autour de l'écran, depuis le bord
    demi = W / 2 - m_cadre
    cadre = anneau_rect(2 * demi + t, 2 * demi + t, 0.5, t).translate((0, YC))
    ligne = CrossSection.square((t, YC - demi - 3.5 + 0.2)).translate((-t / 2, 3.5 - 0.1))
    return bord + cadre + ligne


def facade_couleurs(c):
    """découpe la coque en : corps noir, incrustation fond (bleu), incrustation traits (blanc)"""
    couche = c ^ box(-W, W, -1, H + 1, -1, DECO_EP)
    blanc = couche ^ deco_blanc().extrude(DECO_EP + 2).translate((0, 0, -1))
    fond = couche - blanc
    return c - couche, fond, blanc


# ------------------------------------------------------------------ GRILLE
def grille(n=None):
    n = N_LED if n is None else n
    e = n * PAS_LED
    g = box(-e / 2, e / 2, -e / 2, e / 2, 0, GRILLE_H) - box(-e / 2 + GRILLE_CADRE, e / 2 - GRILLE_CADRE,
                                                            -e / 2 + GRILLE_CADRE, e / 2 - GRILLE_CADRE, -1, GRILLE_H + 1)
    murs = []
    for i in range(1, n):
        p = -e / 2 + i * PAS_LED
        murs.append(box(p - GRILLE_EP / 2, p + GRILLE_EP / 2, -e / 2, e / 2, 0, GRILLE_H))
        murs.append(box(-e / 2, e / 2, p - GRILLE_EP / 2, p + GRILLE_EP / 2, 0, GRILLE_H))
    g = union([g] + murs)
    if ENCOCHE_H > 0:
        # encoches côté LEDs (z haut à l'impression), en laissant un plot à chaque croisement
        coupes = []
        plot = 1.8
        for i in range(n):
            a = -e / 2 + i * PAS_LED + (plot / 2 if i else GRILLE_CADRE)
            b = -e / 2 + (i + 1) * PAS_LED - (plot / 2 if i < n - 1 else GRILLE_CADRE)
            coupes.append(box(a, b, -e / 2 + GRILLE_CADRE, e / 2 - GRILLE_CADRE, GRILLE_H - ENCOCHE_H, GRILLE_H + 1))
            coupes.append(box(-e / 2 + GRILLE_CADRE, e / 2 - GRILLE_CADRE, a, b, GRILLE_H - ENCOCHE_H, GRILLE_H + 1))
        g = g - union(coupes)
    return g


def diffuseur(s=None):
    s = POCHE - 0.4 if s is None else s
    return box(-s / 2, s / 2, -s / 2, s / 2, 0, DIFF_EP)


# ------------------------------------------------------------------ CADRE DE TEST (1 panneau 8x8)
def cadre_test(repere=1):
    """petite façade pour un seul panneau : compare les réglages LEVRE_EP / CHANF_ANGLE en vrai.
    `repere` encoches sur le bord haut pour reconnaître la variante (A=1, B=2…)."""
    pan = 8 * PAS_LED
    poche = pan + JEU_ECRAN
    S = poche + 12
    c = rrect(S, S, 3).extrude(FACE)
    guide = box(-poche / 2 - 1.6, poche / 2 + 1.6, -poche / 2 - 1.6, poche / 2 + 1.6, FACE, LEVRE_EP + EMPIL - 0.4) \
        - box(-poche / 2, poche / 2, -poche / 2, poche / 2, 0, 99)
    c = c + guide
    c = c - box(-poche / 2, poche / 2, -poche / 2, poche / 2, LEVRE_EP, FACE + 0.01)
    c = c - fenetre_coupe(poche / 2 - LEVRE, 0)
    for k in range(repere):
        x = -(repere - 1) * 2.5 + k * 5
        c = c - box(x - 1, x + 1, S / 2 - 2, S / 2 + 1, -1, FACE + 1)
    return c


# ------------------------------------------------------------------ DOS
def dos():
    """Modélisé dans le repère d'assemblage (z de D_COQUE à D_COQUE+EP_DOS, éléments vers -z)."""
    z0 = D_COQUE
    zi = D_COQUE            # face intérieure
    d = contour(z0, z0 + EP_DOS)
    elems = []
    # rebord de centrage qui rentre dans la coque
    reb = contour(zi - 3, zi, PAROI + 0.3) - contour(zi - 4, zi + 1, PAROI + 1.5)
    for x, y in BOSS_POS:
        reb = reb - cyl(x, y, zi - 5, zi + 1, BOSSAGE_D + 3)
    reb = reb - box(-CABLE_L / 2 - 1, CABLE_L / 2 + 1, -1, 10, zi - 5, zi + 1)
    elems.append(reb)
    # piliers presseurs
    L = GAP_PILIER - MOUSSE
    for x, y in PILIERS:
        elems.append(cyl(x, y, zi - L, zi, PILIER_D) - cyl(x, y, zi - L - 1, zi - 1, PILIER_D - 4))
    # bossages des trous de serrure
    yk = H - 40.0
    for sx in (-1, 1):
        elems.append(box(sx * KEY_X - 8, sx * KEY_X + 8, yk - 8, yk + KEY_COURSE + 10, zi - 4, zi))
    # berceau ESP32
    elems += berceau_esp32(zi)
    # passe-collier pour le câble
    elems.append(box(-4, 4, 12, 17, zi - 5, zi) - box(-5, 5, 13, 16, zi - 2.2, zi + 0.01))
    d = union([d] + elems)

    # trous de vis fraisés (tête vers le mur)
    for x, y in BOSS_POS:
        d = d - cyl(x, y, z0 - 1, z0 + EP_DOS + 1, VIS_PASSAGE)
        d = d - cyl(x, y, z0 + EP_DOS - 1.8, z0 + EP_DOS + 0.01, VIS_PASSAGE, 6.6)
    # trous de serrure
    for sx in (-1, 1):
        x = sx * KEY_X
        d = d - cyl(x, yk, zi - 5, z0 + EP_DOS + 1, KEY_TETE)
        d = d - box(x - KEY_TIGE / 2, x + KEY_TIGE / 2, yk, yk + KEY_COURSE, zi - 5, z0 + EP_DOS + 1)
        d = d - cyl(x, yk + KEY_COURSE, zi - 5, z0 + EP_DOS + 1, KEY_TIGE)
        # poche pour la tête de vis (côté intérieur)
        d = d - box(x - KEY_TETE / 2 - 0.3, x + KEY_TETE / 2 + 0.3, yk, yk + KEY_COURSE, zi - 3, z0 + 0.01)
        d = d - cyl(x, yk + KEY_COURSE, zi - 3, z0 + 0.01, KEY_TETE + 0.6)
    # aérations
    for i in range(9):
        x = -24 + i * 6
        d = d - box(x - 1.5, x + 1.5, H - 38, H - 16, zi - 1, z0 + EP_DOS + 1)
    for sx in (-1, 1):
        for i in range(5):
            x = sx * (26 + i * 6)
            d = d - box(x - 1.5, x + 1.5, 22, 42, zi - 1, z0 + EP_DOS + 1)
    return d


def berceau_esp32(zi):
    """4 plots : rainures en haut (côté antenne), crochets à clipser en bas (côté USB)."""
    hw = ESP_W / 2 + ESP_JEU / 2
    yb = ESP_Y_USB
    yt = ESP_Y_USB + ESP_L + ESP_JEU
    zc = zi - ESP_HAUT            # face arrière de la carte
    ep = EP_PCB + 0.3
    out = []
    for sx in (-1, 1):
        # plots du haut avec rainure
        p = box(sx * (hw - 3), sx * (hw + 2), yt - 2.5, yt + 2.5, zc - ep - 1.6, zi)
        p = p - box(sx * (hw - 3.1), sx * hw, yt - 2.6, yt, zc - ep, zc)
        out.append(p)
        # appui du bas + butée latérale
        out.append(box(sx * (hw - 3), sx * hw, yb, yb + 2.5, zc, zi))
        out.append(box(sx * hw, sx * (hw + 2), yb, yb + 6, zc - ep, zi))
        # crochet flexible côté USB
        bras = box(sx * (hw - 3), sx * (hw - 0.5), yb - 2.2, yb - 0.2, zc - ep - 1.2, zi)
        bec = Manifold.hull_points(np.array([
            [sx * (hw - 3), yb - 0.2, zc - ep],
            [sx * (hw - 0.5), yb - 0.2, zc - ep],
            [sx * (hw - 3), yb + 0.9, zc - ep],
            [sx * (hw - 0.5), yb + 0.9, zc - ep],
            [sx * (hw - 3), yb - 0.2, zc - ep - 1.2],
            [sx * (hw - 0.5), yb - 0.2, zc - ep - 1.2],
        ]))
        out += [bras, bec]
    return out


# ------------------------------------------------------------------ EXPORT
def to_trimesh(m):
    mesh = m.to_mesh()
    return trimesh.Trimesh(np.asarray(mesh.vert_properties)[:, :3], np.asarray(mesh.tri_verts), process=True)


def poser(m, retourner=False):
    """pose la pièce à plat sur le plateau (z min = 0), centrée en x/y"""
    if retourner:
        m = m.rotate((0, 180, 0))
    (x0, y0, z0, x1, y1, z1) = m.bounding_box()
    return m.translate((-(x0 + x1) / 2, -(y0 + y1) / 2, -z0))


PIECES = {}


def construire():
    PIECES["coque"] = coque()
    PIECES["grille"] = grille()
    PIECES["diffuseur"] = diffuseur()
    PIECES["dos"] = dos()
    return PIECES


if __name__ == "__main__":
    import os
    construire()
    os.makedirs("stl", exist_ok=True)
    export = {
        "1_coque_face_avant": poser(PIECES["coque"]),             # face avant sur le plateau
        "2_grille": poser(PIECES["grille"]),                      # encoches vers le haut
        "3_diffuseur_PLA_blanc": poser(PIECES["diffuseur"]),
        "4_dos": poser(PIECES["dos"], retourner=True),            # face mur sur le plateau
    }
    for nom, m in export.items():
        t = to_trimesh(m)
        t.export(f"stl/{nom}.stl")
        bb = t.bounds
        print(f"{nom:28s} {bb[1][0]-bb[0][0]:6.1f} x {bb[1][1]-bb[0][1]:6.1f} x {bb[1][2]-bb[0][2]:5.1f} mm"
              f"  étanche={t.is_watertight}  vol={t.volume/1000:6.1f} cm3")
    print(f"Boîtier : {W:.1f} x {H:.1f} x {D_COQUE+EP_DOS:.1f} mm ; piliers {GAP_PILIER-MOUSSE:.1f} mm")
