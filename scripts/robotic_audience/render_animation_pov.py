"""Render the participant view from the original installation blend.

blender --background robotic_audience/robotic_audience_installation.blend \
    --python scripts/robotic_audience/render_animation_pov.py
Append -- --preview to inspect rest, raised and clap frames first.
The original blend and cinematic animation are never overwritten.
"""
import hashlib
import json
import shutil
import sys
import time
from pathlib import Path

import bpy
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / 'robotic_audience'
FRAMES = OUT / 'animation_frames_pov'
PREVIEWS = OUT / 'previews' / 'pov'
SOURCE = OUT / 'robotic_audience_installation.blend'
POV_BLEND = OUT / 'robotic_audience_pov.blend'
args = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
preview = '--preview' in args
if not preview:
    assert Path(bpy.data.filepath).resolve() == SOURCE.resolve(), 'Open the original installation blend first.'

s = bpy.data.scenes['SCENE_CINEMATIC']
bpy.context.window.scene = s
s.render.engine = 'BLENDER_EEVEE'
s.eevee.taa_render_samples = 32
s.eevee.shadow_pool_size = '1024'
s.render.resolution_x = 1920
s.render.resolution_y = 1080
s.render.resolution_percentage = 100
s.render.fps = 30
s.render.fps_base = 1
s.render.image_settings.file_format = 'PNG'
s.render.image_settings.color_mode = 'RGB'
s.frame_start = 1
s.frame_end = 360

camera_data = bpy.data.cameras.new('CAM_PARTICIPANT_POV')
camera = bpy.data.objects.new('CAM_PARTICIPANT_POV', camera_data)
s.collection.objects.link(camera)
camera.location = (-0.17, 1.30, 1.60)
target = Vector((0.0, -0.35, 1.34))
camera.rotation_euler = (target - camera.location).to_track_quat('-Z', 'Y').to_euler()
camera_data.type = 'PERSP'
camera_data.lens = 22
camera_data.sensor_width = 36
camera_data.sensor_fit = 'HORIZONTAL'
camera_data.clip_start = 0.03
camera_data.clip_end = 100
camera_data.dof.use_dof = False
s.camera = camera
# The eye point sits inside the anonymous participant's head proxy.
# Keep the lower body/hands and podium for a grounded first-person view.
bpy.data.objects['PARTICIPANT_HEAD'].hide_render = True
bpy.data.objects['PARTICIPANT_HEAD'].hide_set(True)
s['POV_DESCRIPTION'] = 'Static participant eye point behind the podium, facing the audience; 1.60 m eye height.'
s['POV_SOURCE_BLEND'] = SOURCE.name
metadata = {
    'source_blend_sha256': hashlib.sha256(SOURCE.read_bytes()).hexdigest(),
    'source_brief_sha256': hashlib.sha256((ROOT / 'robotic_audience_blender_design_brief.md').read_bytes()).hexdigest(),
    'camera': {
        'name': camera.name,
        'position_m': list(camera.location),
        'target_m': list(target),
        'eye_height_m': 1.60,
        'lens_mm': camera_data.lens,
        'sensor_width_mm': camera_data.sensor_width,
        'motion': 'Static participant eye point',
        'hidden_proxy': 'PARTICIPANT_HEAD',
    },
    'scene': s.name,
    'engine': s.render.engine,
    'render_samples': s.eevee.taa_render_samples,
    'shadow_pool_mb': 1024,
    'resolution': [1920, 1080],
    'fps': 30,
}

destination = PREVIEWS if preview else FRAMES
destination.mkdir(parents=True, exist_ok=True)
if not preview:
    s.frame_set(1)
    s.render.filepath = str(FRAMES / '0001.png')
    bpy.ops.wm.save_as_mainfile(filepath=str(POV_BLEND))
    metadata['pov_blend_sha256'] = hashlib.sha256(POV_BLEND.read_bytes()).hexdigest()
frames = [1, 125, 290] if preview else range(1, 361)
started = time.time()
for frame in frames:
    s.frame_set(frame)
    s.render.filepath = str(destination / f'{frame:04}.png')
    bpy.ops.render.render(write_still=True)
    if not preview and frame == 125:
        shutil.copyfile(destination / f'{frame:04}.png', OUT / 'render_participant_pov.png')
        still_report = OUT / 'validation' / 'still_renders.json'
        stills = json.loads(still_report.read_text()) if still_report.exists() else []
        stills = [item for item in stills if item['file'] != 'render_participant_pov.png']
        stills.append({'file': 'render_participant_pov.png', 'scene': s.name,
                       'camera': camera.name, 'frame': frame, 'resolution': [1920, 1080],
                       'engine': s.render.engine, 'samples': s.eevee.taa_render_samples,
                       'source_sha256': metadata['source_brief_sha256'],
                       'source_blend_sha256': metadata['source_blend_sha256']})
        still_report.write_text(json.dumps(stills, indent=2))
    progress = dict(metadata, frame=frame, range=[1, 360] if not preview else [1, 125, 290],
                    elapsed_s=time.time() - started)
    (destination / 'progress.json').write_text(json.dumps(progress, indent=2))
result = dict(metadata, elapsed_s=time.time() - started, preview=preview)
