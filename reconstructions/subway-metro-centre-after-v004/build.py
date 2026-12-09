"""Immutable v004, reverse placements only, preserve appliance chirality."""
import bpy,json,math,hashlib,struct
from pathlib import Path
from mathutils import Vector,Matrix
O=Path('output');O.mkdir(exist_ok=True);I=.0254
N=Path('public/models/subway-metro-centre-after-v003/scene-0ef87aa2eba2.blend');G=N.parent/'e87f882df57d.glb';B=Path('public/models/subway-metro-centre-existing-v001/scene-72303f40f85d.blend');T=Path('input/taquitos.glb')
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
expected={N:'0ef87aa2eba2451ba41dd0598bf8a80d5c719f301ef9533a801e4c78b3a82016',G:'e87f882df57d3f1e6d111aeb61195e17de0a5c00c245bf729b706e52de4afbe4',B:'72303f40f85d9b2a8cf8d7f666ef5849374e41f3f43956603a2eadb0daa010e8',T:'aa3ef8536e5f35ccb6b2ba5494852f4bf67b89d17a751fb4b20fd611c9b2a916'}
for p,h in expected.items():assert sha(p)==h,str(p)
def group(r):return [r]+list(r.children_recursive)
def bounds(obs):
 bpy.context.view_layer.update();ps=[o.matrix_world@Vector(c) for o in obs if o.type=='MESH' for c in o.bound_box];return [Vector([min(p[i] for p in ps) for i in range(3)]),Vector([max(p[i] for p in ps) for i in range(3)])]
def bb(r):return bounds(group(r))
def center(r):b=bb(r);return (b[0]+b[1])/2
def simple(b):return {'min':list(b[0]),'max':list(b[1]),'inches':list((b[1]-b[0])/I)}
def fingerprint(o,spatial=True):
 d={'type':o.type,'parent':o.parent.name if o.parent else None,'hide_render':o.hide_render,'hide_viewport':o.hide_viewport,'props':{k:str(v) for k,v in o.items()},'materials':[m.name if m else None for m in getattr(o.data,'materials',[])]}
 if spatial:d['world']=[list(r) for r in o.matrix_world];d['local']=[list(r) for r in o.matrix_local]
 if o.type=='MESH':d['vertices']=[list(v.co) for v in o.data.vertices];d['polys']=[(list(p.vertices),p.material_index,p.use_smooth) for p in o.data.polygons]
 return hashlib.sha256(json.dumps(d,sort_keys=True).encode()).hexdigest()
def meshhash(o):
 return hashlib.sha256(json.dumps({'v':[list(v.co) for v in o.data.vertices],'p':[(list(p.vertices),p.material_index,p.use_smooth) for p in o.data.polygons],'m':[m.name for m in o.data.materials if m]},sort_keys=True).encode()).hexdigest()
# Source BEFORE inspection, never saved. Long dining axes and screen skin recorded.
bpy.ops.wm.open_mainfile(filepath=str(B.resolve()));bpy.context.view_layer.update()
beforeDining={n:simple(bb(bpy.data.objects[n])) for n in ['ASSET_Large dining table 1','ASSET_Large dining table 2']}
assert all(v['inches'][1]>v['inches'][0] for v in beforeDining.values())
frontProof={'storefront':simple(bb(bpy.data.objects['ASSET_Storefront'])),'entry_glazing':simple(bounds([bpy.data.objects['Entry leaf glazing'],bpy.data.objects['Entry leaf glazing.001']])),'front_direction':'-X; source A-2 entrance at X=-0.12m'}
skins=[]
for o in group(bpy.data.objects['ASSET_ServiceLine']):
 if o.type=='MESH' and any(k in o.name for k in ['oak cabinet','brushed horizontal strip','edge trim','stainless top']):
  skins.append({'name':o.name,'bounds':simple(bounds([o])),'materials':[m.name for m in o.data.materials if m]})
