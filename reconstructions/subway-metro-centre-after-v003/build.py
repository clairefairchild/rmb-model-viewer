"""AFTER v003: exact Taquitos oven on 30-inch table, leg-supported projection."""
import bpy,json,math,hashlib,struct
from pathlib import Path
from mathutils import Vector,Matrix
O=Path('output');O.mkdir(exist_ok=True);I=.0254
P=Path('public/models/subway-metro-centre-after-v002');N=P/'scene-e59993f8a4ad.blend';G=P/'e4656f95d3f7.glb';T=Path('input/taquitos.glb')
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
expected={N:'e59993f8a4ad6199ed832683a2a6cf30b7a7cf006df8254215f63bd13ac25f87',G:'e4656f95d3f7195b626932a25303b2b29288a2e458af4e080ce54ff42435e3ec',T:'aa3ef8536e5f35ccb6b2ba5494852f4bf67b89d17a751fb4b20fd611c9b2a916',Path('public/models/subway-metro-centre-existing-v001/scene-72303f40f85d.blend'):'72303f40f85d9b2a8cf8d7f666ef5849374e41f3f43956603a2eadb0daa010e8',Path('public/models/subway-metro-centre-existing-v001/d1c6173b69c9.glb'):'d1c6173b69c91ae205b0dada646662ed49bbc8ed2e407d838815616e9700de06'}
for p,h in expected.items():assert sha(p)==h,str(p)
raw=G.read_bytes();doc=json.loads(raw[20:20+struct.unpack_from('<I',raw,12)[0]]);web={n.get('name') for n in doc['nodes']}
def group(r):return [r]+list(r.children_recursive)
def bounds(obs):
 bpy.context.view_layer.update();ps=[o.matrix_world@Vector(c) for o in obs if o.type=='MESH' for c in o.bound_box];return [Vector([min(p[i] for p in ps) for i in range(3)]),Vector([max(p[i] for p in ps) for i in range(3)])]
def bb(r):return bounds(group(r))
def simple(b):return {'min':list(b[0]),'max':list(b[1]),'inches':list((b[1]-b[0])/I)}
def fingerprint(o,spatial=True):
 d={'type':o.type,'parent':o.parent.name if o.parent else None,'hide_render':o.hide_render,'hide_viewport':o.hide_viewport,'props':{k:str(v) for k,v in o.items()},'materials':[m.name if m else None for m in getattr(o.data,'materials',[])]}
 if spatial:d['world']=[list(r) for r in o.matrix_world];d['local']=[list(r) for r in o.matrix_local]
 if o.type=='MESH':d['vertices']=[list(v.co) for v in o.data.vertices];d['polys']=[(list(p.vertices),p.material_index,p.use_smooth) for p in o.data.polygons]
 return hashlib.sha256(json.dumps(d,sort_keys=True).encode()).hexdigest()
bpy.ops.wm.open_mainfile(filepath=str(N.resolve()));S=bpy.context.scene;bpy.context.view_layer.update();baseline={o.name:fingerprint(o) for o in S.objects};shape={o.name:fingerprint(o,False) for o in S.objects};beforeNames=set(baseline)
nt=bpy.data.objects['AFTER Stainless table 36x30 finishing'];table=bpy.data.objects['AFTER Stainless table 48x30 reserved oven'];nemco=bpy.data.objects['AFTER Nemco 9020 chiller'];cold=bpy.data.objects['AFTER Cold prep well'];steam=bpy.data.objects['AFTER Steam well']
moved=set(o.name for r in [nt,table,nemco] for o in group(r));priorPositions={r.name:list(r.location) for r in [nt,table,nemco]}
# Exchange two existing support positions and inset the chiller six inches left.
# This preserves all tabletop dimensions and provides >24in to adjacent equipment.
start=bb(table)[0].x;nt.location.x=start+18*I;table.location.x=start+36*I+2*I+24*I;nemco.location.x=nt.location.x-6*I
# Preserve source mesh/object geometry; only this stale hold custom property changes.
oldHold=table['equipment_hold'];del table['equipment_hold']
pre=set(bpy.data.objects);bpy.ops.import_scene.gltf(filepath=str(T.resolve()));imported=set(bpy.data.objects)-pre;bpy.context.view_layer.update();source=bpy.data.objects['Lineup_05_V2500-1353-QS'];assert source['model_number']=='V2500/1353-QS';sourceIdentity={k:str(v) for k,v in source.items()};sourceBounds=simple(bb(source));R=Matrix.Rotation(-math.pi/2,4,'Z');copies=[];sourceNames=[]
for o in group(source):
 if o.type!='MESH':continue
 m=o.data.copy();m.transform(R@o.matrix_world);copies.append((o.name,m));sourceNames.append(o.name)
for o in imported:bpy.data.objects.remove(o,do_unlink=True)
root=bpy.data.objects.new('AFTER Lincoln V2500 1353 QS oven',None);S.collection.objects.link(root);added=[root.name]
for old,m in copies:
 o=bpy.data.objects.new('AFTER Oven | '+old.split('__')[-1],m);S.collection.objects.link(o);o.parent=root;added.append(o.name)
