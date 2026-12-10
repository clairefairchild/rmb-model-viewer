import bpy,json,sys,hashlib,math,urllib.request
from pathlib import Path
from mathutils import Vector,Matrix
from mathutils.bvhtree import BVHTree
sys.path.insert(0,str(Path(__file__).parent));from helpers import *
O=Path('output');O.mkdir(exist_ok=True)
url='https://models.ronismacbar.com/models/subway-metro-centre-after-v007/scene-08cd2cb52b6d.blend';src=Path('input/v007.blend');src.parent.mkdir(exist_ok=True);src.write_bytes(urllib.request.urlopen(url).read());sourcehash=hashlib.sha256(src.read_bytes()).hexdigest();assert sourcehash=='08cd2cb52b6dd2d8decded6ff87c79b7ee7388ea8448acc1fca08df41ef00a43'
bpy.ops.wm.open_mainfile(filepath=str(src.resolve()));D=bpy.data.objects
oven=D['AFTER Lincoln V2500 1353 QS oven'];nemco=D['AFTER Nemco 9020 chiller'];table=D['AFTER Stainless table 60x30 oven and Nemco'];wall=D['AFTER Original Subway customer screen 206in x 4in'];cold=D['AFTER Cold prep well'];T=bb(table);W=bb(wall);C=bb(cold);original=oven.matrix_world.copy();nm=nemco.matrix_world.copy();pivot=center(oven);feet=[x for x in group(oven) if x.type=='MESH' and x.name.startswith('AFTER Oven | Foot')];assert len(feet)==4
baseline={x.name:fingerprint(x) for x in D};meshes={x.name:meshhash(x) for x in D if x.type=='MESH'}
def tree(o):
 ev=o.evaluated_get(bpy.context.evaluated_depsgraph_get());m=ev.to_mesh();v=[ev.matrix_world@x.co for x in m.vertices];f=[list(x.vertices) for x in m.polygons];r=BVHTree.FromPolygons(v,f);ev.to_mesh_clear();return r
static=[x for r in [wall,cold] for x in group(r) if x.type=='MESH'];st={x.name:tree(x) for x in static}
def collisions(a,others):
 hits=[]
 for x in a:
  if x.type!='MESH':continue
  xb=bounds([x])
  for y in others:
   yb=bounds([y])
   if min(min(xb[1][k],yb[1][k])-max(xb[0][k],yb[0][k]) for k in range(3))<=1e-6:continue
   if tree(x).overlap(st[y.name] if y.name in st else tree(y)):hits.append([x.name,y.name])
 return hits
def supported(contactfeet=None):
 res=[]
 for f in (contactfeet or feet):
  b=bounds([f]);hitn=0
  for x in [b[0].x,b[1].x]:
   for y in [b[0].y,b[1].y]:
    p=Vector((x,y,b[0].z));ok=False
    for t in group(table):
     if t.type!='MESH':continue
     inv=t.matrix_world.inverted();hit,pt,_,_=t.ray_cast(inv@(p+Vector((0,0,.002))),inv.to_3x3()@Vector((0,0,-1)),distance=.01)
     if hit and abs((t.matrix_world@pt).z-p.z)<.00002:ok=True;break
    hitn+=int(ok)
  res.append({'name':f.name,'bounds':simple(b),'supported_corners':hitn})
 return res
report={'source_url':url,'source_sha256':sourcehash,'table':simple(T),'wall':simple(W),'cold':simple(C),'source_parts':[{'name':x.name,'bounds':simple(bounds([x]))} for x in group(oven) if x.type=='MESH'],'orientations':[]}
for deg in [0,90,-90,180]:
 rot=Matrix.Translation(pivot)@Matrix.Rotation(math.radians(deg),4,'Z')@Matrix.Translation(-pivot);oven.matrix_world=rot@original;bpy.context.view_layer.update();B=bb(oven);F=bounds(feet)
 # Translation interval from exact support footprint, with housing kept at kitchen-most endpoint.
 dx=min(T[1].x-B[1].x,T[1].x-F[1].x);dylo=T[0].y-F[0].y;dyhi=T[1].y-F[1].y;walllo=W[1].y+6*I-B[0].y
 trials=[]
 for label,dy in [('supported_with_0.02in_edge_inset',dyhi-.02*I),('six_inch_wall_clearance',walllo)]:
  oven.matrix_world=Matrix.Translation((dx,dy,0))@rot@original;bpy.context.view_layer.update();NB=bb(oven);NF=bounds(feet)
  trials.append({'label':label,'translation_after_rotation_inches':[dx/I,dy/I,0],'oven':simple(NB),'feet':simple(NF),'wall_envelope_gap_inches':(NB[0].y-W[1].y)/I,'front_foot_overhang_inches':max(0,(NF[1].y-T[1].y)/I),'rear_foot_overhang_inches':max(0,(T[0].y-NF[0].y)/I),'contact':supported(),'actual_wall_cold_intersections':collisions(group(oven),static),'front_vector':list(rot.to_3x3()@Vector((0,1,0))),'right_vector':list(rot.to_3x3()@Vector((-1,0,0)))})
 report['orientations'].append({'degrees':deg,'support_y_translation_interval_inches':[dylo/I,dyhi/I],'six_inch_min_y_translation_inches':walllo/I,'minimum_support_depth_with_six_inch_wall_gap_inches':(F[1].y-B[0].y)/I+6,'clearance_shortfall_inches':max(0,(walllo-dyhi)/I),'trials':trials})