# Source Taquitos pair offset in the employee-facing Subway frame, then reverse
# only the longitudinal offset, never individual mesh handedness/orientation.
bpy.ops.wm.read_factory_settings(use_empty=True);bpy.ops.import_scene.gltf(filepath=str(T.resolve()))
so=bpy.data.objects['Lineup_05_V2500-1353-QS'];sn=bpy.data.objects['Lineup_06_9020'];R=Matrix.Rotation(-math.pi/2,4,'Z')
sourceOffset=R.to_3x3()@(center(sn)-center(so));targetOffset=Vector((-sourceOffset.x,sourceOffset.y,sourceOffset.z))
sourcePair={'oven':simple(bb(so)),'nemco':simple(bb(sn)),'rotated_offset_inches':list(sourceOffset/I),'reversed_offset_inches':list(targetOffset/I),'operation':'Reverse X arrangement only, preserve +Y appliance fronts and geometry. Nemco is on oven left as viewed from its front.'}
bpy.ops.wm.open_mainfile(filepath=str(N.resolve()));S=bpy.context.scene;bpy.context.view_layer.update()
baseline={o.name:fingerprint(o) for o in S.objects};shapes={o.name:meshhash(o) for o in S.objects if o.type=='MESH'};beforeNames=set(baseline)
raw=G.read_bytes();doc=json.loads(raw[20:20+struct.unpack_from('<I',raw,12)[0]]);web={n.get('name') for n in doc['nodes']}
added=[];removed=[];allowed=set();shapeAllowed=set();renames={}
def permit(r,shape=False):
 allowed.update(o.name for o in group(r))
 if shape:shapeAllowed.update(o.name for o in group(r))
def empty(name):
 o=bpy.data.objects.new(name,None);S.collection.objects.link(o);added.append(o.name);return o
def box(name,lo,hi,mat,parent=None):
 bpy.ops.mesh.primitive_cube_add(size=1,location=(lo+hi)/2);o=bpy.context.object;o.name=name;o.dimensions=hi-lo;bpy.ops.object.transform_apply(location=False,rotation=False,scale=True);o.data.materials.append(bpy.data.materials[mat]);o.parent=parent;added.append(o.name);return o
# Four unchanged meshes rotate90deg to BEFORE's Y-long axis. Two chairs on each
# long side retain each original four-legged chair orientation and native scale.
tables=[];chairs=[];chairCopies=[]
for idx in range(1,5):
 t=bpy.data.objects[f'AFTER Dining table {idx:02d} 48x30'];permit(t);t.rotation_euler.z+=math.pi/2;t.location.y=-5.14;tables.append(t)
 for side in [-1,1]:
  c=bpy.data.objects[f'AFTER Black four leg chair {idx:02d} {side}'];permit(c);c.location=(t.location.x+side*(15*I+8.25*I+2*I),t.location.y-12*I,.026);chairs.append(c)
  bpy.context.view_layer.update();r=empty(f'AFTER Black four leg chair {idx:02d} {side} second');r.matrix_world=c.matrix_world.copy();r.location.y=t.location.y+12*I
  for k,v in c.items():r[k]=v
  for old in c.children_recursive:
   cp=old.copy();cp.data=old.data.copy() if old.data else None;cp.name=r.name+' | '+old.name.split(' | ')[-1];S.collection.objects.link(cp);cp.parent=r;cp.matrix_parent_inverse=old.matrix_parent_inverse.copy();cp.matrix_basis=old.matrix_basis.copy();added.append(cp.name);chairCopies.append([old.name,cp.name])
  chairs.append(r)
# Correct ONLY original48in end-wall thickness, maintain its centerline/run,
# height/material. Re-seat existing face devices by half the thickness difference.
w=bpy.data.objects['WALL_Service low end wall'];wm=bpy.data.objects['Service low end wall wall'];permit(w);shapeAllowed.add(wm.name);oldWall=simple(bounds([wm]));oldcenter=(oldWall['min'][0]+oldWall['max'][0])/2
for v in wm.data.vertices:v.co.y*=4/5
w['thickness']=4*I
for dev in w.children:
 if dev.type=='EMPTY' and dev.name.startswith('DEVICE_'):
  b=bb(dev);sign=1 if (b[0].x+b[1].x)/2>oldcenter else -1;mat=dev.matrix_world.copy();mat.translation.x-=sign*.5*I;dev.matrix_world=mat