b=bb(root);shift=Vector((-(b[0].x+b[1].x)/2,-(b[0].y+b[1].y)/2,-b[0].z))
for o in root.children:o.data.transform(Matrix.Translation(shift))
tb=bb(table);ob=bb(root);depth=ob[1].y-ob[0].y
# The reused approximate-layout asset has asymmetric body/leg offsets.
# Center the actual four-leg envelope on the30in top, never center by enclosure.
legLocal=bounds([o for o in root.children if o.name.split(' | ')[-1].startswith('Foot')]);legCenterY=(legLocal[0].y+legLocal[1].y)/2
root.location=(table.location.x,(tb[0].y+tb[1].y)/2-legCenterY,tb[1].z);bpy.context.view_layer.update();ob=bb(root)
root['source_group']='Lineup_05_V2500-1353-QS';root['model_number']='V2500/1353-QS';root['source_sha256']=expected[T];root['geometry_policy']='Exact source mesh copies with rigid placement only; no scaling';root['support_basis']='Lincoln spec7854A 08/24 p2:18.25in lateral and19in fore-aft leg centers. Operator manual p6:legs required; p7:rear leg mounting rings secured to countertop. Body envelope is not support footprint.';root['installation_note']='Mount rear leg rings to steel top per manufacturer. Rings/fasteners not dimensioned in source, not fabricated here. Placement visualization, not installation certification.';root['support_placement']='Four modeled leg envelopes centered fore-aft on30in top; asymmetric housing projection retained from approximate source asset';root['working_front_world']='+Y employee aisle';table['oven_support_revision']='v003:30in depth preserved; source oven four feet fully supported, enclosure projection separated from leg-support footprint'
legs=[o for o in root.children if o.name.split(' | ')[-1].startswith('Foot')];assert len(legs)==4,len(legs)
feet=[bounds([o]) for o in legs];legEnvelope=bounds(legs);margins={'left':(legEnvelope[0].x-tb[0].x)/I,'right':(tb[1].x-legEnvelope[1].x)/I,'rear':(legEnvelope[0].y-tb[0].y)/I,'front':(tb[1].y-legEnvelope[1].y)/I};assert min(margins.values())>1,margins
legCenters=[(f[0]+f[1])/2 for f in feet];legCenterSpans=[(max(c[k] for c in legCenters)-min(c[k] for c in legCenters))/I for k in [0,1]];assert abs(legCenterSpans[0]-18.25)<.001 and abs(legCenterSpans[1]-19)<.001,legCenterSpans
supportgaps=[(f[0].z-tb[1].z)/I for f in feet];assert max(abs(x) for x in supportgaps)<.001,supportgaps
assert abs((tb[1].y-tb[0].y)/I-30)<.001;assert abs((tb[1].x-tb[0].x)/I-48)<.001
# Conservative manual requirement:24in to ANY equipment on either conveyor side.
nemcoGap=(ob[0].x-bb(nemco)[1].x)/I;coldGap=(ob[0].x-bb(cold)[1].x)/I;steamGap=(ob[0].x-bb(steam)[1].x)/I
assert min(nemcoGap,coldGap,steamGap)>=24,(nemcoGap,coldGap,steamGap)
# Existing rear divider is the closest full-height architectural wall on the right.
wall=bpy.data.objects['WALL_Service rear divider'];wallGap=(bb(wall)[0].x-ob[1].x)/I;assert wallGap>=6,wallGap
# Existing web-visible architecture envelope clearance, including overhead soffit.
obstacles=[o for o in S.objects if o.type=='MESH' and o.name in web and o.name not in moved and not o.name.startswith('AFTER') and any(x in o.name.lower() for x in ['wall','soffit','header','door','walk-in'])]
clear=[];collisions=[]
for o in obstacles:
 b=bounds([o]);separation=[max(b[0][i]-ob[1][i],ob[0][i]-b[1][i],0) for i in range(3)];distance=math.sqrt(sum(x*x for x in separation))/I;clear.append({'name':o.name,'envelope_separation_inches':distance})
 if distance<6-.01:collisions.append(clear[-1])
assert not collisions,collisions
fixtures=[o for o in S.objects if o.type=='EMPTY' and o.name.startswith('AFTER')];fixtureCollisions=[]
for r in fixtures:
 if r in [root,table]:continue
 b=bb(r);delta=[min(ob[1][k],b[1][k])-max(ob[0][k],b[0][k]) for k in range(3)]
 if min(delta)>.002:fixtureCollisions.append([r.name,delta])
