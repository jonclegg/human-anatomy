# The skin: laid over the finished body, so nothing under it can show through. Trunk, arms and legs are each wrapped on their
# own (so an arm is not webbed to the side), with fat of a thickness that varies over the body; the face, ears, hands and
# feet are modelled. Then hair, and the clothes, which are the skin's own shape let out.
# python scripts/v3/skin.py <build folder> --sex male|female     reads <sex>.bin/json there, adds the skin's parts to it, and writes <sex>-clothing.json
import argparse, json, os, re, sys, time
import numpy
from scipy import ndimage
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'v2'))
import shapes, female
from shapes import *
from store import Store, write

CELL = 0.3


def wrap(points, reach, fat, lo, hi):
    """a field over a cloud of surface points: the hollow between them bridged up to `reach`, then lifted by fat(x, y, z)"""
    n = numpy.ceil((hi - lo) / CELL).astype(int) + 1; solid = numpy.zeros(n, bool); at = numpy.round((points - lo) / CELL).astype(int); at = at[((at >= 0) & (at < n)).all(1)]; solid[at[:, 0], at[:, 1], at[:, 2]] = True
    away = ndimage.distance_transform_edt(~solid) * CELL; grown = ndimage.binary_fill_holes(away < reach); inside = ndimage.distance_transform_edt(grown) * CELL; beyond = ndimage.distance_transform_edt(~grown) * CELL
    field = numpy.where(grown, reach - inside, reach + beyond)                       # 0 at the bridged surface of the parts
    field = numpy.minimum(field, numpy.where(grown, field, away))
    axes = [lo[c] + CELL * numpy.arange(n[c]) for c in range(3)]; x, y, z = numpy.meshgrid(*axes, indexing='ij', sparse=True)
    soft = ndimage.gaussian_filter(field, 1.6) - fat(x, y, z); hard = field - 0.12                                                                   # smooth, but never nearer to a part than 1.2 mm
    return ndimage.gaussian_filter(numpy.minimum(soft, hard), 0.7).astype(numpy.float32), lo
def grid_shape(field, lo):
    hi = lo + CELL * (numpy.array(field.shape) - 1)
    def f(p): return ndimage.map_coordinates(field, ((p - lo) / CELL).T, order=1, mode='nearest') + outside(p, lo, hi)
    return Shape(f, lo + CELL, hi - CELL)
def bump(v, middle, width): return numpy.exp(-((v - middle) / width) ** 2)


def fat_of(sex):
    """thickness of skin and fat in cm, in his frame of heights"""
    if sex == 'male':
        return lambda x, y, z: 0.35 + 0.45 * bump(y, 105, 12) * (z > 0) + 0.7 * bump(y, 88, 8) * bump(z, -11, 6) + 0.25 * bump(y, 70, 14) + 0.25 * bump(y, 126, 8) * (z > 3)
    return lambda x, y, z: 0.45 + 0.75 * bump(y, 97, 11) * (z > 0) + 1.5 * bump(y, 87, 9) * bump(z, -11, 7) + 0.95 * bump(y, 76, 13) * bump(abs(x), 15, 6) + 0.65 * bump(y, 66, 15) + 0.35 * bump(y, 126, 10) + 0.2 * bump(y, 32, 10)


