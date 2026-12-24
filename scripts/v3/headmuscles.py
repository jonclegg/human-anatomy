# The muscles of the head and neck: deep neck, throat, voice box, eye, jaw, tongue, the long muscles of the nape, and the face.
# They are put in from deep to superficial. Each is drawn from its origin to its insertion through a few points, then laid:
# its line or its skin is moved out of the bones and of the deeper muscles named for it until it rests on them.
import numpy
from scipy.interpolate import CubicSpline
from scipy.spatial import cKDTree
from shapes import *
from shapes import _near, outside
from skull import rise, ORBIT, STYLOID_TIP, VAULT
from trunkbones import VERTEBRAE, DISCS
from senses import EYE, GLOBE

# landmarks other modules can use (left side)
MODIOLUS = vec(2.85, 153.0, 7.5)              # the knot of muscle at the corner of the mouth
EYE_RING = vec(1.64, 159.97, 3.42)            # the ring at the apex of the orbit, from which the straight muscles of the eye start
PULLEY = vec(1.8, 160.42, 7.15)                # where the superior oblique turns
DIGASTRIC_SLING = vec(1.55, 150.45, 3.35)     # its middle tendon, tied to the hyoid
OMOHYOID_SLING = vec(3.9, 143.4, 2.6)         # its middle tendon, over the great vein of the neck
SCALENE_TUBERCLE = vec(4.95, 141.55, 1.25)    # where scalenus anterior meets the first rib; the artery passes behind it, the vein in front

# tips of the side processes of the neck bones, front and back tubercles; and the sides of the forked spines
FRONT = {n: VERTEBRAE[f'C{n}'].wing + vec(-0.05, 0.05, 0.5) for n in range(3, 7)}
BACK = {2: vec(2.42, 151.8, -1.4), **{n: VERTEBRAE[f'C{n}'].wing + vec(0.15, -0.12, -0.45) for n in range(3, 7)}, 7: VERTEBRAE['C7'].wing + vec(0.1, 0, 0)}
SPINE = {1: vec(0.2, 153.9, -4.55), 2: vec(0.42, 151.15, -4.95), **{n: VERTEBRAE[f'C{n}'].spine + vec(0.34, 0, 0) for n in range(3, 7)}, 7: VERTEBRAE['C7'].spine + vec(0.25, 0, 0), **{7 + n: VERTEBRAE[f'T{n}'].spine + vec(0.2, 0, 0) for n in range(1, 8)}}
WING = {n: VERTEBRAE[f'T{n}'].wing for n in range(1, 8)}
def joint(n):
    """the back of the facet joint under neck bone n"""
    d = DISCS[n - 2]; return d.joint + vec(0.1, 0, -0.45)

def uphill(shape, p, d, h=0.03):
    """the way straight out of a shape at points where its distance is already known to be d"""
    g = numpy.stack([shape.f(p + numpy.eye(3)[c] * h) - d for c in range(3)], 1); return g / numpy.maximum(numpy.linalg.norm(g, axis=1, keepdims=True), 1e-9)

size_of = lambda v: numpy.linalg.norm(v, axis=1, keepdims=True).clip(1e-9)
def leaf(grid, thick, tendon=None, grain=0.26):
    """A flat muscle on an even grid of points (side by side, then along), with its full thickness at each: like sheet(), but with a clean round rim however thin it is,
    and with fibres that wander a little and fade out before the rim. tendon: (a, b): shares of the length that are tendon, each one number or one a row; the line between is feathered"""
    m, n = grid.shape[:2]; long, wide = (numpy.linalg.norm(numpy.diff(grid, axis=a), axis=2).sum(a).max() for a in (1, 0)); step = float(numpy.clip(0.22 * thick.max(), 0.022, 0.09)); N, M = int(numpy.clip(long / step, 40, 420)), int(numpy.clip(wide / step, 30, 420)); su, sv = numpy.linspace(0, 1, N), numpy.linspace(0, 1, M)
    fine = lambda g: CubicSpline(numpy.linspace(0, 1, m), CubicSpline(numpy.linspace(0, 1, n), g, axis=1)(su), axis=0)(sv)
    at, full = fine(grid), fine(thick).clip(thick.min(), thick.max()); du, dv = numpy.gradient(at, axis=1), numpy.gradient(at, axis=0); size = lambda v: numpy.linalg.norm(v, axis=2, keepdims=True).clip(1e-9); normal = numpy.cross(du, dv); normal /= size(normal); du /= size(du); dv /= size(dv)
    U, V = numpy.broadcast_to(su, (M, N)), numpy.broadcast_to(sv[:, None], (M, N)); rim = numpy.minimum(numpy.minimum(V, 1 - V) * wide, numpy.minimum(U, 1 - U) * long); rim = rim / max(thick.max(), 0.09); half_ = full / 2 * numpy.sqrt(numpy.clip(0.14 + rim * (1.9 - rim.clip(0, 0.95)), 0.14, 1)); least = float(numpy.clip(0.2 * thick.max(), 0.036, 0.09))
    strand = 2 * numpy.pi * (V * wide / max(grain, 0.05) + 0.3 * numpy.sin(9.1 * V + 1.3) + 0.17 * numpy.sin(23 * V + 4 * U)); wave_ = 0.62 * numpy.cos(strand) + 0.38 * numpy.cos(1.73 * strand + 2.2 * U + 1)
    if grain: half_ = half_ - min(0.02, 0.09 * thick.max()) * (0.5 + 0.5 * wave_) * rise(rim - 0.4)
    half_ = numpy.maximum(half_, numpy.minimum(full / 2, least)); rows_, along_ = numpy.gradient(half_); step_u, step_v = (size(numpy.gradient(at, axis=a))[..., 0] for a in (1, 0)); lean = (du * dv).sum(2); slope_u, slope_v = along_ / step_u, rows_ / step_v; even = numpy.maximum(1 - lean ** 2, 0.2)
    slope = (((slope_u - lean * slope_v) / even)[..., None] * du + ((slope_v - lean * slope_u) / even)[..., None] * dv).reshape(-1, 3); slope *= numpy.minimum(1, 1.2 / size_of(slope))
    points, nor, w = at.reshape(-1, 3), normal.reshape(-1, 3), half_.ravel(); tree = cKDTree(points)
    out_u, out_v = numpy.zeros_like(at), numpy.zeros_like(at); square = lambda a, b: (a - (a * b).sum(2, keepdims=True) * b) / size(a - (a * b).sum(2, keepdims=True) * b); away_u, away_v = square(du, dv), square(dv, du); out_u[:, 0], out_u[:, -1] = -away_u[:, 0], away_u[:, -1]; out_v[0], out_v[-1] = -away_v[0], away_v[-1];      # straight out over the rim, square to it
    out_u, out_v = out_u.reshape(-1, 3), out_v.reshape(-1, 3)
    def f(p):
        far, i = tree.query(p); d = p - points[i]; h = numpy.abs((d * nor[i]).sum(1)); beyond = numpy.hypot((d * out_u[i]).sum(1).clip(0), (d * out_v[i]).sum(1).clip(0))
        return numpy.hypot(h, numpy.maximum(beyond, numpy.sqrt(numpy.maximum(far * far - h * h, 0)) - 1.2 * step)) - w[i] - (d * slope[i]).sum(1).clip(-0.03, 0.03)
    tone = None
    if tendon:
        a, b = (numpy.interp(V, numpy.linspace(0, 1, numpy.size(e)), numpy.atleast_1d(e)) if numpy.size(e) > 1 else numpy.full(V.shape, float(numpy.max(e))) for e in tendon); across_ = numpy.linalg.norm(numpy.diff(at, axis=0), axis=2).sum(0)
        def feather(share, end): teeth = V * max(4, round(across_[int((share if end == 0 else 1 - share) * (N - 1))] / 0.36)); return 1 + (0.5 * numpy.abs(2 * (teeth % 1) - 1) - 0.25) * (0.7 + 0.3 * numpy.sin(2.4 * teeth))
        mark = ((U < a * feather(float(numpy.mean(a)), 0)) | (U > 1 - b * feather(float(numpy.mean(b)), 1))).ravel(); tone = lambda p: mark[tree.query(p)[1]]
    big = thick.max() / 2 + 0.03; return Shape(f, points.min(0) - big, points.max(0) + big, tone)
def carve(shape, obstacles, gap):
    """fit(), asking the obstacles only where the shape itself is: with fifty bones about, that is what makes it quick enough"""
    near = [o for o in obstacles if (o.lo - gap <= shape.hi).all() and (o.hi + gap >= shape.lo).all()]
    def f(p):
        d = shape.f(p)
        for o in near:
            close = d < 0.25; close[close] = outside(p[close], o.lo, o.hi) < gap + 0.3
            if close.any(): d[close] = numpy.maximum(d[close], gap - _near(o, p[close], 0.6))
        return d
    return Shape(f, shape.lo, shape.hi, shape.tone)

class Bones:
    """how far it is to the nearest bone, read off a grid that is worked out block by block as it is asked for"""
    STEP, CELLS = 0.18, 5
    def __init__(self, body): self.body, self.blocks = body, {}
    def fill(self, keys):
        side = numpy.arange(self.CELLS + 1); node = numpy.stack(numpy.meshgrid(side, side, side, indexing='ij'), -1).reshape(-1, 3); at = ((numpy.array(keys)[:, None] * self.CELLS + node[None]) * self.STEP).reshape(-1, 3); d = numpy.full(len(at), 3.0)
        for o in self.body.near(Shape(None, at.min(0), at.max(0)), 1.0):
            close = outside(at, o.lo, o.hi) < 1.0
            if close.any(): d[close] = numpy.minimum(d[close], _near(o, at[close], 1.0))
        for key, block in zip(keys, d.reshape(len(keys), *[self.CELLS + 1] * 3)): self.blocks[key] = block
    def f(self, p):
        q = p / self.STEP; cell = numpy.floor(q).astype(int); w = q - cell; block = numpy.floor_divide(cell, self.CELLS); inner = cell - block * self.CELLS
        which, back = numpy.unique(block, axis=0, return_inverse=True); keys = [tuple(b) for b in which.tolist()]; missing = [b for b in keys if b not in self.blocks]
        if missing: self.fill(missing)
        table = numpy.stack([self.blocks[b] for b in keys]); back = back.ravel(); out = 0
        for corner in range(8): c = numpy.array([corner & 1, corner >> 1 & 1, corner >> 2]); i = inner + c; out = out + table[back, i[:, 0], i[:, 1], i[:, 2]] * numpy.prod(numpy.where(c, w, 1 - w), axis=1)
        return out


