import bpy,json,hashlib
from pathlib import Path
from mathutils import Vector
O=Path('output');N=Path('input/candidate/scene.blend');G=Path('input/candidate/model.glb')
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
before={str(p):sha(p) for p in [N,G]};report=json.loads(Path('input/candidate/revision-manifest.json').read_text());bpy.ops.wm.open_mainfile(filepath=str(N.resolve()));S=bpy.context.scene
# Export meshes are identified by the verified GLB, independent of native render state.
import struct
raw=G.read_bytes();doc=json.loads(raw[20:20+struct.unpack_from('<I',raw,12)[0]]);visible={x.get('name') for x in doc['nodes']}
for o in S.objects:
 if o.type=='MESH':o.hide_render=o.name not in visible
# Only inspection cameras hide the overhead soffit so it cannot conceal contacts.
for name in ['Service front drywall soffit','Menu header actual source line','Beverage drywall soffit']:bpy.data.objects[name].hide_render=True
S.render.engine='CYCLES';S.cycles.device='CPU';S.cycles.samples=12;S.cycles.use_denoising=True;S.render.resolution_x=1440;S.render.resolution_y=900;S.render.resolution_percentage=100
for name,loc,target,scale in [('08-bird-cutaway',(7,-3,18),(7,-3,0),15.5),('09-pair-cutaway',(4.5,-2.5,5),(4.5,-2.5,.9),2.5)]:
 d=bpy.data.cameras.new(name);o=bpy.data.objects.new(name,d);S.collection.objects.link(o);o.location=loc;o.rotation_euler=(Vector(target)-o.location).to_track_quat('-Z','Y').to_euler();d.type='ORTHO';d.ortho_scale=scale;d.clip_start=.02;S.camera=o;S.render.filepath=str(O/(name+'.png'));bpy.ops.render.render(write_still=True)
assert before=={str(p):sha(p) for p in [N,G]}
(O/'review.json').write_text(json.dumps({'status':'passed','candidate_hashes':before,'native_and_glb_unchanged':True,'render_only_hidden':['Service front drywall soffit','Menu header actual source line','Beverage drywall soffit'],'note':'Inspection cutaway only. Saved native and web export still preserve soffit/menu geometry.'},indent=2))
