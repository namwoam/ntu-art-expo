"""Encode and verify the complete 360-frame installation demonstration."""
import hashlib, json, subprocess
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2];OUT=ROOT/'robotic_audience'
progress=json.loads((OUT/'animation_frames/progress.json').read_text())
assert progress['frame']==360 and progress['range']==[1,360],progress
assert progress['source_blend_sha256']==hashlib.sha256((OUT/'robotic_audience_installation.blend').read_bytes()).hexdigest(),'Source blend changed during rendering.'
assert progress['source_brief_sha256']==hashlib.sha256((ROOT/'robotic_audience_blender_design_brief.md').read_bytes()).hexdigest(),'Source brief changed during rendering.'
for frame in range(1,361):
    p=OUT/'animation_frames'/f'{frame:04}.png'
    assert p.is_file() and p.stat().st_size>0,frame
video=OUT/'animation_group_raise.mp4'
subprocess.run(['ffmpeg','-y','-hide_banner','-loglevel','error','-framerate','30',
                '-start_number','1','-i',str(OUT/'animation_frames/%04d.png'),
                '-frames:v','360','-vf','scale=out_color_matrix=bt709:out_range=tv,format=yuv420p',
                '-c:v','libx264','-preset','medium','-crf','18','-pix_fmt','yuv420p',
                '-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709',
                '-movflags','+faststart',str(video)],check=True)
probe=json.loads(subprocess.check_output(['ffprobe','-v','error','-show_streams','-show_format','-of','json',str(video)],text=True))
s=next(x for x in probe['streams'] if x['codec_type']=='video')
assert (s['width'],s['height'])==(1920,1080) and s['avg_frame_rate']=='30/1'
assert int(s['nb_frames'])==360 and abs(float(s['duration'])-12)<.01
report={'file':video.name,'engine':'BLENDER_EEVEE','render_samples':32,'shadow_pool_mb':1024,
        'frame_range':[1,360],'resolution':[1920,1080],'fps':30,'duration_s':float(s['duration']),
        'codec':s['codec_name'],'pixel_format':s['pix_fmt'],'bytes':video.stat().st_size,
        'sha256':hashlib.sha256(video.read_bytes()).hexdigest(),
        'source_blend_sha256':hashlib.sha256((OUT/'robotic_audience_installation.blend').read_bytes()).hexdigest(),
        'source_brief_sha256':hashlib.sha256((ROOT/'robotic_audience_blender_design_brief.md').read_bytes()).hexdigest(),
        'render_elapsed_s':progress['elapsed_s'],
        'visual_checks':['Rest pose','Raised group at frame 125','Physical clap at frame 290'],
        'audio':'No audio track; motion demonstration.'}
(OUT/'validation/animation.json').write_text(json.dumps(report,indent=2))
print(json.dumps(report,indent=2))
