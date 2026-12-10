import bpy,json,sys,hashlib
from pathlib import Path
from mathutils import Vector
from mathutils.bvhtree import BVHTree
sys.path.insert(0,str(Path(__file__).parent));from helpers import *
O=Path('output');C=Path('input/candidate');R=json.loads((C/'revision-manifest.json').read_text());N=C/'scene.blend';h=hashlib.sha256(N.read_bytes()).hexdigest()
bpy.ops.wm.open_mainfile(filepath=str(N.resolve()));S=bpy.context.scene;bpy.context.view_layer.update();D=bpy.data.objects;report={}
def tree(obs):
 verts=[];faces=[]
 for o in obs:
  ev=o.evaluated_get(bpy.context.evaluated_depsgraph_get());me=ev.to_mesh();j=len(verts);verts.extend(ev.matrix_world@v.co for v in me.vertices);faces.extend([j+i for i in p.vertices] for p in me.polygons);ev.to_mesh_clear()
 return BVHTree.FromPolygons(verts,faces),verts
tables=sorted([o for o in S.objects if o.type=='EMPTY' and o.name.startswith('AFTER Dining table')],key=lambda o:center(o).x);chairs=[o for o in S.objects if o.type=='EMPTY' and o.name.startswith('AFTER Black four leg chair')]
assert len(tables)==6 and len(chairs)==20
assert all(abs((bb(t)[1].x-bb(t)[0].x)/I-30)<.001 for t in tables)
assert all(abs((bb(t)[1].y-bb(t)[0].y)/I-(48 if j<4 else 24))<.001 for j,t in enumerate(tables))
ot=D['AFTER Stainless table 60x30 oven and Nemco'];wall=D['AFTER Original Subway customer screen 206in x 4in'];assert abs((bb(ot)[1].y-bb(ot)[0].y)/I-30)<.001;assert abs(bb(ot)[0].y-bb(wall)[1].y)<.000001
for n,hsh in R['all_unchanged_mesh_hashes'].items():assert meshhash(D[n])==hsh
for obj in R['restored_meshes']:
 if obj['restoration'] in ['Exact original mesh','Exact original vertex coordinates/topology/materials']:assert meshhash(D[obj['name']])==obj['source_v005_mesh_sha256']
report['restored_dimensions_inches']=simple(bb(ot))['inches'];report['all_unchanged_and_exact_restored_mesh_hashes_verified']=True
report['routes']={'front_route_inches':(-3.2591-max(bb(t)[1].y for t in tables[:3]))/I,'fourth_table_corridor_inches':(-3.8624-bb(tables[3])[1].y)/I,'rear_compact_route_inches':(-3.8624-max(bb(t)[1].y for t in tables[4:]))/I,'last_furniture_to_bathroom_inches':(14.92695-max(bb(r)[1].x for r in tables+chairs))/I}
# Five source product bottoms have actual mesh vertices in contact with real top.
roots=[o for o in S.objects if o.type=='EMPTY' and 'source_station_root' in o];station={o['source_station_root']:o for o in roots};top=station['Front_AG307_01'];topMeshes=[o for o in group(top) if o.type=='MESH'];support=[]
for n in [f'Front_DIC20DC_{i:02d}' for i in range(1,6)]:
 r=station[n];base=bb(r)[0].z;pts=[]
 for o in group(r):
  if o.type=='MESH':pts.extend(o.matrix_world@v.co for v in o.data.vertices if abs((o.matrix_world@v.co).z-base)<1e-6)
 unique={tuple(round(v,6) for v in p):p for p in pts};hits=0
 for p in unique.values():
  for t in topMeshes:
   inv=t.matrix_world.inverted();hit,pt,_,_=t.ray_cast(inv@(p+Vector((0,0,.002))),inv.to_3x3()@Vector((0,0,-1)),distance=.01)
   if hit and abs((t.matrix_world@pt).z-base)<.00002:hits+=1;break
 support.append({'burner':n,'actual_bottom_mesh_vertices':len(unique),'supported_vertices':hits,'plane_z':base});assert hits==len(unique) and hits>3
report['five_burner_support']=support
# Cold-unit punched grille has90holes per side at sourceY6.8..12.92in,
# Z7.6..12.72in,0.125in radius. Audit outward3in volume against actual meshes.
cold=D['AFTER Cold prep well'];cb=bb(cold);ventY=[cb[0].y+(15.5-13.045)*I,cb[0].y+(15.5-6.675)*I];zs=[7.475*I,12.845*I];ventTests=[]
for sign,face in [(-1,cb[0].x+.225*I),(1,cb[1].x-.225*I)]:
 xs=sorted([face,face+sign*3*I]);vs=[Vector((x,y,z)) for x in xs for y in ventY for z in zs];fs=[(0,1,3,2),(4,6,7,5),(0,4,5,1),(2,3,7,6),(0,2,6,4),(1,5,7,3)];vt=BVHTree.FromPolygons(vs,fs);hits=[]
 for root in [D['AFTER Stainless table 60x30 oven and Nemco'],D['AFTER Stainless table 12x30 dip well']]:
  for p in group(root):
   if p.type!='MESH':continue
   b=bounds([p]);lo=Vector((xs[0],ventY[0],zs[0]));hi=Vector((xs[1],ventY[1],zs[1]))
   if min(min(b[1][k],hi[k])-max(b[0][k],lo[k]) for k in range(3))<=1e-6:continue
   tr,verts=tree([p]);inside=any(all(lo[k]<v[k]<hi[k] for k in range(3)) for v in verts)
   if inside or tr.overlap(vt):hits.append(p.name)
 ventTests.append({'side':sign,'bounds_m':{'x':xs,'y':ventY,'z':zs},'actual_obstructions':hits})
report['cold_side_vent_keepouts']=ventTests

assert not any(x['actual_obstructions'] for x in ventTests)
oven=D['AFTER Lincoln V2500 1353 QS oven'];originalY=oven.location.y;oven.location.y-=R['oven_fit_conflict']['minimum_oven_wallward_translation_for_feet_inches']*I;bpy.context.view_layer.update()
collision=[]
for a in group(oven):
 if a.type!='MESH':continue
 ab=bounds([a])
 for b in group(wall):
  if b.type!='MESH':continue
  wb=bounds([b])
  if min(min(ab[1][k],wb[1][k])-max(ab[0][k],wb[0][k]) for k in range(3))<=1e-6:continue
  if tree([a])[0].overlap(tree([b])[0]):collision.append([a.name,b.name])
oven.location.y=originalY;bpy.context.view_layer.update();assert collision
report['hypothetical_fully_supported_oven_actual_wall_mesh_intersections']=collision
report['oven_fit_conflict']=R['oven_fit_conflict'];report['foot_contacts']=R['appliance_foot_support'];report['candidate_native_hash_unchanged']=hashlib.sha256(N.read_bytes()).hexdigest();assert report['candidate_native_hash_unchanged']==h
report['status']='passed_with_documented_oven_fit_conflict'
(O/'native-independent-verification.json').write_text(json.dumps(report,indent=2));print(json.dumps(report,indent=2))
