"""Restore rejected geometry; rigid positioning only. Exact infeasible oven fit is disclosed."""
import bpy,json,math,hashlib,struct,sys
from pathlib import Path
from mathutils import Vector
from mathutils.bvhtree import BVHTree
sys.path.insert(0,str(Path(__file__).parent));from helpers import *
O=Path('output');O.mkdir(exist_ok=True)
V5=Path('public/models/subway-metro-centre-after-v005/scene-ec951700ae65.blend');V6=Path('public/models/subway-metro-centre-after-v006/scene-4f7e64906885.blend');G=V6.parent/'291086ace327.glb'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
expected={V5:'ec951700ae65e68a24c26ded0283d3802e37b2e11728b005f12eed340ca30531',V6:'4f7e64906885f700bd495e2544f7e8015e26c7a85e1c8fb929433524abef723f',G:'291086ace32711ef356bb06fdb15720977af41f52b7abb389e00551bed8c00b3'}
for p,h in expected.items():assert sha(p)==h
bpy.ops.wm.open_mainfile(filepath=str(V5.resolve()));bpy.context.view_layer.update()
sourceObjects={o for r in bpy.context.scene.objects if r.type=='EMPTY' and (r.name.startswith('AFTER Dining table') or r.name=='AFTER Stainless table 60x30 oven and Nemco') for o in group(r)}
source={o.name:{'verts':[list(v.co) for v in o.data.vertices],'hash':meshhash(o),'world':[list(r) for r in o.matrix_world],'bounds':simple(bounds([o]))} for o in sourceObjects if o.type=='MESH'}
sourceRoles={meshhash(o):o.name.split(' | ')[-1] for o in group(bpy.data.objects['AFTER Dining table 01 48x30']) if o.type=='MESH'}
for v in source.values():v['role']=sourceRoles.get(v['hash'],'')
bpy.ops.wm.open_mainfile(filepath=str(V6.resolve()));S=bpy.context.scene;D=bpy.data.objects;bpy.context.view_layer.update()
baseline={o.name:fingerprint(o) for o in S.objects};shapes={o.name:meshhash(o) for o in S.objects if o.type=='MESH'};mats={m.name:matfinger(m) for m in bpy.data.materials};allowed=set();shapeAllowed=set();restored=[]
def permit(r,shape=False):
 allowed.update(o.name for o in group(r))
 if shape:shapeAllowed.update(o.name for o in group(r))
ot=D['AFTER Stainless table 60x30 oven and Nemco'];oven=D['AFTER Lincoln V2500 1353 QS oven'];nemco=D['AFTER Nemco 9020 chiller'];wall=D['AFTER Original Subway customer screen 206in x 4in'];wallY=bb(wall)[1].y
beforeTable=simple(bb(ot));permit(ot,True)
for o in group(ot):
 if o.type!='MESH':continue
 src=source[o.name];assert len(src['verts'])==len(o.data.vertices);o.data=o.data.copy()
 for v,co in zip(o.data.vertices,src['verts']):v.co=co
 o.data.update();assert meshhash(o)==src['hash'];restored.append({'name':o.name,'source_v005_mesh_sha256':src['hash'],'restoration':'Exact original vertex coordinates/topology/materials'})
bpy.context.view_layer.update();restoredTable=simple(bb(ot));shift=wallY-bb(ot)[0].y;ot.location.y+=shift;bpy.context.view_layer.update()
assert abs((bb(ot)[1].y-bb(ot)[0].y)/I-30)<.001;assert abs(bb(ot)[0].y-wallY)<1e-6
assert abs((bb(ot)[1].x-bb(ot)[0].x)/I-102.25)<.001
for key in ['support_design_v006']: 
 if key in ot:del ot[key]
