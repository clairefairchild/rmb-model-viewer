import bpy,json,hashlib
from pathlib import Path
from mathutils import Vector
O=Path('output');O.mkdir(exist_ok=True)
def bounds(obs):
 pts=[o.matrix_world@Vector(c) for o in obs if o.type=='MESH' for c in o.bound_box]
 return {'min':[min(p[i] for p in pts) for i in range(3)],'max':[max(p[i] for p in pts) for i in range(3)]} if pts else None
def dump(label):
 bpy.context.view_layer.update();d={}
 for o in bpy.data.objects:
  if o.type=='EMPTY' or o.parent is None:
   d[o.name]={'type':o.type,'parent':o.parent.name if o.parent else None,'bounds':bounds([o]+list(o.children_recursive)),'props':{k:str(v) for k,v in o.items()},'children':[x.name for x in o.children]}
 (O/(label+'.json')).write_text(json.dumps(d,indent=2))
for label,path in [('after','public/models/subway-metro-centre-after-v001/scene-b4cbb7a27519.blend'),('before','public/models/subway-metro-centre-existing-v001/scene-72303f40f85d.blend')]:
 bpy.ops.wm.open_mainfile(filepath=str(Path(path).resolve()));dump(label)
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=str(Path('input/taquitos.glb').resolve()));dump('taquitos')
print('INSPECTION_COMPLETE')
