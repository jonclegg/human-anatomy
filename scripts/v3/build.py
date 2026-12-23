# Builds version 3's bodies: python scripts/v3/build.py <output folder> [--only regex] [--modules a,b] [--sex male|female] [--coarse]
# Writes <folder>/<sex>.bin and .json (store.py's format). --only and --modules build a few parts for a quick look.
import argparse, importlib, os, re, sys, time, traceback
from multiprocessing import get_context
import numpy
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'v2'))
import shapes, female
from body import Body
from store import write

# in this order: later modules lie against the parts of earlier ones
MODULES = ['skull', 'trunkbones', 'armbones', 'legbones', 'ligaments', 'brain', 'senses', 'throat', 'heart', 'chest', 'abdomen', 'pelvis', 'trunkmuscles', 'headmuscles', 'armmuscles', 'legmuscles', 'arteries', 'veins', 'nerves', 'lymph']
_jobs, _hers = [], False   # _hers: carry every part to her proportions (female.py)


def _work(k):
    part, coarse = _jobs[k]; start = time.time()
    try:
        points, faces = shapes.whole(*shapes.mesh(part['shape'], part['voxel'] * coarse))
        if part['smooth']: points = shapes.smooth(points, faces, part['smooth'])
        tone = part['shape'].tone; marks = tone(points[faces].mean(1)).astype(numpy.uint32) if tone else numpy.zeros(len(faces), numpy.uint32)
        if _hers: points = female.carry(points)
        return k, points.astype(numpy.float32), faces.astype(numpy.uint32), marks, time.time() - start, None
    except Exception: return k, None, None, None, time.time() - start, traceback.format_exc(limit=4)


def load(modules=None):
    body = Body()
    for name in MODULES:
        if not os.path.exists(os.path.join(os.path.dirname(os.path.abspath(__file__)), f'{name}.py')): continue
        if modules and name not in modules: continue
        importlib.import_module(name).add(body)
    return body


def meshes(parts, coarse=1.0, workers=None):
    """[(part, points, triangles, marks)]; a part whose twin is asked for too is meshed once and mirrored"""
    global _jobs
    by = {p['name']: p for p in parts}; first = [p for p in parts if p.get('twin') not in by]; _jobs = [(p, coarse) for p in first]; done, failed = {}, []
    with get_context('fork').Pool(workers or os.cpu_count()) as pool:
        for k, points, faces, marks, seconds, error in pool.imap_unordered(_work, sorted(range(len(first)), key=lambda k: -numpy.prod((first[k]['shape'].hi - first[k]['shape'].lo).clip(0.1)) / first[k]['voxel'] ** 3)):
            if error: failed.append((first[k]['name'], error)); continue
            if seconds > 20: print(f"  slow: {first[k]['name']} {seconds:.0f} s")
            done[first[k]['name']] = (points, faces, marks)
    for name, error in failed: print(f'FAILED {name}: {error.strip().splitlines()[-1]}\n{error if len(failed) < 4 else ""}')
    out = []
    for p in parts:
        if p['name'] in done: out.append((p, *done[p['name']]))
        elif p.get('twin') in done: points, faces, marks = done[p['twin']]; out.append((p, points * numpy.float32([-1, 1, 1]), faces[:, ::-1], marks))
    return out, failed


if __name__ == '__main__':
    ask = argparse.ArgumentParser(); ask.add_argument('out'); ask.add_argument('--only'); ask.add_argument('--modules'); ask.add_argument('--sex', default='male'); ask.add_argument('--coarse', type=float, default=1.0); ask.add_argument('--workers', type=int)
    a = ask.parse_args(); _hers = a.sex == 'female'; start = time.time(); body = load(a.modules and a.modules.split(','))
    parts = [p for p in body.parts.values() if p['only'] in (None, a.sex) and (not a.only or re.search(a.only, p['name'], re.I))]; print(f'{len(parts)} of {len(body.parts)} parts, read in {time.time() - start:.0f} s')
    built, failed = meshes(parts, a.coarse, a.workers); os.makedirs(a.out, exist_ok=True)
    write(os.path.join(a.out, a.sex), [({**{k: p[k] for k in ('name', 'layer', 'group')}, 'own': p['only'] is not None}, points, faces, marks) for p, points, faces, marks in built])
    print(f'{len(built)} parts, {sum(len(b[2]) for b in built)} triangles, {time.time() - start:.0f} s, {len(failed)} failed')
    if failed: sys.exit(1)
