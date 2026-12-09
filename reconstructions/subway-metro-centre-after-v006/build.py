"""v006 compact seating and complete burner-station revision. Audit before release."""
import bpy,json,math,hashlib,struct,sys
from pathlib import Path
from mathutils import Vector,Matrix
from mathutils.bvhtree import BVHTree
sys.path.insert(0,str(Path(__file__).parent))
from helpers import *
O=Path('output');O.mkdir(exist_ok=True)
N=Path('public/models/subway-metro-centre-after-v005/scene-ec951700ae65.blend');G=N.parent/'24572a986003.glb';T=Path('input/taquitos.glb')
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
expected={N:'ec951700ae65e68a24c26ded0283d3802e37b2e11728b005f12eed340ca30531',G:'24572a9860031a93ab0e2002416d239d428099f4962661ba718464ab244ee29c',T:'aa3ef8536e5f35ccb6b2ba5494852f4bf67b89d17a751fb4b20fd611c9b2a916'}
for p,h in expected.items():assert sha(p)==h
# Source spatial selection includes independent timer and both hook hierarchies.
bpy.ops.wm.read_factory_settings(use_empty=True);bpy.ops.import_scene.gltf(filepath=str(T.resolve()));bpy.context.view_layer.update()
sourceNames=['Front_AG307_01']+[f'Front_DIC20DC_{i:02d}' for i in range(1,6)]+['Wall_Yooyist_01','Wall_DewellHook_01','Wall_DewellHook_02']
assets=set();sourceProof={}
for n in sourceNames:
 r=bpy.data.objects[n];sourceProof[n]={'bounds':simple(bb(r)),'props':{k:str(v) for k,v in r.items()},'meshes':{o.name:meshhash(o) for o in group(r) if o.type=='MESH'}};assets.update(group(r))
bpy.data.libraries.write(str((O/'station-source.blend').resolve()),assets,compress=True)
bpy.ops.wm.open_mainfile(filepath=str(N.resolve()));S=bpy.context.scene;bpy.context.view_layer.update()
baseline={o.name:fingerprint(o) for o in S.objects};shapes={o.name:meshhash(o) for o in S.objects if o.type=='MESH'};mats={m.name:matfinger(m) for m in bpy.data.materials}
raw=G.read_bytes();doc=json.loads(raw[20:20+struct.unpack_from('<I',raw,12)[0]]);web={n.get('name') for n in doc['nodes']}
# Spatial target evidence in employee orientation, before any removal.
for o in S.objects:
 if o.type=='MESH':o.hide_render=o.name not in web
S.render.engine='CYCLES';S.cycles.samples=8;S.render.resolution_x=1400;S.render.resolution_y=700;S.render.resolution_percentage=100
cd=bpy.data.cameras.new('Evidence source cluster');co=bpy.data.objects.new('Evidence source cluster',cd);S.collection.objects.link(co);co.location=(13.8,-1.25,1.5);co.rotation_euler=(Vector((13.8,0,1.5))-co.location).to_track_quat('-Z','Y').to_euler();cd.type='ORTHO';cd.ortho_scale=10;S.camera=co;S.render.filepath=str(O/'00-target-cluster-before.png');bpy.ops.render.render(write_still=True)
bpy.data.objects.remove(co,do_unlink=True)
# Restore original hide flags from source, so preservation auditing remains exact.
bpy.ops.wm.open_mainfile(filepath=str(N.resolve()));S=bpy.context.scene;bpy.context.view_layer.update()
allowed=set();shapeAllowed=set();removed=[];added=[];checks={};limits=[];sourceCopies=[];inventory=[]
def permit(r,shape=False):
 allowed.update(o.name for o in group(r))
 if shape:shapeAllowed.update(o.name for o in group(r))
def remove(r,reason):
 obs=group(r);inventory.append({'root':r.name,'reason':reason,'bounds':simple(bb(r)) if any(o.type=='MESH' for o in obs) else None,'objects':[o.name for o in obs]})
 for o in reversed(obs):removed.append(o.name);allowed.add(o.name);bpy.data.objects.remove(o,do_unlink=True)
