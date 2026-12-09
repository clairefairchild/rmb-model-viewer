import bpy,json,hashlib,struct
from pathlib import Path
from mathutils import Vector
P=Path('input/candidate');O=Path('output');raw=(P/'model.glb').read_bytes();doc=json.loads(raw[20:20+struct.unpack_from('<I',raw,12)[0]]);web={n.get('name') for n in doc['nodes']}
h=hashlib.sha256((P/'scene.blend').read_bytes()).hexdigest();assert h=='c7acff5bc4b117e0d37c24aa04ca79e69e769f749796a501b3976bc4c7fa04b0'
bpy.ops.wm.open_mainfile(filepath=str((P/'scene.blend').resolve()));S=bpy.context.scene;bpy.context.view_layer.update()
def bounds(obs):
 ps=[o.matrix_world@Vector(c) for o in obs if o.type=='MESH' for c in o.bound_box];return [Vector([min(p[i] for p in ps) for i in range(3)]),Vector([max(p[i] for p in ps) for i in range(3)])]
def group(r):return [r]+list(r.children_recursive)
fixtures=[o for o in S.objects if o.type=='EMPTY' and o.name.startswith('AFTER')]
obstacles=[o for o in S.objects if o.type=='MESH' and o.name in web and not o.name.startswith('AFTER') and any(x in o.name.lower() for x in [' wall','wall ','walk-in','swing door','entry leaf','rear exit'])]
collisions=[]
for root in fixtures:
 a=bounds(group(root))
 for o in obstacles:
  b=bounds([o]);delta=[min(a[1][k],b[1][k])-max(a[0][k],b[0][k]) for k in range(3)]
  if min(delta)>.002:collisions.append([root.name,o.name,delta])
assert not collisions,collisions
nt=bpy.data.objects['AFTER Stainless table 36x30 finishing'];nemco=bpy.data.objects['AFTER Nemco 9020 chiller'];t=bounds(group(nt));n=bounds(group(nemco));assert abs(t[1].z-n[0].z)<.0001
for o in S.objects:
 if o.type=='MESH':o.hide_render=o.name not in web
S.render.engine='CYCLES';S.cycles.device='CPU';S.cycles.samples=20;S.cycles.use_denoising=True;S.render.resolution_x=1440;S.render.resolution_y=900;S.render.resolution_percentage=100
views=[('04-sinks-review',(10.3,-1.6,2.0),(10.25,-.28,.7),20),('07-worktable-support',(7.6,-1.0,1.6),(7.25,-2.8,.65),24),('08-dip-well-support',(4.7,-1.1,1.6),(4.62,-2.8,.7),25)]
for name,loc,target,lens in views:
 d=bpy.data.cameras.new(name);o=bpy.data.objects.new(name,d);S.collection.objects.link(o);o.location=loc;o.rotation_euler=(Vector(target)-o.location).to_track_quat('-Z','Y').to_euler();d.lens=lens;d.clip_start=.02;S.camera=o;S.render.filepath=str(O/(name+'.png'));bpy.ops.render.render(write_still=True)
assert hashlib.sha256((P/'scene.blend').read_bytes()).hexdigest()==h
report={'nativeUnchanged':True,'nativeSha256':h,'fixtureGroupsChecked':len(fixtures),'originalArchitecturalMeshesChecked':len(obstacles),'architecturalEnvelopeIntersections':collisions,'nemcoSupportGapMeters':n[0].z-t[1].z,'renders':[v[0]+'.png' for v in views]};(O/'review-audit.json').write_text(json.dumps(report,indent=2));print('REVIEW_AUDIT',report)