# ---- the head, in his frame; hers is the same head with a finer jaw, brow and nose, then carried by the map
EYE = vec(3.15, 159.2, 6.2)
def face(sex, ear=None):
    man = sex == 'male'; two = lambda s: s.join(s.mirror())
    skull = join(ellipsoid((0, 162.4, -2.6), (7.75, 8.55, 8.6)), ellipsoid((0, 162.2, 1.6), (6.75, 8.0, 7.6)), ellipsoid((0, 157.6, -4.0), (6.2, 7.4, 6.7)), k=2.5)
    jaw = 1.0 if man else 0.93; middle = ellipsoid((0, 155.6, 3.3), (5.7 * jaw, 6.0, 5.8)); chin = ellipsoid((0, 150.4, 6.6 if man else 6.3), (2.1 if man else 1.6, 1.55, 1.75))
    angle = two(join(sweep([(5.6 * jaw, 157, 0.8), (5.0 * jaw, 153.6, 1.2), (3.7 * jaw, 151.1, 4.0), (1.4, 150.2, 6.6)], [1.0, 1.3, 1.35, 1.35], 1.5), ellipsoid((4.7 * jaw, 154.9, 2.9), (1.55, 3.4, 3.0)), k=2.0)); cheek = two(ellipsoid((4.1, 156.3, 4.9), (2.0, 2.2, 2.4)))
    head = skull.join(middle, k=3.0).join(angle, k=2.6).join(chin, k=2.4).join(cheek, k=2.6)
    brow = two(sweep([(1.1, 160.6, 8.85), (3.1, 161.2, 8.5), (5.4, 160.5, 6.7)], [0.3, 0.36, 0.12] if man else [0.16, 0.2, 0.08], cap=1.5)); socket = two(ellipsoid(EYE + [0.15, 0.1, 2.35], (1.9, 1.15, 1.3)))
    head = head.join(brow, k=1.4).cut(socket, k=1.0)
    lids = two(ellipsoid(EYE + [0, 0, -0.05], (1.42, 1.32, 1.42))); slit = two(sweep([EYE + [-1.35, -0.12, 1.3], EYE + [0, -0.22, 1.62], EYE + [1.4, 0.02, 0.95]], [0.05, 0.11, 0.05], [0.4, 0.35, 0.4], side=(0, 1, 0)))
    crease = two(sweep([EYE + [-1.2, 0.5, 1.15], EYE + [0, 0.78, 1.25], EYE + [1.35, 0.45, 0.8]], 0.09)); lashes = two(sweep([EYE + [-1.25, 0.02, 1.32], EYE + [0, 0.02, 1.5], EYE + [1.42, 0.12, 0.92]], [0.05, 0.1, 0.06]))
    head = head.join(lids, k=0.5).join(lashes, k=0.15).cut(crease, k=0.25).cut(slit, k=0.06)
    tip = 1.0 if man else 0.86
    nose = sweep([(0, 160.6, 8.35), (0, 158.6, 9.15), (0, 156.7, 10.2 if man else 9.9), (0, 155.7, 10.65 if man else 10.35)], [0.72, 0.8 * tip, 0.92 * tip, 0.88 * tip], [0.8, 0.95, 1.0, 0.8 * tip], three=[0.0, 0.08, 0.1, 0.0], phase=90).join(two(sweep([(0.9, 158.8, 7.8), (1.15 * tip, 156.2, 8.7)], [0.7, 0.8], 1.0)), k=1.0)
    wings = two(ellipsoid((1.12 * tip, 155.45, 9.35), (0.6, 0.66, 0.95), axes=[(1, 0, 0.3), (0, 1, 0), (-0.3, 0, 1)])); holes = two(ellipsoid((0.62 * tip, 154.7, 9.75), (0.3, 0.42, 0.55), axes=[(1, 0, 0.35), (0, 1, 0.2), (-0.35, -0.2, 1)])); bridge = sweep([(0, 154.95, 10.2), (0, 154.75, 9.3)], 0.3)
    head = head.join(nose, k=1.1).join(wings, k=0.6).join(bridge, k=0.4).cut(holes, k=0.12)
    groove = sweep([(0, 154.5, 9.75), (0, 153.6, 9.75)], [0.18, 0.25]); full = 1.0 if man else 1.2
    upper = sweep([(-2.45, 152.72, 7.95), (-1.1, 153.12, 9.05), (0, 153.02, 9.42), (1.1, 153.12, 9.05), (2.45, 152.72, 7.95)], [0.1, 0.34 * full, 0.36 * full, 0.34 * full, 0.1], [0.3, 0.45, 0.45, 0.45, 0.3], side=(0, 1, 0))
    lower = sweep([(-2.3, 152.62, 7.95), (-1.1, 152.35, 9.0), (0, 152.28, 9.25), (1.1, 152.35, 9.0), (2.3, 152.62, 7.95)], [0.1, 0.36 * full, 0.42 * full, 0.36 * full, 0.1], [0.3, 0.45, 0.48, 0.45, 0.3], side=(0, 1, 0))
    line = sweep([(-2.5, 152.66, 8.2), (-1.1, 152.75, 9.4), (0, 152.7, 9.85), (1.1, 152.75, 9.4), (2.5, 152.66, 8.2)], 0.07); under = ellipsoid((0, 151.45, 9.35), (1.3, 0.38, 0.45))
    muzzle = ellipsoid((0, 153.0, 6.6), (2.9, 2.6, 2.65)); head = head.join(muzzle, k=1.6).cut(groove, k=0.3).join(upper, lower, k=0.28).cut(line, k=0.1).cut(under, k=0.6)
    if ear is not None: head = head.join(ear.grow(0.05), k=0.25)
    if not man: head = head.scale((0.965, 1.0, 0.985), about=(0, 158, 0))
    neck = sweep([(0, 157.5, -2.6), (0, 153, -2.3), (0, 149, -1.9), (0, 144.5, -2.4), (0, 141.5, -3.0)], [4.2, 5.4, 5.5, 5.8, 7.2] if man else [3.7, 4.7, 4.7, 5.2, 6.8], [4.2, 5.4, 5.5, 5.4, 5.0] if man else [3.8, 4.8, 4.9, 5.0, 4.8], cap=0.7)
    return head.join(neck, k=2.9)


