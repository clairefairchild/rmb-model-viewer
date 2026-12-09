import bpy,json,math
from pathlib import Path
from mathutils import Vector
O=Path('output');O.mkdir(exist_ok=True)
def bounds(obs):
 bpy.context.view_layer.update();ps=[o.matrix_world@v.co for o in obs if o.type=='MESH' for v in o.data.vertices]
 return {'min':[min(p[i] for p in ps) for i in range(3)],'max':[max(p[i] for p in ps) for i in range(3)]} if ps else None
def dump(label):
 d={}
 for o in bpy.context.scene.objects:
  if o.type in ['LIGHT','CAMERA']:continue
  d[o.name]={'type':o.type,'parent':o.parent.name if o.parent else None,'bounds':bounds([o]+list(o.children_recursive)),'matrix':[list(r) for r in o.matrix_world],'props':{k:str(v) for k,v in o.items()},'materials':[m.name for m in getattr(o.data,'materials',[]) if m]}
 (O/(label+'.json')).write_text(json.dumps(d,indent=2))
def render(n,loc,target,ortho):
 S=bpy.context.scene;S.render.engine='CYCLES';S.cycles.samples=12;S.render.resolution_x=1400;S.render.resolution_y=800;S.render.resolution_percentage=100
 d=bpy.data.cameras.new(n);c=bpy.data.objects.new(n,d);S.collection.objects.link(c);c.location=loc;c.rotation_euler=(Vector(target)-c.location).to_track_quat('-Z','Y').to_euler();d.type='ORTHO';d.ortho_scale=ortho;S.camera=c;S.render.filepath=str(O/(n+'.png'));bpy.ops.render.render(write_still=True)
bpy.ops.wm.open_mainfile(filepath=str(Path('public/models/subway-metro-centre-after-v005/scene-ec951700ae65.blend').resolve()));dump('after-v005');render('target-cluster-before',(13.7,-3.4,2.4),(13.7,0,1),10)
bpy.ops.wm.read_factory_settings(use_empty=True);bpy.ops.import_scene.gltf(filepath=str(Path('input/taquitos.glb').resolve()));dump('source');S=bpy.context.scene
for o in S.objects:
 if o.type=='MESH':
  b=bounds([o]);o.hide_render=not (b and b['min'][0]<.8 and b['min'][1]>11.7 and b['max'][1]<14 and b['min'][2]>=0)
S.world=bpy.data.worlds.new('Preview');S.world.use_nodes=True;S.world.node_tree.nodes.get('Background').inputs[0].default_value=(.7,.7,.7,1);S.world.node_tree.nodes.get('Background').inputs[1].default_value=.8
render('source-station',(4,12.85,2.3),(0,12.85,.8),3.2)
print('INSPECT_OK')
