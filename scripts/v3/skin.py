# The skin: laid over the finished body, so nothing under it can show through. Trunk, arms and legs are each wrapped on their
# own (so an arm is not webbed to the side), with fat of a thickness that varies over the body; the head, hands and feet
# are modelled (face.py, handsfeet.py). Then hair, and the clothes, which are the skin's own shape let out.
# python scripts/v3/skin.py <build folder> --sex male|female     reads <sex>.bin/json there, adds the skin's parts to it, and writes <sex>-clothing.json
import argparse, os, re, sys, time
import numpy
from scipy import ndimage
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'v2'))
import shapes, female, finemesh, face, handsfeet, senses
from shapes import *
from store import Store, write

CELL = 0.3


def wrap(points, reach, fat, softness):
    """a field over a cloud of surface points: the hollow between them bridged up to `reach`, then lifted by fat(x, y, z) and made smooth over `softness` cells"""
    lo, hi = points.min(0) - 6, points.max(0) + 6; n = numpy.ceil((hi - lo) / CELL).astype(int) + 1; solid = numpy.zeros(n, bool); at = numpy.round((points - lo) / CELL).astype(int); solid[at[:, 0], at[:, 1], at[:, 2]] = True
    away = ndimage.distance_transform_edt(~solid) * CELL; grown = ndimage.binary_fill_holes(away < reach); inside = ndimage.distance_transform_edt(grown) * CELL; beyond = ndimage.distance_transform_edt(~grown) * CELL
    field = numpy.where(grown, reach - inside, reach + beyond)                       # 0 at the bridged surface of the parts
    field = numpy.minimum(field, numpy.where(grown, field, away))
    axes = [lo[c] + CELL * numpy.arange(n[c]) for c in range(3)]; x, y, z = numpy.meshgrid(*axes, indexing='ij', sparse=True)
    soft = ndimage.gaussian_filter(field, softness) - fat(x, y, z); hard = field - 0.16                                                                   # smooth, but never nearer to a part than 1.6 mm
    return ndimage.gaussian_filter(numpy.minimum(soft, hard), 1.0).astype(numpy.float32), lo
def grid_shape(field, lo):
    hi = lo + CELL * (numpy.array(field.shape) - 1)
    def f(p): return ndimage.map_coordinates(field, ((p - lo) / CELL).T, order=1, mode='nearest') + outside(p, lo, hi)
    return Shape(f, lo + CELL, hi - CELL)
def bump(v, middle, width): return numpy.exp(-((v - middle) / width) ** 2)


def fat_of(sex):
    """thickness of skin and fat in cm, in his frame of heights: over trunk and legs, and over the arms"""
    front, back = (lambda z: face.ramp(z, -4, 5)), (lambda z: face.ramp(-z, -2, 7)); steps = lambda y, *places: numpy.interp(y, *zip(*places))
    if sex == 'male':
        return (lambda x, y, z: 0.45 + 0.45 * bump(y, 103, 12) * front(z) + 0.7 * bump(y, 88, 8) * bump(z, -11, 6) + 0.3 * bump(y, 66, 16) + 0.25 * bump(y, 126, 8) * front(z) + 0.3 * bump(y, 43, 6) * front(z) - 0.35 * face.ramp(y, 141, 147)), lambda x, y, z: 0.45 + 0 * y
    hip = lambda x: face.ramp(abs(x), 6, 15)
    return (lambda x, y, z: steps(y, (20, 0.55), (32, 0.7), (44, 0.5), (56, 0.65), (70, 0.85), (90, 0.95), (106, 0.65), (118, 0.7), (138, 0.65), (146, 0.1)) + 0.8 * bump(y, 97, 9) * front(z) + 0.8 * bump(y, 84, 10) * hip(x) + 1.0 * bump(y, 87, 8) * bump(z, -11, 6)
            + 0.3 * bump(y, 62, 14) * back(z) + 0.25 * bump(y, 124, 12) * back(z) + 0.55 * bump(y, 43, 6) * front(z) - 0.1 * bump(y, 128, 9) * front(z)), lambda x, y, z: steps(y, (88, 0.4), (100, 0.65), (110, 0.6), (124, 0.85), (138, 0.65))


