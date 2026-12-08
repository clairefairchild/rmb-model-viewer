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

# Independent reopened-scene support and cutaway presence checks.
import struct
data=(p/'model.glb').read_bytes();length=struct.unpack_from('<I',data,12)[0];gltf=json.loads(data[20:20+length]);names={n.get('name') for n in gltf['nodes']}
checks=json.loads((p/'alignment-audit.json').read_text());device_roots=[o for o in bpy.data.objects if o.get('device_kind')]
assert len(device_roots)==32
assert checks['counts']=={'duplex':23,'alarm':6,'panel':2,'thermostat':1}
for o in device_roots:
 assert o.parent and o.parent.get('wall_name')==o['support_wall']
 w=o.parent;t=o['along_m'];u=(Vector(w['end'])-Vector(w['start'])).normalized();n=Vector((-u.y,u.x,0))*o['mount_side'];a=Vector((*w['start'],0))
 gap=(o.location-a).dot(n)-w['thickness']/2-o.get('finish_depth_m',0)-o['device_depth']/2
 assert abs(gap-.001)<1e-6
 assert (o.rotation_euler.to_matrix()@Vector((0,1,0))).dot(n)>.999999
 expected=next(x for x in checks['devices'] if x['name']==o.name)['cutaway_visible']
 assert (o.name in names)==expected,(o.name,'cutaway presence')
 if expected:assert any(c.name in names for c in w.children if c.type=='MESH'),'Missing actual support wall'
assert not any(n and ('Mural panel' in n or 'Map line' in n or 'Thermostat' in n or 'Dining strobe' in n) for n in names)
report['wallMountAudit']={'passed':True,'deviceRoots':len(device_roots),'gap_m':.001,'counts':checks['counts'],'nativeParentNormalAndPlane':True,'cutawaySupportPresence':True}
report['counterAudit']={k:v for k,v in checks.items() if k!='devices'}
(p/'reopen-audit.json').write_text(json.dumps(report,indent=2))
print('PDF_ALIGNMENT_REOPEN_OK',json.dumps(report['wallMountAudit']))