class Layers:
    """puts the muscles into the body, each lying on the bones near it and on what is named in `on`"""
    def __init__(self, body): self.body, self.drawn = body, {}; self.bones = Shape(Bones(body).f, (-FAR,) * 3, (FAR,) * 3)      # drawn: the shapes before cutting, which are quicker to ask

    def named(self, on):
        """shapes from a list of shapes and of names already in the body (one missing from a partial build is left out)"""
        return [o if isinstance(o, Shape) else self.drawn.get(o) or self.body.parts[o]['shape'] for o in on if isinstance(o, Shape) or o in self.drawn or o in self.body.parts]

    def together(self, shapes): return Shape(lambda p: numpy.min([o.f(p) for o in shapes], 0), (-FAR,) * 3, (FAR,) * 3)
    def rest(self, points, clear, obstacles, snug=None, share=1.0, rounds=24):
        """points, any grid of them, moved until none is nearer to an obstacle than `clear`; snug: and none farther from this shape than that either, over the first `share` of the way (below 0: over the last)"""
        shape = points.shape; p = points.reshape(-1, 3).copy(); clear = numpy.broadcast_to(clear, shape[:-1]).reshape(-1); first = numpy.broadcast_to((numpy.linspace(0, 1, shape[-2]) <= share) if share > 0 else (numpy.linspace(0, 1, shape[-2]) >= 1 + share), shape[:-1]).reshape(-1)
        around = [o for o in obstacles if (o.lo - clear.max() <= p.max(0)).all() and (o.hi + clear.max() >= p.min(0)).all()]
        for turn in range(rounds):
            moved = False
            if snug:
                d = snug.f(p); loose = (numpy.abs(d - clear) > 0.01) & first
                if loose.any(): p[loose] += uphill(snug, p[loose], d[loose]) * (clear - d)[loose, None].clip(-0.8, 0.8); moved = True
            for o in list(around):
                d = _near(o, p, clear.max() + 0.6); bad = d < clear - 0.004
                if (d - clear).min() > 0.5: around.remove(o)       # too far off to matter again
                if bad.any(): p[bad] += uphill(o, p[bad], d[bad]) * (clear - d)[bad, None].clip(0, 0.4); moved = True
            if not moved: break
            if turn < rounds - 10:      # evened out between moves, so that no kink is left where it slid off an edge
                g = p.reshape(shape)
                for axis in range(len(shape) - 1):
                    if shape[axis] > 2: q = numpy.moveaxis(g, axis, 0); q[1:-1] = 0.5 * q[1:-1] + 0.25 * (q[:-2] + q[2:])
                p = g.reshape(-1, 3)
        return p.reshape(shape)

    def onto(self, point, clear, on=()):
        """a point brought in, or out, to lie `clear` off the nearest bone or named shape"""
        skin = self.together([self.bones, *self.named(on)]); q = vec(point)[None]
        for _ in range(8): d = skin.f(q); q = q + uphill(skin, q, d) * (clear - d)[:, None]
        return q[0]
    def flat(self, rows, thick, on=(), snug=None, share=1.0, gap=0.03, grain=0.26, fine=(24, 18), lay=True, bones=True, **more):
        """a flat muscle through rows of points (origin to insertion). thick: full thickness, one number, a list along, or a grid.
        A point just beside the midline is carried past it, so that the cut there goes through full flesh and the halves meet"""
        grid = numpy.array(rows, float); grid[..., 0] -= 0.28 * ((grid[..., 0] > 0) & (grid[..., 0] < 0.07)); t = numpy.asarray(thick, float); n, m = fine
        grid = numpy.stack([curve(r, count=n)[0] for r in grid]); grid = numpy.stack([curve(c, count=m)[0] for c in grid.transpose(1, 0, 2)], 1)
        su, sv = numpy.linspace(0, 1, n), numpy.linspace(0, 1, m); full = numpy.stack([spread(r, None, su) for r in (t if t.ndim == 2 else t.reshape(1, -1))]); full = numpy.stack([spread(full[:, c], None, sv) for c in range(n)], 1) if len(full) > 1 else numpy.repeat(full, m, 0)
        if lay: grid = self.rest(grid, gap + full / 2, [self.bones] * bones + self.named(on), self.together([self.bones] * bones + self.named(on)) if snug is True else snug, share)
        return leaf(grid, full, grain=grain, **more)
    def belly(self, line, wide, deep=None, on=(), gap=0.03, grain=0.2, lay=True, side=(1, 0, 0), **more):
        """a round or strap-like muscle along a line; wide, deep: half-widths, side: the way it is wide"""
        line = numpy.asarray(line, float); at = stations(line); wide = numpy.atleast_1d(numpy.asarray(wide, float)); deep_ = wide if deep is None else numpy.atleast_1d(numpy.asarray(deep, float))
        if lay:
            dense, s, _ = curve(line, count=max(10, 4 * len(line))); low = numpy.minimum(spread(wide, at if len(wide) == len(at) else None, s), spread(deep_, at if len(deep_) == len(at) else None, s))
            path = self.rest(dense, gap + 0.9 * low, [self.bones, *self.named(on)])
        else: path = line
        if grain and max(wide.max(), deep_.max()) > 0.12: more.setdefault('fibres', (max(5, round(3.3 * (wide.max() + deep_.max()) / grain)), min(0.03, 0.12 * min(wide.max(), deep_.max()))))
        more.setdefault('power', 2.5); return sweep(path, wide, deep_, side=side, at=at, step=more.pop('step', 0.07), **more)
    def put(self, name, shape, group='head', on=(), cut=(), voxel=0.06, tone=None, midline=False, gap=0.02, clear=0.03, but=(), smooth=4, **more):
        """into the body: cut clear of the bones, of what it lies on, and of `cut`; midline: a half that stops at the middle"""
        if tone is not None: shape = shape.toned(tone)
        if midline: shape = shape.keep(half((0.012, 0, 0), (-1, 0, 0)))
        self.drawn[name] = shape; self.body.add(name, carve(carve(shape, self.body.near(shape, but=but), clear), self.named([*on, *cut]), gap), 'muscles', group, voxel=voxel, smooth=smooth, **more)


def add(body):
    L = Layers(body); flat, belly, put = L.flat, L.belly, L.put
    deep_front(L, flat, belly, put); throat(L, flat, belly, put); voice(L, flat, belly, put); eye(L, flat, belly, put); jaw(L, flat, belly, put)
    floor_of_mouth(L, flat, belly, put); nape(L, flat, belly, put); straps(L, flat, belly, put); face(L, flat, belly, put); scalp(L, flat, belly, put); cloak(L, flat, belly, put)


# ---- in front of and beside the spine
def deep_front(L, flat, belly, put):
    room = [L.body.parts[o]['shape'].grow(0.17) for o in ('Laryngopharynx', 'Oropharynx', 'Nasopharynx')]      # kept for the wall of the throat
    upright = belly([(0.55, 139.4, -2.7), (0.75, 142.6, -1.35), (1.05, 146.3, -0.3), (1.05, 149.6, 0.0), (0.72, 152.4, 0.05), (0.28, 154.25, 0.42)], [0.18, 0.36, 0.44, 0.44, 0.34, 0.12], [0.1, 0.15, 0.15, 0.14, 0.13, 0.07])
    lower = belly([(0.95, 139.2, -2.7), (1.35, 141.6, -1.7), (1.95, 144.4, -0.95), FRONT[6] + (-0.1, -0.1, 0)], [0.16, 0.34, 0.32, 0.12], [0.12, 0.19, 0.19, 0.1])
    upper = [belly([FRONT[n] + (-0.05, 0, 0), (1.75, FRONT[n][1] + 1.4, 0.0), (0.95, 152.6, 0.15), (0.3, 154.2, 0.4)], [0.1, 0.22, 0.26, 0.12], [0.08, 0.14, 0.16, 0.08]) for n in (3, 4, 5)]
    put('Left longus colli', join(upright, lower, *upper, k=0.12), 'neck', cut=room, voxel=0.055)
    trunk = belly([(2.25, 146.9, -0.6), (2.05, 149.3, -0.1), (1.75, 152.0, 0.05), (1.25, 154.6, 0.25), (0.65, 156.35, 0.3)], [0.26, 0.5, 0.64, 0.56, 0.32], [0.15, 0.2, 0.22, 0.2, 0.12], tendon=(0, 0.06))
    slips = [belly([FRONT[n], FRONT[n] * 0.55 + vec(2.05, 149.3 + (6 - n) * 0.9, -0.05) * 0.45 + (0, 0.3, 0.1), (1.95, 150.2 + (6 - n) * 0.6, 0)], [0.09, 0.17, 0.18], [0.08, 0.13, 0.15]) for n in (3, 4, 5, 6)]
    put('Left longus capitis', join(trunk, *slips, k=0.18), on=['Left longus colli'], cut=room, voxel=0.055)
    put('Left rectus capitis anterior', belly([(2.35, 154.45, -0.55), (1.85, 155.4, -0.28), (1.2, 156.2, 0.0)], [0.36, 0.42, 0.42], [0.1, 0.14, 0.1], side=(0.75, 0.6, 0)), on=['Left longus capitis'], voxel=0.05)
    put('Left rectus capitis lateralis', belly([(3.65, 154.1, -1.4), (3.4, 155.1, -1.5), (3.1, 156.0, -1.75)], [0.44, 0.46, 0.42], [0.16, 0.24, 0.16], side=(0.2, 0, 1)), voxel=0.05)

    join_at = vec(3.95, 145.0, 0.05); low = lambda n: join_at + (vec(4.55, 143.0, 0.8) - join_at) * (0.28 * (n - 3)); slips = [belly([FRONT[n], FRONT[n] * 0.5 + low(n) * 0.5 + (0.1, 0.1, 0.08), low(n), low(n) + (0.3, -1.0, 0.35)], [0.14, 0.26, 0.32, 0.3], [0.11, 0.22, 0.27, 0.25]) for n in (3, 4, 5, 6)]
    put('Left scalenus anterior', join(*slips, belly([join_at, (4.55, 143.0, 0.8), SCALENE_TUBERCLE], [0.42, 0.44, 0.3], [0.33, 0.31, 0.15], tendon=(0, 0.12)), k=0.16), 'neck')
    gather = vec(4.35, 146.3, -1.35); low = lambda n: gather + (vec(5.25, 143.9, -1.1) - gather) * max(0, 0.3 * (n - 4)); slips = [belly([BACK[n], BACK[n] * 0.5 + low(n) * 0.5 + (0.1, 0.08, 0.05), low(n), low(n) + (0.35, -0.95, 0.1)], [0.14, 0.27, 0.36, 0.36], [0.11, 0.23, 0.3, 0.28]) for n in range(2, 8)]
    put('Left scalenus medius', join(*slips, belly([gather, (5.25, 143.9, -1.1), (5.95, 142.45, -0.85)], [0.48, 0.54, 0.46], [0.36, 0.34, 0.15], side=(0.4, 0, 1), tendon=(0, 0.12)), k=0.16), 'neck', on=['Left scalenus anterior'])
    gather = vec(4.7, 145.0, -2.6); slips = [belly([BACK[n] + (0.05, -0.1, -0.05), BACK[n] * 0.5 + gather * 0.5 + (0.15, 0.1, 0), gather + (0, 0.1 * (6 - n), 0), (5.7, 143.4, -3.1)], [0.12, 0.23, 0.3, 0.3], [0.1, 0.18, 0.24, 0.22], on=['Left scalenus medius']) for n in (4, 5, 6)]
    put('Left scalenus posterior', join(*slips, belly([gather, (5.75, 143.3, -3.15), (6.9, 141.75, -3.45)], [0.34, 0.34, 0.26], [0.26, 0.23, 0.12], on=['Left scalenus medius'], tendon=(0, 0.1)), k=0.16), 'neck', on=['Left scalenus medius'])


