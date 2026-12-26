#!/usr/bin/env python3
"""
Exports the print-ready STL and 3MF files and, optionally, the meshes of the web page.

Usage: python3 export.py              writes stl/ and 3mf/
       CASE=2 python3 export.py [SITE_DIR]   the same for version 2, in v2/
       python3 export.py SITE_DIR     also writes SITE_DIR/mesh/ for the 3D viewer
"""
import json
import os
import sys
import zipfile

import numpy as np

import case as cs
import matrix_enclosure as me
import remote as rm

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "v2") if cs.V2 else HERE      # CASE=2: every file of version 2

BED_CENTRE = 128.0      # P2S bed: 256 x 256 mm

# two-colour objects as single files: name -> parts in filament order (filament 1 is always the white)
TWO_COLOUR = {
    "2_facade": ("multicolour/2b_facade_white", "multicolour/2a_facade_blue"),
    "3_screen_filter": ("multicolour/3b_screen_diffuser_white", "multicolour/3a_screen_grid_black"),
    "5_remote_front": ("remote/multicolour/5b_remote_white", "remote/multicolour/5a_remote_black"),
}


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


def write_3mf(name, parts, path):
    """one object made of several named parts, part k on filament k; no print settings inside.
    The filament goes in model_settings.config, the only place Bambu Studio reads it per part:
    2.4 applies a standard 3MF colour to the whole object, later versions turn it into painting."""
    objects, components, config = [], [], []
    whole = len(parts) + 1
    for k, (part, m) in enumerate(parts, 1):
        t = me.to_trimesh(m)
        t.merge_vertices()
        assert t.is_watertight, (path, part)
        v = "".join(f'<vertex x="{x:.5f}" y="{y:.5f}" z="{z:.5f}"/>' for x, y, z in t.vertices)
        f = "".join(f'<triangle v1="{a}" v2="{b}" v3="{c}"/>' for a, b, c in t.faces)
        objects.append(f'<object id="{k}" name="{part}" type="model"><mesh><vertices>{v}</vertices>'
                       f'<triangles>{f}</triangles></mesh></object>\n')
        components.append(f'<component objectid="{k}"/>')
        config.append(f'<part id="{k}" subtype="normal_part"><metadata key="name" value="{part}"/>'
                      f'<metadata key="extruder" value="{k}"/></part>\n')
    head = '<?xml version="1.0" encoding="UTF-8"?>\n'
    files = {
        "[Content_Types].xml": head +
        '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
        '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
        '<Default Extension="model" ContentType="application/vnd.ms-package.3dmanufacturing-3dmodel+xml"/>'
        '<Default Extension="config" ContentType="text/xml"/></Types>',
        "_rels/.rels": head +
        '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
        '<Relationship Target="/3D/3dmodel.model" Id="rel0" '
        'Type="http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel"/></Relationships>',
        "3D/3dmodel.model": head +
        '<model unit="millimeter" xml:lang="en-US" '
        'xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02">\n'
        '<metadata name="Application">table-tennis-scoreboard export.py</metadata>\n'
        f'<resources>\n{"".join(objects)}'
        f'<object id="{whole}" name="{name}" type="model"><components>{"".join(components)}</components></object>\n'
        f'</resources>\n<build><item objectid="{whole}" '
        f'transform="1 0 0 0 1 0 0 0 1 {BED_CENTRE:g} {BED_CENTRE:g} 0"/></build>\n</model>\n',
        "Metadata/model_settings.config": head +
        f'<config>\n<object id="{whole}"><metadata key="name" value="{name}"/>'
        f'<metadata key="extruder" value="1"/>\n{"".join(config)}</object>\n</config>\n',
    }
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
        for n, text in files.items():       # fixed date: the same model gives the same file
            z.writestr(zipfile.ZipInfo(n, (2020, 1, 1, 0, 0, 0)), text, zipfile.ZIP_DEFLATED)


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
    if not cs.V2:
        out["8_supermini_adapter"] = me.lay_flat(me.supermini_adapter())                # only with an ESP32-C3 SuperMini
        out["9_pogo_shim"] = me.lay_flat(rm.pogo_shim())                                 # x2, behind the case's connectors
    else:
        out["10_charging_dock"] = me.lay_flat(cs.dock().rotate((90, 0, 0)))              # upright, neck up
        out["11_panel_frame"] = me.lay_flat(cs.panel_frame(), flip=True)                 # back side down, feet up
        out["12_cable_clip"] = me.lay_flat(cs.cable_clip())                              # x7, on its side
    front = rm.front_shell()
    out["remote/5_remote_front"] = me.lay_flat(front)                                # face down
    names = ("remote/multicolour/5a_remote_black", "remote/multicolour/5b_remote_white")
    out.update(zip(names, lay_flat_group(list(rm.facade_colours(front)))))
    out["remote/6_remote_back"] = me.lay_flat(rm.back(), flip=True)                  # magnet side down
    return out


