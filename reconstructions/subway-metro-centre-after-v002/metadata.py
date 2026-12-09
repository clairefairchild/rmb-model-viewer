import bpy,json,hashlib,shutil
from pathlib import Path
from mathutils import Vector
P=Path('input/candidate');O=Path('output');bpy.ops.wm.open_mainfile(filepath=str((P/'scene.blend').resolve()));bpy.context.view_layer.update()
def signatures():
 out={}
 for o in bpy.context.scene.objects:
  d={'matrix':[list(r) for r in o.matrix_world],'parent':o.parent.name if o.parent else None,'hide':o.hide_render,'materials':[m.name if m else None for m in getattr(o.data,'materials',[])]}
  if o.type=='MESH':d['vertices']=[list(v.co) for v in o.data.vertices];d['polygons']=[(list(p.vertices),p.material_index) for p in o.data.polygons]
  out[o.name]=hashlib.sha256(json.dumps(d,sort_keys=True).encode()).hexdigest()
 return out
before=signatures();root=bpy.data.objects['AFTER Single basin prep sink DESIGN 30x24'];root['body_envelope_inches']=[30,24,44];root['envelope_inches']=[30,24,48.283465];root['faucet_top_inches_aff']=48.283465;root['dimension_basis']='Explicit design. Body30x24x44in with36in deck; overall48.283465in including faucet. Not measured as-built or certified product.'
bpy.ops.wm.save_as_mainfile(filepath=str((O/'scene.blend').resolve()),compress=True);bpy.ops.wm.open_mainfile(filepath=str((O/'scene.blend').resolve()));bpy.context.view_layer.update();assert signatures()==before
shutil.copyfile(P/'model.glb',O/'model.glb');shutil.copyfile(P/'gltf-validation.json',O/'gltf-validation.json');report=json.loads((P/'revision-manifest.json').read_text());report['checks'].update(single_basin_body_height_inches=44,single_basin_overall_with_faucet_height_inches=48.283465,metadata_correction_only=True,all_geometry_materials_transforms_unchanged_by_metadata_correction=True)
report['limits']=[x.replace('Single-basin30x24x44in sink','Single-basin30x24in sink,44in body/backsplash and48.283465in overall faucet height,') for x in report['limits']]
report['files']['scene.blend']={'bytes':(O/'scene.blend').stat().st_size,'sha256':hashlib.sha256((O/'scene.blend').read_bytes()).hexdigest()};(O/'revision-manifest.json').write_text(json.dumps(report,indent=2));(O/'metadata-audit.json').write_text(json.dumps({'unchangedObjects':len(before),'geometryMaterialsTransformsUnchanged':True,'change':'Correct body versus overall faucet height metadata only','sourceNativeSha256':hashlib.sha256((P/'scene.blend').read_bytes()).hexdigest(),'nativeSha256':report['files']['scene.blend']['sha256']},indent=2));print('METADATA_VERIFIED')
