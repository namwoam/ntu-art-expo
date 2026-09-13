"""Render the saved project. Usage: Blender --background AFTERIMAGE_Exhibition.blend --python scripts/render_project.py -- [--preview] [--view 1|2|3|4]."""
import bpy
import sys
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
S=bpy.context.scene
args=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
preview='--preview' in args
view=int(args[args.index('--view')+1]) if '--view' in args else None
S.render.engine='CYCLES'
S.cycles.samples=24 if preview else 128
S.cycles.use_denoising=True
S.cycles.adaptive_threshold=.055 if preview else .02
prefs=bpy.context.preferences.addons['cycles'].preferences
try:
    prefs.compute_device_type='METAL';prefs.get_devices()
    for d in prefs.devices:d.use=d.type=='METAL'
    S.cycles.device='GPU'
except Exception:S.cycles.device='CPU'
shots=[('CAM 01','01_architectural_cutaway',(2400,2000)),('CAM 02','02_observer_approach',(2200,2000)),('CAM 03','03_signal_apparatus',(2200,1650)),('CAM 04','04_cinema_seating',(1800,1800))]
for i,(prefix,filename,size) in enumerate(shots,1):
    if view and view!=i:continue
    S.frame_set((i-1)*60+1)
    closure=next(c for c in bpy.data.collections if c.name.startswith('02 |'))
    closure.hide_render=i!=2
    S.camera=next(o for o in bpy.data.objects if o.type=='CAMERA' and o.name.startswith(prefix))
    S.render.resolution_x,S.render.resolution_y=size
    S.render.resolution_percentage=42 if preview else 100
    output_dir=ROOT/('renders/previews' if preview else 'renders')
    output_dir.mkdir(exist_ok=True)
    S.render.filepath=str(output_dir/f'{filename}.png')
    print(f'RENDER_START {i} {S.camera.name}',flush=True)
    bpy.ops.render.render(write_still=True)
    print(f'RENDER_COMPLETE {S.render.filepath}',flush=True)