ot['depth_inches']=30;ot['oven_support_revision']='v007 restored exact v005102.25x30in support and translated rearward. Oven fit remains unresolved; two front feet cannot be supported while retaining fixed pony and combustible-surface allowance.'
ot['provenance']='Owner-selected102.25in length retained; rejected v006 depth extension reversed using immutable v005 meshes.'
permit(oven);oven['support_placement']='v007 fixed original-size30in table is wall-flush. Oven stays6in from unverified-combustibility pony. Two front feet overhang support by7.210in; no feasible rigid Y placement with full support and unchanged wall.'
# Restore16in original floorplate width and glide geometry. Keep only prior24in tabletop/compact-length selection.
tables=sorted([o for o in S.objects if o.type=='EMPTY' and o.name.startswith('AFTER Dining table')],key=lambda o:center(o).x)
chairs=[o for o in S.objects if o.type=='EMPTY' and o.name.startswith('AFTER Black four leg chair')];assert len(tables)==6 and len(chairs)==20
anchor=[list(r) for r in tables[0].matrix_world];tableMatrices={t.name:[list(r) for r in t.matrix_world] for t in tables};plateProof=[]
for j,t in enumerate(tables):
 permit(t,True);cx=center(t).x
 parts=[o for o in group(t) if o.type=='MESH' and ('Base floor plate' in source[o.name]['role'] or 'Floor glide' in source[o.name]['role'])]
 for o in parts:
  src=source[o.name];o.data=o.data.copy()
  if j<4:
   for v,co in zip(o.data.vertices,src['verts']):v.co=co
   o.data.update();assert meshhash(o)==src['hash']
  else:
   # Copy original source world X relative to source object origin. Retain compact Y/Z exactly.
   inv=o.matrix_world.inverted();sm=Matrix(src['world']);delta=o.matrix_world.translation-sm.translation
   for v,co in zip(o.data.vertices,src['verts']):
    w=o.matrix_world@v.co;w.x=(sm@Vector(co)).x+delta.x;v.co=inv@w
   o.data.update()
  restored.append({'name':o.name,'source_v005_mesh_sha256':src['hash'],'restoration':'Exact original mesh' if j<4 else 'Restore native16in width/glide X, retain authorized compact length layout'})
 bpy.context.view_layer.update();p=next(o for o in parts if 'Base floor plate' in source[o.name]['role']);pb=simple(bounds([p]));assert abs(pb['inches'][0]-16)<.001;plateProof.append({'table':t.name,'plate':pb})
 t['base_floor_plate_width_inches']=16;t['provenance']='v007 native16in floorplate width restored. Original chairs tuck by rigid translation only; compact24in tabletop length selection retained.';t['seating_layout']='Six tables and20unscaled chairs, fixed table centers; closest collision-free chair tuck.'
# Exact evaluated mesh intersections, cached only for static table geometry.
def tr(o):
 ev=o.evaluated_get(bpy.context.evaluated_depsgraph_get());me=ev.to_mesh();v=[ev.matrix_world@x.co for x in me.vertices];f=[list(x.vertices) for x in me.polygons];ev.to_mesh_clear();return BVHTree.FromPolygons(v,f)
def hits(c,t):
 bpy.context.view_layer.update();out=[]
 for a in group(c):
  if a.type!='MESH':continue
  ab=bounds([a]);at=None
  for b in group(t):
   if b.type!='MESH':continue
   bbx=bounds([b])
   if min(min(ab[1][k],bbx[1][k])-max(ab[0][k],bbx[0][k]) for k in range(3))<=.000001:continue
   if at is None:at=tr(a)
   if at.overlap(tr(b)):out.append([a.name,b.name])
 return out
seating=[]
for c in chairs:
 t=min(tables,key=lambda t:abs(center(t).x-center(c).x));side=-1 if center(c).x<center(t).x else 1;permit(c);initial=c.location.x;startHits=hits(c,t)
 if startHits:
  lo=0;hi=.1*I
  while True:
   c.location.x=initial+side*hi
   if not hits(c,t):break
   hi+=.1*I;assert hi<8*I
  lo=max(0,hi-.1*I)
  for _ in range(14):
   mid=(lo+hi)/2;c.location.x=initial+side*mid
   if hits(c,t):lo=mid
   else:hi=mid
  c.location.x=initial+side*(hi+.02*I)
 bpy.context.view_layer.update();assert not hits(c,t)
 seats=[o for o in group(c) if o.type=='MESH' and abs((bounds([o])[1].z-bounds([o])[0].z)-.0635)<.00002 and abs(bounds([o])[0].z-.4324)<.00002];assert len(seats)==1
 sb=bounds(seats);tb=bb(t);over=min(sb[1].x,tb[1].x)-max(sb[0].x,tb[0].x)
 seating.append({'chair':c.name,'table':t.name,'outward_translation_inches':abs(c.location.x-initial)/I,'seat_overlap_inches':over/I,'seat_depth_inches':(sb[1].x-sb[0].x)/I,'half_tuck_original_plate_intersections':startHits})
