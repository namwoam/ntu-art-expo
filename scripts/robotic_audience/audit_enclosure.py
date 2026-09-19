"""Read-only native-scene evidence for the open audience-side corner.

Run against robotic_audience_installation.blend. The MCP CLI may open a copy,
so provenance hashes use the known source path, never bpy.data.filepath.
"""
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path

import bpy
from mathutils.bvhtree import BVHTree

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / 'robotic_audience'
SOURCE = OUT / 'robotic_audience_installation.blend'
source_hash = hashlib.sha256(SOURCE.read_bytes()).hexdigest()
original_scene = bpy.context.window.scene
original_frames = {scene.name: scene.frame_current for scene in bpy.data.scenes}
scene = bpy.data.scenes['SCENE_INSTALLATION_3']
bpy.context.window.scene = scene
scene.frame_set(125)
bpy.context.view_layer.update()


def visible(obj, current_scene=scene):
    return not obj.hide_render and obj.visible_get(view_layer=current_scene.view_layers[0])


def evaluated_mesh(obj, depsgraph):
    evaluated = obj.evaluated_get(depsgraph)
    mesh = evaluated.to_mesh()
    vertices = [evaluated.matrix_world @ vertex.co for vertex in mesh.vertices]
    polygons = [list(face.vertices) for face in mesh.polygons]
    evaluated.to_mesh_clear()
    lo = [min(vertex[axis] for vertex in vertices) for axis in range(3)]
    hi = [max(vertex[axis] for vertex in vertices) for axis in range(3)]
    return lo, hi, vertices, polygons


def near(actual, expected):
    return all(abs(a - b) < 1e-5 for a, b in zip(actual, expected))


def broad_overlap(a, b):
    return all(a[0][i] < b[1][i] - 1e-5 and b[0][i] < a[1][i] - 1e-5 for i in range(3))


expected = {
    'ROOM_WALL_NEG_X': ((-1.525, .75, 1.5), (.05, 1.5, 3.0)),
    'ROOM_WALL_POS_Y': ((0, 1.525, 1.5), (3.0, .05, 3.0)),
}
depsgraph = bpy.context.evaluated_depsgraph_get()
panels = {}
for name, (location, dimensions) in expected.items():
    obj = bpy.data.objects[name]
    assert visible(obj), name
    assert near(obj.matrix_world.translation, location), (name, list(obj.matrix_world.translation))
    assert near(obj.dimensions, dimensions), (name, list(obj.dimensions))
    geometry = evaluated_mesh(obj, depsgraph)
    panels[name] = {
        'center_m': list(obj.matrix_world.translation),
        'dimensions_m': list(obj.dimensions),
        'evaluated_bounds_m': geometry[:2],
        'materials': [material.name for material in obj.data.materials],
    }

right_wall = evaluated_mesh(bpy.data.objects['ROOM_WALL_POS_X'], depsgraph)
assert abs(right_wall[0][0] - 1.5) < 1e-5
assert near([right_wall[0][1], right_wall[1][1], right_wall[0][2], right_wall[1][2]], [-1.5, 1.5, 0, 3])
panels['ROOM_WALL_POS_X'] = {
    'center_m': list(bpy.data.objects['ROOM_WALL_POS_X'].matrix_world.translation),
    'dimensions_m': list(bpy.data.objects['ROOM_WALL_POS_X'].dimensions),
    'evaluated_bounds_m': right_wall[:2],
    'materials': [material.name for material in bpy.data.objects['ROOM_WALL_POS_X'].data.materials],
}
for name in panels:
    transmissions = {
        material.name: material.node_tree.nodes['Principled BSDF'].inputs['Transmission Weight'].default_value
        for material in bpy.data.objects[name].data.materials
    }
    assert all(abs(value) < 1e-6 for value in transmissions.values()), (name, transmissions)
    panels[name]['material_transmission_weights'] = transmissions

back = bpy.data.objects['ROOM_WALL_POS_Y']
assert back.data.materials[back.data.polygons[2].material_index].name == 'MAT_ART_CHARCOAL'
assert back.data.materials[back.data.polygons[4].material_index].name == 'MAT_WHITE_EXTERIOR_PANEL'
opaque = bpy.data.objects['ROOM_WALL_NEG_X']
assert opaque.data.materials[opaque.data.polygons[3].material_index].name == 'MAT_ART_CHARCOAL'
assert opaque.data.materials[opaque.data.polygons[5].material_index].name == 'MAT_WHITE_EXTERIOR_PANEL'
assert bpy.data.objects.get('ENCLOSURE_OPAQUE_LEFT_REAR') is None
retired_prefixes = ('ENCLOSURE_CLEAR_', 'ENCLOSURE_RETURN_')
remaining_glass_frame_objects = [obj.name for obj in bpy.data.objects
                                 if obj.name.removeprefix('RED_').startswith(retired_prefixes)]
assert not remaining_glass_frame_objects, remaining_glass_frame_objects
scene_checks = {}
for scene_name in ['SCENE_CINEMATIC', 'SCENE_RESISTANCE_RED', 'SCENE_PRESENTATION_CUTAWAY',
                   'SCENE_INSTALLATION_3', 'SCENE_ACCESSIBLE_4', 'SCENE_INSTALLATION_6',
                   'SCENE_ROBOT_MASTER']:
    current_scene = bpy.data.scenes[scene_name]
    bpy.context.window.scene = current_scene
    bpy.context.view_layer.update()
    visible_glass = [obj.name for obj in current_scene.objects if visible(obj, current_scene)
                     and (obj.name.removeprefix('RED_').startswith(retired_prefixes)
                          or (obj.type in {'MESH', 'CURVE'} and any(
                              slot.material and slot.material.name == 'MAT_CLEAR_POLYCARBONATE'
                              for slot in obj.material_slots)))]
    scene_checks[scene_name] = {'visible_glass_or_support_frames': visible_glass}
    assert not visible_glass, (scene_name, visible_glass)
