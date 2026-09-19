"""Verify and package the current deliverables, excluding earlier studies/caches."""
import hashlib, json, struct, subprocess, zipfile
from pathlib import Path
from datetime import datetime, timezone
import xml.etree.ElementTree as ET

ROOT=Path(__file__).resolve().parents[2]
OUT=ROOT/'robotic_audience'
DEST=OUT/'delivery';DEST.mkdir(exist_ok=True)
def sha(data):return hashlib.sha256(data).hexdigest()
def read_json(path):return json.loads(path.read_text())
required=['robotic_audience_installation.blend','robotic_audience_master.glb',
          'render_installation_3.png','render_resistance_red.png','render_presentation_cutaway.png',
          'render_installation_6.png','render_accessible_4.png','render_mechanism_closeup.png',
          'animation_group_raise.mp4','scene_manifest.json','README.md',
          'validation/enclosure_position.json',
          'printing/robotic_audience_print_parts.blend','printing/print_manifest.json',
          'circuit/interface_board.kicad_pcb','circuit/robotic_audience.kicad_sch',
          'circuit/render_pcb_kicad_3d.png','circuit/render_pcb_kicad_top.png',
          'circuit/wiring_schematic_kicad.pdf','circuit/bom_electrical.csv',
          'arduino/robotic_audience/robotic_audience.ino','arduino/robotic_audience/MotionCore.h',
          'arduino/compiled/robotic_audience.ino.hex','design/BUILD_NOTES.md']
pov_present=(OUT/'animation_group_raise_pov.mp4').is_file()
if pov_present:
    required.extend(['animation_group_raise_pov.mp4','robotic_audience_pov.blend',
                     'render_participant_pov.png','validation/animation_pov.json',
                     'validation/pov_camera.json'])
    for name in ['render_animation_pov.py','encode_animation_pov.py']:
        p=ROOT/'scripts/robotic_audience'/name
        assert p.is_file() and p.stat().st_size>0,name
for name in required:
    p=OUT/name
    assert p.is_file() and p.stat().st_size>0,name
manifest=read_json(OUT/'scene_manifest.json')
assert manifest['native_blend_sha256']==sha((OUT/'robotic_audience_installation.blend').read_bytes())
assert manifest['source_sha256']==sha((ROOT/'robotic_audience_blender_design_brief.md').read_bytes())
enclosure=read_json(OUT/'validation/enclosure_position.json')
assert enclosure['passed']
assert enclosure['source_blend_sha256']==manifest['native_blend_sha256']
assert enclosure['source_brief_sha256']==manifest['source_sha256']
prints=read_json(OUT/'printing/print_manifest.json')['parts']
assert len(prints)==9
for part in prints:
    assert part['watertight'] and part['connected_components']==1 and part['volume_cm3']>0,part['id']
    assert part['quantity_for_primary_3']==3*part['quantity_per_robot']
    assert part['stl_sha256']==sha((OUT/'printing/stl'/(part['id']+'.stl')).read_bytes())
    with zipfile.ZipFile(OUT/'printing/3mf'/(part['id']+'.3mf')) as z:
        assert z.testzip() is None
        assert ET.fromstring(z.read('3D/3dmodel.model')).attrib['unit']=='millimeter'
drc=read_json(OUT/'validation/interface_board_drc.json')
assert not drc['violations'] and not drc['unconnected_items']
erc=read_json(OUT/'validation/harness_erc.json')
assert not [v for s in erc['sheets'] for v in s.get('violations',[])]
assert not read_json(OUT/'validation/motion_clearance.json')['rigid_intersection_pairs']
assert read_json(OUT/'validation/glb_reimport.json')['raised_palm_above_head']
firmware=read_json(OUT/'validation/firmware_build.json')
assert firmware['compile_passed'] and firmware['host_test_exit_code']==0
for name,digest in firmware['compiled_sha256'].items():
    assert sha((OUT/'arduino/compiled'/name).read_bytes())==digest,name
dimensions={}
for p in OUT.glob('render_*.png'):
    data=p.read_bytes();assert data[:8]==b'\x89PNG\r\n\x1a\n'
    dimensions[p.name]=list(struct.unpack('>II',data[16:24]))