def empty(n):
 r=bpy.data.objects.new(n,None);S.collection.objects.link(r);added.append(r.name);return r
def clone(r,n):
 bpy.context.view_layer.update();root=empty(n)
 for k,v in r.items():root[k]=v
 for old in group(r):
  if old.type!='MESH':continue
  cp=old.copy();cp.data=old.data.copy();cp.name=n[:25]+' | '+old.name.split('__')[-1];S.collection.objects.link(cp);cp.parent=root;cp.matrix_parent_inverse=Matrix.Identity(4);cp.matrix_world=old.matrix_world.copy();added.append(cp.name);assert meshhash(cp)==meshhash(old);sourceCopies.append([old.name,cp.name,meshhash(cp)])
 return root
# Existing v005 flat clones have63-byte name truncation. Resolve semantic parts
# by exact source mesh/material hash, never suffix guessing on cloned names.
roleHashes={}
for o in group(bpy.data.objects['AFTER Dining table 01 48x30']):
 if o.type=='MESH':roleHashes[meshhash(o)]=o.name.split(' | ')[-1]
for o in group(bpy.data.objects['AFTER Black four leg chair 01 -1']):
 if o.type=='MESH':roleHashes[meshhash(o)]=o.name.split(' | ')[-1]
roles={o.name:roleHashes.get(meshhash(o),'') for o in S.objects if o.type=='MESH' and o.name.startswith(('AFTER Dining table','AFTER Black four leg chair'))}
# Mirrored source chair variants can have distinct mesh/material hashes.
# Resolve their actual seat slab and back/upright geometry by documented levels.
for o in S.objects:
 if o.type!='MESH' or not o.name.startswith('AFTER Black four leg chair'):continue
 pb=bounds([o]);dz=pb[1].z-pb[0].z
 if abs(dz-.0635)<.00002 and abs(pb[0].z-.4324)<.00002:roles[o.name]='Padded seat'
 elif pb[1].z>.55:roles[o.name]='Rear upright and ladder back'
def role(o):return roles.get(o.name,o.name)
# Seating: delete front-door set, retain second table center/rotation verbatim.
tables=[];groups=[]
for j in range(1,8):
 t=bpy.data.objects[f'AFTER Dining table {j:02d} 48x30'];cs=sorted([o for o in S.objects if o.type=='EMPTY' and o.name.startswith(f'AFTER Black four leg chair {j:02d} ')],key=lambda o:(center(o).x,center(o).y));assert len(cs)==4
 if j==1:
  for r in [t]+cs:remove(r,'Entire dining set closest to front door')
 else:tables.append(t);groups.append(cs)
anchor={'name':tables[0].name,'center':list(center(tables[0])),'matrix':[list(r) for r in tables[0].matrix_world]}
# Last two tables shorten along original length Y. Keep dining-wall edge fixed.
for j in [4,5]:
 t=tables[j];permit(t,True);b=bb(t);cy=(b[0].y+b[1].y)/2;oldMin=b[0].y
 # Source top to24in; compact same-style twin-pedestal base to16in length.
 for part in group(t):
  if part.type!='MESH':continue
  part.data=part.data.copy();inv=part.matrix_world.inverted();pb=bounds([part]);pc=(pb[0]+pb[1])/2
  for v in part.data.vertices:
   w=part.matrix_world@v.co
   if 'Natural solid beech top' in role(part):w.y=cy+(w.y-cy)*.5
   elif 'Base floor plate' in role(part):w.y=cy+(w.y-cy)*(16/28)
   elif 'Upper attachment plate' in role(part):w.y=pc.y+(w.y-pc.y)*(7/15.5)-math.copysign(4*I,pc.y-cy)
   elif 'Twin upright' in role(part):w.y-=math.copysign(4*I,pc.y-cy)
   else:w.y-=math.copysign(6*I,pc.y-cy)
   w.y-=12*I;v.co=inv@w
  part.data.update()
 t['length_inches']=24;t['depth_inches']=30;t['dimension_basis']='Owner explicit24x30in design; original orientation and wall-side edge; same-style compact16in pedestal foot.'
 # Retain wall-side opposing pair, removing only aisle-side opposing pair.
 cs=groups[j];keep=sorted(cs,key=lambda c:center(c).y)[:2]
 for c in cs:
  if c not in keep:remove(c,'Two-seater: remove aisle-side opposing chair pair')
 groups[j]=keep
 assert abs(bb(t)[0].y-oldMin)<1e-5
