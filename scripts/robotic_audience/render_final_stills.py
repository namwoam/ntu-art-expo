"""Render the approved installation views from the saved native scene."""
import bpy, json, time, hashlib, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / 'robotic_audience'
jobs = [
    ('render_presentation_cutaway.png', 'SCENE_PRESENTATION_CUTAWAY', None, 1600, 1600, 125),
    ('render_installation_3.png', 'SCENE_CINEMATIC', None, 2400, 1350, 125),
    ('render_resistance_red.png', 'SCENE_RESISTANCE_RED', None, 2400, 1350, 185),
    ('render_accessible_4.png', 'SCENE_ACCESSIBLE_4', None, 1920, 1080, 125),
    ('render_installation_6.png', 'SCENE_INSTALLATION_6', None, 1920, 1080, 125),
    ('render_mechanism_closeup.png', 'SCENE_CINEMATIC', 'CAM_MECHANISM_CLOSEUP', 1920, 1080, 125),
]
selected = globals().get('RENDER_NAMES')
if selected is None and '--' in sys.argv:
    selected = sys.argv[sys.argv.index('--')+1:]
report_path = OUT/'validation/still_renders.json'
report = json.loads(report_path.read_text()) if report_path.exists() else []
for filename, scene, camera, width, height, frame in jobs:
    if selected and filename not in selected:
        continue
    s = bpy.data.scenes[scene]
    bpy.context.window.scene = s
    original_camera = s.camera
    if camera:
        s.camera = bpy.data.objects[camera]
    s.frame_set(frame)
    s.render.engine = 'CYCLES'
    s.cycles.samples = 96
    s.cycles.use_denoising = True
    s.render.resolution_x, s.render.resolution_y = width, height
    s.render.resolution_percentage = 100
    s.render.image_settings.file_format = 'PNG'
    s.render.image_settings.color_mode = 'RGB'
    s.render.filepath = str(OUT / filename)
    t = time.time()
    bpy.ops.render.render(write_still=True)
    report = [r for r in report if r['file'] != filename]
    report.append({'file': filename, 'scene': scene, 'camera': s.camera.name,
                   'frame': frame, 'resolution': [width, height], 'samples': 96,
                   'seconds': round(time.time()-t, 2),
                   'source_sha256': hashlib.sha256((ROOT/'robotic_audience_blender_design_brief.md').read_bytes()).hexdigest()})
    report_path.write_text(json.dumps(report, indent=2))
    s.camera = original_camera
result = {'renders': report}