# ---- the throat: the lengthwise muscles inside, then the three that wrap round it, each inside the one below
def throat(L, flat, belly, put):
    SPINE_FRONT = 'ligament|vertebra|Atlas|Axis|disc'        # the throat lies right against it: a muscle there is squeezed, not cut
    tube_ = ['Laryngopharynx', 'Oropharynx', 'Nasopharynx']; hung = ['Left palatopharyngeus', 'Left salpingopharyngeus']; thin = dict(voxel=0.042, grain=0.2)
    n = lambda name, shape, **more: put(name, shape, 'neck', voxel=more.pop('voxel', 0.042), **more)
    put('Left palatopharyngeus', flat([[(1.5, 154.45, 1.0), (1.68, 153.9, 0.95), (1.72, 152.4, 0.75), (1.6, 150.6, 0.3), (1.52, 149.3, 0.25)], [(1.6, 154.5, 1.45), (1.75, 154.0, 1.45), (1.82, 152.4, 1.15), (1.72, 150.6, 0.6), (1.62, 149.2, 0.5)], [(1.66, 154.55, 1.9), (1.8, 154.1, 1.85), (1.85, 152.5, 1.55), (1.75, 150.6, 0.95), (1.64, 149.2, 0.75)]], 0.15, on=tube_, bones=False, gap=0.015), 'head', on=tube_, voxel=0.042, gap=0.005, but=SPINE_FRONT)
    n('Left salpingopharyngeus', belly([(1.95, 156.75, 1.45), (1.8, 155.6, 1.45), (1.88, 154.3, 1.35), (1.92, 153.05, 0.95)], [0.09, 0.13, 0.12, 0.07], [0.06, 0.07, 0.06, 0.05], side=(0, 0, 1), on=tube_ + hung[:1]), on=tube_ + hung[:1])
    n('Left levator veli palatini', belly([(2.75, 156.8, 0.45), (2.15, 156.1, 1.35), (1.62, 155.45, 2.05), (0.95, 155.16, 2.15), (0.3, 155.05, 2.05)], [0.16, 0.24, 0.24, 0.24, 0.16], [0.14, 0.17, 0.13, 0.09, 0.07], side=(0.2, 0, 1), on=['Nasopharynx', 'Soft palate', *hung]), on=hung, gap=0.005, voxel=0.035)
    n('Left tensor veli palatini', belly([(2.25, 157.15, 1.7), (1.9, 156.2, 2.15), (1.62, 155.2, 2.42), (1.45, 154.95, 2.52), (0.85, 155.12, 2.75), (0.3, 155.14, 2.85)], [0.5, 0.36, 0.1, 0.07, 0.14, 0.24], [0.08, 0.09, 0.07, 0.05, 0.035, 0.03], side=(-0.45, 0, 0.9), on=['Soft palate'], tendon=(0, 0.42)), on=['Soft palate', 'Nasopharynx', 'Left levator veli palatini'], voxel=0.035)
    n('Uvular muscle', belly([(0, 155.16, 3.1), (0, 155.12, 2.5), (0, 154.95, 1.9), (0, 154.62, 1.45)], [0.12, 0.17, 0.17, 0.09], [0.06, 0.08, 0.08, 0.05], on=['Soft palate', 'Uvula of palate']), on=['Soft palate', 'Uvula of palate'], cut=['Left levator veli palatini', 'Left tensor veli palatini'], paired=False, voxel=0.035)
    n('Left pterygomandibular raphe', belly([(1.68, 155.05, 2.45), (2.3, 154.4, 3.0), (2.85, 153.75, 3.5), (3.12, 153.25, 3.75)], [0.07, 0.085, 0.085, 0.07], [0.05, 0.055, 0.055, 0.05], side=(0, 1, 0.5)), tone=True, voxel=0.03)
    raphe = ['Left pterygomandibular raphe']
    put('Left superior pharyngeal constrictor', flat([[(1.5, 156.15, 3.15), (1.75, 156.1, 2.4), (1.45, 156.25, 1.3), (0.7, 156.4, 0.85), (0.02, 156.5, 0.75)], [(1.62, 155.2, 2.75), (1.95, 155.1, 2.0), (1.6, 155.2, 1.0), (0.8, 155.35, 0.65), (0.02, 155.5, 0.6)], [(2.25, 154.4, 3.05), (2.05, 154.1, 1.9), (1.65, 154.1, 0.95), (0.8, 154.2, 0.6), (0.02, 154.3, 0.55)], [(2.75, 153.75, 3.45), (2.15, 153.3, 2.0), (1.7, 153.2, 0.9), (0.8, 153.2, 0.5), (0.02, 153.2, 0.45)], [(3.0, 152.95, 3.75), (2.1, 152.4, 1.95), (1.65, 152.2, 0.8), (0.8, 152.15, 0.4), (0.02, 152.1, 0.35)]], 0.15, on=tube_ + hung, gap=0.05, bones=False, fine=(40, 28)), 'head', gap=0.005, clear=0.01, but=SPINE_FRONT,
        on=tube_ + hung, cut=[*raphe, 'Left levator veli palatini', 'Left tensor veli palatini'], voxel=0.045, midline=True)
    put('Left stylopharyngeus', belly([STYLOID_TIP + (-0.15, 0.95, -0.15), (3.1, 154.4, 0.55), (2.3, 152.6, 0.95), (1.88, 151.1, 0.85), (1.78, 150.45, 0.82)], [0.1, 0.17, 0.2, 0.19, 0.13], [0.1, 0.14, 0.13, 0.1, 0.08], side=(0, 0, 1), on=['Left superior pharyngeal constrictor', *tube_]), 'head', on=['Left superior pharyngeal constrictor', *tube_, *hung], voxel=0.045)
    inner = [*tube_, *hung, 'Left stylopharyngeus', 'Left superior pharyngeal constrictor']
    put('Left middle pharyngeal constrictor', flat([[(1.45, 151.0, 2.6), (1.85, 152.0, 1.5), (1.65, 153.2, 0.65), (0.8, 154.0, 0.4), (0.02, 154.45, 0.35)], [(1.7, 150.45, 2.2), (1.95, 151.2, 1.2), (1.6, 151.9, 0.4), (0.8, 152.3, 0.2), (0.02, 152.5, 0.2)], [(1.95, 150.65, 1.5), (1.95, 150.7, 0.9), (1.5, 150.8, 0.2), (0.8, 151.1, 0.1), (0.02, 151.2, 0.1)], [(2.12, 150.75, 0.75), (1.85, 150.35, 0.45), (1.4, 150.1, 0.05), (0.8, 150.0, -0.0), (0.02, 150.0, -0.0)]], [0.15, 0.15, 0.13, 0.1, 0.09], on=inner, gap=0.01, bones=False), 'head', on=inner, voxel=0.04, midline=True, gap=0.005, clear=0.0, but=SPINE_FRONT)
    inner.append('Left middle pharyngeal constrictor')
    n('Left inferior pharyngeal constrictor', flat([[(1.95, 149.1, 0.95), (1.9, 149.9, 0.3), (1.5, 150.8, -0.05), (0.8, 151.4, 0.0), (0.02, 151.7, 0.05)], [(1.9, 148.6, 1.05), (2.05, 148.9, 0.35), (1.5, 149.5, -0.15), (0.8, 149.9, -0.15), (0.02, 150.1, -0.15)], [(1.7, 147.6, 1.5), (2.0, 147.5, 0.4), (1.4, 147.6, -0.15), (0.8, 147.7, -0.2), (0.02, 147.8, -0.2)], [(1.4, 146.7, 1.6), (1.6, 146.5, 0.5), (1.1, 146.4, -0.05), (0.6, 146.4, -0.15), (0.02, 146.45, -0.15)], [(1.1, 146.0, 1.45), (1.25, 145.95, 0.6), (0.85, 145.95, 0.05), (0.5, 145.95, -0.08), (0.02, 145.95, -0.1)]], [0.15, 0.15, 0.13, 0.1, 0.09], on=[*inner, 'Thyroid cartilage', 'Cricoid cartilage'], gap=0.01, bones=False),
      on=[*inner, 'Thyroid cartilage', 'Cricoid cartilage'], voxel=0.04, midline=True, gap=0.005, clear=0.0, but=SPINE_FRONT)


# ---- the voice box: small muscles that open, close and stretch the vocal folds
def voice(L, flat, belly, put):
    gristle = ['Thyroid cartilage', 'Cricoid cartilage', 'Epiglottis', 'Left arytenoid cartilage', 'Left corniculate cartilage']; bands = [*gristle, 'Left vocal ligament']
    n = lambda name, shape, on=gristle, **more: put(name, shape, 'neck', on=on, gap=0.008, voxel=more.pop('voxel', 0.026), **more); web = dict(gap=0.01, grain=0.12)
    n('Straight part of left cricothyroid', flat([[(0.28, 146.0, 2.05), (0.42, 146.4, 2.25), (0.55, 146.85, 2.6)], [(0.5, 146.0, 1.98), (0.7, 146.4, 2.1), (0.85, 146.85, 2.35)], [(0.68, 146.0, 1.86), (0.95, 146.4, 1.9), (1.15, 146.8, 2.08)]], 0.15, on=gristle, **web))
    n('Oblique part of left cricothyroid', flat([[(0.72, 145.98, 1.84), (1.05, 146.4, 1.85), (1.3, 146.85, 1.85)], [(0.85, 145.92, 1.7), (1.25, 146.25, 1.5), (1.58, 146.75, 1.35)], [(0.95, 145.9, 1.55), (1.3, 146.1, 1.15), (1.6, 146.42, 0.8)]], 0.15, on=gristle, **web), cut=['Straight part of left cricothyroid'])
    n('Left posterior crico-arytenoid', flat([[(0.2, 147.1, 0.1), (0.44, 147.36, 0.12), (0.7, 147.56, 0.3)], [(0.2, 146.6, 0.08), (0.52, 147.0, 0.12), (0.74, 147.5, 0.33)], [(0.34, 146.15, 0.1), (0.7, 146.75, 0.18), (0.79, 147.46, 0.36)], [(0.72, 146.1, 0.24), (0.94, 146.7, 0.34), (0.84, 147.42, 0.42)]], [0.15, 0.18, 0.13], on=gristle, **web), cut=['Left cricopharyngeal ligament'])
    n('Left lateral crico-arytenoid', belly([(1.1, 146.72, 1.45), (1.02, 147.0, 1.1), (0.86, 147.35, 0.72), (0.76, 147.5, 0.56)], [0.13, 0.15, 0.12, 0.07], [0.06, 0.08, 0.07, 0.05], side=(0, 1, 0), gap=0.01, on=gristle))
    n('Transverse arytenoid', flat([[(-0.58, y, 0.42), (-0.3, y, 0.36), (0, y, 0.35), (0.3, y, 0.36), (0.58, y, 0.42)] for y in (147.45, 147.7, 147.95)], 0.11, on=gristle, **web), paired=False)
    n('Left vocalis', belly([(0.4, 147.42, 1.05), (0.34, 147.42, 1.5), (0.26, 147.43, 2.0), (0.17, 147.43, 2.4)], [0.05, 0.075, 0.075, 0.05], [0.07, 0.1, 0.1, 0.07], on=bands, gap=0.006, grain=0), on=bands, voxel=0.02)
    n('Left thyro-arytenoid', flat([[(0.3, y, 2.42), (0.48, y, 2.0), (0.62, y, 1.4), (0.68, y + 0.02, 0.85)] for y in (147.3, 147.6, 147.9)], 0.11, on=[*bands, 'Left vocalis'], **web), on=[*bands, 'Left vocalis'], cut=['Left lateral crico-arytenoid'])
    n('Left thyro-epiglotticus', flat([[(0.25, 147.95, 2.55), (0.4, 148.4, 2.35), (0.52, 149.0, 2.15), (0.6, 149.6, 2.05)], [(0.42, 147.95, 2.2), (0.6, 148.45, 1.95), (0.72, 149.1, 1.8), (0.76, 149.75, 1.85)], [(0.58, 147.95, 1.75), (0.72, 148.45, 1.55), (0.82, 149.15, 1.5), (0.84, 149.9, 1.7)]], 0.08, on=gristle, **web), cut=['Left thyro-arytenoid'])
    n('Left aryepiglotticus', belly([(0.52, 148.12, 0.55), (0.72, 148.75, 0.85), (0.86, 149.5, 1.3), (0.86, 150.15, 1.75), (0.76, 150.5, 1.95)], [0.06, 0.09, 0.1, 0.09, 0.05], [0.04, 0.05, 0.05, 0.05, 0.035], side=(0, 0.6, -0.8), gap=0.01, on=gristle, grain=0), cut=['Left thyro-epiglotticus'])


