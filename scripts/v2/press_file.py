# Clears bone in a body that build-female.mjs has written out in the build's mesh format, in place: only points move.
# Vessels, nerves and lymph nodes go through press.py. What fills the pelvis is wide, so it is eased off the bone as a
# whole, with what hangs on it. Her muscles stay as they are: a muscle of hers that dips into a bone is his, bent with her,
# and lies among others bent the same way; pressed out alone it would come through its neighbours.
# Usage: python press_file.py <path of its .bin/.json, without the ending>
import re, sys
import numpy
from press import NOT_BONE, Bones, press_out
from store import Store, write

EASED = [  # the structure, the way it goes, how far round the place the movement reaches (cm), and what goes with it
    ('Sigmoid colon', (0, 0, 1), 2.5, r'^Sigmoid (colon|arteries|veins)$|^Rectum$|sigmoid nodes'),
    ('Left cardinal ligament of uterus', (-1, 0, 0), 1.2, r'^Left cardinal ligament'), ('Right cardinal ligament of uterus', (1, 0, 0), 1.2, r'^Right cardinal ligament'),
]


def ease(body, name, way, reach, along):
    way = numpy.array(way, float); points = body[name][1]
    bones = Bones(body, [bone for bone, item in body.items() if item[0]['layer'] == 'skeleton' and not NOT_BONE.search(bone) and (item[1].min(0) < points.max(0) + 1).all() and (item[1].max(0) > points.min(0) - 1).all()])
    moving = [other for other in body if re.search(along, other, re.I)]; start = bones.depth(points)[0].max()
    for _ in range(200):
        points = body[name][1]; depth, _ = bones.depth(points); worst = numpy.argmax(depth); place = points[worst].copy()
        if depth[worst] < .1: break
        for other in moving:
            fields, at, *rest = body[other]; body[other] = (fields, at + way * .1 * numpy.exp(-((at - place) ** 2).sum(1) / reach ** 2)[:, None], *rest)
    return f'{name}: {start:.2f} cm in bone, eased to {bones.depth(body[name][1])[0].max():.2f}'


stem = sys.argv[1]; store = Store(stem)
body = {entry['name']: ({key: entry[key] for key in ('name', 'layer', 'group')}, *store.mesh(entry)) for entry in store.index}
if len(body) != len(store.index): raise SystemExit('two structures share a name')
notes = []; press_out(body, notes, ('vessels', 'nerves'), r'nodes?$|broad ligament|ovary$')
notes += [ease(body, *one) for one in EASED]
write(stem, list(body.values()))
for note in notes: print(note)
