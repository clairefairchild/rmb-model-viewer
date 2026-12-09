"""Removal-only revision. Run headlessly on the exact hash-verified v008 scene."""
import bpy, json, hashlib, struct, copy, os
from pathlib import Path
ROOT=Path(os.environ.get('SUBWAY_BUILD_ROOT','output'))
ROOT.mkdir(exist_ok=True)
SOURCE=Path('input/scene.blend'); BEFORE=Path('input/before.glb')
H={'blend':'72303f40f85d9b2a8cf8d7f666ef5849374e41f3f43956603a2eadb0daa010e8','glb':'d1c6173b69c91ae205b0dada646662ed49bbc8ed2e407d838815616e9700de06'}
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
assert sha(SOURCE)==H['blend'] and sha(BEFORE)==H['glb']
bpy.ops.wm.open_mainfile(filepath=str(SOURCE.resolve()))
bpy.context.view_layer.update()
def fingerprint(o):
 d={'type':o.type,'parent':o.parent.name if o.parent else None,'matrix_world':[list(r) for r in o.matrix_world],'matrix_local':[list(r) for r in o.matrix_local],'hide_render':o.hide_render,'hide_viewport':o.hide_viewport,'props':{k:str(v) for k,v in o.items()},'materials':[m.name if m else None for m in getattr(o.data,'materials',[])]}
 if o.type=='MESH':
  d['vertices']=[list(v.co) for v in o.data.vertices];d['polygons']=[(list(p.vertices),p.material_index,p.use_smooth) for p in o.data.polygons];d['edges']=[list(e.vertices) for e in o.data.edges]
 d['modifiers']=[(m.name,m.type,[(p.identifier,str(getattr(m,p.identifier))) for p in m.bl_rna.properties if p.identifier not in {'rna_type','execution_time'} and p.type in {'BOOLEAN','INT','FLOAT','STRING','ENUM'}]) for m in o.modifiers]
 return hashlib.sha256(json.dumps(d,sort_keys=True).encode()).hexdigest()
baseline={o.name:fingerprint(o) for o in bpy.data.objects}
# Remove freestanding Subway fit-out. Keep all plumbing/safety fixtures and both
# undifferentiated source walk-in enclosures; the source labels do not distinguish
# a cooler from a freezer, so no part of that assembly is guessed away.
groups=('ASSET_BottleCooler','ASSET_ChipsRack','ASSET_Worktable','ASSET_Dining chair ','ASSET_Large table chair ','ASSET_Large dining table ','ASSET_Paired table ','ASSET_Storage rack ')
parts={
 'ASSET_BackCounters':('Baking appliance body','Oven dark window','Oven pull'),
 'ASSET_ServiceLine':('Ingredient pan','Sneeze guard','Angled clear sneeze guard','Guard upper rail','POS '),
 'ASSET_BeverageStation':('Pepsi ','Ice head stainless','Drip tray','Fountain ','Tea ','Cup stack'),
 'ASSET_MenuBulkhead':('Menu board','Menu category'),
}
remove={}
for o in bpy.data.objects:
 ancestors=[];a=o
 while a:ancestors.append(a.name);a=a.parent
 if any(n.startswith(groups) for n in ancestors):remove[o.name]='Freestanding Subway furniture, storage, display or preparation equipment'
 else:
  for group,prefixes in parts.items():
   if group in ancestors and o.name.startswith(prefixes):remove[o.name]='Subway equipment/signage; supporting built-in counter or bulkhead retained'
assert len(remove)>300
retained=[{'name':o.name,'type':o.type,'parent':o.parent.name if o.parent else None,'fingerprint':baseline[o.name]} for o in bpy.data.objects if o.name not in remove]
removed=[{'name':o.name,'type':o.type,'parent':o.parent.name if o.parent else None,'reason':remove[o.name]} for o in bpy.data.objects if o.name in remove]
for name in remove:bpy.data.objects.remove(bpy.data.objects[name],do_unlink=True)
bpy.context.view_layer.update()
assert all(fingerprint(o)==baseline[o.name] for o in bpy.data.objects)
bpy.ops.wm.save_as_mainfile(filepath=str((ROOT/'scene.blend').resolve()),compress=True)
bpy.ops.wm.open_mainfile(filepath=str((ROOT/'scene.blend').resolve()));bpy.context.view_layer.update()
assert all(fingerprint(o)==baseline[o.name] for o in bpy.data.objects)
assert set(o.name for o in bpy.data.objects)==set(baseline)-set(remove)
# Preserve the exact deployed cutaway, coordinates, binary geometry and materials.
# Prune removed object nodes from the existing GLB graph, with index remapping only.
raw=BEFORE.read_bytes();jlen=struct.unpack_from('<I',raw,12)[0];before=json.loads(raw[20:20+jlen]);doc=copy.deepcopy(before)
old=doc['nodes'];ids=[i for i,n in enumerate(old) if n.get('name') not in remove];mapping={old:new for new,old in enumerate(ids)}
assert len(ids)<len(old)
new=[]
for i in ids:
 n=copy.deepcopy(old[i])
 if 'children' in n:n['children']=[mapping[c] for c in n['children'] if c in mapping]
 new.append(n)
doc['nodes']=new
for scene in doc['scenes']:scene['nodes']=[mapping[n] for n in scene['nodes'] if n in mapping]
# This source is static, without skin/animation node references.
assert not doc.get('skins') and not doc.get('animations')
for i,n in zip(ids,new):
 a=copy.deepcopy(old[i]);b=copy.deepcopy(n);a.pop('children',None);b.pop('children',None);assert a==b
payload=json.dumps(doc,separators=(',',':')).encode();payload+=b' '*((-len(payload))%4);tail=raw[20+jlen:]
result=struct.pack('<4sII',b'glTF',2,20+len(payload)+len(tail))+struct.pack('<I4s',len(payload),b'JSON')+payload+tail
(ROOT/'model.glb').write_bytes(result)
assert result[20+len(payload):]==tail
assert sha(SOURCE)==H['blend'] and sha(BEFORE)==H['glb']
manifest={'status':'success','source_sha256':H,'after_blend_sha256':sha(ROOT/'scene.blend'),'after_glb_sha256':sha(ROOT/'model.glb'),'removed_count':len(removed),'retained_count':len(retained),'removed':removed,'retained':retained,'retained_native_objects_unchanged':True,'retained_glb_nodes_unchanged_except_child_indices':True,'binary_geometry_and_materials_unchanged':True,'originals_unchanged':True,'before_nodes':len(old),'after_nodes':len(new),'method':'Copied native v008, removal only; co-registered GLB scene-graph pruning preserving original binary geometry and cutaway visibility.','retained_categories':['All architecture, walls, wall finishes, floor, storefront, ceiling, doors and built-in counter cabinets/tops','All electrical devices, lighting, HVAC, water heater, plumbing including sinks/filters, safety fixtures','Both source walk-in enclosures and all their doors, jambs and latches'],'limits':['Source groups both 6ft by 6ft walk-in enclosures as WalkIns without cooler/freezer distinction. Entire assembly retained conservatively.','Original 2013 drawing/photo approximation and native versus web cutaway limitations remain unchanged.','No new dimensions, materials, transforms, fixtures or renovation design introduced.']}
(ROOT/'removal-manifest.json').write_text(json.dumps(manifest,indent=2))
print(json.dumps({k:v for k,v in manifest.items() if k not in ['removed','retained']}))