# ---- the eye: the ring, four straight muscles, two slanting ones, and the lifter of the lid
def eye(L, flat, belly, put):
    ball_ = ball(EYE, GLOBE); wall = Shape(lambda p: numpy.where(p[:, 2] < 7.3, -ORBIT.f(p), 9.0), (0, 156, 2.9), (6, 162.5, 7.3)); ahead = vec(0, 0, 1); axis = unit(EYE - EYE_RING)
    def on_globe(way, degrees, lift=0.0): t = numpy.radians(degrees); return EYE + (GLOBE + lift) * (numpy.sin(t) * unit(way) + numpy.cos(t) * ahead)
    def ribbon(line, wide, thick, side=None, on=(), **more):
        """a strap that lies on the eyeball: its line, half-widths there, thicknesses, and the way it is wide (default: square to the line, along the ball)"""
        line = numpy.asarray(line, float); fine, s, way = curve(line, count=22); at = stations(line); wide = spread(wide, at, s); across = numpy.cross(way, fine - EYE) if side is None else numpy.broadcast_to(vec(side), fine.shape)
        across = across / numpy.linalg.norm(across, axis=1, keepdims=True); return flat([fine + f * wide[:, None] * across for f in (-1, -0.5, 0, 0.5, 1)], spread(thick, at, s), on=[ball_, wall, *on], gap=0.004, grain=0.16, **more)
    fine = dict(voxel=0.028, gap=0.006)
    put('Left common tendinous ring', ring(EYE_RING, axis, 0.27, 0.055), tone=True, voxel=0.022, gap=0.005)
    ring_ = ['Left common tendinous ring']; made = [*ring_]
    for name, way, land in (('medial', (-1, 0, 0), 54), ('inferior', (0, -1, 0), 59), ('lateral', (1, 0, 0), 61), ('superior', (0, 1, 0), 64)):
        out = unit(vec(way) - (vec(way) @ axis) * axis); start = EYE_RING + 0.25 * out + 0.09 * axis; hang = on_globe(way, 128, 0.3)
        line = [start, start * 0.62 + hang * 0.38 + 0.07 * out, hang, on_globe(way, 98, 0.1), on_globe(way, land + 14, 0.045), on_globe(way, land, 0.03)]
        put(f'Left {name} rectus', ribbon(line, [0.13, 0.3, 0.42, 0.45, 0.46, 0.5], [0.16, 0.3, 0.3, 0.16, 0.085, 0.06], side=numpy.cross(way, ahead), tendon=(0.04, 0.17)), on=[ball_], cut=list(made), **fine); made.append(f'Left {name} rectus')
    # the superior oblique runs along the upper inner edge of the orbit, through its pulley, and back under the superior rectus to the outer side of the eye
    pulley = L.rest(PULLEY[None], 0.05, [L.bones, wall])[0]; corner = [EYE_RING + (-0.1, 0.33, 0.02), (1.72, 160.25, 4.5), (1.78, 160.38, 5.7), pulley + (0, 0, -0.45), pulley]
    back = [pulley, pulley + (0.13, -0.04, 0.03), pulley + (0.34, -0.07, -0.12), EYE + (GLOBE + 0.07) * unit((-0.45, 0.86, 0.2)), EYE + (GLOBE + 0.055) * unit((0.0, 0.97, -0.2)), EYE + (GLOBE + 0.05) * unit((0.38, 0.8, -0.45))]
    body_ = belly(corner, [0.07, 0.17, 0.18, 0.06, 0.045], [0.06, 0.13, 0.13, 0.05, 0.045], side=(0.7, 0.7, 0), gap=0.01, on=[wall], tendon=(0.03, 0.13)); cord = sweep(back, [0.045, 0.05, 0.05, 0.07, 0.14, 0.24], [0.045, 0.045, 0.045, 0.045, 0.045, 0.042], side=[(0, 0, 1), (0, 0, 1), (0, 0.3, 1), (0.3, 0, 1), (0.6, 0, 0.8), (0.75, 0, 0.6)], cap=0.4, step=0.03).toned(True)
    put('Left superior oblique', body_.join(cord, k=0.03), on=[ball_], cut=ring_, **fine)
    put('Left trochlea of superior oblique', ring(pulley + (0, 0, -0.12), (0.15, 0, 1), 0.12, 0.05).join(cone(pulley + (-0.1, 0.1, -0.12), pulley + (-0.2, 0.22, -0.1), 0.06, 0.05), k=0.05), tone=True, voxel=0.02, cut=['Left superior oblique'], gap=0.006)
    under = [(1.72, 157.95, 7.05), (2.2, 157.7, 6.85), EYE + (GLOBE + 0.27) * unit((-0.12, -0.99, 0.1)), EYE + (GLOBE + 0.2) * unit((0.55, -0.83, -0.12)), EYE + (GLOBE + 0.07) * unit((0.88, -0.36, -0.32)), EYE + (GLOBE + 0.03) * unit((0.88, 0.02, -0.5))]
    put('Left inferior oblique', ribbon(under, [0.1, 0.2, 0.26, 0.34, 0.42, 0.45], [0.12, 0.2, 0.2, 0.18, 0.1, 0.05], on=['Left inferior rectus'], tendon=(0.05, 0.05)), on=[ball_, 'Left inferior rectus'], cut=['Left lateral rectus'], **fine)
    lift = [EYE_RING + (0.0, 0.42, -0.1), (2.1, 160.5, 4.7), (2.7, 160.75, 5.9), EYE + 1.62 * unit((0.02, 0.92, 0.36)), EYE + 1.5 * unit((0.03, 0.72, 0.7)), EYE + 1.5 * unit((0.03, 0.62, 0.78))]
    put('Left levator palpebrae superioris', ribbon(lift, [0.12, 0.28, 0.4, 0.85, 1.15, 1.2], [0.12, 0.2, 0.18, 0.09, 0.08, 0.07], side=(1, 0, 0), on=['Left superior rectus', 'Tarsal plate of left upper eyelid'], tendon=(0.03, 0.2)), on=[ball_, 'Left superior rectus', 'Left superior oblique'], cut=ring_, **fine)


# ---- the jaw
def jaw(L, flat, belly, put):
    put('Inferior head of left lateral pterygoid muscle', belly([(2.45, 156.35, 2.9), (3.05, 156.45, 2.35), (3.65, 156.65, 1.8), (4.1, 156.8, 1.42)], [0.78, 0.72, 0.5, 0.26], [0.22, 0.42, 0.36, 0.16], side=(0, 1, 0), lay=False, tendon=(0, 0.12)), voxel=0.05)
    put('Superior head of left lateral pterygoid muscle', belly([(3.05, 158.05, 3.2), (3.45, 157.8, 2.5), (3.9, 157.45, 1.8), (4.03, 157.35, 1.62)], [0.4, 0.4, 0.3, 0.2], [0.18, 0.3, 0.24, 0.12], side=(0.4, 0, 1), lay=False, tendon=(0, 0.12)), on=['Inferior head of left lateral pterygoid muscle'], voxel=0.05)
    put('Left medial pterygoid muscle', belly([(2.0, 156.75, 2.35), (2.5, 155.7, 2.55), (3.15, 154.3, 2.6), (3.72, 152.75, 2.45)], [0.5, 0.75, 0.88, 0.8], [0.2, 0.36, 0.36, 0.14], side=(0.1, 0.3, 1), power=2.4, lay=False), on=['Inferior head of left lateral pterygoid muscle'], cut=['Left superior pharyngeal constrictor', 'Left tensor veli palatini', 'Left pterygomandibular raphe', 'Left stylopharyngeus', 'Left levator veli palatini'], voxel=0.055)
    # temporalis: a fan on the side of the skull that narrows to a tendon under the cheek arch, on the coronoid process
    fan = [[(4.45, 155.2, 4.75), (4.72, 157.0, 4.9), (4.95, 158.8, 4.75), (5.05, 160.6, 4.9), (5.2, 162.4, 4.75)], [(4.5, 155.4, 4.6), (4.85, 157.1, 4.6), (5.5, 160.0, 3.8), (5.9, 162.6, 3.4), (6.0, 164.7, 3.0)], [(4.52, 155.7, 4.45), (4.95, 157.3, 4.2), (6.0, 160.3, 2.4), (6.6, 163.2, 1.4), (6.5, 165.9, 0.8)],
           [(4.5, 156.0, 4.3), (5.0, 157.45, 3.7), (6.2, 160.0, 1.0), (6.9, 163.0, -0.9), (6.7, 165.9, -1.8)], [(4.45, 156.2, 4.2), (5.0, 157.6, 3.3), (6.3, 159.5, 0.4), (7.1, 161.8, -2.6), (7.0, 164.2, -4.2)], [(4.4, 156.3, 4.1), (4.95, 157.75, 3.0), (6.3, 159.1, 0.2), (7.1, 160.2, -2.8), (7.0, 161.4, -5.0)]]
    put('Left temporalis muscle', flat(fan, [[0.2, 0.4, 0.55, 0.36, 0.14]] + [[0.24, 0.5, 0.66, 0.42, 0.14]] * 4 + [[0.22, 0.42, 0.55, 0.36, 0.14]], fine=(40, 40), grain=0.4, tendon=([0.38, 0.42, 0.42, 0.4, 0.36, 0.3], 0.0), on=[VAULT]), voxel=0.07)
    cheek = ['Left parotid gland', 'Left parotid duct', 'Left lateral temporomandibular ligament', 'Left temporalis muscle']
    put('Deep part of left masseter', flat([[(6.0, 157.15, 3.9), (5.5, 156.2, 3.9), (4.85, 154.9, 3.7), (4.6, 153.6, 3.5)], [(6.1, 157.35, 2.7), (5.6, 156.2, 2.7), (4.95, 154.7, 2.9), (4.55, 153.0, 2.7)], [(6.0, 157.5, 2.2), (5.35, 156.3, 2.45), (4.8, 154.7, 2.4), (4.55, 153.0, 1.9)]], [0.2, 0.36, 0.4, 0.15], grain=0, tendon=(0.16, 0.05)), cut=cheek, voxel=0.06)
    front = [[(4.95, 155.95, 5.75), (4.8, 155.0, 5.25), (4.55, 153.4, 4.75), (4.1, 152.0, 4.5), (3.75, 151.35, 4.4)], [(5.6, 156.35, 4.95), (5.1, 155.0, 4.5), (4.8, 153.3, 4.0), (4.35, 151.95, 3.75), (3.85, 151.25, 3.7)], [(5.95, 156.75, 4.1), (5.25, 155.1, 3.6), (4.95, 153.4, 3.1), (4.55, 152.1, 2.9), (4.0, 151.4, 2.9)], [(6.05, 157.05, 3.1), (5.3, 155.4, 2.7), (5.0, 153.7, 2.2), (4.65, 152.5, 2.05), (4.1, 151.9, 2.1)]]
    put('Superficial part of left masseter', flat(front, [0.28, 0.5, 0.6, 0.5, 0.16], on=['Deep part of left masseter'], tendon=([0.24, 0.3, 0.27, 0.2], 0.05), fine=(30, 30)), on=['Deep part of left masseter'], cut=cheek, voxel=0.07)


