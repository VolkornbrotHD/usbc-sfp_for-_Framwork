"""Can a flat 3 mm end mill coming straight down cut the tub? Height map test on the STL files.
Holes (taps, countersinks) and side features (rails, latch pockets, cooling slots) are separate setups."""
import os, re
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
G, R = .1, 1.5


def tris(f):
    v = [list(map(float, m)) for m in re.findall(r'vertex\s+(\S+)\s+(\S+)\s+(\S+)', open(f).read())]
    return np.array(v).reshape(-1, 3, 3)


def hmap(T):
    lo, hi = T.min((0, 1)) - 3, T.max((0, 1)) + 3
    X = np.arange(lo[0], hi[0], G) + .0531
    Y = np.arange(lo[1], hi[1], G) + .0537
    H = np.full((len(X), len(Y)), lo[2] + 3)
    for a, b, c in T:
        d = (b[0]-a[0])*(c[1]-a[1]) - (c[0]-a[0])*(b[1]-a[1])
        if abs(d) < 1e-9:
            continue
        i = np.searchsorted(X, [min(a[0], b[0], c[0]), max(a[0], b[0], c[0])])
        j = np.searchsorted(Y, [min(a[1], b[1], c[1]), max(a[1], b[1], c[1])])
        if i[0] == i[1] or j[0] == j[1]:
            continue
        x, y = np.meshgrid(X[i[0]:i[1]], Y[j[0]:j[1]], indexing='ij')
        u = ((x-a[0])*(c[1]-a[1]) - (c[0]-a[0])*(y-a[1])) / d
        w = ((b[0]-a[0])*(y-a[1]) - (x-a[0])*(b[1]-a[1])) / d
        m = (u >= -1e-9) & (w >= -1e-9) & (u + w <= 1 + 1e-9)
        s = H[i[0]:i[1], j[0]:j[1]]
        s[m] = np.maximum(s[m], (a[2] + u*(b[2]-a[2]) + w*(c[2]-a[2]))[m])
    return X, Y, H


def morph(H, f):
    k, O = int(R / G), H.copy()
    for i in range(-k, k + 1):
        for j in range(-k, k + 1):
            if (i*i + j*j) * G * G <= R * R:
                O = f(O, np.roll(H, (i, j), (0, 1)))
    return O


for f, flip in (('Tub', 0), ('Tub', 1)):     # the lids are sheet metal
    T = tris(os.path.join(HERE, f + '.stl')) * (np.array([-1, 1, -1]) if flip else 1)
    X, Y, H = hmap(T)
    left = morph(morph(H, np.maximum), np.minimum) - H
    bad = left > .05
    core = bad.copy()
    for s in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        core &= np.roll(bad, s, (0, 1))
    todo, n = {tuple(q) for q in np.argwhere(core)}, []
    while todo:
        stack, c = [todo.pop()], []
        while stack:
            q = stack.pop()
            c.append(q)
            for i in range(-2, 3):
                for j in range(-2, 3):
                    r = (q[0] + i, q[1] + j)
                    if r in todo:
                        todo.remove(r)
                        stack.append(r)
        n.append(c)
    print('%s from %s: %d places the tool cannot reach' % (f, 'below' if flip else 'above', len(n)))
    for c in n:
        i, j = np.array(c).T
        print('   x %.1f  y %.1f  %.1f mm2  %.2f mm high' % (X[i].mean() * (-1 if flip else 1), Y[j].mean(), len(c)*G*G, left[i, j].max()))