def assembly_meshes():
    """meshes in the assembly frame for the viewer (the grid and the diffuser start at z = 0:
    the page moves them back by LIP_T); the remote parts in the remote's own frame"""
    blue, white = cs.facade_colours(cs.facade())
    mag_body, mag_plate = cs.magnets()
    rb, rw = rm.facade_colours(rm.front_shell())
    return {
        "assembly/body": cs.shell(), "assembly/facade_blue": blue, "assembly/facade_white": white,
        "assembly/mag_body": mag_body, "assembly/mag_plate": mag_plate,
        "assembly/back": cs.back(), "assembly/kickstand": cs.kickstand(),
        "assembly/diffuser": me.diffuser().translate((0, cs.YC, 0)),
        "assembly/grid": me.grid().translate((0, cs.YC, me.DIFF_T)),
        "remote/front_black": rb, "remote/front_white": rw, "remote/back": rm.back(),
        **({"assembly/dock": cs.dock(), "assembly/panel_frame": cs.panel_frame(), "assembly/clips": cs.placed_clips()} if cs.V2 else {}),
        **{f"remote/{k}": m for k, m in rm.internals().items()},
    }


def pogo_cutaways():
    """the plastic around a pogo connector, lower half only, for the soldering view of the page. Frame: z = 0 at the
    connector's face, growing towards its pins; y up; x along the pins (façade at -x in the left bay, else +x)"""
    zc, m = cs.REM_Z0 + rm.CONN_Z, cs.BAY_MID
    case = (cs.dock() if cs.V2 else cs.shell()) ^ me.box(-cs.CENTRE / 2 - 1, cs.CENTRE / 2 + 1, m - 9, m, zc - 16, zc + 16)
    remote = (rm.front_shell() + rm.back()) ^ me.box(-1, 13, rm.H / 2 - 9, rm.H / 2, rm.CONN_Z - 16, rm.CONN_Z + 16)
    c = cs.CENTRE / 2
    left = case.transform([[0, 0, 1, -zc], [0, 1, 0, -m], [-1, 0, 0, c]])
    right = case.transform([[0, 0, -1, zc], [0, 1, 0, -m], [1, 0, 0, c]])
    rem = remote.transform([[0, 0, -1, rm.CONN_Z], [0, 1, 0, -rm.H / 2], [1, 0, 0, 0]])
    keep = me.box(-20, 20, -20, 20, -1, 13)
    return {"assembly/pogo_left": left ^ keep, "assembly/pogo_right": right ^ keep, "assembly/pogo_remote": rem ^ keep}


def main():
    site = sys.argv[1] if len(sys.argv) > 1 else None
    stl_dir = os.path.join(OUT, "stl")
    parts = print_parts()
    for name, m in parts.items():
        path = os.path.join(stl_dir, f"{name}.stl")
        os.makedirs(os.path.dirname(path), exist_ok=True)
        t = write_stl(m, path)
        b = t.bounds
        print(f"{name:38s} {b[1][0]-b[0][0]:6.1f} x {b[1][1]-b[0][1]:6.1f} x {b[1][2]-b[0][2]:5.1f} mm"
              f"  {t.volume/1000:6.1f} cm3")
    os.makedirs(os.path.join(OUT, "3mf"), exist_ok=True)
    for name, group in TWO_COLOUR.items():
        write_3mf(name, [(g.split("/")[-1], parts[g]) for g in group], os.path.join(OUT, "3mf", f"{name}.3mf"))
        print(f"3mf/{name}.3mf")
    print(f"Case: {cs.W:.1f} x {cs.H:.1f} x {cs.D + cs.BACK_T + cs.FACADE_T:.1f} mm, remote: {rm.L} x {rm.H} x {rm.T} mm")
    if site:
        for sub in ("print", "assembly", "remote"):
            os.makedirs(os.path.join(site, "mesh", sub), exist_ok=True)
        for name, m in parts.items():
            write_json_mesh(m, os.path.join(site, "mesh", "print", name.split("/")[-1] + ".json"))
        rparts = list(rm.internals())
        for name, m in {**assembly_meshes(), **pogo_cutaways()}.items():
            write_json_mesh(m, os.path.join(site, "mesh", name + ".json"))
        with open(os.path.join(site, "mesh", "dims.json"), "w") as f:
            json.dump({**cs.dims(), "lip": me.LIP_T, "chamfer": me.CHAMFER_ANGLE,
                       "remote_parts": ["front_black", "front_white", "back"] + rparts}, f)
        print(f"Web meshes written to {os.path.join(site, 'mesh')}")


if __name__ == "__main__":
    main()
