# Measures the anatomy of a set of structures (atlas.bin/json, or a built body written out by unpack.mjs in the same format):
#   attachments   every muscle against the attachment areas the atlas draws on the bones for it (atlas only)
#   buried        soft structures that run through bone, and how deep
#   pairs         left and right twins that are missing or differ
#   repeats       two structures drawn in one place
# Usage: python audit.py <folder> [attachments|buried|pairs|repeats ...]            the atlas as it comes
#        python audit.py <folder>/male [buried|pairs|repeats ...]                     a body built by prepare.py
import json, os, re, sys
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor
from multiprocessing import get_context
import numpy, trimesh
from scipy.spatial import cKDTree

folder, wanted = sys.argv[1], sys.argv[2:] or ['attachments', 'buried', 'pairs', 'repeats']
stem = folder if os.path.exists(f'{folder}.json') else f'{folder}/atlas'; index = json.load(open(f'{stem}.json')); data = numpy.memmap(f'{stem}.bin', dtype=numpy.uint8, mode='r')
if stem == folder:   # a built body: its layers as the atlas's systems, "Left femur" as "Femur.l"
    for e in index:
        e['system'] = {'skeleton': 'skeletal', 'muscles': 'muscular', 'vessels': 'cardiovascular', 'nerves': 'nervous', 'organs': 'visceral', 'skin': 'regions'}[e['layer']]; e['title'] = e['name']
        if side := re.search(r'\b(left|right) ', e['name'], re.I): e['name'] = e['name'][:side.start()] + e['name'][side.end():] + '.' + side[1][0].lower()
    index = [e for e in index if not re.search(r'cartilage|ligament|capsule|membrane|disc|labrum|meniscus|raphe', e['name'], re.I) or e['system'] != 'skeletal']
IGNORED = re.compile(r'fascia|septum of|intermuscular|sheath|bursa|retinacul|investing|\?')


def mesh_of(entry):
    n, t, o = entry['vertices'], entry['triangles'], entry['offset']
    return numpy.frombuffer(data[o:o + 12 * n].tobytes(), '<f4').reshape(-1, 3).astype(float), numpy.frombuffer(data[o + 12 * n:o + 12 * n + 12 * t].tobytes(), '<u4').reshape(-1, 3)


def samples(entry, spacing):
    points, faces = mesh_of(entry); a, b, c = points[faces[:, 0]], points[faces[:, 1]], points[faces[:, 2]]
    cross = numpy.cross(b - a, c - a); area = numpy.linalg.norm(cross, axis=1) / 2
    count = max(30, int(area.sum() / spacing ** 2)); rng = numpy.random.default_rng(1)
    pick = rng.choice(len(faces), count, p=area / area.sum()); u, v = rng.random((2, count)); flip = u + v > 1; u[flip], v[flip] = 1 - u[flip], 1 - v[flip]
    return a[pick] + u[:, None] * (b - a)[pick] + v[:, None] * (c - a)[pick], cross[pick] / (2 * area[pick, None])


BONES = [e for e in index if e['system'] == 'skeletal' and not re.search(r'cartilage|incisor|canine|molar|cells of|^Sinus', e['name'])]


def buried(entry):
    """how much of a structure lies deeper than 1.5 mm inside a bone, and in which"""
    points, _ = samples(entry, .15); points = points[:6000]; worst = []
    for bone in BONES:
        near = numpy.all((points > numpy.array(bone['min'])) & (points < numpy.array(bone['max'])), axis=1)
        if near.sum() < 3: continue
        inside_box = points[near]; surface, normal = BONE_SAMPLES[bone['name']]
        distance, at = surface.query(inside_box, k=6)
        behind = numpy.einsum('ijk,ijk->ij', inside_box[:, None] - surface.data[at], normal[at]) < 0
        maybe = behind.mean(1) > .8
        deep = maybe & (distance[:, 0] > .15)
        if not deep.any(): continue
        bone_points, bone_faces = mesh_of(bone); solid = trimesh.Trimesh(bone_points, bone_faces, process=True)
        truly = solid.contains(inside_box[deep])
        if truly.any(): worst.append((round(float(distance[deep, 0][truly].max()), 2), round(float(truly.sum() / len(points)), 3), bone['name']))
    return entry['name'], sorted(worst, reverse=True)[:3]