# Minimal base accommodation for exact half-seat tuck: preserve tabletop centers,
# dimensions, finish and full chair geometry. Narrow only floor plate16 to14in.
# The source16in plate would intersect front chair feet at exact half tuck.
baseAdapt=[]
for t in tables:
 permit(t,True);cx=center(t).x
 for part in group(t):
  if part.type!='MESH':continue
  if 'Base floor plate' not in role(part) and 'Floor glide' not in role(part):continue
  part.data=part.data.copy();inv=part.matrix_world.inverted();pb=bounds([part]);px=(pb[0].x+pb[1].x)/2
  for v in part.data.vertices:
   w=part.matrix_world@v.co
   if 'Base floor plate' in role(part):w.x=cx+(w.x-cx)*(14/16)
   else:w.x-=math.copysign(I,px-cx)
   v.co=inv@w
  part.data.update()
 baseAdapt.append({'table':t.name,'floor_plate_width_inches':14,'source_width_inches':16,'reason':'Half-seat tuck clears front chair feet; no chair scaling or table-center/rotation change.'})
bpy.context.view_layer.update()
checks['dining_base_design_adaptation']=baseAdapt
# Real back/upright meshes define pre-tuck contacts, not overall envelopes.
def backs(cs):return [o for c in cs for o in group(c) if o.type=='MESH' and any(k in role(o).lower() for k in ['ladder back','rear upright','top upright'])]
pre=[]
for j in range(1,6):
 left=groups[j-1];right=groups[j];pb=bounds(backs(left));rb=bounds(backs(right));dx=pb[1].x-rb[0].x
 for r in [tables[j]]+right:permit(r);r.location.x+=dx
 bpy.context.view_layer.update();pre.append({'previous':tables[j-1].name,'next':tables[j].name,'shift_inches':dx/I,'back_contact_gap_inches':(bounds(backs(right))[0].x-bounds(backs(left))[1].x)/I})
# Seat depth, not total chair/back. Set exactly50% horizontal seat depth beneath top.
tuck=[]
for t,cs in zip(tables,groups):
 for c in cs:
  permit(c);seats=[o for o in group(c) if o.type=='MESH' and 'Padded seat' in role(o)];assert len(seats)==1
  b=bounds(seats);tb=bb(t);depth=b[1].x-b[0].x;side=-1 if center(c).x<center(t).x else 1
  dx=(tb[0].x+depth/2-b[1].x) if side<0 else (tb[1].x-depth/2-b[0].x);c.location.x+=dx;bpy.context.view_layer.update();b=bounds(seats);over=min(b[1].x,tb[1].x)-max(b[0].x,tb[0].x)
  tuck.append({'chair':c.name,'table':t.name,'seat_depth_inches':depth/I,'seat_overlap_inches':over/I,'fraction':over/depth,'tuck_translation_inches':abs(dx)/I});assert abs(over/depth-.5)<.0001