# ---- the tongue's own anchors, and the floor of the mouth
def floor_of_mouth(L, flat, belly, put):
    fan = [[(0.3, 151.0, 7.05), (0.36, 151.9, 7.2), (0.4, 152.7, 7.25)], [(0.3, 150.95, 7.0), (0.42, 152.1, 6.6), (0.48, 153.2, 6.3)], [(0.3, 150.9, 6.95), (0.45, 152.0, 6.0), (0.52, 153.25, 5.2)], [(0.3, 150.85, 6.95), (0.45, 151.6, 5.5), (0.52, 152.8, 4.2)], [(0.3, 150.8, 6.95), (0.42, 151.15, 5.2), (0.48, 151.7, 3.75)], [(0.3, 150.75, 6.95), (0.36, 150.8, 5.2), (0.4, 150.75, 3.65)]]
    put('Left genioglossus', flat(fan, [0.22, 0.44, 0.34], grain=0.35, lay=False), midline=True)
    put('Left geniohyoid', belly([(0.28, 150.5, 6.95), (0.36, 150.42, 5.8), (0.42, 150.3, 4.7), (0.42, 150.22, 3.75)], [0.18, 0.28, 0.32, 0.28], [0.12, 0.2, 0.2, 0.1], tendon=(0.06, 0)), on=['Left genioglossus'], midline=True)
    put('Left hyoglossus', flat([[(1.05, 150.2, 3.35), (1.35, 151.1, 4.1), (1.62, 152.1, 4.9)], [(1.35, 150.25, 2.95), (1.6, 151.2, 3.5), (1.8, 152.2, 4.2)], [(1.75, 150.3, 2.3), (1.8, 151.2, 2.9), (1.85, 152.2, 3.5)], [(1.98, 150.55, 1.55), (1.9, 151.3, 2.2), (1.85, 152.1, 2.9)]], 0.17, on=['Tongue']), on=['Tongue'], cut=['Left stylopharyngeus', 'Left middle pharyngeal constrictor', 'Left geniohyoid', 'Left submandibular gland', 'Left sublingual gland'], voxel=0.05)
    above = ['Left geniohyoid', 'Left hyoglossus', 'Left genioglossus']
    put('Left mylohyoid', flat([[(2.05, 151.5, 3.72), (1.8, 151.05, 3.75), (1.42, 150.65, 3.75), (0.95, 150.25, 3.72)], [(2.0, 151.3, 4.7), (1.6, 150.8, 4.65), (1.0, 150.35, 4.6), (0.02, 150.0, 4.55)], [(1.75, 150.95, 5.7), (1.3, 150.55, 5.65), (0.7, 150.25, 5.6), (0.02, 150.08, 5.55)], [(1.25, 150.7, 6.55), (0.9, 150.45, 6.45), (0.45, 150.25, 6.4), (0.02, 150.15, 6.35)], [(0.45, 150.5, 7.0), (0.3, 150.35, 6.95), (0.15, 150.25, 6.95), (0.02, 150.2, 6.95)]], 0.16, on=['Left sublingual gland', 'Left hyoglossus', 'Left geniohyoid'], tendon=(0, 0.05)), on=above, cut=['Left submandibular gland', 'Left submandibular duct', 'Left sublingual gland'], midline=True, voxel=0.05)
    gland = ['Left submandibular gland', 'Left mylohyoid', 'Left hyoglossus']
    put('Anterior belly of left digastric', belly([(0.55, 149.85, 7.1), (0.72, 149.8, 6.2), (1.0, 149.88, 5.1), (1.38, 150.15, 4.05)], [0.3, 0.46, 0.42, 0.14], [0.13, 0.24, 0.23, 0.1], side=(1, 0.25, 0), on=['Left mylohyoid'], tendon=(0.06, 0.08)), on=['Left mylohyoid'], cut=gland)
    put('Intermediate tendon of left digastric', belly([(1.38, 150.15, 4.02), DIGASTRIC_SLING, (1.78, 150.8, 2.95)], 0.1), tone=True, on=['Left hyoglossus'], cut=['Anterior belly of left digastric'], voxel=0.04)
    put('Left stylohyoid', belly([STYLOID_TIP + (0.18, 0.95, -0.1), (3.35, 153.9, 0.95), (2.5, 152.2, 2.0), (1.95, 150.9, 2.75), (1.55, 150.15, 3.15)], [0.1, 0.18, 0.19, 0.13, 0.09], [0.09, 0.14, 0.14, 0.09, 0.05], tendon=(0.05, 0.1)), on=['Left hyoglossus', 'Left stylopharyngeus', 'Left middle pharyngeal constrictor', 'Intermediate tendon of left digastric'], cut=['Left medial pterygoid muscle', 'Left submandibular gland'], voxel=0.05)
    put('Posterior belly of left digastric', belly([(4.85, 156.55, -2.3), (4.55, 155.1, -0.85), (3.75, 153.2, 0.75), (2.75, 151.7, 2.05), (1.8, 150.83, 2.92)], [0.3, 0.42, 0.42, 0.32, 0.12], [0.2, 0.27, 0.27, 0.22, 0.1], side=(0.7, 0, 0.7), on=['Left stylohyoid'], tendon=(0.03, 0.08)), on=['Left stylohyoid', 'Left hyoglossus', 'Left stylopharyngeus'], cut=['Intermediate tendon of left digastric', 'Left submandibular gland', 'Left medial pterygoid muscle', 'Left parotid gland'])


# ---- the nape, from the short muscles under the skull to the broad ones over them
def nape(L, flat, belly, put):
    n = lambda name, shape, **more: put(name, shape, 'neck', **more)
    put('Left rectus capitis posterior minor', flat([[(0.08, 153.95, -4.72), (0.1, 155.0, -5.25), (0.12, 156.75, -6.6)], [(0.18, 153.95, -4.7), (0.6, 155.0, -5.2), (0.95, 156.7, -6.5)], [(0.3, 153.95, -4.65), (1.05, 155.0, -5.05), (1.75, 156.6, -6.1)]], [0.18, 0.36, 0.2]), voxel=0.05)
    put('Left rectus capitis posterior major', belly([(0.36, 151.7, -4.95), (1.0, 153.0, -5.15), (1.8, 154.8, -5.5), (2.75, 156.9, -6.1)], [0.16, 0.38, 0.56, 0.75], [0.14, 0.25, 0.28, 0.12], on=['Left rectus capitis posterior minor']), on=['Left rectus capitis posterior minor'])
    put('Left obliquus capitis inferior', belly([(0.45, 151.35, -4.9), (1.5, 152.05, -4.3), (2.8, 153.0, -3.05), (3.85, 153.65, -1.95)], [0.18, 0.42, 0.42, 0.18], [0.16, 0.32, 0.32, 0.14], side=(0, 1, 0)), on=['Left rectus capitis posterior major'])
    put('Left obliquus capitis superior', belly([(3.95, 154.05, -1.8), (3.8, 155.0, -3.3), (3.55, 156.3, -4.9), (3.4, 157.3, -5.95)], [0.2, 0.36, 0.5, 0.62], [0.15, 0.25, 0.24, 0.12]), cut=['Left obliquus capitis inferior', 'Left rectus capitis posterior major'])
    beside = ['Left iliocostalis cervicis', 'Left levator scapulae', 'Left longissimus thoracis']      # from the trunk, there first; the broad muscles over the nape are left to cover what is under them
    short = ['Left rectus capitis posterior minor', 'Left rectus capitis posterior major', 'Left obliquus capitis inferior', 'Left obliquus capitis superior']

    knots = lambda levels, wide: join(*[belly([a, (a + b) / 2 + vec(0.03, 0, -0.1), b], [wide * 0.7, wide, wide * 0.7], [wide * 0.6, wide * 0.8, wide * 0.6], gap=0.02, grain=0) for a, b in ((SPINE[k] + (0, 0.05, 0.05), SPINE[k + 1] + (0, 0.05, 0.05)) for k in levels)])
    n('Left interspinales colli muscles', knots(range(2, 7), 0.15), voxel=0.045); n('Left interspinales thoracis muscles', knots(range(8, 10), 0.16), voxel=0.045)
    inside = ['Left interspinales colli muscles', 'Left interspinales thoracis muscles']
    root = lambda k, share: SPINE[k] * share + vec(0.34, SPINE[k][1] + 0.35, -3.3 if k < 5 else -3.9) * (1 - share)       # on the side of a spine, near its base
    slips = [belly([joint(low), joint(low) * 0.5 + root(low - up, 0.4) * 0.5 + (0.15, 0, -0.35), root(low - up, 0.4)], [0.18, 0.31, 0.15], [0.14, 0.22, 0.11], side=(0.8, 0, 0.6), gap=0.02) for low in (4, 5, 6, 7) for up in ((2, 3) if low > 4 else (2,))]
    n('Left multifidus colli', join(*slips, k=0.1), cut=inside + short, voxel=0.055)
    under = ['Left multifidus colli', *inside, *short]
    slips = [belly([WING[low] + (-0.1, 0.35, -0.25), WING[low] * 0.55 + SPINE[high] * 0.45 + (0.05, 0.1, -0.35 if low < 5 else -0.1), SPINE[high] * 0.85 + WING[low] * 0.15 + (0.1, 0.1, -0.15), SPINE[high] + (0.08, 0.1, 0.12)], [0.17, 0.38, 0.34, 0.15], [0.14, 0.26, 0.24, 0.12], on=under[:3], tendon=(0.1, 0.08)) for low, high in ((1, 2), (2, 2), (3, 3), (4, 4), (5, 5), (6, 6))]
    n('Left semispinalis cervicis', join(*slips, k=0.18), on=under); under.append('Left semispinalis cervicis')
    n('Left spinalis cervicis', belly([(0.32, 140.9, -8.75), (0.42, 143.4, -8.1), (0.5, 145.6, -6.95), (0.5, 147.8, -6.0), (0.5, 149.7, -5.5), (0.42, 151.3, -5.2)], [0.1, 0.18, 0.21, 0.2, 0.17, 0.09], [0.08, 0.13, 0.15, 0.14, 0.12, 0.07], on=under, tendon=(0.1, 0.08)), on=under, cut=['Nuchal ligament']); under.append('Left spinalis cervicis')

    gather = vec(2.35, 150.0, -5.0)
    n('Left spinalis capitis', join(belly([(3.15, 144.9, -4.2), (2.7, 147.3, -4.4), (2.25, 150.0, -5.2), (1.9, 153.5, -6.1), (1.75, 156.3, -7.0), (1.7, 157.9, -7.85)], [0.16, 0.36, 0.5, 0.58, 0.58, 0.45], [0.12, 0.2, 0.23, 0.22, 0.18, 0.08], on=under), belly([joint(7) + (0.2, 0, -0.1), gather, gather + (-0.2, 1.8, -0.5)], [0.12, 0.24, 0.24], [0.1, 0.17, 0.17], on=under), k=0.2), on=under, voxel=0.065); under.append('Left spinalis capitis')
    broad = [[(2.2, 147.6, -4.9), (1.1, 149.9, -6.2), (0.5, 152.6, -7.2), (0.35, 155.5, -8.0), (0.4, 158.7, -9.0)], [(2.6, 146.5, -4.7), (1.75, 149.2, -5.9), (1.2, 152.3, -7.0), (1.05, 155.5, -7.9), (1.1, 158.8, -8.9)], [(2.95, 145.6, -4.5), (2.4, 148.7, -5.5), (2.05, 152.1, -6.6), (1.95, 155.5, -7.5), (2.1, 158.6, -8.5)], [(3.4, 144.6, -4.4), (3.1, 148.0, -4.7), (2.8, 152.0, -5.6), (2.8, 155.4, -6.7), (3.0, 158.2, -7.8)]]
    n('Left semispinalis capitis', flat(broad, [[0.16, 0.42, 0.6, 0.55, 0.2]] * 3 + [[0.2, 0.5, 0.6, 0.5, 0.18]], on=under, grain=0.34, tendon=(0.05, [0.12, 0.09, 0.09, 0.12])), on=under, cut=['Nuchal ligament'], voxel=0.075); under.append('Left semispinalis capitis')
    # the longissimus, beside them: tendons from the side processes, one above the other
    slim = [belly([WING[k] + (0.25, 0.2, -0.35), WING[k] * 0.7 + vec(4.0, 145.2, -4.2) * 0.3 + (0.2, 0.3, -0.35), (3.95, 143.2 + 0.2 * (6 - k), -5.4), (3.75, 145.4, -4.1), (3.7, 146.9, -3.6)], [0.26, 0.44, 0.48, 0.4, 0.14], [0.14, 0.23, 0.26, 0.24, 0.1], on=under) for k in (1, 2, 3, 4, 5, 6)] + [belly([(4.0, 142.0, -5.9), (3.9, 143.5, -5.2), (3.7, 145.6, -4.0), BACK[k] * 0.6 + vec(3.7, 146.5, -3.6) * 0.4 + (0.2, 0, -0.25), BACK[k] + (0.12, 0, -0.12)], [0.12, 0.42, 0.38, 0.26, 0.14], [0.1, 0.26, 0.25, 0.19, 0.11], on=under) for k in (2, 3, 4, 5, 6)]
    n('Left longissimus cervicis', join(*slim, k=0.18), on=under, cut=beside); under.append('Left longissimus cervicis')
    n('Left longissimus capitis', join(*[belly([WING[k] + (0.1, 0.45, -0.4), (3.45, 144.7, -5.2), (3.4, 147.2, -4.6)], [0.1, 0.22, 0.26], [0.09, 0.17, 0.2], on=under) for k in (1, 2, 3)], belly([(3.45, 144.6, -5.2), (3.4, 147.4, -4.6), (3.6, 150.2, -4.0), (4.2, 153.3, -3.4), (5.1, 156.2, -3.0), (5.35, 157.0, -2.9)], [0.32, 0.42, 0.48, 0.48, 0.38, 0.28], [0.2, 0.25, 0.27, 0.25, 0.17, 0.09], on=under, tendon=(0, 0.1)), k=0.18), on=under, cut=['Posterior belly of left digastric', *beside]); under.append('Left longissimus capitis')

    beside += ['Left scalenus medius', 'Left scalenus posterior']; column = ['Left longissimus thoracis', 'Left semispinalis thoracis', 'Left spinalis thoracis', 'Left multifidus thoracis', 'Left iliocostalis cervicis']
    n('Left splenius cervicis', flat([[(0.06, 137.6, -10.05), (2.1, 141.2, -8.9), (3.8, 146.2, -5.6), (3.9, 150.5, -3.0), (4.0, 153.5, -2.0)], [(0.06, 135.2, -10.15), (2.2, 139.0, -9.6), (4.0, 143.8, -6.9), (3.9, 148.8, -3.7), (3.1, 152.0, -2.0)], [(0.06, 132.2, -10.10), (2.0, 136.4, -10.0), (4.0, 141.6, -7.9), (4.1, 147.0, -4.2), (2.75, 150.6, -2.2)], [(0.06, 129.6, -10.00), (1.7, 133.6, -10.3), (3.9, 139.4, -8.8), (4.2, 145.4, -4.8), (2.75, 150.0, -2.2)]], [0.14, 0.34, 0.42, 0.34, 0.16], on=under + column, fine=(44, 26), tendon=([0.05, 0.06, 0.06, 0.06], 0.06)), on=under, cut=beside[3:], midline=True, voxel=0.07); under.append('Left splenius cervicis')
    n('Left splenius capitis', flat([[(0.06, 151.0, -8.0), (1.6, 153.4, -8.0), (3.4, 156.0, -7.3), (4.3, 158.6, -7.0)], [(0.06, 148.2, -8.0), (2.2, 151.2, -7.5), (4.3, 154.8, -5.9), (5.1, 158.2, -5.3)], [(0.06, 145.0, -8.5), (2.5, 148.7, -7.3), (4.6, 153.3, -4.9), (5.55, 157.6, -3.6)], [(0.06, 141.5, -8.95), (2.6, 145.9, -7.4), (4.6, 151.4, -4.1), (5.7, 157.0, -2.5)], [(0.06, 137.6, -10.0), (2.5, 142.8, -8.4), (4.4, 149.6, -3.9), (5.65, 156.5, -1.9)]], [0.14, 0.4, 0.4, 0.14], on=under, fine=(40, 26), tendon=([0.09, 0.14, 0.11, 0.08, 0.06], [0.08, 0.1, 0.12, 0.13, 0.13]), grain=0.32), on=under, cut=beside + ['Posterior belly of left digastric'], midline=True, voxel=0.08); under.append('Left splenius capitis')
    n('Left rhomboid minor', flat([[(0.06, 146.0, -8.35), (2.0, 143.7, -9.1), (4.4, 140.9, -9.6), (6.45, 138.3, -9.75)], [(0.06, 144.8, -8.55), (2.0, 142.95, -9.5), (4.3, 140.4, -9.95), (6.3, 137.8, -10.1)], [(0.06, 143.5, -8.75), (2.0, 142.2, -9.7), (4.2, 139.9, -10.2), (6.15, 137.3, -10.3)]], [0.14, 0.3, 0.32, 0.18], on=under + ['Left serratus posterior superior', 'Left levator scapulae'], gap=0.06, fine=(30, 20), tendon=([0.28, 0.2, 0.14], 0.03)), on=under, cut=['Left rhomboid major'], midline=True, voxel=0.07)