assert [list(r) for r in tables[0].matrix_world]==anchor
assert all([list(r) for r in t.matrix_world]==tableMatrices[t.name] for t in tables)
# Audit feet on actual support, preserving no-guess clearance and longitudinal positions.
feet=[]
for r,prefix in [(oven,'Foot'),(nemco,'Qualitative rubber foot')]:
 for f in [o for o in group(r) if o.type=='MESH' and o.name.split(' | ')[-1].startswith(prefix)]:
  fb=bounds([f]);count=0
  for x in [fb[0].x,fb[1].x]:
   for y in [fb[0].y,fb[1].y]:
    for top in [o for o in group(ot) if o.type=='MESH' and 'Top |' in o.name]:
     inv=top.matrix_world.inverted();hit,pt,_,_=top.ray_cast(inv@Vector((x,y,fb[0].z+.002)),inv.to_3x3()@Vector((0,0,-1)),distance=.01)
     if hit and abs((top.matrix_world@pt).z-fb[0].z)<.00002:count+=1;break
  feet.append({'name':f.name,'supported_corners':count,'front_overhang_inches':max(0,(fb[1].y-bb(ot)[1].y)/I),'bounds':simple(fb)})
frontFoot=max(x['bounds']['max'][1] for x in feet if x['name'].startswith('AFTER Oven'))
needed=frontFoot-bb(ot)[1].y;gap=bb(oven)[0].y-wallY
fit={'minimum_oven_wallward_translation_for_feet_inches':needed/I,'maximum_translation_retaining6in_clearance_inches':(gap-6*I)/I,'rear_housing_penetration_at_minimum_supported_offset_inches':(needed-gap)/I,'wall_height_inches':bb(wall)[1].z/I,'rear_housing_bottom_inches':bounds([D['AFTER Oven | UNRESOLVED rear service housing']])[0].z/I,'resolution':'No feasible unchanged orientation rigid Y offset. Support correction completed independently; oven retains existing6in gap,2front feet remain unsupported. Do not install from this visualization.'}
assert needed>gap and needed>0;assert sum(x['supported_corners'] for x in feet)==24
# Full scene mesh and transform preservation outside the exact roots.
changes=[n for n,h in baseline.items() if fingerprint(D[n])!=h];assert set(changes)<=allowed,set(changes)-allowed
shapeChanges=[n for n,h in shapes.items() if meshhash(D[n])!=h];assert set(shapeChanges)<=shapeAllowed,set(shapeChanges)-shapeAllowed
assert all(matfinger(bpy.data.materials[n])==h for n,h in mats.items())
raw=G.read_bytes();doc=json.loads(raw[20:20+struct.unpack_from('<I',raw,12)[0]]);web={n.get('name') for n in doc['nodes']}
# Chair pair and architecture checks after backing off from native plates.
chairPairs=[]
for i,c in enumerate(chairs):
 for other in chairs[i+1:]:
  a=bb(c);b=bb(other)
  if min(min(a[1][k],b[1][k])-max(a[0][k],b[0][k]) for k in range(3))>1e-5:
   h=hits(c,other)
   if h:chairPairs.extend(h)
assert not chairPairs
arch=[o for o in S.objects if o.type=='MESH' and o.name in web and not o.name.startswith('AFTER') and any(k in o.name.lower() for k in ['wall','door','walk-in','soffit','header'])];ac=[]
for r in [ot]+chairs:
 for a in arch:
  rb=bb(r);ab=bounds([a])
  if min(min(rb[1][k],ab[1][k])-max(rb[0][k],ab[0][k]) for k in range(3))<=1e-5:continue
  ac.extend(hits(r,a))
