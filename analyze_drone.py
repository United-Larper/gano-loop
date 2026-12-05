import bpy
import json
import sys

bpy.ops.import_scene.gltf(filepath=sys.argv[-1])
report = []
for obj in [o for o in bpy.context.scene.objects if o.type == 'MESH']:
    mesh = obj.data
    parent = list(range(len(mesh.vertices)))

    def root(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i

    for edge in mesh.edges:
        a, b = edge.vertices
        parent[root(b)] = root(a)
    groups = {}
    for vertex in mesh.vertices:
        groups.setdefault(root(vertex.index), []).append(obj.matrix_world @ vertex.co)
    components = []
    for points in groups.values():
        lo = [min(p[i] for p in points) for i in range(3)]
        hi = [max(p[i] for p in points) for i in range(3)]
        components.append({'vertices': len(points), 'center': [round((a+b)/2, 4) for a,b in zip(lo,hi)], 'extent': [round(b-a, 4) for a,b in zip(lo,hi)]})
    components.sort(key=lambda c: c['vertices'], reverse=True)
    report.append({'object': obj.name, 'vertices': len(mesh.vertices), 'faces': len(mesh.polygons), 'components': components[:30], 'component_count': len(groups)})
print('DRONE_REPORT=' + json.dumps(report))
