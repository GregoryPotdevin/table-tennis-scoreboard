#!/usr/bin/env python3
"""Exporte les STL d'impression (variante par défaut + cadres de test) et les maillages de la page 3D."""
import json, os, sys
import numpy as np
import boitier_matrice as bm

VARIANTES = {
    "A": dict(nom="Lèvre 2,4 mm, chanfrein 1 mm", LEVRE_EP=2.4, CHANF_ANGLE=45.0, CHANF_PROF=1.0),
    "B": dict(nom="Lèvre 1,0 mm, chanfrein 45°", LEVRE_EP=1.0, CHANF_ANGLE=45.0, CHANF_PROF=None),
    "C": dict(nom="Lèvre 0,6 mm, chanfrein 45°", LEVRE_EP=0.6, CHANF_ANGLE=45.0, CHANF_PROF=None),
    "D": dict(nom="Lèvre 1,0 mm, chanfrein 60°", LEVRE_EP=1.0, CHANF_ANGLE=60.0, CHANF_PROF=None),
}
DEFAUT = "B"


def regler(v):
    for k in ("LEVRE_EP", "CHANF_ANGLE", "CHANF_PROF"):
        setattr(bm, k, v[k])
    bm.Z_DOS_PANNEAU = bm.LEVRE_EP + bm.EMPIL
    bm.GAP_PILIER = bm.D_COQUE - bm.Z_DOS_PANNEAU


def poser_groupe(ms, retourner=False):
    """pose plusieurs pièces avec la même translation (pièces d'un même objet multicolore)"""
    if retourner:
        ms = [m.rotate((0, 180, 0)) for m in ms]
    tout = ms[0]
    for m in ms[1:]:
        tout = tout + m
    x0, y0, z0, x1, y1, z1 = tout.bounding_box()
    return [m.translate((-(x0 + x1) / 2, -(y0 + y1) / 2, -z0)) for m in ms]


def stl(m, chemin):
    t = bm.to_trimesh(m)
    assert t.is_watertight, chemin
    t.export(chemin)
    return t


def json_mesh(m, chemin):
    t = bm.to_trimesh(m)
    t.merge_vertices()
    s = json.dumps({"v": np.round(t.vertices, 3).ravel().tolist(), "i": t.faces.ravel().tolist()}, separators=(",", ":"))
    open(chemin, "w").write(s)


if __name__ == "__main__":
    site = sys.argv[1] if len(sys.argv) > 1 else None
    os.makedirs("stl/multicolore", exist_ok=True)
    os.makedirs("stl/tests", exist_ok=True)
    impr = {}
    # --- variante par défaut : fichiers d'impression
    regler(VARIANTES[DEFAUT])
    P = bm.construire()
    noir, fond, blanc = bm.facade_couleurs(P["coque"])
    impr["1_coque_face_avant"] = bm.poser(P["coque"])
    for nom, m in zip(("multicolore/1a_coque_noir", "multicolore/1b_facade_bleu", "multicolore/1c_traits_blanc"),
                      poser_groupe([noir, fond, blanc])):
        impr[nom] = m
    impr["2_grille"] = bm.poser(P["grille"])
    impr["3_diffuseur_PLA_blanc"] = bm.poser(P["diffuseur"])
    impr["4_dos"] = bm.poser(P["dos"], retourner=True)
    # --- cadres de test (un panneau 8x8)
    for k, (cle, v) in enumerate(VARIANTES.items()):
        regler(v)
        impr[f"tests/cadre_test_{cle}"] = bm.poser(bm.cadre_test(k + 1))
    impr["tests/grille_test_8x8"] = bm.poser(bm.grille(8))
    impr["tests/diffuseur_test"] = bm.poser(bm.diffuseur(8 * bm.PAS_LED + 0.6))
    for nom, m in impr.items():
        t = stl(m, f"stl/{nom}.stl")
        b = t.bounds
        print(f"{nom:34s} {b[1][0]-b[0][0]:6.1f} x {b[1][1]-b[0][1]:6.1f} x {b[1][2]-b[0][2]:5.1f}")

    if site:
        os.makedirs(f"{site}/mesh/p", exist_ok=True)
        for nom, m in impr.items():
            json_mesh(m, f"{site}/mesh/p/{nom.split('/')[-1]}.json")
        info = {}
        for cle, v in VARIANTES.items():
            regler(v)
            P = bm.construire()
            os.makedirs(f"{site}/mesh/v/{cle}", exist_ok=True)
            n, f, b = bm.facade_couleurs(P["coque"])
            for nom, m in (("noir", n), ("fond", f), ("blanc", b), ("dos", P["dos"])):
                json_mesh(m, f"{site}/mesh/v/{cle}/{nom}.json")
            info[cle] = {"nom": v["nom"], "lev": v["LEVRE_EP"]}
        regler(VARIANTES[DEFAUT])
        P = bm.construire()
        # grille et diffuseur à LEVRE_EP = 0 : la page les décale de 'lev'
        json_mesh(P["diffuseur"].translate((0, bm.YC, 0)), f"{site}/mesh/v/diffuseur.json")
        json_mesh(P["grille"].rotate((0, 180, 0)).translate((0, bm.YC, bm.DIFF_EP + bm.GRILLE_H)), f"{site}/mesh/v/grille.json")
        info["_defaut"] = DEFAUT
        json.dump(info, open(f"{site}/mesh/variantes.json", "w"), ensure_ascii=False)