# Longitudinal customer screen reuses exact original finish bands/cap dimensions
# and frontage. ONLY the skin remains, not the original deep equipment/cabinets.
wall=empty('AFTER Original Subway customer screen 206in x 4in');customer=min(x['bounds']['min'][1] for x in skins);back=customer+4*I;start=min(x['bounds']['min'][0] for x in skins);end=max(x['bounds']['max'][0] for x in skins)
wall['dimension_basis']='Original BEFORE206in customer frontage and cap height; explicit4in replacement screen depth. Original oak/steel appearance retained; no original cabinet equipment restored.';wall['thickness_inches']=4;wall['run_inches']=(end-start)/I;wall['height_inches']=max(x['bounds']['max'][2] for x in skins)/I
# Single continuous core avoids original cabinet-to-cabinet seams becoming gaps.
oak=next(x['materials'][0] for x in skins if 'oak cabinet' in x['name']);box('AFTER Thin screen continuous oak face',Vector((start,customer+.025,0)),Vector((end,back,.9725)),oak,wall)
for x in skins:
 if 'oak cabinet' in x['name']:continue
 lo=Vector(x['bounds']['min']);hi=Vector(x['bounds']['max'])
 if 'stainless top' in x['name']:lo.y=customer;hi.y=back
 else:
  # Preserve exact visible trim position, width and height. Trim remains outside
  # wood core but within overall four-inch screen envelope.
  assert lo.y>=customer-1e-6 and hi.y<=back
 box('AFTER Screen | '+x['name'],lo,hi,x['materials'][0],wall)
assert abs((bb(wall)[1].y-bb(wall)[0].y)/I-4)<.0001
# Reuse the48in table support, extend to60in with end details translated. Remove
# the separate36in chiller support; keep dip well12in with its actual opening.
ot=bpy.data.objects['AFTER Stainless table 48x30 reserved oven'];nt=bpy.data.objects['AFTER Stainless table 36x30 finishing'];permit(ot,True);permit(nt)
for o in group(nt):removed.append(o.name);bpy.data.objects.remove(o,do_unlink=True)
for o in group(ot):
 old=o.name;o.name=old.replace('48x30 reserved oven','60x30 oven and Nemco');renames[old]=o.name
 if o.type=='MESH':
  o.data=o.data.copy()
  for v in o.data.vertices:
   x=v.co.x;oldhalf=24*I;newhalf=30*I;edge=.14
   if x<-oldhalf+edge:v.co.x=x-(newhalf-oldhalf)
   elif x>oldhalf-edge:v.co.x=x+(newhalf-oldhalf)
   else:v.co.x=x*(newhalf-edge)/(oldhalf-edge)
ot['length_inches']=60;ot['depth_inches']=30;ot['oven_support_revision']='v004 single60x30in table for exact oven/Nemco, all8feet supported. Native appliances not resized.'
oven=bpy.data.objects['AFTER Lincoln V2500 1353 QS oven'];nemco=bpy.data.objects['AFTER Nemco 9020 chiller'];cold=bpy.data.objects['AFTER Cold prep well'];dt=bpy.data.objects['AFTER Stainless table 12x30 dip well'];dip=bpy.data.objects['AFTER Dip well'];steam=bpy.data.objects['AFTER Steam well']
for r in [oven,nemco,cold,dt,dip,steam]:permit(r)
# Pair is configured in a temporary local station; retain table Z and oven/Nemco
# common foot-pad plane. Shift enough in depth to support Nemco's four feet too.
tb=bb(ot);ob=bb(oven);nb=bb(nemco);oven.location.x+=(tb[0].x+6*I-ob[0].x)
ob=bb(oven);nb=bb(nemco);delta=Vector((center(oven).x+targetOffset.x-center(nemco).x,center(oven).y+targetOffset.y-center(nemco).y,ob[0].z-nb[0].z));nemco.location+=delta
shiftY=tb[0].y+.25*I-bb(nemco)[0].y
oven.location.y+=shiftY;nemco.location.y+=shiftY
# Preserve six inches from combustible customer screen to rear oven enclosure.
# All supporting bases have touching X edges, not appliance or vent intersections.
stationBack=bb(ot)[0].y;pairBack=min(bb(oven)[0].y,bb(nemco)[0].y);stationOffset=stationBack-pairBack
lineBack=back+6*I+stationOffset
left=bb(wm)[1].x+.05
move=Vector((left-bb(ot)[0].x,lineBack-bb(ot)[0].y,0))
for r in [ot,oven,nemco]:r.location+=move
cursor=bb(ot)[1].x
line=[ot,cold,dt,steam]
for r in [cold,dt,steam]:
 b=bb(r);shift=Vector((cursor-b[0].x,lineBack-b[0].y,0));r.location+=shift
 if r==dt:dip.location+=shift
 cursor=bb(r)[1].x