assert list(center(tables[0]))==anchor['center'];assert [list(r) for r in tables[0].matrix_world]==anchor['matrix']
remove(bpy.data.objects['AFTER Seven table proposal label'],'Superseded seven-table fit-test label')
assert all(abs((bb(t)[1].x-bb(t)[0].x)/I-30)<.001 for t in tables)
assert all(abs((bb(t)[1].y-bb(t)[0].y)/I-(48 if j<4 else 24))<.001 for j,t in enumerate(tables))
checks['seating']={'tables':6,'chairs':20,'anchor':anchor,'anchor_unchanged':True,'pre_tuck_back_contacts':pre,'tuck':tuck,'table_bounds':[simple(bb(t)) for t in tables],'table_centers':[list(center(t)) for t in tables],'definition':'Half of actual padded-seat fore-aft mesh depth overlaps tabletop plan; backrest and overall chair envelope are excluded. Pre-tuck packing uses back/upright mesh outer X extents.'}
# Front line: attempt nearest safe translation. Numeric manufacturer rules control.
ot=bpy.data.objects['AFTER Stainless table 60x30 oven and Nemco'];oven=bpy.data.objects['AFTER Lincoln V2500 1353 QS oven'];nemco=bpy.data.objects['AFTER Nemco 9020 chiller'];cold=bpy.data.objects['AFTER Cold prep well'];dt=bpy.data.objects['AFTER Stainless table 12x30 dip well'];dip=bpy.data.objects['AFTER Dip well'];steam=bpy.data.objects['AFTER Steam well'];screen=bpy.data.objects['AFTER Original Subway customer screen 206in x 4in'];wallY=bb(screen)[1].y
line=[ot,cold,dt,steam];lineBefore={r.name:simple(bb(r)) for r in line+[oven,nemco,dip]}
# Flush custom shared support while preserving existing aisle edge and appliance
# footprint. Extend its rear structural half only; do not scale appliance meshes.
# Rear legs move to the new rear edge; front legs/feet and aisle edge stay fixed.
old=bb(ot);extension=old[0].y-wallY;permit(ot,True)
for part in group(ot):
 if part.type!='MESH':continue
 part.data=part.data.copy();inv=part.matrix_world.inverted()
 for v in part.data.vertices:
  w=part.matrix_world@v.co
  if w.y<old[0].y+.14:w.y-=extension
  elif w.y<old[1].y-.14:w.y-=extension*(old[1].y-.14-w.y)/(old[1].y-old[0].y-.28)
  v.co=inv@w
 part.data.update()
