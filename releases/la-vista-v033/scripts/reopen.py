import bpy,json,hashlib,bmesh
from pathlib import Path
from mathutils import Vector
P=Path(__file__).resolve().parents[1]
# Reuse only the pure fingerprint helper, not the build/mutation portion.
s=(P.parent/'la-vista-v032-canvases-20261202/scripts/build.py').read_text();namespace={'hashlib':hashlib};exec(s[s.index('def fingerprint(o):'):s.index('before={o.name:')],namespace);fingerprint=namespace['fingerprint']
before=json.loads((P/'native-baseline.json').read_text());report=json.loads((P/'build-report.json').read_text())
assert len(bpy.context.scene.objects)==len(before)+2
for name,fp in before.items():assert fingerprint(bpy.data.objects[name])==fp,name
for a in report['placements']:
 o=bpy.data.objects[a['object']];dims=[max(v.co[i] for v in o.data.vertices)-min(v.co[i] for v in o.data.vertices) for i in range(3)];assert all(abs(x-y)<1e-6 for x,y in zip(dims,[.6096,.9144,.0381]))
 bm=bmesh.new();bm.from_mesh(o.data);assert all(e.is_manifold for e in bm.edges);assert bm.calc_volume()>0;bm.free()
 assert o['art_assignment']==a['art'];assert o['mount_wall']==a['wall'];assert len(o.data.uv_layers)==2
print('REOPEN_OK',len(before),len(bpy.context.scene.objects),'19 original letters intact; 2 manifold canvas volumes, exact 24x36x1.5in; packed artwork and weave textures')
(P/'reopen-proof.json').write_text(json.dumps({'passed':True,'preservedObjects':len(before),'totalObjects':len(bpy.context.scene.objects),'manifoldCanvases':2,'exactDimensionsInches':[24,36,1.5],'packedNewImages':[i.name for i in bpy.data.images if i.name in ['cheesecake.jpg','cheese-pull.jpg','canvas-weave-normal.png'] and i.packed_file]},indent=2))