assert cursor<=end-.02,(cursor,end)
# Exact whole-foot table dimension and prior dip cutout/contact survive.
checks={'seating_tables':len(tables),'seating_chairs':len(chairs),'oven_installed':True,'dining_table_dimensions_inches':{r.name:simple(bb(r))['inches'] for r in tables},'combined_table_inches':simple(bb(ot))['inches'],'end_wall_before':oldWall,'end_wall_after':simple(bounds([wm])),'screen_inches':simple(bb(wall))['inches'],'front_to_back':[r.name for r in [oven,nemco,cold,dip,steam]],'support_edge_gaps_inches':[(bb(b)[0].x-bb(a)[1].x)/I for a,b in zip(line,line[1:])]}
for t in tables:assert abs(simple(bb(t))['inches'][0]-30)<.001 and abs(simple(bb(t))['inches'][1]-48)<.001
assert len(chairs)==16 and len(tables)==4
for i in range(0,16,2):assert abs(center(chairs[i]).x-center(chairs[i+1]).x)<1e-5
assert max(abs(x) for x in checks['support_edge_gaps_inches'])<.001
assert abs(checks['combined_table_inches'][0]-60)<.001 and abs(checks['combined_table_inches'][1]-30)<.001
assert abs(checks['end_wall_after']['inches'][0]-4)<.001
assert abs(checks['end_wall_after']['inches'][1]-oldWall['inches'][1])<.001 and abs(checks['end_wall_after']['inches'][2]-48)<.001
# All equipment and supports are fully behind the new skin, no negative scales.
for r in line+[oven,nemco,dip]:
 assert bb(r)[0].y>=back-1e-5 and bb(r)[0].x>=start-1e-5 and bb(r)[1].x<=end+1e-5
 assert all(o.matrix_world.to_3x3().determinant()>0 for o in group(r)),r.name
# Compare exact pair offset, accounting for different equipment heights.
actual=center(nemco)-center(oven);assert abs(actual.x-targetOffset.x)<1e-5 and abs(actual.y-targetOffset.y)<1e-5
checks['oven_nemco_offset_inches']=list(actual/I);checks['oven_nemco_envelope_side_gap_inches']=(bb(nemco)[0].x-bb(oven)[1].x)/I
# Actual supporting-foot corners ray cast onto real tabletop geometry, not an
# overall bounding-box shortcut. Small ray height avoids equipment self hits.
footEvidence={};topmesh=[o for o in ot.children if o.type=='MESH' and 'Top |' in o.name];tb=bb(ot)
for r,prefix in [(oven,'Foot'),(nemco,'Qualitative rubber foot')]:
 feet=[o for o in r.children if o.name.split(' | ')[-1].startswith(prefix)];assert len(feet)==4
 records=[]
 for f in feet:
  b=bounds([f]);g=(b[0].z-tb[1].z)/I;assert abs(g)<.001
  margins=[(b[0].x-tb[0].x)/I,(tb[1].x-b[1].x)/I,(b[0].y-tb[0].y)/I,(tb[1].y-b[1].y)/I];assert min(margins)>.05,(f.name,margins)
  hits=[]
  for x in [b[0].x,b[1].x]:
   for y in [b[0].y,b[1].y]:
    origin=Vector((x,y,b[0].z+.002));found=[]
    for top in topmesh:
     inv=top.matrix_world.inverted();hit,pt,normal,idx=top.ray_cast(inv@origin,inv.to_3x3()@Vector((0,0,-1)),distance=.01)
     if hit:found.append((top.matrix_world@pt).z)
    assert found,(f.name,x,y,'no real tabletop underneath');z=max(found);assert abs((b[0].z-z)/I)<.001,(f.name,z,b[0].z);hits.append(z)
  records.append({'name':f.name,'margins_inches':margins,'gap_inches':g,'four_corner_top_hits':hits})
 footEvidence[r.name]=records
checks['foot_support']=footEvidence;checks['four_feet_fully_supported']=True
# Exact source geometry identity for oven and Nemco is retained from v003.
for r in [oven,nemco]:
 for o in group(r):
  if o.type=='MESH':assert meshhash(o)==shapes[o.name],o.name