def verify_video(path):
    probe=json.loads(subprocess.check_output(['ffprobe','-v','error','-show_streams','-show_format','-of','json',str(path)],text=True))
    video=next(s for s in probe['streams'] if s['codec_type']=='video')
    assert (video['width'],video['height'])==(1920,1080),path.name
    assert video['avg_frame_rate']=='30/1',path.name
    assert int(video['nb_frames'])==360 and abs(float(video['duration'])-12)<.01,path.name
    assert video['pix_fmt']=='yuv420p',path.name
    return {k:video[k] for k in ['codec_name','width','height','avg_frame_rate','nb_frames','duration','pix_fmt']}
video=verify_video(OUT/'animation_group_raise.mp4')
animation=read_json(OUT/'validation/animation.json')
assert animation['sha256']==sha((OUT/'animation_group_raise.mp4').read_bytes())
assert animation['source_blend_sha256']==sha((OUT/'robotic_audience_installation.blend').read_bytes())
assert animation['source_brief_sha256']==sha((ROOT/'robotic_audience_blender_design_brief.md').read_bytes())
report={'created_utc':datetime.now(timezone.utc).isoformat(),'required_files':required,
        'verified':True,'print_parts':9,'native_kicad_drc_violations':0,'native_kicad_erc_violations':0,
        'sampled_rigid_intersection_pairs':0,'firmware_compile_passed':True,
        'render_dimensions':dimensions,'video':video}
if pov_present:
    report['video_pov']=verify_video(OUT/'animation_group_raise_pov.mp4')
    pov=read_json(OUT/'validation/animation_pov.json')
    assert pov['sha256']==sha((OUT/'animation_group_raise_pov.mp4').read_bytes())
    assert pov['source_blend_sha256']==sha((OUT/'robotic_audience_installation.blend').read_bytes())
    assert pov['pov_blend_sha256']==sha((OUT/'robotic_audience_pov.blend').read_bytes())
    assert pov['source_brief_sha256']==sha((ROOT/'robotic_audience_blender_design_brief.md').read_bytes())
    camera=read_json(OUT/'validation/pov_camera.json')
    assert camera['verified'],camera.get('checks')
    assert camera['source_blend_sha256']==pov['source_blend_sha256']
    assert camera['pov_blend_sha256']==pov['pov_blend_sha256']
(OUT/'validation/package_validation.json').write_text(json.dumps(report,indent=2))
files={}
for p in OUT.rglob('*'):
    if not p.is_file():continue
    rel=p.relative_to(OUT)
    if any(x in rel.parts for x in ['delivery','previews','animation_frames','animation_frames_pov','__pycache__']):continue
    if p.suffix in {'.blend1','.blend2','.log','.kicad_prl','.lck','.pyc'}:continue
    if p.name.startswith(('ntu_gown','~','.')) or p.name=='build_result.json':continue
    if p.name in {'render_industrial_preview.png','interface_board_reference.blend'}:continue
    files[p.relative_to(ROOT).as_posix()]=p.read_bytes()
for p in (ROOT/'scripts/robotic_audience').iterdir():
    if p.is_file() and p.suffix in {'.py','.cpp'} and p.name!='render_interface_board.py':
        files[p.relative_to(ROOT).as_posix()]=p.read_bytes()
files['robotic_audience_blender_design_brief.md']=(ROOT/'robotic_audience_blender_design_brief.md').read_bytes()
files['README.md']=b'# Robotic audience design bundle\n\nOpen [the project guide](robotic_audience/README.md) for the Blender scene, renders, animation, printable parts, native KiCad electronics and Arduino firmware. The final confirmed brief revisions are included at the bundle root.\n\nSHA256SUMS.txt covers every other packaged file. Earlier studies, local reference artwork, caches and temporary frames are excluded.\n'
checksums=''.join(f'{sha(data)}  {name}\n' for name,data in sorted(files.items()))
files['SHA256SUMS.txt']=checksums.encode()
path=DEST/'robotic_audience_design_bundle.zip'
with zipfile.ZipFile(path,'w',zipfile.ZIP_DEFLATED,compresslevel=6) as z:
    for name,data in sorted(files.items()):z.writestr(name,data)
with zipfile.ZipFile(path) as z:
    assert z.testzip() is None
    for name,data in files.items():assert sha(z.read(name))==sha(data),name
(DEST/'robotic_audience_design_bundle.zip.sha256').write_text(sha(path.read_bytes())+'  '+path.name+'\n')
print(json.dumps({'zip':str(path),'bytes':path.stat().st_size,'files':len(files),'verified':True},indent=2))
