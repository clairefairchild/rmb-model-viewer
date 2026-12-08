import bpy,json,math,os,hashlib
from pathlib import Path
from mathutils import Vector
p=Path(os.environ.get('SUBWAY_OUTPUT','output'))
assert bpy.app.version[:3]==(4,5,3)
assert len(bpy.data.objects)>1000
roots=[o for o in bpy.data.objects if o.name.startswith('ASSET_')]
assert len(roots)>60
assert all(o.get('source') and o.get('measurement_class') for o in roots)
assert all(i.type in {'RENDER_RESULT','COMPOSITING'} and not i.filepath for i in bpy.data.images), 'No external or private image textures permitted'
assert not bpy.data.libraries
for o in bpy.data.objects:
 assert all(math.isfinite(v) for v in o.location)
 if o.type=='MESH':assert len(o.data.vertices)>0
report={'reopen':'passed','blender':bpy.app.version_string,'objects':len(bpy.data.objects),'editableGroups':len(roots),'externalImages':sum(i.type not in {'RENDER_RESULT','COMPOSITING'} for i in bpy.data.images),'internalRenderBuffers':[i.name for i in bpy.data.images],'libraries':len(bpy.data.libraries),'nativeSha256':hashlib.sha256((p/'scene.blend').read_bytes()).hexdigest(),'groupNames':[o.name for o in roots]}
(p/'reopen-audit.json').write_text(json.dumps(report,indent=2));print('REOPEN_AUDIT_OK',json.dumps(report))