assert not fixtureCollisions,fixtureCollisions
# Existing dining aisle behind oven remains an obtainable24in rear service zone.
seats=[o for o in fixtures if o.name.startswith(('AFTER Dining','AFTER Black'))];rearGap=min((ob[0].y-bb(r)[1].y)/I for r in seats if bb(r)[0].x<ob[1].x and bb(r)[1].x>ob[0].x);assert rearGap>=24,rearGap
changed=[n for n,h in baseline.items() if fingerprint(bpy.data.objects[n])!=h];assert set(changed)<=moved,changed
# Shapes/materials and non-transform data unchanged except cleared table hold.
shapeChanges=[n for n,h in shape.items() if fingerprint(bpy.data.objects[n],False)!=h];assert shapeChanges==[table.name],shapeChanges
checks={'oven_installed':True,'source_oven_meshes_copied':len(copies),'oven_envelope_inches':simple(ob)['inches'],'support_table_inches':simple(tb)['inches'],'four_feet_fully_supported':True,'documented_leg_center_spans_inches':legCenterSpans,'foot_envelope_inches':simple(legEnvelope)['inches'],'foot_edge_margins_inches':margins,'foot_support_gaps_inches':supportgaps,'front_body_projection_inches':(ob[1].y-tb[1].y)/I,'rear_body_projection_inches':max(0,(tb[0].y-ob[0].y)/I),'nemco_side_gap_inches':nemcoGap,'cold_side_gap_inches':coldGap,'steam_side_gap_inches':steamGap,'right_wall_gap_inches':wallGap,'rear_service_space_inches':rearGap,'min_architecture_envelope_clearance_inches':min(x['envelope_separation_inches'] for x in clear),'fixture_collisions':fixtureCollisions,'unchanged_v002_objects':len(baseline)-len(changed),'seating_tables':4,'seating_chairs':8}
movedGroupNames=[nt.name,table.name,nemco.name];S['revision']='Subway AFTER fitout v003 with supported Lincoln oven';savedSignatures={o.name:fingerprint(o) for o in S.objects};bpy.ops.wm.save_as_mainfile(filepath=str((O/'scene.blend').resolve()),compress=True)
bpy.ops.wm.open_mainfile(filepath=str((O/'scene.blend').resolve()));S=bpy.context.scene;bpy.context.view_layer.update()
assert all(fingerprint(bpy.data.objects[n])==h for n,h in baseline.items() if n not in moved)
assert all(fingerprint(bpy.data.objects[n])==h for n,h in savedSignatures.items())
for p,h in expected.items():assert sha(p)==h,str(p)
for o in S.objects:
 if o.type=='MESH':o.hide_render=o.name not in web and o.name not in added
bpy.ops.object.select_all(action='DESELECT')
for o in S.objects:
 if o.type=='MESH' and not o.hide_render:
  o.hide_set(False);o.select_set(True);par=o.parent
  while par:par.hide_set(False);par.select_set(True);par=par.parent
bpy.ops.export_scene.gltf(filepath=str(O/'model.glb'),export_format='GLB',use_selection=True,export_extras=False,export_apply=True,export_cameras=False,export_lights=False,export_animations=False)
S.render.engine='CYCLES';S.cycles.device='CPU';S.cycles.samples=20;S.cycles.use_denoising=True;S.render.resolution_x=1440;S.render.resolution_y=900;S.render.resolution_percentage=100
views=[('01-oven-and-line',(8.1,-1.1,1.8),(7.5,-2.85,1.0),22),('02-oven-feet',(7.9,-1.6,1.02),(7.95,-2.8,1.0),28),('03-line-arrangement',(4.2,-.9,2),(6.6,-2.85,.8),22),('04-overview',(2,-15,16),(9,-3,0),24)]
for name,loc,target,lens in views:
 d=bpy.data.cameras.new(name);o=bpy.data.objects.new(name,d);S.collection.objects.link(o);o.location=loc;o.rotation_euler=(Vector(target)-o.location).to_track_quat('-Z','Y').to_euler();d.lens=lens;d.clip_start=.02
 if name=='04-overview':d.type='ORTHO';d.ortho_scale=23
 S.camera=o;S.render.filepath=str(O/(name+'.png'));bpy.ops.render.render(write_still=True)
report={'status':'success','checks':checks,'source_hashes':{str(p):h for p,h in expected.items()},'source_identity':sourceIdentity,'source_asset_bounds':sourceBounds,'removed_objects':[],'added_objects':added,'changed_v002_objects':changed,'permitted_moved_groups':movedGroupNames,'unintended_original_changes':[],'prior_positions':priorPositions,'architecture_clearances':clear,'limits':['Same source approximate-layout oven geometry retained; not a fabrication asset.','Rear leg mounting rings must be secured per operator manual, exact ring/fastener dimensions not modeled.','Installed soffit/access profile dimension uncertainty remains unchanged from v002.'],'files':{p.name:{'bytes':p.stat().st_size,'sha256':sha(p)} for p in O.iterdir() if p.is_file() and p.suffix in ['.blend','.glb','.png']}}
(O/'revision-manifest.json').write_text(json.dumps(report,indent=2));print('OVEN_SUCCESS',json.dumps(checks))