# Documented rules, without inflating all side spacing to24in. Nemco is left
# (+X) as viewed from front (+Y), right(-X) has no equipment within24in in the
# oven depth band. Steam well is the next cooking appliance on left.
ob=bb(oven);checks['oven_to_steam_inches']=(bb(steam)[0].x-ob[1].x)/I;assert checks['oven_to_steam_inches']>=24
checks['oven_to_customer_screen_inches']=(ob[0].y-bb(wall)[1].y)/I;assert checks['oven_to_customer_screen_inches']>=6-.001
checks['oven_to_end_wall_inches']=(ob[0].x-bb(wm)[1].x)/I;assert checks['oven_to_end_wall_inches']>=6-.001
checks['right_side_rule']='Right as viewed from +Y operating front is -X. No adjacent equipment in24in right-side/depth band;6in combustible end-wall rule preserved.'
rightConflicts=[]
for r in S.objects:
 if r.type!='EMPTY' or r in [oven,nemco,ot,w,wall] or not r.name.startswith(('AFTER','ASSET_')):continue
 try:b=bb(r)
 except:continue
 if b[1].x<=ob[0].x and (ob[0].x-b[1].x)<24*I and min(b[1].y,ob[1].y)-max(b[0].y,ob[0].y)>.001:rightConflicts.append(r.name)
assert not rightConflicts,rightConflicts
# Obtainable rear service space: slide whole free-standing supported station
# forward18in into employee aisle, leaving >36in. No service path certification.
checks['employee_aisle_inches']=(-.4683511853-max(bb(r)[1].y for r in line+[oven,nemco]))/I
checks['rear_service_shift_inches']=24-checks['oven_to_customer_screen_inches']
checks['employee_aisle_during_service_inches']=checks['employee_aisle_inches']-checks['rear_service_shift_inches'];assert checks['employee_aisle_during_service_inches']>=36
checks['customer_aisle_inches']=(customer-max(bb(r)[1].y for r in tables+chairs))/I;assert checks['customer_aisle_inches']>=36
checks['dining_group_clear_gaps_inches']=[]
for i in range(3):
 a=bounds([o for r in [tables[i]]+chairs[i*4:i*4+4] for o in group(r)]);b=bounds([o for r in [tables[i+1]]+chairs[(i+1)*4:(i+1)*4+4] for o in group(r)]);checks['dining_group_clear_gaps_inches'].append((b[0].x-a[1].x)/I)
assert min(checks['dining_group_clear_gaps_inches'])>=36
checks['dining_wall_gap_inches']=(min(bb(r)[0].y for r in tables+chairs)-(-5.779738903045654))/I;assert checks['dining_wall_gap_inches']>=1
checks['entrance_first_chair_x_clear_inches']=(min(bb(r)[0].x for r in chairs)-(-.008))/I;assert checks['entrance_first_chair_x_clear_inches']>=36
# Independent fixture boxes may touch at designed edges, never volumetrically
# intersect. Appliance/support contacts are explicitly excluded from this test.
independent=line+[oven,nemco]+tables+chairs;collisions=[]
for i,a in enumerate(independent):
 for b in independent[i+1:]:
  if ot in [a,b] and (a in [oven,nemco] or b in [oven,nemco]):continue
  ba=bb(a);bc=bb(b);over=[min(ba[1][k],bc[1][k])-max(ba[0][k],bc[0][k]) for k in range(3)]
  if min(over)>.0001:collisions.append([a.name,b.name,over])
assert not collisions,collisions;checks['independent_fixture_intersections']=collisions
# Original visible architecture, not cutaway backup objects, stays collision-free.
arch=[]
for o in S.objects:
 if o.type=='MESH' and o.name in web and o.name not in allowed and o.name not in renames.values() and not o.name.startswith('AFTER') and any(k in o.name.lower() for k in ['wall','door','walk-in','soffit','header']):arch.append(o)
archCollisions=[]
for r in line+[oven,nemco]+tables+chairs:
 a=bb(r)
 for o in arch:
  b=bounds([o]);over=[min(a[1][k],b[1][k])-max(a[0][k],b[0][k]) for k in range(3)]
  if min(over)>.002:archCollisions.append([r.name,o.name,over])
assert not archCollisions,archCollisions;checks['architecture_intersections']=archCollisions
changed=[]
for n,h in baseline.items():
 if n in removed:continue
 obj=bpy.data.objects[renames.get(n,n)]
 if fingerprint(obj)!=h:changed.append(n)