def prepare(bone):
    points, normal = samples(bone, .12); return bone['name'], (cKDTree(points), normal)


if __name__ == '__main__':
    by = defaultdict(list)
    for e in index: by[e['system']].append(e)
    if 'attachments' in wanted:
        muscles = {e['name']: e for e in by['muscular'] if not IGNORED.search(e['name'])}
        plain = lambda n: re.sub(r'\s+', ' ', re.sub(r'[()*]', '', n)).strip()
        lookup = {plain(n): e for n, e in muscles.items()}
        unmatched, far, near = [], [], 0
        for area in by['insertions']:
            found = re.match(r'(.*?)(?:\s*-?\s*\d+)?\.(o|e)?(l|r|\d*[lr])?$', area['name']); name = plain(re.sub(r'\.(o|e)?\d*(l|r)$', '', area['name'])); side = re.search(r'(l|r)$', area['name'].rsplit('.', 1)[-1])
            muscle = lookup.get(f"{name}.{side.group(1)}" if side else name)
            if muscle is None: unmatched.append(area['name']); continue
            gap = cKDTree(mesh_of(muscle)[0]).query(mesh_of(area)[0])[0]
            if numpy.median(gap) > .5: far.append((round(float(numpy.median(gap)), 2), area['name']))
            else: near += 1
        print(f'ATTACHMENTS: {near} areas lie under their muscle, {len(far)} do not, {len(unmatched)} with no muscle of the name')
        print('  far:', sorted(far, reverse=True)[:60]); print('  no muscle:', sorted(set(unmatched))[:80])
        touched = {plain(re.sub(r'\.(o|e)?\d*(l|r)$', '', a['name'])) for a in by['insertions']}
        print('  muscles with no area:', sorted({n[:-2] for n in muscles if n.endswith('.l') and plain(n[:-2]) not in touched}))
    # forked, so the workers see what is read here
    with ProcessPoolExecutor(30, mp_context=get_context('fork')) as pool: BONE_SAMPLES = dict(pool.map(prepare, BONES, chunksize=8))
    if 'buried' in wanted:
        soft = [e for s in ('muscular', 'cardiovascular', 'nervous', 'visceral', 'lymphoid') for e in by[s] if not IGNORED.search(e['name'])]
        with ProcessPoolExecutor(30, mp_context=get_context('fork')) as pool: found = [r for r in pool.map(buried, soft, chunksize=4) if r[1]]
        print(f'BURIED: {len(found)} of {len(soft)} soft structures reach over 1.5 mm into a bone')
        for name, worst in sorted(found, key=lambda r: -r[1][0][0])[:110]: print('  ', name, worst)
    if 'pairs' in wanted:
        names = {e['name']: e for e in index if e['system'] not in ('insertions', 'regions')}
        alone = [n for n in names if n[-2:] in ('.l', '.r') and n[:-1] + ('r' if n[-1] == 'l' else 'l') not in names]
        differ = [(n, round(float(numpy.linalg.norm((numpy.array(e['min']) + e['max'] - (numpy.array(t['min']) + t['max']) * [1, 1, 1]) * [0, .5, .5])), 2)) for n, e in names.items() if n.endswith('.l') and (t := names.get(n[:-1] + 'r'))]
        print('PAIRS: alone', alone); print('  differ', [d for d in sorted(differ, key=lambda d: -d[1]) if d[1] > .5][:40])
        wrong = [n for n, e in names.items() if n.endswith('.l') and e['min'][0] + e['max'][0] < -1 or n.endswith('.r') and e['min'][0] + e['max'][0] > 1]; print('  on the wrong side', wrong)
    if 'repeats' in wanted:
        seen = defaultdict(list)
        for e in index:
            if e['system'] not in ('insertions', 'regions'): seen[tuple(numpy.round(numpy.array(e['min'] + e['max']) / .3).astype(int))].append(e['name'])
        print('REPEATS:', [v for v in seen.values() if len(v) > 1])