# ---- hands and feet: a glove over the bones we modelled, with nails and creases
def nail(tip, up, way, size): side = numpy.cross(up, way); return ellipsoid(vec(tip) + 0.42 * size * vec(up), (0.62 * size, 0.18 * size, 0.85 * size), axes=[side, up, way])
def toes():
    from legbones import TOE_JOINTS
    out = []
    for k, joints in enumerate(TOE_JOINTS):
        thick = [1.05, 0.78, 0.74, 0.7, 0.68][k]; line = [vec(j) for j in joints]; line[-1] = line[-1] + [0, 0.05, 0.1]
        toe = sweep(line, [thick * 1.0] + [thick * 0.92] * (len(line) - 2) + [thick * 0.88], cap=0.9); way = unit(line[-1] - line[-2]); up = unit(vec(0, 1, 0) - way[1] * way); out.append(toe.join(nail(line[-1] + up * thick * 0.42, up, way, thick * 0.85), k=0.06))
    return join(*out, k=0.12)
def fingers():
    try: import armbones
    except ImportError: return None
    table = getattr(armbones, 'FINGER_JOINTS', None)
    if table is None: return None
    out = []
    for k, joints in enumerate(table):
        thick = [1.02, 0.86, 0.88, 0.83, 0.74][k]; line = [vec(j) for j in joints]; way = unit(line[-1] - line[-2]); line[-1] = line[-1] + 0.12 * way
        finger = sweep(line, numpy.linspace(thick * 1.08, thick * 0.84, len(line)), cap=0.9); back = unit(numpy.cross(numpy.cross(way, (0, 0, -1)), way)) if k else unit(numpy.cross(way, (0.35, -0.2, 0.9))); out.append(finger.join(nail(line[-1] - 0.35 * way + back * thick * 0.42, back, way, thick * 0.82), k=0.06))
    return join(*out, k=0.15)