assert set(changed)<=allowed,set(changed)-allowed
shapeChanges=[n for n,h in shapes.items() if n not in removed and meshhash(bpy.data.objects[renames.get(n,n)])!=h];assert set(shapeChanges)<=shapeAllowed,set(shapeChanges)-shapeAllowed
for old,new in chairCopies:assert meshhash(bpy.data.objects[old])==meshhash(bpy.data.objects[new])
checks['unchanged_v003_objects']=len(baseline)-len(changed)-len(removed)
S['revision']='Subway AFTER v004: rotated4tables16chairs, reversed contiguous line, thin original screen,60x30 combined support';saved={o.name:fingerprint(o) for o in S.objects}
bpy.ops.wm.save_as_mainfile(filepath=str((O/'scene.blend').resolve()),compress=True);bpy.ops.wm.open_mainfile(filepath=str((O/'scene.blend').resolve()));S=bpy.context.scene;bpy.context.view_layer.update()
assert all(fingerprint(bpy.data.objects[n])==h for n,h in saved.items())
for p,h in expected.items():assert sha(p)==h
# Native reopen semantic proof precedes render-only visibility/camera changes.
newWeb=web-set(removed)-set(renames);newWeb.update(renames.values());newWeb.update(added)
for o in S.objects:
 if o.type=='MESH':o.hide_render=o.name not in newWeb
bpy.ops.object.select_all(action='DESELECT')
for o in S.objects:
 if o.type=='MESH' and not o.hide_render:
  o.hide_set(False);o.select_set(True);par=o.parent
  while par:par.hide_set(False);par.select_set(True);par=par.parent
bpy.ops.export_scene.gltf(filepath=str(O/'model.glb'),export_format='GLB',use_selection=True,export_extras=False,export_apply=True,export_cameras=False,export_lights=False,export_animations=False)
S.render.engine='CYCLES';S.cycles.device='CPU';S.cycles.samples=20;S.cycles.use_denoising=True;S.render.resolution_x=1440;S.render.resolution_y=900;S.render.resolution_percentage=100
views=[('01-customer-front',(2.2,-4.15,1.65),(5.4,-2.8,.95),22,None),('02-employee',(6.4,-.85,1.8),(5.0,-2.5,.95),22,None),('03-bird',(7,-3,18),(7,-3,0),24,15.5),('04-oven-support',(5.3,-1.4,1.06),(4.5,-2.5,.96),28,None),('05-dining',(.7,-4.1,1.7),(7.3,-5.2,.65),24,None),('06-customer-screen',(5.8,-4.4,1.55),(5.8,-2.7,.8),22,None),('07-pair-overhead',(4.8,-2.5,5),(4.6,-2.5,.9),24,2.6)]
for name,loc,target,lens,ortho in views:
 d=bpy.data.cameras.new(name);o=bpy.data.objects.new(name,d);S.collection.objects.link(o);o.location=loc;o.rotation_euler=(Vector(target)-o.location).to_track_quat('-Z','Y').to_euler();d.lens=lens;d.clip_start=.02
 if ortho:d.type='ORTHO';d.ortho_scale=ortho
 # Inspection-only overhead cutaway, never alter native or GLB visibility.
 for n in ['Service front drywall soffit','Menu header actual source line','Beverage drywall soffit']:bpy.data.objects[n].hide_render=bool(ortho)
 S.camera=o;S.render.filepath=str(O/(name+'.png'));bpy.ops.render.render(write_still=True)
report={'status':'success','checks':checks,'source_hashes':{str(p):h for p,h in expected.items()},'before_dining':beforeDining,'front_proof':frontProof,'source_pair':sourcePair,'source_customer_skin':skins,'changed_v003_objects':changed,'removed_objects':removed,'added_objects':added,'renamed_objects':renames,'shape_changes':shapeChanges,'unintended_original_changes':[],'native_reopen_fingerprint_match':True,'inspection_only_overhead_cutaway':['03-bird.png','07-pair-overhead.png'],'limits':['Visualization, not installation/fabrication certification. Exact source approximate appliance geometry and source model identity retained.','4in front screen reconstructs original cabinet frontage only, original run206in and original40.4528in cap height. Original perpendicular48in wall remains its original run, changed only to4in thickness and device re-seat. No separate original longitudinal pony-wall object existed.','Spec24in applies to cooking equipment on both sides; older manual24in equipment restriction applies on right. Nemco is on left after placement reversal. Keep control air openings unobstructed; manufacturer does not give numeric vent-opening clearance.','Rear24in is obtainable by forward station movement, not a permanent gap. Isolation/disconnection and secure rear mounting rings are installation/service requirements.','Original installed menu/soffit/access profile limitation unchanged.'],'files':{p.name:{'bytes':p.stat().st_size,'sha256':sha(p)} for p in O.iterdir() if p.suffix in ['.blend','.glb','.png']}}
(O/'revision-manifest.json').write_text(json.dumps(report,indent=2));print('REVISION_SUCCESS',json.dumps(checks))
