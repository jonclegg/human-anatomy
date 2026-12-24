# The skin: laid over the finished body, so nothing under it can show through. Trunk, arms and legs are each wrapped on their
# own (so an arm is not webbed to the side), with fat of a thickness that varies over the body; the head, hands and feet
# are modelled (face.py, handsfeet.py). Then hair, and the clothes, which are the skin's own shape let out.
# python scripts/v3/skin.py <build folder> --sex male|female     reads <sex>.bin/json there, adds the skin's parts to it, and writes <sex>-clothing.json
import argparse, os, re, sys, time
import numpy
from scipy import ndimage
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'v2'))
import shapes, female, finemesh, face, handsfeet, senses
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
    soft = ndimage.gaussian_filter(field, 1.6) - fat(x, y, z); hard = field - 0.16                                                                   # smooth, but never nearer to a part than 1.6 mm
    return ndimage.gaussian_filter(numpy.minimum(soft, hard), 1.0).astype(numpy.float32), lo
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


def skin(store, sex, extra=None):
    """the whole skin as one shape, in his frame of heights for him and hers for her"""
    man = sex == 'male'; to = (lambda p: p) if man else female.carry; groups = {'trunk': [], 'arm': [], 'leg': []}
    for e in store.index:
        if e['layer'] == 'skin' or re.search('retinacul|tendon sheath|bursa', e['name'], re.I) or e['group'] in ('senses',) and not re.search('eyeball|sclera', e['name'], re.I) or e['group'] == 'reproductive' and re.search('labi|clitor|vestib|prepuce|penis|testis|epididym|scrot|glans|cavernos|spongios', e['name'], re.I): continue
        points = store.mesh(e)[0]; points = points[::max(1, len(points) // 60000)]; arm = e['group'] in ('arm', 'hand') and not re.search('scapul|supraspin|infraspin|subscap|teres|latiss|clavic', e['name'], re.I); groups['arm' if arm else 'trunk'].append(points)
    cloud = numpy.vstack(groups['trunk']); arms = numpy.vstack(groups['arm']) if groups['arm'] else cloud[:0]; k = 1.0 if man else 0.935; crotch = 79.5 * k
    # what lies inside the modelled head, hands and feet is left out of the wrap, which would web the fingers and toes together, and the chin to the neck.
    # Above the wrist and the ankle the wrap goes on, thinner and thinner, so that it runs out on the modelled part without a step
    wrist, ankle = to(vec(26, 88.5, 1)[None])[0, 1], to(vec(7.7, 12.0, -4)[None])[0, 1]; ends = [numpy.inf, wrist, wrist, ankle, ankle]
    def free(points):
        for n, digit in enumerate(extra or []):
            near = outside(points, digit.lo, digit.hi) <= 0; hit = near.copy(); hit[near] = digit.f(points[near]) < (0.45 if n else 0.1); hit &= points[:, 1] < ends[n]; points = points[~hit]
        return points
    cloud, arms = free(cloud), free(arms)
    outward = (numpy.abs(cloud[:, 0]) > numpy.where(cloud[:, 1] < 106 * k, 19.5 if man else 18.0, 15.2 if man else 13.6)) & (cloud[:, 1] < 131 * k) & (cloud[:, 1] > 60 * k); arms = numpy.vstack([arms, cloud[outward]]); cloud = cloud[~outward]
    leg = cloud[(cloud[:, 1] < crotch + 4) & (cloud[:, 0] > 0.0)]; trunk = cloud[cloud[:, 1] > crotch - 3]; thick = fat_of(sex); fat = lambda x, y, z: thick(x, y / k, z)
    def piece(points, reach, margin=5, end=-99, top=999):
        one = grid_shape(*wrap(points, reach, lambda x, y, z: fat(x, y, z) * (0.15 + 0.85 * ((y - end) / 11).clip(0, 1)), points.min(0) - margin, points.max(0) + margin))
        return Shape(lambda p: one.f(p) + 0.9 * face.ramp(end + 9 - p[:, 1], 0, 9) + 0.6 * face.ramp(p[:, 1], top - 8, top), one.lo, one.hi)
    trunk = trunk[trunk[:, 1] < 152 * k]; arm = arms[arms[:, 0] > 0]; body = piece(trunk, 3.2, top=152 * k); limb = piece(leg, 2.2, end=ankle)
    both = limb.keep(half((0.12, 0, 0), (-1, 0, 0)), k=0.3); body = body.join(both, k=1.6).join(both.mirror(), k=1.6)
    if len(arm): one = piece(arm, 1.6, end=wrist); body = body.join(one, k=1.8).join(one.mirror(), k=1.8)
    if extra: body = body.join(extra[0], k=1.2).join(*extra[1:], k=0.8)
    return body


def back_to_his(points):
    """hers -> his, by steps"""
    guess = numpy.array(points, float)
    for _ in range(5): guess -= female.carry(guess) - points
    return guess


if __name__ == '__main__':
    ask = argparse.ArgumentParser(); ask.add_argument('folder'); ask.add_argument('--sex', default='male'); ask.add_argument('--voxel', type=float, default=0.17); ask.add_argument('--fine', type=float, default=0.07); ask.add_argument('--workers', type=int, default=8); a = ask.parse_args(); start = time.time(); store = Store(f'{a.folder}/{a.sex}'); man = a.sex == 'male'
    head = face.face(a.sex, senses.EAR); plain = face.face(a.sex); hand, foot = handsfeet.hand(a.sex), handsfeet.foot(a.sex); own = [head, hand, hand.mirror(), foot, foot.mirror()]
    # face, hands and feet are written in his frame: for her each is meshed there and carried over by the map, as points of a field
    def carried(shape):
        if man: return shape
        lo, hi = shape.lo - 1, shape.hi + 1; low, high = female.carry(shapes._corners(lo, hi)).min(0) - 1, female.carry(shapes._corners(lo, hi)).max(0) + 1; n = numpy.ceil((high - low) / 0.8).astype(int) + 1
        grid = numpy.stack(numpy.meshgrid(*[low[c] + 0.8 * numpy.arange(n[c]) for c in range(3)], indexing='ij'), -1).reshape(-1, 3); shift = (back_to_his(grid) - grid).reshape(*n, 3)
        def back(p): q = ((p - low) / 0.8).T; return p + numpy.stack([ndimage.map_coordinates(shift[..., c], q, order=1, mode='nearest') for c in range(3)], 1)
        return Shape(lambda p: shape.f(back(p)) * 0.92, low, high)
    own = [carried(s) for s in own]
    whole = skin(store, a.sex, own); print(f'skin shaped {time.time() - start:.0f} s')
    from cloth import garments as wear
    # the skin: coarse over trunk and limbs, fine where the detail is. The patches are cut at the neck, the wrists and the ankles
    k = 1.0 if man else 0.935; at = lambda *p: female.carry([p])[0] if not man else vec(p); neck, wrist, ankle = at(0, 147.5, 0)[1], at(26, 89.5, 1)[1], at(7.7, 12.5, -4)[1]; end = whole.hi + 0.5; made = {}
    patches = [((-13, neck, -17), (13, end[1], 15), a.fine, neck, 1)]
    for side in (1, -1):
        for low, high, height in (((at(21.0, 80, 2)[0], 58, -7), (38, wrist, 15), wrist), ((1.5, -0.5, -14), (19, ankle, 18), ankle)): patches.append(((low[0] if side > 0 else -high[0], low[1], low[2]), (high[0] if side > 0 else -low[0], high[1], high[2]), a.fine, height, -1))
    points, faces = finemesh.patchwork(whole, a.voxel, patches, workers=a.workers); made['Skin'] = shapes.smooth(points, faces, 2), faces; print(f'skin meshed: {len(faces)} triangles, {time.time() - start:.0f} s')
    locks = [(finemesh.mesh(carried(make(plain, a.sex)), size, workers=a.workers)) for make, size in ((face.hair, 0.1), (face.brows, 0.04))]; made['Hair'] = numpy.vstack([shapes.smooth(p, t, 2) for p, t in locks]), numpy.vstack([locks[0][1], locks[1][1] + len(locks[0][0])])
    garments = {}
    for name, (shape, colour) in wear(whole, a.sex).items(): p, t = finemesh.mesh(shape, 0.2, workers=a.workers); made[name] = shapes.smooth(p, t, 1), t; garments[name] = colour
    rows = [({k2: e[k2] for k2 in ('name', 'layer', 'group', 'own')}, *store.mesh(e)) for e in store.index if e['layer'] != 'skin']
    for name in ('Skin', 'Hair'):
        points, faces = made[name]
        rows.append((dict(name=name, layer='skin', group='skin', own=True), points, faces, numpy.zeros(len(faces), numpy.uint32)))
    write(f'{a.folder}/{a.sex}', rows)
    write(f'{a.folder}/{a.sex}-clothing', [(dict(name=name, layer='skin', group='skin', colour=garments[name]), *made[name], numpy.zeros(len(made[name][1]), numpy.uint32)) for name in garments])
    print(f'skin, hair and {len(garments)} garments, {time.time() - start:.0f} s')
