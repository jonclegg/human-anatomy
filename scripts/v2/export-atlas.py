# Exports every structure of the Z-Anatomy atlas, with its modifiers applied and exactly where the atlas has it, to one
# binary file of meshes and a JSON index. Labels, reference planes and surface regions are left out; which structures the
# site shows is decided later (scripts/v2/prepare.py).
# Usage: python export-atlas.py <Startup.blend> <output folder>      (Python with the bpy 4.5 package)
import bpy, json, re, sys
import numpy

source, output = sys.argv[1:3]
bpy.ops.wm.open_mainfile(filepath=source, use_scripts=False)

SYSTEMS = {'1: Skeletal system': 'skeletal', '2: Muscular insertions': 'insertions', '3: Joints': 'joints', '4: Muscular system': 'muscular',
           '5: Cardiovascular system': 'cardiovascular', '6: Lymphoid organs': 'lymphoid', '7: Nervous system & Sense organs': 'nervous',
           '8: Visceral systems': 'visceral', '9: Regions of human body': 'regions'}
HELPER = re.compile(r'\.(j|t|i|s|g)(\.\d+)?$|-profile|^Curve|^Text')   # label lines, label texts, folders of the outliner


def show(layer_collection):
    layer_collection.exclude = False
    layer_collection.hide_viewport = False
    layer_collection.collection.hide_viewport = False
    for child in layer_collection.children:
        show(child)


show(bpy.context.view_layer.layer_collection)
systems = {}
for collection in bpy.context.scene.collection.children_recursive:
    if collection.name in SYSTEMS:
        for item in collection.all_objects:
            systems.setdefault(item.name, SYSTEMS[collection.name])
chosen = [item for item in bpy.data.objects if item.type in ('MESH', 'CURVE') and item.name in systems and not HELPER.search(item.name)]
for item in chosen:
    item.hide_viewport = False
bpy.context.view_layer.update()
graph = bpy.context.evaluated_depsgraph_get()

index, offset, empty = [], 0, []
with open(f'{output}/atlas.bin', 'wb') as file:
    for item in chosen:
        evaluated = item.evaluated_get(graph)
        mesh = evaluated.to_mesh()
        if mesh is None or len(mesh.polygons) == 0:
            empty.append(item.name)
            continue
        mesh.calc_loop_triangles()
        points = numpy.empty(3 * len(mesh.vertices), dtype=numpy.float64)
        mesh.vertices.foreach_get('co', points)
        matrix = numpy.array(evaluated.matrix_world)
        points = points.reshape(-1, 3) @ matrix[:3, :3].T + matrix[:3, 3]
        triangles = numpy.empty(3 * len(mesh.loop_triangles), dtype=numpy.int32)
        mesh.loop_triangles.foreach_get('vertices', triangles)
        slots = numpy.empty(len(mesh.loop_triangles), dtype=numpy.int32)
        mesh.loop_triangles.foreach_get('material_index', slots)
        if numpy.linalg.det(matrix[:3, :3]) < 0:
            triangles = triangles.reshape(-1, 3)[:, ::-1].reshape(-1)
        points = numpy.stack([points[:, 0], points[:, 2], -points[:, 1]], axis=1) * 100   # Blender metres, z up -> centimetres, y up, front +z
        material = [slot.name if slot else None for slot in mesh.materials]
        file.write(points.astype('<f4').tobytes())
        file.write(triangles.astype('<u4').tobytes())
        file.write(slots.astype('<u4').tobytes())   # the material of each triangle: the atlas marks tendon on muscle and cartilage on bone
        index.append({'name': item.name, 'system': systems[item.name], 'type': item.type, 'parent': item.parent.name if item.parent else None,
                      'collections': [c.name for c in item.users_collection], 'materials': material, 'offset': offset,
                      'vertices': len(points), 'triangles': len(triangles) // 3, 'min': points.min(0).round(3).tolist(), 'max': points.max(0).round(3).tolist()})
        offset += points.size * 4 + triangles.size * 4 + slots.size * 4
        evaluated.to_mesh_clear()
json.dump(index, open(f'{output}/atlas.json', 'w'))
json.dump(empty, open(f'{output}/atlas-empty.json', 'w'))
print('exported', len(index), 'structures', sum(entry['triangles'] for entry in index), 'triangles;', len(empty), 'with no surface')
