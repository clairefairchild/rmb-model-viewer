import bpy,json,hashlib,shutil
from pathlib import Path
O=Path('output');C=Path('input/candidate')
for p in C.iterdir():
 if p.is_file() and p.name!='blender.log':shutil.copy2(p,O/p.name)
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
# Use the already validated semantic fingerprint routine without executing build.
s=Path('reconstructions/subway-metro-centre-after-v004/build.py').read_text();a=s.index('def fingerprint(');b=s.index('# Source BEFORE inspection');exec(s[a:b])
bpy.ops.wm.open_mainfile(filepath=str((C/'scene.blend').resolve()));S=bpy.context.scene;bpy.context.view_layer.update();baseline={o.name:fingerprint(o) for o in S.objects};shape={o.name:meshhash(o) for o in S.objects if o.type=='MESH'}
r=bpy.data.objects['AFTER Lincoln V2500 1353 QS oven'];r['support_placement']='v004: exact Taquitos fore-aft pair relation; Nemco on left after longitudinal arrangement reversal. Both appliances share60x30in table; all8foot pads contact real top;32corner rays verified. Oven front foot margin2.2301in, Nemco rear foot margin1.06545in. No appliance scaling.';r['clearance_basis']='Lincoln spec7854A08/24:24in to other cooking equipment both sides,6in combustible. Older manual:24in other equipment on right;24in rear obtainable for service. Nemco is on left(+X as viewed from operating front+Y); right(-X) free. Rear service via18in station pull-forward,46.42in remaining employee aisle. Not installation certification.'
changed=[o.name for o in S.objects if fingerprint(o)!=baseline[o.name]];assert changed==[r.name],changed
assert all(meshhash(bpy.data.objects[n])==h for n,h in shape.items());saved={o.name:fingerprint(o) for o in S.objects}
bpy.ops.wm.save_as_mainfile(filepath=str((O/'scene.blend').resolve()),compress=True);bpy.ops.wm.open_mainfile(filepath=str((O/'scene.blend').resolve()));bpy.context.view_layer.update();assert all(fingerprint(bpy.data.objects[n])==h for n,h in saved.items());assert sha(O/'model.glb')==sha(C/'model.glb')
report=json.loads((C/'revision-manifest.json').read_text());report['metadata_correction']={'only_object':'AFTER Lincoln V2500 1353 QS oven','fields':['support_placement','clearance_basis'],'reason':'Replace inherited v003 centered-foot placement description with verified v004 placement and clearance basis. No geometry, materials, transforms or GLB change.','all_mesh_hashes_unchanged':True,'glb_byte_identical':True};report['files']['scene.blend']={'bytes':(O/'scene.blend').stat().st_size,'sha256':sha(O/'scene.blend')};(O/'revision-manifest.json').write_text(json.dumps(report,indent=2));print('METADATA_SUCCESS',report['files']['scene.blend'])