tableShift=0
ot['depth_inches']=(old[1].y-wallY)/I
ot['support_design_v006']='Custom support extended rearward to pony wall; original aisle edge and source appliance supports retained. Not an appliance scale change.'
# Keep Lincoln6in to unverified-combustibility fixed pony. Retain paired Nemco beyond1in.
# Move Avantco to4in behind unit, preserving manual airflow requirements.
# Oven/Nemco pair retained in exact v005 fore-aft relation, as requested.
permit(cold);cold.location.y+=wallY+4*I-bb(cold)[0].y
for r in [dt,dip]:permit(r)
dy=wallY-bb(dt)[0].y;dt.location.y+=dy;dip.location.y+=dy
permit(steam);steam.location.y+=wallY-bb(steam)[0].y
bpy.context.view_layer.update();gaps={r.name:(bb(r)[0].y-wallY)/I for r in line+[oven,nemco]}
checks['line']={'before':lineBefore,'after':{r.name:simple(bb(r)) for r in line+[oven,nemco,dip]},'wall_interior_y_m':wallY,'rear_gaps_inches':gaps,'shared_table_shift_inches':tableShift/I,'shared_table_depth_inches':(bb(ot)[1].y-bb(ot)[0].y)/I,'flush_table_depth_needed_preserving_current_front_edge_inches':(bb(ot)[1].y-wallY)/I,'source_table_depth_inches':30,'support_depth_extension_inches':extension/I,'support_x_gaps_inches':[(bb(b)[0].x-bb(a)[1].x)/I for a,b in zip(line,line[1:])],'manufacturer_constraints':['Nemco9020 manual requires1in behind unit.','Avantco APT/SCL2 manual requires3in around vented panels and recommends4in behind; brackets prevent wall contact.','Lincoln6in combustible allowance retained because fixed pony construction combustibility is not verified. Oven already at6in.'],'flush_supports_satisfied':all(abs(gaps[r.name])<.001 for r in [ot,dt,steam]),'appliance_wall_exception':'Cold prep retains4in rear air space; oven/Nemco pair retains v005 fore-aft relation; oven6in to unverified-combustibility pony. Zero gap would contradict manufacturer constraints.'}
# Spatial immediate sink-right floor/wall cluster, employee looking toward+Y means right+X.
# The spatial cluster is X11.60577..14.05 along the sink wall. It includes
# a separate small vegetable-sink cabinet, filter bank, extinguisher and cylinder.
# None is intrinsic to the retained three-compartment sink hierarchy.
for n in ['ASSET_VegetableSink','Wall water filter','Wall water filter.001','Wall water filter.002','Fire extinguisher','Gas cylinder']:remove(bpy.data.objects[n],'Immediate sink-right fixture cluster between retained3comp sink and first north-wall rack, employee-facing right+X; model-only removal')
remove(bpy.data.objects['ASSET_BackSafetyFixtures'],'Empty cluster wrapper after model-only removal')
# Four against north wall: retain far-right rack04. Opposite racks05..07 unchanged.
for j in [1,2,3]:remove(bpy.data.objects[f'AFTER Source Steelton rack {j:02d}'],'Three of the four sink-right north-wall racks replaced by complete source burner station')
checks['shelf_retention']={'original_sink_right_row':[1,2,3,4],'removed':[1,2,3],'retained_same_row':[4],'elsewhere_preserved':[5,6,7],'remaining_total':4}
with bpy.data.libraries.load(str((O/'station-source.blend').resolve()),link=False) as (a,b):b.objects=list(a.objects)
src={o.name:o for o in b.objects}
for o in src.values():S.collection.objects.link(o)
bpy.context.view_layer.update();station=[];rot=Matrix.Rotation(-math.pi/2,4,'Z');shift=Vector((14.05-11.79272747039795,0,0))
for j,n in enumerate(sourceNames):
 r=clone(src[n],f'AFTER Burner station {j:02d} '+n);r.matrix_world=Matrix.Translation(shift)@rot;r['source_station_root']=n;r['placement_v006']='Rigid whole-station rotation -90deg: working fronts toward aisle -Y; wall-mounted accessories same source relative placement.';station.append(r)
for r in list(src.values()):bpy.data.objects.remove(r,do_unlink=True)
checks['station']={'source_roots':sourceNames,'root_bounds':{r.name:simple(bb(r)) for r in station},'burners':5,'timer':1,'hooks':2,'hanging_items':'Exact source spatial inventory contains two bare brackets and timer, no hanging pots/utensils. No accessory invented.','working_front':'-Y','table_native_inches':[84,30,35.5]}
# Menu boards and dedicated mounts only. Preserve structural header and soffits.
for o in list(S.objects):
 if o.name.startswith(('Menu board black frame','Menu board cream face','Menu category','AFTER Menu mounting spacer')):remove(o,'Subway menu screen/content or dedicated spacer mount, architectural header preserved')
checks['menu_boards_remaining']=len([o for o in S.objects if o.name.startswith('Menu board')]);assert checks['menu_boards_remaining']==0
# Exact evaluated BVH surface collision audit with broad phase only as accelerator.
newWeb=(web-set(removed))|set(added);bpy.context.view_layer.update();cache={};bboxes={}
def obb(o):
 if o.name not in bboxes:bboxes[o.name]=bounds([o])
 return bboxes[o.name]
def tree(o):
 if o.name not in cache:
  ev=o.evaluated_get(bpy.context.evaluated_depsgraph_get());me=ev.to_mesh();cache[o.name]=BVHTree.FromPolygons([ev.matrix_world@v.co for v in me.vertices],[list(p.vertices) for p in me.polygons]);ev.to_mesh_clear()
 return cache[o.name]
def cross(a,b,tol=.00001):
 aa=obb(a);bbx=obb(b)
 if min(min(aa[1][k],bbx[1][k])-max(aa[0][k],bbx[0][k]) for k in range(3))<=tol:return False
 return bool(tree(a).overlap(tree(b)))
