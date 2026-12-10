import bpy,json,sys,hashlib,math,struct,urllib.request
from pathlib import Path
from mathutils import Vector,Matrix
from mathutils.bvhtree import BVHTree
sys.path.insert(0,str(Path(__file__).parent));from helpers import *
O=Path('output');O.mkdir(exist_ok=True);IN=Path('input');IN.mkdir(exist_ok=True)
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
base='https://models.ronismacbar.com/models/subway-metro-centre-after-v007/'
for f,h in [('scene-08cd2cb52b6d.blend','08cd2cb52b6dd2d8decded6ff87c79b7ee7388ea8448acc1fca08df41ef00a43'),('f320c6cd661e.glb','f320c6cd661ecc1f8157e2e824cd1bfd6880ec566dd73b08a28f3ae35f545200')]:
 (IN/f).write_bytes(urllib.request.urlopen(base+f).read());assert sha(IN/f)==h
raw=(IN/'f320c6cd661e.glb').read_bytes();doc=json.loads(raw[20:20+struct.unpack_from('<I',raw,12)[0]]);web={n.get('name') for n in doc['nodes']}
bpy.ops.wm.open_mainfile(filepath=str((IN/'scene-08cd2cb52b6d.blend').resolve()));S=bpy.context.scene;D=bpy.data.objects;bpy.context.view_layer.update()
oven=D['AFTER Lincoln V2500 1353 QS oven'];nemco=D['AFTER Nemco 9020 chiller'];table=D['AFTER Stainless table 60x30 oven and Nemco'];wall=D['AFTER Original Subway customer screen 206in x 4in'];cold=D['AFTER Cold prep well'];T=bb(table);W=bb(wall);C=bb(cold);original=oven.matrix_world.copy();nm=nemco.matrix_world.copy();pivot=center(oven)
baseFP={o.name:fingerprint(o) for o in S.objects};meshFP={o.name:meshhash(o) for o in S.objects if o.type=='MESH'};matFP={m.name:matfinger(m) for m in bpy.data.materials};allowed={o.name for r in [oven,nemco] for o in group(r)}
feet=[o for o in group(oven) if o.type=='MESH' and o.name.startswith('AFTER Oven | Foot')];nf=[o for o in group(nemco) if o.type=='MESH' and 'Qualitative rubber foot' in o.name];assert len(feet)==len(nf)==4
rot=Matrix.Translation(pivot)@Matrix.Rotation(-math.pi/2,4,'Z')@Matrix.Translation(-pivot);oven.matrix_world=rot@original;bpy.context.view_layer.update();B=bb(oven);F=bounds(feet);dx=C[0].x-24*I-B[1].x;dy=T[1].y-F[1].y-.02*I
oven.matrix_world=Matrix.Translation((dx,dy,0))@rot@original;bpy.context.view_layer.update();OB=bb(oven);NB=bb(nemco);ndx=OB[0].x-6*I-NB[1].x;nemco.matrix_world=Matrix.Translation((ndx,0,0))@nm;bpy.context.view_layer.update()
def contacts(fs):
 res=[]
 for f in fs:
  b=bounds([f]);hits=0
  for x in [b[0].x,b[1].x]:
   for y in [b[0].y,b[1].y]:
    p=Vector((x,y,b[0].z))
    for t in group(table):
     if t.type!='MESH':continue
     inv=t.matrix_world.inverted();hit,pt,_,_=t.ray_cast(inv@(p+Vector((0,0,.002))),inv.to_3x3()@Vector((0,0,-1)),distance=(inv.to_3x3()@Vector((0,0,-.01))).length)
     if hit and abs((t.matrix_world@pt).z-p.z)<.00002:hits+=1;break
  res.append({'name':f.name,'bounds':simple(b),'supported_corners':hits})
 return res

# Final bounded test uses the actual28.375in flat deck, not30in bullnose envelope.
dy-=.83*I-.02*I;oven.matrix_world=Matrix.Translation((dx,dy,0))@rot@original;bpy.context.view_layer.update();OB=bb(oven);contact=contacts(feet+nf)
wallverts=[];wallpolys=[]
for o in group(wall):
 if o.type!='MESH':continue
 ev=o.evaluated_get(bpy.context.evaluated_depsgraph_get());me=ev.to_mesh();j=len(wallverts);wallverts.extend(ev.matrix_world@v.co for v in me.vertices);wallpolys.extend([j+i for i in p.vertices] for p in me.polygons);ev.to_mesh_clear()
wt=BVHTree.FromPolygons(wallverts,wallpolys)
# Every oven point remains inside the pony's X extent. Minimize distance of
# triangle edges to the conservative pony YZ rectangle, retaining3D witness.
assert W[0].x<OB[0].x and OB[1].x<W[1].x
best=(1e9,None,None);witnesses=[]
for o in group(oven):
 if o.type!='MESH':continue
 ev=o.evaluated_get(bpy.context.evaluated_depsgraph_get());me=ev.to_mesh();me.calc_loop_triangles();vs=[ev.matrix_world@v.co for v in me.vertices]
 for tri in me.loop_triangles:
  for j in range(3):
   a=vs[tri.vertices[j]];b=vs[tri.vertices[(j+1)%3]];ts=[0,1]
   if abs(b.z-a.z)>1e-12:
    t=(W[1].z-a.z)/(b.z-a.z)
    if 0<t<1:ts.append(t)
   ts.sort()
   for t0,t1 in zip(ts,ts[1:]):
    aa=a+(b-a)*t0;bbp=a+(b-a)*t1;vv=bbp-aa
    if (aa.z+bbp.z)/2<=W[1].z:point=aa if aa.y<bbp.y else bbp
    else:
     denom=vv.y*vv.y+vv.z*vv.z;t=max(0,min(1,((W[1].y-aa.y)*vv.y+(W[1].z-aa.z)*vv.z)/denom)) if denom>1e-20 else 0;point=aa+vv*t
    low=math.hypot(max(0,point.y-W[1].y),max(0,point.z-W[1].z))
    if low<best[0]:best=(low,point.copy(),o.name)
 ev.to_mesh_clear()
pnt=best[1];nearest,normal,idx,distance=wt.find_nearest(pnt)
result={'status':'final_bounded_native_fit_measurement','table':simple(T),'table_flat_deck':simple(bounds([x for x in group(table) if x.type=='MESH' and 'Top | 84in' in x.name])),'edge_inset_inches':.83,'oven_after':simple(OB),'oven_rotation_degrees':-90,'oven_translation_after_rotation_inches':[dx/I,dy/I,0],'nemco_translation_inches':[ndx/I,0,0],'foot_contacts':contact,'supported_corners':sum(x['supported_corners'] for x in contact),'minimum_oven_mesh_to_conservative_pony_box_inches':best[0]/I,'limiting_part':best[2],'oven_witness_point_m':list(pnt),'actual_nearest_pony_point_m':list(nearest),'actual_witness_surface_distance_inches':distance/I,'actual_six_inch_clearance_shortfall_inches':max(0,6-distance/I),'horizontal_witness_gap_inches':abs(pnt.y-nearest.y)/I,'vertical_witness_gap_inches':abs(pnt.z-nearest.z)/I,'table_flat_edge_inset_inches':(T[1].y-bounds([x for x in group(table) if x.type=='MESH' and 'Top | 84in' in x.name])[1].y)/I,'all_meshes_unchanged':all(meshhash(D[n])==h for n,h in meshFP.items()),'no_scene_saved_or_published':True}
(O/'final-quarter-turn-measurement.json').write_text(json.dumps(result,indent=2));print(json.dumps(result,indent=2))
