"""Encode and verify the separate 12-second participant POV animation."""
import hashlib
import json
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / 'robotic_audience'
FRAMES = OUT / 'animation_frames_pov'
progress = json.loads((FRAMES / 'progress.json').read_text())
assert progress['frame'] == 360 and progress['range'] == [1, 360], progress
for frame in range(1, 361):
    path = FRAMES / f'{frame:04}.png'
    assert path.is_file() and path.stat().st_size > 0, frame
source_hash = hashlib.sha256((OUT / 'robotic_audience_installation.blend').read_bytes()).hexdigest()
pov_hash = hashlib.sha256((OUT / 'robotic_audience_pov.blend').read_bytes()).hexdigest()
assert source_hash == progress['source_blend_sha256'], 'Source blend changed during rendering.'
assert pov_hash == progress['pov_blend_sha256'], 'POV blend changed during rendering.'
assert progress['source_brief_sha256'] == hashlib.sha256((ROOT / 'robotic_audience_blender_design_brief.md').read_bytes()).hexdigest(), 'Source brief changed during rendering.'
video = OUT / 'animation_group_raise_pov.mp4'
subprocess.run([
    'ffmpeg', '-y', '-hide_banner', '-loglevel', 'error', '-framerate', '30',
    '-start_number', '1', '-i', str(FRAMES / '%04d.png'), '-frames:v', '360',
    '-vf', 'scale=out_color_matrix=bt709:out_range=tv,format=yuv420p',
    '-c:v', 'libx264', '-preset', 'medium', '-crf', '18', '-pix_fmt', 'yuv420p',
    '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709',
    '-movflags', '+faststart', str(video),
], check=True)
probe = json.loads(subprocess.check_output([
    'ffprobe', '-v', 'error', '-show_streams', '-show_format', '-of', 'json', str(video),
], text=True))
stream = next(item for item in probe['streams'] if item['codec_type'] == 'video')
assert (stream['width'], stream['height']) == (1920, 1080)
assert stream['avg_frame_rate'] == '30/1' and int(stream['nb_frames']) == 360
assert abs(float(stream['duration']) - 12) < .01
report = {key: value for key, value in progress.items() if key not in ('frame', 'range', 'elapsed_s')}
report.update({
    'file': video.name, 'frame_range': [1, 360],
    'duration_s': float(stream['duration']), 'codec': stream['codec_name'],
    'pixel_format': stream['pix_fmt'], 'bytes': video.stat().st_size,
    'sha256': hashlib.sha256(video.read_bytes()).hexdigest(),
    'source_brief_sha256': hashlib.sha256((ROOT / 'robotic_audience_blender_design_brief.md').read_bytes()).hexdigest(),
    'render_elapsed_s': progress['elapsed_s'],
    'audio': 'No audio track; motion demonstration.',
})
(OUT / 'validation' / 'animation_pov.json').write_text(json.dumps(report, indent=2))
print(json.dumps(report, indent=2))