# Only 180 degrees can retain six inches with all feet on unchanged support.
# Place it 24 inches before adjacent cold equipment, respecting its reversed right side.
rot=Matrix.Translation(pivot)@Matrix.Rotation(math.pi,4,'Z')@Matrix.Translation(-pivot)
oven.matrix_world=rot@original;bpy.context.view_layer.update();B=bb(oven);F=bounds(feet)
dx=C[0].x-24*I-B[1].x;dy=T[1].y-F[1].y-.02*I
oven.matrix_world=Matrix.Translation((dx,dy,0))@rot@original;bpy.context.view_layer.update();OB=bb(oven)
NB=bb(nemco);ndx=OB[0].x-6*I-NB[1].x
nemco.matrix_world=Matrix.Translation((ndx,0,0))@nm;bpy.context.view_layer.update();NB=bb(nemco)
nfeet=[x for x in group(nemco) if x.type=='MESH' and 'Qualitative rubber foot' in x.name];assert len(nfeet)==4
nf=[]
for f in nfeet:
 b=bounds([f]);nf.append({'name':f.name,'bounds':simple(b),'inside_table_xy':all(T[0][k]-1e-6<=b[0][k] and b[1][k]<=T[1][k]+1e-6 for k in [0,1]),'bottom_on_top':abs(b[0].z-T[1].z)<.00002})
controls=[{'name':x.name,'bounds':simple(bounds([x]))} for x in group(oven) if x.type=='MESH' and any(w in x.name.lower() for w in ['control','button','display','fascia'])]
report['paired_180_degree_candidate']={'oven':simple(OB),'nemco':simple(NB),'oven_translation_after_rotation_inches':[dx/I,dy/I,0],'nemco_translation_inches':[ndx/I,0,0],'oven_foot_contacts':supported(),'nemco_feet':nf,'nemco_contact':supported(nfeet),'oven_to_pony_inches':(OB[0].y-W[1].y)/I,'oven_right_to_cold_inches':(C[0].x-OB[1].x)/I,'nemco_to_oven_inches':(OB[0].x-NB[1].x)/I,'nemco_rear_wall_gap_inches':(NB[0].y-W[1].y)/I,'actual_oven_nemco_intersections':collisions(group(oven),[x for x in group(nemco) if x.type=='MESH']),'actual_wall_cold_intersections':collisions(group(oven)+group(nemco),static),'controls':controls,'operating_front_vector':[0,-1,0],'employee_aisle_vector':[0,1,0],'controls_face_wall_not_employee_aisle':True}
rot=Matrix.Translation(pivot)@Matrix.Rotation(-math.pi/2,4,'Z')@Matrix.Translation(-pivot)
oven.matrix_world=rot@original;nemco.matrix_world=nm;bpy.context.view_layer.update();B=bb(oven);F=bounds(feet)
dx=C[0].x-24*I-B[1].x;dy=T[1].y-F[1].y-.02*I
oven.matrix_world=Matrix.Translation((dx,dy,0))@rot@original;bpy.context.view_layer.update();OB=bb(oven);NB=bb(nemco);ndx=OB[0].x-6*I-NB[1].x
nemco.matrix_world=Matrix.Translation((ndx,0,0))@nm;bpy.context.view_layer.update();NB=bb(nemco)
report['paired_minus90_conditional_candidate']={'oven':simple(OB),'nemco':simple(NB),'oven_translation_after_rotation_inches':[dx/I,dy/I,0],'nemco_translation_inches':[ndx/I,0,0],'oven_foot_contacts':supported(),'nemco_foot_bounds':[simple(bounds([x])) for x in nfeet],'nemco_contact':supported(nfeet),'oven_to_pony_inches':(OB[0].y-W[1].y)/I,'front_controls_to_cold_inches':(C[0].x-OB[1].x)/I,'nemco_to_oven_inches':(OB[0].x-NB[1].x)/I,'actual_oven_nemco_intersections':collisions(group(oven),[x for x in group(nemco) if x.type=='MESH']),'actual_wall_cold_intersections':collisions(group(oven)+group(nemco),static),'operating_front_vector':[1,0,0],'employee_aisle_vector':[0,1,0],'not_releaseable_six_inch_combustible_gap_not_met':True}
oven.matrix_world=original;nemco.matrix_world=nm;bpy.context.view_layer.update()
report['all_mesh_hashes_unchanged']=all(meshhash(D[n])==h for n,h in meshes.items());report['all_object_fingerprints_restored']=all(fingerprint(D[n])==h for n,h in baseline.items());report['source_hash_unchanged']=hashlib.sha256(src.read_bytes()).hexdigest()==sourcehash
assert report['all_mesh_hashes_unchanged'] and report['all_object_fingerprints_restored'] and report['source_hash_unchanged']
(O/'rigid-fit-study.json').write_text(json.dumps(report,indent=2));print(json.dumps({k:v for k,v in report.items() if k not in ['source_parts']},indent=2))
