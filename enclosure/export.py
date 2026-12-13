#!/usr/bin/env python3
"""
Exports the print-ready STL files and, optionally, the meshes of the web page.

Usage: python3 export.py              writes stl/
       python3 export.py SITE_DIR     also writes SITE_DIR/mesh/ for the 3D viewer
"""
import json
import os
import sys

import numpy as np

import matrix_enclosure as me

HERE = os.path.dirname(os.path.abspath(__file__))


def lay_flat_group(parts, flip=False):
    """lays several parts flat with the same translation (pieces of one multicolour object)"""
    if flip:
        parts = [m.rotate((0, 180, 0)) for m in parts]
    whole = parts[0]
    for m in parts[1:]:
        whole = whole + m
    x0, y0, z0, x1, y1, z1 = whole.bounding_box()
    return [m.translate((-(x0 + x1) / 2, -(y0 + y1) / 2, -z0)) for m in parts]


def write_stl(m, path):
    t = me.to_trimesh(m)
    assert t.is_watertight, path
    t.export(path)
    return t


def write_json_mesh(m, path):
    t = me.to_trimesh(m)
    t.merge_vertices()
    data = {"v": np.round(t.vertices, 3).ravel().tolist(), "i": t.faces.ravel().tolist()}
    with open(path, "w") as f:
        json.dump(data, f, separators=(",", ":"))


def print_parts():
    """every printed file, laid flat in its print orientation"""
    P = me.build()
    black, blue, white = me.facade_colours(P["shell"])
    out = {"1_front_shell": me.lay_flat(P["shell"])}                     # single colour, face down
    names = ("multicolour/1a_shell_black", "multicolour/1b_facade_blue", "multicolour/1c_lines_white")
    out.update(zip(names, lay_flat_group([black, blue, white])))        # AMS, face down
    # optional charging docks for the remotes: only the shell (and its black body) changes
    docked = me.shell(docks=True)
    out["charging_docks/1_front_shell_docks"] = me.lay_flat(docked)
    out["charging_docks/1a_shell_black_docks"] = lay_flat_group(list(me.facade_colours(docked)))[0]
    out["2_grid"] = me.lay_flat(P["grid"])                               # notches up
    out["3_diffuser_white"] = me.lay_flat(P["diffuser"])
    out["4_back"] = me.lay_flat(P["back"], flip=True)                    # wall side down
    return out


def assembly_meshes():
    """meshes in the assembly frame for the viewer; the diffuser and the grid start at z = 0:
    the page moves them back by LIP_T (thickness of the lip in front of the diffuser)"""
    P = me.build()
    black, blue, white = me.facade_colours(P["shell"])
    return {
        "shell_black": black, "shell_black_docks": me.facade_colours(me.shell(docks=True))[0], "shell_blue": blue, "shell_white": white, "back": P["back"],
        "diffuser": P["diffuser"].translate((0, me.YC, 0)),
        # printed notches up = notches towards the LEDs (+z) once in the case: no rotation
        "grid": P["grid"].translate((0, me.YC, me.DIFF_T)),
    }


def main():
    site = sys.argv[1] if len(sys.argv) > 1 else None
    stl_dir = os.path.join(HERE, "stl")
    for sub in ("multicolour", "charging_docks"):
        os.makedirs(os.path.join(stl_dir, sub), exist_ok=True)
    parts = print_parts()
    for name, m in parts.items():
        t = write_stl(m, os.path.join(stl_dir, f"{name}.stl"))
        b = t.bounds
        print(f"{name:30s} {b[1][0]-b[0][0]:6.1f} x {b[1][1]-b[0][1]:6.1f} x {b[1][2]-b[0][2]:5.1f} mm"
              f"  {t.volume/1000:6.1f} cm3")
    print(f"Case: {me.W:.1f} x {me.H:.1f} x {me.SHELL_D + me.BACK_T:.1f} mm")
    if site:
        for sub in ("print", "assembly"):
            os.makedirs(os.path.join(site, "mesh", sub), exist_ok=True)
        for name, m in parts.items():
            write_json_mesh(m, os.path.join(site, "mesh", "print", name.split("/")[-1] + ".json"))
        for name, m in assembly_meshes().items():
            write_json_mesh(m, os.path.join(site, "mesh", "assembly", name + ".json"))
        with open(os.path.join(site, "mesh", "model.json"), "w") as f:
            json.dump({"lip": me.LIP_T, "chamfer": me.CHAMFER_ANGLE}, f)
        print(f"Web meshes written to {os.path.join(site, 'mesh')}")


if __name__ == "__main__":
    main()