chairs=[c for cs in groups for c in cs];collisions=[]
for t,cs in zip(tables,groups):
 for c in cs:
  hits=[[a.name,b.name] for a in group(c) if a.type=='MESH' for b in group(t) if b.type=='MESH' and cross(a,b)]
  if hits:collisions.append({'chair':c.name,'table':t.name,'mesh_pairs':hits})
checks['chair_table_mesh_intersections']=collisions
checks['dining_base_actual_bounds']={t.name:[simple(bounds([p])) for p in group(t) if p.type=='MESH' and 'Base floor plate' in role(p)] for t in tables}
independent=line+[oven,nemco]+tables+chairs+station
arch=[o for o in S.objects if o.type=='MESH' and o.name in newWeb and not o.name.startswith('AFTER') and any(k in o.name.lower() for k in ['wall','door','walk-in','soffit','header'])]
ac=[]
for r in independent:
 for o in arch:
  a=bb(r);b=obb(o)
  if min(min(a[1][k],b[1][k])-max(a[0][k],b[0][k]) for k in range(3))<.0001:continue
  hits=[p.name for p in group(r) if p.type=='MESH' and cross(p,o)]
  if hits:ac.append({'root':r.name,'architecture':o.name,'parts':hits})
checks['architecture_mesh_intersections']=ac
# Station against retained equipment, including exact shelf mesh, not solid rack envelopes.
stationParts=[p for r in station for p in group(r) if p.type=='MESH'];stationSet={o.name for o in stationParts};retained=[o for o in S.objects if o.type=='MESH' and o.name in newWeb and o.name not in stationSet and not o.name.startswith('AFTER Burner station') and obb(o)[0].x>9 and obb(o)[1].x<20 and obb(o)[0].y> -3 and obb(o)[1].z>.03]
checks['station_retained_mesh_intersections']=[[a.name,b.name] for a in stationParts for b in retained if cross(a,b)]
# Foot support proof at every actual foot-pad corner.
footChecks=[]
for r,prefix in [(oven,'Foot'),(nemco,'Qualitative rubber foot')]:
 for f in [o for o in group(r) if o.type=='MESH' and o.name.split(' | ')[-1].startswith(prefix)]:
  fb=bounds([f]);hits=0
  for x in [fb[0].x,fb[1].x]:
   for y in [fb[0].y,fb[1].y]:
    for top in [o for o in group(ot) if o.type=='MESH' and 'Top |' in o.name]:
     inv=top.matrix_world.inverted();hit,pt,_,_=top.ray_cast(inv@Vector((x,y,fb[0].z+.002)),inv.to_3x3()@Vector((0,0,-1)),distance=.01)
     if hit and abs((top.matrix_world@pt).z-fb[0].z)<.00002:hits+=1;break
  footChecks.append({'foot':f.name,'corners_supported':hits});assert hits==4
checks['appliance_foot_support']=footChecks
checks['routes']={'front_aisle_inches':(-3.2591-max(bb(t)[1].y for t in tables[:3]))/I,'rear_normal_table_pinch_inches':(-3.8624-bb(tables[3])[1].y)/I,'rear_two_seater_route_inches':(-3.8624-max(bb(t)[1].y for t in tables[4:]))/I,'last_furniture_x_m':max(bb(r)[1].x for r in tables+chairs),'first_bathroom_door_start_x_m':14.92695,'burner_to_opposite_rack_inches':(min(bb(r)[0].y for r in station)-bb(bpy.data.objects['AFTER Source Steelton rack 05'])[1].y)/I,'source':'Static tucked envelopes and fixed partition faces, not occupied-seat or door-swing certification.'}
changed=[n for n,h in baseline.items() if n not in removed and fingerprint(bpy.data.objects[n])!=h];assert set(changed)<=allowed,set(changed)-allowed
shapeChanges=[n for n,h in shapes.items() if n not in removed and meshhash(bpy.data.objects[n])!=h];assert set(shapeChanges)<=shapeAllowed,set(shapeChanges)-shapeAllowed
assert all(matfinger(bpy.data.materials[n])==h for n,h in mats.items())
S['revision']='Subway AFTER v006 compact six-table twenty-chair static layout';S['seating_status']='Six tables,20chairs; exact half-seat-depth tuck. Review collision/route audit before installation.'
for t in tables:
 permit(t);t['seating_layout']='v006 six-table layout, four48x30 and two24x30, fixed retained front anchor'
