import bpy,json,math,sys,hashlib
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
# Real native reopen dimensions and exact fixed anchor.
tables=sorted([o for o in S.objects if o.type=='EMPTY' and o.name.startswith('AFTER Dining table')],key=lambda o:center(o).x);chairs=[o for o in S.objects if o.type=='EMPTY' and o.name.startswith('AFTER Black four leg chair')]
assert len(tables)==6 and len(chairs)==20
assert list(center(tables[0]))==R['checks']['seating']['anchor']['center'];assert [list(r) for r in tables[0].matrix_world]==R['checks']['seating']['anchor']['matrix']
assert all(abs((bb(t)[1].x-bb(t)[0].x)/I-30)<.001 for t in tables)
assert all(abs((bb(t)[1].y-bb(t)[0].y)/I-(48 if j<4 else 24))<.001 for j,t in enumerate(tables))
report['native_seating_verified']=True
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
# Source16in base plate versus exact half tuck, independent real-mesh replay.
collisions=[]
for t in tables:
 plates=[p for p in group(t) if p.type=='MESH' and abs(bounds([p])[0].z-.03362)<.00002 and abs(bounds([p])[1].z-.04124)<.00002]
 assert len(plates)==1;tplate=plates[0];tr,verts=tree([tplate]);cx=center(t).x;verts=[Vector((cx+(v.x-cx)*16/14,v.y,v.z)) for v in verts];faces=[list(p.vertices) for p in tplate.data.polygons];originalTree=BVHTree.FromPolygons(verts,faces)
 cs=[D[v['chair']] for v in R['checks']['seating']['tuck'] if v['table']==t.name]
 for c in cs:
  pairs=[]
  for p in group(c):
   if p.type=='MESH' and tree([p])[0].overlap(originalTree):pairs.append(p.name)
  if pairs:collisions.append({'chair':c.name,'reconstructed_source_base_intersections':pairs})
report['source_base_half_tuck_conflicts']=collisions
# Temporarily restore PRE-TUCK chair positions; no table moves.
for v in R['checks']['seating']['tuck']:
 c=D[v['chair']];t=D[v['table']];side=-1 if center(c).x<center(t).x else 1;c.location.x+=side*v['tuck_translation_inches']*I
bpy.context.view_layer.update();contacts=[]
for a,b in zip(tables,tables[1:]):
 def back(t):
  cs=[D[v['chair']] for v in R['checks']['seating']['tuck'] if v['table']==t.name]
  return [p for c in cs for p in group(c) if p.type=='MESH' and bounds([p])[1].z>.55]
 bt,bv=tree(back(b));at,av=tree(back(a));distance=min(bt.find_nearest(v)[3] for v in av);contacts.append(distance);assert distance<.00002
report['pre_tuck_actual_back_mesh_min_distances_m']=contacts
assert hashlib.sha256(N.read_bytes()).hexdigest()==h;report['candidate_native_hash_unchanged']=h;report['status']='passed' if not any(x['actual_obstructions'] for x in ventTests) else 'vent_support_adjustment_needed'
(O/'native-independent-verification.json').write_text(json.dumps(report,indent=2));print(json.dumps(report,indent=2))