bpy.context.window.scene = scene
bpy.context.view_layer.update()
depsgraph = bpy.context.evaluated_depsgraph_get()

roots = [obj for obj in scene.objects if obj.get('MASTER') == 'ROBOT_AUDIENCE_MASTER' and visible(obj)]
assert len(roots) == 3
left_inner_x = panels['ROOM_WALL_NEG_X']['evaluated_bounds_m'][1][0]
entrance_y = right_wall[0][1]
entry_width = right_wall[0][0] - left_inner_x
left_open_length = panels['ROOM_WALL_NEG_X']['evaluated_bounds_m'][0][1] - entrance_y
assert abs(left_inner_x + 1.5) < 1e-5
assert abs(entrance_y + 1.5) < 1e-5
assert abs(entry_width - 3.0) < 1e-5, entry_width
assert abs(left_open_length - 1.5) < 1e-5, left_open_length

# These enclosure meshes are fixed. Check all visible audience parts, including
# stationary gowns, chair supports and ballast, at representative poses. The
# separate motion_clearance.json sweeps rigid arms against all fixed obstacles.
boundary_names = set(expected) | {'ROOM_WALL_POS_X'}
boundaries = [bpy.data.objects[name] for name in sorted(boundary_names)]
assert all(visible(obj) for obj in boundaries)
obstacles = {obj.name: evaluated_mesh(obj, depsgraph) for obj in boundaries}
prefixes = tuple(root.name + '__' for root in roots)
audience = [obj for obj in scene.objects if obj.type in {'MESH', 'CURVE'}
            and obj.name.startswith(prefixes) and visible(obj)]
frames = [1, 125, 185, 290, 360]
events = []
trees = {}
minimum_audience_y = float('inf')
tested_broad_pairs = 0
for frame in frames:
    scene.frame_set(frame)
    bpy.context.view_layer.update()
    depsgraph = bpy.context.evaluated_depsgraph_get()
    for obj in audience:
        geometry = evaluated_mesh(obj, depsgraph)
        minimum_audience_y = min(minimum_audience_y, geometry[0][1])
        for name, obstacle in obstacles.items():
            if not broad_overlap(geometry, obstacle):
                continue
            tested_broad_pairs += 1
            if name not in trees:
                trees[name] = BVHTree.FromPolygons(obstacle[2], obstacle[3])
            intersections = BVHTree.FromPolygons(geometry[2], geometry[3]).overlap(trees[name])
            if intersections:
                events.append({'frame': frame, 'audience_object': obj.name,
                               'enclosure_object': name, 'triangle_pairs': len(intersections)})

report = {
    'created_utc': datetime.now(timezone.utc).isoformat(),
    'source_blend_sha256': source_hash,
    'source_brief_sha256': hashlib.sha256((ROOT / 'robotic_audience_blender_design_brief.md').read_bytes()).hexdigest(),
    'scene': scene.name,
    'panels': panels,
    'transparent_L_and_support_frames_removed': True,
    'remaining_glass_frame_objects': remaining_glass_frame_objects,
    'render_scene_checks': scene_checks,
    'audience_root_positions_m': {obj.name: list(obj.matrix_world.translation) for obj in roots},
    'entrance': {
        'side': '-Y, full width',
        'design_boundary_y_m': entrance_y,
        'nominal_width_m': 3.0,
        'left_design_boundary_x_m': left_inner_x,
        'right_wall_inner_x_m': right_wall[0][0],
        'open_boundary_width_m': entry_width,
        'left_side_open_length_m': left_open_length,
        'note': 'The full front boundary and adjacent left half are open; dimensions describe the enclosure boundary, not a certified route through audience footprints.',
    },
    'audience_enclosure_intersections': {
        'sampled_frames': frames,
        'audience_mesh_curve_objects': len(audience),
        'enclosure_objects': sorted(obstacles),
        'broad_phase_pairs_needing_triangle_checks': tested_broad_pairs,
        'intersection_events': events,
        'minimum_audience_y_m': minimum_audience_y,
        'minimum_distance_to_negative_y_design_boundary_m': minimum_audience_y - entrance_y,
        'moving_rigid_sweep_report': 'motion_clearance.json',
    },
    'limits': [
        'Five sampled poses for all audience geometry; the separate rigid-arm report samples the motion more densely.',
        'The -Y distance is measured to the open design boundary at Y=-1.5 m; the floor slab extends beyond this boundary.',
        'Triangle intersections and digital clearances do not certify construction, continuous motion or public access.',
    ],
    'passed': not events,
}
assert hashlib.sha256(SOURCE.read_bytes()).hexdigest() == source_hash, 'Source changed during audit.'
for current_scene in bpy.data.scenes:
    current_scene.frame_set(original_frames[current_scene.name])
bpy.context.window.scene = original_scene
bpy.context.view_layer.update()
(OUT / 'validation' / 'enclosure_position.json').write_text(json.dumps(report, indent=2))
assert not events, events
result = {'passed': True, 'entrance_open_boundary_width_m': entry_width,
          'left_side_open_length_m': left_open_length,
          'glass_and_support_frames_removed': True,
          'audience_objects': len(audience), 'sampled_frames': frames,
          'minimum_negative_y_design_boundary_distance_m': minimum_audience_y - entrance_y,
          'intersection_events': events, 'source_blend_sha256': source_hash}