# ---- the long muscles of the front and side of the neck
def straps(L, flat, belly, put):
    n = lambda name, shape, **more: put(name, shape, 'neck', **more); box_ = ['Thyroid cartilage', 'Cricoid cartilage', 'Left thyrohyoid membrane', 'Median thyrohyoid ligament']; throat_ = [*box_, 'Left inferior pharyngeal constrictor', 'Straight part of left cricothyroid', 'Oblique part of left cricothyroid', 'Trachea', 'Thyroid gland']
    n('Left thyrohyoid', flat([[(0.95, 147.3, 2.6), (0.9, 148.2, 2.95), (0.85, 149.0, 3.2), (0.85, 149.6, 3.4)], [(1.3, 147.0, 2.15), (1.4, 148.1, 2.35), (1.35, 149.0, 2.7), (1.3, 149.7, 3.0)], [(1.65, 147.4, 1.7), (1.85, 148.4, 1.75), (1.85, 149.2, 2.05), (1.75, 149.85, 2.35)]], [0.12, 0.2, 0.2, 0.12], on=box_), on=throat_, voxel=0.05)
    n('Left sternothyroid', flat([[(0.45, 138.3, 3.1), (0.5, 141.0, 2.75), (0.7, 143.8, 2.6), (1.0, 146.3, 2.5), (1.15, 147.35, 2.3)], [(1.05, 138.25, 3.2), (1.2, 141.0, 2.65), (1.5, 143.8, 2.4), (1.65, 146.3, 2.1), (1.55, 147.5, 1.95)], [(1.7, 138.4, 3.2), (1.9, 141.0, 2.5), (2.2, 143.8, 2.1), (2.1, 146.3, 1.7), (1.8, 147.8, 1.6)]], [0.14, 0.24, 0.26, 0.24, 0.12], on=throat_, tendon=(0.05, 0.04)), on=throat_, cut=['Left thyrohyoid'], voxel=0.06)
    below = ['Left sternothyroid', 'Left thyrohyoid', *throat_]
    n('Left sternohyoid', flat([[(1.2, 139.1, 3.35), (0.75, 141.8, 3.4), (0.45, 145.0, 3.3), (0.35, 148.0, 3.5), (0.3, 149.65, 3.75)], [(1.8, 139.05, 3.2), (1.4, 141.8, 3.3), (1.05, 145.0, 3.15), (0.85, 148.0, 3.3), (0.75, 149.65, 3.65)], [(2.5, 139.2, 2.9), (2.05, 141.8, 3.05), (1.65, 145.0, 2.95), (1.35, 148.0, 3.05), (1.15, 149.7, 3.4)]], [0.14, 0.26, 0.28, 0.24, 0.14], on=below, gap=0.05, fine=(36, 20), tendon=(0.04, 0.04)), on=below, voxel=0.06, midline=True); below.append('Left sternohyoid')
    upper = belly([(1.45, 149.75, 3.2), (1.85, 147.8, 3.15), (2.6, 145.5, 3.05), OMOHYOID_SLING], [0.24, 0.32, 0.3, 0.16], [0.08, 0.13, 0.13, 0.09], side=(1, 0, -0.45), on=below); lower = belly([OMOHYOID_SLING, (5.6, 142.75, 1.3), (7.6, 142.05, -1.5), (9.3, 141.0, -3.6), (10.5, 139.95, -4.85)], [0.16, 0.3, 0.36, 0.34, 0.26], [0.09, 0.14, 0.17, 0.16, 0.1], side=(0, 1, 0), on=below + ['Left scalenus anterior', 'Left scalenus medius', 'Left scalenus posterior'])
    n('Left omohyoid', upper.join(lower, k=0.12), on=below, cut=['Left scalenus anterior', 'Left scalenus medius', 'Left scalenus posterior', 'Left levator scapulae', 'Left serratus anterior', 'Left subscapularis', 'Left supraspinatus'], tone=lambda p: (p[:, 0] > 3.2) & (p[:, 0] < 4.7), voxel=0.06); below.append('Left omohyoid')
    # sternocleidomastoid: the breastbone's head in front, the collarbone's behind it, one belly from the middle of the neck up
    behind_it = ['Left scalenus anterior', 'Left scalenus medius', 'Left splenius capitis', 'Left longissimus capitis', 'Left splenius cervicis', 'Posterior belly of left digastric']
    front = belly([(1.0, 138.5, 5.75), (1.6, 140.4, 5.25), (2.75, 143.8, 4.0), (4.0, 147.4, 2.45), (5.0, 150.6, 1.0)], [0.4, 0.5, 0.62, 0.7, 0.4], [0.14, 0.24, 0.36, 0.36, 0.2], side=[(1, 0.2, -0.3), (1, 0.2, -0.3), (0.6, 0, -0.75), (0.45, 0, -0.9), (0.2, 0, -1)], power=2.3, on=below, tendon=(0.17, 0))
    top = lambda a, b: (L.onto(a, 0.32, below + behind_it), L.onto(b, 0.13, below + behind_it))
    behind = flat([[(2.4, 140.95, 4.45), (2.75, 143.8, 4.35), (3.8, 147.6, 3.0), (5.2, 152.2, 1.1), *top((6.5, 155.6, -0.45), (6.9, 157.5, -1.35))], [(3.2, 141.2, 4.2), (3.6, 143.8, 3.4), (4.6, 147.4, 1.9), (5.6, 152.0, 0.1), *top((6.7, 155.6, -1.5), (7.0, 157.8, -2.4))], [(4.1, 141.35, 3.8), (4.4, 143.7, 2.7), (5.0, 147.2, 0.9), (5.65, 151.7, -0.9), *top((6.7, 155.5, -2.6), (6.9, 158.2, -3.9))], [(4.9, 141.35, 3.35), (5.0, 143.6, 2.2), (5.2, 147.0, 0.2), (5.6, 151.5, -1.7), *top((6.4, 155.4, -3.5), (6.3, 158.4, -5.4))]], [[0.16, 0.36, 0.6, 0.62, 0.45, 0.18], [0.16, 0.42, 0.85, 0.95, 0.65, 0.2], [0.16, 0.42, 0.75, 0.85, 0.5, 0.18], [0.16, 0.3, 0.45, 0.5, 0.32, 0.16]], on=below + behind_it, fine=(30, 24), grain=0.34, tendon=(0.07, [0.05, 0.06, 0.07, 0.08]))
    n('Left sternocleidomastoid', front.join(behind, k=0.35), on=below, cut=['Left scalenus anterior', 'Left scalenus medius', 'Left scalenus posterior', 'Left splenius capitis', 'Left splenius cervicis', 'Left longissimus capitis', 'Left longissimus cervicis', 'Posterior belly of left digastric', 'Left levator scapulae', 'Superficial part of left masseter', 'Left parotid gland'], voxel=0.08)