COVER = 0.16                              # the least skin over anything under the modelled head, hands and feet, cm
def covered(body, places, points, wide, bare):
    """the skin swollen gently wherever something under it would come nearer to it than COVER, each time as a round hill `wide` cm in radius. Asked in the boxes `places` (low, high): head,
    hands and feet with what lies next to them; elsewhere the wrap sees to it. bare(points) marks where nothing is to be covered (the open eye)"""
    cell, lifts = max(0.12, wide / 7), []; margin = 2.4 * wide; steps = int(margin / cell)
    for low, high in places:
        near = points[outside(points, low, high) <= 0]; lo = low - margin; near = near[numpy.unique(numpy.round((near - lo) / cell).astype(int), axis=0, return_index=True)[1]].astype(float); near = near[~bare(near)]
        need = (body.f(near) + COVER).clip(0, 0.7); near, need = near[need > 0], need[need > 0]
        if not len(need): continue
        lift = numpy.zeros(numpy.ceil((high + margin - lo) / cell).astype(int) + 1, numpy.float32); numpy.maximum.at(lift, tuple(numpy.round((near - lo) / cell).astype(int).T), need.astype(numpy.float32))
        for axis in range(3):
            peak = lift
            for k in range(1, steps + 1): lower = numpy.exp(-(k * cell / wide) ** 2); lift = numpy.maximum(lift, numpy.maximum(numpy.roll(peak, k, axis), numpy.roll(peak, -k, axis)) * lower)
        lifts.append((lo, high + margin, ndimage.gaussian_filter(lift, 0.26 * wide / cell)))
    def f(p):
        out = body.f(p).copy()
        for lo, hi, lift in lifts: here = ((p > lo) & (p < hi)).all(1); out[here] -= ndimage.map_coordinates(lift, ((p[here] - lo) / cell).T, order=1, mode='constant')
        return out
    return Shape(f, body.lo - 0.5, body.hi + 0.5)
def moved_out(shape, head, eared, whole):
    """hair, which is made to lie on the bare modelled head, moved outward by as much as the whole skin lies over that head with its ears"""
    size = 0.25; lo = shape.lo - 0.5; n = numpy.ceil((shape.hi + 0.5 - lo) / size).astype(int) + 1; grid = numpy.stack(numpy.meshgrid(*[lo[c] + size * numpy.arange(n[c]) for c in range(3)], indexing='ij'), -1).reshape(-1, 3)
    away = head.f(grid); near = numpy.abs(away) < 2.5; out = numpy.stack(numpy.gradient(away.reshape(n), size), -1).reshape(-1, 3); out /= numpy.linalg.norm(out, axis=1, keepdims=True).clip(0.2); base = (grid - away[:, None] * out)[near]; over = numpy.zeros(n); over[near.reshape(n)] = (eared.f(base) - whole.f(base)).clip(0, 1.2); shift = out.reshape(*n, 3) * (ndimage.gaussian_filter(over, 1.0) + 0.04 * face.ramp(over, 0.03, 0.12))[..., None]
    return Shape(lambda p: shape.f(p - numpy.stack([ndimage.map_coordinates(shift[..., c], ((p - lo) / size).T, order=1, mode='nearest') for c in range(3)], 1)), shape.lo - 0.4, shape.hi + 0.4)


