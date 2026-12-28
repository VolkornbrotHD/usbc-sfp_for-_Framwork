"""Put the printable parts, already turned the right way up, into Framework_Card_One_Board_print.3mf.

Copied from leia's SFP-Framwork-13 project (mechanical/make_print_file.py), without the test pieces.
Run after build_enclosure.py:  python3 make_print_file.py
Tub stands on its floor, with a separate block under its plug end to be broken off; both lids lie on
their flat outer face. Units are mm.
"""
import collections
import os
import zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
# name, how to turn it, x and y of the lower left corner on the plate
FILES = {"Framework_Card_One_Board_print.3mf": [("Tub", "", 60, 60), ("Card_lid", "flip", 100, 60), ("Outer_lid", "flip", 136, 60)]}
TURN = {"": lambda x, y, z: (x, y, z), "flip": lambda x, y, z: (x, -y, -z), "stand": lambda x, y, z: (x, z, -y)}
# Support in the coordinates of the model. The plug end hangs 1.6 mm above the plate; one 0.2 mm layer stays free.
SUPPORT = {"Tub": (1.0, 29.1, -1.0, 29.0, 32.0, 0.4)}


def block(x0, y0, z0, x1, y1, z1):
    c = [(x, y, z) for z in (z0, z1) for y in (y0, y1) for x in (x0, x1)]
    t = [(0, 2, 1), (1, 2, 3), (4, 5, 6), (5, 7, 6), (0, 1, 4), (1, 5, 4), (2, 6, 3), (3, 6, 7), (0, 4, 2), (2, 4, 6), (1, 3, 5), (3, 7, 5)]
    return [c[i] for f in t for i in f]


def load(name, turn):
    verts, index, tris, cur = [], {}, [], []
    points = [[float(v) for v in p[1:]] for p in map(str.split, open(os.path.join(HERE, name + ".stl"))) if p and p[0] == "vertex"]
    for p in points + (block(*SUPPORT[name]) if name in SUPPORT else []):
        v = TURN[turn](*p)
        key = tuple(round(c, 4) for c in v)
        if key not in index:
            index[key] = len(verts)
            verts.append(key)
        cur.append(index[key])
        if len(cur) == 3:
            if len(set(cur)) == 3:
                tris.append(tuple(cur))
            cur = []
    low = [min(v[i] for v in verts) for i in range(3)]
    return [tuple(v[i] - low[i] for i in range(3)) for v in verts], tris


def open_edges(tris):
    n = collections.Counter()
    for a, b, c in tris:
        for e in ((a, b), (b, c), (c, a)):
            n[e] += 1
    return sum(1 for (a, b), k in n.items() if n[(b, a)] != k)


def write(filename, parts):
    objects, items = [], []
    for i, (name, turn, px, py) in enumerate(parts, 1):
        verts, tris = load(name, turn)
        size = [max(v[k] for v in verts) for k in range(3)]
        print("%-10s %.1f x %.1f x %.1f mm, %d triangles, open edges: %d"
              % (name, *size, len(tris), open_edges(tris)))
        objects.append('<object id="%d" name="%s" type="model"><mesh><vertices>%s</vertices><triangles>%s</triangles></mesh></object>' % (
            i, name,
            "".join('<vertex x="%.4f" y="%.4f" z="%.4f"/>' % v for v in verts),
            "".join('<triangle v1="%d" v2="%d" v3="%d"/>' % t for t in tris)))
        items.append('<item objectid="%d" transform="1 0 0 0 1 0 0 0 1 %g %g 0"/>' % (i, px, py))

    HEAD = '<?xml version="1.0" encoding="UTF-8"?>\n'
    model = HEAD + ('<model unit="millimeter" xml:lang="en-US" xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02">'
                    "<resources>%s</resources><build>%s</build></model>" % ("".join(objects), "".join(items)))
    types = HEAD + ('<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
                    '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
                    '<Default Extension="model" ContentType="application/vnd.ms-package.3dmanufacturing-3dmodel+xml"/></Types>')
    rels = HEAD + ('<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
                   '<Relationship Target="/3D/3dmodel.model" Id="rel0" Type="http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel"/></Relationships>')
    with zipfile.ZipFile(os.path.join(HERE, filename), "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("[Content_Types].xml", types)
        z.writestr("_rels/.rels", rels)
        z.writestr("3D/3dmodel.model", model)


for f, parts in FILES.items():
    write(f, parts)
