"""Render an assigned inclusive frame range through Blender MCP background mode."""
import bpy,time,json,sys,hashlib
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2];OUT=ROOT/'robotic_audience/animation_frames';OUT.mkdir(exist_ok=True)
start=globals().get('START_FRAME',1);end=globals().get('END_FRAME',360)
if '--' in sys.argv:
    args=sys.argv[sys.argv.index('--')+1:]
    if args:start=int(args[0])
    if len(args)>1:end=int(args[1])
s=bpy.data.scenes['SCENE_CINEMATIC'];bpy.context.window.scene=s
s.render.engine='BLENDER_EEVEE';s.eevee.taa_render_samples=32
s.eevee.shadow_pool_size='1024'
s.render.resolution_x=1920;s.render.resolution_y=1080;s.render.resolution_percentage=100
s.render.image_settings.file_format='PNG';s.render.image_settings.color_mode='RGB'
s.camera.data.dof.use_dof=False
source_hash=hashlib.sha256((ROOT/'robotic_audience/robotic_audience_installation.blend').read_bytes()).hexdigest()
brief_hash=hashlib.sha256((ROOT/'robotic_audience_blender_design_brief.md').read_bytes()).hexdigest()
t=time.time()
for f in range(start,end+1):
    s.frame_set(f);s.render.filepath=str(OUT/f'{f:04}.png');bpy.ops.render.render(write_still=True)
    (OUT/'progress.json').write_text(json.dumps({'frame':f,'range':[start,end],'elapsed_s':time.time()-t,'source_blend_sha256':source_hash,'source_brief_sha256':brief_hash}))
result={'range':[start,end],'elapsed_s':time.time()-t,'resolution':[1920,1080],'fps':30}
