"""Audit the saved participant camera without rendering or saving either blend.

Run after regenerating robotic_audience_pov.blend:
    blender --background --python-exit-code 1 \
        --python scripts/robotic_audience/audit_pov_camera.py

The script opens the actual source and POV files in this Blender process and
overwrites only validation/pov_camera.json. Run it in a background process to
avoid replacing an interactive Blender session. Image review is separate.
"""
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path

import bpy
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / 'robotic_audience'
SOURCE = OUT / 'robotic_audience_installation.blend'
POV = OUT / 'robotic_audience_pov.blend'
BRIEF = ROOT / 'robotic_audience_blender_design_brief.md'
REPORT = OUT / 'validation/pov_camera.json'
ROBOTS = ['ROBOT_PRIMARY_A01', 'ROBOT_PRIMARY_A02', 'ROBOT_PRIMARY_B01']
POSITION = Vector((-0.17, 1.30, 1.60))
TARGET = Vector((0.0, -0.35, 1.34))


def file_hash(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True).encode()).hexdigest()


def action_record(action):
    curves = []
    for layer in action.layers:
        for strip in layer.strips:
            for bag in strip.channelbags:
                for curve in bag.fcurves:
                    curves.append({
                        'layer': layer.name,
                        'slot_handle': bag.slot_handle,
                        'path': curve.data_path,
                        'index': curve.array_index,
                        'extrapolation': curve.extrapolation,
                        'keys': [
                            (list(key.co), list(key.handle_left), list(key.handle_right),
                             key.interpolation, key.handle_left_type, key.handle_right_type)
                            for key in curve.keyframe_points
                        ],
                        'modifier_types': [modifier.type for modifier in curve.modifiers],
                    })
    return digest(curves)


def animation_snapshot():
    actions = {action.name: action_record(action) for action in bpy.data.actions}
    action_usage = {
        action.name: {'users': action.users, 'fake_user': action.use_fake_user}
        for action in bpy.data.actions
    }
    bindings = {}
    for obj in bpy.data.objects:
        for suffix, owner in [('', obj), (':data', obj.data)]:
            animation = getattr(owner, 'animation_data', None)
            if animation:
                bindings[obj.name + suffix] = {
                    'action': animation.action.name if animation.action else None,
                    'slot_handle': animation.action_slot_handle,
                    'nla': [
                        (track.name, track.mute, [
                            (strip.name, strip.action.name if strip.action else None,
                             strip.frame_start, strip.frame_end,
                             strip.action_frame_start, strip.action_frame_end,
                             strip.scale, strip.repeat, strip.blend_type,
                             strip.influence, strip.mute)
                            for strip in track.strips
                        ])
                        for track in animation.nla_tracks
                    ],
                }
    return {'actions': actions, 'action_usage': action_usage, 'bindings': bindings}


def compare_actions(original, actual):
    # Blender may drop zero-user datablocks when saving the POV copy. An action
    # retained through a fake user is intentional, even without a live binding.
    missing = sorted(original['actions'].keys() - actual['actions'].keys())
    removed_unused = [
        name for name in missing
        if original['action_usage'][name]['users'] == 0
        and not original['action_usage'][name]['fake_user']
    ]
    expected = {name: record for name, record in original['actions'].items()
                if name not in removed_unused}
    return {
        'action_count': len(actual['actions']),
        'source_action_count': len(original['actions']),
        'comparison_policy': 'Only missing source actions with zero users and no fake user may be omitted; all other actions must retain identical keyframe and handle records.',
        'exact_action_inventory_match': original['actions'] == actual['actions'],
        'all_action_keyframes_and_handles_match_source': expected == actual['actions'],
        'removed_unused_actions': [
            dict(name=name, sha256=original['actions'][name],
                 source_users=original['action_usage'][name]['users'],
                 source_fake_user=original['action_usage'][name]['fake_user'])
            for name in removed_unused
        ],
        'missing_required_actions': [name for name in missing if name not in removed_unused],
        'unexpected_actions': sorted(actual['actions'].keys() - original['actions'].keys()),
        'changed_actions': sorted(
            name for name in original['actions'].keys() & actual['actions'].keys()
            if original['actions'][name] != actual['actions'][name]
        ),
        'source_action_records_sha256': digest(original['actions']),
        'source_preserved_action_records_sha256': digest(expected),
        'pov_action_records_sha256': digest(actual['actions']),
    }


def hand_framing(scene, camera):
    framing = {}
    for frame, sides in [(125, ['R']), (290, ['R', 'L'])]:
        scene.frame_set(frame)
        depsgraph = bpy.context.evaluated_depsgraph_get()
        bounds = {}
        for robot in ROBOTS:
            for side in sides:
                prefix = robot + '__GLOVE_' + side + '_'
                parts = [obj for obj in scene.objects
                         if obj.name.startswith(prefix) and obj.type == 'MESH']
                points = []
                for obj in parts:
                    evaluated = obj.evaluated_get(depsgraph)
                    points.extend(
                        world_to_camera_view(scene, camera,
                                             evaluated.matrix_world @ Vector(corner))
                        for corner in evaluated.bound_box
                    )
                if not points:
                    raise RuntimeError('No glove mesh found: ' + prefix)
                lower = [min(point[axis] for point in points) for axis in range(3)]
                upper = [max(point[axis] for point in points) for axis in range(3)]
                bounds[robot + '_' + side] = {
                    'mesh_parts': len(parts),
                    'normalized_image_min': lower[:2],
                    'normalized_image_max': upper[:2],
                    'min_depth_m': lower[2],
                    'fully_in_frame': (lower[0] >= 0 and upper[0] <= 1
                                       and lower[1] >= 0 and upper[1] <= 1
                                       and lower[2] > 0),
                }
        framing[str(frame)] = bounds
    return framing


