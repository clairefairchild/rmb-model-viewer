import bpy,json
from mathutils import Vector
out=[]
for o in bpy.data.objects:
 if o.type in ['MESH','FONT'] and any(s in o.name.lower() for s in ['wall','column','soffit','drink','tile','hood','cornelius','hoshizaki']):
  vs=[o.matrix_world@Vector(c) for c in o.bound_box]
  out.append({'name':o.name,'min':[min(v[i] for v in vs) for i in range(3)],'max':[max(v[i] for v in vs) for i in range(3)],'materials':[m.name for m in o.data.materials if m]})
json.dump({'units':bpy.context.scene.unit_settings.system,'objects':out},open('/Volumes/Frank 1TB/OpenClaw Storage/builds-v1/checkpoints/la-vista-v030-wall-letters-20261202/scene-inspection.json','w'),indent=2)
print('INSPECT_OK',len(out))