checks['removed_inventory']=inventory
report={'status':'review_candidate','checks':checks,'source_hashes':{str(p):h for p,h in expected.items()},'source_station':sourceProof,'source_copy_mesh_proof':sourceCopies,'changed_v005_objects':changed,'shape_changes':shapeChanges,'removed_objects':removed,'added_objects':added,'unintended_original_changes':[],'existing_materials_unchanged':True}
(O/'revision-manifest.json').write_text(json.dumps(report,indent=2))
bpy.ops.file.pack_all();saved={o.name:fingerprint(o) for o in S.objects};bpy.ops.wm.save_as_mainfile(filepath=str((O/'scene.blend').resolve()),compress=True);bpy.ops.wm.open_mainfile(filepath=str((O/'scene.blend').resolve()));S=bpy.context.scene;bpy.context.view_layer.update();assert all(fingerprint(bpy.data.objects[n])==h for n,h in saved.items());report['native_reopen_fingerprint_match']=True
for p,h in expected.items():assert sha(p)==h
for o in S.objects:
 if o.type=='MESH':o.hide_render=o.name not in newWeb
bpy.ops.object.select_all(action='DESELECT')
for o in S.objects:
 if o.type=='MESH' and not o.hide_render:
  o.hide_set(False);o.select_set(True);par=o.parent
  while par:par.hide_set(False);par.select_set(True);par=par.parent
bpy.ops.export_scene.gltf(filepath=str(O/'model.glb'),export_format='GLB',use_selection=True,export_extras=False,export_apply=True,export_cameras=False,export_lights=False,export_animations=False)
S.render.engine='CYCLES';S.cycles.device='CPU';S.cycles.samples=12;S.cycles.use_denoising=True;S.render.resolution_x=1400;S.render.resolution_y=900;S.render.resolution_percentage=100
views=[('01-customer',(2.2,-4.15,1.7),(6.3,-2.7,.9),22,None),('02-employee',(6.4,-.85,1.8),(5.8,-2.65,1),22,None),('03-dining-overhead',(9,-4.6,18),(9,-4.6,0),24,14),('04-dining-eye',(2.7,-4.2,1.75),(11,-5.1,.7),22,None),('05-rear-sink-right',(13.8,-1.25,1.5),(13.8,0,1.5),22,10),('06-burner-station',(15.15,-1.65,1.8),(15.15,-.06,.9),24,None),('07-front-line-overhead',(6.2,-2.5,9),(6.2,-2.5,0),24,6.3),('08-tuck-detail',(4.65,-4.35,.52),(4.3,-5.3,.20),22,None)]
for name,loc,target,lens,ortho in views:
 d=bpy.data.cameras.new(name);o=bpy.data.objects.new(name,d);S.collection.objects.link(o);o.location=loc;o.rotation_euler=(Vector(target)-o.location).to_track_quat('-Z','Y').to_euler();d.lens=lens;d.clip_start=.02
 if ortho:d.type='ORTHO';d.ortho_scale=ortho
 for n in ['Service front drywall soffit','Menu header actual source line','Beverage drywall soffit']:bpy.data.objects[n].hide_render=bool(ortho)
 S.camera=o;S.render.filepath=str(O/(name+'.png'));bpy.ops.render.render(write_still=True)
report['files']={p.name:{'bytes':p.stat().st_size,'sha256':sha(p)} for p in O.iterdir() if p.name in ['scene.blend','model.glb'] or p.suffix=='.png'};(O/'revision-manifest.json').write_text(json.dumps(report,indent=2));print('REVIEW_CANDIDATE_COMPLETE')