def main():
    # Hash explicit deliverable paths, never a temporary MCP snapshot filepath.
    initial_hashes = {path.name: file_hash(path) for path in [SOURCE, POV, BRIEF]}
    bpy.ops.wm.open_mainfile(filepath=str(SOURCE), load_ui=False)
    original = animation_snapshot()
    bpy.ops.wm.open_mainfile(filepath=str(POV), load_ui=False)
    actual = animation_snapshot()

    scene = bpy.data.scenes['SCENE_CINEMATIC']
    bpy.context.window.scene = scene
    camera = scene.camera
    if camera is None:
        raise RuntimeError('SCENE_CINEMATIC has no active camera.')
    matrices = []
    for frame in range(1, 361):
        scene.frame_set(frame)
        evaluated = camera.evaluated_get(bpy.context.evaluated_depsgraph_get())
        matrices.append([list(row) for row in evaluated.matrix_world])
    static = all(matrix == matrices[0] for matrix in matrices)
    settings = {
        'frames': [scene.frame_start, scene.frame_end],
        'fps': scene.render.fps / scene.render.fps_base,
        'resolution': [scene.render.resolution_x, scene.render.resolution_y],
        'resolution_percent': scene.render.resolution_percentage,
        'engine': scene.render.engine,
        'samples': scene.eevee.taa_render_samples,
    }
    position = camera.matrix_world.translation
    direction = (camera.matrix_world.to_quaternion() @ Vector((0, 0, -1))).normalized()
    target_aligned = direction.dot((TARGET - position).normalized()) > 1 - 1e-6
    camera_info = {
        'name': camera.name,
        'position_m': list(position),
        'target_m': list(TARGET),
        'target_aligned': target_aligned,
        'lens_mm': camera.data.lens,
        'sensor_width_mm': camera.data.sensor_width,
        'static_all_360_frames': static,
        'no_constraints': len(camera.constraints) == 0,
        'no_parent': camera.parent is None,
        'no_camera_animation': camera.animation_data is None and camera.data.animation_data is None,
        'dof_enabled': camera.data.dof.use_dof,
    }
    framing = hand_framing(scene, camera)
    preservation = compare_actions(original, actual)
    preservation.update({
        'animation_binding_count': len(actual['bindings']),
        'all_action_and_nla_bindings_match_source': original['bindings'] == actual['bindings'],
        'source_binding_records_sha256': digest(original['bindings']),
        'pov_binding_records_sha256': digest(actual['bindings']),
    })
    head_hidden = bpy.data.objects['PARTICIPANT_HEAD'].hide_render
    unchanged = initial_hashes == {path.name: file_hash(path) for path in [SOURCE, POV, BRIEF]}
    checks = {
        'expected_camera': camera.name == 'CAM_PARTICIPANT_POV',
        'expected_eye_position': (position - POSITION).length < 1e-6,
        'expected_target_direction': target_aligned,
        'perspective_22mm': camera.data.type == 'PERSP' and abs(camera.data.lens - 22) < 1e-6,
        'sensor_36mm_horizontal': abs(camera.data.sensor_width - 36) < 1e-6 and camera.data.sensor_fit == 'HORIZONTAL',
        'static_camera': static and camera_info['no_constraints'] and camera_info['no_parent'] and camera_info['no_camera_animation'],
        'depth_of_field_disabled': not camera_info['dof_enabled'],
        'frames_1_to_360': settings['frames'] == [1, 360],
        'fps_30': settings['fps'] == 30,
        'resolution_1080p': settings['resolution'] == [1920, 1080] and settings['resolution_percent'] == 100,
        'eevee_32_samples': settings['engine'] == 'BLENDER_EEVEE' and settings['samples'] == 32,
        'source_action_keys_preserved': preservation['all_action_keyframes_and_handles_match_source'],
        'source_animation_bindings_preserved': preservation['all_action_and_nla_bindings_match_source'],
        'raised_and_clapping_hands_inside_image': all(hand['fully_in_frame'] for frame in framing.values() for hand in frame.values()),
        'participant_head_hidden': head_hidden,
        'input_files_unchanged': unchanged,
    }
    report = {
        'created_utc': datetime.now(timezone.utc).isoformat(),
        'source_blend_sha256': initial_hashes[SOURCE.name],
        'pov_blend_sha256': initial_hashes[POV.name],
        'source_brief_sha256': initial_hashes[BRIEF.name],
        'scope': 'Read-only native-scene audit; projected bounds do not test occlusion. Image and encoded-video review are separate.',
        'verified': all(checks.values()),
        'checks': checks,
        'camera': camera_info,
        'render_settings': settings,
        'animation_preservation': preservation,
        'participant_head_hidden_render': head_hidden,
        'framing': framing,
        'visual_review': [],
        'visual_review_status': 'Not performed by this script.',
    }
    REPORT.parent.mkdir(parents=True, exist_ok=True)
    REPORT.write_text(json.dumps(report, indent=2) + '\n')
    result = {'report': str(REPORT), 'verified': report['verified'],
              'failed_checks': [name for name, passed in checks.items() if not passed]}
    print(json.dumps(result, indent=2))
    if not report['verified']:
        raise RuntimeError('POV camera audit failed: ' + ', '.join(result['failed_checks']))
    return result


if __name__ == '__main__':
    result = main()