# ---- the face: thin muscles that end in the skin, most of them at the corner of the mouth
def face(L, flat, belly, put):
    f = lambda name, rows, thick, on=(), cut=(), gap=0.03, **more: put(name, flat(rows, thick, on=on, gap=gap, **{k: more.pop(k) for k in ('tendon', 'fine', 'grain', 'snug', 'share') if k in more}), on=on, cut=cut, voxel=more.pop('voxel', 0.052), **more)
    gums = ['Gingiva of upper jaw', 'Gingiva of lower jaw']; M = MODIOLUS
    def strap(line, wide, side): line, side = numpy.asarray(line, float), numpy.asarray(side, float); return [line + e * numpy.asarray(wide)[:, None] * side / numpy.linalg.norm(side) for e in (-1, -0.35, 0.35, 1)]
    f('Left buccinator', [[(3.15, 154.7, 4.6), (3.15, 154.7, 5.3), (2.95, 154.4, 6.3), (2.6, 153.8, 7.3)], [(3.0, 154.2, 4.1), (3.2, 153.9, 5.2), (3.05, 153.6, 6.3), (2.7, 153.35, 7.3)], [(3.3, 153.2, 4.1), (3.3, 153.0, 5.1), (3.05, 152.8, 6.2), (2.65, 152.8, 7.3)], [(3.35, 152.3, 4.5), (3.15, 152.0, 5.3), (2.8, 151.9, 6.3), (2.5, 152.35, 7.3)]], [0.12, 0.17, 0.2, 0.2], on=gums, cut=['Left pterygomandibular raphe', 'Left parotid duct'])
    f('Left mentalis muscle', [[(0.12, 151.35, 8.45), (0.14, 150.7, 8.55), (0.12, 149.95, 8.5)], [(0.45, 151.35, 8.4), (0.5, 150.7, 8.5), (0.55, 149.9, 8.4)], [(0.75, 151.3, 8.25), (0.88, 150.65, 8.3), (1.0, 149.9, 8.2)]], [0.14, 0.26, 0.14], on=gums, midline=True)
    # the ring round the mouth: rows from the middle of the upper lip round the corner to the middle of the lower
    lips = [[(0.02, 153.0, 9.6), (0.9, 153.05, 9.4), (1.75, 153.0, 8.8), (2.25, 152.78, 8.25), (1.75, 152.52, 8.55), (0.9, 152.45, 9.05), (0.02, 152.42, 9.25)], [(0.02, 154.05, 9.5), (1.05, 154.05, 9.2), (2.1, 153.65, 8.5), (2.65, 152.8, 7.9), (2.0, 152.0, 8.1), (1.0, 151.7, 8.8), (0.02, 151.65, 9.05)], [(0.02, 154.95, 9.3), (1.2, 154.95, 9.0), (2.45, 154.3, 8.2), (3.0, 152.9, 7.6), (2.25, 151.45, 7.6), (1.1, 151.1, 8.35), (0.02, 151.1, 8.65)]]
    f('Left orbicularis oris muscle', lips, [[0.34, 0.34, 0.32, 0.26, 0.3, 0.32, 0.32], [0.26, 0.26, 0.24, 0.22, 0.24, 0.26, 0.26], [0.14] * 7], on=[*gums, 'Left buccinator'], cut=['Left mentalis muscle'], fine=(44, 26), midline=True)
    ring_ = ['Left orbicularis oris muscle']
    f('Left depressor septi nasi', [[(0.12, 155.0, 9.1), (0.1, 155.35, 9.3), (0.09, 155.75, 9.5)], [(0.6, 155.0, 9.0), (0.42, 155.35, 9.2), (0.25, 155.75, 9.4)], [(1.2, 155.05, 8.75), (0.9, 155.4, 8.9), (0.6, 155.75, 9.1)]], 0.15, on=gums, cut=ring_, voxel=0.04, midline=True)
    f('Left depressor labii inferioris', [[(1.15, 149.95, 8.1), (0.98, 150.7, 8.5), (0.75, 151.4, 8.9)], [(1.75, 150.1, 7.75), (1.4, 150.85, 8.15), (1.2, 151.5, 8.6)], [(2.4, 150.35, 6.85), (2.2, 151.1, 7.35), (2.0, 151.85, 7.95)]], [0.13, 0.18, 0.12], on=[*gums, 'Left mentalis muscle'], cut=ring_, tendon=(0.12, 0), gap=0.045)
    f('Left levator anguli oris', [[(1.8, 156.15, 8.0), (2.1, 155.2, 8.25), (2.55, 153.9, 7.95)], [(2.3, 156.2, 7.7), (2.5, 155.2, 7.95), (2.8, 153.9, 7.65)], [(2.85, 156.05, 7.35), (2.95, 155.1, 7.55), (3.0, 153.95, 7.35)]], [0.14, 0.2, 0.14], on=gums + ['Left buccinator'], cut=ring_, snug=True, share=0.4)
    lip = ['Left orbicularis oris muscle', 'Left buccinator', 'Left levator anguli oris', 'Left depressor labii inferioris']
    f('Left nasalis muscle', [[(1.35, 156.2, 8.35), (1.05, 157.0, 9.0), (0.75, 157.45, 9.85), (0.1, 157.75, 10.25)], [(1.4, 156.5, 8.3), (1.2, 157.5, 8.75), (0.75, 158.1, 9.35), (0.1, 158.45, 9.75)], [(1.45, 156.8, 8.25), (1.2, 157.95, 8.55), (0.75, 158.85, 8.95), (0.1, 159.25, 9.25)]], 0.13, tendon=(0.1, [0.3, 0.26, 0.24]), snug=L.bones, voxel=0.045, midline=True)
    f('Left levator nasolabialis', [[(1.1, 159.0, 8.4), (1.3, 157.8, 8.6), (1.5, 156.6, 8.75), (1.6, 155.35, 8.95)], [(1.3, 158.95, 8.25), (1.52, 157.8, 8.4), (1.74, 156.6, 8.55), (1.85, 155.3, 8.8)], [(1.5, 158.85, 8.05), (1.75, 157.75, 8.2), (1.98, 156.6, 8.35), (2.1, 155.3, 8.65)]], [0.09, 0.13, 0.13, 0.1], on=['Left nasalis muscle'], cut=lip, snug=True, share=0.7, fine=(30, 14), voxel=0.045)
    f('Left levator labii superioris', [[(1.9, 157.3, 8.0), (2.0, 156.6, 8.25), (2.0, 155.85, 8.5), (1.85, 155.0, 8.8)], [(2.4, 157.15, 7.9), (2.3, 156.5, 8.2), (2.2, 155.75, 8.4), (2.0, 154.95, 8.7)], [(3.75, 157.25, 7.35), (3.05, 156.65, 7.85), (2.6, 155.85, 8.15), (2.25, 154.9, 8.5)]], [0.13, 0.18, 0.18, 0.12], on=lip[2:3], cut=['Left levator nasolabialis', *lip], snug=True, share=0.45)
    top = ['Left levator labii superioris', 'Left levator nasolabialis', *lip]
    f('Left zygomaticus minor muscle', strap([(4.35, 157.2, 6.95), (3.7, 156.45, 7.45), (2.95, 155.8, 8.1), (2.2, 154.85, 8.65)], [0.24, 0.3, 0.3, 0.24], (-0.61, 0.82, 0.36)), [0.1, 0.18, 0.18, 0.12], on=top[:1] + lip[2:3], cut=top, snug=True, share=0.3, tendon=(0.12, 0.05), fine=(24, 14), voxel=0.045)
    f('Left zygomaticus major muscle', strap([(5.45, 157.45, 6.1), (5.0, 156.2, 6.6), (4.15, 154.8, 7.15), (3.2, 153.5, 7.6)], [0.42, 0.5, 0.5, 0.36], (-0.63, 0.58, 0.55)), [0.12, 0.24, 0.24, 0.14], on=lip[1:3] + ['Left zygomaticus minor muscle'], cut=top + ['Left zygomaticus minor muscle'], snug=True, share=0.25, tendon=(0.1, 0.05), fine=(24, 16), voxel=0.05)
    f('Left depressor anguli oris', [[(1.55, 149.95, 7.95), (2.05, 151.1, 7.95), (2.75, 153.0, 7.8)], [(2.35, 150.2, 7.1), (2.7, 151.4, 7.4), (2.95, 153.1, 7.6)], [(3.1, 150.75, 5.95), (3.2, 151.8, 6.65), (3.15, 153.1, 7.3)]], [0.13, 0.19, 0.13], on=['Left depressor labii inferioris', 'Left buccinator', *gums], cut=['Left orbicularis oris muscle'], tendon=(0.14, 0))
    f('Left risorius muscle', [[(5.15, 154.1, 5.05), (4.3, 153.7, 6.3), (3.1, 153.15, 7.45)], [(5.1, 153.2, 4.95), (4.25, 153.2, 6.25), (3.12, 152.95, 7.4)], [(4.7, 152.3, 4.95), (4.05, 152.65, 6.2), (3.1, 152.75, 7.35)]], [0.1, 0.13, 0.13], on=['Superficial part of left masseter', 'Left buccinator', 'Left depressor anguli oris', 'Left parotid duct'], cut=[*lip, 'Left zygomaticus major muscle'], tendon=(0.12, 0), voxel=0.045)

    # round the eye: rings that start and end at the inner corner. The outer one lies on the rim of the orbit, the inner one in the lids
    turn = numpy.radians(numpy.linspace(172, -172, 15))
    def loop(width, inward, tall, sink, height, forward): return [(EYE[0] + 0.05 + (width if numpy.cos(a) > 0 else inward) * numpy.cos(a), EYE[1] + (tall if numpy.sin(a) > 0 else sink) * numpy.sin(a) + height, float(forward(a))) for a in turn]
    rim = lambda up, down, out, inn: (lambda a: (out if numpy.cos(a) > 0 else inn) * numpy.cos(a) ** 2 + (up if numpy.sin(a) > 0 else down) * numpy.sin(a) ** 2)
    f('Orbital part of left orbicularis oculi', [loop(1.72, 1.5, 1.35, 1.2, 0, rim(7.95, 7.6, 6.75, 7.75)), loop(2.05, 1.75, 1.95, 1.75, 0, rim(8.3, 7.6, 6.4, 8.05)), loop(2.35, 2.05, 2.5, 2.3, 0, rim(8.6, 7.7, 6.2, 8.4))], [[0.1] * 5, [0.15] * 5, [0.1] * 5], on=['Left levator labii superioris', 'Left zygomaticus minor muscle', 'Left levator nasolabialis'], cut=['Left zygomaticus major muscle', 'Left nasalis muscle', 'Tarsal plate of left upper eyelid', 'Tarsal plate of left lower eyelid'], fine=(70, 20), grain=0.2, voxel=0.045)
    lids = ball(EYE + (0, 0, 0.1), 1.375); share = lambda r: (lambda a: float(EYE[2] + 0.1 + numpy.sqrt(max(1.42 ** 2 - (r * numpy.cos(a)) ** 2 - (0.9 * numpy.sin(a)) ** 2, 0.1))))
    f('Palpebral part of left orbicularis oculi', [loop(1.2, 1.2, 0.42, 0.44, 0, share(1.15)), loop(1.42, 1.32, 0.85, 0.8, 0, lambda a: float(share(1.2)(a) - 0.1)), loop(1.68, 1.46, 1.3, 1.15, 0, rim(7.75, 7.5, 6.8, 7.65))], 0.085, on=[lids, 'Tarsal plate of left upper eyelid', 'Tarsal plate of left lower eyelid', 'Left levator palpebrae superioris'], cut=['Orbital part of left orbicularis oculi'], fine=(70, 18), gap=0.008, grain=0, voxel=0.033)
    f('Left corrugator supercilii', strap([(0.75, 160.75, 8.7), (1.35, 161.05, 8.85), (2.1, 161.5, 8.75), (2.95, 161.8, 8.4)], [0.12, 0.27, 0.26, 0.1], (-0.35, 0.93, 0)), [0.12, 0.19, 0.17, 0.09], cut=['Orbital part of left orbicularis oculi'], snug=L.bones, fine=(26, 14), voxel=0.045)
    f('Left procerus muscle', [[(0.05, 159.3, 9.3), (0.06, 160.4, 8.95), (0.05, 161.6, 9.05), (0.05, 162.7, 9.0)], [(0.32, 159.35, 9.25), (0.5, 160.4, 8.85), (0.9, 161.6, 9.05), (1.5, 162.65, 8.95)]], [0.09, 0.15, 0.13, 0.08], on=['Left corrugator supercilii'], cut=['Orbital part of left orbicularis oculi', 'Left nasalis muscle'], snug=L.bones, fine=(26, 14), midline=True, tendon=(0.15, 0), voxel=0.045)


