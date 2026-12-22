# BodyParts3D v4.0 (CC BY-SA 2.1 Japan), read into the build's mesh store. The atlas is a remodelling of the same man in the
# same frame, so a structure the atlas lacks goes in with a shift alone (see FILLS in prepare.py). Points: centimetres, +x the body's
# left, +y up, +z the front. Usage: python bodyparts3d.py <models/human folder> <out folder>
import glob, os, re, sys
from concurrent.futures import ProcessPoolExecutor
import numpy
from store import write


def read(path):
    head = open(path, encoding='utf8').read(2048); points, triangles = [], []
    name = re.search(r'# English name : (\S.*)', head); identifier = re.search(r'# File ID : (.*)', head)
    for line in open(path, encoding='utf8'):
        if line.startswith('v '): points.append([float(value) for value in line.split()[1:4]])
        elif line.startswith('f '):
            corners = [int(corner.split('/')[0]) - 1 for corner in line.split()[1:]]
            triangles += [(corners[0], corners[k], corners[k + 1]) for k in range(1, len(corners) - 1)]
    if not triangles: return None
    x, y, z = numpy.array(points).T; name = name[1].strip() if name else os.path.basename(path)[:-4].split(' - ')[1]
    return {'name': name[0].upper() + name[1:], 'id': identifier[1].strip() if identifier else os.path.basename(path).split(' ')[0], 'folder': path.split('/')[-3]}, numpy.stack([x, z, -y], 1) / 10, numpy.array(triangles), numpy.zeros(len(triangles))


if __name__ == '__main__':
    source, out = sys.argv[1:]
    paths = sorted(glob.glob(f'{source}/*/BodyParts3D (OBJ)/*.obj'))
    with ProcessPoolExecutor() as pool: found = [item for item in pool.map(read, paths, chunksize=8) if item]
    seen, kept = set(), []
    for item in found:
        key = (item[0]['name'], tuple(item[1].min(0)), tuple(item[1].max(0)))
        if key not in seen: seen.add(key); kept.append(item)
    write(f'{out}/bodyparts3d', kept); print(f'{len(kept)} structures of {len(paths)} files')