def skin(store, sex, extra=None):
    """the whole skin as one shape, in his frame of heights for him and hers for her"""
    man = sex == 'male'; to = (lambda p: p) if man else female.carry; groups = {'trunk': [], 'arm': [], 'under': [], 'bands': []}
    for e in store.index:
        if e['layer'] == 'skin' or e['group'] in ('senses',) and not re.search('eyeball|sclera', e['name'], re.I) or e['group'] == 'reproductive' and re.search('labi|clitor|vestib|prepuce|penis|testis|epididym|scrot|glans|cavernos|spongios', e['name'], re.I): continue
        if e['layer'] in ('vessels', 'nerves', 'lymph') and re.search('penis|testic|scrot|spermatic|pudendal|genitofemoral' if man else 'clitor|(anterior|posterior) labial', e['name'], re.I): continue      # these run out into the parts just named
        points = store.mesh(e)[0]; band = re.search('retinacul|tendon sheath', e['name'], re.I); groups['bands' if band else 'under'].append(points[::max(1, len(points) // 20000)])
        if band: continue
        points = points[::max(1, len(points) // 60000)]; arm = e['group'] in ('arm', 'hand') and not re.search('scapul|supraspin|infraspin|subscap|teres|latiss|clavic', e['name'], re.I); groups['arm' if arm else 'trunk'].append(points)
    cloud = numpy.vstack(groups['trunk']); arms = numpy.vstack(groups['arm']) if groups['arm'] else cloud[:0]; k = 1.0 if man else 0.935; crotch = 79.5 * k
    # what lies inside the modelled head, hands and feet is left out of the wrap, which would web the fingers and toes together, and the chin to the neck.
    # Above the wrist and the ankle the wrap goes on, thinner and thinner, so that it runs out on the modelled part without a step
    wrist, ankle = to(vec(26, 88.5, 1)[None])[0, 1], to(vec(7.7, 12.0, -4)[None])[0, 1]; ends = [numpy.inf, wrist, wrist, ankle, ankle]
    jaw = lambda p: (150.0 + 0.75 * (5.5 - p[:, 2]).clip(0, 6)) * k                         # below the edge of the jaw the neck is wrapped too, over its muscles
    def free(points):
        for n, digit in enumerate(extra or []):
            near = outside(points, digit.lo, digit.hi) <= 0; hit = near.copy(); hit[near] = digit.f(points[near]) < (0.45 if n else 0.1); hit &= points[:, 1] < ends[n] if n else points[:, 1] > jaw(points); points = points[~hit]
        return points
    cloud, arms = free(cloud), free(arms)
    outward = (numpy.abs(cloud[:, 0]) > numpy.where(cloud[:, 1] < 106 * k, 19.5 if man else 18.0, 15.2 if man else 13.6)) & (cloud[:, 1] < 131 * k) & (cloud[:, 1] > 60 * k); arms = numpy.vstack([arms, cloud[outward]]); cloud = cloud[~outward]
    over, over_arm = fat_of(sex); softness = 2.5 if man else 4.4
    def piece(points, reach, fat, end=-99, top=999, fade=9):
        one = grid_shape(*wrap(points, reach, lambda x, y, z: fat(x, y / k, z) * (0.15 + 0.85 * ((y - end) / 11).clip(0, 1)), softness))
        return Shape(lambda p: one.f(p) + 0.9 * face.ramp(end + fade - p[:, 1], 0, fade) + 0.6 * face.ramp(p[:, 1], top - 8, top), one.lo, one.hi)
    # One side of trunk and leg together, and the other as its mirror image, so that nothing marks the place where leg and trunk meet. Below the crotch each leg is by itself.
    # Over the trunk wide hollows are bridged, over knee and calf narrow ones only; along the thigh the one passes slowly into the other
    both = numpy.vstack([cloud, cloud * numpy.float32([-1, 1, 1])]); side = both[(both[:, 1] < 157 * k) & (both[:, 0] > numpy.where(both[:, 1] < crotch, 0.0, -9.0))]
    wide = piece(side[side[:, 1] > 44 * k], 3.2, over, top=157 * k); narrow = piece(side[side[:, 1] < 90 * k], 2.0, over, end=ankle, fade=7); arm = piece(arms[arms[:, 0] > 0], 1.6, over_arm, end=wrist)
    def folded(p):
        q = numpy.column_stack([numpy.abs(p[:, 0]), p[:, 1:]]); share = face.ramp(q[:, 1], 56 * k, 76 * k); out = numpy.zeros(len(q)); low, high = share < 1, share > 0
        out[low] += narrow.f(q[low]) * (1 - share[low]); out[high] += wide.f(q[high]) * share[high]
        out = shapes._smooth_max(out, 0.1 - q[:, 0] - 1.6 * face.ramp(q[:, 1], crotch - 2.5, crotch + 1.5), 0.3); return shapes._smooth_min(out, arm.f(q), 1.8)
    lo, hi = numpy.minimum(numpy.minimum(wide.lo, narrow.lo), arm.lo), numpy.maximum(numpy.maximum(wide.hi, narrow.hi), arm.hi); body = Shape(folded, (-hi[0], lo[1], lo[2]), hi)
    if extra:
        eye = to(face.EYE[None])[0]; open_eye = lambda p: (numpy.abs(numpy.abs(p[:, 0]) - eye[0]) < 1.9) & (numpy.abs(p[:, 1] - eye[1]) < 1.1) & (p[:, 2] > 5)
        places = [(digit.lo, digit.hi) for digit in extra]; body = body.join(extra[0], k=1.2).join(*extra[1:], k=0.8)
        if groups['bands']: body = covered(body, places[1:], numpy.vstack(groups['bands']), 2.2, open_eye)      # the bands round wrist and ankle first, by wide hills, or they would show as bracelets
        body = covered(body, places, numpy.vstack(groups['under'] + groups['bands']), 0.75, open_eye)
    return body


def without_crumbs(points, faces, least=300):
    """a mesh without its smallest loose pieces: hair ends too fine for the grid come out as crumbs"""
    links = numpy.vstack([faces[:, :2], faces[:, 1:]]); _, piece = connected_components(coo_matrix((numpy.ones(len(links)), links.T), shape=(len(points),) * 2), directed=False); kept = (numpy.bincount(piece[faces[:, 0]], minlength=piece.max() + 1) >= least)[piece]
    number = numpy.cumsum(kept) - 1; return points[kept], number[faces[kept[faces[:, 0]]]]
def vulva_of(points, faces):
    """the mons pubis and the two outer lips: her own skin at that place, taken out of the skin and made parts of their own, so that together they are the skin as it was"""
    x, y, z = points[faces].mean(1).T; aside = numpy.abs(x); mons = (y > 74.9) & (y < 80.4 - 0.05 * aside ** 2) & (z > 3.5) & (aside < 1.9 + 0.4 * (y - 74.9)); lip = (y <= 74.9) & (y > 71.2) & (z > -2.8) & (aside < 0.4 + 1.5 * ((y - 71.2).clip(0) / 3.7) ** 0.5)
    return {'Mons pubis': mons, 'Left labium majus': lip & (x > 0), 'Right labium majus': lip & (x <= 0)}
def only(points, faces):
    """a mesh of these faces alone, with the points they use"""
    used, faces = numpy.unique(faces, return_inverse=True); return points[used], faces.reshape(-1, 3)
def back_to_his(points):
    """hers -> his, by steps"""
    guess = numpy.array(points, float)
    for _ in range(5): guess -= female.carry(guess) - points
    return guess


def carried(shape):
    """a shape written in his frame, carried over to her"""
    lo, hi = shape.lo - 1, shape.hi + 1; low, high = female.carry(shapes._corners(lo, hi)).min(0) - 1, female.carry(shapes._corners(lo, hi)).max(0) + 1; n = numpy.ceil((high - low) / 0.8).astype(int) + 1
    grid = numpy.stack(numpy.meshgrid(*[low[c] + 0.8 * numpy.arange(n[c]) for c in range(3)], indexing='ij'), -1).reshape(-1, 3); shift = (back_to_his(grid) - grid).reshape(*n, 3)
    def back(p): q = ((p - low) / 0.8).T; return p + numpy.stack([ndimage.map_coordinates(shift[..., c], q, order=1, mode='nearest') for c in range(3)], 1)
    return Shape(lambda p: shape.f(back(p)) * 0.92, low, high)


if __name__ == '__main__':
    ask = argparse.ArgumentParser(); ask.add_argument('folder'); ask.add_argument('--sex', default='male'); ask.add_argument('--voxel', type=float, default=0.17); ask.add_argument('--fine', type=float, default=0.07); ask.add_argument('--workers', type=int, default=8); a = ask.parse_args(); start = time.time(); store = Store(f'{a.folder}/{a.sex}'); man = a.sex == 'male'
    head = face.face(a.sex, senses.EAR); plain = face.face(a.sex); hand, foot = handsfeet.hand(a.sex), handsfeet.foot(a.sex); own = [head, hand, hand.mirror(), foot, foot.mirror()]
    # face, hands and feet are written in his frame: for her each is carried over by the map
    to_sex = (lambda shape: shape) if man else carried; own = [to_sex(s) for s in own]
    whole = skin(store, a.sex, own); on_head = lambda shape: moved_out(to_sex(shape), to_sex(plain), own[0], whole); print(f'skin shaped {time.time() - start:.0f} s')
    from cloth import garments as wear
    # the skin: coarse over trunk and limbs, fine where the detail is. The patches are cut at the neck, the wrists and the ankles
    k = 1.0 if man else 0.935; at = lambda *p: female.carry([p])[0] if not man else vec(p); neck, wrist, ankle = at(0, 147.5, 0)[1], at(26, 89.5, 1)[1], at(7.7, 12.5, -4)[1]; end = whole.hi + 0.5; made = {}
    patches = [((-13, neck, -17), (13, end[1], 15), a.fine, neck, 1)]
    for side in (1, -1):
        for low, high, height in (((at(21.0, 80, 2)[0], 58, -7), (38, wrist, 15), wrist), ((1.5, -0.5, -14), (19, ankle, 18), ankle)): patches.append(((low[0] if side > 0 else -high[0], low[1], low[2]), (high[0] if side > 0 else -low[0], high[1], high[2]), a.fine, height, -1))
    points, faces = finemesh.patchwork(whole, a.voxel, patches, workers=a.workers); made['Skin'] = shapes.smooth(points, faces, 2), faces; print(f'skin meshed: {len(faces)} triangles, {time.time() - start:.0f} s')
    locks = [finemesh.mesh(on_head(make(plain, a.sex)), size, workers=a.workers) for make, size in ((face.hair, 0.1 if man else 0.085), (face.brows, 0.04))]; locks[0] = without_crumbs(*locks[0]); made['Hair'] = numpy.vstack([shapes.smooth(p, t, 2) for p, t in locks]), numpy.vstack([locks[0][1], locks[1][1] + len(locks[0][0])])
    garments = {}
    for name, (shape, colour) in wear(whole, a.sex).items(): p, t = finemesh.mesh(shape, 0.2, workers=a.workers); made[name] = shapes.smooth(p, t, 1), t; garments[name] = colour
    rows = [({k2: e[k2] for k2 in ('name', 'layer', 'group', 'own')}, *store.mesh(e)) for e in store.index if e['layer'] != 'skin']
    if not man:
        points, faces = made['Skin']; cut = vulva_of(points, faces); made['Skin'] = only(points, faces[~numpy.any(list(cut.values()), axis=0)])
        for name, part in cut.items(): made[name] = only(points, faces[part])
    for name in ('Skin', 'Hair') if man else ('Skin', 'Hair', *cut):
        points, faces = made[name]
        rows.append((dict(name=name, layer='skin', group='skin' if name in ('Skin', 'Hair') else 'reproductive', own=True), points, faces, numpy.zeros(len(faces), numpy.uint32)))
    write(f'{a.folder}/{a.sex}', rows)
    write(f'{a.folder}/{a.sex}-clothing', [(dict(name=name, layer='skin', group='skin', colour=garments[name]), *made[name], numpy.zeros(len(made[name][1]), numpy.uint32)) for name in garments])
    print(f'skin, hair and {len(garments)} garments, {time.time() - start:.0f} s')