# ---- the scalp: two bellies with a broad tendon between them, moulded on the vault, and the thin fan above the ear
def scalp(L, flat, belly, put):
    brow = ['Left corrugator supercilii', 'Left procerus muscle', 'Orbital part of left orbicularis oculi']
    put('Left frontalis muscle', flat([[(0.05, 161.9, 9), (0.05, 163.6, 9), (0.05, 164.8, 8.6), (0.05, 165.5, 8.3)], [(1.3, 160.9, 8.9), (1.3, 163.6, 8.8), (1.35, 165.2, 8.2), (1.4, 166.7, 7.4)], [(2.8, 161.0, 8.5), (2.9, 163.4, 8), (2.95, 165.2, 7.2), (2.9, 167.1, 6)], [(4.2, 161.1, 7.2), (4.4, 163.2, 6.7), (4.5, 164.9, 6), (4.3, 166.6, 5)], [(5.3, 160.9, 5.7), (5.8, 162.4, 4.5), (6.05, 164.0, 3.8), (5.85, 165.4, 3.3)]], [0.1, 0.18, 0.18, 0.1], snug=L.bones, gap=numpy.interp(numpy.linspace(0, 1, 34), [0, 0.22, 0.45], [0.25, 0.25, 0.08]), fine=(34, 34), grain=0.32, tendon=(0, 0.03)), on=brow, voxel=0.055, midline=True)
    put('Left occipitalis muscle', flat([[(1.6, 160.9, -9.4), (1.55, 161.7, -9.6), (1.5, 162.5, -9.7)], [(3.3, 160.4, -8.3), (3.3, 161.6, -8.5), (3.3, 162.8, -8.6)], [(4.8, 159.5, -6.8), (4.9, 160.9, -7), (4.9, 162.4, -7)], [(6.0, 158.9, -5.0), (6.2, 160.2, -5.2), (6.3, 161.6, -5.4)]], [0.1, 0.18, 0.1], snug=VAULT, on=['Left sternocleidomastoid', 'Left splenius capitis'], tendon=(0.12, 0.05)), on=['Left sternocleidomastoid', 'Left splenius capitis'], voxel=0.055)
    ends = ['Left frontalis muscle', 'Left occipitalis muscle']
    put('Left epicranial aponeurosis', flat([[(0.05, 165.0, 8.4), (0.05, 168.6, 5.4), (0.05, 170.7, 0), (0.05, 169.0, -6.8), (0.05, 165.2, -10), (0.05, 161.6, -10.3)], [(1.4, 166.5, 7.5), (1.7, 168.8, 4.6), (1.9, 170.4, 0), (1.9, 168.6, -6.4), (1.7, 165.4, -9.5), (1.5, 162.4, -9.8)], [(3.0, 167.0, 6), (3.6, 168.4, 3.8), (4.2, 169.0, 0), (4.1, 167.4, -5.6), (3.6, 165.0, -8.6), (3.3, 162.7, -8.8)], [(4.6, 166.2, 4.7), (4.7, 167.4, 3.0), (5.1, 168.0, 0), (5.0, 166.9, -4.6), (4.9, 165.0, -7.0), (4.9, 162.5, -7.4)], [(5.75, 165.9, 3.2), (5.55, 166.8, 2.2), (5.95, 167.2, 0), (5.95, 166.4, -3.4), (5.95, 164.6, -6.1), (6.1, 162.0, -6.5)]], 0.13, snug=VAULT.grow(0.1), fine=(60, 34), grain=0.45), on=ends, tone=True, voxel=0.055, midline=True)
    put('Left temporoparietalis muscle', flat([[(7.4, 159.1, 1.3), (7.6, 160.4, 2.1), (7.2, 162.6, 3.1), (5.75, 165.1, 3.7)], [(7.6, 159.0, 0.4), (8.2, 161.3, 0.8), (7.9, 164.0, 1.3), (6.2, 166.5, 2.0)], [(7.6, 159.0, -0.5), (8.4, 161.7, -1.0), (8.1, 164.4, -1.4), (6.3, 166.9, -1.4)], [(7.6, 159.0, -1.5), (8.3, 161.0, -3.0), (7.9, 163.3, -4.3), (6.3, 165.8, -4.7)], [(7.5, 159.0, -2.6), (7.8, 159.9, -4.5), (7.4, 160.9, -6.0), (6.7, 162.2, -6.7)]], [0.12, 0.14, 0.14, 0.1], on=['Left temporalis muscle'], snug=True, gap=0.065, grain=0.34, tendon=(0.1, 0), fine=(34, 34)), on=['Left temporalis muscle', *ends, 'Left epicranial aponeurosis'], voxel=0.055)


# ---- over everything: trapezius behind, platysma in front
def cloak(L, flat, belly, put):
    n = lambda name, shape, **more: put(name, shape, 'neck', **more)
    nape_ = ['Left splenius capitis', 'Left splenius cervicis', 'Left semispinalis capitis', 'Left rhomboid minor', 'Left rhomboid major', 'Left levator scapulae', 'Left supraspinatus', 'Left serratus posterior superior', 'Left longissimus cervicis', 'Left omohyoid']
    n('Transverse part of left trapezius', flat([[(0.05, 146.3, -8.85), (3.0, 145.1, -9.2), (7.0, 143.6, -8.3), (11.2, 142.7, -6.7), (15.4, 142.2, -4.8)], [(0.05, 143.6, -9.15), (3.6, 142.6, -10.0), (7.8, 141.4, -9.6), (12.0, 141.2, -8.2), (16.3, 141.4, -6.2)], [(0.05, 140.6, -9.55), (3.8, 140.0, -10.7), (7.8, 139.2, -10.7), (11.7, 139.4, -9.8), (15.0, 140.4, -7.8)], [(0.05, 138.8, -10.35), (3.8, 138.9, -10.95), (6.8, 138.9, -10.95), (9.6, 139.1, -10.5), (12.8, 139.7, -9.1)]], [0.16, 0.42, 0.5, 0.42, 0.18], on=nape_, grain=0.36, tendon=([0.12, 0.2, 0.2, 0.14], 0.05), fine=(36, 30)), on=nape_, cut=['Descending part of left trapezius', 'Left subtendinous bursa of trapezius'], voxel=0.09, midline=True)
    n('Ascending part of left trapezius', flat([[(2.5, 159.3, -8.6), (4.0, 155.5, -7.0), (5.0, 150.6, -6.3), (7.3, 146.2, -4.6), (9.4, 142.0, -1.6)], [(1.4, 159.7, -9.3), (3.3, 155.3, -7.5), (4.9, 150.0, -7.0), (7.6, 145.8, -5.7), (11.0, 142.3, -3.4)], [(0.05, 159.6, -9.7), (2.0, 155.0, -8.4), (4.2, 149.6, -7.9), (7.9, 145.4, -6.9), (12.4, 142.6, -4.5)], [(0.05, 154.6, -8.5), (1.8, 151.6, -8.4), (4.0, 147.9, -8.3), (8.2, 144.6, -7.6), (13.4, 142.6, -4.9)], [(0.05, 149.6, -8.55), (1.7, 148.0, -8.7), (4.0, 146.1, -8.9), (8.2, 143.9, -7.7), (14.2, 142.5, -5.0)], [(0.05, 146.5, -8.75), (2.0, 145.6, -9.0), (4.6, 144.6, -9.0), (8.8, 143.3, -7.7), (14.9, 142.4, -5.0)]], [0.14, 0.32, 0.42, 0.45, 0.18], on=nape_, grain=0.36, tendon=([0.08, 0.09, 0.09, 0.05, 0.06, 0.13], 0.04), fine=(36, 36)), on=nape_, cut=['Transverse part of left trapezius', 'Left sternocleidomastoid', 'Left scalenus posterior', 'Left scalenus medius'], voxel=0.09, midline=True)
    front = ['Left sternocleidomastoid', 'Left sternohyoid', 'Left sternothyroid', 'Left thyrohyoid', 'Left omohyoid', 'Anterior belly of left digastric', 'Left mylohyoid', 'Superficial part of left masseter', 'Left submandibular gland', 'Left parotid gland', 'Ascending part of left trapezius', 'Thyroid cartilage', 'Left depressor anguli oris', 'Left depressor labii inferioris', 'Left mentalis muscle', 'Left scalenus medius', 'Left scalenus anterior', 'Clavicular part of left pectoralis major', 'Sternocostal part of left pectoralis major']
    n('Left platysma', flat([[(2.3, 140.3, 5.4), (1.8, 142.8, 4.7), (1.1, 146.0, 4.1), (0.6, 148.6, 4.4), (0.4, 149.2, 5.8), (0.35, 149.5, 7.6)], [(4.6, 141.4, 4.6), (3.9, 143.6, 4.1), (3.3, 146.4, 3.6), (2.7, 148.9, 4.0), (2.2, 149.9, 5.4), (2.0, 150.3, 7.6)], [(7.2, 141.8, 2.8), (5.5, 144.0, 2.8), (4.6, 146.8, 2.7), (4.2, 149.6, 3.3), (3.8, 151.1, 4.6), (3.3, 151.7, 6.6)], [(10.0, 142.5, 0.2), (6.9, 144.3, 0.9), (5.6, 147.2, 1.4), (5.2, 150.0, 2.1), (4.8, 152.0, 3.4), (4.3, 152.7, 5.8)], [(12.6, 142.9, -2.6), (8.2, 144.3, -1.2), (6.4, 147.0, -0.3), (5.9, 150.2, 0.4), (5.6, 152.4, 2.0), (5.2, 153.4, 4.6)]], [0.09, 0.13, 0.14, 0.14, 0.09], on=front, grain=0.5, fine=(40, 34), gap=0.04), on=front, cut=['Left risorius muscle', 'Left orbicularis oris muscle', 'Left buccinator'], voxel=0.06, midline=True)