def skin(store, sex, extra=None):
    """the whole skin as one shape, in his frame of heights for him and hers for her"""
    man = sex == 'male'; to = (lambda p: p) if man else female.carry; groups = {'trunk': [], 'arm': [], 'leg': []}
    for e in store.index:
        if e['layer'] == 'skin' or e['group'] in ('senses',) and not re.search('eyeball|sclera', e['name'], re.I) or e['group'] == 'reproductive' and re.search('labi|clitor|vestib|prepuce|penis|testis|epididym|scrot|glans|cavernos|spongios', e['name'], re.I): continue
        points = store.mesh(e)[0]; points = points[::max(1, len(points) // 60000)]; arm = e['group'] in ('arm', 'hand') and not re.search('scapul|supraspin|infraspin|subscap|teres|latiss|clavic', e['name'], re.I); groups['arm' if arm else 'trunk'].append(points)
    cloud = numpy.vstack(groups['trunk']); arms = numpy.vstack(groups['arm']) if groups['arm'] else cloud[:0]; k = 1.0 if man else 0.935; crotch = 79.5 * k
    # what lies inside the modelled fingers and toes is left out of the wrap, which would web them together
    def free(points):
        for digit in (extra or [])[1:]:
            near = outside(points, digit.lo, digit.hi) <= 0; hit = near.copy(); hit[near] = digit.f(points[near]) < 0.1; points = points[~hit]
        return points
    cloud, arms = free(cloud), free(arms)
    outward = (numpy.abs(cloud[:, 0]) > (15.2 if man else 13.6)) & (cloud[:, 1] < 131 * k) & (cloud[:, 1] > 60 * k); arms = numpy.vstack([arms, cloud[outward]]); cloud = cloud[~outward]
    leg = cloud[(cloud[:, 1] < crotch + 4) & (cloud[:, 0] > 0.0)]; trunk = cloud[cloud[:, 1] > crotch - 3]; thick = fat_of(sex); fat = lambda x, y, z: thick(x, y / k, z)
    def piece(points, reach, margin=5): return grid_shape(*wrap(points, reach, fat, points.min(0) - margin, points.max(0) + margin))
    trunk = trunk[trunk[:, 1] < 152 * k]; arm = arms[arms[:, 0] > 0]; body = piece(trunk, 3.2); limb = piece(leg, 2.2)
    both = limb.keep(half((0.12, 0, 0), (-1, 0, 0)), k=0.3); body = body.join(both, k=1.6).join(both.mirror(), k=1.6)
    if len(arm): one = piece(arm, 1.6); body = body.join(one, k=1.8).join(one.mirror(), k=1.8)
    if extra: body = body.join(extra[0], k=1.2).join(*extra[1:], k=0.55)
    return body


def hair(head, sex):
    """short hair (his), hair drawn back into a knot (hers): the scalp let out, with strands"""
    line = lambda p: 0.0; back = -1.0
    def scalp(p):
        x, y, z = p.T; front = 165.3 + 0.05 * x * x * (z > 0); edge = numpy.where(z > 1.5, front - 0.62 * (z < 6.5) * (6.5 - z), numpy.where(z > -2.2, 162.2 - 0.0 * z, 153.4 if sex == 'male' else 152.6)); edge = numpy.where((z <= 1.5) & (z > -2.2), 157.4 + 1.25 * (z + 2.2), edge); return (edge - y) * 0.6
    strands = lambda p: 0.09 * numpy.sin(6.5 * numpy.arctan2(p[:, 0], p[:, 1] - 158) * 4 + 0.9 * p[:, 2] + 0.8 * numpy.sin(p[:, 1]))
    thick = 0.95 if sex == 'male' else 0.75; cap = Shape(lambda p: numpy.maximum(head.f(p) - thick * numpy.clip((p[:, 1] - 151) / 9, 0.35, 1) - strands(p), scalp(p)), (-9.5, 151, -13), (9.5, 173.4, 10.5))
    cap = Shape(lambda p: _soft_max(cap_f(p), -(head.f(p) + 0.15)), cap.lo, cap.hi) if (cap_f := cap.f) else cap
    if sex == 'female':
        knot = ellipsoid((0, 163.5, -13.0), (3.0, 2.8, 2.3)); cap = cap.join(Shape(lambda p: knot.f(p) - 0.1 * numpy.sin(9 * numpy.arctan2(p[:, 1] - 163.5, p[:, 0]) + 2.2 * p[:, 2]), knot.lo - 0.2, knot.hi + 0.2), k=0.9)
    return cap
def _soft_max(a, b, k=0.25): h = numpy.maximum(k - numpy.abs(a - b), 0) / k; return numpy.maximum(a, b) + h * h * k / 4


def back_to_his(points):
    """hers -> his, by steps"""
    guess = numpy.array(points, float)
    for _ in range(5): guess -= female.carry(guess) - points
    return guess


if __name__ == '__main__':
    ask = argparse.ArgumentParser(); ask.add_argument('folder'); ask.add_argument('--sex', default='male'); ask.add_argument('--voxel', type=float, default=0.17); a = ask.parse_args(); start = time.time(); store = Store(f'{a.folder}/{a.sex}'); man = a.sex == 'male'
    try: import senses; ear = getattr(senses, 'EAR', None)
    except ImportError: ear = None
    head = face(a.sex, ear and ear.join(ear.mirror())); own = [head, toes(), toes().mirror()]; hand = fingers()
    if hand is not None: own += [hand, hand.mirror()]
    # face, hands and feet are written in his frame: for her each is meshed there and carried over by the map, as points of a field
    def carried(shape):
        if man: return shape
        lo, hi = shape.lo - 1, shape.hi + 1; low, high = female.carry(shapes._corners(lo, hi)).min(0) - 1, female.carry(shapes._corners(lo, hi)).max(0) + 1; n = numpy.ceil((high - low) / 0.8).astype(int) + 1
        grid = numpy.stack(numpy.meshgrid(*[low[c] + 0.8 * numpy.arange(n[c]) for c in range(3)], indexing='ij'), -1).reshape(-1, 3); shift = (back_to_his(grid) - grid).reshape(*n, 3)
        def back(p): q = ((p - low) / 0.8).T; return p + numpy.stack([ndimage.map_coordinates(shift[..., c], q, order=1, mode='nearest') for c in range(3)], 1)
        return Shape(lambda p: shape.f(back(p)) * 0.92, low, high)
    head = carried(head); own = [head] + [carried(s) for s in own[1:]]
    whole = skin(store, a.sex, own); print(f'skin shaped {time.time() - start:.0f} s')
    from multiprocessing import get_context
    crown = hair(face(a.sex), a.sex); crown = carried(crown); jobs = {'Skin': (whole, a.voxel), 'Hair': (crown, 0.12)}
    def cloth(name, low, high, out, colour, sides=99.0, neck=None):
        """a garment: the skin let out by `out`, between two heights, 0.25 thick; neck: a scoop taken out above"""
        def f(p):
            d = whole.f(p) - out(p); wall = numpy.maximum(d, -d - 0.25); y = p[:, 1]; edge = numpy.maximum(low(p) - y, y - high(p)); edge = numpy.maximum(edge, numpy.abs(p[:, 0]) - sides); return numpy.maximum(wall, edge)
        return Shape(f, (-min(sides, 24), 40, -17), (min(sides, 24), 140, 20)), colour
    k = 1.0 if man else 0.935; garments = {}
    from cloth import garments as wear
    for name, (shape, colour) in wear(whole, a.sex).items(): jobs[name] = (shape, 0.2); garments[name] = colour
    def make(name): points, faces = shapes.mesh(*jobs[name], limit=150_000_000); return name, shapes.smooth(points, faces, 1), faces
    globals()['make'] = make
    with get_context('fork').Pool(6) as pool: made = {name: (points, faces) for name, points, faces in pool.imap_unordered(make, jobs)}
    rows = [({k2: e[k2] for k2 in ('name', 'layer', 'group', 'own')}, *store.mesh(e)) for e in store.index if e['layer'] != 'skin']
    for name in ('Skin', 'Hair'):
        points, faces = made[name]
        if name == 'Skin':   # the one closed outer surface: whatever lies inside it is dropped
            from scipy.sparse import coo_matrix; from scipy.sparse.csgraph import connected_components
            label = connected_components(coo_matrix((numpy.ones(len(faces) * 2), (numpy.r_[faces[:, 0], faces[:, 1]], numpy.r_[faces[:, 1], faces[:, 2]])), shape=(len(points),) * 2), directed=False)[1]; keep = label == numpy.bincount(label).argmax(); faces = faces[keep[faces[:, 0]]]; new = numpy.cumsum(keep) - 1; points, faces = points[keep], new[faces]
        rows.append((dict(name=name, layer='skin', group='skin', own=True), points, faces, numpy.zeros(len(faces), numpy.uint32)))
    write(f'{a.folder}/{a.sex}', rows)
    write(f'{a.folder}/{a.sex}-clothing', [(dict(name=name, layer='skin', group='skin', colour=garments[name]), *made[name], numpy.zeros(len(made[name][1]), numpy.uint32)) for name in garments])
    print(f'skin, hair and {len(garments)} garments, {time.time() - start:.0f} s')
