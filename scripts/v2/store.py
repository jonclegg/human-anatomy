# Reads and writes the build's own mesh format: <name>.bin (per structure: float32 points, uint32 triangles, uint32 per
# triangle) and <name>.json (its index). Points are centimetres: +x the body's left, +y up, +z the front.
import json
import numpy


class Store:
    def __init__(self, path):
        self.index = json.load(open(f'{path}.json'))
        self.data = numpy.memmap(f'{path}.bin', dtype=numpy.uint8, mode='r')

    def mesh(self, entry):
        points, triangles, offset = entry['vertices'], entry['triangles'], entry['offset']
        take = lambda start, count, kind: numpy.frombuffer(self.data[start:start + 4 * count].tobytes(), kind)
        return (take(offset, 3 * points, '<f4').reshape(-1, 3).astype(numpy.float64),
                take(offset + 12 * points, 3 * triangles, '<u4').reshape(-1, 3).astype(numpy.int64),
                take(offset + 12 * (points + triangles), triangles, '<u4').astype(numpy.int64))


def write(path, structures):
    """structures: [(fields, points, triangles, per triangle)]"""
    index, offset = [], 0
    with open(f'{path}.bin', 'wb') as file:
        for fields, points, triangles, marks in structures:
            file.write(points.astype('<f4').tobytes()); file.write(triangles.astype('<u4').tobytes()); file.write(marks.astype('<u4').tobytes())
            index.append({**fields, 'offset': offset, 'vertices': len(points), 'triangles': len(triangles),
                          'min': points.min(0).round(3).tolist(), 'max': points.max(0).round(3).tolist()})
            offset += 12 * len(points) + 16 * len(triangles)
    json.dump(index, open(f'{path}.json', 'w'))
