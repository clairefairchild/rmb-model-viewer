import bpy,json,sys,hashlib,urllib.request,math
from pathlib import Path
from mathutils import Vector,Matrix
sys.path.insert(0,str(Path(__file__).parent));from helpers import *
O=Path('output');C=Path('input/candidate');R=json.loads((C/'revision-manifest.json').read_text());src=Path('input/v007.blend');src.write_bytes(urllib.request.urlopen('https://models.ronismacbar.com/models/subway-metro-centre-after-v007/scene-08cd2cb52b6d.blend').read());assert hashlib.sha256(src.read_bytes()).hexdigest()==R['source_native_sha256']
bpy.ops.wm.open_mainfile(filepath=str(src.resolve()));source={o.name:o.matrix_world.copy() for o in bpy.context.scene.objects};sourceRoots={n:source[n] for n in ['AFTER Lincoln V2500 1353 QS oven','AFTER Nemco 9020 chiller']};bpy.ops.wm.open_mainfile(filepath=str((C/'scene.blend').resolve()));D=bpy.data.objects;bpy.context.view_layer.update()
assert all(meshhash(D[n])==h for n,h in R['all_mesh_hashes'].items());assert all(matfinger(bpy.data.materials[n])==h for n,h in R['all_material_hashes'].items());assert all(fingerprint(D[n])==h for n,h in R['unchanged_object_fingerprints'].items())
proof=[]
for name,old in sourceRoots.items():
 root=D[name];delta=root.matrix_world@old.inverted();a=delta.to_3x3();assert abs(a.determinant()-1)<1e-5;assert max(abs((a.transposed()@a)[i][j]-(1 if i==j else 0)) for i in range(3) for j in range(3))<1e-5
 error=max(abs((delta@source[o.name])[i][j]-o.matrix_world[i][j]) for o in group(root) for i in range(4) for j in range(4));assert error<2e-6,error;proof.append({'root':name,'shared_rigid_delta_matrix':[list(r) for r in delta],'max_world_matrix_error':error,'determinant':a.determinant(),'all_children_rigid':True})
table=D['AFTER Stainless table 60x30 oven and Nemco'];wall=D['AFTER Original Subway customer screen 206in x 4in'];T=bb(table);W=bb(wall);oven=D['AFTER Lincoln V2500 1353 QS oven'];nemco=D['AFTER Nemco 9020 chiller'];OB=bb(oven);NB=bb(nemco);assert abs(simple(T)['inches'][1]-30)<.001;assert abs(T[0].y-W[1].y)<1e-6
contact=[]
for f in [x for x in group(oven) if x.type=='MESH' and x.name.startswith('AFTER Oven | Foot')]+[x for x in group(nemco) if x.type=='MESH' and 'Qualitative rubber foot' in x.name]:
 b=bounds([f]);hits=0
 for x in [b[0].x,b[1].x]:
  for y in [b[0].y,b[1].y]:
   p=Vector((x,y,b[0].z))
   for t in group(table):
    if t.type!='MESH':continue
    inv=t.matrix_world.inverted();hit,pt,_,_=t.ray_cast(inv@(p+Vector((0,0,.002))),inv.to_3x3()@Vector((0,0,-1)),distance=.01)
    if hit and abs((t.matrix_world@pt).z-p.z)<.00002:hits+=1;break
 contact.append({'name':f.name,'supported_corners':hits})
assert len(contact)==8 and sum(x['supported_corners'] for x in contact)==32
clearances=[]
for o in group(oven):
 if o.type!='MESH':continue
 b=bounds([o]);g=[max(0,b[0][k]-W[1][k],W[0][k]-b[1][k]) for k in range(3)];clearances.append((math.sqrt(sum(v*v for v in g))/I,o.name,[v/I for v in g]))
clearances.sort();assert clearances[0][0]>=6
control=bb(D['AFTER Oven | Control panel face']);cb=bb(D['AFTER Cold prep well']);report={'status':'passed','native_sha256':hashlib.sha256((C/'scene.blend').read_bytes()).hexdigest(),'rigid_transform_proofs':proof,'all_meshes_materials_and_unmoved_objects_unchanged':True,'table_inches':simple(T)['inches'],'wall_support_gap_inches':(T[0].y-W[1].y)/I,'foot_contacts':contact,'minimum_conservative_pony_surface_clearance_inches':clearances[0][0],'limiting_part':clearances[0][1],'limiting_axis_separations_inches':clearances[0][2],'controls_from_employee_table_edge_inches':(T[1].y-(control[0].y+control[1].y)/2)/I,'controls_to_cold_inches':(cb[0].x-control[1].x)/I,'oven_aisle_projection_beyond_support_inches':(OB[1].y-T[1].y)/I,'nemco_rear_pony_gap_inches':(NB[0].y-W[1].y)/I,'same_height_horizontal_wall_clearance_note':'Minimum proof uses actual finite-height pony. It does not claim a6in horizontal plan gap to an infinitely tall wall.','door_room_seating_unchanged':True}
(O/'native-independent-verification.json').write_text(json.dumps(report,indent=2));print(json.dumps(report,indent=2))