assert not ac,ac
S['revision']='Subway AFTER v007 original-size support correction';S['seating_status']='Six tables20native chairs,16in source base widths restored, closest collision-free tuck.'
report={'status':'support_correction_with_documented_oven_fit_conflict','source_hashes':{str(p):h for p,h in expected.items()},'table_before':beforeTable,'table_restored_before_translation':restoredTable,'table_after':simple(bb(ot)),'table_translation_inches':[0,shift/I,0],'wall_interior_y_m':wallY,'wall_contact_gap_inches':(bb(ot)[0].y-wallY)/I,'appliance_foot_support':feet,'oven_fit_conflict':fit,'seating':seating,'plates':plateProof,'restored_meshes':restored,'changed_objects':changes,'shape_changes':shapeChanges,'unintended_original_changes':[],'materials_unchanged':True,'table_anchor_unchanged':True,'all_table_matrices_unchanged':True,'chair_pair_intersections':chairPairs,'architecture_intersections':ac,'all_unchanged_mesh_hashes':{n:h for n,h in shapes.items() if n not in shapeChanges},'fixed_longitudinal_order':'Oven stays at back-kitchen table end, Nemco stays front/right with24in separation; all X coordinates preserved.','remaining_front_line':'v006 cold4in rear gap, dip/steam wall contacts, entire burner station and all unrelated objects remain exactly unchanged.'}
(O/'revision-manifest.json').write_text(json.dumps(report,indent=2))
saved={o.name:fingerprint(o) for o in S.objects};bpy.ops.wm.save_as_mainfile(filepath=str((O/'scene.blend').resolve()),compress=True);bpy.ops.wm.open_mainfile(filepath=str((O/'scene.blend').resolve()));S=bpy.context.scene;bpy.context.view_layer.update();assert all(fingerprint(bpy.data.objects[n])==h for n,h in saved.items());report['native_reopen_fingerprint_match']=True
for p,h in expected.items():assert sha(p)==h
for o in S.objects:
 if o.type=='MESH':o.hide_render=o.name not in web
bpy.ops.object.select_all(action='DESELECT')
for o in S.objects:
 if o.type=='MESH' and not o.hide_render:
  o.hide_set(False);o.select_set(True);par=o.parent
  while par:par.hide_set(False);par.select_set(True);par=par.parent
bpy.ops.export_scene.gltf(filepath=str(O/'model.glb'),export_format='GLB',use_selection=True,export_extras=False,export_apply=True,export_cameras=False,export_lights=False,export_animations=False)
S.render.engine='CYCLES';S.cycles.device='CPU';S.cycles.samples=12;S.cycles.use_denoising=True;S.render.resolution_x=1400;S.render.resolution_y=900;S.render.resolution_percentage=100
views=[('01-wall-table-employee',(4.7,-.7,1.7),(4.7,-2.9,.65),30,None),('02-wall-table-front',(4.6,-4.8,1.8),(4.8,-2.8,.75),28,None),('03-wall-table-above',(4.8,-2.8,8),(4.8,-2.8,0),24,3.8),('04-native-base-tuck',(4.65,-4.35,.52),(4.3,-5.3,.20),22,None),('05-dining-above',(9,-4.6,18),(9,-4.6,0),24,14),('06-oven-fit-detail',(6.45,-1.75,1.15),(5.7,-2.8,.94),30,None)]
for name,loc,target,lens,ortho in views:
 d=bpy.data.cameras.new(name);o=bpy.data.objects.new(name,d);S.collection.objects.link(o);o.location=loc;o.rotation_euler=(Vector(target)-o.location).to_track_quat('-Z','Y').to_euler();d.lens=lens;d.clip_start=.02
 if ortho:d.type='ORTHO';d.ortho_scale=ortho
 for n in ['Service front drywall soffit','Menu header actual source line','Beverage drywall soffit']:bpy.data.objects[n].hide_render=bool(ortho)
 S.camera=o;S.render.filepath=str(O/(name+'.png'));bpy.ops.render.render(write_still=True)
report['files']={p.name:{'bytes':p.stat().st_size,'sha256':sha(p)} for p in O.iterdir() if p.name in ['scene.blend','model.glb'] or p.suffix=='.png'};(O/'revision-manifest.json').write_text(json.dumps(report,indent=2));print('V007_CORRECTION_COMPLETE_WITH_EXACT_FIT_CONFLICT')
