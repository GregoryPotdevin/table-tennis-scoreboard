#!/usr/bin/env python3
"""
Exports the print-ready STL files and, optionally, the meshes of the web page.

Usage: python3 export.py              writes stl/
       CASE_225=1 python3 export.py   writes stl/case_225/ (see PRINTED.md)
       python3 export.py SITE_DIR     also writes SITE_DIR/mesh/ for the 3D viewer
"""
import json
import os
import sys

import numpy as np

import case as cs
import matrix_enclosure as me
import remote as rm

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
    out = {"1_case_body": me.lay_flat(cs.shell())}                                  # face down, one colour
    plate = cs.facade()
    out["2_facade"] = me.lay_flat(plate)                                             # face down, pins up
    names = ("multicolour/2a_facade_blue", "multicolour/2b_facade_white")
    out.update(zip(names, lay_flat_group(list(cs.facade_colours(plate)))))           # AMS
    # screen filter: the black grid printed straight onto the white diffuser, notches up (AMS)
    names = ("multicolour/3a_screen_grid_black", "multicolour/3b_screen_diffuser_white")
    out.update(zip(names, lay_flat_group([me.grid().translate((0, 0, me.DIFF_T)), me.diffuser()])))
    out["3_grid"] = me.lay_flat(me.grid())                                           # without AMS: two parts
    out["3_diffuser_white"] = me.lay_flat(me.diffuser())
    out["4_case_back"] = me.lay_flat(cs.back(), flip=True)                          # wall side down
    out["7_kickstand"] = me.lay_flat(cs.kickstand(), flip=True)                     # outer face down, knuckles up
    front = rm.front_shell()
    out["remote/5_remote_front"] = me.lay_flat(front)                                # face down
    names = ("remote/multicolour/5a_remote_black", "remote/multicolour/5b_remote_blue",
             "remote/multicolour/5c_remote_white")
    out.update(zip(names, lay_flat_group(list(rm.facade_colours(front)))))
    out["remote/6_remote_back"] = me.lay_flat(rm.back(), flip=True)                  # magnet side down
    return out


def assembly_meshes():
    """meshes in the assembly frame for the viewer (the grid and the diffuser start at z = 0:
    the page moves them back by LIP_T); the remote parts in the remote's own frame"""
    blue, white = cs.facade_colours(cs.facade())
    mag_body, mag_plate = cs.magnets()
    rb, rf, rw = rm.facade_colours(rm.front_shell())
    return {
        "assembly/body": cs.shell(), "assembly/facade_blue": blue, "assembly/facade_white": white,
        "assembly/mag_body": mag_body, "assembly/mag_plate": mag_plate,
        "assembly/back": cs.back(), "assembly/kickstand": cs.kickstand(),
        "assembly/diffuser": me.diffuser().translate((0, cs.YC, 0)),
        "assembly/grid": me.grid().translate((0, cs.YC, me.DIFF_T)),
        "remote/front_black": rb, "remote/front_blue": rf, "remote/front_white": rw, "remote/back": rm.back(),
        **{f"remote/{k}": m for k, m in rm.internals().items()},
    }


def main():
    site = sys.argv[1] if len(sys.argv) > 1 else None
    stl_dir = os.path.join(HERE, "stl", "case_225") if os.environ.get("CASE_225") else os.path.join(HERE, "stl")
    parts = print_parts()
    for name, m in parts.items():
        path = os.path.join(stl_dir, f"{name}.stl")
        os.makedirs(os.path.dirname(path), exist_ok=True)
        t = write_stl(m, path)
        b = t.bounds
        print(f"{name:38s} {b[1][0]-b[0][0]:6.1f} x {b[1][1]-b[0][1]:6.1f} x {b[1][2]-b[0][2]:5.1f} mm"
              f"  {t.volume/1000:6.1f} cm3")
    print(f"Case: {cs.W:.1f} x {cs.H:.1f} x {cs.D + cs.BACK_T + cs.FACADE_T:.1f} mm, remote: {rm.L} x {rm.H} x {rm.T} mm")
    if site:
        for sub in ("print", "assembly", "remote"):
            os.makedirs(os.path.join(site, "mesh", sub), exist_ok=True)
        for name, m in parts.items():
            write_json_mesh(m, os.path.join(site, "mesh", "print", name.split("/")[-1] + ".json"))
        rparts = list(rm.internals())
        for name, m in assembly_meshes().items():
            write_json_mesh(m, os.path.join(site, "mesh", name + ".json"))
        with open(os.path.join(site, "mesh", "dims.json"), "w") as f:
            json.dump({**cs.dims(), "lip": me.LIP_T, "chamfer": me.CHAMFER_ANGLE,
                       "remote_parts": ["front_black", "front_blue", "front_white", "back"] + rparts}, f)
        print(f"Web meshes written to {os.path.join(site, 'mesh')}")


if __name__ == "__main__":
    main()
